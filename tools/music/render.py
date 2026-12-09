"""Synthesises the music for the music test (docs/MUSIC-TEST-PLAN.md) into Audio/music/. No outside sources.

    python -I tools/music/render.py                  renders every file
    python -I tools/music/render.py calm-phrase-3    renders one file (or several names)
    python -I tools/music/render.py --wav <folder>   also writes uncompressed .wav copies there

Run it with the audio scripts' environment (tools/audio/requirements.txt), for example
    tools/audio/.venv/Scripts/python -I tools/music/render.py
Check the result with tools/music/check.py.

Musical rules: everything in D minor (natural), no beat, no melody, one shared dark hall, little above 4 kHz.
Loops are rendered, then everything that rings past the loop end (note tails and reverb) is folded back onto the
start, so the end flows exactly into the start. Phrases keep their reverb tail and end in silence.
"""
import os, sys, zlib, subprocess
import numpy as np
from scipy.signal import lfilter, fftconvolve, butter, sosfilt, sosfreqz, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.realpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'audio'))
import ogg_loop                                   # noqa: E402  (encodes loops without a click at the loop point)
import pyloudnorm as pyln, imageio_ffmpeg         # noqa: E402

SR = 48000
SEED = 2026
OUT = os.path.join(ROOT, 'Audio', 'music')
FF = imageio_ffmpeg.get_ffmpeg_exe()

# ====================================================================================================== the notes
# One event: (time in s, pitch, velocity 0-1, instrument[, length in s for sustained instruments]).
# Pitches must be in D minor: D E F G A Bb C. The renderer refuses anything else.
# Bells only on D or A: a bell's minor-third and fifth partials then stay in the key too (on F it would sound Ab).

CALM_PHRASES = {   # harp or lute figures of 2-6 notes, some with a soft bell
    'calm-phrase-1': [(0.0, 'A3', .60, 'harp'), (0.7, 'D4', .50, 'harp'), (1.5, 'F4', .55, 'harp'), (2.7, 'E4', .42, 'harp')],
    'calm-phrase-2': [(0.0, 'D3', .60, 'harp'), (0.5, 'A3', .50, 'harp'), (1.1, 'C4', .45, 'harp'), (2.3, 'A3', .40, 'harp'),
                      (3.4, 'D5', .30, 'bell')],
    'calm-phrase-3': [(0.0, 'F3', .50, 'lute'), (0.4, 'A3', .45, 'lute'), (0.95, 'G3', .50, 'lute'), (1.9, 'D3', .55, 'lute')],
    'calm-phrase-4': [(0.0, 'Bb3', .50, 'harp'), (0.65, 'A3', .45, 'harp'), (1.7, 'F3', .50, 'harp'), (2.6, 'A4', .25, 'bell')],
    'calm-phrase-5': [(0.0, 'D4', .50, 'lute'), (0.45, 'C4', .42, 'lute'), (0.9, 'A3', .50, 'lute'), (1.6, 'G3', .40, 'lute'),
                      (2.5, 'A3', .48, 'lute'), (3.8, 'D3', .45, 'lute')],
    'calm-phrase-6': [(0.0, 'D3', .50, 'harp'), (0.13, 'A3', .45, 'harp'), (0.26, 'D4', .45, 'harp'), (0.40, 'F4', .50, 'harp'),
                      (2.8, 'E4', .35, 'harp')],
    'calm-phrase-7': [(0.0, 'A4', .35, 'bell'), (1.3, 'A3', .42, 'harp'), (2.1, 'D4', .40, 'harp')],
    'calm-phrase-8': [(0.0, 'A3', .50, 'lute'), (0.55, 'Bb3', .45, 'lute'), (1.1, 'A3', .42, 'lute'), (2.3, 'E3', .40, 'lute'),
                      (3.2, 'D3', .50, 'lute')],
}

