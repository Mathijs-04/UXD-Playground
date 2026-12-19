# Visual style: Slate & Gilt

The rules for how Soundscape V2 looks. Read this before changing the interface at `/` or adding anything to it.
Most rules come from feedback on earlier attempts, so each one says why.

## The idea
A retro fantasy control panel, like the interfaces of Baldur's Gate II, Diablo, Divine Divinity and Morrowind. It is
an old object: carved blue-grey slate in a bronze frame, with gold-leaf lettering, verdigris in the corners, and ivy
and moss creeping in. It has been used for a long time, but it still works and is easy to read.

Two things matter more than anything else:
1. **It must not look like a modern web page.** Flat colour fields, rounded cards, plain geometric shapes, gradients
   used as decoration and system fonts are what to avoid. The V1 interface (`Sound-Design` repository) is the example
   of what this should *not* be.
2. **It must stay clear.** Weathering is detail, not noise. When weathering and legibility conflict, legibility wins.

## No AI images
No generated images, anywhere. Every surface comes from code: `tools/ui-lab/slate2.py` renders it from height maps and
materials with `tools/ui-lab/material.py`, then writes PNGs to `ui/img/`. Anything a person makes by hand is also fine.
A new part is either drawn in that renderer, so it gets the same light, materials and wear, or made by hand.

## How a page is built
- **Pre-rendered panel, live controls on top.** The panel, the frame and every fixed word are one image
  (`ui/img/panel.png`). Buttons, sockets, the seal, the bolt and the knobs are separate images, with one image per state
  (normal, hover, on). Live elements are positioned absolutely on top of them, at coordinates from the layout table `L`
  in `slate2.py`. The renderer writes `ui/layout.css` from that table, so never position things by hand in CSS.
- **Design size 520 × 366 CSS px, shown at 1.5×.** Everything is drawn at this small size and scaled up as a whole
  (`--k` in `index.html`). Images are rendered at 3× (`S = 3`), so they stay sharp on a 4K screen. Keep the design small
  and intricate: a big panel looks empty and cheap.
- **One light.** Light comes from the top left for every piece, with cast shadows, ambient occlusion, and specular on
  metal. A new piece rendered any other way will look pasted on.
- **Grain on top.** `ui/grain.css` lays animated SVG noise over the whole page. Keep it on every page. Its values
  (strength 0.70, contrast 3.5, size 1.10, overlay) were chosen by eye on 2026-12-09. It flickers in place: each
  frame jumps exactly half a tile, which has no direction (`tools/grain/frames.py` writes the frames); it must never
  glide or drift. Hard-light was tried and is far too harsh (the grain overrides the panel instead of shading it).

## Materials and colours
| Material | Used for | Notes |
|---|---|---|
| Blue-grey slate | panel field, keys | cool and dark. All 10 location keys have the same tone (normalised in `key()`): different colours made them look like categories |
| Bronze | frame, rims, arrows | warm and dark, with verdigris only in crevices and on frame edges |
| Gold leaf (`LEAF`) | lettering, the "on" state | the brightest thing on the panel. Only words and selections get it |
| Iron | the shelter bolt | dark grey, a little rust |
| Glass | gauges | threat is red, eeriness is violet. These are the only saturated colours |
| Gems | frame corners, divider | small red cabochons, as accents only |

- **Verdigris stays on the frame.** The green copper tarnish belongs on frame edges and in crevices. On buttons it was
  too much, so controls stay metallic (`patina()` strength about 0.3 or lower on controls).
- **Vegetation is subtle.** Ivy comes in along the left frame and two corners, and moss along the bottom
  (`vegetation()`). It stays on the frame and never covers a control or a word.
- **Disabled is darker, not hidden.** A socket that doesn't apply (for example weather underground) keeps its place and
  is shown dimmed (`brightness(.38) saturate(.3)`).

## Lettering
- **Fixed words are engraved in the image.** They use Bookman Old Style Bold (`BOOKOSB.TTF`) for labels and Perpetua
  Titling (`PERTILI.TTF`) for the title. These are Windows fonts, so rendering needs Windows or a copy of the fonts.
  Labels are in capitals with wide letter-spacing, about 10 px tall.
