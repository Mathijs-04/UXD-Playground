// Loads and decodes audio files once, and lets go of them when they aren't needed.
// A decoded 3-minute stereo loop takes about 70 MB, so loops are released when they stop.

export class Buffers {
  constructor(ctx, base) {
    this.ctx = ctx; this.base = base;
    this.map = new Map();            // file -> Promise<AudioBuffer>
  }

  get(file) {
    if (!this.map.has(file)) {
      const p = fetch(this.base + file.split('/').map(encodeURIComponent).join('/'))
        .then(r => { if (!r.ok) throw new Error(`${r.status} ${file}`); return r.arrayBuffer(); })
        .then(ab => this.ctx.decodeAudioData(ab));
      this.map.set(file, p);
      p.catch(() => this.map.delete(file));
    }
    return this.map.get(file);
  }

  /** Starts loading in the background; errors are ignored here and show up when the file is played. */
  preload(files) { for (const f of files) this.get(f).catch(() => {}); }

  release(file) { this.map.delete(file); }

  /** Forgets every file of the given prefix that isn't in keep. */
  prune(keep, prefix = '') {
    for (const f of [...this.map.keys()]) if (f.startsWith(prefix) && !keep.has(f)) this.map.delete(f);
  }

  get size() { return this.map.size; }
}