TENSE_HITS = {     # single low swells or drum hits for rising danger
    'tense-hit-1': [(0.0, 'D2', .70, 'swell', 5.0), (0.0, 'A2', .50, 'swell', 5.0)],
    'tense-hit-2': [(0.0, 'A1', .80, 'drum'), (0.1, 'D2', .45, 'swell', 3.0)],
    'tense-hit-3': [(0.0, 'A1', .70, 'drum'), (0.45, 'A1', .45, 'drum')],          # a heartbeat, once
}

EERIE_BELLS = {    # glass and bell tones, slightly detuned and bent, single or in pairs
    'eerie-bell-1': [(0.0, 'A5', .50, 'glass-bend')],
    'eerie-bell-2': [(0.0, 'D5', .45, 'bell'), (1.8, 'F5', .35, 'glass')],
    'eerie-bell-3': [(0.0, 'D6', .40, 'glass-pair')],
    'eerie-bell-4': [(0.0, 'D4', .50, 'bell')],
    'eerie-bell-5': [(0.0, 'E5', .40, 'glass'), (2.2, 'Bb4', .40, 'glass-bend')],   # the scale's own tritone
}

# calm-bed: a D-A drone under a soft pad that moves through the four chords that sit on it
BED_LEN = 128.0
BED_DRONE = [('D2', .50), ('A2', .32), ('D3', .20)]
BED_CHORDS = [   # (start s, notes); each chord holds 16 s and overlaps its neighbours
    (0, ['D3', 'F3', 'A3']), (16, ['Bb2', 'F3', 'A3', 'D4']), (32, ['D3', 'A3', 'F4']), (48, ['G3', 'Bb3', 'D4']),
    (64, ['F3', 'A3', 'D4']), (80, ['E3', 'G3', 'C4']), (96, ['F3', 'A3', 'Bb3', 'D4']), (112, ['D3', 'F3', 'A3']),
]

# tense-layer: low strings, slow swells, a quiet tremolo, now and then a low drum hit
TENSE_LEN = 63.0
TENSE_LAYER = [
    (0.0, 'D2', .60, 'swell', 9), (0.0, 'A2', .45, 'swell', 9),
    (11.0, 'Bb1', .50, 'swell', 10), (11.0, 'F2', .40, 'swell', 10),
    (15.5, 'A1', .45, 'drum'),
    (18.0, 'D3', .30, 'trem', 14), (18.0, 'F3', .25, 'trem', 14),
    (24.0, 'D2', .55, 'swell', 8), (24.0, 'D3', .30, 'swell', 8),
    (34.0, 'A1', .50, 'swell', 11), (34.0, 'E2', .40, 'swell', 11),
    (40.0, 'A2', .28, 'trem', 12), (40.0, 'C3', .22, 'trem', 12),
    (44.0, 'A1', .42, 'drum'), (44.5, 'A1', .28, 'drum'),
    (49.0, 'D2', .60, 'swell', 12), (49.0, 'A2', .45, 'swell', 12),
]

# eerie-layer: thin high tones in slowly beating pairs (pitch, beat in Hz, level), plus glassy shimmers
EERIE_LEN = 71.0
EERIE_PAIRS = [('A4', .13, .30), ('D5', .29, .50), ('F5', .61, .22), ('A5', .43, .32), ('D6', .19, .20), ('E6', .71, .08)]
EERIE_LAYER = [
    (3.0, 'A5', .20, 'shimmer'), (14.0, 'D6', .18, 'shimmer'), (27.0, 'F5', .20, 'shimmer'),
    (39.0, 'A5', .18, 'shimmer'), (52.0, 'D6', .14, 'shimmer'), (61.0, 'E5', .16, 'shimmer'),
]

# ====================================================================================================== pitch
STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
D_MINOR = {2, 4, 5, 7, 9, 10, 0}

def midi(name):
    pc, i = STEP[name[0]], 1
    while name[i] in 'b#': pc += -1 if name[i] == 'b' else 1; i += 1
    return pc + 12 * (int(name[i:]) + 1)

def hz(name):
    m = midi(name)
    if m % 12 not in D_MINOR: raise ValueError(f'{name} is not in D minor')
    return 440.0 * 2 ** ((m - 69) / 12)

