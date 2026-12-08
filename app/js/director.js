// Decides what plays. No audio code here, so every rule can be tested in Node (tests/director.test.js).
// Settings: { loc, time, weather, threat, eerie, inside, activity, base }
//   threat, eerie: 0-1. inside: the listener shelters indoors (outdoor locations). activity: 0-2, one-shot rate.
//   base: a base loop id chosen by hand, or null for automatic.
import { LOOPS, SHOTS, LOCATIONS, WEATHER, TIMES } from './catalog.js';

export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const gauss = (x, mu, s) => Math.exp(-((x - mu) ** 2) / (2 * s * s));

export function pickWeighted(items, weightFn, rng = Math.random) {
  const ws = items.map(weightFn), total = ws.reduce((a, b) => a + b, 0);
  if (!items.length) return null;
  if (total <= 0) return items[Math.floor(rng() * items.length)];
  let r = rng() * total;
  for (let i = 0; i < items.length; i++) { r -= ws[i]; if (r <= 0) return items[i]; }
  return items[items.length - 1];
}

// ---------------------------------------------------------------- settings
export const DEFAULTS = { loc: 'forest', time: 'day', weather: 'clear', threat: 0, eerie: 0, inside: false, activity: 1, base: null };

/** Fills in defaults and corrects settings the location doesn't allow (for example snow on the coast). */
export function normalize(s) {
  const out = { ...DEFAULTS, ...s };
  const L = LOCATIONS[out.loc] ?? LOCATIONS[DEFAULTS.loc];
  if (!LOCATIONS[out.loc]) out.loc = DEFAULTS.loc;
  if (!TIMES.includes(out.time)) out.time = DEFAULTS.time;
  if (!L.weathers.includes(out.weather)) out.weather = 'clear';
  out.threat = clamp(+out.threat || 0, 0, 1); out.eerie = clamp(+out.eerie || 0, 0, 1);
  out.activity = clamp(out.activity ?? 1, 0, 2);
  if (out.base && !L.base.includes(out.base)) out.base = null;
  return out;
}

/** Is the listener inside? Taverns, castles and dungeons always are; elsewhere it's the Inside toggle. */
export const isInside = s => !!(LOCATIONS[s.loc].indoor || s.inside);
/** Time of day used for filtering: underground has none. */
const timeOk = (s, times) => LOCATIONS[s.loc].timeless || times.includes(s.time);

// ---------------------------------------------------------------- loops
const NEAR = { dawn: ['day', 'night'], day: ['dawn', 'dusk'], dusk: ['night', 'day'], night: ['dusk', 'dawn'] };
export const BASE_TOLERANCE = 0.45;   // how far a base loop's mood may be from the settings before it's swapped
const moodDist = (id, s) => Math.hypot(LOOPS[id].threat - s.threat, LOOPS[id].eerie - s.eerie);

/** Base loops that may play now: right location, weather and time (or the nearest time that has one). */
export function baseCandidates(s) {
  const L = LOCATIONS[s.loc];
  let pool = L.base.filter(id => !LOOPS[id].weather || LOOPS[id].weather.includes(s.weather));
  const forWeather = pool.filter(id => LOOPS[id].weather);       // a loop made for this weather wins (stormy sea)
  if (forWeather.length) pool = forWeather;
  if (L.timeless) return pool;
  for (const t of [s.time, ...NEAR[s.time]]) {
    const fit = pool.filter(id => LOOPS[id].time.includes(t));
    if (fit.length) return fit;
  }
  return pool;
}

export function chooseBase(s, current = null, rng = Math.random) {
  const pool = baseCandidates(s);
  if (s.base && LOCATIONS[s.loc].base.includes(s.base)) return s.base;
  if (current && pool.includes(current) && moodDist(current, s) <= BASE_TOLERANCE) return current;
  // Random: every variant that fits the time and weather can come up, with a slight lean toward the mood.
  // When the current loop is being replaced, it isn't picked again.
  const fresh = pool.filter(id => id !== current);
  return pickWeighted(fresh.length ? fresh : pool, id => 0.6 + 0.4 * gauss(moodDist(id, s), 0, 0.3), rng);
}

/** An extra may play if it fits the time and isn't scarier than the settings (by more than 0.2). */
export function extraCandidates(s, base) {
  const L = LOCATIONS[s.loc];
  return L.extras.filter(id => id !== base && timeOk(s, LOOPS[id].time)
    && LOOPS[id].threat - s.threat <= 0.2 && LOOPS[id].eerie - s.eerie <= 0.2);
}

