// The audio side: loops, one-shots, acoustic spaces, the hush, the music test and the limiter.
// What plays is decided in director.js and music.js; this file only makes it sound.
import { LOOPS, SHOTS, LOCATIONS } from './catalog.js';
import * as D from './director.js';
import * as M from './music.js';
import { SPACES, SHELTER, impulse, eerieStep, wetBoost } from './space.js';
import { Buffers } from './buffers.js';

const FADE = 8;                 // seconds for a loop to fade in or out
const DEBOUNCE = 300;           // ms after the last settings change before it's applied
const DRIFT = [150, 300];       // seconds between swaps of the extra layer
const MIN_GAP = 2.5;            // seconds between one-shots, at least
const SIDES = ['out', 'in'];
const GROUPS = ['bed', 'layers', 'wildlife', 'shots'];
const SOLO_S = 30;              // seconds that Solo music mutes the ambience
const db = x => Math.pow(10, x / 20);
const rand = (a, b) => a + Math.random() * (b - a);

export const FADERS = { bed: 1, layers: 1, wildlife: 0.7, shots: 0.7, reverb: 1, music: 0.32 };   // music: -10 dB under the bed

/** Two convolvers that crossfade, so a change of space doesn't jump. Only the one in use is fed: once the other has
 *  faded out it's cut off from the input, and with nothing coming in it stops working. A convolver is the costliest
 *  thing in the engine (a cave's 5-6 s tail, fed, takes a few percent of a fast core; several times that on a weak
 *  laptop), and both used to run all the time. */
const IDLE_AFTER = 5;          // seconds after a crossfade before the faded-out slot is cut off (its fade: 0.8 s)
class Space {
  constructor(ctx, dest) {
    this.ctx = ctx; this.key = null; this.active = 0;
    this.input = ctx.createGain();
    this.out = ctx.createGain(); this.out.connect(dest);
    this.slots = [0, 1].map(() => {
      const conv = ctx.createConvolver(), gain = ctx.createGain();
      gain.gain.value = 0; conv.connect(gain); gain.connect(this.out);
      return { conv, gain, fed: false, idle: null };
    });
  }
  _feed(slot, on) {
    clearTimeout(slot.idle); slot.idle = null;
    if (on && !slot.fed) this.input.connect(slot.conv);
    if (!on && slot.fed) this.input.disconnect(slot.conv);
    slot.fed = on;
  }
  set(name, eerie) {
    const key = `${name}:${eerieStep(eerie)}`;
    if (key === this.key) return false;
    const spec = SPACES[name], ctx = this.ctx, t = ctx.currentTime;
    const [l, r] = impulse(spec, ctx.sampleRate, eerie);
    const buf = ctx.createBuffer(2, l.length, ctx.sampleRate);
    buf.copyToChannel(l, 0); buf.copyToChannel(r, 1);
    const next = this.key === null ? this.active : 1 - this.active, prev = this.slots[this.active];
    this.slots[next].conv.buffer = buf;
    this._feed(this.slots[next], true);
    if (next !== this.active) {
      prev.gain.gain.setTargetAtTime(0, t, 0.8);
      clearTimeout(prev.idle); prev.idle = setTimeout(() => this._feed(prev, false), IDLE_AFTER * 1000);
    }
    this.slots[next].gain.gain.setTargetAtTime(spec.level, t, 0.8);
    this.active = next; this.key = key; this.name = name;
    return true;
  }
}

export class Engine {
  constructor({ audioBase = '../Audio/', log = () => {} } = {}) {
    this.audioBase = audioBase; this.log = log;
    this.settings = D.normalize({});
    this.faders = { ...FADERS };
    this.volume = 0.8;
    this.playing = false;
    this.loops = new Map();       // id -> { id, slot, gainDb, side, src, fade, hush }
    this.current = {};            // { base, extra } for the director
    this.shotState = { now: 0, recent: [], lastPlayed: {}, lastFile: {}, hushUntil: 0 };
    this.history = [];            // recent one-shots, for the admin page
    this.hush = { depthDb: 0, until: 0 };
    // the music test: off until engine.set({ music: true })
    this.music = { on: false, layers: new Map(), busyUntil: 0, last: null, recent: [], phrase: null, duckUntil: 0, loaded: false };
    this.solo = false;
    this.onChange = () => {};
    this.onShot = () => {};       // ({ id, kind, dist, side, flash }) as a one-shot starts; flash is 0..1 for lightning
  }

