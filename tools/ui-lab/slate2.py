"""Slate & Gilt V2: a small, dense, weathered control panel with every control the final UI needs.

All fixed lettering is engraved into the material here; the page only adds live values and click areas.
Writes ui/img/ and ui/layout.css for the interface at / (index.html). Run from the project root:
    python -I tools/ui-lab/slate2.py [piece ...]      (no pieces: everything)
"""
import sys, os
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from material import *  # noqa: F401,F403

S = 3                                   # render pixels per CSS pixel (crisp on 4K)
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'ui', 'img')
os.makedirs(OUT, exist_ok=True)
LABEL_FONT = 'BOOKOSB.TTF'              # Bookman Old Style Bold, close to the old Infinity Engine lettering
TITLE_FONT = 'PERTILI.TTF'              # Perpetua Titling

W, H_, BAND = 520, 366, 14
KEY = (110, 20)
LOCS = ['Forest', 'Wetlands', 'Plains', 'Mountains', 'Desert', 'Coast', 'Town', 'Tavern', 'Camp', 'Underground']
SOCK = 34
ICONS = ['dawn', 'day', 'dusk', 'night', 'clear', 'fog', 'rain', 'storm', 'snow']
L = {
    'title': (184, 3, 336, 28),
    'tray': (24, 52, 262, 180),
    'keys': (30, 58),                   # first key; 2 columns, 6 px apart, rows 24 px apart
    'varL': (24, 206, 44, 226), 'varField': (48, 206, 238, 226), 'varR': (242, 206, 262, 226),
    'time': (54, [296, 344, 392, 440]),
    'weather': (116, [276, 322, 368, 414, 460]),
    'threat': (276, 178, 494, 188), 'eerie': (276, 216, 494, 226),
    'divider': 241,
    'volume': (28, 290, 214, 298),
    'bolt': (368, 283, 432, 305),
    'seal': (260, 302, 33),
    'labels': [('LOCATION', 28, 42, 'l'), ('VARIANT', 28, 196, 'l'), ('TIME OF DAY', 276, 42, 'l'),
               ('WEATHER', 276, 104, 'l'), ('THREAT', 276, 166, 'l'), ('EERINESS', 276, 204, 'l'),
               ('VOLUME', 28, 277, 'l'), ('SHELTER', 400, 271, 'c'),
               ('OUTDOORS', 363, 294, 'r'), ('INDOORS', 437, 294, 'l')],
}
BOLT = (64, 22)
BOLT_SLOT = (12, 52)                    # the slot the knob slides in, x within the plate
BOLT_KNOB = 11
ARROW = 20
KNOB = (12, 20)
PAD = 4                                 # shadow room around separate pieces, CSS px
LEAF = ((0.42, 0.30, 0.12), (1.0, 0.90, 0.62))   # gold leaf in lettering: brighter than cast gold, it lies flat


def s(v):
    return v * S


def key_box(i):
    x0, y0 = L['keys']
    c, r = i % 2, i // 2
    x = x0 + c * (KEY[0] + 6)
    y = y0 + r * 24
    return x, y, x + KEY[0], y + KEY[1]


# ------------------------------------------------------------------ shared bits
def recess(P, d, depth, wall, floor_dark=0.55, chip_seed=None, chip=1.0):
    if chip_seed is not None:            # chipped, hand-cut edges
        d = d + fbm(P.h, P.w, [S * 0.5, S * 1.5], [0.6, 0.6], chip_seed) * S * chip * 0.4
    k = smooth(-d / wall)
    P.H += -depth * k
    P.A *= (1 - (1 - floor_dark) * k)[..., None]
    P.H += 0.7 * S * np.exp(-((d - 1.4 * S) / (1.0 * S)) ** 2)
    return k


def dome(P, cx, cy, r, ramp, seed=0, base=2.0, tarnish=0.3):
    d = sd_circle(P.x, P.y, cx, cy, r)
    m = cover(d)
    t = np.clip(1 - ((P.x - cx) ** 2 + (P.y - cy) ** 2) / r ** 2, 0, 1)
    P.H = P.H * (1 - m) + (np.sqrt(t) * r * 0.5 + s(base)) * m
    P.paint_metal(m, ramp, seed, tarnish)
    return m


def gem(P, cx, cy, r, colour, collet_ramp=GOLD, seed=0):
    dome(P, cx, cy, r, collet_ramp, seed)
    rg = r * 0.6
    mg = cover(sd_circle(P.x, P.y, cx, cy, rg))
    tg = np.clip(1 - ((P.x - cx) ** 2 + (P.y - cy) ** 2) / rg ** 2, 0, 1)
    P.H = P.H * (1 - mg) + (np.sqrt(tg) * rg * 0.9 + r * 0.42 + s(2)) * mg
    P.paint_gem(mg, colour)


def cut_edge(mask, width):
    """A thin ring just outside the letters: the shadowed wall of the cut."""
    grown = np.clip(ndi.gaussian_filter(mask, width) * 2.2, 0, 1)
    return np.clip(grown - mask, 0, 1)


WORN_GOLD = ((0.26, 0.17, 0.06), (0.82, 0.64, 0.34))   # dull old gold under the bright leaf


def engrave(P, mask, depth, seed, infill=GOLD, wear=0.3, grime=0.75, edge=0.0, level=0.35, glow=0.0, base=None):
    """Cut lettering into the surface and lay gold leaf in the cut; some leaf has worn away.
    level: how far the metal fills the cut back up. Near 1 keeps the cut walls from shading thin strokes.
    glow: a flat base brightness for the metal, so strokes that face away from the light stay readable.
    base: a metal ramp under the leaf. Where the leaf has worn off it shows instead of bare stone,
          so every letter keeps its whole shape."""
    if edge:
        P.A *= (1 - edge * cut_edge(mask, S * 0.45))[..., None]
    P.H -= mask * depth
    n = np.clip(0.5 + 0.4 * noise(P.h, P.w, S * 1.6, seed), 0, 1)
    keep = smooth((n - wear) / 0.12)
    fill = mask * keep
    P.A = P.A * (1 - mask[..., None] * grime)
    if infill is None:
        return
    if base is not None:
        P.paint_metal(np.clip(mask * 1.3, 0, 1), base, seed + 2, 0.25)
        P.H += mask * depth * level * 0.9
        if glow:
            P.emit += (ndi.gaussian_filter(mask, S * 0.15) * glow * 0.85)[..., None] * np.array(base[0], F32)
        P.H += fill * depth * level * 0.1
    else:
        P.H += fill * depth * level
    P.paint_metal(np.clip(fill * 1.3, 0, 1), infill, seed + 1, 0.35)
    if glow:
        P.emit += (ndi.gaussian_filter(fill, S * 0.15) * glow)[..., None] * np.array(infill[0], F32)


def drop_shadow(col, a, dx, dy, blur, strength):
    sh = ndi.shift(ndi.gaussian_filter(a, blur), (dy, dx), order=1) * strength
    out_a = a + sh * (1 - a)
    return col * (a / np.maximum(out_a, 1e-4))[..., None], out_a


def finish(P, path, shadow=None, **kw):
    args = dict(blur=0.6, shadow_len=s(4), shadow_soft=s(0.8), ao_radius=s(1.5), ao_strength=0.06, exposure=1.1)
    args.update(kw)
    col, a = P.render(**args)
    if shadow:
        col, a = drop_shadow(col, a, *shadow)
    save(path, col, a)
    return col, a


# ------------------------------------------------------------------ vegetation
IVY_LEAF = [(0, 0.12), (0.35, -0.02), (0.5, 0.1), (0.42, 0.25), (0.64, 0.42), (0.46, 0.56), (0.24, 0.62), (0, 1.0),
            (-0.24, 0.62), (-0.46, 0.56), (-0.64, 0.42), (-0.42, 0.25), (-0.5, 0.1), (-0.35, -0.02)]
