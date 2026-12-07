"""Clean, level and rename every one-shot from Audio-originals into a staging folder."""
import json, os, re, subprocess, sys
import numpy as np, pyloudnorm as pyln, imageio_ffmpeg
from scipy.signal import butter, sosfiltfilt, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
FF = imageio_ffmpeg.get_ffmpeg_exe(); SR = 48000; SRC, STAGE = (sys.argv[1:3] + ["", ""])[:2]
TARGET, CEIL, MAXLIM = -18.0, -1.5, 3.0   # loudest 400 ms in LUFS, dBTP ceiling, most limiting allowed
M = {  # old -> new (folder/name)
 'animals/bat-screech.mp3': 'animals/bat-screech', 'animals/cat-meow.mp3': 'animals/cat-meow', 'animals/cows-mooing.mp3': 'animals/cow-moo',
 'animals/dog-bark.mp3': 'animals/dog-bark', 'animals/flies-buzzing.mp3': 'animals/flies-buzz', 'animals/frog-croak.mp3': 'animals/frog-croak',
 'animals/whale-song.mp3': 'animals/whale-song', 'animals/wolf-howl.mp3': 'animals/wolf-howl', 'animals/wolf-howl-distant.mp3': 'animals/wolf-howl-distant',
 'animals/owl-hoot.mp3': 'birds/owl-hoot', 'animals/rooster-crow.mp3': 'birds/rooster-crow',
 'birds/bird-chirps.mp3': 'birds/songbird-chirps', 'birds/songbird.mp3': 'birds/songbird-song', 'birds/killdeer.flac': 'birds/killdeer-call',
 'birds/peacock.ogg': 'birds/peacock-call', 'birds/quail.ogg': 'birds/quail-call', 'birds/woodpecker.mp3': 'birds/woodpecker-drum',
 **{f'birds/seagull-{i}.wav': f'birds/seagull-call-{i}' for i in range(1, 8)},
 'creatures/beast-growl.mp3': 'creatures/beast-growl', 'creatures/dragon-roar.mp3': 'creatures/dragon-roar', 'creatures/giant-spider.mp3': 'creatures/giant-spider',
 'creatures/sea-dragon-roar.mp3': 'creatures/sea-dragon-roar',
 'spooky/deep-sea-alien.mp3': 'spooky/deep-sea-alien', 
 'spooky/floorboard-creak.mp3': 'spooky/floorboard-creak', 'spooky/ghostly-wail.mp3': 'spooky/ghost-wail',
 'water/shore-waves.mp3': 'water/shore-waves', **{f'water/wave-{i}.flac': f'water/wave-crash-{i}' for i in range(1, 5)},
 'weather/distant-thunder.mp3': 'weather/thunder-distant', 'weather/haunting-wind.mp3': 'weather/wind-haunting', 
 # added 2026-12-07, found by the user on Pixabay (sources in Audio/CREDITS.md)
 **{'added-2026-12-07/' + k: v for k, v in {
  'capaholiczsfx-creature-snarl-very-close-403154.mp3': 'creatures/snarl-close',
  'chrysalyn-lone-guard-walking-on-wet-stone-street-victorian-era-night-ambience-577602.mp3': 'people/footsteps-guard',
  'dragon-studio-dragon-flapping-wings-364476.mp3': 'creatures/wings-flap',
  'dragon-studio-ghost-whisper-351569.mp3': 'spooky/ghost-whisper',
  'dragon-studio-horse-neigh-515279.mp3': 'animals/horse-neigh',
  'faespencer-vintage-blacksmith-hammer-484077.mp3': 'people/blacksmith-hammer',
  'floraphonic-rocks-and-gravel-slide-2-204997.mp3': 'nature/rockfall',
  'freesound_community-goblin-death-6729.mp3': 'creatures/goblin-death',
  'freesound_community-horse-with-old-cart-27042.mp3': 'people/horse-cart',
  'freesound_community-twig-snap-06-103634.mp3': 'nature/twig-snap',
  'freesound_community-water-splash-102492.mp3': 'water/splash',
  'sound_garage-rat-squeaks-1-fx-396297.mp3': 'animals/rat-squeak-1',
  'sound_garage-rat-squeaks-4-fx-396298.mp3': 'animals/rat-squeak-2',
  'tanweraman-branch-movement-high-quality-329006.mp3': 'nature/rustle-branches',
  'tanweraman-leaves-rustle-03-329001.mp3': 'nature/rustle-leaves',
  'u_q2hb2391vb-thunder-clap-521194.mp3': 'weather/thunder-close',
  'universfield-heavy-walking-footsteps-352771.mp3': 'creatures/footsteps-heavy',
  'universfield-sheep-bleat-122256.mp3': 'animals/sheep-bleat',
 }.items()},
 # added 2026-12-07, Dragon Studio on Pixabay. The first three replace distorted V1 files of the same name
 # (V1 originals: spooky/distant-footsteps.mp3, weather/wind-gust.mp3, spooky/chains-dragging.mp3).
 # Not used, exact duplicates: horse-neigh-515279 (already added), giant-spider-walking-511319, werewolf-growl-511303.
 **{'dragon-studio-2026-12-07/dragon-studio-' + k: v for k, v in {
  'creepy-distant-footsteps-482883.mp3': 'spooky/footsteps-distant',
  'gust-of-wind-511325.mp3': 'weather/wind-gust',
  'heavy-chains-dragging-515264.mp3': 'spooky/chains-drag',
  'bird-nature-sounds-487657.mp3': 'birds/bird-chirp',
  'creepy-ghost-sound-487677.mp3': 'spooky/ghost-creepy',
  'creepy-whale-song-sfx-494309.mp3': 'animals/whale-song-2',
  'dog-barking-636730.mp3': 'animals/dog-bark-2',
  'dog-howl-636728.mp3': 'animals/dog-howl',
  'fast-knocking-494312.mp3': 'objects/door-knock',
  'floorboard-creak-04-499661.mp3': 'spooky/floorboard-creak-2',
  'footsteps-in-the-snow-499652.mp3': 'people/footsteps-snow',
  'ghostly-tone-499659.mp3': 'spooky/ghostly-tone',
  'giant-spider-walking-504034.mp3': 'creatures/giant-spider-walk',
  'grass-being-rustled-504041.mp3': 'nature/rustle-grass',
  'growl-of-the-beast-504021.mp3': 'creatures/beast-growl-2',
  'haunting-whale-song-515260.mp3': 'animals/whale-song-3',
  'haunting-wind-515270.mp3': 'weather/wind-haunting-2',
  'heavy-creaking-515252.mp3': 'spooky/creak-heavy',
  'heavy-wooden-creaking-sfx-515253.mp3': 'spooky/creak-wood-heavy',
  'herd-of-cows-mooing-515267.mp3': 'animals/cow-herd',
  'horse-galloping-nearby-8d-515255.mp3': 'animals/horse-gallop',
  'howling-wolves-515977.mp3': 'animals/wolf-pack-howl',
  'thunder-3-631459.mp3': 'weather/thunder-close-2',
  'wolf-howl-1-631460.mp3': 'animals/wolf-howl-2',
  'wolf-howl-4-631468.mp3': 'animals/wolf-howl-3',
 }.items()},
}
ONLY = sys.argv[3] if len(sys.argv) > 3 else ''   # optional: build only sources whose path starts with this, e.g. added-2026-12-07/
def decode(p, ch):
    r = subprocess.run([FF, '-v', 'error', '-i', p, '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, ch).astype(np.float64)
def is_mono(p):
    y = decode(p, 2); return np.allclose(y[:, 0], y[:, 1], atol=1e-6)
def mom_max(y):
    m = pyln.Meter(SR, block_size=0.4); w = int(.4 * SR); z = np.vstack([y, np.zeros((max(0, w - len(y)), y.shape[1]))]); best = -120.
    for i in range(0, len(z) - w + 1, int(.05 * SR)):
        try: v = m.integrated_loudness(z[i:i + w])
        except Exception: continue
        if np.isfinite(v): best = max(best, v)
    return best
def tp(y): return 20 * np.log10(np.abs(resample_poly(np.vstack([y, np.zeros((64, y.shape[1]))]), 4, 1, axis=0)).max() + 1e-12)
def limit(y, c):
    need = np.minimum(1.0, c / (np.abs(y).max(1) + 1e-12)); w = int(.01 * SR) | 1
    g = uniform_filter1d(minimum_filter1d(need, w, mode='nearest'), w, mode='nearest'); return y * g[:, None]
if __name__ == "__main__":
    out = []
    for src, dst in M.items():
        if not src.startswith(ONLY): continue
        p =os.path.join(SRC, 'oneshots', src); mono = is_mono(p); y = decode(p, 1 if mono else 2); n0 = len(y)
        y = sosfiltfilt(butter(2, 20, 'hp', fs=SR, output='sos'), y, axis=0)                      # removes DC offset and rumble below 20 Hz
        a = np.abs(y).max(1); pk = a.max()
        on = np.flatnonzero(a > pk * 10 ** (-50 / 20)); s = max(0, on[0] - int(.01 * SR))
        off = np.flatnonzero(a > pk * 10 ** (-60 / 20)); e = min(len(y), off[-1] + int(.1 * SR))
        y = y[s:e].copy()
        abrupt_end = 20 * np.log10(np.abs(y[-48:]).max() / pk + 1e-12) > -30
        fi, fo = int(.003 * SR), int((.05 if abrupt_end else .03) * SR)
        y[:fi] *= np.linspace(0, 1, fi)[:, None]; y[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo))[:, None] ** 2
        l = mom_max(y); g = TARGET - l; over = tp(y) + g - CEIL
        if over > MAXLIM: g -= over - MAXLIM
        y = y * 10 ** (g / 20); c = 10 ** (CEIL / 20)
        for _ in range(6):
            if tp(y) <= CEIL: break
            y = limit(y, c); c *= 10 ** (-.3 / 20)
        q = os.path.join(STAGE, 'oneshots', dst + '.ogg'); os.makedirs(os.path.dirname(q), exist_ok=True)
        subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(y.shape[1]), '-i', '-', '-c:a', 'libopus', '-b:a', '64k' if mono else '96k', '-vbr', 'on',
                        '-application', 'audio', '-map_metadata', '-1', q], input=y.astype(np.float32).tobytes(), check=True)
        info = dict(src=src, dst=f'oneshots/{dst}.ogg', mono=mono, trimmedStartMs=round(s / SR * 1000), trimmedEndMs=round((n0 - e) / SR * 1000), abruptEnd=bool(abrupt_end),
                    loudIn=round(l, 1), gainDb=round(g, 1), capped=bool(over > MAXLIM), sec=round(len(y) / SR, 2))
        out.append(info); print(info, flush=True)
    json.dump(out, open(os.path.join(STAGE, 'build_shots.json'), 'w'), indent=1)
