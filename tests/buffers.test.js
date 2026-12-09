// The audio loader: background loading is queued a few at a time, dropped connections are retried, and a file
// that's needed now doesn't wait behind the queue.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Buffers } from '../app/js/buffers.js';

const ctx = { decodeAudioData: async ab => ({ decoded: ab }) };
const tick = () => new Promise(r => setTimeout(r, 0));

// A fake server: each request waits until the test lets it finish.
function server({ fail = {} } = {}) {
  const s = { open: 0, most: 0, calls: [], pending: [] };
  s.fetch = url => {
    s.calls.push(url);
    const f = fail[url];
    if (f && f.left > 0) { f.left--; return Promise.reject(new TypeError('Failed to fetch')); }
    s.open++; s.most = Math.max(s.most, s.open);
    return new Promise(res => s.pending.push(() => {
      s.open--;
      res(url.includes('missing') ? { ok: false, status: 404 } : { ok: true, arrayBuffer: async () => url });
    }));
  };
  s.finishAll = async () => { while (s.pending.length) { s.pending.splice(0).forEach(f => f()); await tick(); await tick(); } };
  return s;
}

test('background loading runs at most 6 downloads at once, and loads everything', async () => {
  const s = server(), b = new Buffers(ctx, '', { fetch: s.fetch, wait: async () => {} });
  const files = Array.from({ length: 40 }, (_, i) => `oneshots/f${i}.ogg`);
  b.preload(files);
  await tick();
  assert.equal(s.open, 6);
  await s.finishAll();
  assert.equal(s.most, 6);
  assert.equal(s.calls.length, 40);
  for (const f of files) assert.deepEqual(await b.get(f), { decoded: f });
});

test('a file needed now skips the queue', async () => {
  const s = server(), b = new Buffers(ctx, '', { fetch: s.fetch, wait: async () => {} });
  b.preload(Array.from({ length: 20 }, (_, i) => `oneshots/f${i}.ogg`));
  const now = b.get('loops/now.ogg');
  await tick();
  assert.ok(s.calls.includes('loops/now.ogg'));
  await s.finishAll();
  assert.deepEqual(await now, { decoded: 'loops/now.ogg' });
});

test('a dropped connection is retried; a missing file is not', async () => {
  const s = server({ fail: { 'oneshots/flaky.ogg': { left: 2 } } }), waits = [];
  const b = new Buffers(ctx, '', { fetch: s.fetch, wait: async ms => { waits.push(ms); } });
  const flaky = b.get('oneshots/flaky.ogg'), missing = b.get('oneshots/missing.ogg');
  await tick(); await tick(); await tick();
  await s.finishAll();
  assert.deepEqual(await flaky, { decoded: 'oneshots/flaky.ogg' });
  assert.equal(s.calls.filter(c => c === 'oneshots/flaky.ogg').length, 3);
  assert.deepEqual(waits, [300, 1200]);
  await assert.rejects(missing, /404/);
  assert.equal(s.calls.filter(c => c === 'oneshots/missing.ogg').length, 1);
});

test('prune drops queued files that are no longer wanted', async () => {
  const s = server(), b = new Buffers(ctx, '', { fetch: s.fetch, wait: async () => {} });
  b.preload(Array.from({ length: 20 }, (_, i) => `oneshots/old${i}.ogg`));
  b.prune(new Set(['oneshots/new.ogg']), 'oneshots/');
  b.preload(['oneshots/new.ogg']);
  await s.finishAll();
  assert.equal(s.calls.filter(c => c.includes('old')).length, 6);   // only the ones already running
  assert.ok(s.calls.includes('oneshots/new.ogg'));
});
