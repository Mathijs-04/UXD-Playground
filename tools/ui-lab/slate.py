"""Variant A, "Slate & Gilt": carved blue-grey slate in a bronze frame, gilt plates, glass gauges.

Writes the pre-rendered pieces to lab/slate/img/ and their positions to lab/slate/layout.css.
Run from the project root: python -I tools/ui-lab/slate.py [piece ...]
"""
import sys, os
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from material import *  # noqa: F401,F403

S = 2                                   # pixels per CSS pixel
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'lab', 'slate', 'img')
os.makedirs(OUT, exist_ok=True)

W, H_ = 600, 440                        # panel size in CSS px
BAND = 20                               # frame width
LAYOUT = {                              # CSS px, shared with the page
    'title': (176, 4, 424, 44),
    'tray': (30, 90, 570, 138),
    'threat': (40, 180, 560, 196),
    'eerie': (40, 236, 560, 252),
    'textwell': (30, 282, 396, 414),
    'socket': (492, 348, 60),          # cx, cy, r
    'dividers': [76, 268],
}
BTN = (124, 34)
MED = 120


def s(v):
    return v * S


def recess(P, d, depth, wall, floor_dark=0.55, smooth_floor=0.0):
    k = smooth(-d / wall)
    P.H += -depth * k
    if smooth_floor:
        P.H = P.H * (1 - smooth_floor * k) + ndi.gaussian_filter(P.H, 6) * smooth_floor * k
    P.A *= (1 - (1 - floor_dark) * k)[..., None]
    # a thin machined lip around the edge
    P.H += 0.9 * S * np.exp(-((d - 1.6 * S) / (1.1 * S)) ** 2)


def boss(P, cx, cy, r, ramp, gem=None, seed=0):
    d = sd_circle(P.x, P.y, cx, cy, r)
    m = cover(d)
    t = np.clip(1 - ((P.x - cx) ** 2 + (P.y - cy) ** 2) / r ** 2, 0, 1)
    dome = np.sqrt(t) * r * 0.55 + 3 * S
    P.H = P.H * (1 - m) + dome * m
    P.paint_metal(m, ramp, seed, 0.25)
    if gem:
        rg = r * 0.58
        dg = sd_circle(P.x, P.y, cx, cy, rg)
        mg = cover(dg)
        tg = np.clip(1 - ((P.x - cx) ** 2 + (P.y - cy) ** 2) / rg ** 2, 0, 1)
        # collet: gem sits a little proud of a cupped ring
        P.H = P.H * (1 - mg) + (np.sqrt(tg) * rg * 0.9 + r * 0.45) * mg
        P.paint_gem(mg, gem)


