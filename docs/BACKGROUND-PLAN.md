# Plan: a background that reacts to the scene

Status: built on 2026-12-09 (steps 1–6). Step 7 was tried and dropped on 2026-12-09: one wall for every location. Read `STYLE.md` first: everything here has to follow it.

What turned out different from the plan:
- **Revised on 2026-12-09: the original wall, with subtle effects.** The first build drew a new wall and lit it with
  strong, coloured light per setting. That changed the look too much, so the wall is the original one again (the first
  `backdrop()`, same seeds, now written as maps) and the live default (day, clear, outdoors) matches the static
  `backdrop.jpg` to within a level or two out of 255. Every setting only nudges it: time and weather tint the wall by
  at most about 20 %, wet stone is up to 10 % darker, frost is a faint lightening of the stones' top edges, fog is a thin
  warm haze, threat a faint red from below, eeriness drains a little colour, lightning is a short soft glint. The
  window patch indoors stands nearly straight (a lean of 0.1) and is faint.
- A little moss in the lower joints and a few stems of ivy at the edges (`WALL_IVY`, drawn by the same `ivy()` as the
  panel's, dimmer and without autumn leaves). They are baked into the maps, so they're lit like the stone but don't
  react to the settings.
- The torch glow from the upper left and the vignette are the static wall's own, in the shader: the light pools on the
  left and falls off toward the edges, as it always did.
- The lab page shows a still copy of the panel, not the real controls. The real page is checked with
  `tools/screenshot.mjs --setup "engine.set({...})"`.

## The idea
**The same wall, different light.** The dressed stone wall behind the panel stays. Only its light and atmosphere change
with the settings:
- **Time** sets the colour and strength of the light.
- **Weather** adds one thin layer: wet stone, fog, frost or lightning.
- **Threat** brings a slow red glow in from the edges.
- **Eeriness** cools and drains the colour, and lets pale wisps drift.

Changes fade over a few seconds, like the audio, so the room seems to react rather than switch.

It doesn't steal the show because the wall stays dark, blurred and behind the vignette. Only its *light* moves, and
slowly. The panel stays the brightest and sharpest thing on the screen.

## Rules so it fits the style
These come on top of `STYLE.md`:
1. **Same material model as the panel.** The wall is still rendered by `tools/ui-lab/slate2.py` from a height map. The
   browser only relights it, with the same shading as `material.py`: diffuse, a little specular, ambient occlusion. It
   must look like the same world as the panel, never like a CSS gradient.
2. **The light stays in the top-left quadrant.** The panel's shadows are baked in for a top-left light. If the wall were
   lit from the right at dusk, the two would contradict each other. Time changes the light's colour, strength and
   height, and only shifts its direction a little within the top left. A torch or hearth may add a second, warm light
   from the lower left.
3. **Texture, not colour fields.** Every effect is a texture on the stone: rain runs along the mortar lines, frost
   settles on the top edges of stones, fog is noise and not a flat haze. The grain layer stays on top of everything.
4. **The panel wins.** These are hard limits, checked on screenshots:
   - the average brightness of the background around the panel is at most about a third of the panel's;
   - saturation is low everywhere except the threat glow, and that stays deep, dark red, never bright;
   - the vignette and the blur stay.
5. **Slow.** Light changes fade over 3–6 s. Lasting motion is slower than one cycle per 5 s (fog drift, threat pulse).
   The exceptions are torch flicker, which is subtle, and lightning, which is a short flash and never more than one a
   second.
6. **Reduced motion.** With `prefers-reduced-motion`, the light still follows the settings but nothing moves: no drift,
   no flicker, no particles. Lightning becomes a slow, gentle brightening.

## How it works
### Offline (Python)
`wall()` in `tools/ui-lab/slate2.py` (it replaced `backdrop()`, and draws the same wall) writes maps instead of one
lit picture:

| File | Contents |
|---|---|
| `ui/img/wall-albedo.jpg` | stone colour without light |
| `ui/img/wall-normal.jpg` | RG: the normal from the height field. B: the height (1.0 = `WALL_HMAX` = 24 texels), for cast shadows |
| `ui/img/wall-masks.jpg` | R: the joints, where rain runs. G: the stones' top edges, where frost settles. B: ambient occlusion |
| `ui/img/backdrop.jpg` | the wall lit as it always was (byte-identical to the original), as a fallback without WebGL |

The maps are JPEG without chroma subsampling (1.5 MB together): the wall is shown blurred, so it doesn't show.

Size: 1600 × 1000, as now. It's shown blurred, so it doesn't need to be bigger.

### In the browser
- **`ui/backdrop.js`:** a small WebGL module, one full-screen quad and one fragment shader, with no library. It is
  drawn at half resolution, so the blur comes free and the GPU load stays small.
  - `init(canvas)` loads the maps.
  - `setScene(settings, playing)` sets the target light from the mood table below.
  - Every frame, the current light eases toward the target, which gives the fades.
  - `flash(strength)` is for lightning.
  - The vignette is drawn in the shader too, so `body::before` is only the fallback.
- **`ui/scenes.js`:** the mood table, as plain data so it's easy to tune. Each time, weather, inside/underground state
  and the threat and eeriness levels map to light colour, strength, height, ambient light, wetness, fog, frost and so on.
- **`index.html`:** a `<canvas id="backdrop">` behind `.stage`. The `render()` function that exists now calls
  `backdrop.setScene(...)`.
- **`app/js/engine.js`:** a small addition, an `onShot` callback that reports each one-shot as it plays (id and
  distance). Lightning uses it: on `thunder-close` and `thunder-far`, the background flashes. A close strike is bright
  and immediate. A far one is dim, comes before the sound, and with an optional delay that grows with distance, like
  real thunder.
- **Frame rate:** at most 30 fps. It stops when the tab is hidden, and stops completely when nothing moves (stopped,
  or reduced motion, with the fade finished).
- **Fallback:** without WebGL, the static `backdrop.jpg` stays, as now.

### When it's stopped
The light still follows the settings, so you can see the mood you're setting up. But nothing moves until you press
Play: the world is still. Pressing Play starts the drift and flicker. This ties the background to the sound.

## The mood table (the first plan; the built values are subtler, see `ui/scenes.js`)
| Setting | Light |
|---|---|
| Dawn | cool rose-grey, low and soft, a little haze |
| Day | neutral warm white, higher. The reference look, close to the current wall |
| Dusk | deep orange, low, long shadows in the mortar |
| Night | dim blue-grey moonlight, plus a faint warm torch from the lower left |
| Underground (no time) | only the torch: warm, low, a slow, subtle flicker |
| Inside (shelter, tavern) | the time's light dims, as if through a window, and the warm torch or hearth light grows |
| Clear | nothing extra |
| Fog | blacks lifted a little, colour drained, slow noise drifting through, gathered in the crevices |
| Rain | darker, wet stone with more gloss. Thin glints run down the rain-path mask |
| Storm | rain, plus lightning flashes from the thunder sounds. Cold white, short, from the top left |
| Snow | colder light, frost on the stones' top edges, a few slow flakes in front of the wall (very sparse) |
| Threat 0→1 | a deep red glow rises from the bottom and edges, with a slow pulse (about 6 s) that is stronger at high threat |
| Eeriness 0→1 | colour drains and turns cold violet-green. Pale wisps drift in the dark areas. At high eeriness the torch burns greener |

## Steps
1. **Lab prototype** (`lab/backdrop/`): the maps, the shader and time only, with a small debug bar to switch times.
   Put it side by side with the current static wall.
   **Check:** does it look like the same world as the panel? If it looks like an effect, stop and adjust before going on.
2. **Inside, underground and the torch.**
3. **Weather:** fog, rain and wet stone, snow and frost, then storm with the `onShot` hook for lightning.
4. **Threat and eeriness.**
5. **Into the real interface:** the canvas at `/`, the fallback, reduced motion, the frame-rate cap and pausing.
   Add a "Background" section to `STYLE.md` with the rules above.
6. **Check it:**
   - Make a contact sheet: screenshots of about 20 setting combinations, using `tools/screenshot.mjs --setup
     "engine.set({...})"`, put together on one image.
   - For each one, check the "panel wins" limits, and do a squint test: with eyes half-closed, the panel stands out
     first.
   - Check CPU and GPU use while playing.
   - Save a history screenshot.
7. **Dropped:** a few wall surfaces per location group, lit the same way (dressed stone, fieldstone, rock, sandstone,
   timber). It was built and then reverted on 2026-12-09: the background stays the one dressed-stone wall everywhere,
   and only its light follows the settings.

## Decisions (were open questions)
- **Surface:** the dressed stone wall. The table could still get the same treatment later: only the maps would change.
- **Thunder:** the flash comes first; the sound follows after 3 s × its distance (0.3–1.5 s close, 2–3 s far).
- **Snow:** a few slow, sparse flakes in front of the wall, plus frost on the ledges. Drop the flakes in
  `flakes()` if they turn out to be too much.