IVY = [   # vines in CSS px: a wandering path, and how far along it the leaves stop
    [(5, 360), (8, 340), (6, 318), (9, 296), (7, 272), (9, 250), (6, 228), (8, 212)],
    [(10, 359), (30, 361), (52, 358), (74, 361), (96, 359), (112, 361)],
    [(515, 6), (511, 22), (513, 40), (510, 58), (512, 74)],
    [(512, 8), (496, 6), (478, 9), (462, 6), (452, 8)],
]


def vegetation(P, keep_clear):
    """Moss in the damp crevices and a little ivy creeping along the frame."""
    h, w, x, y = P.h, P.w, P.x, P.y
    stone = (1 - np.clip(P.metal + P.gem, 0, 1)) * (1 - keep_clear)
    # moss: where water sits (crevices, the foot of the frame, the lower half)
    crev = np.clip((ndi.gaussian_filter(P.H, s(2)) - P.H) / s(0.9), 0, 1)
    outer = sd_box(x, y, s(0.5), s(0.5), s(W - 0.5), s(H_ - 0.5), chamfer=s(18))
    near_frame = np.exp(-np.clip(-(outer + s(BAND)), 0, None) / s(10))
    patch = np.clip(0.5 + 0.5 * fbm(h, w, [s(1.5), s(5), s(14)], [0.5, 0.8, 1], 1200), 0, 1)
    wet = (0.35 + 0.9 * (y / h)) * patch
    moss = smooth(((0.9 * crev + 0.7 * near_frame) * wet - 0.5) / 0.22) * stone
    fuzz = fbm(h, w, [S * 0.4, S * 1.2], [0.6, 0.6], 1201)
    mcol = np.array([0.17, 0.24, 0.08], F32) * (0.8 + 0.35 * np.clip(fuzz, -1, 1))[..., None]
    mcol = mcol + np.array([0.06, 0.05, 0.0], F32) * np.clip(fbm(h, w, [s(4)], [1], 1202), 0, 1)[..., None]   # some yellowed
    P.A = P.A * (1 - moss[..., None] * 0.85) + mcol * (moss[..., None] * 0.85)
    P.H += moss * (s(0.35) + fuzz * S * 0.15)

    # ivy: stems, then leaves stamped along them
    rng = np.random.default_rng(1210)
    big = 2
    stem_img, leaf_img, tone_img, vein_img = (Image.new('L', (w * big, h * big), 0) for _ in range(4))
    ds, dl, dt, dv = (ImageDraw.Draw(i) for i in (stem_img, leaf_img, tone_img, vein_img))
    for path in IVY:
        pts = np.array(path, F32)
        # resample the path smoothly
        t = np.linspace(0, 1, len(pts))
        tt = np.linspace(0, 1, 60)
        sm = np.stack([np.interp(tt, t, pts[:, 0]), np.interp(tt, t, pts[:, 1])], 1)
        sm = ndi.gaussian_filter1d(sm, 2, axis=0, mode='nearest')
        ds.line([(px * S * big, py * S * big) for px, py in sm], fill=255, width=int(S * big * 1.1), joint='curve')
        seg = np.cumsum(np.r_[0, np.hypot(*np.diff(sm, axis=0).T)])
        side = 1
        for dist in np.arange(4, seg[-1], 9):
            k = np.searchsorted(seg, dist)
            k = min(k, len(sm) - 2)
            (px, py), (qx, qy) = sm[k], sm[k + 1]
            ang = np.arctan2(qy - py, qx - px) + side * np.radians(rng.uniform(55, 95))
            side = -side
            size = rng.uniform(6.5, 9.5) * (0.7 + 0.3 * (1 - dist / seg[-1]))
            stalk = size * 0.45
            bx, by = px + np.cos(ang) * stalk, py + np.sin(ang) * stalk
            ds.line([(px * S * big, py * S * big), (bx * S * big, by * S * big)], fill=255, width=int(S * big * 0.5))
            rot = ang - np.pi / 2
            ca, sa_ = np.cos(rot), np.sin(rot)
            poly = [((bx + (lx * ca - ly * sa_) * size) * S * big, (by + (lx * sa_ + ly * ca) * size) * S * big) for lx, ly in IVY_LEAF]
            tone = int(rng.uniform(60, 255))
            dl.polygon(poly, fill=255)
            dt.polygon(poly, fill=tone)
            tip = ((bx + (-sa_) * size * 0.85) * S * big, (by + ca * size * 0.85) * S * big)
            dv.line([(bx * S * big, by * S * big), tip], fill=255, width=max(1, int(S * big * 0.3)))
    down = lambda im: ndi.gaussian_filter(np.asarray(im.resize((w, h), Image.LANCZOS), F32) / 255, S * 0.25)
    stem, leaf, tone, vein = down(stem_img), down(leaf_img), down(tone_img), down(vein_img) * down(leaf_img)
    tone = np.where(leaf > 0.05, tone / np.maximum(leaf, 0.05), 0)
    body = np.clip(leaf * 1.2, 0, 1)
    dome_ = ndi.gaussian_filter(np.sqrt(np.clip(ndi.distance_transform_edt(leaf > 0.5) / (S * 3), 0, 1)), S * 0.4)
    base = ndi.maximum_filter(P.H, size=int(s(5))) + s(0.8)
    H_leaf = base + dome_ * s(1.3) - vein * s(0.25)
    H_stem = base + s(0.5)
    st = np.clip(stem * 1.4, 0, 1) * (1 - body)
    P.H = P.H * (1 - body) + H_leaf * body
    P.H = P.H * (1 - st) + H_stem * st
    dark, light = np.array([0.08, 0.17, 0.05], F32), np.array([0.22, 0.35, 0.10], F32)
    lcol = dark + (light - dark) * tone[..., None]
    autumn = (tone > 0.93)[..., None] * np.array([0.30, 0.22, 0.06], F32)
    lcol = np.where(tone[..., None] > 0.93, autumn, lcol) + vein[..., None] * np.array([0.08, 0.08, 0.03], F32)
    scol = np.array([0.16, 0.12, 0.07], F32)
    for m, c in ((body, lcol), (st, scol)):
        P.A = P.A * (1 - m[..., None]) + c * m[..., None]
        P.metal *= 1 - m
        P.gem *= 1 - m
        P.gloss = P.gloss * (1 - m) + 28 * m
        P.spec = P.spec * (1 - m) + 0.22 * m
        P.alpha = np.maximum(P.alpha, m)


