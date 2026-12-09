// The panel's own sounds: stone keys, brass sockets, dial ticks, the iron bolt and the seal. They are synthesised by
// tools/ui-sounds/render.py into ui/sfx/ (several variants of each) and played here, on their own small audio
// context, so they work while the soundscape is stopped too. They follow the panel's volume knob, and are silent
// whenever `muted()` says so (the page mutes them while the soundscape plays).

// name: number of variants, and a level trim in dB (the files are already levelled; this is for fine-tuning by ear)
export const SOUNDS = {
  key: [4, 0], socket: [4, 0], arrow: [3, 0], tick: [4, 0],
  'bolt-in': [3, 0], 'bolt-out': [3, 0], 'seal-play': [2, 0],
};

export function createSfx({ base = 'ui/sfx/', muted = () => false } = {}) {
  const ctx = new AudioContext({ latencyHint: 'interactive' });
  const out = ctx.createGain(); out.connect(ctx.destination);
  const buffers = {}, last = {};
  // Decoding needs no user gesture, so everything is ready before the first press; the context itself starts
  // (resumes) on the first press, as browsers require.
  const ready = Promise.all(Object.entries(SOUNDS).flatMap(([name, [n]]) => Array.from({ length: n }, (_, i) =>
    fetch(`${base}${name}-${i + 1}.ogg`).then(r => r.arrayBuffer()).then(b => ctx.decodeAudioData(b))
      .then(buf => { (buffers[name] ??= [])[i] = buf; }).catch(e => console.warn('sfx:', name, e)))));

  function start(name, { pan = 0, rate = 1, gainDb = 0 } = {}) {
    const list = buffers[name]?.filter(Boolean);
    if (!list?.length) return;
    // a different variant than last time, a hair of pitch and level variation: no two presses quite the same
    let i = Math.floor(Math.random() * list.length);
    if (list.length > 1 && i === last[name]) i = (i + 1) % list.length;
    last[name] = i;
    const src = ctx.createBufferSource(), g = ctx.createGain(), p = ctx.createStereoPanner();
    src.buffer = list[i];
    src.playbackRate.value = rate * (1 + (Math.random() - 0.5) * 0.04);
    g.gain.value = Math.pow(10, (gainDb + SOUNDS[name][1] + (Math.random() - 0.5) * 1.5) / 20);
    p.pan.value = Math.max(-1, Math.min(1, pan));
    src.connect(g); g.connect(p); p.connect(out);
    src.start();
  }

  return {
    ready,
    /** Play a sound. pan: -1 (left) .. 1 (right); rate: pitch (1 = as made); gainDb: louder or quieter. */
    play(name, opts = {}) {
      if (muted()) return;
      if (ctx.state === 'running') start(name, opts);
      else ctx.resume().then(() => start(name, opts));
    },
    /** Pan for an element: where it sits across the panel, kept narrow (the panel isn't a wide stage). */
    panOf(el) {
      const r = el.getBoundingClientRect(), p = el.closest('.panel').getBoundingClientRect();
      return ((r.left + r.width / 2 - p.left) / p.width - 0.5) * 0.6;
    },
    setVolume(v) { out.gain.setTargetAtTime(v, ctx.currentTime, 0.02); },
  };
}
