# Plan: a music test build

Status: planned and built on 2026-12-09, committed, and kept on the admin page only until it's decided whether music
becomes part of the soundscape. Waiting for Mathijs to listen: `MUSIC-TEST-LISTENING.md`.

## Why this exists
We're considering a music option for the soundscape. Before Mathijs spends time sourcing music, this test build should
show whether music adds anything at a D&D table. Claude makes **everything** in it: no downloaded files, and nothing
for Mathijs to find. He only listens and decides.

What the test has to answer:
1. Does a quiet musical layer make the scenes better, or just busier?
2. Does it stay pleasant after an hour, under people talking?
3. Does music that follows Threat and Eeriness feel better than a fixed track would?
4. Does synthesised material sound real enough next to the recorded ambience? If not, is the idea still worth doing
   with recorded instruments?

## Start here (for the session that builds this)
Read these first: `docs/ENGINE-V2.md` (how the engine works), `Audio/README.md` (file format and levels),
`tools/audio/README.md` (the audio scripts). Run the server with `python -I tools/serve.py`; the pages are at
http://localhost:8780/ and http://localhost:8780/admin/.

Ground rules:
- **The main interface (`/`) doesn't change.** The test is controlled from the admin page. A music control on the
  panel is a design question for later, only if the test convinces.
- **Commit only when Mathijs asks.**
- **Claude can't listen.** Measure what can be measured (loudness, peaks, clicks, pitch, spectrum), but say plainly
  that whether it *sounds good* is Mathijs's call. Don't claim it sounds good.
- **Subtle, like everything else in this project.** The music sits under the ambience, never on top of it.

## The approach: render offline, arrange live
This is the same split as the visuals. There, `slate2.py` renders the images offline and the browser only relights
them. Here:
- **A Python renderer** (`tools/music/render.py`) synthesises short musical pieces offline, with numpy and scipy.
  Offline, it can afford what live Web Audio synthesis can't: physical models, dozens of detuned voices, a long
  shared reverb, slow evolution over minutes. It writes Ogg Opus files in the library's format.
- **The engine arranges them live**: beds loop, phrases are scattered at random, and layers fade in and out with
  Threat and Eeriness. That's the machinery the engine already uses for loops and one-shots.

### Musical rules (they make random overlap safe)
- **One key for everything: D minor (natural).** Every piece fits with every other piece at any moment. Beds hold
  a D–A drone; the harmony above it moves only among chords that sit on that drone (Dm, B♭maj7/D, Gm/D, C/D).
- **No beat, no tempo.** Pieces are free-floating (rubato), so nothing has to line up and anything can start any time.
- **No strong melody.** Phrases are 2–6 notes, sparse, with long gaps. Ears follow tunes, and the music must not pull
  attention from the Dungeon Master's voice.
- **One room.** Every piece goes through the same rendered reverb (a dark hall of 4–5 s), so they blend as if played
  in one place.
- **Dark and soft.** Little above 4 kHz, gentle attacks, no sharp transients except the plucks and bells, and those
  softened.

### What Claude can synthesise well, and what's risky
| Sound | How | Risk |
|---|---|---|
| Harp, lute (plucked strings) | Extended Karplus-Strong string model, body resonance filter | Low: plucked-string models sound convincing |
| Bells, glass, chimes | Modal synthesis: inharmonic partials, each with its own decay | Low |
| Drones and pads | Additive or saw ensembles, many detuned voices, slow filter and level drift, filtered noise as "bow" or "breath" | Medium: can sound synthetic if too exposed. Keep it low, filtered and in the reverb, so it's felt more than heard |
| Low strings (swells, tremolo) | Ensemble of bowed-string-like voices: band-limited saw, vibrato, bow noise, body formants | Medium–high: the weakest one. Keep it low and soft |
| Choir ("ooh") | Saw ensemble through vowel formant filters, vibrato | High: try it, and drop it if it sounds cheap |
| Low drum or "heartbeat" | Modal membrane plus noise burst | Low, but free-timed and rare (no pulse) |

Leave out flute, brass and anything with a clear lead melody: they're hard to make convincing.

## What to build

### 1. The material (`tools/music/render.py` → `Audio/music/`)
Three moods, built as layers on top of each other:

| File | What it is | Length |
|---|---|---|
| `calm-bed.ogg` | Always on while music is on. D–A drone with a soft pad slowly moving through the four chords; a seamless loop | about 2 min |
| `calm-phrase-1..8.ogg` | Harp or lute figures of 2–6 notes, some with a soft bell. Ring out into the reverb | 6–15 s each |
| `tense-layer.ogg` | Low strings: slow swells, a quiet tremolo, now and then a low drum hit. Seamless loop | about 1 min |
| `tense-hit-1..3.ogg` | Single low swells or drum hits for rising danger | 4–8 s |
| `eerie-layer.ogg` | Thin high harmonics and glassy shimmer, slowly beating against each other. Seamless loop | about 1 min |
| `eerie-bell-1..5.ogg` | Glass and bell tones, slightly detuned and bent, single or in pairs | 5–12 s |

About 20 files, a few MB in all. Format as in `Audio/README.md`: Ogg Opus, 48 kHz, stereo. Beds and layers at
-23 LUFS like the loops, phrases at -18 LUFS (loudest 0.4 s) like the one-shots. The engine sets the actual levels.

How the renderer works:
- **Notes are written as data** at the top of the script: per phrase, a list of (time, pitch, velocity, instrument),
  readable and easy to tweak by hand. Use a fixed seed, so a render is repeatable.
