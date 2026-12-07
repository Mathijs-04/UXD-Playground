"""Turn Audio-originals into normalised, seamless Ogg Opus loops in a staging folder. Reads only from the backup."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ogg_loop
import numpy as np, pyloudnorm as pyln, imageio_ffmpeg
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import resample_poly, butter, sosfiltfilt
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 48000
SRC, STAGE = sys.argv[1], sys.argv[2]
TARGET, CEIL, MAXLIM = -23.0, -1.5, 3.0   # LUFS, dBTP ceiling, most limiting allowed (dB)
NEW_LEN = 180.0                           # seconds, for the six new files

# source -> (destination, options). region = V1 catalog loopStart/loopEnd; xf = crossfade seconds at the loop point
M = {
 'loops/forest/day.mp3': 'forests-woodlands/forest-day', 'loops/forest/pine.mp3': 'forests-woodlands/forest-pine',
 'loops/forest/night.mp3': 'forests-woodlands/forest-night', 'loops/forest/spooky.mp3': 'forests-woodlands/forest-spooky',
 'loops/forest/clearing.mp3': 'forests-woodlands/forest-clearing', 'loops/forest/autumn.mp3': 'forests-woodlands/forest-autumn',
 'loops/forest/enchanted.mp3': 'forests-woodlands/forest-enchanted', 'loops/forest/rainforest.mp3': 'forests-woodlands/rainforest',
 'loops/water/lake.mp3': 'wetlands-swamps/lake', 'loops/water/swamp.mp3': 'wetlands-swamps/swamp', 'new/Nighttime-Marsh-No-Loop.mp3': 'wetlands-swamps/marsh-night',
 'new/Meadow-No-Loop.mp3': 'plains-farmlands/meadow', 'loops/weather/summer-evening.mp3': 'plains-farmlands/summer-evening',
 'loops/weather/mountain-peak.mp3': 'mountains-highlands/mountain-peak', 'loops/weather/winter-wind.mp3': 'mountains-highlands/winter-wind',
 'loops/weather/strong-wind.wav': ('mountains-highlands/strong-wind', dict(region=(0.2596, 8.336), xf=1.0)),
 'loops/weather/desert-wind.mp3': 'deserts-wastelands/desert-wind', 'new/Wasteland-Desert-No-Loop.mp3': 'deserts-wastelands/wasteland',
 'loops/ocean/waves-1.mp3': 'coasts-oceans/waves-1', 'loops/ocean/waves-2.wav': ('coasts-oceans/waves-2', dict(region=(0, 11.6), xf=1.0)),
 'loops/ocean/waves-3.wav': ('coasts-oceans/waves-3', dict(xf=1.0)), 'loops/ocean/waves-4.wav': ('coasts-oceans/waves-4', dict(xf=1.0)),
 'loops/ocean/underwater-hum.ogg': 'coasts-oceans/underwater-hum',
 'new/Village-No-Loop-Quiet.mp3': 'towns-cities/village', 'new/City-No-Loop-Loud.mp3': 'towns-cities/city',
 'new/Tavern-No-Loop.mp3': 'taverns-castles/tavern',
 'loops/fire/campfire.mp3': 'campsites-wilderness/campfire', 'loops/fire/bonfire.mp3': 'campsites-wilderness/bonfire',
 'loops/fire/embers.mp3': ('campsites-wilderness/embers', dict(trim_quiet=True)),
 'loops/dungeon/cellar-drip.flac': ('underground-dungeons/cellar-drip', dict(xf=1.5)), 'loops/dungeon/dungeon.ogg': 'underground-dungeons/dungeon',
 'loops/dungeon/cavern.ogg': 'underground-dungeons/cavern', 'loops/water/underground-river.mp3': 'underground-dungeons/underground-river',
 'loops/weather/light-rain.mp3': 'layers/weather/light-rain', 'loops/weather/thunderstorm.mp3': 'layers/weather/thunderstorm',
 'loops/weather/fog.mp3': 'layers/weather/fog', 'loops/weather/morning-mist.mp3': 'layers/weather/morning-mist',
 'loops/water/stream.mp3': 'layers/water/stream', 'loops/water/waterfall.mp3': 'layers/water/waterfall', 'loops/fire/torch.mp3': 'layers/fire/torch',
 # added 2026-12-07: 3-minute cuts the user made, with a 3 s fade at each end. fades = seconds to cut off each end
 # (fade plus margin); target = loudness override in LUFS
 **{'loops/added-2026-12-07/' + k: (d, dict(fades=3.5, **o)) for k, (d, o) in {
  'Countryside Farms, Peasants, Medieval, Relaxing Ambience 1 Hour - Michael Ghelfi Studios (128k) (mp3cut.net).mp3': ('plains-farmlands/farmyard', dict(xf=4.0)),
  'Cricket Sound Effect ANNOYING.mp3': ('layers/nature/crickets', dict(xf=4.0, target=-32.0)),   # kept quiet on purpose: shrill and tiring
  'D&D Ambience - Evening Town [bSbYpFMNxLI] (mp3cut.net).mp3': ('towns-cities/town-evening', dict(xf=6.0)),
  'Palace Corridors Castle Ambience 1 Hour - Michael Ghelfi Studios (128k) (mp3cut.net).mp3': ('taverns-castles/castle-corridors', dict(xf=4.0)),
  'Quiet Tavern Innkeeper ASMR Ambience 1 Hour - Michael Ghelfi Studios (128k) (mp3cut.net).mp3': ('taverns-castles/tavern-quiet', dict(xf=4.0)),
  'Stormy Sea _ Thunder, Intense RPG Ambience _ 3 Hours [MG1E6sVbNYE] (mp3cut.net).mp3': ('coasts-oceans/stormy-sea', dict(xf=4.0)),
  'drone-dark-ambient-(dark05-the illusion of free will) [Qe_vKfCmTxQ] (mp3cut.net).mp3': ('layers/eerie/dark-drone', dict(xf=8.0)),  # slow swells: long crossfade
 }.items()},
 # added 2026-12-07, Dragon Studio on Pixabay: 128 s of wind; the last 15 s are a fade-out, so they're left out
 'oneshots/dragon-studio-2026-12-07/dragon-studio-howling-wind-and-snow-515984.mp3': ('mountains-highlands/blizzard', dict(region=(0.0, 112.5), xf=6.0)),
}
meter = pyln.Meter(SR)
def decode(p):
    r = subprocess.run([FF, '-v', 'error', '-i', p, '-map', '0:a:0', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
def env_db(m, w=SR): n = len(m) // w; return 20 * np.log10(np.sqrt((m[:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9)
def true_peak(y): return 20 * np.log10(np.abs(resample_poly(y, 4, 1, axis=0)).max() + 1e-12)
def loop_xfade(y, xf):
    n = int(xf * SR); body, tail = y[:-n].copy(), y[-n:]; t = np.linspace(0, np.pi / 2, n)[:, None]
    body[:n] = body[:n] * np.sin(t) + tail * np.cos(t); return body
def limit(y, ceil_lin):
    """look-ahead peak limiter that wraps around the loop point (gain never exceeds what each sample needs)"""
    need = np.minimum(1.0, ceil_lin / (np.abs(y).max(1) + 1e-12)); w = int(.02 * SR) | 1
    g = uniform_filter1d(minimum_filter1d(need, w, mode='wrap'), w, mode='wrap'); return y * g[:, None], float(20 * np.log10(g.min()))
out = []
ONLY = os.environ.get('ONLY', '')
for src, v in M.items():
    if ONLY and not any(o in src for o in ONLY.split(',')): continue
    dst, o = (v, {}) if isinstance(v, str) else v
    y = decode(os.path.join(SRC, src)); info = dict(src=src, dst=f'loops/{dst}.ogg', srcSec=round(len(y) / SR, 1))
    if 'region' in o: a, b = o['region']; y = y[int(a * SR):int(b * SR)]
    if src.startswith('new/'):
        xf = 4.0; seg = NEW_LEN + xf; m = y.mean(1); e = env_db(m); fade = 3.0
        best = None
        for s in range(int(np.ceil(fade)) + 1, int(len(y) / SR - fade - seg) - 1):
            w = e[s:s + int(seg)]; head, tail = w[:5].mean(), w[-5:].mean()
            sc = w.std() + .5 * abs(head - tail) + .3 * max(0, w[:5].max() - np.median(w) - 10) + .3 * max(0, w[-5:].max() - np.median(w) - 10)
            if best is None or sc < best[0]: best = (sc, s)
        s = best[1]; y = y[int(s * SR):int((s + seg) * SR)]; info.update(window=f'{s // 60}:{s % 60:02d}-{int(s + seg) // 60}:{int(s + seg) % 60:02d}')
    else: xf = o.get('xf', 2.0)
    if 'fades' in o:
        c = int(o['fades'] * SR); y = y[c:len(y) - c]; info.update(trimmed=f"{o['fades']}s each end")
    if o.get('trim_quiet'):
        e = env_db(y.mean(1), SR // 10); body = np.median(e); on = np.flatnonzero(e > body - 20)
        a, b = on[0] / 10, (on[-1] + 1) / 10; y = y[int(a * SR):int(b * SR)]; info.update(trimmed=f'{a:.1f}s start, {len(e) / 10 - b:.1f}s end')
    # polarity: strongly negative low-frequency correlation means one channel is inverted
    lo = sosfiltfilt(butter(4, 150, 'lp', fs=SR, output='sos'), y, axis=0)
    lfc = float(np.corrcoef(lo[::4, 0], lo[::4, 1])[0, 1]) if lo[:, 0].std() > 1e-6 and lo[:, 1].std() > 1e-6 else 1.0
    info['lowCorr'] = round(lfc, 2)
    if lfc < -0.5: y[:, 1] *= -1; info['polarity'] = 'right channel inverted back'
    y = loop_xfade(y, xf); info['xfade'] = xf
    l0 = meter.integrated_loudness(y); gain = o.get("target", TARGET) - l0; tp = true_peak(y); over = tp + gain - CEIL
    if over > MAXLIM: gain -= over - MAXLIM
    y = y * 10 ** (gain / 20); lim = 0.0
    c = 10 ** (CEIL / 20)
    for _ in range(6):
        if true_peak(y) <= CEIL: break
        y, gr = limit(y, c); lim = min(lim, gr); c *= 10 ** (-0.3 / 20)
    info.update(lufsIn=round(l0, 1), gainDb=round(gain, 1), limitDb=round(-lim, 1))
    p = os.path.join(STAGE, 'loops', dst + '.ogg'); os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.environ.get('WAV'): subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', p[:-4] + '.wav'], input=y.astype(np.float32).tobytes(), check=True)
    else: ogg_loop.encode(FF, y, p)
    out.append(info); print(info, flush=True)
json.dump(out, open(os.path.join(STAGE, 'build.json'), 'w'), indent=1)
