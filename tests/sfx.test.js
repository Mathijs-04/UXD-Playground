// The panel's sounds: every variant ui/sfx.js asks for exists in ui/sfx/, and nothing there goes unused.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';
import { SOUNDS } from '../ui/sfx.js';

const dir = new URL('../ui/sfx/', import.meta.url);
const files = readdirSync(dir).filter(f => f.endsWith('.ogg')).sort();

test('every panel sound variant exists', () => {
  for (const [name, [n]] of Object.entries(SOUNDS))
    for (let i = 1; i <= n; i++) assert.ok(files.includes(`${name}-${i}.ogg`), `missing ui/sfx/${name}-${i}.ogg`);
});

test('no unused files in ui/sfx/', () => {
  const wanted = Object.entries(SOUNDS).flatMap(([name, [n]]) => Array.from({ length: n }, (_, i) => `${name}-${i + 1}.ogg`));
  assert.deepEqual(files, wanted.sort());
});