  // ------------------------------------------------------------ audio graph
  _init() {
    if (this.ctx) return;
    const ctx = this.ctx = new AudioContext({ latencyHint: 'playback' });
    this.buffers = new Buffers(ctx, this.audioBase);

    this.limiter = ctx.createDynamicsCompressor();
    this.limiter.threshold.value = -6; this.limiter.knee.value = 6; this.limiter.ratio.value = 12;
    this.limiter.attack.value = 0.003; this.limiter.release.value = 0.25;
    this.vol = ctx.createGain(); this.vol.gain.value = this.volume;
    this.master = ctx.createGain(); this.master.gain.value = 0;
    this.master.connect(this.limiter); this.limiter.connect(this.vol); this.vol.connect(ctx.destination);

    // all ambience passes one gain, so Solo music can mute it
    this.amb = ctx.createGain(); this.amb.connect(this.master);
    // outside world -> shelter filter (open when outside) -> ambience; inside -> ambience
    this.shelterLp = ctx.createBiquadFilter(); this.shelterLp.type = 'lowpass'; this.shelterLp.frequency.value = 20000; this.shelterLp.Q.value = 0.5;
    this.shelterGain = ctx.createGain();
    this.shelterLp.connect(this.shelterGain); this.shelterGain.connect(this.amb);
    this.bus = { out: this.shelterLp, in: this.amb };

    // music: on/off fade -> fader -> duck -> master. It skips the Inside filter, the spaces and distance:
    // it isn't a sound in the scene, and its own reverb is baked into the files.
    this.musicGain = ctx.createGain(); this.musicGain.gain.value = 0;
    this.musicFader = ctx.createGain(); this.musicFader.gain.value = this.faders.music;
    this.musicDuck = ctx.createGain();
    this.musicGain.connect(this.musicFader); this.musicFader.connect(this.musicDuck); this.musicDuck.connect(this.master);

    // group faders per side; wildlife one-shots pass a hush gain
    this.groups = {}; this.wildHush = {};
    for (const side of SIDES) {
      this.groups[side] = {};
      this.wildHush[side] = ctx.createGain(); this.wildHush[side].connect(this.bus[side]);
      for (const g of GROUPS) {
        const n = ctx.createGain(); n.gain.value = this.faders[g];
        n.connect(g === 'wildlife' ? this.wildHush[side] : this.bus[side]);
        this.groups[side][g] = n;
      }
    }
    // reverb: one space for outside sounds, one for inside sounds
    this.revReturn = {}; this.spaces = {};
    for (const side of SIDES) {
      this.revReturn[side] = ctx.createGain(); this.revReturn[side].gain.value = this.faders.reverb;
      this.revReturn[side].connect(this.bus[side]);
      this.spaces[side] = new Space(ctx, this.revReturn[side]);
    }
  }

  // ------------------------------------------------------------ transport
  async start() {
    this._init();
    await this.ctx.resume();
    this.playing = true;
    const t = this.ctx.currentTime;
    this.master.gain.cancelScheduledValues(t);
    this.master.gain.setTargetAtTime(1, t, 0.8);
    this._apply(true, null, 'start');
    this._scheduleShot(1.5);
    this._scheduleDrift();
    this.log('info', 'Play');
    this.onChange();
  }

  stop() {
    if (!this.playing) return;
    this.playing = false;
    clearTimeout(this.shotTimer); clearTimeout(this.driftTimer); clearTimeout(this.applyTimer);
    const t = this.ctx.currentTime;
    this.master.gain.cancelScheduledValues(t);
    this.master.gain.setTargetAtTime(0, t, 0.6);
    const old = [...this.loops.values()]; this.loops.clear(); this.current = {};
    setTimeout(() => old.forEach(l => { try { l.src.stop(); } catch {} this.buffers.release(LOOPS[l.id].file); }), 4000);
    this._endHush(true);
    clearTimeout(this.phraseTimer);
    if (this.music.on) { this.music.on = false; this.musicGain.gain.setTargetAtTime(0, t, 0.6); this._stopMusicLater(4); }
    if (this.solo) this.soloMusic(false);
    this.log('info', 'Stop');
    this.onChange();
  }

