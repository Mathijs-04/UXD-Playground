"""The panel's own sounds: synthesised here, from the materials each control is made of, so no files need sourcing.

    tools/audio/.venv/Scripts/python -I tools/ui-sounds/render.py [name ...]     (no names: all of them)

Writes ui/sfx/<name>-<n>.ogg (Ogg Opus, mono, 48 kHz): several variants of each sound, so repeated presses never sound
like a machine. ui/sfx.js plays them. Every sound is built from the same few parts:
  - modes: a struck object rings at a few inharmonic frequencies, each dying away at its own rate
  - grit: a burst of band-passed noise, the rough contact of stone or metal
  - thump: a low sine that dies fast, the weight behind an impact
  - click: a soft snap, a few milliseconds of noisy body and a small catch after it (keys, arrows, bolt, seal, ticks)
and they all pass through one small stone room, almost dry for the clicks, so they sound like they share a place.
"""
import os, sys, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
import pyloudnorm as pyln, imageio_ffmpeg

SR = 48000
FF = imageio_ffmpeg.get_ffmpeg_exe()
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'ui', 'sfx')
METER = pyln.Meter(SR, block_size=0.4)


class Part(np.ndarray):
    """A sound part. Adding two parts pads the shorter one with silence, so parts of any length mix."""
    def __add__(self, o):
        if isinstance(o, np.ndarray) and o.ndim == 1 and len(o) != len(self):
            n = max(len(self), len(o))
            a, b = np.zeros(n), np.zeros(n)
            a[:len(self)] = self; b[:len(o)] = o
            return (a + b).view(Part)
        return np.ndarray.__add__(self, o)
    __radd__ = __add__

    def __iadd__(self, o):
        return self.__add__(o)


def P(x):
    return np.asarray(x, float).view(Part)


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def at(x, t0, total):
    """Place x at t0 seconds in a buffer `total` seconds long."""
    y = np.zeros(int(total * SR))
    i = int(t0 * SR)
    n = min(len(x), len(y) - i)
    y[i:i + n] += x[:n]
    return P(y)


def modes(freqs, decays, amps, dur, rng, attack=0.0004):
    t = tt(dur)
    y = np.zeros_like(t)
    for f, d, a in zip(freqs, decays, amps):
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / d)
    return P(y * np.clip(t / attack, 0, 1))


def band(x, lo=None, hi=None, order=2):
    if lo and hi:
        sos = butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    elif lo:
        sos = butter(order, lo, 'highpass', fs=SR, output='sos')
    else:
        sos = butter(order, hi, 'lowpass', fs=SR, output='sos')
    return P(sosfilt(sos, x))


def grit(dur, lo, hi, decay, rng, attack=0.0003):
    t = tt(dur)
    n = band(rng.standard_normal(len(t)), lo, hi)
    n /= np.abs(n).max() + 1e-9
    return P(n * np.exp(-t / decay) * np.clip(t / attack, 0, 1))


def thump(f, decay, dur, drop=0.25):
    """A low sine that falls a little in pitch as it dies: the weight of the impact."""
    t = tt(dur)
    ph = 2 * np.pi * np.cumsum(f * (1 - drop * (1 - np.exp(-t / decay)))) / SR
    return P(np.sin(ph) * np.exp(-t / decay) * np.clip(t / 0.001, 0, 1))


def room(x, rng, size=0.16, wet=0.16, taps=True):
    """A small stone room: a few early reflections and a short, dark tail. Clicks go in without the early
    reflections (taps=False): a few milliseconds apart, they colour a short click into a hollow, bamboo-like tone."""
    n = int(size * 3 * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t / size * 3)
    ir = band(ir, hi=5200)
    for d, g in ((0.0071, 0.5), (0.0113, 0.35), (0.0167, 0.28), (0.0239, 0.2)) if taps else ():
        ir[int(d * SR)] += g
    ir /= np.sqrt((ir ** 2).sum())
    w = fftconvolve(x, ir)[:len(x) + n]
    dry = np.concatenate([x, np.zeros(n)])
    return P(dry) + P(wet * w * 3)


