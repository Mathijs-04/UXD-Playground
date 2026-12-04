"""Click test at the loop point: high-frequency energy across the wrap vs. the file's own distribution."""
import glob, os, subprocess, sys
import numpy as np, imageio_ffmpeg
from scipy.signal import butter, sosfilt
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 48000; D = sys.argv[1]
hp = butter(4, 6000, 'hp', fs=SR, output='sos'); W = 192  # 4 ms windows
worst = []
for p in sorted(glob.glob(f'{D}/loops/**/*.ogg', recursive=True) + glob.glob(f'{D}/loops/**/*.wav', recursive=True)):
    y = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
    loop = np.vstack([y, y[:SR]])                       # play past the loop point once
    h = sosfilt(hp, loop, axis=0)[SR // 2:]             # skip filter warm-up
    seam = len(y) - SR // 2                             # index of the loop point inside h
    e = np.sqrt((h[:len(h) // W * W].reshape(-1, W, 2) ** 2).mean((1, 2)))
    k = seam // W; at = e[k - 1:k + 2].max()
    pct = float((e < at).mean() * 100)                  # how unusual the loop point is within this file
    ratio = 20 * np.log10(at / (np.median(e) + 1e-12))
    worst.append((pct, ratio, os.path.relpath(p, D), 20 * np.log10(at + 1e-12)))
for pct, ratio, f, absdb in sorted(worst, reverse=True):
    print(f'{f:58} {pct:5.1f}% | {ratio:+6.1f} dB vs median | high-freq level at loop point {absdb:6.1f} dBFS')
