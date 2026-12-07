// Checks the catalog against the files in Audio/ and against itself.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { LOOPS, SHOTS, LOCATIONS, WEATHER, TIMES, WEATHERS } from '../app/js/catalog.js';
import { baseCandidates, normalize } from '../app/js/director.js';

const AUDIO = path.resolve('Audio');
const onDisk = dir => fs.readdirSync(dir, { recursive: true }).filter(f => f.endsWith('.ogg')).map(f => f.replaceAll('\\', '/'));
const KINDS = ['wildlife', 'monster', 'nature', 'eerie', 'weather', 'people'];

test('every catalog file exists', () => {
  for (const [id, l] of Object.entries(LOOPS)) assert.ok(fs.existsSync(path.join(AUDIO, l.file)), `${id}: ${l.file}`);
  for (const [id, s] of Object.entries(SHOTS)) for (const f of s.files) assert.ok(fs.existsSync(path.join(AUDIO, f)), `${id}: ${f}`);
});

test('every file in Audio/ is in the catalog', () => {
  const used = new Set([...Object.values(LOOPS).map(l => l.file), ...Object.values(SHOTS).flatMap(s => s.files)]);
  const missing = [...onDisk(path.join(AUDIO, 'loops')).map(f => 'loops/' + f), ...onDisk(path.join(AUDIO, 'oneshots')).map(f => 'oneshots/' + f)]
    .filter(f => !used.has(f));
  assert.deepEqual(missing, []);
});

test('tags are valid', () => {
  for (const [id, l] of Object.entries(LOOPS)) {
    assert.ok(l.time.length && l.time.every(t => TIMES.includes(t)), id);
    for (const k of ['threat', 'eerie', 'wildlife']) assert.ok(l[k] >= 0 && l[k] <= 1, `${id}.${k}`);
  }
  for (const [id, s] of Object.entries(SHOTS)) {
    assert.ok(KINDS.includes(s.kind), `${id}.kind`);
    assert.ok(['in', 'out', 'any'].includes(s.where), `${id}.where`);
    assert.ok(s.loc.length && s.loc.every(l => l in LOCATIONS), `${id}.loc`);
    assert.ok(s.time.every(t => TIMES.includes(t)), `${id}.time`);
    assert.ok(!s.weather || s.weather.every(w => WEATHERS.includes(w)), `${id}.weather`);
    assert.ok(s.dist[0] >= 0 && s.dist[0] <= s.dist[1] && s.dist[1] <= 1, `${id}.dist`);
  }
  for (const [id, L] of Object.entries(LOCATIONS)) {
    for (const b of [...L.base, ...L.extras]) assert.ok(b in LOOPS, `${id}: ${b}`);
    assert.ok(L.weathers.every(w => w in WEATHER), id);
  }
  for (const W of Object.values(WEATHER)) for (const m of [W.layers, W.inside ?? {}]) for (const ids of Object.values(m)) for (const x of ids) assert.ok(x in LOOPS, x);
});

test('every location has a base loop for every time and weather it allows', () => {
  for (const [loc, L] of Object.entries(LOCATIONS)) for (const time of TIMES) for (const weather of L.weathers) {
    const s = normalize({ loc, time, weather });
    assert.ok(baseCandidates(s).length > 0, `${loc} ${time} ${weather}`);
  }
});

test('every location has one-shots of some kind at every time', async () => {
  const { shotAllowed } = await import('../app/js/director.js');
  for (const loc of Object.keys(LOCATIONS)) for (const time of TIMES) {
    const s = normalize({ loc, time });
    assert.ok(Object.keys(SHOTS).some(id => shotAllowed(id, s)), `${loc} ${time}`);
  }
});