def panel():
    h, w = s(H_), s(W)
    P = Plate(h, w)
    x, y = P.x, P.y
    outer = sd_box(x, y, s(1), s(1), s(W - 1), s(H_ - 1), chamfer=s(26))
    P.alpha = cover(outer)

    sh, sa = slate(h, w, 41, amp=0.8)
    P.H, P.A = sh, sa

    # field recesses
    L = LAYOUT
    recess(P, sd_box(x, y, *[s(v) for v in L['tray']], r=s(3)), s(4), s(2.5), 0.5)
    for k in ('threat', 'eerie'):
        x0, y0, x1, y1 = L[k]
        recess(P, sd_box(x, y, s(x0), s(y0), s(x1), s(y1), r=s(8)), s(4), s(3), 0.25)
    recess(P, sd_box(x, y, *[s(v) for v in L['textwell']], r=s(3)), s(3.5), s(2.5), 0.42, smooth_floor=0.7)
    cx, cy, r = L['socket']
    recess(P, sd_circle(x, y, s(cx), s(cy), s(r)), s(5), s(3), 0.35)

    # engraved dividers with a lozenge in the middle
    for yy in L['dividers']:
        d = sd_segment(x, y, s(44), s(yy), s(W - 44), s(yy))
        P.H -= 1.6 * S * np.exp(-(d / (0.9 * S)) ** 2)
        lz = (np.abs(x - s(W / 2)) / 1.0 + np.abs(y - s(yy)) * 2.2) - s(12)
        lm = cover(lz, 2)
        P.H = P.H * (1 - lm) + (2.5 * S - np.maximum(lz, -s(6)) * -0.25) * lm
        P.paint_metal(lm, GOLD, 5, 0.3)

    # socket ring
    dr = np.abs(sd_circle(x, y, s(cx), s(cy), s(r + 3.5))) - s(3.2)
    rm = cover(dr)
    ring_h = np.sqrt(np.clip(1 - (sd_circle(x, y, s(cx), s(cy), s(r + 3.5)) / s(3.2)) ** 2, 0, 1)) * s(3.5)
    P.H = P.H * (1 - rm) + (ring_h + 0.5 * S) * rm
    P.paint_metal(rm, BRONZE, 8, 0.45)

    # the frame: a bronze molding with a bead, a groove and an inner step down to the field
    u = np.clip(-outer / s(BAND), 0, 1.2)
    fm = 1 - cover(outer + s(BAND))
    mold = profile(u, [(0, 0), (0.05, 2.5), (0.16, 5.2), (0.27, 6), (0.36, 5.1), (0.42, 3.4), (0.5, 3.0), (0.58, 3.4),
                       (0.64, 5.2), (0.74, 6.6), (0.84, 6.1), (0.93, 3.4), (1.0, 1.0)]) * S
    wear = fbm(h, w, [0.8, 2.5], [0.2, 0.25], 77) * S * 0.35
    P.H = P.H * (1 - fm) + (mold + wear) * fm
    P.paint_metal(fm, BRONZE, 12, 0.6)

    # corner pieces: a cast gilt bracket (lozenge + roundel + two leaf tips) with a cabochon garnet
    for (px, py, sx, sy) in [(0, 0, 1, 1), (W, 0, -1, 1), (0, H_, 1, -1), (W, H_, -1, -1)]:
        cx_, cy_ = s(px + sx * 21), s(py + sy * 21)
        lx, ly = (x - cx_) * sx, (y - cy_) * sy          # local coords, pointing into the panel
        loz = (np.abs(lx - ly) * 0.9 + np.abs(lx + ly) * 0.62) / 1.0 - s(26)
        rnd = sd_circle(lx, ly, 0, 0, s(16))
        leaf1 = (np.hypot((lx - s(24)) * 0.5, ly - s(-1)) - s(6.5))
        leaf2 = (np.hypot(lx - s(-1), (ly - s(24)) * 0.5) - s(6.5))
        dc = np.minimum(np.minimum(loz, rnd), np.minimum(leaf1, leaf2))
        cm = cover(dc)
        uc = np.clip(-dc / s(5), 0, 1)
        ch_ = s(7.5) + profile(uc, [(0, 0), (0.3, 2.6), (0.6, 3.4), (0.85, 2.4), (1, 2.0)]) * S
        groove = np.exp(-((dc + s(5.5)) / (0.8 * S)) ** 2) * s(1.4)
        P.H = P.H * (1 - cm) + (ch_ - groove + wear * 0.5) * cm
        P.paint_metal(cm, GOLD, 21, 0.4)
        P.alpha = np.maximum(P.alpha, cm)
        boss(P, cx_, cy_, s(9.5), GOLD, gem=(0.60, 0.04, 0.06), seed=22)
    for (bx, by) in [(BAND / 2, H_ / 2), (W - BAND / 2, H_ / 2), (W / 2, H_ - BAND / 2)]:
        boss(P, s(bx), s(by), s(6), GOLD, seed=23)

    # title plate: a raised gilt plaque with the name engraved and filled with dark enamel
    tx0, ty0, tx1, ty1 = [s(v) for v in L['title']]
    dt = sd_box(x, y, tx0, ty0, tx1, ty1, chamfer=s(12))
    tm = cover(dt)
    ut = np.clip(-dt / s(6), 0, 1)
    plate_h = s(8) + profile(ut, [(0, 0), (0.25, 3.2), (0.55, 4.2), (0.8, 3.0), (1, 2.4)]) * S
    P.H = P.H * (1 - tm) + (plate_h + wear * 0.6) * tm
    P.paint_metal(tm, GOLD, 31, 0.3)
    txt = text_mask(h, w, 'SOUNDSCAPE', 'PERTILI.TTF', s(23), (tx0 + tx1) / 2, (ty0 + ty1) / 2 + s(1), tracking=s(4))
    P.H -= txt * s(2.2)
    P.metal *= 1 - txt * 0.85
    P.A = P.A * (1 - txt[..., None]) + np.array([0.05, 0.035, 0.03], F32) * txt[..., None]
    P.gloss = P.gloss * (1 - txt) + 8 * txt

    col, a = P.render(blur=0.7, shadow_len=s(10), shadow_soft=s(1.2), ao_radius=s(3), ao_strength=0.06, exposure=1.1, falloff=0.55)
    save(os.path.join(OUT, 'panel.png'), col, a)