export function weatherLayers(s) {
  const W = WEATHER[s.weather], L = LOCATIONS[s.loc];
  const pick = m => m ? (m[s.time] ?? m.all ?? []) : null;
  if (isInside(s) && W.inside) return pick(W.inside);
  if (L.weatherLayers && s.weather in L.weatherLayers) return L.weatherLayers[s.weather];
  return pick(W.layers) ?? [];
}

export const droneGainDb = eerie => eerie < 0.3 ? null : -20 + 16 * (eerie - 0.3) / 0.7;

/**
 * The loops that should play. Returns { base, layers: [{ id, slot, gainDb }], space: { out, in } }.
 * current: { base, extra } now playing, so loops that still fit are kept. reroll: choose base and extra again.
 */
export function planLoops(settings, current = {}, rng = Math.random, reroll = false) {
  const s = normalize(settings), L = LOCATIONS[s.loc];
  const base = chooseBase(s, reroll ? null : current.base, rng);
  const layers = [{ id: base, slot: 'base', gainDb: 0 }];
  const used = new Set([base]);
  const add = (id, slot, gainDb) => { if (id && !used.has(id)) { used.add(id); layers.push({ id, slot, gainDb }); } };

  const extras = extraCandidates(s, base);
  let extra = null;
  const keepNone = current.extra === null && L.extraChance < 1;              // 'no extra' was a choice; keep it
  if (!reroll && (keepNone || extras.includes(current.extra))) extra = current.extra;
  else if (extras.length && rng() < L.extraChance) extra = pickWeighted(extras, id => 0.2 + gauss(moodDist(id, s), 0, 0.3), rng);
  if (extra && !extras.includes(extra)) extra = null;
  add(extra, 'extra', L.extraGainDb ?? -8);

  for (const id of weatherLayers(s)) add(id, 'weather', WEATHER[s.weather].gainDb ?? 0);
  const quietWeather = ['clear', 'fog'].includes(s.weather);
  if (L.crickets && quietWeather && ['dusk', 'night'].includes(s.time)) add('crickets', 'time', s.time === 'dusk' ? -6 : -2);
  const drone = droneGainDb(s.eerie);
  if (drone !== null) add('dark-drone', 'eerie', drone);

  return { base, extra, layers, space: { out: L.space.out, in: LOOPS[base].space ?? L.space.in } };
}

// ---------------------------------------------------------------- one-shots
/** One-shots per minute for each kind. */
export function rates(settings) {
  const s = normalize(settings), L = LOCATIONS[s.loc], r = L.rates, a = s.activity;
  const timeF = L.timeless ? 1 : { dawn: 1.4, day: 1, dusk: 0.9, night: 0.7 }[s.time];
  const weatherF = { clear: 1, fog: 0.8, rain: 0.6, storm: 0.3, snow: 0.4 }[s.weather];
  return {
    wildlife: a * r.wildlife * timeF * weatherF * (1 - 0.5 * s.threat),          // animals hide a little as Threat rises
    nature:   a * r.nature * (0.6 + 1.2 * s.threat),                              // rustles and twigs: something moves
    people:   a * r.people * (s.time === 'night' && !L.indoor ? 0.4 : 1),
    weather:  a * (r.weather + (s.weather === 'storm' ? 1.6 : s.weather === 'snow' ? 0.6 : 0)),
    monster:  s.threat < 0.15 ? 0 : a * (0.15 + 1.45 * (s.threat - 0.15) / 0.85),
    eerie:    s.eerie < 0.2 ? 0 : a * (0.1 + 1.4 * (s.eerie - 0.2) / 0.8),
  };
}

/** Where a sound is heard from: 'in' (with the listener) or 'out' (outside, muffled when the listener is inside). */
export function sideOf(id, s) {
  const d = SHOTS[id];
  if (LOCATIONS[s.loc].indoor) return d.kind === 'weather' ? 'out' : 'in';
  return s.inside && d.where !== 'out' ? 'in' : 'out';
}

/** Can this one-shot play under these settings (ignoring how recently it played)? */
export function shotAllowed(id, s) {
  const d = SHOTS[id], inside = isInside(s);
  if (!d.loc.includes(s.loc) || !timeOk(s, d.time)) return false;
  if (d.weather && !d.weather.includes(s.weather)) return false;
  if (d.where === 'in' && !inside) return false;
  if (d.kind === 'monster' && s.threat < d.threat - 0.2) return false;
  if (d.kind === 'eerie' && s.eerie < d.eerie - 0.2) return false;
  return true;
}

