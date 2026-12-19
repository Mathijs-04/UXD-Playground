# Progress: V2 sound library and engine

Where the sound library for the V2 fantasy soundscape generator stands (D&D campaigns: layered loops plus random one-shots).
Last updated 2026-12-19.

## Decisions
- **10 locations:** Forests & Woodlands, Wetlands & Swamps, Plains & Farmlands, Mountains & Highlands, Deserts & Wastelands,
  Coasts & Oceans, Towns & Cities, Taverns & Castles, Campsites & Wilderness, Underground & Dungeons. Each gets 2–4 base loops.
- **Quality over quantity.** A first attempt that bulk-collected thousands of sounds was rejected and fully reverted.
- **Designed sound effects, not field recordings,** which tend to sound too realistic and carry background noise.
- **Loops:** at most 3 minutes, so a browser can hold several in memory at once.
- **Repo:** public, https://github.com/Mathijs-04/UXD-Playground, branch `main`. Credits go in `Audio/CREDITS.md`. Until
  2026-12-06 only CC0 and CC BY sounds were used. On 2026-12-07 the user decided to also commit Pixabay and YouTube
  sounds whose licence doesn't allow sharing, because this is a school project for personal use.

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
6. On 2026-12-07, added 18 one-shots the user found on Pixabay (twig snap, sheep, horse, splash, rockfall, 2 rats,
   horse and cart, guard footsteps, 2 rustles, heavy footsteps, close snarl, goblin, close thunder, wings, whispers,
   blacksmith). Two new one-shot folders: `nature/` and `people/`. Mugs clinking was dropped from the list.
7. On 2026-12-07, added 7 loops the user found (mostly on YouTube) and cut to 3 minutes: farmyard, crickets (levelled 9 dB quieter on
   purpose), evening town, castle corridors, quiet tavern, stormy sea, dark drone. New layer folders: `layers/nature/`
   and `layers/eerie/`. Dropped L7 calm desert and S25 laughter: `desert-wind` is the main loop for every desert.
8. On 2026-12-07, added 26 Dragon Studio sounds from Pixabay: a blizzard loop and 25 one-shots. Three of them replace
   the distorted `footsteps-distant`, `chains-drag` and `wind-gust` under the same names; the rest are new sounds or
   second versions (wolves, dogs, cows, horse gallop, whales, creaks, ghosts, spider walking, grass, snow steps,
   knocking, thunder). Three files were exact duplicates and were left out.

9. On 2026-12-07, built sound engine V2 (`app/`):
   - **Controls:** danger is split into Time (dawn, day, dusk, night), Weather, Threat and Eeriness. There's an Inside
     toggle, and a plain dark admin page with every control and a log of what plays.
   - **Threat and distance:** Threat sets how close monsters sound: quieter, duller and wetter when far.
   - **Hush:** wildlife goes 1.5–6 dB quieter before a monster.
   - **Reverb:** comes from 8 acoustic spaces per location, generated in code.
   - **Catalog and tests:** every one of the 138 sounds is tagged in `app/js/catalog.js`. 23 Node tests cover the
     catalog and the rules.
   - **Docs:** how it works and where to tune it is in `docs/ENGINE-V2.md`.

10. On 2026-12-08, made the V2 interface, "Slate & Gilt":
   - **Look:** retro fantasy in the style of Baldur's Gate II and Diablo: carved slate, a bronze frame with verdigris,
     gold-leaf lettering, ivy and moss. No AI images: every surface is rendered by a Python script
     (`tools/ui-lab/slate2.py`) from height maps and materials, with an SVG grain on top.
   - **Controls:** location keys, variant (Random or a chosen loop), time and weather sockets, threat and eeriness
     gauges, volume, a door bolt you drag for Shelter, and a play seal. All wired to the real engine.
   - **Routing:** the interface is at `/`, the engine admin page moved from `/app/` to `/admin/`.
   - **Random:** now gives every fitting loop a fair chance and never picks the current one again.

11. On 2026-12-09, made the background react to the scene:
   - **Wall:** the original stone wall, rendered as maps by `slate2.py` and relit live in WebGL 2 (`ui/backdrop.js`,
     mood table in `ui/scenes.js`). By default it looks exactly like the static wall, which stays without WebGL 2.
   - **What changes, all subtly:** the tone per time of day, a faint upright window patch indoors, slightly wet stone
     and faint running water in rain, a short soft glint of lightning in storms (thunder now sounds after the flash),
     a little frost and a few flakes in snow, a thin haze in fog, a faint red glow for threat and a little drained
     colour for eeriness. A first, stronger version with a new wall was replaced the same day.
   - **Details:** a little moss and a few stems of ivy on the wall.
   - **Shelter:** the words either side of the bolt became engraved icons, cut like small woodcuts: a wind-bent oak
     and a stone doorway. The chosen side is lit, the other dim, and the oak wears dark when the location is indoors
     (tavern, underground). The bolt switches only by sliding it (or with the keyboard).
   - **Rules:** a Background section in `STYLE.md`. Lab page: `lab/backdrop/`.

