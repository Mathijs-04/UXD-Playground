// The audio side: loops, one-shots, acoustic spaces, the hush and the limiter.
// What plays is decided in director.js; this file only makes it sound.
import { LOOPS, SHOTS, LOCATIONS } from './catalog.js';
import * as D from './director.js';
import { SPACES, SHELTER, impulse, eerieStep, wetBoost } from './space.js';
import { Buffers } from './buffers.js';

const FADE = 8;                 // seconds for a loop to fade in or out
const DEBOUNCE = 300;           // ms after the last settings change before it's applied
const DRIFT = [150, 300];       // seconds between swaps of the extra layer
const MIN_GAP = 2.5;            // seconds between one-shots, at least
const SIDES = ['out', 'in'];
const GROUPS = ['bed', 'layers', 'wildlife', 'shots'];
const db = x => Math.pow(10, x / 20);
const rand = (a, b) => a + Math.random() * (b - a);

export const FADERS = { bed: 1, layers: 1, wildlife: 0.7, shots: 0.7, reverb: 1 };

/** Two convolvers that crossfade, so a change of space doesn't jump. */
class Space {
  constructor(ctx, dest) {
    this.ctx = ctx; this.key = null; this.active = 0;
    this.input = ctx.createGain();
    this.out = ctx.createGain(); this.out.connect(dest);
    this.slots = [0, 1].map(() => {
      const conv = ctx.createConvolver(), gain = ctx.createGain();
      gain.gain.value = 0; this.input.connect(conv); conv.connect(gain); gain.connect(this.out);
      return { conv, gain };
    });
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
    if (next !== this.active) prev.gain.gain.setTargetAtTime(0, t, 0.8);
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

    // outside world -> shelter filter (open when outside) -> master; inside -> master
    this.shelterLp = ctx.createBiquadFilter(); this.shelterLp.type = 'lowpass'; this.shelterLp.frequency.value = 20000; this.shelterLp.Q.value = 0.5;
    this.shelterGain = ctx.createGain();
    this.shelterLp.connect(this.shelterGain); this.shelterGain.connect(this.master);
    this.bus = { out: this.shelterLp, in: this.master };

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
    this.onChange();
  }

  _why(a, b) {
    const parts = [];
    for (const k of ['loc', 'time', 'weather', 'inside', 'base']) if (a[k] !== b[k]) parts.push(`${k}: ${a[k]} → ${b[k]}`);
    for (const k of ['threat', 'eerie']) if (a[k] !== b[k]) parts.push(`${k} ${Math.round(b[k] * 100)}`);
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
    clearTimeout(this.hushTimer);
    this.hushTimer = setTimeout(() => this._endHush(), (until - t + h.release) * 1000);
  }

  _endHush(now = false) {
    clearTimeout(this.hushTimer);
    if (now && this.ctx) {
      const t = this.ctx.currentTime;
      const params = [...SIDES.map(side => this.wildHush[side].gain), ...[...this.loops.values()].filter(l => l.hush).map(l => l.hush.gain)];
      for (const g of params) { g.cancelScheduledValues(t); g.setTargetAtTime(1, t, 0.5); }
    }
    this.hush = { depthDb: 0, until: 0 };
    this.shotState.hushUntil = 0;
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
    };
  }
}
