"""Read-only inspection of every loop in Audio/ (never writes inside the project)."""
import glob, json, os, re, subprocess, sys
import numpy as np, pyloudnorm as pyln, imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 48000
ROOT = sys.argv[1]
def probe(p):
    r = subprocess.run([FF, '-hide_banner', '-i', p], capture_output=True, text=True, encoding='utf8', errors='replace').stderr
    a = re.search(r'Audio: ([^\n]+)', r); b = re.search(r'bitrate: (\d+) kb/s', r)
    return (a[1] if a else '?'), (int(b[1]) if b else 0)
def decode(p):
    r = subprocess.run([FF, '-v', 'error', '-i', p, '-map', '0:a:0', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2)
files = sorted(glob.glob(f'{ROOT}/Audio/*.*') + glob.glob(f'{ROOT}/Audio/loops/**/*.*', recursive=True))
meter = pyln.Meter(SR); rows = []
for p in files:
    rel = os.path.relpath(p, ROOT).replace('\\', '/'); codec, kbps = probe(p); y = decode(p); m = y.mean(1)
    d = len(y) / SR; lufs = meter.integrated_loudness(y.astype('float64'))
    w = 4800  # 100 ms windows
    env = 20 * np.log10(np.sqrt((m[:len(m) // w * w].reshape(-1, w) ** 2).mean(1)) + 1e-9)
    body = np.median(env)
    fin = next((i for i, v in enumerate(env) if v > body - 6), 0) / 10      # seconds until the level reaches the body
    fout = next((i for i, v in enumerate(env[::-1]) if v > body - 6), 0) / 10
    step = np.abs(np.diff(m[::7])).mean() + 1e-9; jump = abs(m[-1] - m[0]) / step
    seam = env[-5:].mean() - env[:5].mean()
    c = float(np.corrcoef(y[::3, 0], y[::3, 1])[0, 1]) if y[:, 0].std() > 0 and not np.allclose(y[:, 0], y[:, 1]) else 1.0
    rows.append(dict(file=rel, codec=codec.split(',')[0] + ',' + ','.join(codec.split(',')[1:3]), kbps=kbps, sec=round(d, 1), lufs=round(lufs, 1),
                     peak=round(20 * np.log10(np.abs(y).max() + 1e-9), 1), over=int((np.abs(y) > 1).sum()), fadeIn=fin, fadeOut=fout,
                     seamJump=round(float(jump), 1), seamDb=round(float(seam), 1), corr=round(c, 2), lvlRange=round(float(np.percentile(env, 95) - np.percentile(env, 5)), 1)))
for r in rows: print('|'.join(str(v) for v in r.values()))
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'measure_loops.json'), 'w'), indent=1, default=float)