# ------------------------------------------------------------------ the panel
def panel():
    h, w = s(H_), s(W)
    P = Plate(h, w)
    x, y = P.x, P.y
    outer = sd_box(x, y, s(0.5), s(0.5), s(W - 0.5), s(H_ - 0.5), chamfer=s(18))
    P.alpha = cover(outer)

    sh, sa = slate(h, w, 211, amp=0.75 * S / 2, crack_density=0.18, scale=S / 2)
    P.H, P.A = sh, sa
    # spalls: patches where the face has flaked off, showing paler stone
    spall = smooth((fbm(h, w, [s(2.5), s(7)], [0.6, 1], 212) - 1.75) / 0.6)
    P.H -= ndi.gaussian_filter(spall, S * 0.8) * s(0.45)
    P.A = P.A * (1 - spall[..., None] * 0.25) + np.array([0.40, 0.40, 0.39], F32) * spall[..., None] * 0.25
    # rising damp: the lower field is darker and a little greener
    damp = smooth((y / h - 0.55) / 0.45) * np.clip(0.6 + 0.5 * fbm(h, w, [s(12)], [1], 213), 0, 1)
    P.A *= (1 - 0.22 * damp[..., None]) * np.array([1, 1.02, 0.98], F32)

    # recesses (chipped)
    recess(P, sd_box(x, y, *[s(v) for v in L['tray']], r=s(2)), s(3.5), s(2), 0.48, 220)
    for k in ('varField',):
        recess(P, sd_box(x, y, *[s(v) for v in L[k]], r=s(2)), s(2.6), s(1.6), 0.38, 221, 0.6)
    for k in ('threat', 'eerie'):
        x0, y0, x1, y1 = L[k]
        recess(P, sd_box(x, y, s(x0), s(y0), s(x1), s(y1), r=s(5)), s(3), s(2), 0.22, 222, 0.5)
    vx0, vy0, vx1, vy1 = L['volume']
    recess(P, sd_box(x, y, s(vx0), s(vy0), s(vx1), s(vy1), r=s(4)), s(2.5), s(1.6), 0.25, 223, 0.5)
    for i in range(11):                  # engraved scale under the volume groove
        tx = vx0 + 3 + (vx1 - vx0 - 6) * i / 10
        tl = 4.5 if i % 5 == 0 else 2.5
        d = sd_segment(x, y, s(tx), s(vy1 + 3), s(tx), s(vy1 + 3 + tl))
        engrave(P, cover(d - s(0.45)), s(0.8), 230 + i, wear=0.35)
    for (yy, xs) in (L['time'], L['weather']):
        for xx in xs:
            recess(P, sd_circle(x, y, s(xx + SOCK / 2), s(yy + SOCK / 2), s(SOCK / 2 + 0.5)), s(3), s(1.5), 0.3)
    for k in ('varL', 'varR'):
        x0, y0, x1, y1 = L[k]
        recess(P, sd_box(x, y, s(x0), s(y0), s(x1), s(y1), r=s(3)), s(2), s(1.2), 0.4)
    bx0, by0, bx1, by1 = L['bolt']
    recess(P, sd_box(x, y, s(bx0), s(by0), s(bx1), s(by1), r=s(2)), s(1.5), s(1), 0.5)
    cx, cy, r = L['seal']
    recess(P, sd_circle(x, y, s(cx), s(cy), s(r + 1)), s(4), s(2), 0.3, 224, 0.6)

    # divider: a twisted cord in a groove, with a garnet at its centre
    dv = L['divider']
    dline = sd_segment(x, y, s(30), s(dv), s(W - 30), s(dv))
    groove = np.exp(-(dline / s(1.8)) ** 2)
    cord = np.clip(1 - (dline / s(1.4)) ** 2, 0, 1) * (0.6 + 0.4 * np.sin((x - y * 1.6) / s(1.9)))
    cm = cover(dline - s(1.4))
    P.H = P.H - groove * s(1.6) + cord * s(1.6)
    P.paint_metal(cm, BRONZE, 240, 0.6)
    for ex in (30, W - 30):
        dome(P, s(ex), s(dv), s(2.2), BRONZE, 241)
    gem(P, s(W / 2), s(dv), s(5), (0.55, 0.04, 0.05), GOLD, 242)

    # seal bezel seat: a bronze ring around the socket
    rr = sd_circle(x, y, s(cx), s(cy), s(r + 3))
    rm = cover(np.abs(rr) - s(2.2))
    P.H = P.H * (1 - rm) + (np.sqrt(np.clip(1 - (rr / s(2.2)) ** 2, 0, 1)) * s(2.4)) * rm
    P.paint_metal(rm, BRONZE, 243, 0.55)

    # frame: outer bead, a rope-twist channel, an inner step
    u = np.clip(-outer / s(BAND), 0, 1.3)
    fm = 1 - cover(outer + s(BAND))
    mold = profile(u, [(0, 0), (0.06, 2.2), (0.17, 4.2), (0.27, 4.6), (0.34, 3.6), (0.38, 2.2), (0.62, 2.2),
                       (0.66, 3.6), (0.75, 5.0), (0.86, 4.6), (0.95, 2.4), (1.0, 0.8)]) * S
    rope_zone = np.clip(1 - ((u - 0.5) / 0.115) ** 2, 0, 1)
    twist = 0.55 + 0.45 * np.sin((x + y) / s(2.1))
    rope = np.sqrt(rope_zone) * s(2.0) * twist
    wear = fbm(h, w, [S * 0.6, S * 2], [0.25, 0.3], 250) * S * 0.25
    dents = -np.clip(noise(h, w, S * 1.5, 251) - 2.3, 0, 1) * s(1.2)
    P.H = P.H * (1 - fm) + (mold + rope + wear + dents) * fm
    P.paint_metal(fm, BRONZE, 252, 0.65)

    # corner pieces with garnets, studs halfway along each side
    for (px, py, sx, sy) in [(0, 0, 1, 1), (W, 0, -1, 1), (0, H_, 1, -1), (W, H_, -1, -1)]:
        ccx, ccy = s(px + sx * 16), s(py + sy * 16)
        lx, ly = (x - ccx) * sx, (y - ccy) * sy
        loz = (np.abs(lx - ly) * 0.9 + np.abs(lx + ly) * 0.62) - s(20)
        rnd = sd_circle(lx, ly, 0, 0, s(12.5))
        leaf1 = np.hypot((lx - s(18)) * 0.5, ly + s(0.5)) - s(5)
        leaf2 = np.hypot(lx + s(0.5), (ly - s(18)) * 0.5) - s(5)
        dc = np.minimum(np.minimum(loz, rnd), np.minimum(leaf1, leaf2))
        cmk = cover(dc)
        uc = np.clip(-dc / s(4), 0, 1)
        ch_ = s(6) + profile(uc, [(0, 0), (0.3, 2.0), (0.6, 2.6), (0.85, 1.9), (1, 1.6)]) * S
        grv = np.exp(-((dc + s(4.2)) / (0.6 * S)) ** 2) * s(1.1)
        P.H = P.H * (1 - cmk) + (ch_ - grv + wear * 0.6) * cmk
        P.paint_metal(cmk, GOLD, 260, 0.5)
        P.alpha = np.maximum(P.alpha, cmk)
        gem(P, ccx, ccy, s(7), (0.58, 0.04, 0.06), GOLD, 261)
    for (bx, by) in [(BAND / 2, H_ / 2), (W - BAND / 2, H_ / 2), (W / 2, H_ - BAND / 2)]:
        dome(P, s(bx), s(by), s(4.2), GOLD, 262)

    # title plaque: gilt, riveted, with the name cut in and filled with black enamel
    tx0, ty0, tx1, ty1 = [s(v) for v in L['title']]
    dt = sd_box(x, y, tx0, ty0, tx1, ty1, chamfer=s(8))
    tm = cover(dt)
    ut = np.clip(-dt / s(4.5), 0, 1)
    P.H = P.H * (1 - tm) + (s(7) + profile(ut, [(0, 0), (0.25, 2.4), (0.55, 3.1), (0.8, 2.3), (1, 1.9)]) * S + wear * 0.5) * tm
    P.paint_metal(tm, GOLD, 270, 0.45)
    for ex in (tx0 + s(9), tx1 - s(9)):
        dome(P, ex, (ty0 + ty1) / 2, s(2.2), BRONZE, 271, base=9.5)
    txt = text_mask(h, w, 'SOUNDSCAPE', TITLE_FONT, s(15.5), (tx0 + tx1) / 2, (ty0 + ty1) / 2 + s(0.8), tracking=s(2.6))
    P.H -= txt * s(1.6)
    P.metal *= 1 - txt * 0.9
    P.A = P.A * (1 - txt[..., None]) + np.array([0.04, 0.03, 0.025], F32) * txt[..., None]

    # engraved labels in clean gold leaf (the weathering below is kept off them)
    lettering = np.zeros((h, w), F32)
    for i, (word, lx_, ly_, al) in enumerate(L['labels']):
        small = word in ('OUTDOORS', 'INDOORS')
        m = text_mask(h, w, word, LABEL_FONT, s(9.0 if small else 10.0), s(lx_), s(ly_), tracking=s(0.6 if small else 1.1), align=al)
        engrave(P, m, s(0.3), 280 + i * 3, infill=LEAF, wear=0.22, grime=0.0, edge=0.9, level=0.85, glow=0.8, base=WORN_GOLD)
        lettering = np.maximum(lettering, m)
    keep_clear = np.clip(ndi.gaussian_filter(lettering, S * 1.2) * 4, 0, 1)

    # weathering: grime runs down from every metal fitting; scratches on the metal; verdigris in its crevices
    metal_src = np.clip(P.metal * 1.0, 0, 1)
    edge_src = metal_src * (1 - ndi.shift(metal_src, (S * 2, 0), order=0, mode='nearest'))   # undersides only
    run = drips(edge_src, s(16), 290, 0.8)
    stone = 1 - np.clip(P.metal + P.gem, 0, 1)
    P.A *= (1 - 0.45 * run * stone * (1 - keep_clear))[..., None]
    rust = drips(edge_src, s(6), 291, 0.4) * stone * (1 - keep_clear)
    P.A = P.A * (1 - 0.3 * rust[..., None]) + np.array([0.22, 0.12, 0.06], F32) * (0.3 * rust)[..., None]
    sc = line_mask(h, w, 260, (s(3), s(14)), S * 0.35, 292, region=P.metal) * (1 - keep_clear)
    P.H -= sc * s(0.35)
    metal_before = P.metal.copy()
    patina(P, 1.6, 293, radius=S * 3)
    P.metal = np.maximum(P.metal, metal_before * keep_clear)        # no verdigris in the lettering
    vegetation(P, keep_clear)

    col, a = P.render(blur=0.6, shadow_len=s(8), shadow_soft=s(1), ao_radius=s(2.2), ao_strength=0.07, exposure=1.12,
                      falloff=0.5)
    save(os.path.join(OUT, 'panel.png'), col, a)


