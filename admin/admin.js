// Connects the admin page to the engine. Plain DOM, no framework.
import { LOCATIONS, WEATHER, TIMES, LOOPS } from '../app/js/catalog.js';
import { SPACES } from '../app/js/space.js';
import { Engine, FADERS } from '../app/js/engine.js';
import { LAYERS } from '../app/js/music.js';
const MUSIC_NAMES = Object.fromEntries(Object.entries(LAYERS).map(([k, l]) => [k, l.file.split('/').pop().replace('.ogg', '')]));

const $ = id => document.getElementById(id);
const logEl = $('log');
const engine = new Engine({ audioBase: '../Audio/', log: addLog });
const cap = s => s[0].toUpperCase() + s.slice(1);

function addLog(type, msg) {
  const li = document.createElement('li');
  li.className = type + (msg.startsWith('monster') ? ' monster' : '');
  const t = document.createElement('time'); t.textContent = new Date().toLocaleTimeString();
  li.append(t, msg);
  logEl.prepend(li);
  while (logEl.children.length > 300) logEl.lastChild.remove();
}
$('clear').onclick = () => { logEl.textContent = ''; };

// ------------------------------------------------------------ build controls
for (const [id, L] of Object.entries(LOCATIONS)) $('loc').add(new Option(L.label, id));

function radios(box, name, values, labels) {
  for (const v of values) {
    const l = document.createElement('label');
    l.innerHTML = `<input type="radio" name="${name}" value="${v}"><span>${labels(v)}</span>`;
    box.append(l);
  }
  box.addEventListener('change', e => engine.set({ [name]: e.target.value }));
}
radios($('time'), 'time', TIMES, cap);
radios($('weather'), 'weather', Object.keys(WEATHER), w => WEATHER[w].label);

for (const name of Object.keys(FADERS).filter(n => n !== 'music')) {     // the music fader is in the Music section
  const l = document.createElement('label'); l.className = 'row';
  l.innerHTML = `${cap(name === 'shots' ? 'other shots' : name)} <input type="range" min="0" max="150" value="${FADERS[name] * 100}" data-fader="${name}"> <output></output>`;
  $('faders').append(l);
}
$('faders').addEventListener('input', e => { engine.setFader(e.target.dataset.fader, e.target.value / 100); render(); });

$('loc').onchange = e => engine.set({ loc: e.target.value });
$('base').onchange = e => engine.set({ base: e.target.value || null });
$('threat').oninput = e => engine.set({ threat: e.target.value / 100 });
$('eerie').oninput = e => engine.set({ eerie: e.target.value / 100 });
$('activity').oninput = e => engine.set({ activity: e.target.value / 100 });
$('inside').onchange = e => engine.set({ inside: e.target.checked });
$('volume').oninput = e => { engine.setVolume(+e.target.value); render(); };
$('reroll').onclick = () => engine.reroll();
$('music').onchange = e => engine.set({ music: e.target.checked });
$('musicLevel').oninput = e => { engine.setFader('music', e.target.value / 100); render(); };
$('solo').onclick = () => { engine.soloMusic(); render(); };
$('play').onclick = async () => {
  if (engine.playing) engine.stop();
  else { $('play').disabled = true; try { await engine.start(); } catch (e) { addLog('error', e.message); } $('play').disabled = false; }
  render();
};

// ------------------------------------------------------------ show state
const fmtDb = x => `${x > 0 ? '+' : ''}${x.toFixed(1)} dB`;

