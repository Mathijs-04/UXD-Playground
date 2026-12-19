// The mood table: what each setting does to the wall behind the panel. The default (day, clear, outdoors) is the
// static wall exactly; everything else only nudges it, so the wall never changes colour or style, it just shifts a
// little. Tints multiply the finished colour; keep them within about 25 % of 1. Rules: STYLE.md, "Background".

const mul = (a, b) => a.map((v, i) => v * (Array.isArray(b) ? b[i] : b));

// The light on the stone stays on the left, as on the static wall; only its height changes a little, so the shadows
// in the joints grow longer at dawn and dusk. tint: the whole wall. win: the daylight a window throws indoors.
export const TIMES = {
  dawn:  { keyDir: [-0.82, -0.48, 0.38], tint: [0.90, 0.89, 0.98], win: [0.28, 0.25, 0.28] },
  day:   { keyDir: [-0.80, -0.50, 0.45], tint: [1.00, 1.00, 1.00], win: [0.42, 0.39, 0.33] },
  dusk:  { keyDir: [-0.84, -0.46, 0.34], tint: [1.00, 0.88, 0.78], win: [0.36, 0.24, 0.14] },
  night: { keyDir: [-0.80, -0.50, 0.45], tint: [0.72, 0.78, 0.94], win: [0.08, 0.10, 0.15] },
};

// what each weather adds: wet stone, running water, haze, frost, flakes; win dims the window's light
export const WEATHER = {
  clear: { tint: [1, 1, 1],          win: 1 },
  fog:   { tint: [0.94, 0.96, 1.0],  win: 0.7,  fog: 1 },
  rain:  { tint: [0.90, 0.93, 0.98], win: 0.6,  wet: 1, rain: 1 },
  storm: { tint: [0.82, 0.86, 0.95], win: 0.45, wet: 1, rain: 1 },
  snow:  { tint: [0.96, 0.99, 1.05], win: 0.9,  frost: 1, snow: 1 },
};

const CANDLE = { dawn: 0.55, day: 0.25, dusk: 0.6, night: 1 };
const DARK_SKY = { fog: 0.1, rain: 0.1, storm: 0.15 };

/** The target for these settings. `L` is the location from catalog.js. */
export function sceneFor(s, L) {
  const underground = !!L.timeless;
  const inside = !!(L.indoor || s.inside) && !underground;
  const T = TIMES[s.time] ?? TIMES.day, W = WEATHER[s.weather] ?? WEATHER.clear;
  const threat = Math.pow(s.threat, 1.2), eerie = s.eerie;

  let tint = mul(T.tint, W.tint);
  let glow = 1, flicker = s.time === 'night' ? 0.03 : 0.015;      // the torch glow breathes a little
  if (inside) { glow = 1.03; flicker += 0.01; }
  if (underground) { tint = [0.80, 0.77, 0.76]; flicker = 0.05; }
  tint = mul(tint, 1 - 0.15 * threat);

  // the candles on the panel's top edge: how much their light counts, on the panel and the wall. Barely by day, more
  // at dawn and dusk, most at night, when they're the panel's main light; more indoors and underground, and a little
  // more under a dark sky.
  let candle = CANDLE[s.time] ?? CANDLE.day;
  if (inside) candle = Math.max(candle, 0.6);
  if (underground) candle = 1;
  candle = Math.min(1, candle + (underground ? 0 : DARK_SKY[s.weather] ?? 0));

  return {
    keyDir: underground ? TIMES.day.keyDir : T.keyDir,
    amb: 0.18, glow, flicker, tint,
    win: inside ? 1 : 0,
    winCol: mul(T.win, W.win),
    wet: W.wet ?? 0, rain: underground ? 0 : W.rain ?? 0,
    fog: underground ? 0 : (W.fog ?? 0) * (inside ? 0.3 : 1),
    frost: W.frost ?? 0, snow: underground ? 0 : W.snow ?? 0,
    threat, eerie, candle,
    fogCol: mul([0.055, 0.043, 0.034], tint),      // the wall's own warm grey, a little lighter
  };
}

// The air round the candles on the panel's top edge. Indoors and underground it's still: the flames stand straight
// and only flicker. Outdoors a draught leans them a little, more as the weather worsens and on open heights and
// shores; rain brings small gusts, storm and snow stronger ones. Eeriness pales them a little. Subtle, like the wall.
const WIND = { clear: 0.2, fog: 0.1, rain: 0.5, storm: 1, snow: 0.7 };
const EXPOSED = { mountains: 0.25, coast: 0.2, desert: 0.1, plains: 0.1 };
export function airFor(s, L) {
  const pale = Math.round(Math.min(1, s.eerie) * 20) / 20;
  if (L.timeless || L.indoor || s.inside) return { kind: 'still', lean: 0, pale };
  const loc = EXPOSED[s.loc] ?? 0;
  const w = Math.min(1, (WIND[s.weather] ?? 0.2) + loc);
  return { kind: w >= 0.65 ? 'gale' : w >= 0.4 ? 'breeze' : 'still', lean: Math.round(w * 9), pale };
}