- **Gold lettering must stay readable.** Weathering once ate whole strokes, so these rules apply:
  - the leaf fills the cut almost flush (`level` about 0.8–0.85), so the cut walls don't shade thin strokes;
  - a flat base glow (`glow`) keeps strokes that face away from the light from turning black;
  - worn spots show gold underneath (`base=UNDER_LEAF`), never bare stone, so every letter keeps its shape;
  - worn and bright gold barely differ, and the tarnish mottling is light (`LETTER_TARNISH`, 0.1). In the user
    test of 2026-12-15, letters with darker, tarnished patches were hard to read, so wear on lettering shows as a
    little texture, never as a second colour. A label that isn't chosen follows the same rule in dull old gold
    (`UNDER_WORN_GOLD`); only a label that can't be chosen is tarnished dark;
  - drips, scratches, rust and patina are kept off the lettering (`keep_clear` in `panel()`).
- **Live text** (the variant name and the numbers) uses Sorts Mill Goudy from Google Fonts. It is filled with a
  gold-leaf texture (`background-clip: text`) and has a dark drop shadow, so it looks inlaid, not printed.
  - **Use lining figures** (`font-variant-numeric: lining-nums`). The font's default old-style figures have uneven
    heights: an 8 stood taller than its neighbours.
- **No text selection** on the page. It is a control panel, not a document.

## Words
The old interface's wording sounded generated. Rules:
- **Short, plain labels.** Use one or two words that name the thing: LOCATION, VARIANT, TIME OF DAY, WEATHER, THREAT,
  EERINESS, VOLUME, SHELTER. No flavour text, no taglines, no "Choose your realm" and no "Summon the storm".
- **Values are plain nouns:** Forest, Daylight Wood, Random, Outdoors. Location keys use one word.
- **Icons where a word would be clumsy** (time and weather), drawn as simple engraved symbols. A symbol must be clear
  on its own: Clear weather is a sun, because a star-like mark wasn't understood.
- **The default state names what it does.** The variant default is "Random" and stays "Random" while it plays, without
  the chosen loop in brackets.

## Background
The wall behind the panel is live (`ui/backdrop.js`, with the mood table in `ui/scenes.js`). It is the original dark
stone wall with its warm torch glow from the upper left, and by day in clear weather it looks exactly like the static
picture. The settings only nudge it: time shifts its tone a little, weather adds one faint layer (slightly wet stone,
a thin haze, a little frost, a short soft glint of lightning), threat a faint red from below, eeriness drains a little
colour. Indoors, a faint, upright patch of window light falls on the wall. A little moss grows in the lower joints
and a few stems of ivy creep in from the edges, away from the panel; they're part of the wall and don't change. Rules:
- **Same world as the panel.** The wall is rendered by `slate2.py` (`wall()`) as maps; the shader relights them with
  `material.py`'s light model and its 1.15 gamma. Never replace it with CSS gradients or a stock texture.
- **Subtle, always.** No setting changes the wall's colour or style. Keep tints within about 20–30 % of the default,
  wet and frosted stone close to dry stone, and effects you notice when you look, not before. (On 2026-12-09 the
  first, barely visible strengths were raised by about half: the colour shifts were too hard to see.) One wall for
  every location.
- **Light stays on the left.** The panel's shadows are baked for it. Time changes only the light's height a little,
  never the side. Only the threat glow (from below) adds another direction.
- **Effects live on the stone.** Rain darkens the stone and runs faintly down the joints, frost settles on the top
  edges, fog drifts in thin banks, raindrops show in the window's light. No flat overlays.
- **The panel wins.** The background around the panel stays at most a third as bright as the panel (now about 0.08–0.13 of
  it), low in saturation except the deep threat red. The vignette and the blur stay.
- **Slow.** Changes fade over a few seconds, like the audio. Only the torch flickers, and lightning is short. Nothing
  moves while the sound is stopped, and nothing moves at all with reduced motion.
- **Check it** on the lab page `lab/backdrop/` (a debug bar, or URL parameters such as `?time=dusk&weather=rain&inside=1`).

## Controls
- **They behave like what they look like.** The shelter bolt looks like a lever you slide, so it can be dragged, and it
  snaps to whichever end is nearer. A click alone doesn't move it, and the icons beside it can't be clicked: like a
  real bolt, it has to be slid. The keyboard works too (arrow keys, Space, Enter).
- **Every control works with the keyboard and has a label.** Use `role`, `aria-label`, `aria-checked` and
  `aria-disabled`. Focus shows as a thin dotted gold outline.
- **Hover is subtle:** a slightly brighter state image, never a colour flip.
- **Chosen, not chosen, can't be chosen.** A two-sided control shows all three: the chosen side in bright gold leaf,
  the other in dull old gold, and a side that can't be chosen tarnished dark with its leaf nearly gone (the shelter
  icons and their captions; `shelter_icons()` in `slate2.py` cuts the lit and worn states from other renders of the
  panel, so the stone around them matches). Disabled sockets darken the same way.
