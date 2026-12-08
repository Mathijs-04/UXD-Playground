// Saves a full-size screenshot of the front-end to screenshots/ (gitignored), to keep a visual history of the project.
// Take one after every bigger interface change, not after every small style tweak.
//
//   python -I tools/serve.py                         (in another terminal)
//   node tools/screenshot.mjs admin-layout           -> screenshots/2026-12-07-admin-layout.png
//
// Options: --url <url> (default http://localhost:8780/, the admin is /admin/), --size 1440x900, --dpr 2 (sharper, like a 4K screen), --wait <seconds> (default 8),
//          --no-play (don't press Play first), --setup "<js>" (run in the page before Play, e.g. "engine.set({time:'night'})").
// Uses the installed Chrome (or Edge) headless, with sound muted. No packages needed: Node's own fetch and WebSocket.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i < 0 ? def : args.splice(i, 2)[1]; };
const url = opt('url', 'http://localhost:8780/');
const [width, height] = opt('size', '1440x900').split('x').map(Number);
const wait = Number(opt('wait', 8));
const dpr = Number(opt('dpr', 1));
const setup = opt('setup', '');
const play = !args.includes('--no-play'); if (!play) args.splice(args.indexOf('--no-play'), 1);
const name = (args[0] || 'screenshot').replace(/[^\w-]+/g, '-');

const BROWSERS = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'];
const exe = BROWSERS.find(existsSync);
if (!exe) throw new Error('No Chrome or Edge found');

const sleep = ms => new Promise(r => setTimeout(r, ms));
const port = 9300 + Math.floor(Math.random() * 600);
const profile = mkdtempSync(join(tmpdir(), 'soundscape-shot-'));
const browser = spawn(exe, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--mute-audio',
  '--autoplay-policy=no-user-gesture-required', '--hide-scrollbars', `--window-size=${width},${height}`, 'about:blank'], { stdio: 'ignore' });

try {
  let target;
  for (let i = 0; i < 50 && !target; i++) {
    try { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch { await sleep(200); }
  }
  if (!target) throw new Error('Headless browser did not start');

  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((ok, fail) => { ws.onopen = ok; ws.onerror = fail; });
  let id = 0; const pending = new Map(), events = [];
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id) pending.get(d.id)?.(d); else events.push(d.method); };
  const send = (method, params = {}) => new Promise((ok, fail) => {
    const n = ++id; pending.set(n, d => d.error ? fail(new Error(`${method}: ${d.error.message}`)) : ok(d.result));
    ws.send(JSON.stringify({ id: n, method, params }));
  });
  const run = async expr => {
    const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, userGesture: true });
    if (r.exceptionDetails) throw new Error(`In the page: ${r.exceptionDetails.exception?.description ?? r.exceptionDetails.text}`);
    return r.result.value;
  };

  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: dpr, mobile: false });
  await send('Page.navigate', { url });
  for (let i = 0; i < 100 && !events.includes('Page.loadEventFired'); i++) await sleep(100);
  await sleep(500);
  if (setup) await run(setup);
  if (play) await run(`(document.getElementById('play') || document.getElementById('seal'))?.click()`);
  await sleep(wait * 1000);

  const { data } = await send('Page.captureScreenshot', { format: 'png' });
  const date = new Date().toLocaleDateString('sv');   // YYYY-MM-DD, local time
  const dir = join(ROOT, 'screenshots'); mkdirSync(dir, { recursive: true });
  let file = join(dir, `${date}-${name}.png`);
  for (let n = 2; existsSync(file); n++) file = join(dir, `${date}-${name}-${n}.png`);
  writeFileSync(file, Buffer.from(data, 'base64'));
  console.log(file);
  ws.close();
} finally {
  browser.kill();
  await sleep(500);
  try { rmSync(profile, { recursive: true, force: true }); } catch { /* the browser may still hold a file; it's in the temp folder */ }
}
