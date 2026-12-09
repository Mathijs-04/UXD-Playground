// Loads and decodes audio files once, and lets go of them when they aren't needed.
// A decoded 3-minute stereo loop takes about 70 MB, so loops are released when they stop.
//
// Background loading (preload) is queued, a few files at a time: a scene asks for dozens of one-shots and every
// music phrase at once, and a burst that size had servers refuse connections, so those sounds went missing. A file
// that's needed now (get) skips the queue. A dropped connection is retried; a missing file (404) is not.

const PARALLEL = 6;                  // background downloads at once (about what a browser runs per server anyway)
const RETRIES = [300, 1200];         // waits (ms) before each retry after a network error

export class Buffers {
  constructor(ctx, base, { fetch: f = (...a) => fetch(...a), wait = ms => new Promise(r => setTimeout(r, ms)) } = {}) {
    this.ctx = ctx; this.base = base; this.fetch = f; this.wait = wait;
    this.map = new Map();            // file -> Promise<AudioBuffer>
    this.queue = [];                 // files waiting to preload, in order
    this.active = 0;                 // preloads running
  }

  get(file) {
    if (!this.map.has(file)) {
      const url = this.base + file.split('/').map(encodeURIComponent).join('/');
      const p = this._download(url, file).then(ab => this.ctx.decodeAudioData(ab));
      this.map.set(file, p);
      p.catch(() => { if (this.map.get(file) === p) this.map.delete(file); });
    }
    return this.map.get(file);
  }

  async _download(url, file) {
    for (let i = 0; ; i++) {
      let r;
      try { r = await this.fetch(url); } catch (e) {                // network error: the connection failed
        if (i >= RETRIES.length) throw e;
        await this.wait(RETRIES[i]); continue;
      }
      if (!r.ok) throw new Error(`${r.status} ${file}`);
      return r.arrayBuffer();
    }
  }

  /** Loads in the background, a few at a time; errors are ignored here and show up when the file is played. */
  preload(files) {
    for (const f of files) if (!this.map.has(f) && !this.queue.includes(f)) this.queue.push(f);
    this._pump();
  }

  _pump() {
    while (this.active < PARALLEL && this.queue.length) {
      const f = this.queue.shift();
      if (this.map.has(f)) continue;                                 // already loading or loaded (get() came first)
      this.active++;
      this.get(f).catch(() => {}).finally(() => { this.active--; this._pump(); });
    }
  }

  release(file) { this.map.delete(file); }

  /** Forgets every file of the given prefix that isn't in keep. */
  prune(keep, prefix = '') {
    for (const f of [...this.map.keys()]) if (f.startsWith(prefix) && !keep.has(f)) this.map.delete(f);
    this.queue = this.queue.filter(f => !f.startsWith(prefix) || keep.has(f));   // don't fetch what's no longer wanted
  }

  get size() { return this.map.size; }
}