# ------------------------------------------------------------------ location keys (one sprite per state)
def key(i, state):
    bw, bh, pad = s(KEY[0]), s(KEY[1]), s(PAD)
    h, w = bh + 2 * pad, bw + 2 * pad
    P = Plate(h, w)
    x, y = P.x, P.y
    d0 = sd_box(x, y, pad, pad, pad + bw, pad + bh, r=s(1.5), chamfer=s(3.5))
    d = d0 + fbm(h, w, [S * 0.6, S * 2], [0.4, 0.5], 300 + i) * S * 0.5
    m = cover(d)
    P.alpha = m
    sh_, sa = slate(h, w, 310 + i, tone=(0.29, 0.31, 0.34), warm=(0.31, 0.31, 0.32), amp=0.45 * S / 2, crack_density=0.0, scale=S / 2)
    P.A = sa / sa.reshape(-1, 3).mean(0) * np.array([0.30, 0.32, 0.345], F32)    # every key the same stone
    u = np.clip(-d / s(3.2), 0, 1)
    if state == 'on':
        P.H = (s(3) - profile(u, [(0, 0), (0.4, 1.2), (1, 2.2)]) * S + sh_) * m
        P.A *= 0.62
    else:
        P.H = (profile(u, [(0, 0), (0.35, 2.2), (0.7, 3.0), (1, 3.3)]) * S + sh_) * m
    # worn corners: paler where the edge has been rubbed
    rub = np.exp(-np.clip(-d, 0, None) / s(1.2)) * np.clip(0.4 + fbm(h, w, [S * 2], [1], 320 + i), 0, 1) * m
    P.A = P.A + rub[..., None] * 0.06
    if state in ('hover', 'on'):
        lm = cover(np.abs(d0 + s(3.6)) - s(0.6)) * m
        P.H = P.H + lm * s(0.6)
        P.paint_metal(lm, GOLD, 330, 0.25)
    t = text_mask(h, w, LOCS[i].upper(), LABEL_FONT, s(9.2), w / 2, h / 2 + s(0.4 if state == 'on' else 0), tracking=s(0.8))
    if state == 'on':
        engrave(P, t, s(0.35), 340 + i, infill=LEAF, wear=0.15, grime=0.1, edge=0.85, level=0.8, glow=0.7, base=WORN_GOLD)
        P.emit += (smooth(-d0 / s(6)) * 0.07 * m)[..., None] * np.array([1.0, 0.6, 0.25], F32)
    else:
        # cut letters filled with old limewash: pale, matte, a bit patchy
        P.A *= (1 - 0.7 * cut_edge(t, S * 0.45))[..., None]
        P.H -= t * s(0.3)
        n = np.clip(0.5 + 0.4 * noise(h, w, S * 1.3, 350 + i), 0, 1)
        lime = t * (0.8 + 0.2 * smooth((n - 0.15) / 0.2))
        tone = 0.95 if state == 'hover' else 0.8
        P.A = P.A * (1 - t[..., None] * 0.8) + np.array([tone, tone * 0.97, tone * 0.9], F32) * lime[..., None]
    col, a = P.render(blur=0.5, shadow_len=s(3), shadow_soft=s(0.6), ao_radius=s(1.2), ao_strength=0.07, exposure=1.1)
    if state != 'on':
        col, a = drop_shadow(col, a, s(1.2), s(1.8), s(1.2), 0.7)
    return col, a


def keys():
    for st in ('normal', 'hover', 'on'):
        tiles = [key(i, st) for i in range(len(LOCS))]
        col = np.concatenate([t[0] for t in tiles], 0)
        a = np.concatenate([t[1] for t in tiles], 0)
        save(os.path.join(OUT, f'keys-{st}.png'), col, a)