# ====================================================================================================== helpers
def env_ar(n, attack, release_at=None, release=0.0):
    """Rises over `attack` s (raised cosine), falls over `release` s starting at `release_at` s."""
    t = np.arange(n) / SR
    e = np.ones(n)
    if attack > 0: e *= np.where(t < attack, 0.5 - 0.5 * np.cos(np.pi * np.clip(t / attack, 0, 1)), 1)
    if release_at is not None:
        e *= np.where(t < release_at, 1, 0.5 + 0.5 * np.cos(np.pi * np.clip((t - release_at) / max(release, 1e-3), 0, 1)))
    return e

def smooth(n, per_s, rng):
    """Slow random curve in about [-1, 1] with `per_s` new values per second (cosine interpolated)."""
    k = int(n / SR * per_s) + 3
    pts = rng.uniform(-1, 1, k)
    x = np.arange(n) / SR * per_s
    i = x.astype(int); f = x - i; f = 0.5 - 0.5 * np.cos(np.pi * f)
    return pts[i] * (1 - f) + pts[i + 1] * f

def pnoise(n, cycles, rng):
    """Smooth random curve in [-1, 1] that repeats exactly every n samples (at most `cycles` cycles per loop)."""
    spec = np.zeros(n // 2 + 1, complex)
    k = np.arange(1, cycles + 1)
    spec[1:cycles + 1] = (rng.normal(size=cycles) + 1j * rng.normal(size=cycles)) / k
    x = np.fft.irfft(spec, n)
    return x / np.abs(x).max()

def pan2(x, p):
    """Equal-power pan of a mono signal, p from -1 (left) to 1 (right)."""
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)

def peq(f0, gain_db, q):
    """Peaking EQ (RBJ cookbook) as one sos row."""
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A]); a = np.array([1 + al / A, -2 * c, 1 - al / A])
    return np.concatenate([b / a[0], a / a[0]])

def eq(x, rows): return sosfilt(np.array(rows), x, axis=0)
def lowpass(x, hz_, order=2): return sosfilt(butter(order, hz_, 'lp', fs=SR, output='sos'), x, axis=0)

def circ_filter(x, sos):
    """Zero-phase filter applied in the frequency domain: exact for a loop, since it wraps around."""
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR)
    _, h = sosfreqz(sos, worN=f, fs=SR)
    return np.fft.irfft(X * np.abs(h)[:, None], len(x), axis=0)

def saw(phase, dt):
    """Band-limited sawtooth (polyBLEP) from a running phase in cycles and the phase step per sample."""
    p = phase % 1.0; s = 2 * p - 1
    m = p < dt; x = p[m] / dt[m]; s[m] -= x + x - x * x - 1
    m = p > 1 - dt; x = (p[m] - 1) / dt[m]; s[m] -= x * x + x + x + 1
    return s

# ====================================================================================================== instruments
# Each returns a stereo signal; the event's velocity sets level and brightness.

def ks_string(f, vel, t60, bright, pos, rng, length):
    """Extended Karplus-Strong string: loss filter and an allpass for exact tuning inside the feedback loop."""
    P = SR / f; N = int(np.floor(P - 0.6)); d = P - 0.5 - N; c = (1 - d) / (1 + d)
    g = 10 ** (-3 / (f * t60))
    n = int(length * SR)
    ex = rng.uniform(-1, 1, N)
    ex = lfilter([1 - np.exp(-2 * np.pi * (250 + bright * vel * 3500) / SR)], [1, -np.exp(-2 * np.pi * (250 + bright * vel * 3500) / SR)], ex)
    ex -= ex.mean()
    k = max(1, int(round(pos * N))); ex2 = ex.copy(); ex2[k:] -= ex[:-k]            # where the string is plucked: at 1/5 of
                                                                                     # its length the 5th harmonic (F# on a D) is gone
    x = np.zeros(n); x[:N] = ex2
    a = np.zeros(N + 3); a[0] = 1; a[1] = c
    a[N] -= g * 0.5 * c; a[N + 1] -= g * (0.5 + 0.5 * c); a[N + 2] -= g * 0.5
    y = lfilter([1, c], a, x)
    y *= env_ar(n, 0.004)                                                          # a softened pluck
    return y