function render() {
  const st = engine.state(), s = st.settings, L = LOCATIONS[s.loc];
  $('play').textContent = st.playing ? 'Stop' : 'Play';
  $('status').textContent = st.playing ? `${st.buffers} files in memory` : 'Stopped';
  $('loc').value = s.loc;

  const base = $('base');
  if (base.dataset.loc !== s.loc) {
    base.dataset.loc = s.loc; base.textContent = '';
    base.add(new Option('Automatic', ''));
    for (const id of L.base) base.add(new Option(id, id));
  }
  base.value = s.base ?? '';
  for (const r of document.querySelectorAll('input[name=time]')) { r.checked = r.value === s.time; r.disabled = !!L.timeless; }
  for (const r of document.querySelectorAll('input[name=weather]')) { r.checked = r.value === s.weather; r.disabled = !L.weathers.includes(r.value); }
  for (const k of ['threat', 'eerie', 'activity']) { $(k).value = Math.round(s[k] * 100); $(k).nextElementSibling.value = Math.round(s[k] * 100); }
  $('inside').checked = !!(L.indoor || s.inside); $('inside').disabled = !!L.indoor;
  $('insideNote').textContent = L.indoor ? '(this location is always inside)' : '(tent, cabin or house)';
  $('volume').nextElementSibling.value = Math.round(st.volume * 100);
  for (const f of document.querySelectorAll('[data-fader]')) f.nextElementSibling.value = Math.round(st.faders[f.dataset.fader] * 100);
  const mu = st.music;
  $('music').checked = !!s.music;
  $('solo').disabled = !st.playing || !mu.on;
  $('solo').textContent = mu.solo ? 'Ambience back' : 'Solo music';
  $('solo').classList.toggle('on', mu.solo);
  $('musicNote').textContent = !s.music ? '(off by default; follows Threat and Eeriness)'
    : st.playing ? (mu.solo ? '(ambience muted)' : mu.ducked ? '(stepping back for a monster or thunder)' : '(on)') : '(starts with Play)';

  const order = { base: 0, extra: 1, weather: 2, time: 3, eerie: 4 };
  const musicRows = mu.on ? mu.layers.filter(l => l.playing).map(l =>
    `<tr class="music${l.loading ? ' loading' : ''}"><td>music</td><td>${MUSIC_NAMES[l.name]}${l.loading ? ' (loading)' : ''}</td><td class="num">${l.gainDb === null ? 'silent' : fmtDb(l.gainDb)}</td><td>music bus</td></tr>`).join('') : '';
  $('loops').innerHTML = (st.loops.sort((a, b) => order[a.slot] - order[b.slot]).map(l =>
    `<tr class="${l.loading ? 'loading' : ''}"><td>${l.slot}</td><td>${l.id}${l.loading ? ' (loading)' : ''}</td><td class="num">${fmtDb(l.gainDb)}</td><td>${l.side === 'in' ? 'inside' : st.inside ? 'outside, muffled' : 'outside'}</td></tr>`
  ).join('') + musicRows) || '<tr><td colspan="4" class="empty">Nothing yet. Press Play.</td></tr>';

  const sp = st.space;
  $('facts').innerHTML = [
    ['Listener', st.inside ? 'inside' : 'outside'],
    ['Spaces', sp ? `outside: ${SPACES[sp.out].label} · inside: ${SPACES[sp.in].label}` : '–'],
    ['Hush', st.hush ? `<span class="hush">${fmtDb(st.hush.depthDb)}, ${Math.ceil(st.hush.left)} s left</span>` : 'none'],
    ['Last one-shot', st.history[0] ? `${st.history[0].file.replace('.ogg', '')} (${st.history[0].kind}, distance ${st.history[0].dist.toFixed(2)})` : '–'],
    ...(mu.on ? [['Music', `${mu.phrase ? `${mu.phrase.id}, ${Math.ceil(mu.phrase.left)} s left` : `quiet${mu.last ? ` (last: ${mu.last})` : ''}`}`
      + `${mu.ducked ? ' · <span class="hush">ducked 3 dB</span>' : ''}`],
      ['Phrases/min', Object.entries(mu.rates).map(([k, v]) => `${k} ${v.toFixed(1)}`).join(' · ')]] : []),
  ].map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');

  const max = Math.max(1, ...Object.values(st.rates));
  $('rates').innerHTML = Object.entries(st.rates).map(([k, v]) =>
    `<span>${k}</span><div><div class="bar" style="width:${(v / max) * 100}%"></div></div><span>${v.toFixed(1)}</span>`).join('');
}

engine.onChange = render;
setInterval(() => { if (engine.playing) render(); }, 500);
render();
window.engine = engine;   // for poking around in the console, e.g. engine.trigger('monster')
