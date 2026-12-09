"""Measures the rendered music in Audio/music/: what can be measured, not whether it sounds good.

    tools/audio/.venv/Scripts/python -I tools/music/check.py [other .ogg files to analyse for pitch, e.g. dark-drone]

Per file: length, loudness (loops over the whole file, phrases in their loudest 0.4 s), true peak, share of energy
above 4 kHz, and for loops the loop point (waveform jump, and high-frequency energy at the wrap compared with the 2 s around it, as a
stricter tools/audio/clicks.py). Then a pitch analysis: per 0.68 s frame the strongest notes (harmonic salience, the
fundamental must be present), counted by pitch class. Notes outside D minor are listed.
"""
import glob, os, sys, subprocess
import numpy as np, pyloudnorm as pyln, imageio_ffmpeg
from scipy.signal import butter, sosfilt, resample_poly, stft

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 48000
NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'G#', 'A', 'Bb', 'B']
D_MINOR = {2, 4, 5, 7, 9, 10, 0}
meter = pyln.Meter(SR)

def decode(p):
    out = subprocess.run([FF, '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).reshape(-1, 2).astype(np.float64)

def true_peak(y, loop):
    z = np.vstack([y[-2400:], y, y[:2400]]) if loop else np.vstack([y, np.zeros((64, 2))])
    return 20 * np.log10(np.abs(resample_poly(z, 4, 1, axis=0)).max() + 1e-12)

def loudest(y, w=0.4):
    m = pyln.Meter(SR, block_size=w); W = int(w * SR); best = -120.0
    for i in range(0, max(1, len(y) - W + 1), int(0.05 * SR)):
        v = m.integrated_loudness(y[i:i + W]) if len(y) >= W else -120
        if np.isfinite(v): best = max(best, v)
    return best

def above_4k(y):
    f, _, Z = stft(y.mean(1), SR, nperseg=4096)
    P = (np.abs(Z) ** 2).sum(1)
    return 10 * np.log10(P[f > 4000].sum() / P.sum() + 1e-15)

def seam(y):
    """(wrap jump vs the file's 99.9th percentile step, high-frequency energy at the loop point in dB above the 2 s
    around it). A click shows as several dB above its surroundings; the music's own swells don't."""
    m = y.mean(1); typ = np.percentile(np.abs(np.diff(m)), 99.9); wrap = abs(m[0] - m[-1])
    hp = butter(4, 6000, 'hp', fs=SR, output='sos'); W = 192
    loop = np.vstack([y[-2 * SR:], y, y[:2 * SR]]); h = sosfilt(hp, loop, axis=0)[SR:]  # skip filter warm-up
    e = np.sqrt((h[:len(h) // W * W].reshape(-1, W, 2) ** 2).mean((1, 2))) + 1e-12; k = SR // W   # loop point
    around = np.median(np.concatenate([e[k - 2 * k // 2 - 1:k - 3], e[k + 3:k + k + 1]]))
    at_ = e[k - 2:k + 3].max()
    return wrap / typ, float(20 * np.log10(at_ / around)), float(20 * np.log10(at_))

HARMONICS = {12, 19, 24, 28, 31, 34, 36}   # semitones from a note to its 2nd to 8th harmonic
FROM_OCTAVE = {16, 22}                     # the 5th and 7th harmonic seen from the 2nd: plucked strings often have a weak
                                           # fundamental, so their octave is what stands out
OVERTONE_SHARE = 0.08                      # what's left after pruning is mostly overtones of in-key notes (the 3rd harmonic
                                           # of E is B); the renderer refuses any written note outside D minor

def notes(y, top_db=12.0):
    """Per frame, the notes that stand out: local maxima of harmonic salience within top_db of the frame's strongest,
    whose fundamental is present, and that aren't simply an overtone of a stronger note in the same frame.
    Frames are 0.68 s long, so low notes a semitone apart are told apart."""
    f, _, Z = stft(y.mean(1), SR, nperseg=32768, noverlap=16384)
    P = np.abs(Z) ** 2; C = np.vstack([np.zeros((1, P.shape[1])), np.cumsum(P, 0)])
    df = f[1]
    def band(fc):
        lo = np.clip((fc * 2 ** (-1 / 24) / df).astype(int), 0, len(f)); hi = np.clip((fc * 2 ** (1 / 24) / df).astype(int) + 1, 0, len(f))
        return C[hi] - C[lo]
    ms = np.arange(33, 97); fm = 440 * 2 ** ((ms - 69) / 12)
    E1 = band(fm)
    S = sum(w * band(fm * h) for h, w in zip(range(1, 6), [1, .5, .33, .25, .2]))
    loud = P.sum(0) > P.sum(0).max() * 1e-4                                          # skip silent frames
    counts = np.zeros(12)
    for j in np.flatnonzero(loud):
        s, e1 = S[:, j], E1[:, j]
        peak = (s >= np.roll(s, 1)) & (s >= np.roll(s, -1)) & (s > s.max() * 10 ** (-top_db / 10)) & (e1 > e1.max() * 0.1)
        idx = sorted(np.flatnonzero(peak), key=lambda i: -s[i]); kept = []
        for i in idx:
            if not any(ms[i] - ms[k] in HARMONICS | FROM_OCTAVE for k in kept): kept.append(i)
        for i in kept: counts[ms[i] % 12] += s[i] / s.max()
    return counts / max(counts.sum(), 1e-12)

def main(extra):
    files = sorted(glob.glob(os.path.join(ROOT, 'Audio', 'music', '*.ogg')))
    bad = 0
    print(f'{"file":16} {"sec":>6} {"LUFS":>6} {"peak":>6} {">4kHz":>6}  loop point            out of key')
    for p in files + extra:
        nm = os.path.basename(p)[:-4]; y = decode(p)
        loop = nm.endswith(('-bed', '-layer')) or p in extra
        lufs = meter.integrated_loudness(y) if loop else loudest(y)
        tp = true_peak(y, loop); hf = above_4k(y)
        s = ''
        ok = tp <= -1.5 and (p in extra or abs(lufs - (-23 if loop else -18)) < 0.5)
        if loop and p not in extra:
            jump, rise, absdb = seam(y); s = f'jump {jump:4.2f}x, hf {rise:+4.1f} dB'
            ok &= jump < 1 and (rise < 3 or absdb < -75)                             # below -75 dBFS above 6 kHz: inaudible
        pc = notes(y); out = {NAMES[i]: pc[i] for i in range(12) if i not in D_MINOR and pc[i] > 0.01}
        if p not in extra: ok &= sum(pc[i] for i in range(12) if i not in D_MINOR) < OVERTONE_SHARE
        bad += not ok
        top = ', '.join(f'{NAMES[i]} {pc[i] * 100:.0f}%' for i in np.argsort(-pc)[:4])
        print(f'{nm:16} {len(y) / SR:6.1f} {lufs:6.1f} {tp:6.1f} {hf:6.1f}  {s:21} '
              f'{", ".join(f"{k} {v * 100:.0f}%" for k, v in out.items()) or "none":22} | strongest: {top}  {"" if ok else "CHECK"}')
    print('files needing a look:', bad)

if __name__ == '__main__':
    main([os.path.abspath(a) for a in sys.argv[1:]])
