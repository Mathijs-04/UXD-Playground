// Rules of the music test: which layers play how loud, and when phrases come.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import * as M from '../app/js/music.js';

function seeded(seed = 1) {   // mulberry32: repeatable random numbers
  return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
const steps = Array.from({ length: 101 }, (_, i) => i / 100);

test('every music file named in music.js exists, and every file in Audio/music is used', () => {
  for (const f of M.MUSIC_FILES) assert.ok(fs.existsSync(path.join('Audio', f)), f);
  const onDisk = fs.readdirSync(path.join('Audio', 'music')).filter(f => f.endsWith('.ogg')).map(f => `music/${f}`);
  assert.deepEqual(onDisk.filter(f => !M.MUSIC_FILES.includes(f)), []);
});

test('music off means every layer is silent and no phrases come', () => {
  for (const s of [{}, { threat: 1, eerie: 1 }, { music: false, threat: 0.5 }]) {
    assert.deepEqual(M.musicLayers(s), { calm: M.SILENT, tense: M.SILENT, eerie: M.SILENT });
    assert.deepEqual(M.phraseRates(s), { calm: 0, tense: 0, eerie: 0 });
    assert.equal(M.nextPhrase(s, {}, seeded()), null);
    assert.equal(M.phraseDelay(s, {}, seeded()), null);
  }
});

test('the calm bed is always on while music is on, a little quieter as the mood darkens', () => {
  for (const threat of steps) for (const eerie of [0, 0.5, 1]) {
    const g = M.musicLayers({ music: true, threat, eerie }).calm;
    assert.ok(g > -6 && g <= 0, `${threat}, ${eerie}: ${g}`);
  }
  assert.ok(M.musicLayers({ music: true, threat: 1 }).calm < M.musicLayers({ music: true }).calm);
});

test('the tense layer only gets louder as Threat rises, silent below 0.25', () => {
  let prev = M.SILENT;
  for (const threat of steps) {
    const g = M.musicLayers({ music: true, threat }).tense;
    if (threat <= 0.25) assert.equal(g, M.SILENT, `threat ${threat}`);
    assert.ok(g >= prev, `threat ${threat}: ${g} < ${prev}`);
    prev = g;
  }
  assert.equal(M.musicLayers({ music: true, threat: 1 }).tense, 0);
  assert.equal(M.musicLayers({ music: true, threat: 1, eerie: 0 }).eerie, M.SILENT);
});

test('the eerie layer only gets louder as Eeriness rises, silent below 0.25', () => {
  let prev = M.SILENT;
  for (const eerie of steps) {
    const g = M.musicLayers({ music: true, eerie }).eerie;
    if (eerie <= 0.25) assert.equal(g, M.SILENT, `eerie ${eerie}`);
    assert.ok(g >= prev, `eerie ${eerie}: ${g} < ${prev}`);
    prev = g;
  }
  assert.equal(M.musicLayers({ music: true, eerie: 1 }).eerie, 0);
});

test('no calm phrases above Threat 0.7; tense hits only above 0.4, eerie bells only above Eeriness 0.3', () => {
  const rng = seeded(5);
  for (const threat of steps) for (const eerie of [0, 0.3, 0.6, 1]) {
    const s = { music: true, threat, eerie }, r = M.phraseRates(s);
    if (threat > 0.7) assert.equal(r.calm, 0, `calm at threat ${threat}`);
    if (threat <= 0.4) assert.equal(r.tense, 0, `tense at threat ${threat}`);
    if (eerie <= 0.3) assert.equal(r.eerie, 0, `eerie at ${eerie}`);
    for (let i = 0; i < 20; i++) {
      const p = M.nextPhrase(s, {}, rng);
      if (threat > 0.7) assert.notEqual(p?.pool, 'calm', `calm phrase at threat ${threat}`);
      if (p) assert.equal(M.poolOf(p.id), p.pool);
    }
  }
});

test('calm phrases about 1.5 per minute at rest, fewer as Threat rises, a little sparser at night', () => {
  assert.equal(M.phraseRates({ music: true }).calm, 1.5);
  assert.ok(M.phraseRates({ music: true, threat: 0.5 }).calm < M.phraseRates({ music: true, threat: 0.2 }).calm);
  const day = M.phraseRates({ music: true, threat: 0.6, eerie: 0.6 }), night = M.phraseRates({ music: true, threat: 0.6, eerie: 0.6, time: 'night' });
  for (const k of Object.keys(day)) assert.ok(night[k] < day[k], k);
});

test('pickPhrase never repeats the last phrase, and prefers ones not heard recently', () => {
  const rng = seeded(11);
  for (const pool of Object.keys(M.POOLS)) {
    let last = null; const recent = [];
    for (let i = 0; i < 500; i++) {
      const id = M.pickPhrase(pool, { last, recent }, rng);
      assert.ok(M.POOLS[pool].ids.includes(id));
      assert.notEqual(id, last, `${pool} repeated ${id}`);
      last = id; recent.push(id); if (recent.length > 4) recent.shift();
    }
  }
  const ids = M.POOLS.calm.ids, recent = ids.slice(0, 4), counts = {};
  for (let i = 0; i < 4000; i++) { const id = M.pickPhrase('calm', { last: ids[7], recent }, rng); counts[id] = (counts[id] ?? 0) + 1; }
  assert.ok(counts[ids[4]] > 3 * counts[ids[0]], JSON.stringify(counts));
});

test('one phrase at a time, at least 8 s apart', () => {
  const rng = seeded(2);
  for (let i = 0; i < 500; i++) {
    const now = 100, busyUntil = now + rng() * 15;
    const d = M.phraseDelay({ music: true, threat: rng(), eerie: rng() }, { now, busyUntil }, rng);
    if (d !== null) assert.ok(now + d >= busyUntil + M.PHRASE_GAP - 1e-9, `${d}`);
  }
});