- **Loops are made seamless by wrapping:** render the loop plus its reverb tail, then add the tail onto the start.
  The end then flows into the start exactly. Encode with `tools/audio/ogg_loop.py`, so there's no click at the loop
  point, and check with `tools/audio/clicks.py`.
- **Phrases include their reverb tail** and end in silence.
- **Reuse `tools/audio/requirements.txt`** (numpy, scipy, pyloudnorm, imageio-ffmpeg), so no new dependencies.
- `python -I tools/music/render.py` renders everything; `render.py calm-phrase-3` renders one file.
- Add a line to `Audio/CREDITS.md`: the music is synthesised by `tools/music/render.py`, no outside sources.

Checks before going on: every file has the right loudness and peaks; loops have no clicks; a pitch analysis finds
no notes outside D minor; nothing is louder than -1.5 dB true peak.

### 2. The rules (`app/js/music.js`, no audio code, tested in Node)
Like `director.js`: pure functions, so they can be tested.
- `musicLayers(settings)` → a gain in dB for each layer:
  - calm bed: always on, a little quieter as Threat or Eeriness rise;
  - tense layer: silent below Threat 0.25, then rising to full at Threat 1;
  - eerie layer: silent below Eeriness 0.25, then rising to full at Eeriness 1.
- `phraseRates(settings)` → phrases per minute per pool:
  - calm phrases about 1.5 per minute at rest, fewer as Threat rises, none above Threat 0.7;
  - tense hits only above Threat 0.4;
  - eerie bells only above Eeriness 0.3;
  - a little sparser at night.
- `pickPhrase(pool, state)` → a phrase from the pool, never the one heard last, preferring ones not heard recently.
  At most one phrase plays at a time, with at least 8 s between phrases.

Location, time and weather don't choose the music in this test. The music is about mood, not place, and it simply
carries on across a change of location. That's a deliberate difference from the ambience.

### 3. The engine (`app/js/engine.js`)
- **A music bus** straight into the master, before the limiter. It skips the Inside filter, the reverb spaces and
  distance, because the music isn't a sound in the scene; its reverb is baked into the files.
- **Off by default.** `engine.set({ music: true })` turns it on; it fades in over 4 s and out over 4 s.
- **Starting level:** −10 dB under the bed fader, so it sits clearly beneath the ambience. A `music` fader joins
  `FADERS`.
- **Layer changes glide** (a time constant of about 3 s), like the loops, so turning Threat up builds tension slowly
  instead of switching.
- **Ducking:** while the hush is on (a monster is close) or thunder plays, the music drops a further 3 dB, so the
  scene's own sounds come through.
- **Loading:** music files load only when music is first turned on, so the normal page loads nothing extra.
- **Log** each phrase in the admin Log panel ("music: calm-phrase-4").

### 4. The admin page (`/admin/`)
In the Settings column, a small Music section: an on/off switch and a level fader. Also a **Solo music** button that
mutes the ambience for a moment, to hear the music on its own. Follow the admin page's existing style. Save a history
screenshot after (`node tools/screenshot.mjs music-admin`).

### 5. Tests (`tests/music.test.js`)
- Every music file named in `music.js` exists.
- Music off means every layer is silent.
- The tense layer only gets louder as Threat rises; the eerie layer likewise with Eeriness.
- No calm phrases above Threat 0.7.
- `pickPhrase` never repeats the last phrase.
- `npm test` passes, the old tests included.

### 6. A listening sheet for Mathijs
At the end of the build, write `docs/MUSIC-TEST-LISTENING.md`: a short list of scenes to try on the admin page, each
with what to listen for. For example:
- **Forest, day, calm:** with music on and off. Is it nicer, or busier?
- **Tavern:** with music on. Does it fight the tavern's own noise?
- **Dungeon:** turn Threat slowly from 0 to 1. Does the tension build? Does any change feel like a switch?
- **Graveyard mood:** Eeriness 0.8. Does the eerie layer clash with the `dark-drone` loop?
- **Long run:** leave it on for 30 minutes while doing something else. Does anything start to annoy?
- **Real-sounding?** Which instruments give away that they're synthesised?

## What's not in this test
- A music control on the main panel.
- Sourcing recorded instruments or full tracks.
- Music per location or per time of day.
- More than three moods.
- Firefox and Safari checks (the engine is only tested in Chrome anyway).

## Known risks
- **It may sound synthetic.** This is the main thing the test checks. Pads and low strings are the most likely to
  give it away, which is why they stay low, filtered and in the reverb.
- **Clashing with the ambience.** `dark-drone` and some loops have pitched content. If the eerie music clashes with
  `dark-drone`, try lowering one under the other when both play, or tune the music to the drone's pitch.
- **Memory.** Decoded audio is about 23 MB per minute of stereo. Loading the music adds about 100 MB on top of the
  ambience. Fine for a test; worth a check before shipping.
- **Tiring after a while.** Eight calm phrases might repeat noticeably over an hour. That's what the long-run listen
  is for. If it does, render more phrases rather than making them longer.

## After the test
Mathijs listens with the listening sheet, then picks one of these:
1. **It works, and the synthesis is good enough:** design a music control for the panel (in the style of
   `STYLE.md`), then add more phrases and polish.
2. **The idea works, but it sounds synthetic:** keep the engine part and replace the material with recorded
   instruments. That needs a shopping list of fragments (key, length, instruments) for Mathijs to source.
3. **It doesn't add enough:** remove it, and note why in `PROGRESS.md`.
