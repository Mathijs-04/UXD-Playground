// The music test (docs/MUSIC-TEST-PLAN.md): which music layers play how loud, and when a phrase plays.
// No audio code here, so every rule can be tested in Node (tests/music.test.js). The sound is in engine.js.
// The music follows the mood (Threat, Eeriness) and a little the time of day; location and weather don't choose it.
// Files are made by tools/music/render.py: everything in D minor, no beat, so any piece fits with any other.
import { clamp, pickWeighted } from './director.js';

export const SILENT = -Infinity;

/** Looping layers. trimDb sets how loud each sits at full strength; all files are -23 LUFS. */
export const LAYERS = {
  calm:  { file: 'music/calm-bed.ogg',    trimDb: 0 },     // always on while music is on
  tense: { file: 'music/tense-layer.ogg', trimDb: -2 },
  eerie: { file: 'music/eerie-layer.ogg', trimDb: -6 },
};

/** Phrases, scattered at random. trimDb: phrases are -18 LUFS in their loudest 0.4 s, so they need pulling down. */
const range = (name, n) => Array.from({ length: n }, (_, i) => `${name}-${i + 1}`);
export const POOLS = {
  calm:  { ids: range('calm-phrase', 8), trimDb: -6 },
  tense: { ids: range('tense-hit', 3),   trimDb: -5 },
  eerie: { ids: range('eerie-bell', 5),  trimDb: -9 },
};
export const phraseFile = id => `music/${id}.ogg`;
export const poolOf = id => Object.keys(POOLS).find(p => POOLS[p].ids.includes(id)) ?? null;

/** Every file the music uses. */
export const MUSIC_FILES = [...Object.values(LAYERS).map(l => l.file), ...Object.values(POOLS).flatMap(p => p.ids.map(phraseFile))];

export const PHRASE_GAP = 8;        // seconds of quiet between the end of one phrase and the start of the next, at least
export const FADE_S = 4;            // music on and off
export const GLIDE_S = 3;           // time constant of layer changes, so tension builds instead of switching
export const DUCK_DB = -3;          // under a close monster (the hush) or thunder

export const musicOn = s => !!s?.music;

/** 0 below `from`, rising to 1 at 1; in dB, with -Infinity for silence. The curve starts gently. */
function rise(x, from) {
  if (x <= from) return SILENT;
  const g = ((x - from) / (1 - from)) ** 1.5;
  return 20 * Math.log10(g);
}

/** Gain in dB for each layer (without its trimDb). SILENT when it shouldn't sound at all. */
export function musicLayers(settings) {
  const s = settings ?? {};
  if (!musicOn(s)) return { calm: SILENT, tense: SILENT, eerie: SILENT };
  const threat = clamp(+s.threat || 0, 0, 1), eerie = clamp(+s.eerie || 0, 0, 1);
  return {
    calm: -Math.min(5, 3 * threat + 3 * eerie),       // always on, a little quieter as the mood darkens
    tense: rise(threat, 0.25),
    eerie: rise(eerie, 0.25),
  };
}

/** Phrases per minute for each pool. */
export function phraseRates(settings) {
  const s = settings ?? {};
  if (!musicOn(s)) return { calm: 0, tense: 0, eerie: 0 };
  const threat = clamp(+s.threat || 0, 0, 1), eerie = clamp(+s.eerie || 0, 0, 1);
  const night = s.time === 'night' ? 0.75 : 1;                                        // a little sparser at night
  return {
    calm:  threat > 0.7 ? 0 : night * 1.5 * (1 - threat / 0.7) * (1 - 0.5 * eerie),
    tense: threat <= 0.4 ? 0 : night * (0.3 + 0.9 * (threat - 0.4) / 0.6),
    eerie: eerie <= 0.3 ? 0 : night * (0.3 + 1.0 * (eerie - 0.3) / 0.7),
  };
}

/**
 * A phrase from the pool: never the one heard last, and less likely if heard recently.
 * pool: a pool name or a list of ids. state: { last, recent: [ids, newest last] }.
 */
export function pickPhrase(pool, state = {}, rng = Math.random) {
  const ids = Array.isArray(pool) ? pool : POOLS[pool]?.ids ?? [];
  const choices = ids.length > 1 ? ids.filter(id => id !== state.last) : ids;
  const recent = state.recent ?? [];
  return pickWeighted(choices, id => recent.includes(id) ? 0.2 : 1, rng);
}

/** The next phrase: a pool drawn by its rate, then a phrase from it. Null when no pool may play. */
export function nextPhrase(settings, state = {}, rng = Math.random) {
  const r = phraseRates(settings);
  const pools = Object.keys(r).filter(p => r[p] > 0);
  if (!pools.length) return null;
  const pool = pickWeighted(pools, p => r[p], rng);
  return { pool, id: pickPhrase(pool, state, rng) };
}

/**
 * Seconds from now until the next phrase may start. At most one phrase plays at a time:
 * never before the current one ends (busyUntil) plus PHRASE_GAP. state: { now, busyUntil } in seconds.
 * Returns null when no phrases should play at these settings.
 */
export function phraseDelay(settings, state = {}, rng = Math.random) {
  const total = Object.values(phraseRates(settings)).reduce((a, b) => a + b, 0);
  if (total <= 0) return null;
  const now = state.now ?? 0, earliest = Math.max(0, (state.busyUntil ?? -Infinity) + PHRASE_GAP - now);
  const wait = -Math.log(1 - rng()) * 60 / total;                                      // random, about `total` per minute
  return Math.max(earliest, wait);
}