# ------------------------------------------------------------------ icon sockets
def draw_icon(name):
    def fn(d, k):
        n = SOCK * S * k
        c = n / 2
        u = S * k                                    # one CSS px
        def disc(cx, cy, r): d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        def rays(cx, cy, r0, r1, angs, wd):
            for a in angs:
                a = np.radians(a)
                d.line([(cx + np.cos(a) * r0, cy + np.sin(a) * r0), (cx + np.cos(a) * r1, cy + np.sin(a) * r1)], fill=255, width=int(wd))
        def cloud(cx, cy, sc):
            disc(cx - 4.5 * u * sc, cy + 1 * u * sc, 3.6 * u * sc); disc(cx, cy - 1.6 * u * sc, 4.8 * u * sc)
            disc(cx + 4.6 * u * sc, cy + 0.8 * u * sc, 3.8 * u * sc)
            d.rectangle([cx - 4.5 * u * sc, cy + 0.5 * u * sc, cx + 4.6 * u * sc, cy + 4.6 * u * sc], fill=255)
        if name == 'day':
            disc(c, c, 4.6 * u); rays(c, c, 6.8 * u, 9.6 * u, range(0, 360, 45), 1.7 * u)
        elif name == 'dawn':
            hy = c + 3 * u
            d.pieslice([c - 5.5 * u, hy - 5.5 * u, c + 5.5 * u, hy + 5.5 * u], 180, 360, fill=255)
            rays(c, hy, 7.5 * u, 10 * u, [200, 235, 270, 305, 340], 1.6 * u)
            d.rectangle([c - 10 * u, hy + 1.2 * u, c + 10 * u, hy + 2.8 * u], fill=255)
        elif name == 'dusk':
            hy = c + 1 * u
            d.pieslice([c - 6 * u, hy - 6 * u, c + 6 * u, hy + 6 * u], 180, 360, fill=255)
            for i, wd in enumerate((10, 7.5, 5)):
                yy = hy + (1.6 + i * 2.4) * u
                d.rectangle([c - wd * u, yy, c + wd * u, yy + 1.2 * u], fill=255)
        elif name == 'night':
            disc(c - 0.5 * u, c, 6.5 * u)
            d.ellipse([c + 1.8 * u - 5.8 * u, c - 2.2 * u - 5.8 * u, c + 1.8 * u + 5.8 * u, c - 2.2 * u + 5.8 * u], fill=0)
            for (sx, sy, r) in ((c + 5.5 * u, c + 3.5 * u, 1.3 * u), (c + 2.5 * u, c - 7 * u, 0.9 * u)):
                d.polygon([(sx, sy - r * 2.2), (sx + r * 0.6, sy - r * 0.6), (sx + r * 2.2, sy), (sx + r * 0.6, sy + r * 0.6),
                           (sx, sy + r * 2.2), (sx - r * 0.6, sy + r * 0.6), (sx - r * 2.2, sy), (sx - r * 0.6, sy - r * 0.6)], fill=255)
        elif name == 'clear':
            disc(c, c, 5.4 * u)
            rays(c, c, 7.4 * u, 9.8 * u, range(0, 360, 30), 1.4 * u)
        elif name == 'fog':
            for i, yy in enumerate((-4.5, 0, 4.5)):
                pts = [(c + (t - 0.5) * 18 * u, c + yy * u + np.sin(t * 2 * np.pi * 1.5 + i) * 1.2 * u) for t in np.linspace(0, 1, 40)]
                d.line(pts, fill=255, width=int(1.7 * u), joint='curve')
        elif name in ('rain', 'storm'):
            cloud(c, c - 3.5 * u, 1.0)
            if name == 'rain':
                for dx in (-4, 0, 4):
                    d.line([(c + dx * u + 1.2 * u, c + 3.2 * u), (c + dx * u - 0.8 * u, c + 8.5 * u)], fill=255, width=int(1.5 * u))
            else:
                d.polygon([(c + 1.2 * u, c + 1.5 * u), (c - 2.8 * u, c + 6.2 * u), (c - 0.2 * u, c + 6.2 * u), (c - 1.8 * u, c + 10.5 * u),
                           (c + 3.2 * u, c + 4.6 * u), (c + 0.6 * u, c + 4.6 * u), (c + 2.4 * u, c + 1.5 * u)], fill=255)
        elif name == 'snow':
            for a in range(0, 180, 60):
                ar = np.radians(a)
                dx, dy = np.cos(ar) * 8.5 * u, np.sin(ar) * 8.5 * u
                d.line([(c - dx, c - dy), (c + dx, c + dy)], fill=255, width=int(1.5 * u))
                for sgn in (1, -1):
                    bx, by = c + sgn * dx * 0.62, c + sgn * dy * 0.62
                    for off in (40, -40):
                        b = ar + np.radians(off) + (np.pi if sgn < 0 else 0)
                        d.line([(bx, by), (bx + np.cos(b) * 2.6 * u, by + np.sin(b) * 2.6 * u)], fill=255, width=int(1.2 * u))
    return fn


def socket(name, state):
    n, pad = s(SOCK), s(PAD)
    N = n + 2 * pad
    P = Plate(N, N)
    x, y = P.x, P.y
    c = N / 2
    rr = np.hypot(x - c, y - c)
    R0, R1 = n / 2, n / 2 - s(3.4)
    P.alpha = cover(rr - R0)
    ub = np.clip((R0 - rr) / (R0 - R1), 0, 1)
    rim = profile(ub, [(0, 0), (0.2, 2.6), (0.5, 3.4), (0.8, 2.7), (1, 1.6)]) * S
    ang = np.arctan2(y - c, x - c)
    knurl = np.cos(ang * 40) * 0.25 * S * np.exp(-((rr - (R0 - s(1.2))) / s(0.8)) ** 2)
    bm = cover(rr - R0) * (1 - cover(rr - R1))
    wear = fbm(N, N, [S * 0.6, S * 2], [0.2, 0.25], 400) * S * 0.2
    P.H = (rim + knurl + wear) * bm
    P.paint_metal(bm, BRONZE if state != 'on' else GOLD, 401, 0.55 if state != 'on' else 0.3)
    dm = cover(rr - R1)
    P.H = P.H * (1 - dm) + (profile(np.clip((R1 - rr) / s(3), 0, 1), [(0, 1.4), (1, 0)]) * S) * dm
    P.paint_metal(dm, ((0.012, 0.014, 0.02), (0.15, 0.17, 0.22)), 402, 0.5)
    g = np.zeros((N, N), F32)
    gm = glyph(n, draw_icon(name))
    g[pad:pad + n, pad:pad + n] = gm
    gh = ndi.gaussian_filter(g, S * 0.6) * s(2.2)
    gmask = np.clip(g * 1.3, 0, 1)
    P.H = P.H * (1 - gmask) + (gh + s(0.3)) * gmask + gh * (1 - gmask) * 0.4
    ramp = {'normal': ((0.06, 0.05, 0.04), (0.62, 0.55, 0.42)), 'hover': ((0.08, 0.06, 0.04), (0.82, 0.72, 0.50)),
            'on': GOLD}[state]
    P.paint_metal(gmask, ramp, 403, 0.3)
    if state == 'on':
        P.emit += (np.exp(-(rr / (R1 * 0.85)) ** 2) * 0.16 * dm * (1 - gmask))[..., None] * np.array([1, 0.5, 0.18], F32)
    patina(P, 0.3, 404, radius=S * 1.5)
    return finish(P, None, shadow=(s(1), s(1.5), s(1.2), 0.6)) if False else _socket_render(P)


def _socket_render(P):
    col, a = P.render(blur=0.5, shadow_len=s(3), shadow_soft=s(0.6), ao_radius=s(1.2), ao_strength=0.07, exposure=1.1)
    return drop_shadow(col, a, s(1), s(1.5), s(1.2), 0.6)


def sockets():
    for st in ('normal', 'hover', 'on'):
        tiles = [socket(nm, st) for nm in ICONS]
        save(os.path.join(OUT, f'sockets-{st}.png'), np.concatenate([t[0] for t in tiles], 1),
             np.concatenate([t[1] for t in tiles], 1))


# ------------------------------------------------------------------ the seal (play / pause)
def tri_mask(h, w, pts, blur):
    img = Image.new('L', (w, h), 0)
    ImageDraw.Draw(img).polygon(pts, fill=255)
    return ndi.gaussian_filter(np.asarray(img, F32) / 255, blur)