12. On 2026-12-09 (later), a richer, living panel (rules in `STYLE.md`, "The living panel"):
   - **Background:** the colour shifts per time, weather, threat and eeriness are about half again as strong.
   - **Shelter:** each icon sits in its own round, rimmed notch and the bolt in its own rimmed notch, with small
     OUT and IN captions under the icons.
   - **No pop-in:** every interface image is loaded before the panel fades in, so Pause and hover states never blink.
   - **Grain:** the grain layer's 6-step, half-second loop showed as a pulse; it's now 48 scattered positions over 4 s.
   - **Surface:** a faint inscription in invented runes just inside the frame, rivets along the frame, chipped
     gilding, fine scratches in the stone.
   - **Living parts, while sound plays:** slow molten veins in the Threat gauge and drifting mist in Eeriness; garnets
     that glow with the sound, the centre one flaring when Play is pressed; candlelight glints
     on the gilding that follow the wall's torch, and lightning in the gold.

13. On 2026-12-09, sounds for the panel itself (rules in `STYLE.md`, "Sound of the panel"): every control has a
   sound made of its material, synthesised by `tools/ui-sounds/render.py` into `ui/sfx/` (7 sounds, 23 variants)
   and played by `ui/sfx.js`, only when a press changes something. After a first listen the sockets and dial ticks
   were kept; the keys, arrows, bolt and seal were rebuilt three times (wood chime, then too heavy and harsh),
   ending as light, pitchless clicks like a clicky button, a little quieter than the sockets. While the soundscape plays they're silent, Pause included;
   only Play clicks.

14. On 2026-12-09, fixed sounds going missing when a scene starts. The engine asked for every one-shot of the location
   (and every music phrase) at once, and the dev server, which queued only 5 waiting connections, refused the rest.
   `tools/serve.py` now queues 128, and `app/js/buffers.js` loads in the background six at a time, retries dropped
   connections, and skips files a location change made unwanted (`tests/buffers.test.js`).

15. On 2026-12-09, a stronger grain: Mathijs tuned it with a temporary slider (since removed), first to strength
   1.40, then 1.00, and finally (once it flickered in place, see below) to strength 0.70, contrast 3.5, size
   1.10, overlay. Screenshot (first values):
   `screenshots/2026-12-09-stronger-grain.png`. The grain also seemed to move about: its `steps(48)` timing applied
   between every pair of keyframes, so it glided from each random position to the next. Now each frame is held, and
   every jump is exactly half a tile (no direction), written by `tools/grain/frames.py`.

16. On 2026-12-09, a performance pass for weaker PCs (measured here, scaled to a typical laptop):
   - Reverb: each side kept two convolvers running, the faded-out one included; a cave's 5.6 s tail, four times, took
     23% of a fast core offline, so near a weak laptop core's limit. Now only the slot in use is fed (the other is cut
     off 5 s after a crossfade): half the work.
   - Wall shader: effects that are off (fog, snow, rain, window, threat, eeriness) are skipped: 14-19% less GPU time
     (0.13-0.14 ms a frame at 1280x720 on an RTX 5070; roughly 5-10 ms on integrated graphics, at 30 fps).
   - Panel light loop (candlelight, gem lights): was every display frame, always; now 30 a second while playing and
     asleep at rest, with time-based fades so it looks the same at any refresh rate.
   - Decoded audio while playing: 110-200 MB. Not changed.

17. On 2026-12-09, phones in portrait: the panel overflowed to the right; the stage's grid cell now stays the
   screen's size, so the scaled panel fits the width and is centred. Not otherwise made for mobile.
   Screenshot: `screenshots/2026-12-09-mobile-portrait.png`.

18. On 2026-12-19, candles on the panel (rules in `STYLE.md`, "Candles"): old, molten candles along the frame's top
   edge, breaking the panel's square outline. Rendered by `slate2.py` (`candles()`, `flame()`) like every other piece:
   a big cluster at the upper left (three lit candles, three burnt-down stubs), a lone candle before the title and a
   small group of three after it, each fused in wax that hangs over the frame in one soft sheet with drips. The
   flames burn from the moment the page loads, flicker in steps at 15 poses a second, and feel the scene's air
   (still indoors and underground, leaning and gusting outdoors as the weather worsens, paler with eeriness).
   First versions were rejected by Mathijs as too neat, too spread out, and with a straight underside whose runs
   looked like legs; then he asked for them always lit, the cluster bigger, and more groups along the edge.
   The panel stays centred where it was; only in a window too short for the candles above it (under about 650 px) does
   it move down just enough to keep them in view. (For a while it was moved down by half their height to centre the
   panel and candles together; Mathijs noticed the shift against the live site and it was undone.)
   Cost, measured in headless Chrome at 4x CPU slowdown: at rest the candles add about 37 ms of main-thread time a
   second (under 4% of a core on a machine four times slower; smooth animation had cost about 130 ms), about 75 ms in
   a storm while gusts run, and about 50 ms while playing.
   Screenshot: `screenshots/2026-12-19-candles-groups.png`.

