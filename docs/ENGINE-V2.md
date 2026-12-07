# Sound engine V2

How the V2 engine works, how to run it, and where to tune it. The reasoning behind it is in `ENGINE-V2-PLAN.md`.

## Running it
```
python -I tools/serve.py        then open http://localhost:8780/app/
npm test                        or: node --test tests/*.test.js
```
The admin page needs a local server: browsers won't load JavaScript modules or audio from a `file://` page.

## Files
| File | What it does |
|---|---|
| `app/index.html`, `app/admin.css`, `app/js/admin.js` | The admin page: every control, a live list of what plays, and a log |
| `app/js/catalog.js` | All 138 sounds with their tags, the weathers, and the 10 locations |
| `app/js/director.js` | Decides what plays. No audio code, so it's tested in Node |
| `app/js/space.js` | The 8 acoustic spaces, generated in code, and the Inside filter |
| `app/js/buffers.js` | Loads and decodes files, and lets go of them |
| `app/js/engine.js` | The Web Audio side: loops, one-shots, reverb, the hush, the limiter |
| `tests/catalog.test.js` | Every file exists and is used, every tag is valid, every location has loops and one-shots |
| `tests/director.test.js` | The rules: no birds at night, monsters closer with Threat, a gentle hush, and more |
| `tools/serve.py` | Local server with the right file types |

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
| Play now | Plays a one-shot of a kind straight away, to test distance and the hush |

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

Run `npm test` after a change: the tests catch broken tags and rules that no longer hold.

## Known limits
- Only tested in Chrome (the built-in browser of the Claude app). Firefox and Safari still need a check.
- Each 3-minute loop takes about 70 MB once decoded. Up to 5 loops play at once, and more during a crossfade.
- All of the tuning is a first guess: it has been checked by measurement, not by ear.