def seal(state):
    cx_, cy_, r = L['seal']
    n, pad = s(2 * r), s(PAD)
    N = n + 2 * pad
    P = Plate(N, N)
    x, y = P.x, P.y
    c = N / 2
    rr = np.hypot(x - c, y - c)
    ang = np.arctan2(y - c, x - c)
    R0, R1, R2 = n / 2, n / 2 - s(7.5), n / 2 - s(13)
    P.alpha = cover(rr - R0)
    ub = np.clip((R0 - rr) / (R0 - R1), 0, 1)
    bez = profile(ub, [(0, 0), (0.12, 3.2), (0.3, 5.2), (0.5, 5.8), (0.72, 5.2), (0.9, 3.4), (1, 2.0)]) * S
    beads = np.clip(np.cos(ang * 28), 0, 1) ** 3 * np.exp(-((rr - (R0 - s(1.6))) / s(0.9)) ** 2) * s(1.1)
    notch = ndi.gaussian_filter(((np.cos(ang * 12) > 0.993) * 1.0).astype(F32), S * 0.5) * np.exp(-((rr - (R0 - s(4.2))) / s(1.4)) ** 2) * s(1.8)
    bm = cover(rr - R0) * (1 - cover(rr - R1))
    wear = fbm(N, N, [S * 0.6, S * 2], [0.2, 0.25], 500) * S * 0.25
    P.H = (bez + beads - notch + wear) * bm
    P.paint_metal(bm, GOLD, 501, 0.4)
    dm = cover(rr - R1)
    dish = profile(np.clip((R1 - rr) / (R1 - R2), 0, 1), [(0, 2.2), (0.5, 0.8), (1, 0)]) * S + np.cos(rr / S * 2.4) * 0.03 * S
    P.H = P.H * (1 - dm) + dish * dm
    P.paint_metal(dm, ((0.012, 0.015, 0.022), (0.16, 0.19, 0.25)), 502, 0.5)
    if state == 'play':
        g = tri_mask(N, N, [(c - s(7), c - s(11)), (c - s(7), c + s(11)), (c + s(12.5), c)], S * 0.6)
    else:
        g = np.maximum(tri_mask(N, N, [(c - s(9), c - s(10)), (c - s(2.6), c - s(10)), (c - s(2.6), c + s(10)), (c - s(9), c + s(10))], S * 0.6),
                       tri_mask(N, N, [(c + s(2.6), c - s(10)), (c + s(9), c - s(10)), (c + s(9), c + s(10)), (c + s(2.6), c + s(10))], S * 0.6))
    gh = ndi.gaussian_filter(np.clip(g * 1.6, 0, 1), S * 1.0) * s(3.2)
    gm = np.clip(g * 1.4, 0, 1)
    P.H = P.H * (1 - gm) + (s(0.3) + gh) * gm + gh * (1 - gm) * 0.5
    P.paint_metal(gm, GOLD, 503, 0.2)
    if state == 'pause':
        P.emit += (np.exp(-(rr / s(20)) ** 2) * 0.14 * dm * (1 - gm))[..., None] * np.array([1, 0.45, 0.15], F32)
    sc = line_mask(N, N, 40, (s(2), s(8)), S * 0.3, 505, region=bm)
    P.H -= sc * s(0.3)
    patina(P, 0.45, 504, radius=S * 2)
    col, a = P.render(blur=0.5, shadow_len=s(5), shadow_soft=s(0.8), ao_radius=s(1.6), ao_strength=0.07, exposure=1.1)
    col, a = drop_shadow(col, a, s(1.5), s(2), s(1.6), 0.7)
    save(os.path.join(OUT, f'seal-{state}.png'), col, a)


# ------------------------------------------------------------------ small fittings
def arrows():
    tiles = []
    for direction in (-1, 1):
        for st in ('normal', 'hover', 'down'):
            n, pad = s(ARROW), s(PAD)
            N = n + 2 * pad
            P = Plate(N, N)
            x, y = P.x, P.y
            d = sd_box(x, y, pad, pad, pad + n, pad + n, r=s(2.5), chamfer=s(3))
            m = cover(d)
            P.alpha = m
            u = np.clip(-d / s(3), 0, 1)
            P.H = profile(u, [(0, 0), (0.4, 2.0), (1, 2.6 if st != 'down' else 1.4)]) * S * m
            P.paint_metal(m, BRONZE if st == 'normal' else GOLD, 600, 0.55 if st == 'normal' else 0.35)
            c = N / 2
            tri = tri_mask(N, N, [(c - direction * s(3.5), c - s(5.5)), (c - direction * s(3.5), c + s(5.5)), (c + direction * s(4.5), c)], S * 0.4)
            P.H += ndi.gaussian_filter(tri, S * 0.6) * s(1.6)
            P.paint_metal(np.clip(tri * 1.3, 0, 1), GOLD, 601, 0.2)
            patina(P, 0.3, 602, radius=S * 1.2)
            col, a = P.render(blur=0.4, shadow_len=s(2), shadow_soft=s(0.5), ao_radius=s(1), ao_strength=0.07, exposure=1.1)
            if st != 'down':
                col, a = drop_shadow(col, a, s(1), s(1.4), s(1), 0.6)
            tiles.append((col, a))
    save(os.path.join(OUT, 'arrows.png'), np.concatenate([t[0] for t in tiles], 1), np.concatenate([t[1] for t in tiles], 1))


def bolt_plate():
    bw, bh = s(BOLT[0]), s(BOLT[1])
    P = Plate(bh, bw)
    x, y = P.x, P.y
    d = sd_box(x, y, s(0.5), s(0.5), bw - s(0.5), bh - s(0.5), r=s(2))
    m = cover(d)
    P.alpha = m
    g = fbm(bh, bw, [S * 0.6, S * 2, S * 6], [0.25, 0.35, 0.5], 700)
    P.H = (profile(np.clip(-d / s(2.5), 0, 1), [(0, 0), (1, 2.0)]) * S + g * S * 0.15) * m
    P.paint_metal(m, IRON, 701, 0.75)
    P.A[:] = np.array([0.24, 0.13, 0.07], F32)                  # rust shows where the metal term is weak
    rust = np.clip(0.4 + 0.6 * fbm(bh, bw, [S * 1.5, S * 5], [0.6, 1], 702), 0, 1) * 0.55
    P.metal *= 1 - rust
    for ex in (s(5), bw - s(5)):                                   # screws
        sm = dome(P, ex, bh / 2, s(2.6), IRON, 703, base=2.2, tarnish=0.6)
        slot = cover(np.abs(y - bh / 2) - s(0.35)) * sm
        P.H -= slot * s(1.2)
    sx0, sx1 = s(BOLT_SLOT[0]), s(BOLT_SLOT[1])
    sd_ = sd_box(x, y, sx0, bh / 2 - s(2.4), sx1, bh / 2 + s(2.4), r=s(2.4))
    sk = cover(sd_)
    P.H -= sk * s(2.2)
    P.metal *= 1 - sk
    P.A = P.A * (1 - sk[..., None]) + np.array([0.02, 0.018, 0.015], F32) * sk[..., None]
    patina(P, 0.35, 705, radius=S * 1.5)
    col, a = P.render(blur=0.4, shadow_len=s(3), shadow_soft=s(0.6), ao_radius=s(1.2), ao_strength=0.07, exposure=1.12)
    save(os.path.join(OUT, 'bolt-plate.png'), col, a)


def bolt_knob():
    n, pad = s(BOLT_KNOB), s(PAD)
    N = n + 2 * pad
    P = Plate(N, N)
    x, y = P.x, P.y
    c = N / 2
    km = dome(P, c, c, n / 2, GOLD, 704, base=0.5, tarnish=0.35)
    P.alpha = km
    P.H += cover(np.abs(np.hypot(x - c, y - c) - n * 0.27) - s(0.4)) * km * -s(0.4)
    patina(P, 0.3, 706, radius=S * 1.2)
    col, a = P.render(blur=0.4, shadow_len=s(3), shadow_soft=s(0.6), ao_radius=s(1), ao_strength=0.07, exposure=1.12)
    col, a = drop_shadow(col, a, s(1), s(1.3), s(1), 0.75)
    save(os.path.join(OUT, 'bolt-knob.png'), col, a)


