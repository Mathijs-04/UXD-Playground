"""The browser-tab icon (favicon) for Soundscape V2, made with the panel's own materials and light.

The icon is the garnet from the panel's corners in its gold collet (candidate C, chosen 2026-12-15). It is drawn on a
32-unit grid (one unit is one pixel of a 32 px icon) at 8 render pixels per unit, then scaled down to the sizes a
browser uses.
    python -I tools/ui-lab/favicon.py                  the real icon: favicon.ico (16, 32, 48) in the project root,
                                                       ui/img/apple-touch-icon.png (180, set in slate, for home screens)
                                                       and lab/favicon/final-*.png
    python -I tools/ui-lab/favicon.py drafts           the five drafts it was chosen from (lab/favicon/)
"""
import sys, os
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import slate2 as sl
from material import *  # noqa: F401,F403
from slate2 import engrave, gem, tri_mask, drop_shadow, LEAF, UNDER_LEAF, LETTER_TARNISH, LABEL_FONT

R = 8                                   # render pixels per unit
sl.S = R                                # the panel's helpers size their blurs and wear by this
U = 32
N = U * R
C = N / 2
ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
OUT = os.path.join(ROOT, 'lab', 'favicon')
os.makedirs(OUT, exist_ok=True)
SIZES = (256, 64, 32, 16)


def u(v):
    return v * R


def centred(m, cx=C, cy=C):
    """Move a mask so its bounding box is centred on (cx, cy): font metrics don't centre a lone letter."""
    ys, xs = np.nonzero(m > 0.5)
    return np.clip(ndi.shift(m, (cy - (ys.min() + ys.max()) / 2, cx - (xs.min() + xs.max()) / 2), order=1), 0, 1)


def letter_s(size=27.0):
    return centred(text_mask(N, N, 'S', LABEL_FONT, u(size), C, C))


def stone(P, seed, tone=(0.27, 0.29, 0.315)):
    """The panel's blue-grey slate, evened out (like the keys) so the small icon doesn't look stained."""
    sh, sa = slate(N, N, seed, amp=0.45 * R / 2, crack_density=0.0, scale=R / 2)
    P.A = sa / sa.reshape(-1, 3).mean(0) * np.array(tone, F32)
    return sh


def roundel(P, seed, rim=GOLD, r0=15.6, r1=12.4):
    """A round slate face in a domed metal rim; returns the face mask."""
    rr = np.hypot(P.x - C, P.y - C)
    P.alpha = cover(rr - u(r0))
    sh = stone(P, seed)
    face = cover(rr - u(r1))
    rim_m = P.alpha * (1 - face)
    ur = np.clip((u(r0) - rr) / u(r0 - r1), 0, 1)
    P.H = sh * face + profile(ur, [(0, 0), (0.25, 2.2), (0.55, 2.8), (0.85, 2.0), (1, 0.6)]) * R * rim_m
    P.A *= (1 - 0.35 * np.exp(-((rr - u(r1)) / u(0.8)) ** 2))[..., None]     # the face darkens into the rim
    P.paint_metal(rim_m, rim, seed + 1, 0.3)
    return face


def tile(P, seed, frame=GOLD, inset=1.0, band=2.6, chamfer=4.5):
    """A chamfered slate tile like a location key, in a metal frame; returns the face mask."""
    d = sd_box(P.x, P.y, u(inset), u(inset), u(U - inset), u(U - inset), r=u(0.8), chamfer=u(chamfer))
    P.alpha = cover(d)
    sh = stone(P, seed)
    face = cover(d + u(band))
    fr = P.alpha * (1 - face)
    uf = np.clip(-d / u(band), 0, 1)
    P.H = sh * face + profile(uf, [(0, 0), (0.3, 2.0), (0.6, 2.4), (0.9, 1.4), (1, 0.6)]) * R * fr
    P.A *= (1 - 0.35 * np.exp(-((d + u(band)) / u(0.8)) ** 2))[..., None]
    P.paint_metal(fr, frame, seed + 1, 0.3)
    return face


def gild(P, m, seed, depth=0.6):
    """Gold leaf in a cut, as the panel's labels are, but with no worn spots: at 16 px they'd only be blots."""
    engrave(P, m, u(depth), seed, infill=LEAF, wear=-0.2, grime=0.0, edge=0.95, level=0.85, glow=0.9,
            base=UNDER_LEAF, tarnish=LETTER_TARNISH)


def light(P):
    return P.render(blur=R * 0.25, shadow_len=int(u(2.5)), shadow_soft=u(0.5), ao_radius=u(1.0), ao_strength=0.06,
                    exposure=1.12)


# ------------------------------------------------------------------ the candidates
def gilt_s():
    P = Plate(N, N)
    roundel(P, 600)
    gild(P, letter_s(26), 610)
    return light(P)


def key_s():
    P = Plate(N, N)
    tile(P, 620)
    gild(P, letter_s(27), 630)
    return light(P)