- **Controls sit in the stone.** Every control has a seat: a recess, a groove or a rim. The shelter's icons each sit
  in a small round notch with a thin worn-gold rim and the bolt in its own rimmed notch; OUT and IN, small, name the
  icons for first-time users. No control floats on bare stone.
- **Nothing pops in.** Every image the interface uses, including hover, pressed and Pause states, is loaded and
  decoded before the panel fades in (the script after the panel in `index.html` finds them in the stylesheets).

## The living panel
The panel is a picture that comes alive while the sound plays, and holds still when it stops:
- **At rest the panel is exactly its picture,** apart from the candle flames (see Candles). Every living part is an
  extra layer that is off (or paused) while nothing plays, and off with reduced motion.
- **Light only, and slow.** Nothing moves position. Light changes: glass gauges with molten veins (Threat) and drifting
  mist (Eeriness), moving slowly enough to notice only when you look; the garnets glow faintly with the loudness of
  the sound; candlelight makes the gilding glint and the panel's warm shading breathe with the wall's torch, and
  lightning flashes in the gold too.
- **Fantasy, not interface.** A moving light should look like fire, embers or magic in old metal, never like a clean
  progress bar or a UI highlight. Pressing Play only makes the centre garnet flare up and settle; a gold light running
  along the divider's cord was tried and removed on 2026-12-09.
- **Every lit state is rendered, not drawn in CSS.** Lit garnets and the glints come from extra renders of
  the panel (`listen_sprites()`, `candle_sprites()` in `slate2.py`), so they match it to the pixel. CSS only fades
  and masks them.
- **History in the surface.** An inscription in an invented script runs just inside the frame (`inscription()`), its
  gilding nearly gone; small rivets line the frame, the gilding is chipped and the stone finely scratched. Keep these
  faint: texture you discover, not decoration you read.

## Candles
Old candles stand along the frame's top edge (`candles()` in `slate2.py`, groups in `CANDLE_GROUPS`). They're the one
thing that breaks the panel's square outline.
- **A few groups, spaced out, never crowded.** The big cluster (six candles, three lit) stands at the upper left,
  where the panel's light comes from; a lone candle stands between it and the title; a small group of three stands
  right of the title, short of the ivy. Plenty of bare edge stays between them, and the title plaque, the corner
  pieces and the ivy stay clear. Chosen on 2026-12-19 over a layout with two small, scattered groups on the right
  (too weak, and the left half too empty).
- **Imperfect and molten.** They lean, bulge and taper, their tops have slumped and rounded over, and wax has run down
  them. Neat, straight, evenly spaced candles were rejected on 2026-12-19 (they looked like tubes, and at a glance
  like a little sandcastle): in a group they stand close together, fused at their feet, the lit ones tallest, the rest
  stubs.
- **No hard lines.** Where the wax runs over the frame it hangs as one soft sheet, its underside sagging unevenly into
  drips that are wide where they leave it and narrow to a drop. A straight underside, and thin runs hanging from it,
  looked like legs. The candles' feet sink into the wax rather than ending in a cut.
- **A small extra, not a feature.** The wax is old and smoked, dimmer than the gold leaf. The big cluster is about
  45 px wide and 32 px tall at design size; the others are smaller.
- **Every flame stands against the dark wall,** never in front of another candle, where it disappears.
- **Always lit,** from the moment the page loads, whether or not sound plays (Mathijs's choice, 2026-12-19). They're
  the one living part that moves at rest. The wax near each flame glows from inside; that's baked into the picture.
- **The flames are minimal:** one small rendered teardrop (`flame.png`, larger on bigger candles) that flickers and
  sways a little. They feel the scene's air (`airFor()` in `ui/scenes.js`): still indoors and underground, leaning a
  few degrees outdoors, with gusts in rain and harder gusts in storm and snow; eeriness pales them a little. Keep it
  subtle.
- **Their light follows the time of day.** They light what's round them: the frame, its rope and gilding and the
  stone just below near each group (`candle_light()` in `slate2.py`, lit from the panel's own height maps, so the
  relief catches it and casts its shadows), and the wall above them (`backdrop.js`, the stone lit from below). Barely
  by day, more at dawn and dusk, most at night, indoors and underground (`sceneFor()` in `ui/scenes.js`, `candle`);
  at night the panel far from them falls a little darker, so they become its main light. The light is steady (only
  the flames flicker), fades over a few seconds when the scene changes, and is shown at rest too, since the candles
  always burn. Near a flame it rolls off softly instead of burning out: a hard pale band along the frame's top
  beside the candles was the first try.
- **They move in steps, like old sprite fire.** 15 poses a second, all flames on the same beat (`flame_keyframes()`
  writes them into `layout.css`). Smooth CSS animation made the browser work at every screen refresh even at rest; in
  steps it works only when a pose changes, which cut the candles' cost at rest to about a fifth.
- **Cheap.** Only `transform` and `opacity` move (the compositor runs them without repainting), there are six flames,
  and no script drives them per frame. The wax is drawn once into the panel's shaded picture (`shadePanel()` in
  `index.html`), so it casts its shadow with the panel without a filter redone every frame.

