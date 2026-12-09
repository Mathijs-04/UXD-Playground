# Listening sheet: the music test

The music test from `MUSIC-TEST-PLAN.md` is built. Everything in it is synthesised by `tools/music/render.py`. Claude
measured what can be measured (below), but couldn't listen: whether it sounds good is your call. These scenes are
meant to answer the plan's four questions.

## Setting up
1. `python -I tools/serve.py`, then open http://localhost:8780/admin/ in Chrome and press **Play**.
2. Under **Music**, tick **Music**. It fades in over 4 seconds; the first time it loads about 7 MB.
3. **Level** starts at 32 (−10 dB under the bed fader). Move it if the music is lost or too present, and note where
   it ends up: that's a useful answer in itself.
4. **Solo music** mutes the ambience for 30 seconds, to hear the music on its own. Press it again to come back sooner.
5. Phrases show up in the Log in violet ("music: calm-phrase-4"), so you can tell which one you heard.
   To hear a pool straight away, type `engine.playPhrase('calm')` in the console (or `'tense'`, `'eerie'`).

## Scenes to try

**1. Forest, day, calm** (Threat 0, Eeriness 0). A few minutes with music on, then a few with it off.
- Is it nicer with music, or just busier?
- Do the harp and lute phrases (about 1.5 a minute) pull your attention? Would you notice them while talking?

**2. Tavern** (Taverns & Castles), music on.
- Does the music fight the tavern's own noise, or sit under it?

**3. Dungeon** (Underground & Dungeons). Move Threat slowly from 0 to 1 over about a minute.
- Does the tension build? The low strings come in from 25; the calm phrases thin out and stop at 70; the low
  swells and drum hits start above 40.
- Does any change feel like a switch instead of a slope?
- A close monster turns the music down 3 dB until the hush is over. Is that noticeable, or too little?

**4. Graveyard mood**: Eeriness 0.8, at night (any outdoor location).
- Does the eerie layer (thin, slowly beating high tones and glassy shimmers) clash with the `dark-drone` loop?
  **Measured:** `dark-drone`'s fundamental is about 31.5 Hz, roughly a third of a semitone above B. The music is in D
  minor, so the two aren't in tune with each other. That may be fine (it is meant to be unsettling) or it may sound
  wrong. If it sounds wrong, two fixes are possible: turn one down when both play, or retune the drone.
- Do the glass and bell tones (`eerie-bell-1` to `5`) sound like glass and bells, or like a synthesiser?

**5. Long run**: leave it on for 30 minutes while doing something else, with a scene of your choice.
- Does anything start to annoy? There are 8 calm phrases; does one stand out as "that one again"?
- Does the 2-minute calm bed start to feel like a loop? (Its chords change every 16 s.)

**6. Real-sounding?** Listen with Solo music, one mood at a time.
- Which instruments give away that they're synthesised? Most likely first: the low strings (tense) and the soft pad in
  the calm bed. Likely better: harp, lute, bells.
- If it sounds too synthetic, is the idea still worth doing with recorded instruments?

## What's in it
| Mood | Loop | Phrases | Comes in |
|---|---|---|---|
| Calm | `calm-bed`: D–A drone and a soft pad through Dm, B♭maj7, Gm and C over D (128 s) | 8 harp and lute figures, some with a soft bell | Always, a little quieter as the mood darkens; phrases stop above Threat 70 |
| Tense | `tense-layer`: low string swells, a quiet tremolo, two drum moments (63 s) | 3: a low swell, a drum with a swell, a double "heartbeat" | Layer from Threat 25, hits from 40 |
| Eerie | `eerie-layer`: high tones beating slowly in pairs, glassy shimmers (71 s) | 5 glass and bell tones, some bent or detuned | Layer from Eeriness 25, bells from 30 |

The three loops have different lengths, so they never line up the same way twice. At most one phrase plays at a
time, at least 8 s apart, and never the same phrase twice in a row. Night makes the phrases a little sparser.
Location and weather don't change the music.

## What was measured (`tools/music/check.py`)
- **Loudness:** loops at −23 LUFS, phrases at −18 LUFS in their loudest 0.4 s, like the rest of the library.
- **Peaks:** the loudest true peak is −7.8 dB, well under the −1.5 dB limit.
- **Loop points:** no jump in the waveform, and no burst of high frequencies at any loop point.
- **Darkness:** energy above 4 kHz is 27 to 117 dB below the total.
- **Key:** every written note is in D minor, and the renderer refuses anything else. A pitch analysis of the rendered
  files finds only D-minor notes, apart from a few percent of natural overtones. For example, the 3rd harmonic of an E
  is a B, and a real string has it too.
- **Memory:** once decoded, the three loops take about 100 MB and the 16 phrases about 55 MB, on top of the
  ambience. Fine for a test, but worth a look before it ships.

## Where to change things
| To change | Look at |
|---|---|
| The notes of a phrase, the chords of the bed | The data at the top of `tools/music/render.py`, then run it again (`render.py calm-phrase-3` renders one) |
| How loud each layer or pool sits | `trimDb` in `LAYERS` and `POOLS`, `app/js/music.js` |
| When layers come in, how many phrases | `musicLayers` and `phraseRates`, `app/js/music.js` |
| The starting level | `music` in `FADERS`, `app/js/engine.js` |
| How far the music ducks | `DUCK_DB`, `app/js/music.js` |

## Then decide
As in the plan:
1. **It works, and the synthesis is good enough:** design a music control for the panel, add more phrases, polish.
2. **The idea works, but it sounds synthetic:** keep the engine part and replace the material with recorded
   instruments. That needs a shopping list of fragments.
3. **It doesn't add enough:** remove it, and note why in `PROGRESS.md`.
