"""Writes the grain's jitter keyframes into ui/grain.css (between the BEGIN/END frames markers).

The grain is one noise tile repeated across the screen; each frame the layer moves. Because the tile repeats, only
the move *within a tile* shows. Random moves showed up as the grain sliding in random directions, so every move
here is exactly half a tile, across, down or both: half a tile back or forward look the same, so the eye finds no
direction and sees only fresh grain. That leaves four positions; each frame goes to a different one.

    python -I tools/grain/frames.py      (after changing TILE in ui/grain.css's background-size, run again)
"""
import pathlib, random, re

CSS = pathlib.Path(__file__).resolve().parents[2] / 'ui' / 'grain.css'
FRAMES = 48
s = CSS.read_text(encoding='utf8')
tile = int(re.search(r'background-size: (\d+)px', s).group(1))
half = tile // 2
assert tile % 8 == 0, 'keep the tile a multiple of 8 px, so half a tile is whole pixels at 1x, 1.25x, 1.5x and 2x'

rng = random.Random(7)
while True:
    pos = [(0, 0)]
    for _ in range(FRAMES - 1):
        pos.append(rng.choice([p for p in [(0, 0), (1, 0), (0, 1), (1, 1)] if p != pos[-1]]))
    if pos[-1] != pos[0] and len(set(pos)) == 4:          # the loop back to the start must move too
        break
lines = []
for i in range(0, FRAMES, 4):
    lines.append('  ' + ' '.join(f'{100 * j / FRAMES:.4g}% {{ transform: translate({-x * half}px, {-y * half}px) }}'
                                 for j, (x, y) in enumerate(pos[i:i + 4], i)))
block = '@keyframes grain-jitter {\n' + '\n'.join(lines) + '\n}'
s, n = re.subn(r'/\* BEGIN frames.*?END frames \*/', '/* BEGIN frames (tools/grain/frames.py) */\n' + block + '\n/* END frames */', s, flags=re.S)
assert n == 1
CSS.write_text(s, encoding='utf8')
print(f'{FRAMES} frames, half a tile = {half} px')