def knob():
    kw, kh, pad = s(KNOB[0]), s(KNOB[1]), s(PAD)
    h, w = kh + 2 * pad, kw + 2 * pad
    P = Plate(h, w)
    x, y = P.x, P.y
    d = sd_box(x, y, pad, pad, pad + kw, pad + kh, r=s(2), chamfer=s(3.2))
    m = cover(d)
    P.alpha = m
    u = np.clip(-d / s(3.5), 0, 1)
    grip = sum(np.exp(-((y - (pad + kh * f)) / (S * 0.45)) ** 2) for f in (0.38, 0.5, 0.62)) * s(0.5)
    P.H = (profile(u, [(0, 0), (0.4, 2.6), (1, 3.4)]) * S - grip) * m
    P.paint_metal(m, GOLD, 800, 0.35)
    patina(P, 0.3, 801, radius=S * 1.2)
    col, a = P.render(blur=0.4, shadow_len=s(3), shadow_soft=s(0.6), ao_radius=s(1), ao_strength=0.07, exposure=1.1)
    col, a = drop_shadow(col, a, s(1.2), s(1.6), s(1.2), 0.7)
    save(os.path.join(OUT, 'knob.png'), col, a)


def gauge(name, colour):
    x0, y0, x1, y1 = L['threat']
    bw, bh = s(x1 - x0 - 4), s(y1 - y0 - 4)
    P = Plate(bh, bw)
    x, y = P.x, P.y
    P.alpha = cover(sd_box(x, y, 0, 0, bw, bh, r=bh / 2))
    t = np.clip(1 - ((y - bh / 2) / (bh / 2)) ** 2, 0, 1)
    marks = sum(np.exp(-((x - bw * k / 10) / (S * 0.5)) ** 2) for k in range(1, 10)) * s(0.6)
    P.H = np.sqrt(t) * bh * 0.45 - marks
    P.paint_gem(P.alpha, colour)
    P.gemcol *= (0.72 + 0.28 * np.clip(fbm(bh, bw, [S * 2, S * 7], [0.5, 1], 900), -1, 1))[..., None]
    murk = np.clip(fbm(bh, bw, [S * 1.5, S * 5], [0.5, 1], 901), 0, 1)        # sediment in old glass
    P.gemcol *= (1 - 0.35 * murk)[..., None]
    P.emit += (np.exp(-((y - bh * 0.62) / (bh * 0.22)) ** 2) * 0.08)[..., None] * np.array(colour, F32) * 1.3
    col, a = P.render(blur=0.4, shadow_len=s(2), shadow_soft=s(0.5), ao_radius=s(1), ao_strength=0.05, exposure=1.0)
    save(os.path.join(OUT, f'gauge-{name}.png'), col, a)


def goldleaf():
    """A gold-leaf texture for the live lettering (used as a text fill)."""
    h, w = s(24), s(160)
    P = Plate(h, w)
    P.alpha[:] = 1
    P.H = fbm(h, w, [S * 0.5, S * 1.5, S * 5], [0.25, 0.35, 0.5], 950) * S * 0.6
    P.paint_metal(np.ones((h, w), F32), ((0.30, 0.20, 0.08), (1.0, 0.86, 0.55)), 951, 0.3)
    col, _ = P.render(blur=0.3, shadow_len=1, ao_radius=S, ao_strength=0.02, exposure=1.15)
    save(os.path.join(OUT, 'goldleaf.png'), col)


WALL = (1600, 1000)                     # w, h in texels; shown blurred and darkened, so it needn't be bigger
WALL_HMAX = 40.0                        # texels of height that 1.0 in the height channel stands for


def _course_rows(rng, h):
    """Courses from top to bottom: (y0, y1, kind). A projecting string course near the top, a plinth at the foot."""
    rows, yy = [('ashlar', -30, 98), ('string', 98, 142)], 142
    while yy < 830:
        hh = int(rng.uniform(112, 150))
        if 830 - (yy + hh) < 90:
            hh = 830 - yy
        rows.append(('ashlar', yy, yy + hh)); yy += hh
    rows.append(('plinth', 830, h + 40))
    return rows