def garnet():
    P = Plate(N, N)
    rr = np.hypot(P.x - C, P.y - C)
    P.alpha = cover(rr - u(15.6))
    gem(P, C, C, u(15.6), (0.58, 0.04, 0.06), GOLD, 640)
    # a faint light inside the stone, a good deal less than the panel's lit garnets: deep red, not a bright button
    rg = u(15.6) * 0.6
    tg = np.clip(1 - rr ** 2 / rg ** 2, 0, 1)
    P.emit += (cover(rr - rg) * 0.3)[..., None] * (np.array([0.40, 0.03, 0.02], F32) + (tg ** 2)[..., None] * np.array([0.5, 0.12, 0.05], F32))
    grv = np.exp(-((rr - u(13.2)) / u(0.5)) ** 2)                      # a cut ring in the collet
    P.H -= grv * u(0.8)
    return light(P)


def seal():
    P = Plate(N, N)
    rr = np.hypot(P.x - C, P.y - C)
    P.alpha = cover(rr - u(15.6))
    dish = cover(rr - u(11.2))
    bez = P.alpha * (1 - dish)
    ub = np.clip((u(15.6) - rr) / u(4.4), 0, 1)
    P.H = profile(ub, [(0, 0), (0.2, 2.4), (0.5, 3.2), (0.8, 2.6), (1, 1.2)]) * R * bez
    P.paint_metal(bez, GOLD, 651, 0.3)
    P.H += profile(np.clip((u(11.2) - rr) / u(11.2), 0, 1), [(0, 1.0), (0.4, 0.3), (1, 0)]) * R * dish
    P.paint_metal(dish, ((0.012, 0.015, 0.022), (0.16, 0.19, 0.25)), 652, 0.4)     # the seal's dark enamel
    g = tri_mask(N, N, [(C - u(4.0), C - u(6.8)), (C - u(4.0), C + u(6.8)), (C + u(7.4), C)], R * 0.5)
    gm = np.clip(g * 1.4, 0, 1)
    P.H = P.H * (1 - gm) + (u(0.4) + ndi.gaussian_filter(gm, R * 0.9) * u(2.4)) * gm
    P.paint_metal(gm, LEAF, 653, LETTER_TARNISH)
    P.emit += (ndi.gaussian_filter(gm, R * 0.15) * 0.8)[..., None] * np.array(LEAF[0], F32)
    return light(P)


def bell():
    """A bell: an old thing that makes sound. (Sound waves read as a Wi-Fi sign.)"""
    P = Plate(N, N)
    tile(P, 660)
    x, y = P.x, P.y
    ax = np.abs(x - C)
    crown = np.hypot((x - C) / u(4.4), (y - u(11.4)) / u(3.6)) - 1          # the rounded shoulder
    t = np.clip((y - u(11.4)) / u(9.8), 0, 1)
    hw = u(4.4) + u(5.0) * t ** 1.8                                         # the body flares toward the lip
    body = np.maximum(ax - hw, np.maximum(u(11.4) - y, y - u(21.6)))
    lip = sd_box(x, y, C - u(10.2), u(20.8), C + u(10.2), u(23.2), r=u(1.0))
    m = np.maximum(cover(crown * u(3.6)), np.maximum(cover(body), cover(lip)))
    m = np.maximum(m, cover(np.abs(sd_circle(x, y, C, u(6.4), u(1.6))) - u(0.65)))   # the loop it hangs by
    m = np.maximum(m, cover(sd_circle(x, y, C, u(25.6), u(1.9))))                    # the clapper
    gild(P, m, 670)
    return light(P)


CANDIDATES = {'gilt-s': (gilt_s, 'Gilt S', 'A gold-rimmed slate roundel with a gold-leaf S, like a medallion.'),
              'key-s': (key_s, 'Key S', 'A chamfered slate tile in a gold frame, like a location key, with a gold-leaf S.'),
              'garnet': (garnet, 'Garnet', 'The garnet from the panel\'s corners in its gold collet, with a faint glow inside.'),
              'seal': (seal, 'Seal', 'The Play seal: a gold bezel around dark enamel with a gold triangle.'),
              'bell': (bell, 'Bell', 'A key tile with a gilded bell cut into the slate.')}


def write(name, col, a):
    rgb = to_srgb8(col)
    big = Image.fromarray(np.dstack([rgb, (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)]), 'RGBA')
    for size in SIZES:
        im = big if size == N else big.resize((size, size), Image.LANCZOS)
        if size <= 32:                  # scaling down softens it; win a little edge back on the colour only
            r, g, b, al = im.split()
            rgb_ = Image.merge('RGB', (r, g, b)).filter(ImageFilter.UnsharpMask(radius=0.6, percent=70, threshold=0))
            im = Image.merge('RGBA', (*rgb_.split(), al))
        im.save(os.path.join(OUT, f'{name}-{size}.png'), optimize=True)


def sheet():
    """All candidates side by side, for the lab index."""
    names = list(CANDIDATES)
    out = Image.new('RGBA', (len(names) * 150 + 30, 180), (21, 17, 13, 255))
    for i, n in enumerate(names):
        im = Image.open(os.path.join(OUT, f'{n}-256.png')).resize((120, 120), Image.LANCZOS)
        out.alpha_composite(im, (30 + i * 150, 30))
    out.convert('RGB').save(os.path.join(OUT, 'sheet.png'), optimize=True)


