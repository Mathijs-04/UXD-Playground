// Rules of the director: what plays, how far away, how deep the hush.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SHOTS, LOOPS, LOCATIONS, TIMES } from '../app/js/catalog.js';
import * as D from '../app/js/director.js';

function seeded(seed = 1) {   // mulberry32: repeatable random numbers
  return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
const many = (n, fn) => Array.from({ length: n }, (_, i) => fn(i));
const mean = xs => xs.reduce((a, b) => a + b, 0) / xs.length;

test('no birds at night, no owls by day', () => {
  for (const time of ['night']) for (const id of ['songbird', 'woodpecker', 'rooster', 'hawk'])
    assert.equal(D.shotAllowed(id, D.normalize({ loc: 'forest', time })), false, `${id} at ${time}`);
  assert.equal(D.shotAllowed('owl', D.normalize({ loc: 'forest', time: 'day' })), false);
});

test('thunder only in a storm', () => {
  for (const weather of ['clear', 'rain', 'fog']) assert.equal(D.shotAllowed('thunder-close', D.normalize({ loc: 'plains', weather })), false);
  assert.equal(D.shotAllowed('thunder-close', D.normalize({ loc: 'plains', weather: 'storm' })), true);
});

test('no monsters below Threat 0.15, more as it rises', () => {
  assert.equal(D.rates({ threat: 0.1 }).monster, 0);
  assert.ok(D.rates({ threat: 0.9 }).monster > D.rates({ threat: 0.4 }).monster);
  assert.equal(D.rates({ eerie: 0.1 }).eerie, 0);
});

test('monsters come closer as Threat rises', () => {
  const rng = seeded(7);
  const avg = threat => mean(many(400, () => D.pickShot({ loc: 'forest', time: 'night', threat }, { now: 0 }, rng, 'monster').dist));
  const low = avg(0.25), mid = avg(0.55), high = avg(0.95);
  assert.ok(low > mid && mid > high, `${low} > ${mid} > ${high}`);
  assert.ok(low > 0.7 && high < 0.45, `${low}, ${high}`);
});

test('a close snarl is rare at low Threat and common at high Threat', () => {
  const rng = seeded(3);
  const share = threat => many(600, () => D.pickShot({ loc: 'forest', time: 'night', threat }, { now: 0 }, rng, 'monster').id)
    .filter(id => id === 'snarl-close').length / 600;
  const mid = share(0.55), high = share(0.95);
  assert.ok(high > 2 * mid && mid < 0.1, `${mid} vs ${high}`);
  assert.equal(share(0.3), 0);
});

test('far-only monsters are rare at high Threat', () => {
  const rng = seeded(17), s = { loc: 'mountains', time: 'night', threat: 1 };
  const ids = many(2000, () => D.pickShot(s, { now: 0 }, rng, 'monster').id);
  assert.ok(ids.filter(id => id === 'wolf-distant').length / 2000 < 0.01);
});

test('every distance stays inside the sound\'s own range', () => {
  const rng = seeded(11);
  for (const id of Object.keys(SHOTS)) for (const threat of [0, 0.5, 1]) {
    const d = D.distanceFor(id, D.normalize({ threat }), rng);
    assert.ok(d >= SHOTS[id].dist[0] && d <= SHOTS[id].dist[1], `${id} ${d}`);
  }
});

test('farther sounds are quieter, duller and wetter', () => {
  const near = D.renderDistance(0.1, {}, seeded()), far = D.renderDistance(0.9, {}, seeded());
  assert.ok(far.gainDb < near.gainDb && far.lowpassHz < near.lowpassHz && far.wet > near.wet && far.dry < near.dry);
});

test('the hush is gentle: never deeper than -6 dB, shallower for far monsters', () => {
  for (const d of [0, 0.3, 0.6, 1]) assert.ok(D.hushFor(d).depthDb >= D.HUSH_MAX_DB);
  assert.ok(D.hushFor(0.9).depthDb > -2.5 && D.hushFor(0.05).depthDb < -5);
  assert.ok(D.hushFor(0.1).holdAfter > D.hushFor(0.9).holdAfter);
});

test('wildlife waits during a hush, other sounds do not', () => {
  const rng = seeded(5), s = { loc: 'forest', time: 'day', threat: 0.5 };
  const kinds = many(300, () => D.pickShot(s, { now: 10, hushUntil: 20 }, rng)?.kind);
  assert.ok(!kinds.includes('wildlife'));
  assert.ok(kinds.some(k => k === 'nature' || k === 'monster'));
});

test('the same group does not come back within its gap', () => {
  const s = { loc: 'coast', time: 'day' };
  const lastPlayed = Object.fromEntries(Object.keys(SHOTS).map(id => [id, 0]));
  for (let i = 0; i < 50; i++) assert.equal(D.pickShot(s, { now: 3, lastPlayed }, seeded(i)), null);
});

test('time picks the base loop; the nearest time is used when none fits', () => {
  const rng = seeded(2);
  for (let i = 0; i < 30; i++) {
    assert.ok(LOOPS[D.planLoops({ loc: 'forest', time: 'night' }, {}, rng).base].time.includes('night'));
    assert.ok(LOOPS[D.planLoops({ loc: 'forest', time: 'day' }, {}, rng).base].time.includes('day'));
  }
  assert.equal(D.planLoops({ loc: 'coast', weather: 'storm' }, {}, rng).base, 'stormy-sea');
  assert.equal(D.planLoops({ loc: 'mountains', weather: 'snow' }, {}, rng).base, 'blizzard');
});

test('a base loop that still fits is kept; one that does not is swapped', () => {
  const rng = seeded(4);
  assert.equal(D.planLoops({ loc: 'forest', time: 'day', threat: 0.2 }, { base: 'forest-pine' }, rng).base, 'forest-pine');
  assert.notEqual(D.planLoops({ loc: 'forest', time: 'night', threat: 0.9, eerie: 0.9 }, { base: 'forest-night' }, rng).base, 'forest-night');
  assert.equal(D.planLoops({ loc: 'tavern', base: 'castle-corridors' }, {}, rng).space.in, 'hall');
});

test('weather layers, inside swaps and crickets', () => {
  const ids = s => D.planLoops(s, {}, seeded(1)).layers.map(l => l.id);
  assert.ok(ids({ loc: 'forest', weather: 'rain' }).includes('light-rain'));
  assert.ok(ids({ loc: 'forest', weather: 'rain', inside: true }).includes('rain-on-roof'));
  assert.ok(!ids({ loc: 'forest', weather: 'rain', inside: true }).includes('light-rain'));
  assert.ok(ids({ loc: 'tavern', weather: 'storm' }).includes('rain-on-roof'));
  assert.ok(ids({ loc: 'plains', time: 'night' }).includes('crickets'));
  assert.ok(!ids({ loc: 'plains', time: 'day' }).includes('crickets'));
  assert.ok(!ids({ loc: 'plains', time: 'night', weather: 'storm' }).includes('crickets'));
  assert.ok(!ids({ loc: 'forest', eerie: 0.2 }).includes('dark-drone'));
  assert.ok(ids({ loc: 'forest', eerie: 0.8 }).includes('dark-drone'));
  assert.equal(D.normalize({ loc: 'coast', weather: 'snow' }).weather, 'clear');
});

test('a campsite always has surroundings, even after a location without an extra', () => {
  const rng = seeded(21);
  for (let i = 0; i < 20; i++) assert.ok(D.planLoops({ loc: 'camp', time: 'night' }, { base: 'campfire', extra: null }, rng).layers.some(l => l.slot === 'extra'));
});

test('the desert always uses desert-wind as its base', () => {
  const rng = seeded(9);
  for (const time of TIMES) for (const threat of [0, 1]) assert.equal(D.planLoops({ loc: 'desert', time, threat }, {}, rng).base, 'desert-wind');
});

test('inside sounds only inside; indoor locations hear their own sounds inside', () => {
  assert.equal(D.shotAllowed('floorboard', D.normalize({ loc: 'forest' })), false);
  assert.equal(D.shotAllowed('floorboard', D.normalize({ loc: 'forest', inside: true })), true);
  assert.equal(D.sideOf('bat', D.normalize({ loc: 'underground' })), 'in');
  assert.equal(D.sideOf('thunder-close', D.normalize({ loc: 'tavern', weather: 'storm' })), 'out');
  assert.equal(D.sideOf('owl', D.normalize({ loc: 'forest', inside: true })), 'out');
});

test('picks something in every location, time and weather', () => {
  const rng = seeded(13);
  for (const loc of Object.keys(LOCATIONS)) for (const time of TIMES) for (const weather of LOCATIONS[loc].weathers) {
    const got = many(20, () => D.pickShot({ loc, time, weather, threat: 0.5, eerie: 0.5 }, { now: 0 }, rng)).filter(Boolean);
    assert.ok(got.length > 0, `${loc} ${time} ${weather}`);
  }
});
