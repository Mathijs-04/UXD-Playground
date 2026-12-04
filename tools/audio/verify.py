"""Check every staged loop: decodes, length, loudness, true peak, loop point and no fades at the ends."""
import glob, json, os, re, subprocess, sys
import numpy as np, pyloudnorm as pyln, imageio_ffmpeg
from scipy.signal import resample_poly
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 48000; D = sys.argv[1]; meter = pyln.Meter(SR); bad = 0
B = {x['dst']: x for x in json.load(open(os.path.join(D, 'build.json')))}
print('file|codec|sec|KB|lufs|truePeak|wrapJump|typicalJump|startVsBody|endVsBody|ok')
for p in sorted(glob.glob(f'{D}/loops/**/*.ogg', recursive=True)):
    rel = os.path.relpath(p, D).replace('\\', '/')
    hdr = subprocess.run([FF, '-hide_banner', '-i', p], capture_output=True, text=True).stderr
    codec = re.search(r'Audio: (\w+), (\d+) Hz, (\w+)', hdr).groups()
    y = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
    m = y.mean(1); sec = len(y) / SR; lufs = meter.integrated_loudness(y)
    tp = 20 * np.log10(np.abs(resample_poly(np.vstack([y[-2400:], y, y[:2400]]), 4, 1, axis=0)).max())
    typ = np.percentile(np.abs(np.diff(m)), 99.9); wrap = abs(m[0] - m[-1])
    e = 20 * np.log10(np.sqrt((m[:len(m) // 4800 * 4800].reshape(-1, 4800) ** 2).mean(1)) + 1e-9); body = np.median(e)
    s0, s1 = e[:10].mean() - body, e[-10:].mean() - body
    expect = 180.0 if 'new/' in B[rel]['src'] else None
    ok = codec[0] == 'opus' and tp <= -0.9 and wrap <= typ and s0 > -12 and s1 > -12 and (expect is None or abs(sec - expect) < .1)
    bad += not ok
    print('|'.join(map(str, [rel, '/'.join(codec), round(sec, 2), os.path.getsize(p) // 1024, round(lufs, 1), round(tp, 2), round(wrap, 4), round(typ, 4), round(s0, 1), round(s1, 1), 'OK' if ok else 'CHECK'])))
print('files needing a look:', bad)