def harp(f, vel, rng, _len=None):
    t60 = float(np.clip(9.0 * (110 / f) ** 0.55, 2.2, 9))
    y = ks_string(f, vel, t60, bright=0.45, pos=rng.uniform(0.195, 0.205), rng=rng, length=t60 * 1.05)
    y = eq(y, [peq(180, 3, 1.2), peq(450, 2, 1.5)])
    y = lowpass(y, 3800)
    return pan2(y, float(np.clip((12 * np.log2(f / 293.7)) / 30, -0.4, 0.4)))

def lute(f, vel, rng, _len=None):
    t60 = float(np.clip(4.0 * (110 / f) ** 0.5, 1.4, 4.5))
    a = ks_string(f, vel, t60, bright=0.7, pos=rng.uniform(0.195, 0.205), rng=rng, length=t60 * 1.05)
    b = ks_string(f * 2 ** (0.9 / 1200), vel, t60 * 0.9, bright=0.7, pos=rng.uniform(0.195, 0.205), rng=rng, length=t60 * 1.05)
    y = eq(a + 0.8 * b, [peq(120, 4, 2), peq(280, 5, 2.5), peq(650, 3, 2), peq(1400, 2, 2)])
    y = lowpass(y, 4200)
    return pan2(y, rng.uniform(-0.25, 0.25))

def modal(f, partials, vel, rng, attack, length, bend_cents=0.0, bend_time=3.0, split=(0.3, 1.0)):
    """Sum of decaying partials, each a slightly split pair so it beats like a real bell or glass."""
    n = int(length * SR); t = np.arange(n) / SR
    bend = 2 ** (bend_cents * (1 - np.exp(-t / bend_time)) / 1200)
    y = np.zeros(n)
    for ratio, amp, t60 in partials:
        amp = amp * (vel ** (0.5 * max(0, ratio - 1)))                                # soft strikes have fewer highs
        for s in (-0.5, 0.5):
            fr = f * ratio + s * rng.uniform(*split)
            ph = 2 * np.pi * np.cumsum(fr * bend) / SR + rng.uniform(0, 2 * np.pi)
            y += 0.5 * amp * np.sin(ph) * 10 ** (-3 * t / t60)
    return y * env_ar(n, attack)

BELL = [(0.5, .40, 9.0), (1.0, .60, 6.0), (1.1892, .45, 5.0), (1.4983, .20, 3.5), (2.0, .50, 3.5), (2.6697, .15, 2.0), (2.9966, .12, 1.5)]
GLASS = [(1.0, 1.0, 8.0), (2.004, .18, 5.0), (3.012, .06, 3.0), (4.03, .03, 2.0)]

def bell(f, vel, rng, _len=None):
    y = lowpass(modal(f, BELL, vel, rng, attack=0.006, length=8.0), 3800)
    return pan2(y, rng.uniform(-0.3, 0.3))

def glass(f, vel, rng, _len=None, bend=0.0):
    y = lowpass(modal(f, GLASS, vel, rng, attack=0.03, length=8.0, bend_cents=bend, bend_time=3.0), 4000)
    return pan2(y, rng.uniform(-0.4, 0.4))

def glass_bend(f, vel, rng, _len=None): return glass(f, vel, rng, bend=-18.0)

def glass_pair(f, vel, rng, _len=None):
    a = lowpass(modal(f, GLASS, vel, rng, attack=0.03, length=9.0), 4000)
    b = lowpass(modal(f + 1.3, GLASS, vel, rng, attack=0.03, length=9.0), 4000)         # beats slowly against the first
    return pan2(a, -0.35) + pan2(b, 0.35)

