# Sound engine V2: plan

Status: **approved and built** on 2026-12-07. How the result works and where to tune it: `ENGINE-V2.md`.

V2 keeps V1's idea: a few looping beds, with random one-shots on top. What changes is how the user steers it. V1's
single danger slider is split into **Time, Weather, Threat and Eeriness**. Threat now decides how close monsters
sound, wildlife goes quieter before a monster is heard, and each location gets its own acoustic space, with an
**Inside** option. A simple admin page controls all of it.

## 1. What V1 does well, and what V2 keeps

| V1 | Keep in V2 |
|---|---|
| Engine, catalog and UI are separate files | Same split, plus a separate module for the selection logic, so it can be tested without audio |
| Smooth fades everywhere (`setTargetAtTime`), loops crossfade over about 8 s | Same |
| Loops start at a random point, so two sessions never sound the same | Same |
| One-shots come at random intervals, never on a fixed beat | Same |
| One-shots get a random pitch (±7 %), pan, volume and distance (quieter, duller, more reverb) | Same idea, but distance is now chosen on purpose (see 4) |
| The last 5 one-shots can't come back straight away | Same, but by sound group: `wolf-howl`, `-2`, `-3` and `wolf-pack-howl` count as one howl |
| Rules about what fits together: no birds at night, thunder only in a storm | Becomes the core of the catalog: every sound gets tags (see 3) |
| Loops are only swapped when they no longer fit, not on every slider move | Same, with a small margin so a slider wobble doesn't swap loops back and forth |
| Settings are applied 400 ms after the last change, not on every pixel of a slider drag | Same |
| The scene slowly changes on its own (a layer is swapped every 70–150 s) | Kept, but slower, and only for the optional extra layer. The base loop only changes when a setting does, or on **Reroll** |

## 2. What V1 does less well, and the fix

| Problem in V1 | Fix in V2 |
|---|---|
| One danger value does five jobs: picks the base loop, sets day or night, allows monsters, makes sounds more frequent, adds reverb. A dangerous day forest or a quiet tense scene is impossible | Four separate controls, each with one clear job (see 4) |
| The danger slider is rescaled per location (the dungeon starts at 0.45), so 0 doesn't always mean 0 | All sliders are absolute: 0 means the same everywhere |
| Reverb is one fake hall for every location, only on one-shots, and its amount follows danger | An acoustic space per location; the amount follows distance (see 5) |
| Distance is random for every sound | Each sound has a sensible range (thunder is never close, a snarl is never far); for monsters, Threat sets the distance |
| Per-file volume fixes (`gain: 2.35`) and loop points in the catalog | Not needed: every file is now levelled and loops cleanly |
| Nothing stops the mix from clipping when many sounds play at once | A safety limiter at the end of the chain |
| Every decoded file stays in memory forever. A decoded 3-minute loop is about 70 MB | Loops leave memory once they have faded out; one-shots of the current location stay loaded |
| One-shots load the moment they're first played, which can make them late | The current location's one-shots are loaded in the background after Play |
| The number of layers (1 or 2) is a coin toss | Layers have a reason: weather, time of day, eeriness, plus at most one random extra |

## 3. The catalog: every sound gets tags

All 138 files go into `catalog.js`, with tags instead of V1's single danger value.

**Loops**
- `loc`: the locations it belongs to. `role`: base (the main bed) or layer (added on top).
- `time`: when it fits, from dawn, day, dusk and night.
- `weather`: for weather layers, which weather they make audible. For base loops, which weathers they don't clash with.
- `threat` and `eerie` (0–1): how dangerous and how unnatural it sounds. They decide which base loop fits best.
- `wildlife` (0–1): how much animal life is in it (birds, frogs, insects). Used to quiet it down before a monster.
- `inside`: recorded indoors (tavern, rain on a roof) or outdoors.

**One-shots**
- `kind`: wildlife, monster, eerie, weather, people, object or nature.
- `group`: variants of one sound (`wolf-howl`, `-2`, `-3`), so the same howl isn't heard twice in a row.
- `loc`, `time`, `weather`, `inside`: when and where it can play. Birds are outside sounds; a knock or a creaking
  floor is an inside sound.