def write_layout():
    L = LAYOUT
    rules = [f'.panel {{ width: {W}px; height: {H_}px; }}']
    def box(name, b): rules.append(f'.{name} {{ left: {b[0]}px; top: {b[1]}px; width: {b[2]-b[0]}px; height: {b[3]-b[1]}px; }}')
    for k in ('title', 'tray', 'threat', 'eerie', 'textwell'):
        box(k, L[k])
    cx, cy, r = L['socket']
    rules.append(f'.medallion {{ left: {cx - MED/2}px; top: {cy - MED/2}px; width: {MED}px; height: {MED}px; }}')
    rules.append(f'.btn {{ width: {BTN[0]}px; height: {BTN[1]}px; }}')
    open(os.path.join(OUT, '..', 'layout.css'), 'w').write('/* written by tools/ui-lab/slate.py */\n' + '\n'.join(rules) + '\n')


def drop_shadow(col, a, dx, dy, blur, strength):
    """Composite a soft shadow of the piece under it (for pieces that sit on the panel)."""
    sh = ndi.shift(ndi.gaussian_filter(a, blur), (dy, dx), order=1) * strength
    out_a = a + sh * (1 - a)
    out = col * (a / np.maximum(out_a, 1e-4))[..., None]
    return out, out_a


def button(state):
    """Stone key. normal: raised; hover: raised with a gilt inlay; on: pressed in, inlay lit, warm glow."""
    bw, bh = s(BTN[0]), s(BTN[1])
    pad = s(4)
    h, w = bh + 2 * pad, bw + 2 * pad
    P = Plate(h, w)
    x, y = P.x, P.y
    chip = fbm(h, w, [0.8, 2.5], [0.4, 0.5], 300) * S * 0.45
    d0 = sd_box(x, y, pad, pad, pad + bw, pad + bh, r=s(2), chamfer=s(5))
    d = d0 + chip
    m = cover(d)
    P.alpha = m
    sh_, sa = slate(h, w, 147, tone=(0.33, 0.36, 0.40), warm=(0.38, 0.36, 0.33), amp=0.5, crack_density=0.0)
    P.A = sa
    u = np.clip(-d / s(4.5), 0, 1)
    if state == 'on':
        bev = s(5) - profile(u, [(0, 0), (0.4, 1.8), (1, 3.2)]) * S      # dished in
        P.A *= 0.55
    else:
        bev = profile(u, [(0, 0), (0.35, 3.2), (0.7, 4.4), (1, 4.8)]) * S
    P.H = (bev + sh_) * m
    if state in ('hover', 'on'):
        dl = np.abs(d0 + s(5.8)) - s(0.9)
        lm = cover(dl) * m
        P.H = P.H * (1 - lm) + (P.H + s(0.8)) * lm
        P.paint_metal(lm, GOLD, 9, 0.2)
    if state == 'on':
        glow = np.exp(-np.clip(-d0 - s(7), 0, None) / s(3)) * smooth(-d0 / s(7))
        P.emit += (glow * 0.09)[..., None] * np.array([1.0, 0.62, 0.25], F32) * m[..., None]
    col, a = P.render(blur=0.6, shadow_len=s(6), shadow_soft=s(1), ao_radius=s(2), ao_strength=0.07, exposure=1.12)
    if state != 'on':
        col, a = drop_shadow(col, a, s(2), s(3), s(2), 0.7)
    save(os.path.join(OUT, f'btn-{state}.png'), col, a)


