# Audio processing scripts

How `Audio/` was made from `Audio-originals/` on 2026-12-04. They read only from the originals and write to a separate
output folder, never into `Audio/` itself.

| Script | What it does |
|---|---|
| `build.py` | Loops: trims, crossfades the end into the start, levels to -23 LUFS, encodes with `ogg_loop.py` |
| `ogg_loop.py` | Encodes a loop to Ogg Opus with padding marked as skip, so there is no click at the loop point |
| `build_shots.py` | One-shots: removes DC offset, trims silence, adds short fades, levels to -18 LUFS (loudest 0.4 s) |
| `verify.py`, `verify_shots.py` | Check length, loudness, peaks and ends of the results |
| `clicks.py` | Measures high-frequency energy at each loop point, to catch clicks |
| `measure_loops.py`, `measure_shots.py` | Read-only measurements of a folder of sounds |

The file lists (old name to new name) are at the top of `build.py` and `build_shots.py`. To add new sounds, add
them there.

The same environment runs the two synthesisers, `tools/music/render.py` and `tools/ui-sounds/render.py`.

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python build.py <Audio-originals folder> <output folder>
.venv/Scripts/python build_shots.py <Audio-originals folder> <output folder>
```