## Sound of the panel
- **Light clicks, like a clicky button.** Keys, variant arrows, the bolt and the seal are small clicks: a soft snap
  and a few milliseconds of noisy body in the upper mids (about 0.7–4.5 kHz), then a smaller catch just after. Nothing
  rings long enough to have a pitch (tuned ringing sounded like a wood chime or bamboo), there's barely any low end
  (heavy clicks were too heavy), nothing above 7 kHz, and peaks are capped at -9 dB, no higher than a socket (harsh).
  All three were rejected by ear on 2026-12-09. The bolt is the fullest of them (a catch, then a click as it seats,
  slightly lower going in); arrows the smallest; the seal a crisp click with a latch after it.
- **The brass sockets ring, the dials tick, but they belong with the clicks.** Sockets click into a detent with a
  short ring and dials ratchet one tick per notch (higher as the value rises). Mathijs liked both, then found them too
  far from the light clicks, so on 2026-12-09 they were moved toward them: both lost everything above 8 kHz and the
  room's early echoes. The sockets then went further ("clickier, less echoey"): the click home is one of the panel's
  clicks with only a brief brass glint, the catch sits 12–16 ms before it (further apart, two hits read as an echo),
  and the room is almost dry. The dial ticks were approved as they are.
- **Only a change makes a sound.** Choosing what's already chosen, or a choice that isn't available, is silent; so is
  taking hold of the bolt. Only the bolt landing at the other end sounds.
- **Synthesised, not sourced.** `tools/ui-sounds/render.py` makes every sound from struck modes, noise and one small
  stone room, in several variants; `ui/sfx.js` plays a different variant each time with a hair of pitch and level
  variation. Tune a sound in the renderer, or its level with the trim in `SOUNDS` in `ui/sfx.js`.
- **On press, not on release,** like a real control; on the keyboard when activated (read before the action, so
  a keyboard press is judged the same way).
- **Silent while the soundscape plays.** The DM adjusting a running scene shouldn't click over it, so every panel
  sound is muted while it plays and comes back on pause (decided 2026-12-09), Pause itself included. Only Play
  clicks, since it's pressed while all is still quiet.
- **They follow the volume knob.**

## Browser icon
The icon in the browser tab is the panel's garnet in its gold collet, chosen on 2026-12-15 from five drafts (they're on
the lab page `lab/favicon/`). `tools/ui-lab/favicon.py` renders it with the same materials and light as the panel and
writes `favicon.ico` (16, 32 and 48 px, in the project root) and `ui/img/apple-touch-icon.png` (180 px, for phone and
tablet home screens).
- **Judge it at 16 px,** in a tab, on a dark and a light tab bar, not by the big render. Detail that only shows large
  (the beads on the collet) must not muddy it small.
- **A deep garnet, not a red button.** Bright, flat red looked like a record button; the stone stays dark at its rim
  and glows only a little from inside.
- **It keeps an edge on a light tab bar** through a small drop shadow, like every other separate piece.
- **The home-screen icon is opaque:** the garnet set in a round seat in the panel's slate, because phones fill
  transparency with black.

## Changing the look
1. Edit `tools/ui-lab/slate2.py`. For a new control, add its rectangle to `L`, a render function and an entry in `PIECES`.
2. Render: `python -I tools/ui-lab/slate2.py [piece ...]` writes `ui/img/` and `ui/layout.css`. The panel takes about
   30 seconds.
3. Look at it at real size, not just as a crop: `node tools/screenshot.mjs x --no-play --size 1000x700 --dpr 2`.
   Check that every word reads at 100 % zoom.
4. After a bigger visible change, save a screenshot for the project's history (`node tools/screenshot.mjs <name>`).

Style experiments go in `lab/` (http://localhost:8780/lab/), not in the real interface.
