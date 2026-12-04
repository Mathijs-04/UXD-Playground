# Sound shopping list

Everything a complete soundscape needs for the 10 V2 locations, and what is still missing.
✅ = in the library now, ⬜ = still to find. Paths are relative to `Audio/`.

**Still to find: 20 sounds** (4 loops, 15 one-shots, 1 extra). One good file per item is enough. Many items serve several
locations, so each appears only once under **To find**.

## To find

### Loops (4)
| # | Sound | For | What it should contain |
|---|---|---|---|
| L1 | Farmyard | Plains & Farmlands | Distant cattle and sheep, chickens, light farm work |
| L2 | City at night | Towns & Cities (dark end) | Empty streets, distant footsteps and dogs, no crowd |
| L3 | Castle hall | Taverns & Castles (dark end) | Large stone room, echoes, distant steps, no music |
| L4 | Quiet inn | Taverns & Castles (calm end) | A few murmuring voices, a hearth, the odd mug |

### One-shots (15 left of 16)
| # | Sound | Used in |
|---|---|---|
| S1 | Raven or crow caw | Forests, Wetlands, Deserts, Mountains |
| S2 | Twig snap or branch crack | Forests, Campsites |
| S3 | Eagle or hawk cry | Mountains, Deserts, Plains |
| S4 | Sheep bleat | Plains, Mountains |
| S5 | Horse whinny or snort | Plains, Towns, Campsites |
| S6 | Rattlesnake rattle or snake hiss | Deserts, Wetlands |
| S7 | Bog bubbles (mud or gas plopping) | Wetlands |
| S8 | Something splashing into water | Wetlands, Coasts, Underground |
| S9 | Rockfall or pebbles falling | Mountains, Underground |
| S10 | Rat squeak | Underground, Towns, Taverns |
| ~~S11~~ | ~~Church or town bell~~ ✅ `oneshots/objects/church-bell` | Towns |
| S12 | Horse and cart passing | Towns, Plains |
| S13 | Wooden door opening or closing | Taverns, Towns |
| S14 | Heavy door or iron gate | Underground, Taverns & Castles |
| S15 | Mugs clinking | Taverns |
| S16 | Armoured footsteps (a guard walking by) | Taverns & Castles, Underground |

### Extra layer (1)
| # | Sound | Why |
|---|---|---|
| X1 | Rain on a roof, heard from inside | So the tavern, castle and dungeon hear rain muffled, not as an outdoor shower |

### Nice to have, only if you come across them
| Sound | Why |
|---|---|
| Rough or stormy sea (loop) | The coast only gets a dark end by adding the thunderstorm layer |
| Calm desert, still heat with insects (loop) | Both desert loops are wind |
| Longer strong wind (loop) | `strong-wind` repeats every 7 seconds |
| Second versions of the most frequent one-shots (S1, S13, S15) | Hearing the same raven or door every few minutes gets noticeable |

## Per location

Each location's loops run from calm to dark. Shared layers can be added to any outdoor location.

### Forests & Woodlands: complete apart from 2 one-shots
- **Loops:** ✅ `forest-day`, ✅ `forest-clearing`, ✅ `forest-pine`, ✅ `forest-autumn`, ✅ `forest-enchanted`, ✅ `rainforest`, ✅ `forest-night`, ✅ `forest-spooky`
- **One-shots:** ✅ songbird song and chirps, ✅ woodpecker, ✅ owl, ✅ wolf howl (near and distant), ✅ beast growl, ✅ giant spider, ⬜ S1 raven, ⬜ S2 twig snap

### Wetlands & Swamps
- **Loops:** ✅ `lake`, ✅ `swamp`, ✅ `marsh-night`
- **One-shots:** ✅ frog croak, ✅ flies, ✅ killdeer, ✅ owl, ⬜ S7 bog bubbles, ⬜ S8 splash, ⬜ S6 snake, ⬜ S1 raven

### Plains & Farmlands
- **Loops:** ✅ `meadow`, ✅ `summer-evening`, ⬜ L1 farmyard
- **One-shots:** ✅ cow, ✅ rooster, ✅ quail, ✅ dog, ✅ cat, ⬜ S4 sheep, ⬜ S5 horse, ⬜ S12 cart, ⬜ S3 hawk

### Mountains & Highlands
- **Loops:** ✅ `mountain-peak`, ✅ `winter-wind`, ✅ `strong-wind`
- **One-shots:** ✅ wind gust, ✅ wolf howl, ✅ dragon roar, ⬜ S3 eagle, ⬜ S9 rockfall, ⬜ S4 sheep

### Deserts & Wastelands
- **Loops:** ✅ `desert-wind`, ✅ `wasteland`
- **One-shots:** ✅ wind gust, ✅ haunting wind, ✅ beast growl, ⬜ S6 rattlesnake, ⬜ S1 raven, ⬜ S3 hawk

### Coasts & Oceans: complete
- **Loops:** ✅ `waves-1` to `waves-4`, ✅ `underwater-hum`
- **One-shots:** ✅ seagull calls (7), ✅ wave crashes (4), ✅ shore waves, ✅ whale song, ✅ sea dragon roar, ✅ deep-sea alien

### Towns & Cities
- **Loops:** ✅ `village`, ✅ `city`, ⬜ L2 city at night
- **One-shots:** ✅ dog, ✅ cat, ✅ rooster, ✅ church bell, ⬜ S12 cart, ⬜ S13 door, ⬜ S5 horse, ⬜ S10 rat

### Taverns & Castles
- **Loops:** ⬜ L4 quiet inn, ✅ `tavern`, ⬜ L3 castle hall
- **One-shots:** ✅ floorboard creak, ✅ cat, ✅ dog, ⬜ S15 mugs, ⬜ S13 door, ⬜ S14 heavy door, ⬜ S16 armoured footsteps, ⬜ S10 rat
- **Layers:** ✅ `torch`, ⬜ X1 rain on the roof

### Campsites & Wilderness
- **Loops:** ✅ `campfire`, ✅ `bonfire`, ✅ `embers`. Add `forest-night` or `summer-evening` around them.
- **One-shots:** ✅ owl, ✅ wolf howl, ✅ frog, ✅ beast growl, ⬜ S2 twig snap, ⬜ S5 horse snort

### Underground & Dungeons
- **Loops:** ✅ `underground-river`, ✅ `cellar-drip`, ✅ `dungeon`, ✅ `cavern`
- **One-shots:** ✅ chains, ✅ distant footsteps, ✅ bat, ✅ giant spider, ✅ beast growl, ✅ ghost wail, ⬜ S14 heavy door, ⬜ S10 rat, ⬜ S9 rockfall, ⬜ S8 splash, ⬜ S16 armoured footsteps

### Shared layers (any location)
✅ `light-rain`, ✅ `thunderstorm`, ✅ `fog`, ✅ `morning-mist`, ✅ `stream`, ✅ `waterfall`, ✅ `torch`, plus the one-shots
✅ distant thunder and ✅ wind gust.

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
