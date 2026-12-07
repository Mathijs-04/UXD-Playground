# Sound shopping list

Everything a complete soundscape needs for the 10 V2 locations, and what is still missing.
✅ = in the library now, ⬜ = still to find. Paths are relative to `Audio/`.

**Still to find: 2 sounds** (1 loop, 1 one-shot), plus 9 replacements for weak files. One good file per item
is enough. Many items serve several locations, so each appears only once under **To find**.

**Priority:** 1 = the original list, needed to complete the 10 locations. 2 = find next. 3 = later, while the engine
is being built. Items added on 2026-12-07 (L5 onwards, S17 onwards) are for the planned V2 controls: time of day,
weather, threat (with an Encounter build-up) and eeriness. Those controls aren't final yet.

## To find

### Loops (1)
| # | Sound | For | What it should contain | Priority |
|---|---|---|---|---|
| L7 | Calm desert | Deserts & Wastelands (calm end) | Still heat, a few insects, very little wind. Both current desert loops are wind | 3 |

### One-shots (1)
| # | Sound | Used in | Notes | Priority |
|---|---|---|---|---|
| S25 | Laughter or a cheer | Taverns | A short burst from a small group | 3 |

Dropped on 2026-12-07: S15 mugs clinking.

### Done
| # | Sound | Now in the library |
|---|---|---|
| S1 | Raven or crow caw | `oneshots/birds/raven-caw` |
| S2 | Twig snap | `oneshots/nature/twig-snap` |
| S3 | Eagle or hawk cry | `oneshots/birds/hawk-cry-1`, `hawk-cry-2` |
| S4 | Sheep bleat | `oneshots/animals/sheep-bleat` |
| S5 | Horse whinny | `oneshots/animals/horse-neigh` |
| S6 | Rattlesnake rattle or snake hiss | `oneshots/animals/snake-rattle` |
| S7 | Bog bubbles | `oneshots/water/bog-bubbles` |
| S8 | Splash | `oneshots/water/splash` |
| S9 | Rockfall | `oneshots/nature/rockfall` |
| S10 | Rat squeak | `oneshots/animals/rat-squeak-1`, `rat-squeak-2` |
| S11 | Church or town bell | `oneshots/objects/church-bell` |
| S12 | Horse and cart passing | `oneshots/people/horse-cart` |
| S13 | Wooden door | `oneshots/objects/door-wood-creak` |
| S14 | Heavy door or iron gate | `oneshots/objects/door-heavy` |
| S16 | A guard walking by | `oneshots/people/footsteps-guard` (boots on wet stone, not clearly armour) |
| S17 | Rustling in undergrowth | `oneshots/nature/rustle-leaves`, `rustle-branches` |
| S18 | Heavy creature footsteps | `oneshots/creatures/footsteps-heavy` |
| S19 | Close snarl | `oneshots/creatures/snarl-close` |
| S20 | Goblin | `oneshots/creatures/goblin-death` (a death cry, not chatter) |
| S21 | Close thunder | `oneshots/weather/thunder-close` |
| S22 | Large wings flapping | `oneshots/creatures/wings-flap` |
| S23 | Whispers | `oneshots/spooky/ghost-whisper` |
| S24 | Blacksmith hammering | `oneshots/people/blacksmith-hammer` |
| X1 | Rain on a roof, heard from inside | `loops/layers/weather/rain-on-roof` |
| L1 | Farmyard | `loops/plains-farmlands/farmyard` |
| L2 | City at night | `loops/towns-cities/town-evening` (an evening town; uneven, see `Audio/README.md`) |
| L3 | Castle hall | `loops/taverns-castles/castle-corridors` |
| L4 | Quiet inn | `loops/taverns-castles/tavern-quiet` |
| L5 | Night insects | `loops/layers/nature/crickets` (kept quiet on purpose) |
| L6 | Stormy sea | `loops/coasts-oceans/stormy-sea` |
| L8 | Ominous drone | `loops/layers/eerie/dark-drone` |

### Replacements, when you come across better files
| # | Replaces | Why | Priority |
|---|---|---|---|
| R1 | `oneshots/creatures/dragon-roar` | Low quality (no sound above 12 kHz), and it's the sound players notice most | 2 |
| R2 | `oneshots/spooky/footsteps-distant` | Distortion in the original recording | 3 |
| R3 | `oneshots/animals/wolf-howl-distant` | Distortion in the original recording | 3 |
| R4 | `oneshots/spooky/chains-drag` | Distortion in the original recording | 3 |
| R5 | `oneshots/weather/wind-gust` | Distortion in the original recording | 3 |
| R6 | `loops/mountains-highlands/strong-wind` | Repeats every 7 seconds; needs a longer recording | 3 |
| R7 | `loops/coasts-oceans/waves-2` to `waves-4` | Repeat every 11–13 seconds; longer recordings | 3 |
| R8 | `loops/underground-dungeons/cellar-drip` | Repeats every 19 seconds | 3 |
| R9 | Second versions of raven, wooden door, owl, frog, wolf howl | Hearing the same one every few minutes gets noticeable. Keep the current file and add the new one | 3 |

## Per location

Each location's loops run from calm to dark. Shared layers can be added to any outdoor location.

