# Audio library

138 sounds for the V2 fantasy soundscape generator: 49 loops and 89 one-shots. Processed on 2026-12-04, extended on
2026-12-06 and 2026-12-07.
Where sounds came from: `CREDITS.md`.

## Folders
```
loops/
  forests-woodlands/    wetlands-swamps/      plains-farmlands/     mountains-highlands/   deserts-wastelands/
  coasts-oceans/        towns-cities/         taverns-castles/      campsites-wilderness/  underground-dungeons/
  layers/weather/  layers/water/  layers/fire/  layers/nature/  layers/eerie/     extras that fit on top of any location
oneshots/
  animals/  birds/  creatures/  nature/  objects/  people/  spooky/  water/  weather/
music/        the music test (docs/MUSIC-TEST-PLAN.md): 3 loops and 16 phrases, synthesised by tools/music/render.py
```
Loops are sorted by location. One-shots are sorted by type, because most of them are used in several locations.
`nature/` holds twigs, rustling and rockfall; `people/` holds sounds of people at work or on the move.
`docs/SOUND-SHOPPING-LIST.md` lists which sound belongs to which location.

## Format and levels
Every file is Ogg Opus at 48 kHz. Names are lowercase words joined by hyphens.

| | Loops | One-shots |
|---|---|---|
| Channels | Stereo | As recorded (14 are mono, which pans cleanly) |
| Bitrate | 128 kbps | 96 kbps stereo, 64 kbps mono |
| Loudness | -23 LUFS over the whole file | -18 LUFS during the loudest 0.4 s |
| Peaks | At most -1.5 dB true peak | At most -1.5 dB true peak |

The music follows the same rules: its loops are -23 LUFS and loop like the others, its phrases -18 LUFS in their
loudest 0.4 s. They are rendered, not processed, so to change them edit and run `tools/music/render.py`.

Equal loudness means the engine's own per-file `gain` values from V1 are no longer needed. Distance and mixing
are the engine's job.

**Loops play seamlessly as-is.** Each loop's end was crossfaded into its start. Each file also carries a little extra
audio from either side of the loop point, marked to be skipped on playback, so the encoder can't add a click
there. Play them with `loop = true` and no `loopStart` or `loopEnd`. Chrome decodes all 138 files to the exact
intended length; Firefox and Safari have not been tested.

**Your six new loops** (village, city, tavern, meadow, marsh at night, wasteland) are the steadiest 3 minutes of each
recording. Their fades are gone.

**The seven loops of 2026-12-07** (farmyard, crickets, evening town, castle corridors, quiet tavern, stormy sea, dark
drone) came as 3-minute cuts with a 3-second fade at each end. 3.5 seconds were cut off each end, then the end was
crossfaded into the start: 4 seconds for most, 6 for the evening town and 8 for the slowly swelling drone. Each is
now 165–169 seconds long.

**`layers/nature/crickets` is levelled to -32 LUFS on purpose**, 9 dB under the other loops, because the chirping is
shrill and tiring. Change `target` for it in `tools/audio/build.py` to make it louder or quieter.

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
| `loops/taverns-castles/castle-corridors.ogg` | -30.6 LUFS | Sharp steps and doors |
| `loops/taverns-castles/tavern-quiet.ogg` | -27.5 LUFS | Loud peaks |
| `oneshots/people/footsteps-guard.ogg` | -24.8 LUFS (loudest 0.4 s) | Sharp, short steps |
| `oneshots/water/splash.ogg` | -22.1 LUFS (loudest 0.4 s) | Sharp start |
| `oneshots/nature/twig-snap.ogg` | -19.8 LUFS (loudest 0.4 s) | Sharp snap |
| `oneshots/creatures/wings-flap.ogg` | -19.0 LUFS (loudest 0.4 s) | Sharp wing beats |

Turn these up in the engine if they disappear in the mix.

## Known issues that need a new recording to fix
- **Clipping in the original recording:** `oneshots/animals/wolf-howl-distant`. Turning it down stopped further
  clipping, but distortion that was recorded can't be removed. (`footsteps-distant`, `chains-drag` and `wind-gust`
  had the same problem and were replaced on 2026-12-07 by clean Dragon Studio versions with the same names.)
- **Low quality source:** `oneshots/creatures/dragon-roar` was recorded at 24 kHz, so it has no sound above 12 kHz.
  The same goes for four sounds added on 2026-12-07, which came as 24 kHz MP3s: `creatures/goblin-death`,
  `people/horse-cart`, `nature/twig-snap` and `water/splash`. They may sound dull next to the others.
- **Short loops that repeat audibly:** `strong-wind` (7 s), `waves-2` to `waves-4` (11–13 s), `cellar-drip` (19 s).
  `mountains-highlands/blizzard` (106 s) is a longer wind loop that can stand in for `strong-wind`.
- **Long one-shots that are really loops or sequences:** `shore-waves` (61 s), `wind-haunting` (43 s),
  `thunder-distant` (36 s), `footsteps-distant` (20 s), `horse-cart` (33 s), `rustle-branches` (23 s),
  `blacksmith-hammer` (17 s), `rustle-grass` (52 s), `footsteps-snow` (14 s), `horse-gallop` (13 s). These are one
  event each (a cart passing, something moving through bushes or grass, a smith at work, someone walking, a horse
  riding by), so they were kept whole.
- **Movement baked in:** `animals/horse-gallop` is an "8D" recording: the horse moves around the listener from left
  to right. If the engine pans it as well, the two movements add up.
- **Uneven loops:** `town-evening` is busy for about the first minute and near-silent from about 1:00 to 2:30,
  with swings of about 25 dB. `dark-drone` swells and fades by about 27 dB; it may come from a music track.
  Both loop without a click, but they won't sound steady.
- **Background in the recording:** `people/footsteps-guard` comes from a night-street ambience, so a little of
  that street is audible between the steps.
- **Partly out-of-phase stereo:** `forest-day`, `forest-clearing`, `lake`, `morning-mist` and `waterfall` have
  negative left/right correlation in the low frequencies. They may sound thin on a phone or mono speaker. It was
  not strong enough to be a plain polarity error, so it was left alone.

## Originals
`Audio-originals/` next to this folder holds every file exactly as it was before processing.
The processing scripts are in `tools/audio/`.