# ------------------------------------------------------------------ the real icon
GARNET = (0.46, 0.025, 0.045)           # deeper than the drafts': a jewel, not a red button


def icon(field=False):
    """The garnet in its gold collet. field: set into a square of the panel's slate (an opaque home-screen icon),
    otherwise on its own with a small drop shadow, so it keeps an edge on a light tab bar too."""
    P = Plate(N, N)
    x, y = P.x, P.y
    rr = np.hypot(x - C, y - C)
    ang = np.arctan2(y - C, x - C)
    k = 0.72 if field else 1.0
    r0, rb, rl, rs = (u(v * k) for v in (14.6, 12.9, 10.9, 9.3))      # outer edge, bead band, lip, stone

    if field:
        P.alpha[:] = 1
        sh = stone(P, 690, tone=(0.24, 0.26, 0.285))
        seat = cover(rr - r0 - u(1.4))                                  # a round seat cut into the slate
        P.H = sh * (1 - seat) - u(1.2) * smooth((r0 + u(1.4) - rr) / u(1.0))
        P.A *= (1 - 0.45 * seat)[..., None]
    else:
        P.alpha = cover(rr - r0)

    # the collet: an outer bevel, a band of small beads, a groove, then a lip that rises to grip the stone
    cm = cover(rr - r0) * (1 - cover(rr - rs))
    uc = np.clip((r0 - rr) / (r0 - rs), 0, 1)
    h = profile(uc, [(0, 0), (0.1, 1.6), (0.24, 2.3), (0.42, 2.2), (0.5, 2.0), (0.58, 2.2), (0.78, 2.9), (0.92, 3.3), (1, 2.6)]) * R * k
    bead_d = np.hypot((np.mod(ang * 28 / (2 * np.pi), 1) - 0.5) * 2 * np.pi * rb / 28, rr - rb)   # distance to the nearest bead
    beads = np.sqrt(np.clip(1 - (bead_d / u(0.62 * k)) ** 2, 0, 1)) * u(0.55 * k)
    wear = fbm(N, N, [R * 0.6, R * 2], [0.2, 0.25], 691) * R * 0.2
    P.H = P.H * (1 - cm) + (u(1.0) + h + beads + wear) * cm
    P.paint_metal(cm, GOLD, 692, 0.15)

    # the stone: a high cabochon, dark at its rim, lit from inside toward the lower right
    sm = cover(rr - rs)
    ts = np.clip(1 - rr ** 2 / rs ** 2, 0, 1)
    P.H = P.H * (1 - sm) + (u(1.6 * k) + np.sqrt(ts) * rs * 0.62) * sm
    P.paint_gem(sm, GARNET)
    off = np.hypot(x - C - rs * 0.22, y - C - rs * 0.26)                # the glow sits low and right, away from the light
    heart = np.clip(1 - (off / (rs * 0.85)) ** 2, 0, 1) ** 1.6
    P.emit += (sm * 0.32)[..., None] * (np.array([0.30, 0.02, 0.02], F32) + heart[..., None] * np.array([0.55, 0.10, 0.04], F32))

    col, a = P.render(blur=R * 0.2, shadow_len=int(u(2.5)), shadow_soft=u(0.5), ao_radius=u(1.0), ao_strength=0.07,
                      exposure=1.1, falloff=0.25 if field else 0.0)
    if not field:
        col, a = drop_shadow(col, a, u(0.5), u(0.7), u(0.7), 0.6)
    return col, a


def to_image(col, a):
    rgb = to_srgb8(col)
    return Image.fromarray(np.dstack([rgb, (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)]), 'RGBA')


def small(big, size):
    """Scale down, then win a little edge back on the colour only (scaling down softens it)."""
    im = big.resize((size, size), Image.LANCZOS)
    if size <= 48:
        r, g, b, al = im.split()
        rgb = Image.merge('RGB', (r, g, b)).filter(ImageFilter.UnsharpMask(radius=0.6, percent=70, threshold=0))
        im = Image.merge('RGBA', (*rgb.split(), al))
    return im


def final():
    big = to_image(*icon())
    ico = {s_: small(big, s_) for s_ in (16, 32, 48)}
    ico[48].save(os.path.join(ROOT, 'favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)], append_images=[ico[16], ico[32]])
    for s_ in (256, 64, 32, 16):
        (big if s_ == N else small(big, s_)).save(os.path.join(OUT, f'final-{s_}.png'), optimize=True)
    touch = to_image(*icon(field=True)).convert('RGB').resize((180, 180), Image.LANCZOS)
    touch.save(os.path.join(ROOT, 'ui', 'img', 'apple-touch-icon.png'), optimize=True)
    touch.save(os.path.join(OUT, 'final-touch-180.png'), optimize=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['drafts'] or set(sys.argv[1:]) & set(CANDIDATES):
        for name in [n for n in sys.argv[1:] if n in CANDIDATES] or CANDIDATES:
            write(name, *CANDIDATES[name][0]())
            print('rendered', name, flush=True)
        sheet()
    else:
        final()
        print('rendered favicon.ico, ui/img/apple-touch-icon.png', flush=True)
