// The mood table: what the light on the wall does for each setting. Plain numbers, so it's easy to tune by eye.
// Directions are in screen terms (x right, y down, z toward you) and always come from the top left, like the light
// baked into the panel. Colours are light, not paint: they multiply the stone. See docs/BACKGROUND-PLAN.md.

const mul = (a, b) => a.map((v, i) => v * (Array.isArray(b) ? b[i] : b));
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

// sun or moon, and the sky's own light
export const TIMES = {
  dawn:  { keyDir: [-0.80, -0.42, 0.30], keyCol: [0.95, 0.68, 0.66], amb: [0.12, 0.11, 0.15], fog: 0.12 },
  day:   { keyDir: [-0.55, -0.72, 0.48], keyCol: [1.00, 0.92, 0.80], amb: [0.15, 0.15, 0.16], fog: 0 },
  dusk:  { keyDir: [-0.88, -0.30, 0.22], keyCol: [1.05, 0.50, 0.20], amb: [0.09, 0.07, 0.09], fog: 0.04 },
  night: { keyDir: [-0.45, -0.78, 0.52], keyCol: [0.30, 0.40, 0.62], amb: [0.035, 0.045, 0.075], fog: 0 },
};

// what each weather does to that light
export const WEATHER = {
  clear: { key: 1,    amb: 1,    tint: [1, 1, 1] },
  fog:   { key: 0.45, amb: 1.35, tint: [0.95, 0.98, 1.02], fog: 0.62, winSoft: 0.12 },
  rain:  { key: 0.45, amb: 0.9,  tint: [0.88, 0.95, 1.05], wet: 1, rain: 1 },
  storm: { key: 0.28, amb: 0.7,  tint: [0.82, 0.9, 1.08], wet: 1, rain: 1.3 },
  snow:  { key: 0.7,  amb: 1.3,  tint: [0.86, 0.93, 1.06], frost: 1, snow: 1 },
};

const TORCH = [1.0, 0.6, 0.32];      // a warm flame, off to the lower left
const GHOST_FLAME = [0.35, 0.85, 0.6];

/** The target light for these settings. `L` is the location from catalog.js. */
export function sceneFor(s, L) {
  const underground = !!L.timeless;
  const inside = !!(L.indoor || s.inside);
  const T = TIMES[s.time] ?? TIMES.day, W = WEATHER[s.weather] ?? WEATHER.clear;

  let keyCol = mul(mul(T.keyCol, W.key), W.tint);
  let amb = mul(mul(T.amb, W.amb), W.tint);
  let torch = s.time === 'night' ? 0.7 : s.time === 'dusk' ? 0.3 : 0;      // someone has lit a torch
  let flicker = 0.08;

  if (inside) {                       // the sky only comes in through the window; a fire burns inside
    keyCol = mul(keyCol, 0.95);
    amb = mul(amb, 0.4);
    torch = Math.max(torch, 1.0) + (s.time === 'night' ? 0.5 : 0);
  }
  if (underground) {                  // no sky at all: one torch, and the dark
    keyCol = [0, 0, 0];
    amb = [0.018, 0.018, 0.022];
    torch = 2.2; flicker = 0.16;
  }

  const threat = Math.pow(s.threat, 1.2), eerie = s.eerie;
  keyCol = mul(keyCol, 1 - 0.3 * threat);
  amb = mul(amb, 1 - 0.3 * threat);
  const torchCol = mul(mix(TORCH, GHOST_FLAME, Math.min(eerie * 0.9, 0.75)), torch);
  const fog = underground ? 0.15 * (W.fog ? 0 : 1) : Math.max(T.fog, W.fog ?? 0) * (inside ? 0.25 : 1);

  return {
    keyDir: T.keyDir, keyCol, amb,
    win: inside && !underground ? 1 : 0,
    winSoft: (W.winSoft ?? 0.012) + (s.time === 'night' ? 0.02 : s.time === 'dawn' ? 0.01 : 0),
    torchCol, torchFlicker: flicker + 0.1 * threat,
    wet: W.wet ?? 0, rain: underground ? 0 : W.rain ?? 0, fog,
    frost: W.frost ?? 0, snow: underground ? 0 : W.snow ?? 0,
    threat, eerie,
    fogCol: mix(mul(amb, 1.7), mul(keyCol, 0.16), 0.4).map((v, i) => v + mul(torchCol, 0.05)[i]),
    threatCol: [1.3, 0.1, 0.03],
    exposure: 1,
  };
}