- `threat` and `eerie`: how scary it is.
- `dist`: the closest and furthest it may sound. Distant thunder is 0.7–1, a close snarl 0–0.3.
- `pan`: free, or fixed for files that already move (the "8D" horse gallop).

**Locations** list their base loops, possible extra layers, allowed weathers (no fog underground, no snow on the
coast) and their acoustic space.

A test checks the catalog: every file exists, every tag is valid, and every location has a base loop for every time
of day. Where one is missing, the nearest time is used. For example, plains at night use `summer-evening` with
crickets on top.

## 4. The controls and what each one does

| Control | Values | What it does |
|---|---|---|
| Location | the 10 locations | Picks the pool of loops and one-shots, and the acoustic space |
| Time | Dawn, Day, Dusk, Night | Picks day or night loops. Decides which animals are about: birds by day (most at dawn), owls, bats and wolves at dusk and night. Adds crickets at dusk and night in warm outdoor places |
| Weather | Clear, Fog, Rain, Storm, Snow (only those the location allows) | Adds the weather layer: light rain, thunderstorm, fog or mist, blizzard. A storm on the coast switches the sea to `stormy-sea`. Thunder one-shots only in a storm |
| Threat | 0–100 | How dangerous the place is. Monsters only appear above about 15, and come more often as Threat rises. **They also come closer** (below). Wildlife thins out a little as Threat rises. Tips the base loop choice a little toward darker ones |
| Eeriness | 0–100 | How unnatural it feels. Fades in the `dark-drone` layer (from about 30), allows ghost sounds, whispers and haunting wind, makes the reverb a little longer, and prefers eerie loops (`forest-spooky`, `forest-enchanted`) |
| Inside | on or off | Outdoor locations: you're in a tent, cabin or house (see 5). Taverns, castles and dungeons are always inside |

**Threat sets distance.** Every monster sound is placed at a distance from 0 (right next to you) to 1 (far away).
At Threat 20 monsters are nearly always far (around 0.85–1). At 50 they're around the middle. At 90 they can come
right up close (0.1–0.5). Each sound's own range still applies, so a close snarl stays close and its chance just
goes up with Threat. Distance is heard in four ways at once: quieter (up to about −20 dB), duller (high frequencies
fade, as through air), more reverb compared with the dry sound, and less sharp attack. So rising Threat sounds like
"they're getting closer", not just "louder".

**Wildlife goes quiet before a monster, a little.** When the engine decides a monster will be heard, it schedules
it 3 s ahead and:
- stops new wildlife one-shots (birds, frogs, crickets) from 3 s before until 8–20 s after;
- turns down only the animal part of the bed. Each loop is turned down by its `wildlife` amount, so a bird-filled
  forest dips and a windy mountain doesn't. Wind, water, rain, fire and people are never touched;
- scales the dip with how close the monster is: a far growl is about −1.5 dB, a close snarl at most −6 dB. That's
  noticeable, never silent;
- ramps back over about 8 s. If monsters come in quick succession, dips don't stack: the deepest one counts.

## 5. Reverb and Inside: my recommendation

**Reverb belongs to the place, not to danger.** Loops were recorded in their place and already carry its echo, so
they stay dry. One-shots are dry studio sounds; reverb is what puts them in the scene. How much reverb a one-shot
gets depends on its distance: near sounds are mostly direct, far sounds mostly reverb. That's how our ears judge
distance, so Threat-driven distance and reverb work together.

Each location gets an acoustic space:

| Space | Locations | Character |
|---|---|---|
| Open | Plains, Deserts, Coasts | Short and faint: nothing to bounce off |
| Forest | Forests, Campsites | Soft and diffuse, highs absorbed by leaves |
| Marsh | Wetlands | Short, damp, dull |
| Valley | Mountains | Medium reverb plus a real echo (a repeat after 0.3–0.6 s), great for howls and roars |
| Street | Towns | Short, with a quick slap off the walls |
| Room | Taverns, and Inside anywhere | Small and warm |
| Hall | Castles | Long and bright stone |
| Cave | Underground | Long and dark, with strong early reflections |