def finish(x, target, peak_db=-3.0):
    """Clean the ends, trim the silent tail, and set the level: `target` is the loudness (LUFS) of the loudest
    0.4 s, the way the library measures one-shots (they sit at -18; these sit well under them)."""
    x = band(x, lo=45)
    x -= x.mean()
    env = np.abs(x)
    last = np.nonzero(env > env.max() * 10 ** (-58 / 20))[0][-1]
    x = x[:last + int(0.01 * SR)]
    fade = int(0.006 * SR)
    x[-fade:] *= np.linspace(1, 0, fade) ** 2
    padded = np.concatenate([x, np.zeros(max(0, int(0.4 * SR) - len(x)))])
    loud = METER.integrated_loudness(padded)
    x = x * 10 ** ((target - loud) / 20)
    pk = np.abs(x).max()
    if pk > 10 ** (peak_db / 20):
        x *= 10 ** (peak_db / 20) / pk
    return x


# ------------------------------------------------------------------ the sounds
def click(rng, lo, hi, decay, snap=1.0, weight=0.0, wf=110, snap_lo=2500, snap_hi=14000):
    """One heavy mechanical click: a hard, broadband snap of about a millisecond, the knock of the part's body as
    band-passed noise (too short and too broad to have a pitch), and, if it's heavy, a low push that's over within a
    cycle or two. No ringing modes: a ring that lasts long enough to have a pitch is what sounds like wood or bamboo."""
    x = grit(0.006, snap_lo, snap_hi, 0.0007, rng) * snap + grit(decay * 7, lo, hi, decay, rng, attack=0.0005)
    if weight:
        x = x + thump(wf * rng.uniform(0.95, 1.05), 0.012, 0.06, drop=0.1) * weight
    return x


def dry_room(x, rng):
    """The clicks' room: no early reflections, and nothing above 7 kHz (that's where a click turns harsh)."""
    return room(band(x, hi=7000), rng, size=0.1, wet=0.08, taps=False)


def key(v, rng):
    """A stone key pressed like a clicky button: a small, light click and the catch releasing just after. Light means
    the body sits in the upper mids and is over in a few milliseconds; soft means the snap stops at 8 kHz."""
    x = at(click(rng, 700, 3500, 0.0035, snap=0.24, weight=0.08, wf=200, snap_hi=8000), 0, 0.08)
    x += at(click(rng, 900, 4500, 0.0025, snap=0.15, snap_hi=8000) * 0.35, rng.uniform(0.008, 0.012), 0.08)
    return finish(dry_room(x, rng), -31, peak_db=-9)   # peaks capped: a click is mostly edge


def socket(v, rng):
    """A brass ring turned into its detent: a small catch, then a clean click home with a short brass glint. Made
    clickier and drier on 2026-12-09: the click home is one of the panel's clicks, the ring is brief and quiet, the
    catch sits close before it (further apart, two similar hits read as an echo), and the room is almost dry."""
    k = rng.uniform(0.97, 1.03)
    ring = lambda a: modes([2350 * k, 3810 * k, 5560 * k], [0.022, 0.016, 0.011], [a, a * 0.6, a * 0.3], 0.08, rng)
    catch = click(rng, 1500, 6000, 0.0018, snap=0.15, snap_hi=8000) * 0.25
    home = click(rng, 1000, 5000, 0.003, snap=0.35, weight=0.06, wf=300, snap_hi=8000) + ring(0.07)
    x = at(catch, 0, 0.12) + at(home, rng.uniform(0.012, 0.016), 0.12)
    return finish(room(band(x, hi=8000), rng, size=0.08, wet=0.04, taps=False), -29, peak_db=-7.5)


def arrow(v, rng):
    """The small arrow buttons: the key's click, a little smaller and brighter."""
    x = at(click(rng, 900, 4500, 0.0028, snap=0.24, snap_hi=8500), 0, 0.08)
    x += at(click(rng, 1100, 5000, 0.002, snap=0.12, snap_hi=8500) * 0.25, rng.uniform(0.007, 0.01), 0.08)
    return finish(dry_room(x, rng), -32, peak_db=-9)   # peaks capped: a click is mostly edge