def wall():
    """Dressed-stone wall, written as maps that ui/backdrop.js relights live with the same light model as material.py:
    wall-albedo.jpg (stone colour, no light), wall-normal.png (RG normal, B height), wall-masks.png (R where rain runs,
    G ledges where snow settles, B ambient occlusion). backdrop.jpg is a day-lit render for browsers without WebGL 2."""
    w, h = WALL
    rng = np.random.default_rng(990)
    x, y = grid(h, w)
    H = np.zeros((h, w), F32)
    face = np.zeros((h, w), F32)                  # 1 on stone, 0 in the joints
    tone = np.zeros((h, w, 3), F32)
    under = np.zeros((h, w), F32)                 # undersides of the projecting courses, where stains start
    palette = [(0.30, 0.29, 0.27), (0.32, 0.30, 0.27), (0.29, 0.29, 0.285), (0.31, 0.29, 0.26), (0.28, 0.27, 0.26)]
    m = 4.5                                       # half the joint width
    WX, WY = noise(h, w, 7, 1006) * 2.8, noise(h, w, 7, 1007) * 2.8     # old stones have wandering edges
    for kind, y0, y1 in _course_rows(rng, h):
        base, bevel, wmin, wmax = {'ashlar': (10, 7, 170, 330), 'string': (22, 12, 300, 520), 'plinth': (24, 16, 260, 420)}[kind]
        xx = -rng.uniform(0, 220)
        while xx < w + 20:
            x1 = xx + rng.uniform(wmin, wmax)
            bx0, bx1, by0, by1 = xx + m, x1 - m, y0 + m, y1 - m
            sy0, sy1 = max(int(by0) - 2, 0), min(int(by1) + 3, h)
            sx0, sx1 = max(int(bx0) - 2, 0), min(int(bx1) + 3, w)
            if sy1 > sy0 and sx1 > sx0:
                xs, ys = x[sy0:sy1, sx0:sx1], y[sy0:sy1, sx0:sx1]
                d = sd_box(xs + WX[sy0:sy1, sx0:sx1], ys + WY[sy0:sy1, sx0:sx1], bx0, by0, bx1, by1, chamfer=rng.uniform(2, 12))
                bevel_k = bevel * rng.uniform(0.8, 1.9)          # some stones are worn rounder than others
                u, v = (xs - bx0) / (bx1 - bx0), (ys - by0) / (by1 - by0)
                # rounded arrises, a slight pillow, chipped edges
                bev = np.clip(-d / bevel_k, 0, 1) ** 0.6
                if kind != 'ashlar':                          # a sloping top that sheds water (and holds snow)
                    top = np.clip((ys - by0) / (bevel * 2.2), 0, 1)
                    bev = np.minimum(bev, 0.35 + 0.65 * top)
                pillow = 3.5 * (1 - (0.5 * (2 * u - 1) ** 2 + (2 * v - 1) ** 2) * 0.5)
                seed = int(rng.integers(1 << 30))
                chip = np.clip((noise(*xs.shape, 7, seed) - 0.9) * 1.5, 0, 1) * np.clip(1 - (-d) / 22, 0, 1)
                hb = (base + 6 * bev + pillow) - chip * 8
                inside = cover(d, 1.2)
                H[sy0:sy1, sx0:sx1] = np.maximum(H[sy0:sy1, sx0:sx1], hb * inside)
                face[sy0:sy1, sx0:sx1] = np.maximum(face[sy0:sy1, sx0:sx1], inside)
                c = np.array(palette[int(rng.integers(len(palette)))], F32) * rng.uniform(0.93, 1.05)
                tone[sy0:sy1, sx0:sx1] += (c - tone[sy0:sy1, sx0:sx1]) * inside[..., None]
                if kind != 'ashlar':
                    under[sy0:sy1, sx0:sx1] = np.maximum(under[sy0:sy1, sx0:sx1], inside * (np.abs(ys - by1) < 3))
            xx = x1
    damp = np.clip((y / h - 0.45) / 0.55, 0, 1)                        # rising damp: rougher and darker low down
    H_struct = ndi.gaussian_filter(H, 2.0)                             # the stones' shape, without the grain
    H += face * (fbm(h, w, [1.2, 4, 14], [0.35, 0.6, 1.0], 991) * (0.8 + 1.2 * damp))
    H += (1 - face) * (1.2 + fbm(h, w, [2, 8], [0.4, 0.8], 992))       # mortar, with some washed out
    H -= (1 - face) * np.clip(noise(h, w, 30, 993) - 0.6, 0, 1) * 3
    cr = cracks(h, w, 22, 0.05, 0.22, 994) * face
    H -= cr * 4
    H = np.maximum(H, 0)

    # colour
    big = fbm(h, w, [60, 180], [0.6, 1.0], 995)
    A = tone * (0.88 + 0.07 * big)[..., None] * (0.94 + 0.06 * noise(h, w, 1.5, 996))[..., None]
    mortar = np.array([0.22, 0.21, 0.19], F32) * (0.8 + 0.1 * noise(h, w, 6, 997))[..., None]
    A = A * face[..., None] + mortar * (1 - face)[..., None]
    A *= (1 - 0.35 * cr)[..., None]
    # water stains from the undersides of the projecting courses, and a few from block edges
    edges = np.clip(np.diff(face, axis=0, prepend=0) * -1, 0, 1) * (noise(h, w, 40, 998) > 0.9)
    down = lambda src, n, seed: drips(src[::-1], n, seed, 0.9)[::-1]   # drips() runs upward in image rows; water runs down
    stain = np.clip(2.2 * down(under, 320, 999) + 1.4 * down(edges, 160, 1000), 0, 1)
    A *= (1 - 0.45 * stain)[..., None]
    A *= (1 - 0.25 * damp)[..., None]
    # lime bloom near the joints, low on the wall; moss in joints and on the ledges, mostly at the foot
    near_joint = ndi.gaussian_filter(1 - face, 5)
    bloom = np.clip(near_joint * 2.2 * np.clip(noise(h, w, 25, 1001) + 0.2, 0, 1) * smooth((y / h - 0.4) / 0.3), 0, 1)
    A += (np.array([0.44, 0.43, 0.40], F32) - A) * (0.3 * bloom)[..., None]
    sgy = np.gradient(H_struct, axis=0)
    ledge = smooth(sgy / 0.9) * face
    moss_where = np.clip((1 - face) * 0.8 + ledge, 0, 1) * (0.25 + 0.75 * damp)
    moss = np.clip((noise(h, w, 9, 1002) * 0.6 + noise(h, w, 2.5, 1003) * 0.4 - 0.05) * 1.8, 0, 1) * moss_where
    moss = ndi.gaussian_filter(moss, 0.7)
    A += (np.array([0.13, 0.17, 0.09], F32) * (0.85 + 0.3 * noise(h, w, 1.5, 1004))[..., None] - A) * (0.8 * moss)[..., None]
    H += moss * 1.2

    # maps
    Hs = ndi.gaussian_filter(H, 0.8)
    gy, gx = np.gradient(Hs)
    n = np.dstack([-gx, -gy, np.ones_like(H)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    ao = np.clip(1 - 0.05 * np.maximum(ndi.gaussian_filter(H, 6) - H, 0), 0.25, 1)
    ao *= np.clip(1 - 0.025 * np.maximum(ndi.gaussian_filter(H, 18) - H, 0), 0.4, 1)
    snow = np.clip(smooth(sgy / 0.6) * 1.3, 0, 1)
    snow = ndi.gaussian_filter(snow * np.clip(0.6 + 0.6 * noise(h, w, 3, 1005), 0, 1), 1.0)
    rain = np.clip(stain * 1.3 + (1 - face) * 0.25, 0, 1)
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(np.dstack([u8(n[..., 0] * 0.5 + 0.5), u8(n[..., 1] * 0.5 + 0.5), u8(H / WALL_HMAX)]), 'RGB').save(os.path.join(OUT, 'wall-normal.png'), optimize=True)
    Image.fromarray(np.dstack([u8(rain), u8(snow), u8(ao)]), 'RGB').save(os.path.join(OUT, 'wall-masks.png'), optimize=True)
    save(os.path.join(OUT, 'wall-albedo.jpg'), A, quality=90)

    # fallback: lit by day from the top left, darker toward the edges
    P = Plate(h, w); P.H = H; P.A = A; P.alpha[:] = 1
    col, _ = P.render(light=(-0.55, -0.7, 0.45), shadow_len=24, shadow_soft=3, ao_radius=6, ao_strength=0.05, ambient=0.25)
    u, v = x / w, y / h
    glow = np.exp(-(((u - 0.35) / 0.7) ** 2 + ((v - 0.35) / 0.8) ** 2))
    save(os.path.join(OUT, 'backdrop.jpg'), col * (0.08 + 0.75 * glow)[..., None] * np.array([1.05, 0.9, 0.72], F32), quality=85)


# ------------------------------------------------------------------ positions for the page
def write_layout():
    r = [f'.panel {{ width: {W}px; height: {H_}px; }}']
    def box(sel, b): r.append(f'{sel} {{ left: {b[0]}px; top: {b[1]}px; width: {b[2]-b[0]}px; height: {b[3]-b[1]}px; }}')
    for i in range(len(LOCS)):
        box(f'.key.k{i}', key_box(i))
        r.append(f'.key.k{i}::before {{ background-position: 0 -{i * (KEY[1] + 2 * PAD)}px; }}')
    r.append(f'.key::before {{ background-size: {KEY[0] + 2 * PAD}px {len(LOCS) * (KEY[1] + 2 * PAD)}px; }}')
    for (yy, xs), first in ((L['time'], 0), (L['weather'], 4)):
        for j, xx in enumerate(xs):
            i = first + j
            box(f'.sock.s{i}', (xx, yy, xx + SOCK, yy + SOCK))
            r.append(f'.sock.s{i}::before {{ background-position: -{i * (SOCK + 2 * PAD)}px 0; }}')
    r.append(f'.sock::before {{ background-size: {len(ICONS) * (SOCK + 2 * PAD)}px {SOCK + 2 * PAD}px; }}')
    for k in ('varL', 'varField', 'varR', 'threat', 'eerie', 'volume', 'bolt'):
        box('.' + k, L[k])
    cx, cy, rr = L['seal']
    box('.seal', (cx - rr, cy - rr, cx + rr, cy + rr))
    r.append(f'.arrow::before {{ background-size: {6 * (ARROW + 2 * PAD)}px {ARROW + 2 * PAD}px; }}')
    r.append(f'.knob {{ width: {KNOB[0]}px; height: {KNOB[1]}px; }}')
    r.append(f'.bolt .slide {{ width: {BOLT_KNOB}px; height: {BOLT_KNOB}px; top: {(BOLT[1] - BOLT_KNOB) / 2}px; '
             f'--from: {BOLT_SLOT[0] + 0.5}px; --to: {BOLT_SLOT[1] - BOLT_KNOB - 0.5}px; }}')
    open(os.path.join(OUT, '..', 'layout.css'), 'w').write('/* written by tools/ui-lab/slate2.py */\n' + '\n'.join(r) + '\n')


def gauges():
    gauge('threat', (0.74, 0.07, 0.05)); gauge('eerie', (0.40, 0.20, 0.74))


PIECES = {'panel': panel, 'keys': keys, 'sockets': sockets, 'seal': lambda: (seal('play'), seal('pause')),
          'arrows': arrows, 'bolt': lambda: (bolt_plate(), bolt_knob()), 'knob': knob, 'gauges': gauges,
          'goldleaf': goldleaf, 'wall': wall, 'layout': write_layout}
if __name__ == '__main__':
    for name in sys.argv[1:] or PIECES:
        PIECES[name]()
        print('rendered', name, flush=True)