def tri_mask(h, w, pts, blur):
    from PIL import Image, ImageDraw
    img = Image.new('L', (w, h), 0)
    ImageDraw.Draw(img).polygon(pts, fill=255)
    return ndi.gaussian_filter(np.asarray(img, F32) / 255, blur)


def medallion(state):
    """Gilt bezel with a beaded rim and engraved hour marks, a blued-iron dish, and an embossed glyph."""
    n = s(MED)
    P = Plate(n, n)
    x, y = P.x, P.y
    c = n / 2
    rr = np.hypot(x - c, y - c)
    ang = np.arctan2(y - c, x - c)
    R0, R1, R2 = s(58), s(46), s(36)                       # outer, bezel inner, dish edge
    P.alpha = cover(rr - R0)
    # bezel: torus with a bead ring on the outside and 12 engraved notches
    ub = np.clip((R0 - rr) / (R0 - R1), 0, 1)
    bez = profile(ub, [(0, 0), (0.12, 4.5), (0.3, 7.5), (0.5, 8.5), (0.72, 7.6), (0.9, 5.0), (1, 3.0)]) * S
    beads = np.clip(np.cos(ang * 36), 0, 1) ** 3 * np.exp(-((rr - s(55.5)) / s(1.6)) ** 2) * s(1.6)
    notch = ndi.gaussian_filter(((np.cos(ang * 12) > 0.993) * 1.0).astype(F32), s(0.6)) * np.exp(-((rr - s(51)) / s(2.2)) ** 2) * s(2.4)
    bm = cover(rr - R0) * (1 - cover(rr - R1))
    wear = fbm(n, n, [0.8, 2.5], [0.12, 0.15], 501) * S * 0.3
    P.H = (bez + beads - notch + wear) * bm
    P.paint_metal(bm, GOLD, 502, 0.35)
    # step down into a dark dish of blued iron with fine turned rings
    dm = cover(rr - R1)
    ud = np.clip((R1 - rr) / (R1 - R2), 0, 1)
    dish = profile(ud, [(0, 3.0), (0.5, 1.2), (1, 0)]) * S + np.cos(rr / S * 2.4) * 0.035 * S
    P.H = P.H * (1 - dm) + dish * dm
    P.paint_metal(dm, ((0.015, 0.018, 0.026), (0.17, 0.20, 0.27)), 503, 0.5)
    # glyph
    if state == 'play':
        g = tri_mask(n, n, [(c - s(11), c - s(17)), (c - s(11), c + s(17)), (c + s(19), c)], s(1.2))
    else:
        g = np.maximum(tri_mask(n, n, [(c - s(14), c - s(16)), (c - s(4), c - s(16)), (c - s(4), c + s(16)), (c - s(14), c + s(16))], s(1.2)),
                       tri_mask(n, n, [(c + s(4), c - s(16)), (c + s(14), c - s(16)), (c + s(14), c + s(16)), (c + s(4), c + s(16))], s(1.2)))
    gh = ndi.gaussian_filter(np.clip(g * 1.6, 0, 1), s(1.5)) * s(5)
    gm = np.clip(g * 1.4, 0, 1)
    P.H = P.H * (1 - gm) + (s(0.4) + gh) * gm + gh * (1 - gm) * 0.5
    P.paint_metal(gm, GOLD, 504, 0.15)
    if state == 'pause':     # playing: the dish glows faintly like an ember behind the glyph
        P.emit += (np.exp(-(rr / s(30)) ** 2) * 0.12 * dm * (1 - gm))[..., None] * np.array([1, 0.45, 0.15], F32)
    col, a = P.render(blur=0.6, shadow_len=s(8), shadow_soft=s(1.2), ao_radius=s(2.5), ao_strength=0.07, exposure=1.1)
    col, a = drop_shadow(col, a, s(2), s(3), s(2.5), 0.75)
    save(os.path.join(OUT, f'medallion-{state}.png'), col, a)