def shimmer(f, vel, rng, _len=None):
    """A rubbed glass: slow attack, a faint flutter, dies away."""
    n = int(7.0 * SR); t = np.arange(n) / SR
    y = modal(f, GLASS[:3], vel, rng, attack=1.8, length=7.0, split=(0.1, 0.4))
    y *= (1 + 0.15 * np.sin(2 * np.pi * rng.uniform(4, 6) * t)) * env_ar(n, 0, 3.5, 3.5)
    return pan2(lowpass(y, 4000), rng.uniform(-0.6, 0.6))

def drum(f, vel, rng, _len=None):
    """Timpani-like membrane with a soft mallet: a low thud, no sharp crack. Kettle-drum modes are nearly harmonic,
    so the drum has a pitch (A); the out-of-key modes (1.742, 2.245) are kept faint."""
    n = int(3.0 * SR); t = np.arange(n) / SR
    glide = 1 + 0.015 * np.exp(-t / 0.04)
    y = np.zeros(n)
    for ratio, amp, t60 in [(1, 1, 1.6), (1.504, .45, .9), (1.742, .08, .5), (2.0, .25, .6), (2.245, .05, .4), (2.494, .06, .35)]:
        y += amp * np.sin(2 * np.pi * np.cumsum(f * ratio * glide) / SR) * 10 ** (-3 * t / t60)
    noise = lowpass(rng.normal(size=n), 350, 4) * np.exp(-t / 0.03) * 0.6
    y = lowpass((y + noise) * env_ar(n, 0.005), 1500)
    return pan2(y, 0.0)

def strings(f, vel, rng, length, trem=False, players=5):
    """A small section of low bowed strings: detuned saws with vibrato, bow noise and body resonances."""
    n = int((length + 0.5) * SR); t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for i, p in enumerate(np.linspace(-0.5, 0.5, players)):
        vib = rng.uniform(8, 14) * np.sin(2 * np.pi * rng.uniform(4.6, 5.6) * t + rng.uniform(0, 6.3)) * np.clip((t - 0.8) / 1.5, 0, 1)
        cents = rng.normal(0, 5) + vib + 3 * smooth(n, 0.5, rng)
        fi = f * 2 ** (cents / 1200)
        s = saw(np.cumsum(fi) / SR + rng.uniform(), fi / SR)
        if trem:                                                                     # fast short bow strokes, each player its own speed
            r = rng.uniform(6.5, 8.5)
            s *= 0.45 + 0.55 * np.abs(np.sin(np.pi * r * t + rng.uniform(0, 3))) ** 0.6
        start = int(rng.uniform(0, 0.15) * SR)                                       # players don't start together
        s[:start] = 0
        out += pan2(s, p)
    bow = lowpass(sosfilt(butter(2, 400, 'hp', fs=SR, output='sos'), rng.normal(size=n)), 2500) * 0.12
    out += pan2(bow, 0.0)
    out = eq(out, [peq(140, 4, 1.5), peq(300, 3, 1.8), peq(700, 2, 2)])
    out = lowpass(out, 2200, 4)
    if trem: e = env_ar(n, 2.0, length - 2.5, 2.5)
    else: e = np.sin(np.pi * np.clip(t / length, 0, 1)) ** 1.3                       # a slow swell up and down
    return out * e[:, None]

def swell(f, vel, rng, length): return strings(f, vel, rng, length)
def trem(f, vel, rng, length): return strings(f, vel, rng, length, trem=True, players=4)

def pad(f, vel, rng, length, attack=6.0, release=6.0, voices=4):
    """Soft additive pad: detuned voices, each harmonic drifting in level on its own."""
    n = int((length + release) * SR); t = np.arange(n) / SR
    out = np.zeros((n, 2))
    K = int(min(2000 / f, 14))
    for p in np.linspace(-0.6, 0.6, voices):
        cents = rng.normal(0, 6) + 2 * smooth(n, 0.3, rng)
        ph = 2 * np.pi * np.cumsum(f * 2 ** (cents / 1200)) / SR
        s = np.zeros(n)
        for k in range(1, K + 1):
            s += k ** -1.6 * (1 + 0.6 * smooth(n, rng.uniform(0.05, 0.25), rng)) * np.sin(k * ph + rng.uniform(0, 6.3))
        out += pan2(s, p)
    out = lowpass(out, 1800)
    return out * env_ar(n, attack, length, release)[:, None]