def tick(v, rng):
    """One notch of a dial (Threat, Eeriness, Volume): a tiny ratchet tick. The page pitches it with the value.
    Brought a little toward the light clicks on 2026-12-09: a softer top (nothing above 8 kHz), less ring, a touch of
    the clicks' noisy body, and the dry room."""
    x = grit(0.012, 2000, 8000, 0.0012, rng) * 0.8
    x = at(x, 0, 0.05) + at(modes([3150 * rng.uniform(0.97, 1.03), 5200], [0.006, 0.0035], [0.2, 0.07], 0.04, rng), 0, 0.05)
    x += at(modes([1650], [0.008], [0.14], 0.04, rng), 0.0015, 0.05) + at(grit(0.02, 900, 4000, 0.002, rng, attack=0.0005) * 0.3, 0.0005, 0.05)
    return finish(dry_room(x, rng), -34, peak_db=-9)


def bolt(v, rng, home=True):
    """The bolt clicking into place at either end of its slot: a small catch, then a fuller click as it seats. Still a
    light click, just the fullest on the panel; shot home (inside) a touch lower and fuller than drawn back."""
    k = 1.0 if home else 1.15
    trip = click(rng, 1200 * k, 5000, 0.002, snap=0.18, snap_hi=8000) * 0.4
    seat = click(rng, 500 * k, 3000 * k, 0.005, snap=0.3, weight=0.15 if home else 0.1, wf=160 * k, snap_hi=8000)
    t1 = rng.uniform(0.014, 0.018)
    x = at(trip, 0, 0.1) + at(seat, t1, 0.1)
    return finish(dry_room(x, rng), -30.5 if home else -31.5, peak_db=-9)   # peaks capped: a click is mostly edge


def bolt_in(v, rng):
    return bolt(v, rng, True)


def bolt_out(v, rng):
    return bolt(v, rng, False)


def seal(v, rng, hi, second):
    """The seal pressed like a good clicky button: a crisp click, then a smaller one as it latches."""
    x = at(click(rng, 800, hi, 0.003, snap=0.3, weight=0.1, wf=220, snap_hi=8500), 0, 0.1)
    x += at(click(rng, 1000, hi, 0.0022, snap=0.18, snap_hi=8500) * second, rng.uniform(0.02, 0.028), 0.1)
    return finish(dry_room(x, rng), -30.5, peak_db=-9)   # peaks capped: a click is mostly edge


def seal_play(v, rng):
    return seal(v, rng, 4000, 0.45)


# name: (function, variants, seed). The seeds are fixed per sound, so re-rendering one never changes another.
SOUNDS = {'key': (key, 4, 4000), 'socket': (socket, 4, 4050), 'arrow': (arrow, 3, 4150), 'tick': (tick, 4, 4200),
          'bolt-in': (bolt_in, 3, 4250), 'bolt-out': (bolt_out, 3, 4300), 'seal-play': (seal_play, 2, 4450)}
# (seal-pause, seed 4500, was removed 2026-12-09: the panel is silent while the soundscape plays, so Pause makes no sound)


def encode(x, path):
    pcm = np.clip(x, -1, 1).astype('<f4').tobytes()
    subprocess.run([FF, '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-',
                    '-c:a', 'libopus', '-b:a', '64k', '-application', 'audio', path], input=pcm, check=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    wav = '--wav' in sys.argv                     # also write .wav copies (for listening outside the browser)
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or list(SOUNDS)
    for name in names:
        fn, n, seed = SOUNDS[name]
        for v in range(n):
            rng = np.random.default_rng(seed + v)
            x = fn(v, rng)
            encode(x, os.path.join(OUT, f'{name}-{v + 1}.ogg'))
            if wav:
                import wave
                with wave.open(os.path.join(OUT, f'{name}-{v + 1}.wav'), 'wb') as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
                    w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
            pk = 20 * np.log10(np.abs(x).max())
            print(f'{name}-{v + 1}: {len(x) / SR * 1000:.0f} ms, peak {pk:.1f} dB')