### Forests & Woodlands
- **Loops:** ✅ `forest-day`, ✅ `forest-clearing`, ✅ `forest-pine`, ✅ `forest-autumn`, ✅ `forest-enchanted`, ✅ `rainforest`, ✅ `forest-night`, ✅ `forest-spooky`
- **One-shots:** ✅ songbird song and chirps, ✅ woodpecker, ✅ owl, ✅ wolf howl (near and distant), ✅ beast growl, ✅ giant spider, ✅ raven, ✅ twig snap, ✅ rustling, ✅ heavy footsteps, ✅ goblin, ✅ wings, ✅ whispers

### Wetlands & Swamps
- **Loops:** ✅ `lake`, ✅ `swamp`, ✅ `marsh-night`
- **One-shots:** ✅ frog croak, ✅ flies, ✅ killdeer, ✅ owl, ✅ bog bubbles, ✅ snake rattle, ✅ raven, ✅ splash, ✅ rustling, ✅ whispers

### Plains & Farmlands
- **Loops:** ✅ `meadow`, ✅ `summer-evening`, ✅ `farmyard`
- **One-shots:** ✅ cow, ✅ rooster, ✅ quail, ✅ dog, ✅ cat, ✅ hawk, ✅ sheep, ✅ horse, ✅ horse and cart, ✅ rustling

### Mountains & Highlands
- **Loops:** ✅ `mountain-peak`, ✅ `winter-wind`, ✅ `strong-wind`
- **One-shots:** ✅ wind gust, ✅ wolf howl, ✅ dragon roar, ✅ hawk, ✅ raven, ✅ rockfall, ✅ sheep, ✅ heavy footsteps, ✅ goblin, ✅ wings

### Deserts & Wastelands
- **Loops:** ⬜ L7 calm desert, ✅ `desert-wind`, ✅ `wasteland`
- **One-shots:** ✅ wind gust, ✅ haunting wind, ✅ beast growl, ✅ snake rattle, ✅ raven, ✅ hawk, ✅ wings

### Coasts & Oceans
- **Loops:** ✅ `waves-1` to `waves-4`, ✅ `stormy-sea`, ✅ `underwater-hum`
- **One-shots:** ✅ seagull calls (7), ✅ wave crashes (4), ✅ shore waves, ✅ whale song, ✅ sea dragon roar, ✅ deep-sea alien, ✅ wings

### Towns & Cities
- **Loops:** ✅ `village`, ✅ `city`, ✅ `town-evening`
- **One-shots:** ✅ dog, ✅ cat, ✅ rooster, ✅ church bell, ✅ wooden door, ✅ horse and cart, ✅ horse, ✅ rat, ✅ blacksmith

### Taverns & Castles
- **Loops:** ✅ `tavern-quiet`, ✅ `tavern`, ✅ `castle-corridors`
- **One-shots:** ✅ floorboard creak, ✅ cat, ✅ dog, ✅ wooden door, ✅ heavy door, ✅ guard footsteps, ✅ rat, ✅ whispers (castle), ⬜ S25 laughter
- **Layers:** ✅ `torch`, ✅ `rain-on-roof`

### Campsites & Wilderness
- **Loops:** ✅ `campfire`, ✅ `bonfire`, ✅ `embers`. Add `forest-night`, `summer-evening` or ✅ `crickets` around them.
- **One-shots:** ✅ owl, ✅ wolf howl, ✅ frog, ✅ beast growl, ✅ twig snap, ✅ horse, ✅ rustling, ✅ heavy footsteps, ✅ goblin

### Underground & Dungeons
- **Loops:** ✅ `underground-river`, ✅ `cellar-drip`, ✅ `dungeon`, ✅ `cavern`
- **One-shots:** ✅ chains, ✅ distant footsteps, ✅ bat, ✅ giant spider, ✅ beast growl, ✅ ghost wail, ✅ heavy door, ✅ rat, ✅ rockfall, ✅ splash, ✅ guard footsteps, ✅ heavy footsteps, ✅ goblin, ✅ whispers

### Shared layers (any location)
✅ `light-rain`, ✅ `thunderstorm`, ✅ `fog`, ✅ `morning-mist`, ✅ `rain-on-roof`, ✅ `stream`, ✅ `waterfall`, ✅ `torch`,
✅ `crickets` (outdoors), ✅ `dark-drone`, plus the one-shots ✅ distant thunder, ✅ wind gust, ✅ close snarl
and ✅ close thunder.

## What makes a good file
**Loops**
- At least 60 seconds of steady sound. Longer files are fine: I trim them to 3 minutes and make them loop.
- No modern sounds (cars, planes, phones), no music, and no speech you can understand.
- No sudden loud events: those belong in one-shots.

**One-shots**
- Designed sound effects, not field recordings: those tend to sound too realistic and carry background noise.
- One clear sound, about 0.5 to 8 seconds.
- Little background noise, and not distorted or clipped.
- Silence before or after doesn't matter: I trim it.

You don't need to fix names, formats or volume: drop the files into `Audio/` and I'll process them like the rest.
Note where each file came from (a link is enough), so it can go into `Audio/CREDITS.md`.
