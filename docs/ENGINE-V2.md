# Sound engine V2

How the V2 engine works, how to run it, and where to tune it. The reasoning behind it is in `ENGINE-V2-PLAN.md`.

## Running it
```
python -I tools/serve.py        then open http://localhost:8780/ (the interface) or /admin/
npm test                        or: node --test tests/*.test.js
```
Both pages need a local server: browsers won't load JavaScript modules or audio from a `file://` page.

## Files
| File | What it does |
|---|---|
| `index.html`, `ui/` | The interface at `/`: pre-rendered images made by `tools/ui-lab/slate2.py`, live controls on top. Its rules are in `STYLE.md` |
| `ui/backdrop.js`, `ui/scenes.js` | The wall behind the panel, relit live by the settings (`docs/BACKGROUND-PLAN.md`) |
| `ui/sfx.js`, `ui/sfx/` | The panel's own click sounds, synthesised by `tools/ui-sounds/render.py` (rules: `STYLE.md`, "Sound of the panel") |
| `admin/index.html`, `admin/admin.css`, `admin/admin.js` | The admin page at `/admin/`: Settings on the left; on the right a Log panel with what plays now and every event |
| `app/js/catalog.js` | All 138 sounds with their tags, the weathers, and the 10 locations |
| `app/js/director.js` | Decides what plays. No audio code, so it's tested in Node |
| `app/js/space.js` | The 8 acoustic spaces, generated in code, and the Inside filter |
| `app/js/buffers.js` | Loads and decodes files (background loads six at a time, dropped connections retried), and lets go of them |
| `app/js/engine.js` | The Web Audio side: loops, one-shots, reverb, the hush, the music bus, the limiter |
| `app/js/music.js` | The music test: which music layers play how loud, when phrases come. No audio code |
| `tools/music/render.py`, `check.py` | Synthesise the music into `Audio/music/`, and measure it (`docs/MUSIC-TEST-PLAN.md`) |
| `tests/catalog.test.js` | Every file exists and is used, every tag is valid, every location has loops and one-shots |
| `tests/director.test.js` | The rules: no birds at night, monsters closer with Threat, a gentle hush, and more |
| `tests/music.test.js` | The music rules: silent when off, layers only rise with the mood, no calm phrases above Threat 0.7 |
| `tests/buffers.test.js` | The loader: six downloads at a time, a needed file skips the queue, retries, letting go |
| `tests/sfx.test.js` | Every panel sound variant exists, and no file in `ui/sfx/` is unused |
| `tools/serve.py` | Local server with the right file types. An optional port: `tools/serve.py 8781` |
| `tools/screenshot.mjs` | Saves a full-size screenshot of the page to `screenshots/` (gitignored) |

## Controls
| Control | Effect |
|---|---|
| Location | The pool of loops and one-shots, and the acoustic space |
| Base loop | Automatic, or one loop chosen by hand (for example the castle instead of the tavern) |
| Time | Dawn, Day, Dusk, Night: day or night loops, which animals are about, crickets at dusk and night |
| Weather | Only the weathers the location allows. Adds the weather layer; storms on the coast switch to `stormy-sea`, snow in the mountains to `blizzard` |
| Threat | Monsters from 15 up, more often and closer as it rises; more rustling and twigs; a little less wildlife; darker base loops |
| Eeriness | `dark-drone` from 30 up, eerie one-shots from 20 up, longer and wetter reverb, eerie base loops |
| Inside | Outdoor locations only: the outside is muffled, rain becomes rain on the roof, inside sounds (creaks, knocks) can play |
| Mixer | Faders for bed, layers, wildlife one-shots, other one-shots and reverb; Activity scales how often one-shots come |
| Music (admin page only, a test) | Off by default. On: a calm bed, plus a tense layer from Threat 25 and an eerie layer from Eeriness 25, with phrases on top. Level fader, and Solo music to mute the ambience for 30 s |

**Hooks for the page:** `engine.onChange()` runs after every change. `engine.onShot({ id, kind, dist, side, flash })`
runs as each one-shot starts; `flash` (0–1) is set for thunder, which the background shows as lightning. Thunder
sounds start 3 s × distance after that call, so the flash comes first, as in real life.