# instrument -> (function, level, dry, reverb send)
INSTR = {
    'harp': (harp, 1.00, 0.85, 0.55), 'lute': (lute, 0.90, 0.90, 0.45), 'bell': (bell, 0.45, 0.70, 0.75),
    'glass': (glass, 0.50, 0.60, 0.85), 'glass-bend': (glass_bend, 0.50, 0.60, 0.85), 'glass-pair': (glass_pair, 0.40, 0.60, 0.85),
    'shimmer': (shimmer, 0.50, 0.45, 1.00), 'drum': (drum, 0.90, 0.80, 0.50),
    'swell': (swell, 0.50, 0.70, 0.65), 'trem': (trem, 0.35, 0.65, 0.70), 'pad': (pad, 0.25, 0.55, 0.85),
}

def note(ev, rng):
    t, p, vel, inst, *length = ev
    if inst == 'bell' and midi(p) % 12 not in (2, 9): raise ValueError(f'bell on {p}: bells only on D or A')
    fn, level, dry, send = INSTR[inst]
    y = fn(hz(p), vel, rng, length[0] if length else None)
    y = y / (np.abs(y).max() + 1e-12) * level * vel ** 1.3
    return int(round(t * SR)), y, dry, send

# ====================================================================================================== the room
def hall(rng, seconds=4.6):
    """One dark hall for everything: decorrelated noise per channel, highs dying out much sooner than lows."""
    n = int(seconds * 1.25 * SR); t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    bands = [(None, 250, 4.8), (250, 900, 4.4), (900, 2500, 3.2), (2500, 6000, 1.8), (6000, None, 0.8)]
    for lo, hi, t60 in bands:
        noise = rng.normal(size=(n, 2))
        sos = butter(4, hi, 'lp', fs=SR, output='sos') if lo is None else butter(4, lo, 'hp', fs=SR, output='sos') if hi is None \
            else butter(4, [lo, hi], 'bp', fs=SR, output='sos')
        ir += sosfilt(sos, noise, axis=0) * (10 ** (-3 * t / t60))[:, None]
    ir *= np.clip(t / 0.08, 0, 1)[:, None] ** 2                                      # diffuse build-up
    for d, g in zip(rng.uniform(0.012, 0.07, 8), rng.uniform(0.2, 0.6, 8)):          # a few early reflections
        ir[int(d * SR), rng.integers(2)] += g * 0.4
    ir = np.vstack([np.zeros((int(0.025 * SR), 2)), ir])                            # pre-delay
    ir = lowpass(ir, 5000)
    return ir / np.sqrt((ir ** 2).sum(0).mean())

# ====================================================================================================== rendering
def place(events, rng):
    """Renders events into a dry bus and a reverb-send bus (no length limit)."""
    parts = [note(ev, rng) for ev in events]
    n = max(s + len(y) for s, y, _, _ in parts)
    dry, send = np.zeros((n, 2)), np.zeros((n, 2))
    for s, y, d, w in parts:
        dry[s:s + len(y)] += y * d; send[s:s + len(y)] += y * w
    return dry, send

def reverb(send, ir):
    l = 0.7 * send[:, 0] + 0.3 * send[:, 1]; r = 0.3 * send[:, 0] + 0.7 * send[:, 1]
    return np.stack([fftconvolve(l, ir[:, 0]), fftconvolve(r, ir[:, 1])], 1)

def fold(x, n):
    """Adds everything past n samples back onto the start: the loop then wraps around seamlessly."""
    out = np.zeros((n, 2))
    for i in range(0, len(x), n): seg = x[i:i + n]; out[:len(seg)] += seg
    return out

TONE = np.vstack([butter(2, 35, 'hp', fs=SR, output='sos'), butter(2, 5000, 'lp', fs=SR, output='sos')])   # dark and soft