  /** Changes settings; applied 300 ms after the last change. */
  set(partial) {
    const prev = this.settings;
    this.settings = D.normalize({ ...this.settings, ...partial });
    if (partial.loc && partial.loc !== prev.loc && !('base' in partial)) this.settings.base = null;
    this.onChange();
    if (!this.playing) return;
    clearTimeout(this.applyTimer);
    this.applyTimer = setTimeout(() => this._apply(false, prev), DEBOUNCE);
  }

  /** New random choices for the base loop and extra layer. */
  reroll() { if (this.playing) this._apply(true); }

  setVolume(v) {
    this.volume = D.clamp(v, 0, 1);
    if (this.vol) this.vol.gain.setTargetAtTime(this.volume, this.ctx.currentTime, 0.05);
  }

  setFader(name, v) {
    this.faders[name] = D.clamp(v, 0, 1.5);
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    if (name === 'music') { this.musicFader.gain.setTargetAtTime(v, t, 0.05); return; }
    for (const side of SIDES) {
      if (name === 'reverb') this.revReturn[side].gain.setTargetAtTime(v, t, 0.05);
      else this.groups[side][name].gain.setTargetAtTime(v, t, 0.05);
    }
  }

  /** Test buttons: play a one-shot of this kind now, ignoring timing rules. */
  async trigger(kind) {
    if (!this.playing) return;
    const pick = D.pickShot(this.settings, this._shotState(), Math.random, kind);
    if (!pick) { this.log('shot', `No ${kind} sound fits these settings`); return; }
    await this._playShot(pick, 'test');
  }

  // ------------------------------------------------------------ settings -> sound
  _apply(reroll = false, prev = null, reason = null) {
    if (!this.playing) return;
    const s = this.settings, t = this.ctx.currentTime;
    if (prev && prev.loc !== s.loc) this.current = {};                  // a new place: choose its loops afresh
    const plan = D.planLoops(s, this.current, Math.random, reroll);
    const why = reason ?? (prev ? this._why(prev, s) : reroll ? 'reroll' : 'start');
    this.current = { base: plan.base, extra: plan.extra };

    // loops: keep what stays, fade in what's new, fade out what's gone
    const want = new Map(plan.layers.map(l => [l.id, l]));
    for (const [id, rec] of [...this.loops]) if (!want.has(id)) this._stopLoop(rec, why);
    for (const l of plan.layers) {
      const rec = this.loops.get(l.id);
      if (rec && rec.slot === l.slot) {
        if (Math.abs(rec.gainDb - l.gainDb) > 0.1) { rec.gainDb = l.gainDb; rec.fade.gain.setTargetAtTime(this._loopLevel(l), t, 1.5); }
      } else {
        if (rec) this._stopLoop(rec, why);
        this._startLoop(l, why);
      }
    }

    // spaces and shelter
    const inside = D.isInside(s);
    if (this.spaces.out.set(plan.space.out, s.eerie)) this.log('space', `Outside space: ${SPACES[plan.space.out].label}`);
    if (this.spaces.in.set(plan.space.in, s.eerie)) this.log('space', `Inside space: ${SPACES[plan.space.in].label}`);
    this.shelterLp.frequency.setTargetAtTime(inside ? SHELTER.lowpassHz : 20000, t, 0.5);
    this.shelterGain.gain.setTargetAtTime(inside ? db(SHELTER.gainDb) : 1, t, 0.5);
    this.space = plan.space; this.inside = inside;

    // one-shots of this location: load in the background, forget the rest
    const pool = new Set(Object.values(SHOTS).filter(x => x.loc.includes(s.loc)).flatMap(x => x.files));
    this.buffers.prune(pool, 'oneshots/');
    this.buffers.preload(pool);
    if (prev && (prev.loc !== s.loc || prev.activity !== s.activity || prev.threat !== s.threat)) this._scheduleShot();
    this._applyMusic();
    this.onChange();
  }

