# Audio library

90 sounds for the V2 fantasy soundscape generator: 41 loops and 49 one-shots. Processed on 2026-12-04, extended on 2026-12-06.
Where sounds came from: `CREDITS.md`.

## Folders
```
loops/
  forests-woodlands/    wetlands-swamps/      plains-farmlands/     mountains-highlands/   deserts-wastelands/
  coasts-oceans/        towns-cities/         taverns-castles/      campsites-wilderness/  underground-dungeons/
  layers/weather/  layers/water/  layers/fire/     extras that fit on top of any location
oneshots/
  animals/  birds/  creatures/  objects/  spooky/  water/  weather/
```
Loops are sorted by location. One-shots are sorted by type, because most of them are used in several locations.
`docs/SOUND-SHOPPING-LIST.md` lists which sound belongs to which location.

## Format and levels
Every file is Ogg Opus at 48 kHz. Names are lowercase words joined by hyphens.

| | Loops | One-shots |
|---|---|---|
| Channels | Stereo | As recorded (10 are mono, which pans cleanly) |
| Bitrate | 128 kbps | 96 kbps stereo, 64 kbps mono |
| Loudness | -23 LUFS over the whole file | -18 LUFS during the loudest 0.4 s |
| Peaks | At most -1.5 dB true peak | At most -1.5 dB true peak |

Equal loudness means the engine's own per-file `gain` values from V1 are no longer needed. Distance and mixing
are the engine's job.

**Loops play seamlessly as-is.** Each loop's end was crossfaded into its start. Each file also carries a little extra
audio from either side of the loop point, marked to be skipped on playback, so the encoder can't add a click
there. Play them with `loop = true` and no `loopStart` or `loopEnd`. Chrome decodes all 90 files to the exact
intended length; Firefox and Safari have not been tested.

**Your six new loops** (village, city, tavern, meadow, marsh at night, wasteland) are the steadiest 3 minutes of each
recording. Their fades are gone.

## Below target loudness
A few files would need more than 3 dB of peak limiting to reach their target, which would flatten them.
They were left quieter instead:

| File | Loudness | Why |
|---|---|---|
| `loops/campsites-wilderness/campfire.ogg` | -33.5 LUFS | Sharp crackles |
| `loops/layers/fire/torch.ogg` | -28.0 LUFS | Sharp crackles |
| `loops/campsites-wilderness/embers.ogg` | -27.8 LUFS | Sharp crackles |
| `loops/forests-woodlands/forest-day.ogg` | -26.9 LUFS | Loud bird calls |
| `loops/underground-dungeons/cellar-drip.ogg` | -26.9 LUFS | Sharp drips |
| `loops/layers/weather/morning-mist.ogg` | -26.6 LUFS | Loud peaks |
| `loops/plains-farmlands/summer-evening.ogg` | -24.0 LUFS | Loud peaks |
| `loops/layers/weather/light-rain.ogg` | -23.6 LUFS | Loud drops |

Turn these up in the engine if they disappear in the mix.

## Known issues that need a new recording to fix
- **Clipping in the original recording:** `oneshots/spooky/footsteps-distant`, `oneshots/animals/wolf-howl-distant`,
  `oneshots/spooky/chains-drag`, `oneshots/weather/wind-gust`. Turning them down stopped further clipping, but
  distortion that was recorded can't be removed.
- **Low quality source:** `oneshots/creatures/dragon-roar` was recorded at 24 kHz, so it has no sound above 12 kHz.
- **Short loops that repeat audibly:** `strong-wind` (7 s), `waves-2` to `waves-4` (11–13 s), `cellar-drip` (19 s).
- **Long one-shots that are really loops or sequences:** `shore-waves` (61 s), `wind-haunting` (43 s),
  `thunder-distant` (36 s), `footsteps-distant` (20 s).
- **Partly out-of-phase stereo:** `forest-day`, `forest-clearing`, `lake`, `morning-mist` and `waterfall` have
  negative left/right correlation in the low frequencies. They may sound thin on a phone or mono speaker. It was
  not strong enough to be a plain polarity error, so it was left alone.

## Originals
`Audio-originals/` next to this folder holds every file exactly as it was before processing.
The processing scripts are in `tools/audio/`.
