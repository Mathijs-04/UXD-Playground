"""Read-only inspection of every one-shot."""
import glob, os, re, subprocess, sys
import numpy as np, imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 48000; ROOT = sys.argv[1]
def lufs_momentary_max(y):
    import pyloudnorm as pyln
    m = pyln.Meter(SR, block_size=0.4); w = int(.4 * SR)
    if len(y) < w: y = np.vstack([y, np.zeros((w - len(y), 2))])
    best = -120
    for i in range(0, len(y) - w + 1, int(.1 * SR)):
        try: v = m.integrated_loudness(y[i:i + w])
        except Exception: continue
        if np.isfinite(v): best = max(best, v)
    return best
print('file|codec|sec|ch|peak|lufsMomMax|leadMs|tailMs|startAbs|endAbs|dc|clip')
for p in sorted(glob.glob(f'{ROOT}/Audio/oneshots/**/*.*', recursive=True)):
    rel = os.path.relpath(p, ROOT).replace('\\', '/')
    hdr = subprocess.run([FF, '-hide_banner', '-i', p], capture_output=True, text=True, encoding='utf8', errors='replace').stderr
    a = re.search(r'Audio: (\w+)[^,]*, (\d+) Hz, ([\w.]+)', hdr)
    y = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
    m = np.abs(y).max(1); pk = m.max(); thr = pk * 10 ** (-50 / 20)
    on = np.flatnonzero(m > thr); lead = on[0] / SR * 1000; tail = (len(y) - on[-1]) / SR * 1000
    print('|'.join(map(str, [rel, '/'.join(a.groups()) if a else '?', round(len(y) / SR, 2), 'mono' if np.allclose(y[:, 0], y[:, 1]) else 'stereo', round(20 * np.log10(pk), 1), round(lufs_momentary_max(y), 1),
        round(lead), round(tail), round(20 * np.log10(np.abs(y[:48]).max() / pk + 1e-9), 1), round(20 * np.log10(np.abs(y[-48:]).max() / pk + 1e-9), 1), round(float(np.abs(y.mean(0)).max()), 4), int((np.abs(y) > .999).sum())])))