  _why(a, b) {
    const parts = [];
    for (const k of ['loc', 'time', 'weather', 'inside', 'base']) if (a[k] !== b[k]) parts.push(`${k}: ${a[k]} → ${b[k]}`);
    for (const k of ['threat', 'eerie']) if (a[k] !== b[k]) parts.push(`${k} ${Math.round(b[k] * 100)}`);
    if (!!a.music !== !!b.music) parts.push(`music ${b.music ? 'on' : 'off'}`);
    return parts.join(', ') || 'update';
  }

  _loopLevel(l) { return db(l.gainDb + (LOOPS[l.id].trimDb ?? 0)); }

  async _startLoop(l, why) {
    const def = LOOPS[l.id], ctx = this.ctx;
    const rec = { id: l.id, slot: l.slot, gainDb: l.gainDb, side: def.inside ? 'in' : 'out', loading: true };
    this.loops.set(l.id, rec);
    this.log('loop', `+ ${l.id} (${l.slot}${l.gainDb ? `, ${l.gainDb.toFixed(1)} dB` : ''}) · ${why}`);
    let buf;
    try { buf = await this.buffers.get(def.file); }
    catch (e) { this.log('error', `${l.id}: ${e.message}`); this.loops.delete(l.id); return; }
    if (this.loops.get(l.id) !== rec || !this.playing) return;          // replaced while loading
    const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
    const fade = ctx.createGain(); fade.gain.value = 0;
    const hush = ctx.createGain();
    if (this.hush.until > ctx.currentTime) {                           // joins a hush in progress
      hush.gain.value = db(this.hush.depthDb * def.wildlife);
      hush.gain.setTargetAtTime(1, this.hush.until, this.hush.release / 3);
    }
    src.connect(fade); fade.connect(hush);
    hush.connect(this.groups[rec.side][l.slot === 'base' ? 'bed' : 'layers']);
    fade.gain.setTargetAtTime(this._loopLevel(rec), ctx.currentTime, FADE / 4);
    src.start(0, Math.random() * buf.duration);
    Object.assign(rec, { src, fade, hush, loading: false });
    this.onChange();
  }

  _stopLoop(rec, why) {
    this.loops.delete(rec.id);
    this.log('loop', `− ${rec.id} · ${why}`);
    if (!rec.src) return;
    rec.fade.gain.setTargetAtTime(0, this.ctx.currentTime, FADE / 4);
    setTimeout(() => {
      try { rec.src.stop(); } catch {}
      if (!this.loops.has(rec.id)) this.buffers.release(LOOPS[rec.id].file);
    }, FADE * 1000);
  }

  _scheduleDrift() {
    clearTimeout(this.driftTimer);
    this.driftTimer = setTimeout(() => {
      if (!this.playing) return;
      if (!this.settings.base) {                                       // a new extra layer, the base stays
        const { base } = this.current;
        this.current = { base };
        this._apply(false, null, 'drift');
      }
      this._scheduleDrift();
    }, rand(...DRIFT) * 1000);
  }

  // ------------------------------------------------------------ one-shots
  _shotState() { return { ...this.shotState, now: this.ctx.currentTime, hushUntil: this.hush.until }; }

  _scheduleShot(first = null) {
    clearTimeout(this.shotTimer);
    if (!this.playing) return;
    const perMin = D.totalRate(this.settings);
    const gap = first ?? (perMin <= 0 ? 2 : Math.max(MIN_GAP, -Math.log(1 - Math.random()) * 60 / perMin));
    this.shotTimer = setTimeout(async () => {
      if (!this.playing) return;
      if (D.totalRate(this.settings) > 0) {
        const pick = D.pickShot(this.settings, this._shotState());
        if (pick) { try { await this._playShot(pick); } catch (e) { this.log('error', e.message); } }
      }
      this._scheduleShot();
    }, gap * 1000);
  }

