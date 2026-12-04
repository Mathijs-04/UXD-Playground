"""Check staged one-shots: decodes, loudest moment near target, true peak under ceiling, quiet first/last ms."""
import glob, json, os, subprocess, sys
import numpy as np, imageio_ffmpeg
from scipy.signal import resample_poly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_shots import mom_max  # noqa: E402  (same loudness measure as the build)
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 48000; D = sys.argv[1]; bad = 0; ref = {}
for p in sorted(glob.glob(os.path.join(D, 'oneshots', '**', '*.ogg'), recursive=True)):
    y = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
    l = mom_max(y); t = 20 * np.log10(np.abs(resample_poly(y, 4, 1, axis=0)).max()); pk = np.abs(y).max()
    s0 = 20 * np.log10(np.abs(y[:24]).max() / pk + 1e-12); s1 = 20 * np.log10(np.abs(y[-24:]).max() / pk + 1e-12)
    ok = abs(l + 18) < 0.8 and t <= -1.0 and s0 < -30 and s1 < -30; bad += not ok
    rel = os.path.relpath(p, D).replace(os.sep, '/'); ref[rel] = dict(n=len(y))
    if not ok: print('CHECK', rel, round(l, 1), round(t, 2), round(s0, 1), round(s1, 1))
json.dump(ref, open(os.path.join(D, 'ref.json'), 'w'))
print(len(ref), 'files,', bad, 'need a look')