## How it decides
**Loops** (`planLoops`). One base loop, plus layers that each have a reason:
- **extra**: a random optional layer from the location's list. Not scarier than the settings. Swapped every 2.5–5 minutes.
- **weather**: from the weather setting.
- **time**: crickets at dusk and night, in warm outdoor places, in clear or foggy weather.
- **eerie**: `dark-drone`, louder as Eeriness rises.

A base loop is kept while it still fits: right time and weather, and its mood is within 0.45 of the Threat and
Eeriness settings. **Reroll** picks the base and extra again. A new location always starts fresh.

**One-shots** (`pickShot`). Each kind has a rate per minute (`rates`). A kind is drawn by rate, then a sound within
that kind by weight. A sound must fit the location, time, weather and inside/outside. Recently heard sounds are
less likely, and each sound group waits its `gap` before it can play again. One-shots are at least 2.5 s apart.

**Distance** (`distanceFor`, `renderDistance`). 0 is right here, 1 is far. Monsters centre on `1.05 − 0.9 × Threat`,
within their own range. Other sounds are spread across their range. A farther sound:
- is up to 18 dB quieter;
- loses its highs (lowpass from 20 kHz down to 2.4 kHz);
- gets less dry sound and more reverb;
- has a softer attack;
- is panned less wide.

**Hush** (`hushFor`). A monster is scheduled 3 s ahead. From then until 8–20 s after it ends:
- no new wildlife one-shots start;
- wildlife one-shots and each loop's animal share are turned down by 1.5–6 dB, depending on how close it is.

Overlapping hushes take the deepest, not the sum.

**Music** (`music.js`, a test: `docs/MUSIC-TEST-PLAN.md`). It has its own bus into the master, skipping the Inside
filter, the spaces and distance; its reverb is baked into the files. `engine.set({ music: true })` fades it in over
4 s. Layer levels follow Threat and Eeriness with a 3 s glide. Phrases come one at a time, at least 8 s apart, never
the same twice in a row. During a hush or thunder the music drops 3 dB. The files load only when music is first
turned on. Location and weather don't change it. `engine.playPhrase('calm')` plays one now (or `'tense'`, `'eerie'`).

**Spaces.** Every location has an outside and an inside space. Outside sounds use the outside space and pass the
Inside filter (900 Hz, −6 dB) when the listener is inside. Inside sounds use the inside space. Loops get no reverb,
because they already carry the sound of their place.

## Where to tune
| To change | Look at |
|---|---|
| Which sounds fit where, how scary they are, how far away | Tags in `catalog.js` |
| How often things happen per location | `rates` per location in `catalog.js`, and `rates()` in `director.js` |
| How close monsters come | `monsterMean` in `director.js` |
| How distance sounds | `renderDistance` in `director.js` |
| How deep and how long the hush is | `hushFor` in `director.js` |
| Reverb character per place | `SPACES` in `space.js` |
| How muffled Inside is | `SHELTER` in `space.js` |
| Loop levels | `gainDb` in `planLoops`, `trimDb` per loop in `catalog.js` |
| Starting fader levels | `FADERS` in `engine.js` |

Run `npm test` after a change: the tests catch broken tags and rules that no longer hold. To hear a one-shot
straight away, type `engine.trigger('monster')` in the browser console (or `wildlife`, `nature`, `eerie`, `weather`,
`people`).

## Screenshots
After every bigger interface change, save a screenshot for the project's visual history (the server must be running):
```
node tools/screenshot.mjs admin-layout       saves screenshots/<date>-admin-layout.png
```
It presses Play and waits 8 s so the log has content. Options: `--size 1440x900`, `--wait 12`, `--no-play`, and
`--setup "engine.set({ time: 'night' })"` to set up a scene first. The `screenshots/` folder is not committed.

## Known limits
- Only tested in Chrome (the built-in browser of the Claude app). Firefox and Safari still need a check.
- Each 3-minute loop takes about 70 MB once decoded. Up to 5 loops play at once, and more during a crossfade.
- All of the tuning is a first guess: it has been checked by measurement, not by ear.