  async _playShot(p, note = '') {
    const ctx = this.ctx, def = SHOTS[p.id];
    const st = this.shotState;
    st.recent = [...st.recent.filter(x => x !== p.id), p.id].slice(-6);
    st.lastPlayed[p.id] = ctx.currentTime; st.lastFile[p.id] = p.file;
    const buf = await this.buffers.get(p.file);
    if (!this.playing) return;
    const r = p.render;
    // thunder: the lightning is seen first, the sound follows later the further away it struck
    const thunderDelay = def.flash ? p.dist * 3 : 0;
    const lead = (p.hush ? p.hush.lead : 0.05) + thunderDelay;
    const at = ctx.currentTime + lead;
    if (p.hush) this._startHush(p.hush, at + buf.duration / r.rate);
    if (def.flash) this._duckMusic(at - 0.3, at + buf.duration / r.rate);              // thunder comes through the music

    const src = ctx.createBufferSource(); src.buffer = buf; src.playbackRate.value = r.rate;
    const env = ctx.createGain(), dur = buf.duration / r.rate;
    const peak = db(r.gainDb) * rand(0.8, 1);
    env.gain.setValueAtTime(0, at);
    env.gain.linearRampToValueAtTime(peak, at + Math.min(r.attack, dur / 4));
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = r.lowpassHz;
    const pan = ctx.createStereoPanner(); pan.pan.value = r.pan;
    const dry = ctx.createGain(); dry.gain.value = r.dry;
    const send = ctx.createGain(); send.gain.value = r.wet * 0.5 * wetBoost(this.settings.eerie);
    src.connect(env); env.connect(lp); lp.connect(pan); pan.connect(dry); pan.connect(send);
    dry.connect(this.groups[p.side][p.kind === 'wildlife' ? 'wildlife' : 'shots']);
    send.connect(this.spaces[p.side].input);
    src.start(at);
    this.onShot({ id: p.id, kind: p.kind, dist: p.dist, side: p.side, flash: def.flash ? 1.1 - 0.8 * p.dist : 0 });
    src.onended = () => { for (const n of [src, env, lp, pan, dry, send]) try { n.disconnect(); } catch {} };

    const entry = { at: Date.now() + lead * 1000, id: p.id, file: p.file.split('/').pop(), kind: p.kind, dist: p.dist, side: p.side,
                    hushDb: p.hush?.depthDb ?? null, note };
    this.history = [entry, ...this.history].slice(0, 30);
    this.log('shot', `${p.kind.padEnd(8)} ${entry.file.replace('.ogg', '')} · distance ${p.dist.toFixed(2)}`
      + `${p.side === 'in' ? ' · inside' : this.inside ? ' · outside, muffled' : ''}`
      + `${p.hush ? ` · hush ${p.hush.depthDb.toFixed(1)} dB` : ''}${note ? ` · ${note}` : ''}`);
    this.onChange();
  }

  // ------------------------------------------------------------ hush
  /** Turns wildlife down before a monster (at `at`), holds until after it ends, then lets it come back. */
  _startHush(h, end) {
    const t = this.ctx.currentTime, active = this.hush.until > t;
    const depthDb = active ? Math.min(this.hush.depthDb, h.depthDb) : h.depthDb;   // overlapping hushes don't stack
    const until = Math.max(this.hush.until, end + h.holdAfter);
    this.hush = { depthDb, until, release: h.release };
    this.shotState.hushUntil = until;
    const apply = (param, share) => {
      param.cancelScheduledValues(t);
      param.setTargetAtTime(db(depthDb * share), t, 0.7);
      param.setTargetAtTime(1, until, h.release / 3);
    };
    for (const side of SIDES) apply(this.wildHush[side].gain, 1);
    for (const rec of this.loops.values()) if (rec.hush) apply(rec.hush.gain, LOOPS[rec.id].wildlife);
    this._duckMusic(t, until);                                                            // and the music steps back too
    clearTimeout(this.hushTimer);
    this.hushTimer = setTimeout(() => this._endHush(), (until - t + h.release) * 1000);
  }