19. On 2026-12-19, candlelight: the candles light what's round them, more as it gets dark. On the panel, the frame,
   its rope and gilding and the stone near each group catch warm light, rendered from the panel's height maps
   (`candle_light()` in `slate2.py`: `candlelight.webp`, faded over the panel by opacity, no blend mode); at night the
   panel far from them is a little darker (`candle-dark.png`). On the wall, a soft warm glow on the stone round each
   group (`backdrop.js`, from where the page says the flames are). Strength by time of day, indoors and underground
   (`sceneFor()`, `candle`). Costs nothing per frame at rest (two still pictures); while playing, the wall works it
   out only in the strip round the candles.
   Screenshot: `screenshots/2026-12-19-candlelight.png` (by day, left, and at night).

## Current state
- **Library:** 138 sounds in `Audio/`, 49 loops and 89 one-shots. Details are in `Audio/README.md`.
- **Docs:** `docs/SOUND-SHOPPING-LIST.md` lists what's done and what's open, per item and per location.
- **Overview:** `README.md`, for anyone opening the repository.
- **Interface and engine:** run `python -I tools/serve.py` and open http://localhost:8780/ for the interface, or
  http://localhost:8780/admin/ for the engine admin page. Tests: `npm test`.
- **Visual style:** the rules for the look are in `STYLE.md`. Its images are rendered by `tools/ui-lab/slate2.py` into
  `ui/`; the wall's test page is in `lab/` (http://localhost:8780/lab/).
- **Screenshots:** after every bigger interface change, `node tools/screenshot.mjs <name>` saves one to
  `screenshots/` (gitignored), for the project's visual history.
- **Local only, ignored by Git:**
  - `Audio-originals/` (176 MB): every file before processing, needed to process it again. It doesn't hold the 9 sounds
    found on 2026-12-06; their sources are linked in `Audio/CREDITS.md`. The 2026-12-07 sounds are in
    `Audio-originals/oneshots/added-2026-12-07/`, `Audio-originals/oneshots/dragon-studio-2026-12-07/` and
    `Audio-originals/loops/added-2026-12-07/`.
  - `tools/audio/.venv` (376 MB): the Python environment for the processing scripts, also used by
    `tools/music/render.py` and `tools/ui-sounds/render.py`.

## Not done yet
1. **Nothing left to find.** Calm desert (`desert-wind` is the main desert loop instead), tavern laughter and mugs were
   dropped. Open replacements (shopping list): a better dragon roar, `wolf-howl-distant` (distorted), longer versions of
   the short loops, and second versions of raven, wooden door, owl and frog.
2. **Credits for the older sounds:** the V1 sounds and the 6 hand-picked loops have no recorded source yet.
3. **Known weak spots:** listed in `Audio/README.md`.
   - `wolf-howl-distant` has distortion in the original recording.
   - `dragon-roar` is low quality.
   - Some loops repeat quickly: `strong-wind` every 7 s (`blizzard` can replace it), `waves-2` to `waves-4` every 11–13 s.
4. **Tune the V2 engine by ear.** It's built and checked by measurement, not yet by listening: distances, hush depth,
   reverb amounts, how often sounds play and loop levels are first guesses (`docs/ENGINE-V2.md`, "Where to tune").
5. **Browser testing:** Firefox and Safari haven't been tested. Chrome decodes all 138 files and runs the engine.
6. **Music test: waiting for a listen.** Built on 2026-12-09 (`docs/MUSIC-TEST-PLAN.md`): synthesised music in D minor
   that follows Threat and Eeriness, switched on from the admin page only. Measured, not yet heard. Listening sheet:
   `docs/MUSIC-TEST-LISTENING.md`. Decided on 2026-12-09: committed, but it stays on the admin page only until
   it's clear whether music should be part of the soundscape. Known: `dark-drone` sits about a third of a semitone above B, out of tune with the music's D minor.
7. **More interface.** Later ideas from the plan: Encounter button, saved scenes, share links, "DM is talking" button,
   sound board, travel mode, sound filters. New parts follow `STYLE.md`.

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