/** Typical monster distance for a Threat level: about 0.87 at 0.2, 0.6 at 0.5, 0.24 at 0.9. */
export const monsterMean = threat => clamp(1.05 - 0.9 * threat, 0.15, 0.95);

/** How likely a monster with this distance range is at this Threat: a close snarl is rare when Threat is low. */
function rangeFit(dist, threat) {
  const m = monsterMean(threat), nearest = clamp(m, dist[0], dist[1]);
  return gauss(nearest, m, 0.2);
}

const normal = rng => { let u = 0, v = 0; while (!u) u = rng(); while (!v) v = rng(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };

export function distanceFor(id, s, rng = Math.random) {
  const d = SHOTS[id], [lo, hi] = d.dist;
  if (d.kind === 'monster') return clamp(monsterMean(s.threat) + normal(rng) * 0.12, lo, hi);
  return lo + rng() * (hi - lo);
}

/** Weight of a one-shot within its kind. */
function shotWeight(id, s) {
  const d = SHOTS[id];
  let w = d.w * (d.timeW?.[s.time] ?? 1);
  if (d.kind === 'monster') w *= (0.2 + gauss(d.threat, s.threat, 0.3)) * rangeFit(d.dist, s.threat);
  if (d.kind === 'eerie') w *= 0.2 + gauss(d.eerie, s.eerie, 0.3);
  if (d.kind === 'nature') w *= 0.5 + d.threat * s.threat * 3;
  return w;
}

/**
 * Picks the next one-shot. state: { now (s), recent: [group ids, newest last], lastPlayed: {group: time},
 * lastFile: {group: file}, hushUntil (s) }. Returns null when nothing fits.
 * kind: force a kind (test buttons). Otherwise a kind is drawn by its rate.
 */
export function pickShot(settings, state, rng = Math.random, kind = null) {
  const s = normalize(settings), r = rates(s), now = state.now ?? 0;
  const ready = id => shotAllowed(id, s) && !(now - (state.lastPlayed?.[id] ?? -1e9) < SHOTS[id].gap && !kind);
  const byKind = {};
  for (const id of Object.keys(SHOTS)) if (ready(id)) (byKind[SHOTS[id].kind] ??= []).push(id);
  if (!kind && now < (state.hushUntil ?? 0)) delete byKind.wildlife;           // wildlife waits during a hush
  let k = kind;
  if (!k) {
    const kinds = Object.keys(byKind).filter(x => r[x] > 0);
    k = pickWeighted(kinds, x => r[x], rng);
  }
  const pool = byKind[k];
  if (!pool?.length) return null;
  const recent = state.recent ?? [];                                       // recently heard: much less likely, not banned
  const id = pickWeighted(pool, x => shotWeight(x, s) * (recent.includes(x) ? 0.15 : 1), rng);
  const files = SHOTS[id].files, last = state.lastFile?.[id];
  const choices = files.length > 1 ? files.filter(f => f !== last) : files;
  const file = choices[Math.floor(rng() * choices.length)];
  const dist = distanceFor(id, s, rng);
  return { id, file, kind: SHOTS[id].kind, dist, side: sideOf(id, s), render: renderDistance(dist, SHOTS[id], rng),
           hush: SHOTS[id].kind === 'monster' ? hushFor(dist) : null };
}

/** Total one-shots per minute, for the scheduler. */
export const totalRate = settings => Object.values(rates(settings)).reduce((a, b) => a + b, 0);

// ---------------------------------------------------------------- distance and hush
/**
 * How a distance (0 = right here, 1 = far) is heard: quieter, duller, more reverb, a softer attack.
 * Returns gainDb, lowpass Hz, dry and wet (reverb send) levels, pan, attack seconds and playback rate.
 */
export function renderDistance(d, def = {}, rng = Math.random) {
  const spread = 0.9 - 0.3 * d;
  return {
    gainDb: -18 * d,
    lowpassHz: Math.round(20000 * Math.pow(0.12, d)),
    dry: 1 - 0.55 * d,
    wet: 0.15 + 0.85 * d,
    pan: def.fixedPan ? 0 : (rng() * 2 - 1) * spread,
    attack: 0.005 + 0.12 * d,
    rate: def.noPitch ? 1 : 0.95 + rng() * 0.1,
  };
}

export const HUSH_MAX_DB = -6;
/** How much wildlife is turned down before a monster at distance d, and for how long. */
export function hushFor(d) {
  return { depthDb: Math.max(HUSH_MAX_DB, -(1.5 + 4.5 * (1 - d))), lead: 3, holdAfter: 8 + 12 * (1 - d), release: 8 };
}