  _endHush(now = false) {
    clearTimeout(this.hushTimer);
    if (now && this.ctx) {
      const t = this.ctx.currentTime;
      const params = [...SIDES.map(side => this.wildHush[side].gain), ...[...this.loops.values()].filter(l => l.hush).map(l => l.hush.gain)];
      for (const g of params) { g.cancelScheduledValues(t); g.setTargetAtTime(1, t, 0.5); }
      this._hold(this.musicDuck.gain, t); this.musicDuck.gain.setTargetAtTime(1, t, 0.5); this.music.duckUntil = 0;
    }
    this.hush = { depthDb: 0, until: 0 };
    this.shotState.hushUntil = 0;
    this.onChange();
  }

  // ------------------------------------------------------------ music (the music test, docs/MUSIC-TEST-PLAN.md)
  /** Stops a param where it is now, so a new ramp starts from the value you hear. */
  _hold(param, t) { if (param.cancelAndHoldAtTime) param.cancelAndHoldAtTime(t); else param.cancelScheduledValues(t); }

  _layerLevel(name, gainDb) { return gainDb === M.SILENT ? 0 : db(gainDb + M.LAYERS[name].trimDb); }

  /** Follows the settings: on or off, and how loud each layer is. Layer changes glide. */
  _applyMusic() {
    if (!this.playing) return;
    const s = this.settings, t = this.ctx.currentTime, on = M.musicOn(s);
    if (on !== this.music.on) {
      this.music.on = on;
      this._hold(this.musicGain.gain, t);
      this.musicGain.gain.setTargetAtTime(on ? 1 : 0, t, M.FADE_S / 4);                // 98% of the way in 4 s
      this.log('music', on ? 'Music on' : 'Music off');
      if (on) this._startMusic();
      else { clearTimeout(this.phraseTimer); this._stopMusicLater(M.FADE_S + 1); }
    }
    if (!on) return;
    const g = M.musicLayers(s);
    for (const [name, rec] of this.music.layers) if (rec.gain) rec.gain.gain.setTargetAtTime(this._layerLevel(name, g[name]), t, M.GLIDE_S);
    this._schedulePhrase();                                                               // the rates may have changed
  }

  _startMusic() {
    clearTimeout(this.music.stopTimer);
    if (!this.music.loaded) {                                                             // the first time: load the phrases in the background
      this.music.loaded = true;
      this.buffers.preload(Object.values(M.POOLS).flatMap(p => p.ids.map(M.phraseFile)));
    }
    for (const name of Object.keys(M.LAYERS)) if (!this.music.layers.has(name)) this._startLayer(name);
    this._schedulePhrase();
  }

  async _startLayer(name) {
    const rec = { name, loading: true }; this.music.layers.set(name, rec);
    let buf;
    try { buf = await this.buffers.get(M.LAYERS[name].file); }
    catch (e) { this.log('error', `music ${name}: ${e.message}`); this.music.layers.delete(name); return; }
    if (this.music.layers.get(name) !== rec || !this.playing) return;
    const ctx = this.ctx, src = ctx.createBufferSource(), gain = ctx.createGain();
    src.buffer = buf; src.loop = true;
    gain.gain.value = this._layerLevel(name, M.musicLayers(this.settings)[name]);
    src.connect(gain); gain.connect(this.musicGain);
    src.start(0, Math.random() * buf.duration);
    Object.assign(rec, { src, gain, loading: false });
    this.onChange();
  }

  /** After the fade out, stop the layers (the files stay loaded, so turning music on again is instant). */
  _stopMusicLater(seconds) {
    clearTimeout(this.music.stopTimer);
    this.music.stopTimer = setTimeout(() => {
      if (this.music.on) return;
      for (const rec of this.music.layers.values()) { try { rec.src?.stop(); rec.src?.disconnect(); rec.gain?.disconnect(); } catch {} }
      this.music.layers.clear(); this.music.phrase = null; this.music.busyUntil = 0;
      this.onChange();
    }, seconds * 1000);
  }

  _schedulePhrase() {
    clearTimeout(this.phraseTimer);
    if (!this.playing || !this.music.on) return;
    const wait = M.phraseDelay(this.settings, { now: this.ctx.currentTime, busyUntil: this.music.busyUntil });
    if (wait === null) return;                                                            // no phrases now; a settings change reschedules
    this.phraseTimer = setTimeout(() => this._playPhrase(), wait * 1000);
  }