def render_phrase(events, rng, ir):
    dry, send = place(events, rng)
    wet = reverb(send, ir)                                                           # len(dry) + len(ir) - 1 samples
    y = np.vstack([dry, np.zeros((len(wet) - len(dry), 2))]) + wet
    y = circ_filter(np.vstack([y, np.zeros((SR, 2))]), TONE)[:len(y)]
    a = np.abs(y).max(1); end = np.flatnonzero(a > a.max() * 10 ** (-66 / 20))[-1]     # cut where it has rung out
    y = y[:end + int(0.05 * SR)]
    fo = int(0.5 * SR); y[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo))[:, None] ** 2
    return y

def render_loop(L, events, rng, ir, continuous=None):
    n = int(round(L * SR))
    if events:
        dry, send = place([(t % L, *rest) for t, *rest in events], rng)
        dry, send = fold(dry, n), fold(send, n)
    else: dry, send = np.zeros((n, 2)), np.zeros((n, 2))
    if continuous is not None:                                                       # already periodic: (dry, send)
        dry += continuous[0]; send += continuous[1]
    y = dry + fold(reverb(send, ir), n)
    return circ_filter(y, TONE)

def periodic_tone(n, L, f, rng, voices=3, cents=4.0, fmax=1200.0, tilt=1.8, cycles=6):
    """A drone tone that repeats exactly every L seconds: every frequency is a whole number of cycles per loop."""
    q = lambda x: round(x * L) / L
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for p in np.linspace(-0.5, 0.5, voices):
        fv = q(f * 2 ** (rng.normal(0, cents) / 1200))
        s = np.zeros(n)
        for k in range(1, int(fmax / fv) + 1):
            s += k ** -tilt * (1 + 0.5 * pnoise(n, cycles, rng)) * np.sin(2 * np.pi * q(k * fv) * t + rng.uniform(0, 6.3))
        out += pan2(s, p)
    return out

def bed(rng, ir):
    L = BED_LEN; n = int(L * SR)
    drone = sum(periodic_tone(n, L, hz(p), rng) * lvl for p, lvl in BED_DRONE)
    drone *= (0.8 + 0.2 * pnoise(n, 4, rng))[:, None]
    breath = np.fft.irfft(np.fft.rfft(rng.normal(size=(n, 2)), axis=0) * band(n, 250, 1200)[:, None], n, axis=0)   # "air" in the room
    breath *= (0.5 + 0.5 * pnoise(n, 5, rng))[:, None] * 0.04 / (breath.std() + 1e-12) * np.abs(drone).max()
    cont = (drone * 0.25 + breath, drone * 0.15 + breath)
    events = []
    for i, (start, notes) in enumerate(BED_CHORDS):
        for p in notes: events.append((start - 3.0, p, 0.6, 'pad', 19.0))
    return render_loop(L, events, rng, ir, cont)

def band(n, lo, hi):
    f = np.fft.rfftfreq(n, 1 / SR)
    return 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4) / np.sqrt(1 + (f / hi) ** 4)

def eerie(rng, ir):
    L = EERIE_LEN; n = int(L * SR); t = np.arange(n) / SR
    q = lambda x: round(x * L) / L
    dry = np.zeros((n, 2))
    for p, beat, lvl in EERIE_PAIRS:
        f = hz(p); e = (0.15 + 0.85 * (0.5 + 0.5 * pnoise(n, 3, rng))) ** 2
        for fr, side in ((q(f), -0.5), (q(f + beat), 0.5)):
            s = np.sin(2 * np.pi * fr * t + rng.uniform(0, 6.3)) + 0.08 * np.sin(2 * np.pi * q(2 * fr) * t)
            dry += pan2(s * e * lvl, side * rng.uniform(0.4, 1))
    dry *= 0.12
    return render_loop(L, EERIE_LAYER, rng, ir, (dry * 0.6, dry * 0.8))

# ====================================================================================================== level and encode
meter = pyln.Meter(SR)

