# Progress: V2 sound library

Where the sound library for the V2 fantasy soundscape generator stands (D&D campaigns: layered loops plus random one-shots).
Last updated 2026-12-07.

## Decisions
- **10 locations:** Forests & Woodlands, Wetlands & Swamps, Plains & Farmlands, Mountains & Highlands, Deserts & Wastelands,
  Coasts & Oceans, Towns & Cities, Taverns & Castles, Campsites & Wilderness, Underground & Dungeons. Each gets 2–4 base loops.
- **Quality over quantity.** A first attempt that bulk-collected thousands of sounds was rejected and fully reverted.
- **Designed sound effects, not field recordings,** which tend to sound too realistic and carry background noise.
- **Loops:** at most 3 minutes, so a browser can hold several in memory at once.
- **Repo:** public, https://github.com/Mathijs-04/UXD-Playground, branch `main`. Only CC0 and CC BY sounds from outside
  sources, so they can be shared; their credits go in `Audio/CREDITS.md`.

## Done
1. Mapped V1's loops to the 10 locations and wrote a shopping list of what was missing.
2. Processed the whole library, using V1's sounds plus 6 long recordings picked by hand:
   - **Format:** Ogg Opus at 48 kHz, lowercase hyphenated names.
   - **Loudness:** loops at -23 LUFS; one-shots at -18 LUFS during their loudest 0.4 s.
   - **Loops:** made seamless, with the end crossfaded into the start and an encoder trick so the loop point has no click.
   - **One-shots:** silence trimmed, DC offset removed, short fades added.
   - **Sorting:** loops by location, one-shots by type.
3. Built a local audio browser (`tools/browser`) to play and layer sounds, with Keep/Reject for candidates.
4. Searched for sounds in two rounds. Of 30 candidates, 9 were kept by ear: a church bell, a raven, 2 hawks, a snake rattle,
   bog bubbles, a wooden door, a heavy door, and a rain-on-roof loop.
5. Pushed everything (last commit `e8eb7bf`).

## Current state
- **Library:** 90 sounds in `Audio/`, 41 loops and 49 one-shots. Details are in `Audio/README.md`.
- **Docs:** `docs/SOUND-SHOPPING-LIST.md` lists what's done and what's open, per item and per location.
- **Local only, ignored by Git:**
  - `Audio-originals/` (143 MB): every file before processing, needed to process it again. It doesn't hold the 9 sounds
    found later; their sources are linked in `Audio/CREDITS.md`.
  - `tools/audio/.venv` (375 MB): the Python environment for the processing scripts.

## Not done yet
1. **13 sounds still to find** (details in the shopping list):
   - **Loops:** farmyard, city at night, castle hall, quiet inn.
   - **One-shots:** twig snap, sheep, horse, splash, rockfall, rat, horse and cart, mugs clinking, armoured footsteps.
2. **Credits for the older sounds:** the V1 sounds and the 6 hand-picked loops have no recorded source yet.
3. **Known weak spots:** listed in `Audio/README.md`.
   - Four one-shots have distortion in the original recording.
   - `dragon-roar` is low quality.
   - Some loops repeat quickly: `strong-wind` every 7 s, `waves-2` to `waves-4` every 11–13 s.
4. **The V2 engine itself.** V1's `catalog.js` no longer matches the new names and folders. Its per-file volume values
   aren't needed, because all files are now levelled.
5. **Browser testing:** Firefox and Safari haven't been tested. Chrome plays all 90 files correctly.

## Adding new sounds
- **Your own finds:** drop the files into `Audio/` with a link to where each came from. They then get trimmed, levelled,
  named, sorted and credited like the rest (`tools/audio/README.md`). Long loops become the steadiest 3 minutes, made to
  loop seamlessly.
- **Reviewing:** start the browser with `python -I tools/browser/server.py` from the project root, then open
  http://localhost:8770.
- **Searching automatically:** this has a low hit rate (9 of 30 kept), and most good sources refuse automated tools:
  Pixabay, YouTube, Kenney, BigSoundBank, itch.io, OpenGameArt and freesound.org itself. Only two published datasets of
  Freesound clips on Hugging Face could be used:
  - **FSD50K:** clips up to 30 s.
  - **freesound-laion-640k:** search its text columns, then fetch single clips.

  Every candidate needs its title, tags and description read before it's offered. Loops mostly fail the filters, because
  the recordings are too short or too uneven.