  /** Plays a phrase now: the next by the rules, or one from the given pool (for testing in the console). */
  async playPhrase(pool = null) {
    if (!this.playing || !this.music.on) return;
    const m = this.music, ctx = this.ctx;
    const pick = pool ? { pool, id: M.pickPhrase(pool, m) } : M.nextPhrase(this.settings, m);
    if (!pick?.id) return;
    m.busyUntil = ctx.currentTime + 30;                                                   // reserved while it loads
    let buf;
    try { buf = await this.buffers.get(M.phraseFile(pick.id)); }
    catch (e) { this.log('error', `music ${pick.id}: ${e.message}`); m.busyUntil = 0; this._schedulePhrase(); return; }
    if (!this.playing || !m.on) { m.busyUntil = 0; return; }
    const src = ctx.createBufferSource(), gain = ctx.createGain();
    src.buffer = buf; gain.gain.value = db(M.POOLS[pick.pool].trimDb);
    src.connect(gain); gain.connect(this.musicGain);
    src.start();
    src.onended = () => { try { src.disconnect(); gain.disconnect(); } catch {} };
    m.busyUntil = ctx.currentTime + buf.duration;
    m.last = pick.id; m.recent = [...m.recent.filter(x => x !== pick.id), pick.id].slice(-4);
    m.phrase = { ...pick, until: m.busyUntil };
    this.log('music', `music: ${pick.id}${pool ? ' · test' : ''}`);
    this._schedulePhrase();
    this.onChange();
  }
  _playPhrase() { return this.playPhrase(); }

  /** Turns the music down by DUCK_DB from `from` until `until` (a close monster, thunder). Overlaps don't stack. */
  _duckMusic(from, until) {
    if (!this.musicDuck) return;
    const g = this.musicDuck.gain, t = this.ctx.currentTime;
    this.music.duckUntil = Math.max(this.music.duckUntil, until);
    this._hold(g, t);
    g.setTargetAtTime(db(M.DUCK_DB), Math.max(t, from), 0.7);
    g.setTargetAtTime(1, this.music.duckUntil, 2);
  }

  /** Mutes the ambience for SOLO_S seconds, to hear the music on its own. */
  soloMusic(on = !this.solo) {
    this.solo = on; clearTimeout(this.soloTimer);
    if (this.amb) this.amb.gain.setTargetAtTime(on ? 0 : 1, this.ctx.currentTime, 0.3);
    if (on) this.soloTimer = setTimeout(() => this.soloMusic(false), SOLO_S * 1000);
    this.log('music', on ? `Solo music: ambience muted for ${SOLO_S} s` : 'Ambience back');
    this.onChange();
  }

  // ------------------------------------------------------------ for the admin page
  state() {
    const t = this.ctx?.currentTime ?? 0;
    return {
      playing: this.playing, settings: this.settings, faders: this.faders, volume: this.volume,
      loops: [...this.loops.values()].map(l => ({ id: l.id, slot: l.slot, gainDb: l.gainDb + (LOOPS[l.id].trimDb ?? 0), side: l.side, loading: l.loading })),
      space: this.space, inside: this.inside ?? D.isInside(this.settings),
      hush: this.hush.until > t ? { depthDb: this.hush.depthDb, left: this.hush.until - t } : null,
      rates: D.rates(this.settings), history: this.history, buffers: this.buffers?.size ?? 0,
      location: LOCATIONS[this.settings.loc],
      music: this._musicState(t),
    };
  }

  _musicState(t) {
    const m = this.music, g = M.musicLayers(this.settings);
    return {
      on: m.on, solo: this.solo, ducked: m.duckUntil > t,
      layers: Object.keys(M.LAYERS).map(name => ({ name, gainDb: g[name] === M.SILENT ? null : g[name] + M.LAYERS[name].trimDb,
                                                   loading: !!m.layers.get(name)?.loading, playing: m.layers.has(name) })),
      phrase: m.phrase && m.phrase.until > t ? { ...m.phrase, left: m.phrase.until - t } : null,
      last: m.last, rates: M.phraseRates(this.settings),
    };
  }
}