def gauge(name, colour):
    """A glass rod lying in the trough, with etched measure marks every tenth."""
    x0, y0, x1, y1 = LAYOUT['threat']
    bw, bh = s(x1 - x0 - 6), s(y1 - y0 - 6)
    P = Plate(bh, bw)
    x, y = P.x, P.y
    d = sd_box(x, y, 0, 0, bw, bh, r=bh / 2)
    P.alpha = cover(d)
    t = np.clip(1 - ((y - bh / 2) / (bh / 2)) ** 2, 0, 1)
    rod = np.sqrt(t) * bh * 0.45
    marks = sum(np.exp(-((x - bw * k / 10) / s(0.7)) ** 2) for k in range(1, 10)) * s(0.9)
    bubbles = np.clip(noise(bh, bw, 2.0, 600) - 3.1, 0, 1) * s(0.4)
    P.H = rod - marks + bubbles
    inner = 0.75 + 0.25 * np.clip(fbm(bh, bw, [6, 20], [0.5, 1], 601), -1, 1)
    P.paint_gem(P.alpha, colour)
    P.gemcol *= inner[..., None]
    P.emit += (np.exp(-((y - bh * 0.62) / (bh * 0.22)) ** 2) * 0.10)[..., None] * np.array(colour, F32) * 1.4
    col, a = P.render(blur=0.5, shadow_len=s(3), shadow_soft=s(1), ao_radius=s(2), ao_strength=0.05, exposure=1.05)
    save(os.path.join(OUT, f'gauge-{name}.png'), col, a)


def backdrop():
    """A dungeon wall of dressed stone blocks, lit by a torch off to the upper left."""
    w, h = 1920, 1200
    P = Plate(h, w)
    x, y = P.x, P.y
    bh_, rng = 150, np.random.default_rng(900)
    row = np.floor(y / bh_)
    offs = rng.uniform(0, 260, 64)[row.astype(int) % 64]
    bwid = 300
    col_ = np.floor((x + offs) / bwid)
    lx = (x + offs) - col_ * bwid
    ly = y - row * bh_
    edge = np.minimum(np.minimum(lx, bwid - lx), np.minimum(ly, bh_ - ly))
    jitter = fbm(h, w, [3, 10, 30], [0.8, 1.6, 3], 901) * 3
    mortar = smooth((edge + jitter - 6) / 16)
    face = fbm(h, w, [2, 7, 25, 60], [0.5, 1.0, 1.8, 2.4], 902)
    blockid = (row * 37 + col_ * 11) % 7
    P.H = mortar * (16 + face * 1.5) + blockid * 0.8 * mortar
    tone = 0.75 + 0.07 * np.sin(blockid * 2.1)[..., None] + 0.06 * fbm(h, w, [40], [1], 903)[..., None]
    P.A = np.array([0.30, 0.29, 0.28], F32) * tone * (0.55 + 0.45 * mortar)[..., None]
    P.A *= (1 - 0.5 * cracks(h, w, 18, 0.05, 0.3, 904))[..., None]
    P.alpha[:] = 1
    col, _ = P.render(light=(-0.8, -0.5, 0.45), shadow_len=14, shadow_soft=3, ao_radius=6, ao_strength=0.04, ambient=0.18)
    u, v = x / w, y / h
    torch = np.exp(-(((u - 0.1) / 0.6) ** 2 + ((v - 0.25) / 0.7) ** 2))
    cool = np.exp(-(((u - 0.95) / 0.5) ** 2 + ((v - 0.1) / 0.5) ** 2))
    grade = (0.04 + 1.1 * torch)[..., None] * np.array([1.1, 0.78, 0.52], F32) + (0.25 * cool)[..., None] * np.array([0.45, 0.55, 0.8], F32)
    col = col * grade * 0.85
    save(os.path.join(OUT, 'backdrop.jpg'), col, quality=86)


def all_buttons():
    for st in ('normal', 'hover', 'on'):
        button(st)


def all_medallions():
    medallion('play'); medallion('pause')


def all_gauges():
    gauge('threat', (0.78, 0.07, 0.05)); gauge('eerie', (0.42, 0.20, 0.78))


PIECES = {'panel': panel, 'buttons': all_buttons, 'medallion': all_medallions, 'gauges': all_gauges,
          'backdrop': backdrop, 'layout': write_layout}

if __name__ == '__main__':
    for name in sys.argv[1:] or PIECES:
        PIECES[name]()
        print('rendered', name)
