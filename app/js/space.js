// Acoustic spaces: reverb impulse responses generated in code (no files, no licences).
// Each is decaying noise whose high end dies faster (damping), with a few early reflections and, for some, echoes.

// decay: seconds to fade by 60 dB. predelay: gap before the first reflection. damp: brightness of the tail (Hz).
// level: return level. early: [seconds, gain] reflections. echoes: [seconds, gain] repeats of the whole onset.
export const SPACES = {
  open:   { label: 'Open',   decay: 0.9, predelay: 0.010, damp: 6000, level: 0.45, early: [[0.012, 0.2], [0.023, 0.12]] },
  forest: { label: 'Forest', decay: 1.6, predelay: 0.015, damp: 3800, level: 0.75, early: [[0.011, 0.25], [0.019, 0.2], [0.031, 0.15], [0.043, 0.1]] },
  marsh:  { label: 'Marsh',  decay: 1.1, predelay: 0.012, damp: 2800, level: 0.55, early: [[0.015, 0.15]] },
  valley: { label: 'Valley', decay: 2.0, predelay: 0.020, damp: 5000, level: 0.8, early: [[0.03, 0.15]], echoes: [[0.42, 0.45], [0.84, 0.2], [1.26, 0.08]] },
  street: { label: 'Street', decay: 1.0, predelay: 0.008, damp: 7000, level: 0.65, early: [[0.009, 0.3], [0.017, 0.2]], echoes: [[0.09, 0.35], [0.18, 0.12]] },
  room:   { label: 'Room',   decay: 0.55, predelay: 0.004, damp: 6000, level: 0.6, early: [[0.004, 0.4], [0.007, 0.3], [0.011, 0.25], [0.016, 0.2], [0.022, 0.12]] },
  hall:   { label: 'Hall',   decay: 2.8, predelay: 0.025, damp: 9000, level: 0.9, early: [[0.021, 0.3], [0.034, 0.25], [0.047, 0.2], [0.063, 0.15]] },
  cave:   { label: 'Cave',   decay: 3.8, predelay: 0.030, damp: 2600, level: 1.0, early: [[0.019, 0.4], [0.031, 0.35], [0.052, 0.3], [0.077, 0.2], [0.11, 0.15]] },
};

/** Eeriness lengthens the tail, in 4 steps so a slider drag doesn't rebuild the reverb constantly. */
export const eerieStep = eerie => Math.round(Math.min(1, Math.max(0, eerie)) * 3) / 3;
export const decayFor = (spec, eerie) => spec.decay * (1 + 0.5 * eerieStep(eerie));
/** Eeriness also makes one-shots wetter. */
export const wetBoost = eerie => 1 + 0.7 * eerie;

/** Builds a stereo impulse response. Returns [left, right] Float32Arrays. */
export function impulse(spec, sampleRate, eerie = 0, rng = Math.random) {
  const T60 = decayFor(spec, eerie), sr = sampleRate;
  const echoEnd = Math.max(0, ...(spec.echoes ?? []).map(e => e[0]));
  const n = Math.ceil((spec.predelay + T60 * 1.1 + echoEnd) * sr);
  const pre = Math.round(spec.predelay * sr), onset = Math.round(0.25 * sr);
  const out = [new Float32Array(n), new Float32Array(n)];
  for (let c = 0; c < 2; c++) {
    const y = out[c];
    let lp = 0;
    for (let i = pre; i < n; i++) {
      const t = (i - pre) / sr;
      const env = Math.exp(-6.91 * t / T60) * Math.min(1, t / 0.012);                // 60 dB over T60, 12 ms swell
      const fc = Math.max(300, spec.damp * Math.exp(-1.5 * t / T60));                 // highs die first
      const a = Math.exp(-2 * Math.PI * fc / sr);
      lp = (1 - a) * (rng() * 2 - 1) + a * lp;
      y[i] = lp * env * 2.5;
    }
    spec.early.forEach(([t, g], k) => {                                               // reflections, offset per side
      const i = pre + Math.round((t + (c ? 0.0013 * (k % 3) : 0)) * sr);
      if (i < n) y[i] += g * (k % 2 ? -1 : 1);
    });
    for (const [t, g] of spec.echoes ?? []) {                                         // whole-onset repeats
      const d = Math.round(t * sr) + (c ? Math.round(0.004 * sr) : 0);
      for (let i = 0; i < onset && i + d < n; i++) y[i + d] += g * y[i];
    }
  }
  return out;
}

/** Inside: the outside world is heard through walls. */
export const SHELTER = { lowpassHz: 900, gainDb: -6 };