The spaces are generated in code (shaped, decaying noise plus a few early echoes), like V1's reverb but shaped per
space. That means no extra files and no licences. Two reverbs crossfade when the location changes, so the space
doesn't jump. Eeriness makes the tail a little longer and wetter, which subtly feels "off".

**Inside** (for outdoor locations) means sitting in a tent, cabin or house:
- the outside world (base loop, weather, wildlife, monsters) goes through a muffling filter: highs cut from about
  1 kHz, about 6 dB quieter, as if through walls;
- rain becomes `rain-on-roof`, and a storm adds muffled thunder on top;
- one-shots now use the small Room space, and inside sounds (creaks, knocks, rats) become possible.

In taverns, castles and dungeons the location sounds are already inside; there, only the weather is muffled.

## 6. Engine structure

Plain JavaScript modules and the Web Audio API, no build step, like V1. That way it can still run from GitHub Pages.

```
app/
  index.html       the admin page
  js/catalog.js    every sound with its tags, and the 10 locations
  js/director.js   decides what plays: which loops, which one-shot next, at what distance, how deep the hush.
                   No audio code, so it can be tested in Node
  js/space.js      generates the acoustic spaces and the Inside filter
  js/buffers.js    loads and decodes files, and frees memory
  js/engine.js     the audio graph, loop crossfades, one-shot timing, hush, limiter
  js/admin.js      connects the admin page to the engine
tests/             Node tests for the catalog and director.js (node --test, no packages needed)
```

**Signal chain.**
- Loops go to a bed group and a weather group. Animal-rich loops pass through a wildlife fader, which is where
  the hush dips.
- One-shots pass through their distance filter and panner. They go dry to the one-shot group, and through a
  distance-dependent send to the reverb.
- Everything outside passes the Inside filter, which is off when outside.
- Then the master volume, then the limiter, then the speakers.

The admin page gets a fader for each group.

**Timing.** One-shots are planned a few seconds ahead on the audio clock, not just with `setTimeout`. A monster's
hush can then start exactly 3 s before it.

## 7. The admin page

Plain and functional, no artwork:
- **Main:** Play/Stop, master volume, Location, Time, Weather (unavailable options greyed out), Threat, Eeriness,
  Inside, Reroll.
- **Mixer:** faders for bed, weather, wildlife, one-shots and reverb, plus an Activity slider (how often one-shots
  come).
- **Test buttons:** play a monster now (to hear distance and hush), play a wildlife sound now, play an eerie sound
  now.
- **Now playing:** every loop with its level, and the current acoustic space.
- **Log:** each one-shot with its kind, distance and hush depth, and each loop change with the reason ("night:
  forest-day → forest-night").

## 8. Build order

1. `catalog.js`: tag all 138 sounds, plus the catalog test.
2. `director.js`: selection, distance and hush rules, plus tests (for example: average monster distance drops as
   Threat rises; a hush never goes below −6 dB; no birds at night).
3. `space.js`: the acoustic spaces and the Inside filter.
4. `engine.js` and `buffers.js`: the audio graph, loops, one-shots, hush, limiter and memory handling.
5. The admin page.
6. Check it in the browser (no errors, the right sounds play, the log makes sense). Then you listen. Then update
   the docs and `PROGRESS.md`.

**What I can't check:** how it sounds. I can check that the right sounds play at the right levels and times; whether
it feels right is up to your ears. Expect a round of tuning (distances, hush depth, reverb amounts, how often
sounds play) after you've listened.

## 9. Not in this build

From earlier ideas, saved for later: the Encounter build-up button, saved scenes and share links, the "DM is talking"
button, the sound board, travel mode between locations, filters to switch off categories or single sounds, and the
real V2 visuals. The engine is built so these can be added without starting over.