def true_peak(y): return 20 * np.log10(np.abs(resample_poly(np.vstack([y, np.zeros((64, 2))]), 4, 1, axis=0)).max() + 1e-12)

def loudest(y, w=0.4):
    """Loudness of the loudest 0.4 s, as for the one-shots."""
    m = pyln.Meter(SR, block_size=w); W = int(w * SR); best = -120.0
    z = np.vstack([y, np.zeros((max(0, W - len(y)), 2))])
    for i in range(0, len(z) - W + 1, int(0.05 * SR)):
        v = m.integrated_loudness(z[i:i + W])
        if np.isfinite(v): best = max(best, v)
    return best

def limit(y, ceil, wrap):
    need = np.minimum(1.0, ceil / (np.abs(y).max(1) + 1e-12)); w = int(0.02 * SR) | 1
    mode = 'wrap' if wrap else 'nearest'
    return y * uniform_filter1d(minimum_filter1d(need, w, mode=mode), w, mode=mode)[:, None]

def level(y, target, loop, ceil_db=-1.5, max_limit=3.0):
    """Loops to `target` LUFS over the file, phrases to `target` LUFS in their loudest 0.4 s; true peak under -1.5 dB."""
    l = meter.integrated_loudness(y) if loop else loudest(y)
    g = target - l; over = true_peak(y) + g - ceil_db
    if over > max_limit: g -= over - max_limit                                       # don't squash it: stay a little quieter
    y = y * 10 ** (g / 20); c = 10 ** (ceil_db / 20)
    for _ in range(8):
        if true_peak(y) <= ceil_db - 0.05: break
        y = limit(y, c, loop); c *= 10 ** (-0.3 / 20)
    return y

def encode_phrase(y, path):
    subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'libopus', '-b:a', '96k',
                    '-vbr', 'on', '-application', 'audio', '-map_metadata', '-1', path], input=y.astype(np.float32).tobytes(), check=True)

def write_wav(y, path):
    from scipy.io import wavfile
    wavfile.write(path, SR, y.astype(np.float32))

# ====================================================================================================== main
def jobs():
    j = {}
    for name, evs in {**CALM_PHRASES, **TENSE_HITS, **EERIE_BELLS}.items(): j[name] = ('phrase', evs)
    j['calm-bed'] = ('loop', bed)
    j['tense-layer'] = ('loop', lambda rng, ir: render_loop(TENSE_LEN, TENSE_LAYER, rng, ir))
    j['eerie-layer'] = ('loop', eerie)
    return j

def main(argv):
    wav = None
    if '--wav' in argv: i = argv.index('--wav'); wav = argv[i + 1]; del argv[i:i + 2]; os.makedirs(wav, exist_ok=True)
    J = jobs(); names = argv or list(J)
    for nm in names:
        if nm not in J: raise SystemExit(f'Unknown piece: {nm}. Known: {", ".join(J)}')
    os.makedirs(OUT, exist_ok=True)
    ir = hall(np.random.default_rng(SEED))                                           # the same room for every piece
    for nm in names:
        kind, what = J[nm]
        rng = np.random.default_rng([SEED, zlib.crc32(nm.encode())])                 # repeatable per piece
        if kind == 'phrase':
            y = level(render_phrase(what, rng, ir), -18.0, loop=False)
            encode_phrase(y, os.path.join(OUT, nm + '.ogg'))
            lufs = loudest(y)
        else:
            y = level(what(rng, ir), -23.0, loop=True)
            ogg_loop.encode(FF, y, os.path.join(OUT, nm + '.ogg'), '128k')
            lufs = meter.integrated_loudness(y)
        if wav: write_wav(y, os.path.join(wav, nm + '.wav'))
        print(f'{nm:14} {len(y) / SR:6.1f} s  {lufs:6.1f} LUFS{" (loudest 0.4 s)" if kind == "phrase" else ""}  '
              f'true peak {true_peak(y):5.1f} dB', flush=True)

if __name__ == '__main__':
    main(sys.argv[1:])
