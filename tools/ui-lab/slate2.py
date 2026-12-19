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
SHELTER_R = 13                          # the round recess each shelter icon sits in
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
    'bolt': (368, 284, 432, 306),
    'seal': (260, 302, 33),
    'labels': [('LOCATION', 28, 42, 'l'), ('VARIANT', 28, 196, 'l'), ('TIME OF DAY', 276, 42, 'l'),
               ('WEATHER', 276, 104, 'l'), ('THREAT', 276, 166, 'l'), ('EERINESS', 276, 204, 'l'),
               ('VOLUME', 28, 277, 'l'), ('SHELTER', 400, 264, 'c')],
    'shelter': [('outdoors', 345, 295, 'OUT'), ('indoors', 455, 295, 'IN')],   # icons by the bolt: centre x, y, caption
    'shelterCap': 318,                  # the captions' centre line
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


GLOW = {'gems': False}                  # set by listen_sprites(): the panel's garnets lit from within
LIGHT = {'dir': None}                   # set by candle_sprites(): render the panel lit from another direction
LAST = {}                               # the last panel's Plate, for its metal mask


def gem(P, cx, cy, r, colour, collet_ramp=GOLD, seed=0):
    dome(P, cx, cy, r, collet_ramp, seed)
    rg = r * 0.6
    mg = cover(sd_circle(P.x, P.y, cx, cy, rg))
    tg = np.clip(1 - ((P.x - cx) ** 2 + (P.y - cy) ** 2) / rg ** 2, 0, 1)
    P.H = P.H * (1 - mg) + (np.sqrt(tg) * rg * 0.9 + r * 0.42 + s(2)) * mg
    P.paint_gem(mg, colour)
    if GLOW['gems']:                     # a light inside the stone: brightest at its heart, deep red at its rim
        heart = (tg ** 1.5)[..., None]
        P.emit += mg[..., None] * (np.array([0.55, 0.05, 0.03], F32) * 0.6 + np.array([1.0, 0.35, 0.18], F32) * heart * 0.9)


def cut_edge(mask, width):
    """A thin ring just outside the letters: the shadowed wall of the cut."""
    grown = np.clip(ndi.gaussian_filter(mask, width) * 2.2, 0, 1)
    return np.clip(grown - mask, 0, 1)


WORN_GOLD = ((0.26, 0.17, 0.06), (0.82, 0.64, 0.34))   # dull old gold: rims, and a label that isn't chosen
DARK_BRONZE = ((0.07, 0.05, 0.03), (0.30, 0.22, 0.12))  # a label that's out of use: tarnished, the leaf nearly gone
# Under the leaf of lettering that must read: barely duller than the gold on top, so wear shows as texture and every
# stroke stays one colour (user test 2026-12-15: blotchy, tarnished lettering was hard to read).
UNDER_LEAF = ((0.40, 0.28, 0.11), (0.96, 0.85, 0.57))
UNDER_WORN_GOLD = ((0.23, 0.15, 0.05), (0.77, 0.59, 0.31))
LETTER_TARNISH = 0.1                    # tarnish mottling on readable lettering (0.35 on other metal)


def engrave(P, mask, depth, seed, infill=GOLD, wear=0.3, grime=0.75, edge=0.0, level=0.35, glow=0.0, base=None,
            tarnish=0.35):
    """Cut lettering into the surface and lay gold leaf in the cut; some leaf has worn away.
    level: how far the metal fills the cut back up. Near 1 keeps the cut walls from shading thin strokes.
    glow: a flat base brightness for the metal, so strokes that face away from the light stay readable.
    base: a metal ramp under the leaf. Where the leaf has worn off it shows instead of bare stone,
          so every letter keeps its whole shape.
    tarnish: how much the leaf is mottled darker; the base gets a little less."""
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
        P.paint_metal(np.clip(mask * 1.3, 0, 1), base, seed + 2, tarnish * 0.7)
        P.H += mask * depth * level * 0.9
        if glow:
            P.emit += (ndi.gaussian_filter(mask, S * 0.15) * glow * 0.85)[..., None] * np.array(base[0], F32)
        P.H += fill * depth * level * 0.1
    else:
        P.H += fill * depth * level
    P.paint_metal(np.clip(fill * 1.3, 0, 1), infill, seed + 1, tarnish)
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

    ivy(P, IVY, S, S, 1210)


def ivy(P, paths, pos, size, seed, shade=1.0, autumn=True):
    """Ivy: stems along each path, then leaves stamped along them. pos: plate pixels per path unit. size: plate pixels
    per CSS px of leaf (the panel uses S for both; the wall behind it has bigger leaves on bigger stones).
    shade: how bright and green the leaves are (the wall's ivy is dimmer and duller). autumn: a few orange leaves."""
    h, w = P.h, P.w
    rng = np.random.default_rng(seed)
    big, r = 2, size / pos                       # r: path units per leaf unit
    stem_img, leaf_img, tone_img, vein_img = (Image.new('L', (w * big, h * big), 0) for _ in range(4))
    ds, dl, dt, dv = (ImageDraw.Draw(i) for i in (stem_img, leaf_img, tone_img, vein_img))
    for path in paths:
        pts = np.array(path, F32)
        # resample the path smoothly
        t = np.linspace(0, 1, len(pts))
        tt = np.linspace(0, 1, 60)
        sm = np.stack([np.interp(tt, t, pts[:, 0]), np.interp(tt, t, pts[:, 1])], 1)
        sm = ndi.gaussian_filter1d(sm, 2, axis=0, mode='nearest')
        ds.line([(px * pos * big, py * pos * big) for px, py in sm], fill=255, width=int(size * big * 1.1), joint='curve')
        seg = np.cumsum(np.r_[0, np.hypot(*np.diff(sm, axis=0).T)])
        side = 1
        for dist in np.arange(4 * r, seg[-1], 9 * r):
            k = np.searchsorted(seg, dist)
            k = min(k, len(sm) - 2)
            (px, py), (qx, qy) = sm[k], sm[k + 1]
            ang = np.arctan2(qy - py, qx - px) + side * np.radians(rng.uniform(55, 95))
            side = -side
            lsz = rng.uniform(6.5, 9.5) * (0.7 + 0.3 * (1 - dist / seg[-1])) * r
            stalk = lsz * 0.45
            bx, by = px + np.cos(ang) * stalk, py + np.sin(ang) * stalk
            ds.line([(px * pos * big, py * pos * big), (bx * pos * big, by * pos * big)], fill=255, width=int(size * big * 0.5))
            rot = ang - np.pi / 2
            ca, sa_ = np.cos(rot), np.sin(rot)
            poly = [((bx + (lx * ca - ly * sa_) * lsz) * pos * big, (by + (lx * sa_ + ly * ca) * lsz) * pos * big) for lx, ly in IVY_LEAF]
            tone = int(rng.uniform(60, 255))
            dl.polygon(poly, fill=255)
            dt.polygon(poly, fill=tone)
            tip = ((bx + (-sa_) * lsz * 0.85) * pos * big, (by + ca * lsz * 0.85) * pos * big)
            dv.line([(bx * pos * big, by * pos * big), tip], fill=255, width=max(1, int(size * big * 0.3)))
    down = lambda im: ndi.gaussian_filter(np.asarray(im.resize((w, h), Image.LANCZOS), F32) / 255, size * 0.25)
    stem, leaf, tone, vein = down(stem_img), down(leaf_img), down(tone_img), down(vein_img) * down(leaf_img)
    tone = np.where(leaf > 0.05, tone / np.maximum(leaf, 0.05), 0)
    body = np.clip(leaf * 1.2, 0, 1)
    dome_ = ndi.gaussian_filter(np.sqrt(np.clip(ndi.distance_transform_edt(leaf > 0.5) / (size * 3), 0, 1)), size * 0.4)
    base = ndi.maximum_filter(P.H, size=int(size * 5)) + size * 0.8
    H_leaf = base + dome_ * size * 1.3 - vein * size * 0.25
    H_stem = base + size * 0.5
    st = np.clip(stem * 1.4, 0, 1) * (1 - body)
    P.H = P.H * (1 - body) + H_leaf * body
    P.H = P.H * (1 - st) + H_stem * st
    dark, light = np.array([0.08, 0.17, 0.05], F32), np.array([0.22, 0.35, 0.10], F32)
    lcol = dark + (light - dark) * tone[..., None]
    if shade != 1.0:                             # dimmer, and partway to grey
        g = lcol.mean(-1, keepdims=True)
        lcol = (g + (lcol - g) * shade) * shade
    autumn_col = (tone > 0.93)[..., None] * np.array([0.30, 0.22, 0.06], F32)
    lcol = np.where(tone[..., None] > (0.93 if autumn else 9), autumn_col, lcol) + vein[..., None] * np.array([0.08, 0.08, 0.03], F32)
    scol = np.array([0.16, 0.12, 0.07], F32)
    for m, c in ((body, lcol), (st, scol)):
        P.A = P.A * (1 - m[..., None]) + c * m[..., None]
        P.metal *= 1 - m
        P.gem *= 1 - m
        P.gloss = P.gloss * (1 - m) + 28 * m
        P.spec = P.spec * (1 - m) + 0.22 * m
        P.alpha = np.maximum(P.alpha, m)
    return body, st


# ------------------------------------------------------------------ the panel
def panel(shelter=None, out='panel.png'):
    """The panel. shelter: the state of each shelter icon, 'lit', 'dim' (the default, baked into the panel) or
    'worn'; shelter_icons() crops the other states out as sprites."""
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
    bx0, by0, bx1, by1 = L['bolt']           # the bolt in its own notch, a thin worn-gold rim around it
    recess(P, sd_box(x, y, s(bx0 - 2), s(by0 - 2), s(bx1 + 2), s(by1 + 2), r=s(3)), s(1.6), s(1), 0.55, 225, 0.4)
    rb = sd_box(x, y, s(bx0 - 2), s(by0 - 2), s(bx1 + 2), s(by1 + 2), r=s(3))
    rim = cover(np.abs(rb) - s(0.9))
    P.H = P.H * (1 - rim) + np.sqrt(np.clip(1 - (rb / s(0.9)) ** 2, 0, 1)) * s(1.1) * rim
    P.paint_metal(rim, WORN_GOLD, 227, 0.6)
    for (_, icx, icy, _) in L['shelter']:       # a round, gold-rimmed recess for each shelter icon
        recess(P, sd_circle(x, y, s(icx), s(icy), s(SHELTER_R - 0.6)), s(1.4), s(1), 0.6)
        rr_ = sd_circle(x, y, s(icx), s(icy), s(SHELTER_R))
        rim = cover(np.abs(rr_) - s(0.9))
        P.H = P.H * (1 - rim) + (np.sqrt(np.clip(1 - (rr_ / s(0.9)) ** 2, 0, 1)) * s(1.1)) * rim
        P.paint_metal(rim, WORN_GOLD, 226, 0.55)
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
    gilt = np.zeros((h, w), F32)         # the gilded parts, for the chips in their gilding below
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
        gilt = np.maximum(gilt, cmk)
        P.alpha = np.maximum(P.alpha, cmk)
        gem(P, ccx, ccy, s(7), (0.58, 0.04, 0.06), GOLD, 261)
    for (bx, by) in [(BAND / 2, H_ / 2), (W - BAND / 2, H_ / 2), (W / 2, H_ - BAND / 2)]:
        gilt = np.maximum(gilt, dome(P, s(bx), s(by), s(4.2), GOLD, 262))
    # small rivets along the frame's inner step, between the corner pieces, the studs and the title plaque
    for (rx, ry) in frame_rivets():
        dome(P, s(rx), s(ry), s(1.5), BRONZE, 263, base=5.4, tarnish=0.5)

    # title plaque: gilt, riveted, with the name cut in and filled with black enamel
    tx0, ty0, tx1, ty1 = [s(v) for v in L['title']]
    dt = sd_box(x, y, tx0, ty0, tx1, ty1, chamfer=s(8))
    tm = cover(dt)
    ut = np.clip(-dt / s(4.5), 0, 1)
    P.H = P.H * (1 - tm) + (s(7) + profile(ut, [(0, 0), (0.25, 2.4), (0.55, 3.1), (0.8, 2.3), (1, 1.9)]) * S + wear * 0.5) * tm
    P.paint_metal(tm, GOLD, 270, 0.45)
    gilt = np.maximum(gilt, tm)
    for ex in (tx0 + s(9), tx1 - s(9)):
        dome(P, ex, (ty0 + ty1) / 2, s(2.2), BRONZE, 271, base=9.5)
    txt = text_mask(h, w, 'SOUNDSCAPE', TITLE_FONT, s(15.5), (tx0 + tx1) / 2, (ty0 + ty1) / 2 + s(0.8), tracking=s(2.6))
    P.H -= txt * s(1.6)
    P.metal *= 1 - txt * 0.9
    P.A = P.A * (1 - txt[..., None]) + np.array([0.04, 0.03, 0.025], F32) * txt[..., None]

    # chips in the gilding: small flakes where the gold has come away and the darker bronze shows
    chips = smooth((fbm(h, w, [S * 0.5, S * 1.6], [0.5, 1], 272) - 0.95) / 0.25) * gilt
    chips *= np.clip(0.4 + fbm(h, w, [s(8)], [1], 273), 0, 1)            # in some places more than others
    P.H -= chips * s(0.3)
    P.paint_metal(chips, DARK_BRONZE, 274, 0.6)

    # an old inscription in an unknown script just inside the frame: cut into the stone, its gilding nearly gone
    insc = inscription(h, w)
    engrave(P, insc, s(0.45), 275, infill=WORN_GOLD, wear=0.7, grime=0.6, edge=0.5, level=0.6, glow=0.1, base=DARK_BRONZE)

    # engraved labels in clean gold leaf (the weathering below is kept off them)
    lettering = np.zeros((h, w), F32)
    for i, (word, lx_, ly_, al) in enumerate(L['labels']):
        small = word in ('OUTDOORS', 'INDOORS')
        m = text_mask(h, w, word, LABEL_FONT, s(9.0 if small else 10.0), s(lx_), s(ly_), tracking=s(0.6 if small else 1.1), align=al)
        engrave(P, m, s(0.3), 280 + i * 3, infill=LEAF, wear=0.22, grime=0.0, edge=0.9, level=0.85, glow=0.8, base=UNDER_LEAF,
                tarnish=LETTER_TARNISH)
        lettering = np.maximum(lettering, m)
    # the shelter icons, cut and gilded like the labels: lit (the chosen side), dim (the other), worn (can't be chosen)
    for j, (name, cx, cy, cap) in enumerate(L['shelter']):
        state = (shelter or {}).get(name, 'dim')
        look = {'lit': dict(infill=LEAF, wear=0.22, glow=0.8, base=UNDER_LEAF, tarnish=LETTER_TARNISH),
                'dim': dict(infill=WORN_GOLD, wear=0.12, glow=0.3, base=UNDER_WORN_GOLD, tarnish=LETTER_TARNISH),
                'worn': dict(infill=WORN_GOLD, wear=0.8, glow=0.2, base=DARK_BRONZE)}[state]
        m = shelter_mask(name)
        engrave(P, m, s(0.4), 330 + j * 3, grime=0.0, edge=0.9, level=0.85, **look)
        # its caption, small: when dim it keeps a little more of its gold than the icon, so it still reads
        cm_ = text_mask(h, w, cap, LABEL_FONT, s(8.5), s(cx), s(L['shelterCap']), tracking=s(0.9))
        if state == 'dim':
            look = dict(look, wear=0.04, glow=0.55)
        engrave(P, cm_, s(0.3), 340 + j * 3, grime=0.0, edge=0.9, level=0.85, **look)
        lettering = np.maximum(lettering, np.maximum(m, cm_))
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
    # fine old scratches in the stone itself, pale where they've cut through the dark surface
    ss = line_mask(h, w, 140, (s(4), s(22)), S * 0.3, 295, region=stone) * (1 - keep_clear)
    P.H -= ss * s(0.25)
    P.A = P.A * (1 - 0.35 * ss[..., None]) + np.array([0.46, 0.46, 0.45], F32) * (0.35 * ss)[..., None]
    metal_before = P.metal.copy()
    patina(P, 1.6, 293, radius=S * 3)
    P.metal = np.maximum(P.metal, metal_before * keep_clear)        # no verdigris in the lettering
    vegetation(P, keep_clear)

    kw = {'light': LIGHT['dir']} if LIGHT['dir'] else {}
    col, a = P.render(blur=0.6, shadow_len=s(8), shadow_soft=s(1), ao_radius=s(2.2), ao_strength=0.07, exposure=1.12,
                      falloff=0.5, **kw)
    LAST['P'] = P
    if out:
        save(os.path.join(OUT, out), col, a)
    return col, a


GEMS = [(16, 16, 10), (W - 16, 16, 10), (16, H_ - 16, 10), (W - 16, H_ - 16, 10), (W // 2, 241, 8)]   # x, y, half box


def listen_sprites():
    """The panel's garnets lit from within, cut from one more render of the panel. The page fades them in with the
    sound, and flares the centre one when Play is pressed."""
    def lit(**kw):                       # one render with these parts lit
        GLOW.update(kw)
        try:
            return panel(out=None)
        finally:
            GLOW.update(gems=False)
    col, a = lit(gems=True)
    for i, (gx, gy, r) in enumerate(GEMS):
        sl = (slice(s(gy - r), s(gy + r)), slice(s(gx - r), s(gx + r)))
        save(os.path.join(OUT, f'gem-lit-{i}.png'), col[sl], a[sl])


CANDLE = {'left': (-0.80, -0.50, 0.50), 'up': (-0.25, -0.88, 0.55)}   # the light swayed left and swayed up


def candle_sprites():
    """The panel's glints when the candle light sways: what each swayed light adds over the usual one, mostly on the
    metal (the gilding catches the light, the stone barely changes). Black where nothing changes; the page adds them
    over the panel (screen) as the light flickers."""
    base, a = panel(out=None)
    metal = np.clip(LAST['P'].metal + LAST['P'].gem, 0, 1)
    for name, d in CANDLE.items():
        LIGHT['dir'] = d
        try:
            col, _ = panel(out=None)
        finally:
            LIGHT['dir'] = None
        g = np.clip(col - base, 0, None) @ np.array([0.3, 0.59, 0.11], F32)          # how much brighter, not its colour
        g = g * (0.25 + 0.75 * metal) * a
        g = g[..., None] * np.array([1.0, 0.82, 0.58], F32)                           # in the candle's warm light
        img = Image.fromarray((np.clip(g * 2.5, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
        img.save(os.path.join(OUT, f'glint-{name}.jpg'), quality=86, optimize=True)


def frame_rivets():
    """Rivet positions (CSS px) on the frame's inner step: every 30 px or so, away from the corner pieces, the
    studs halfway along the sides and the title plaque."""
    t = BAND * 0.8                       # the inner step, measured from the outer edge
    out = []
    for x_ in np.arange(48, W - 47, 30.0):
        if abs(x_ - W / 2) > 14:
            out.append((x_, H_ - t))
        if not (L['title'][0] - 10 < x_ < L['title'][2] + 10):
            out.append((x_, t))
    for y_ in np.arange(48, H_ - 47, 30.0):
        if abs(y_ - H_ / 2) > 14:
            out += [(t, y_), (W - t, y_)]
    return out


INSCRIPTION = [('h', 46, 176, 24), ('h', 344, 474, 24),        # flanking the title
               ('h', 46, 214, 345), ('h', 306, 474, 345),      # along the bottom, either side of the seal
               ('v', 60, 166, 19), ('v', 200, 300, 19),        # up the left side, either side of the stud
               ('v', 60, 166, W - 19), ('v', 200, 300, W - 19)]  # and the right


def inscription(h, w):
    """Lines of invented runes in the stone just inside the frame (a mask over the whole panel): flanking the title,
    along the bottom and up both sides. Each rune is a stave with two or three straight branches, drawn from a fixed
    seed, so the text is the same on every render. On the sides the runes stand upright, one under the other."""
    rng = np.random.default_rng(1800)
    img = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(img)
    rh, rw, gap = s(6.2), s(3.6), s(2.4)
    pts = [(gx, gy) for gx in (0, 0.5, 1) for gy in (0, 1 / 3, 2 / 3, 1)]

    def rune(left, top):
        P_ = lambda p: (left + p[0] * rw, top + p[1] * rh)
        stave = rng.choice([0, 0.5, 1]) if rng.random() < 0.3 else 0.5
        d.line([P_((stave, 0)), P_((stave, 1))], fill=255, width=int(S * 0.8))
        for _ in range(rng.integers(2, 4)):
            a, b = rng.choice(len(pts), 2, replace=False)
            if pts[a][0] != pts[b][0]:
                d.line([P_(pts[a]), P_(pts[b])], fill=255, width=int(S * 0.7))

    def dot(cx, cy):
        d.ellipse([cx - s(0.5), cy - s(0.5), cx + s(0.5), cy + s(0.5)], fill=255)

    for (kind, a0, a1, c) in INSCRIPTION:
        pos, end = s(a0), s(a1)
        step = (rw if kind == 'h' else rh) + gap
        while pos + step - gap < end:
            if rng.random() < 0.13:                                   # a word break: a small dot
                if kind == 'h':
                    dot(pos + rw * 0.5, s(c))
                else:
                    dot(s(c), pos + rh * 0.4)
                pos += (rw if kind == 'h' else rh) * 0.8 + gap
                continue
            if kind == 'h':
                rune(pos, s(c) - rh / 2)
            else:
                rune(s(c) - rw / 2, pos)
            pos += step
    return np.asarray(img, F32) / 255


def shelter_mask(name):
    """The icon's mask over the whole panel."""
    cx, cy = next((x_, y_) for n_, x_, y_, _ in L['shelter'] if n_ == name)
    n = s(SOCK)
    m = np.zeros((s(H_), s(W)), F32)
    x0, y0 = s(cx) - n // 2, s(cy) - n // 2
    m[y0:y0 + n, x0:x0 + n] = rough_cut(glyph(n, draw_shelter(name)), 1700 if name == 'outdoors' else 1710)
    return m


def shelter_box(name):
    """The CSS box around a shelter icon and its caption (it stops short of the bolt and the tray's edge)."""
    cx, cy = next((x_, y_) for n_, x_, y_, _ in L['shelter'] if n_ == name)
    return (cx - 15, cy - 15, cx + 15, L['shelterCap'] + 6)


def shelter_icons():
    """The shelter icons lit and worn, shown over the panel (which has them dim). Each state is cut from its own
    render of the whole panel, so the stone around the icons matches to the pixel."""
    for state in ('lit', 'worn'):
        col, a = panel(shelter={'outdoors': state, 'indoors': state}, out=None)
        for name, *_ in L['shelter']:
            x0, y0, x1, y1 = shelter_box(name)
            sl = (slice(s(y0), s(y1)), slice(s(x0), s(x1)))
            save(os.path.join(OUT, f'shelter-{name}-{state}.png'), col[sl], a[sl])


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
        engrave(P, t, s(0.35), 340 + i, infill=LEAF, wear=0.15, grime=0.1, edge=0.85, level=0.8, glow=0.7, base=UNDER_LEAF,
                tarnish=LETTER_TARNISH)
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


def draw_shelter(name):
    """The shelter icons, cut like small woodcuts rather than drawn like UI symbols: irregular, with the inner lines cut
    out of the shape. Same canvas as draw_icon (one socket's size); one unit v is about a CSS px."""
    def fn(d, k):
        n = SOCK * S * k
        c = n / 2
        v = S * k * 0.8                 # drawn a little smaller than the sockets: it sits in a rimmed recess
        rng = np.random.default_rng(1500 if name == 'outdoors' else 1600)
        P_ = lambda x_, y_: (c + x_ * v, c + y_ * v)
        def disc(x_, y_, r): d.ellipse([c + (x_ - r) * v, c + (y_ - r) * v, c + (x_ + r) * v, c + (y_ + r) * v], fill=255)
        def cut(pts, wd): d.line([P_(*p) for p in pts], fill=0, width=max(1, int(wd * v)), joint='curve')
        def limb(pts, w0, w1):                       # a tapering branch, as a chain of overlapping discs
            pts = np.array(pts, F32)
            t = np.linspace(0, 1, len(pts)); tt = np.linspace(0, 1, 40)
            xs, ys = np.interp(tt, t, pts[:, 0]), np.interp(tt, t, pts[:, 1])
            for x_, y_, f in zip(xs, ys, tt):
                disc(x_, y_, (w0 + (w1 - w0) * f) / 2)
        if name == 'outdoors':
            # a wind-bent oak: a broad, lumpy crown of separate clumps, limbs showing below it, a flared trunk
            clumps = [(-6.6, -2.2, 2.7), (-4.2, -5.6, 3.0), (-0.6, -7.4, 3.1), (3.4, -6.4, 3.0), (6.4, -3.4, 2.6),
                      (-2.6, -2.4, 2.6), (1.6, -3.0, 2.8), (4.6, -0.8, 2.0), (-5.0, -0.2, 1.7)]
            for (x_, y_, r) in clumps:
                disc(x_ + rng.normal(0, 0.15), y_ + rng.normal(0, 0.15), r)
            # the scalloped undersides of the clumps, cut in like woodcut foliage
            for (x_, y_, r) in clumps[:7]:
                a0 = rng.uniform(20, 40)
                d.arc([c + (x_ - r * 0.8) * v, c + (y_ - r * 0.55) * v, c + (x_ + r * 0.8) * v, c + (y_ + r * 0.75) * v],
                      a0, 180 - a0 + rng.uniform(-10, 10), fill=0, width=max(1, int(0.55 * v)))
            # the gaps in the crown where the limbs show
            d.polygon([P_(-3.6, 0.2), P_(-1.2, -1.6), P_(0.6, 0.4)], fill=0)
            d.polygon([P_(1.8, 0.0), P_(3.6, -1.4), P_(4.8, 0.8)], fill=0)
            limb([(0.2, 3.6), (-1.4, 0.8), (-3.6, -1.2)], 1.5, 0.7)
            limb([(0.4, 3.4), (1.8, 0.6), (3.8, -0.4)], 1.4, 0.6)
            limb([(0.0, 5.0), (-0.3, 2.0), (0.3, -1.0)], 1.7, 0.8)
            # the trunk, flaring into roots, leaning a little with the wind
            d.polygon([P_(-0.9, 1.6), P_(1.0, 1.4), P_(1.3, 5.6), P_(2.6, 7.4), P_(3.8, 8.0), P_(0.8, 7.8), P_(0.0, 8.2),
                       P_(-1.0, 7.7), P_(-3.4, 8.1), P_(-2.0, 7.2), P_(-1.3, 5.6)], fill=255)
            cut([(0.1, 2.6), (0.3, 4.6), (0.0, 6.4)], 0.45)                 # a crack in the bark
            # the ground: a low mound with tufts of grass
            d.polygon([P_(-9.0, 9.2), P_(-6.0, 8.0), P_(-2.0, 7.6), P_(2.0, 7.6), P_(6.0, 8.1), P_(9.0, 9.2)], fill=255)
            for gx in (-7.2, -5.8, 5.6, 7.0):
                for dx in (-0.6, 0, 0.6):
                    d.line([P_(gx + dx * 0.4, 8.4), P_(gx + dx * 1.4, 6.8 + abs(dx) * 0.8)], fill=255, width=max(1, int(0.45 * v)))
        elif name == 'indoors':
            # a round-arched stone doorway: wedge-shaped arch stones with a keystone, coursed jambs, a plank door
            cy0, ro, ri = -0.8, 8.6, 5.6                  # the arch's centre and its outer and inner radius
            d.pieslice([c - ro * v, c + (cy0 - ro) * v, c + ro * v, c + (cy0 + ro) * v], 180, 360, fill=255)
            d.rectangle([c - ro * v, c + cy0 * v, c + ro * v, c + 9.2 * v], fill=255)
            # the opening, then the door inside it, a hair smaller, so a dark gap rings it
            d.pieslice([c - ri * v, c + (cy0 - ri) * v, c + ri * v, c + (cy0 + ri) * v], 180, 360, fill=0)
            d.rectangle([c - ri * v, c + cy0 * v, c + ri * v, c + 9.2 * v], fill=0)
            rd = ri - 1.2                                 # a clear dark ring between the arch and the door
            d.pieslice([c - rd * v, c + (cy0 - rd) * v, c + rd * v, c + (cy0 + rd) * v], 180, 360, fill=255)
            d.rectangle([c - rd * v, c + cy0 * v, c + rd * v, c + 9.2 * v], fill=255)
            # the joints between the arch stones, cut wide enough to survive the gilding; the keystone stands proud
            for ang in (205, 240, 300, 335):
                a = np.radians(ang + rng.normal(0, 2))
                cut([(np.cos(a) * (ri - 0.2), cy0 + np.sin(a) * (ri - 0.2)), (np.cos(a) * (ro + 0.5), cy0 + np.sin(a) * (ro + 0.5))], 1.0)
            d.polygon([P_(-1.7, cy0 - ro - 1.0), P_(1.7, cy0 - ro - 1.0), P_(1.15, cy0 - ri - 0.1), P_(-1.15, cy0 - ri - 0.1)], fill=255)
            cut([(-1.7, cy0 - ro - 1.0), (-1.15, cy0 - ri - 0.1)], 0.9)
            cut([(1.7, cy0 - ro - 1.0), (1.15, cy0 - ri - 0.1)], 0.9)
            # the jambs, in two courses
            for jy in (2.4, 6.0):
                cut([(-ro - 0.3, jy), (-ri + 0.2, jy + 0.15)], 0.9)
                cut([(ri - 0.2, jy + 0.1), (ro + 0.3, jy - 0.05)], 0.9)
            # the door: two planks and an iron ring
            cut([(0.1, cy0 - rd + 0.6), (-0.1, 9.2)], 0.8)
            d.ellipse([c + 1.5 * v, c + 3.8 * v, c + 3.5 * v, c + 5.8 * v], outline=0, width=max(1, int(0.75 * v)))
            # the threshold step
            d.rectangle([c - (ro + 0.8) * v, c + 9.2 * v, c + (ro + 0.8) * v, c + 10.2 * v], fill=255)
    return fn


def rough_cut(m, seed):
    """Hand-cut edges: warp a glyph mask a little and let the edges wander, so no line is ruler-straight."""
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    dx, dy = noise(h, w, S * 1.2, seed) * S * 0.22, noise(h, w, S * 1.2, seed + 1) * S * 0.22
    m = ndi.map_coordinates(m, [yy + dy, xx + dx], order=1, mode='constant')
    edge = np.clip(4 * m * (1 - m) * 2, 0, 1)                # only the edges wander; no specks on the bare stone
    return np.clip((m - 0.5 + 0.12 * noise(h, w, S * 0.5, seed + 2) * edge) / 0.3 + 0.5, 0, 1) * (m > 0.02)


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


FLOW_TILE = 128                         # CSS px: the width of one tile of the living gauges' texture


def gauge_flows():
    """The living insides of the two glass gauges, as light that the page slides along inside the glass: slow veins of
    molten metal for Threat, soft curls of mist for Eeriness. Tileable left to right; written as plain RGBA, added
    (screen) over the gauge's own picture."""
    h, w = s(6), s(FLOW_TILE)
    yy = np.linspace(-1, 1, h, dtype=F32)[:, None]
    body = np.clip(1 - yy ** 2, 0, 1) ** 0.6                     # fades toward the glass's top and bottom
    rng = np.random.default_rng

    def tile_noise(sy, sx, seed):
        n = rng(seed).standard_normal((h, w)).astype(F32)
        n = ndi.gaussian_filter(n, (sy, sx), mode='wrap')
        return n / (n.std() + 1e-6)

    # Threat: thin bright veins along the flow, where two slow fields cross zero; hottest at their cores
    v1, v2 = tile_noise(S * 0.9, S * 9, 950), tile_noise(S * 0.7, S * 5, 951)
    veins = np.exp(-(v1 / 0.28) ** 2) * 0.8 + np.exp(-(v2 / 0.22) ** 2) * 0.5
    heat = np.clip(veins * body * (0.6 + 0.4 * tile_noise(S * 2, S * 14, 952)), 0, 1)
    rgb = np.stack([np.ones_like(heat), 0.42 + 0.45 * heat, 0.10 + 0.25 * heat ** 2], -1)
    Image.fromarray((np.dstack([rgb, heat[..., None] * 0.95]) * 255).astype(np.uint8), 'RGBA').save(
        os.path.join(OUT, 'gauge-threat-flow.png'), optimize=True)

    # Eeriness: soft pale curls, broad and slow
    m1 = tile_noise(S * 1.6, S * 10, 960)
    curls = np.clip((m1 - 0.2) / 1.4, 0, 1) ** 1.5 * body
    rgb = np.stack([0.80 + 0 * curls, 0.70 + 0.12 * curls, 1.0 + 0 * curls], -1)
    Image.fromarray((np.dstack([rgb, curls[..., None] * 0.75]) * 255).astype(np.uint8), 'RGBA').save(
        os.path.join(OUT, 'gauge-eerie-flow.png'), optimize=True)


def goldleaf():
    """A gold-leaf texture for the live lettering (used as a text fill)."""
    h, w = s(24), s(160)
    P = Plate(h, w)
    P.alpha[:] = 1
    P.H = fbm(h, w, [S * 0.5, S * 1.5, S * 5], [0.25, 0.35, 0.5], 950) * S * 0.6
    P.paint_metal(np.ones((h, w), F32), ((0.30, 0.20, 0.08), (1.0, 0.86, 0.55)), 951, LETTER_TARNISH)
    col, _ = P.render(blur=0.3, shadow_len=1, ao_radius=S, ao_strength=0.02, exposure=1.15)
    save(os.path.join(OUT, 'goldleaf.png'), col)


WALL = (1600, 1000)                     # w, h in texels; shown blurred and darkened, so it needn't be bigger
WALL_HMAX = 30.0                        # texels of height that 1.0 in the height channel stands for
WALL_IVY = [   # stems in wall texels, kept to the edges and out of the panel's way (it covers about x 475-1105, y 280-730)
    [(150, -20), (160, 60), (140, 140), (170, 230), (150, 320), (175, 400), (160, 470)],     # hanging, left of the panel
    [(160, 60), (220, 90), (280, 80), (330, 110)],                                           # a branch along a joint
    [(-10, 1000), (40, 940), (30, 870), (70, 800), (60, 740)],                               # creeping up from the foot
    [(1620, 30), (1560, 50), (1500, 40), (1450, 70), (1420, 140), (1430, 220)],              # top right, in the dark
    [(1300, 1010), (1330, 950), (1310, 880), (1350, 820)],                                   # bottom right
]


def wall():
    """The dark dressed stone behind the panel (the first backdrop(), same seeds), written as maps that ui/backdrop.js
    relights live with the same light model as material.py: wall-albedo.jpg (stone colour, no light), wall-normal.jpg
    (RG normal, B height), wall-masks.jpg (R the joints, where rain runs; G the stones' top edges, where frost settles;
    B ambient occlusion). backdrop.jpg is the wall lit as it always was, for browsers without WebGL 2; the shader's
    default scene matches it."""
    w, h = WALL
    P = Plate(h, w)
    x, y = P.x, P.y
    bh_, rng = 120, np.random.default_rng(980)
    row = np.floor(y / bh_)
    offs = rng.uniform(0, 220, 64)[row.astype(int) % 64]
    col_ = np.floor((x + offs) / 250)
    lx, ly = (x + offs) - col_ * 250, y - row * bh_
    edge = np.minimum(np.minimum(lx, 250 - lx), np.minimum(ly, bh_ - ly))
    mortar = smooth((edge + fbm(h, w, [3, 10, 30], [0.8, 1.6, 3], 981) * 3 - 6) / 14)    # 1 on the stone, 0 in the joints
    P.H = mortar * (14 + fbm(h, w, [2, 7, 25, 60], [0.5, 1.0, 1.6, 2.2], 982) * 1.4)
    P.A = np.array([0.27, 0.26, 0.25], F32) * (0.75 + 0.06 * fbm(h, w, [40], [1], 983)[..., None]) * (0.5 + 0.5 * mortar)[..., None]
    P.alpha[:] = 1

    # a little moss in the joints, more of it low down, and a few stems of ivy (they don't change with the scene)
    joint = 1 - mortar
    patch = np.clip(0.5 + 0.5 * fbm(h, w, [20, 60, 150], [0.5, 0.8, 1], 985), 0, 1)
    moss = smooth(((1.1 * joint + 0.25) * patch * (0.3 + 0.9 * y / h) - 0.55) / 0.2)
    fuzz = fbm(h, w, [1.5, 4], [0.6, 0.6], 986)
    mcol = np.array([0.09, 0.115, 0.05], F32) * (0.8 + 0.3 * np.clip(fuzz, -1, 1))[..., None]
    P.A = P.A * (1 - moss[..., None] * 0.6) + mcol * (moss[..., None] * 0.6)
    P.H += moss * (0.8 + fuzz * 0.4)
    leaves, stems = ivy(P, WALL_IVY, 1, 4.6, 987, shade=0.85, autumn=False)
    H = P.H

    # maps, made the way Plate.render() sees the wall (no blur, ao_radius 6, ao_strength 0.04)
    gy, gx = np.gradient(H)
    n = np.dstack([-gx, -gy, np.ones_like(H)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    ao = np.clip(1 - 0.04 * np.maximum(ndi.gaussian_filter(H, 6) - H, 0), 0.25, 1)
    ao *= np.clip(1 - 0.02 * np.maximum(ndi.gaussian_filter(H, 18) - H, 0), 0.4, 1)
    sgy = np.gradient(ndi.gaussian_filter(H, 2.0), axis=0)
    snow = np.clip(smooth(sgy / 0.6) * 1.3, 0, 1) * mortar
    snow = ndi.gaussian_filter(snow * np.clip(0.6 + 0.6 * noise(h, w, 3, 984), 0, 1), 1.0)
    rain = np.clip((1 - mortar) * 1.2, 0, 1) * (1 - leaves)
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    keep = dict(quality=92, subsampling=0, optimize=True)          # shown blurred: JPEG doesn't show
    Image.fromarray(np.dstack([u8(n[..., 0] * 0.5 + 0.5), u8(n[..., 1] * 0.5 + 0.5), u8(H / WALL_HMAX)]), 'RGB').save(os.path.join(OUT, 'wall-normal.jpg'), **keep)
    Image.fromarray(np.dstack([u8(rain), u8(snow), u8(ao)]), 'RGB').save(os.path.join(OUT, 'wall-masks.jpg'), **keep)
    save(os.path.join(OUT, 'wall-albedo.jpg'), P.A, quality=92)

    # fallback, exactly as before: lit from the left, a warm torch glow from the upper left
    col, _ = P.render(light=(-0.8, -0.5, 0.45), shadow_len=12, shadow_soft=3, ao_radius=6, ao_strength=0.04, ambient=0.18)
    u, v = x / w, y / h
    torch = np.exp(-(((u - 0.1) / 0.6) ** 2 + ((v - 0.3) / 0.7) ** 2))
    col = col * ((0.04 + 1.0 * torch)[..., None] * np.array([1.1, 0.78, 0.52], F32)) * 0.8
    save(os.path.join(OUT, 'backdrop.jpg'), col, quality=85)


# ------------------------------------------------------------------ candles
# A small cluster of old candles standing on the frame's top edge at the upper left, the side the panel's light comes
# from. They have burned for a long time: they lean, bulge and taper, their tops have slumped, wax has run down their
# sides in beads and pooled round their feet, fusing them together, and it hangs over the frame's edge in one soft
# sheet that sags into drips (no straight edge anywhere: on 2026-12-19 a flat underside and thin runs looked like legs).
# Each candle, in CSS px: x of its foot, radius, height above the ledge, lean (x per y: + leans right), depth (how far
# it stands out toward you, so the front ones shade those behind), lit, seed. The page lays the flames (flame()) on
# the lit wicks; they burn from the moment it loads.
LEDGE = 1.2                              # the frame's top edge, where the wax sits
# Groups along the top edge, left to right. The big cluster stands at the upper left; smaller groups and a lone
# candle are spaced out along the edge, clear of the title plaque, the corner pieces and the ivy at the top right.
CANDLE_GROUPS = [
    dict(seed=1500, candles=[(72.5, 3.8, 8.5, -0.04, 0.2, False, 22), (79.0, 4.9, 32.0, 0.03, 0.7, True, 21),
                             (89.5, 4.3, 22.0, 0.08, 1.1, True, 23), (66.0, 4.0, 13.5, -0.07, 1.5, True, 24),
                             (59.5, 3.1, 4.5, -0.05, 1.3, False, 26), (96.5, 3.4, 6.5, 0.1, 2.4, False, 25)]),
    dict(seed=1600, candles=[(151.0, 3.4, 20.0, 0.07, 0.6, True, 35)]),
    dict(seed=1700, candles=[(404.0, 4.0, 22.0, -0.06, 0.8, True, 41), (413.5, 3.4, 12.5, 0.07, 1.5, True, 42),
                             (396.5, 2.9, 5.5, -0.1, 1.6, False, 43)]),
]
WAX = (0.70, 0.58, 0.38)                 # old wax: smoked and dusty, warm, darker than the gold leaf
FLAME = (7, 16)                          # a flame's box, CSS px, for a candle of radius 3.4; its base sits on the wick
FLAME_BASE = 0.8                         # how far down the box the flame's base is


def _candle_shape(c):
    """The random parts of one candle's shape, the same every time: knots for its outline and how its top slumped."""
    cx, r, ht, lean, z, lit, seed = c
    rng = np.random.default_rng(seed)
    side = rng.choice([-1, 1])                                   # the side its top has slumped toward
    return dict(rng=rng, side=side, slump=rng.uniform(0.25, 0.6), notch=rng.uniform(-0.5, 0.5),
                left=rng.uniform(0, 1, 40), right=rng.uniform(0, 1, 40), girth=rng.uniform(-1, 1, 10))


def _wick(c):
    """Where a candle's wick stands (CSS px on the panel): its foot in the melt pool."""
    cx, r, ht, lean, z, lit, seed = c
    g = _candle_shape(c)
    return cx + lean * ht + 0.15 * g['side'], LEDGE - ht + r * 0.18 + 0.6


def candle_wicks():
    """Each lit candle's flame, in every group (CSS px on the panel): the tip of its wick, and the flame's size
    (bigger candles burn bigger flames)."""
    return [(_wick(c)[0] + 0.25, _wick(c)[1] - 2.2, float(np.clip(c[1] / 3.4, 0.85, 1.3)))
            for g in CANDLE_GROUPS for c in g['candles'] if c[5]]


def candle_box(g):
    """A group's picture on the panel (CSS px): round its candles, from above its tallest to the end of its drips."""
    cs = g['candles']
    return (int(min(c[0] - c[1] for c in cs) - 7), int(LEDGE - max(c[2] for c in cs) - 5),
            int(max(c[0] + c[1] for c in cs) + 8), 18)


def candles(gi):
    """One group of candles as a picture (candles-<gi>.png), burning: the flames light the wax from inside near the
    top (wax is translucent: thin edges and the melt pools glow most) and warm the wax around them."""
    G = CANDLE_GROUPS[gi]
    CANDLES, sb = G['candles'], G['seed']
    X0, Y0, X1, Y1 = candle_box(G)
    h, w = s(Y1 - Y0), s(X1 - X0)
    P = Plate(h, w)
    x, y = P.x, P.y
    X = lambda v: s(v - X0)              # CSS px on the panel -> plate pixels
    Y = lambda v: s(v - Y0)
    base = Y(LEDGE)
    mott = fbm(h, w, [S * 0.5, S * 1.6, S * 5], [0.3, 0.5, 0.6], sb)
    Hs, A, alpha = np.zeros((h, w), F32), np.zeros((h, w, 3), F32), np.zeros((h, w), F32)
    glow = np.zeros((h, w), F32)

    def put(Hn, mn, An, k=s(1.1)):
        """Lay a part over what's there: in front where it stands further out, melted into it at the seam."""
        nonlocal Hs, A, alpha
        sm = np.maximum(Hs, Hn) + np.maximum(k - np.abs(Hs - Hn), 0) ** 2 / (4 * k)
        Hm = np.where(alpha > 0.02, sm, Hn)
        front = mn * np.clip((Hn - Hs) / s(0.5) + 0.5, 0, 1)
        front = np.maximum(front, mn * (1 - alpha))
        Hs = Hs * (1 - mn) + Hm * mn
        A = A * (1 - front[..., None]) + An * front[..., None]
        alpha = np.maximum(alpha, mn)
        return front

    def run(xs, y0, length, width, seed, outward=0.0, beads=0.25):
        """A run of wax: a ridge wandering down from (xs, y0), swelling into beads where it paused, ending in a drop.
        Returns its distance (negative inside) and its local half width."""
        rng = np.random.default_rng(seed)
        n = max(6, int(length / S * 2.2))
        t = np.linspace(0, 1, n)
        px = xs + np.cumsum(rng.normal(0, 0.16, n)) * S + outward * t ** 1.5
        py = y0 + t * length
        rad = width * (1 - 0.25 * t) * (1 + beads * np.clip(rng.normal(0, 1, n), -0.5, 1.6))
        rad[-1] = width * rng.uniform(1.15, 1.5)                     # the drop where it stopped
        py[-1] -= rad[-1] * 0.5
        d = np.full((h, w), 1e9, F32)
        rr = np.zeros((h, w), F32)
        for Xc, Yc, R in zip(px, py, rad):
            dd = np.hypot(x - Xc, (y - Yc) * 0.85) - R
            closer = dd < d
            d, rr = np.where(closer, dd, d), np.where(closer, R, rr)
        return d, rr

    # the wax pooled on the ledge: lumps heaped round each candle's foot and run together
    rng = np.random.default_rng(sb + 2)
    span = (min(c[0] - c[1] for c in CANDLES) - 0.5, max(c[0] + c[1] for c in CANDLES) + 1.5)
    wide = span[1] - span[0]
    smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
    md = np.full((h, w), 1e9, F32)
    domes = np.zeros((h, w), F32)                            # each lump's own roundness
    # lumps on the ledge: x, half width, height above it
    lumps = [(c[0] + rng.normal(0, 0.6), c[1] * 1.5, 1.6 + 0.07 * c[2]) for c in CANDLES]
    lumps += [(rng.uniform(span[0] + 2, span[1] - 2), rng.uniform(1.2, 3.2), rng.uniform(0.6, 1.8)) for _ in range(int(wide / 6))]
    for (lx, rx, up) in lumps:
        ly = base - s(rng.uniform(-0.2, 1.0))                    # not all at the same height: no shelf line
        dl = (np.hypot((x - X(lx)) / s(rx), (y - ly) / s(up + 0.8)) - 1) * s(min(rx, 1.5))
        md = smin(md, dl, s(1.3))
        q = 1 - ((x - X(lx)) / s(rx)) ** 2 - ((y - ly) / s(up + 1.6)) ** 2
        domes = np.maximum(domes, np.sqrt(np.clip(q, 0, 1)) * s(min(up, 1.6)))
    # the drape: where the wax ran over the edge it hangs down the frame in one sheet, its lower edge a row of rounded
    # tongues, long and short, some ending in the drop that gathered there
    px_ = x / S + X0
    # the sheet: thicker here, thinner there
    hang = 1.0 + 2.2 * np.clip(0.5 + 0.5 * np.interp(px_, np.linspace(span[0], span[1], 9), rng.normal(0, 0.8, 9)), 0, 1)
    hang = ndi.gaussian_filter1d(hang, S * 1.5, axis=1)
    # runs out of it, wide where they leave the sheet and narrowing to a drop; and a few broad, short sags
    runs_ = [(rng.uniform(span[0] + 3, span[1] - 3), rng.uniform(0.9, 1.4), rng.uniform(5, 10)) for _ in range(max(1, round(wide / 14)))]
    runs_ += [(rng.uniform(span[0] + 2, span[1] - 2), rng.uniform(2.0, 3.2), rng.uniform(3.2, 5)) for _ in range(max(1, round(wide / 14)))]
    for (tx, tw, tl) in runs_:                               # x, width, length (CSS px)
        lobe = tl * np.exp(-np.abs((px_ - tx) / tw) ** 1.6)
        hang = np.log(np.exp(hang * 2) + np.exp(lobe * 2)) / 2          # a soft maximum: they run together
        if tl > 5:                                           # the drop at the end of a long run
            md = smin(md, np.hypot(x - X(tx), (y - base - s(tl - 0.9)) * 0.9) - s(0.95), s(1.0))
    ends = smooth(np.minimum(px_ - span[0], span[1] - px_) / 2.5)
    hang = hang * ends
    dd = (y - base - s(hang)) * 0.8                          # below the lower edge: outside
    dd = np.maximum(dd, base - s(0.6) - y)
    dd = np.maximum(dd, np.maximum(X(span[0]) - x, x - X(span[1])))
    md = smin(md, dd, s(1.4))
    md = md + noise(h, w, S * 1.2, sb + 4) * S * 0.12
    mm = cover(md, 1.2)
    inside = ndi.distance_transform_edt(mm > 0.5).astype(F32)
    # a sheet of wax: rounded over at its edges and flat across its face, like a curtain (a face that swells to a
    # ridge along its middle reads as a hard line), with the lumps' own domes on top and slow, uneven swells
    edge = np.sqrt(np.clip(inside / s(1.3), 0, 1)) * s(1.5)
    swell = fbm(h, w, [S * 2, S * 5], [0.5, 0.8], sb + 5) * S * 0.3
    H_m = (s(1.0) + edge + ndi.gaussian_filter(domes, S * 0.6) + swell) * mm
    A_m = np.array(WAX, F32) * 0.86 * (1 + 0.04 * mott)[..., None]   # the mound: the oldest, dustiest wax
    put(H_m, mm, A_m)

    # the candles, back to front
    for c in sorted(CANDLES, key=lambda c: c[4]):
        cx, r, ht, lean, z, lit_, seed = c
        g = _candle_shape(c)
        rng = g['rng']
        R, top0 = s(r), base - s(ht)
        tt = np.clip((base - y) / s(ht), 0, 1)                       # 0 at its foot, 1 at its top
        axis = X(cx) + lean * (base - y)
        # its outline: thicker at the foot where wax has built up, wavy, beaded where runs set on its sides
        girth = np.interp(tt, np.linspace(0, 1, 10), g['girth'])
        rad = R * (1 + 0.07 * girth) * (1 + 0.28 * (1 - tt) ** 3)
        bead = lambda kn: np.clip(ndi.gaussian_filter1d(kn, 1.6) - 0.5, 0, None) * 1.2
        rl = rad + R * np.interp(tt, np.linspace(0, 1, 40), bead(g['left'])) * 0.3
        rr = rad + R * np.interp(tt, np.linspace(0, 1, 40), bead(g['right'])) * 0.3
        u = (x - axis) / np.where(x < axis, rl, rr)
        # its top has slumped: low on one side where the wall gave way, a notch where the wax ran over
        uu = np.clip(u, -1.2, 1.2)
        ytop = top0 + R * (g['slump'] * (g['side'] * uu + 1) * 0.6 * (0.7 + 0.3 * uu ** 2)
                           + 0.15 * np.exp(-((uu - g['notch']) / 0.5) ** 2) + 0.1 * uu ** 2)
        rc = s(min(1.6, r * 0.4))                                    # its shoulders, rounded by the heat
        shoulder = np.sqrt(1 - (1 - np.clip((y - ytop) / rc, 0, 1)) ** 2)
        d = np.maximum((np.abs(u) - shoulder) * np.minimum(rl, rr), np.maximum(ytop - y, y - base - s(0.5)))
        m = cover(d, 0.9)
        across = np.sqrt(np.clip(1 - u ** 2, 0, 1))
        roll = np.sqrt(1 - (1 - np.clip((y - ytop) / s(r * 0.5), 0, 1)) ** 2)     # the rim, rounded by melting
        Hc = s(z) + R * (0.9 + 0.1 * girth) * across * (0.2 + 0.8 * roll)
        # the melt pool in the top, seen a little from above
        wx, wy = _wick(c)
        pool = np.exp(-(((x - X(wx)) / (0.6 * R)) ** 2 + ((y - Y(wy) + s(0.3)) / s(r * 0.22)) ** 2) ** 1.5) * m
        Hc -= pool * s(0.8)
        # runs from the rim, several of them; those near the edge bulge out of the outline
        Hr, mr = np.zeros_like(Hc), np.zeros_like(Hc)
        for k in range(2 + rng.integers(0, 3)):
            f = np.clip(rng.normal(0, 0.6), -1.05, 1.05)
            if rng.uniform() < 0.4:
                f = g['side'] * rng.uniform(0.4, 1.05)             # more on the side that slumped
            xs = X(cx) + lean * s(ht) + f * R
            y0 = top0 + R * g['slump'] * (g['side'] * f + 1) * 0.6 + s(0.5)
            length = rng.uniform(0.45, 1.0) * (base - y0)
            width = s(rng.uniform(0.6, 1.0))
            dd, rd = run(xs, y0, length, width, seed * 31 + k, -lean * length + np.sign(f) * s(0.6) * max(0, abs(f) - 0.7), beads=0.1)
            dd = np.maximum(dd, ytop - s(0.4) - y)
            mk = cover(dd, 0.9)
            Hk = s(z) + R * 0.9 * np.sqrt(np.clip(1 - np.clip(u, -1.3, 1.3) ** 2 / 1.69, 0, 1)) \
                + np.sqrt(np.clip(-dd / rd, 0, 1)) * rd * 0.85
            Hr = np.where(mk > 0.02, np.maximum(Hr, Hk), Hr)            # full height to its very edge: no pits
            mr = np.maximum(mr, mk)
        Hc = np.where(mr > 0.02, np.where(m > 0.5, np.maximum(Hc, Hr), Hr), Hc)
        mc = np.maximum(m, mr)
        # a run that wandered off the edge is still joined to the candle: fill the slits between them
        closed = ndi.grey_closing(mc, size=(3, 7))
        gap = np.clip(closed - mc, 0, 1)
        Hc = np.where(gap > 0.02, np.maximum(Hc, ndi.grey_closing(Hc, size=(3, 7))), Hc)
        mc = np.maximum(mc, closed)
        # its foot sinks into the wax round it: no cut line where it stands
        sink = base - s(0.6 + rng.uniform(0, 1.8)) + s(0.8) * np.sin(x / s(1.3) + seed)
        mc = mc * smooth((sink - y) / s(1.6))
        # the wick: charred and bent; a dead one lies over in its pool
        wm = cover(sd_segment(x, y, X(wx), Y(wy) + s(0.4), X(wx) + s(0.25 if lit_ else 1.3),
                              Y(wy) - s(2.2 if lit_ else 0.9)) - s(0.4 if lit_ else 0.36), 0.8)
        Hc = np.maximum(Hc, (s(z) + R * 0.75) * wm)
        mc = np.maximum(mc, wm)
        # colour: each candle a little different; smoked at the rim, dustier low down, fresher wax in the runs
        tone = np.array(WAX, F32) * rng.uniform(0.9, 1.06) * np.array([1, rng.uniform(0.97, 1.02), rng.uniform(0.92, 1.06)], F32)
        soot = np.exp(-np.clip(y - ytop, 0, None) / s(1.4)) * 0.3 * (1 - pool)
        Ac = tone * (1 - 0.16 * (1 - tt) - soot + 0.03 * mott)[..., None]
        Ac = Ac + (mr * (1 - m * 0.5))[..., None] * tone * 0.07
        Ac = Ac * (1 - wm[..., None]) + np.array([0.05, 0.04, 0.035], F32) * wm[..., None]
        front = put(Hc, mc, Ac)
        if lit_:
            # the flame's light in the wax: strongest at the rim and the pool, through thin wax, fading down
            # (the top few px of the candle, most at the rim and in the pool, through the thin edges)
            fx, fy = X(wx), Y(wy) - s(3.5)
            dist = np.hypot((x - fx) * 1.15, y - fy)
            thin = 1 - np.clip((Hc - s(z)) / R, 0, 1)
            depth = np.clip(y - ytop, 0, None)
            near = np.exp(-depth / s(3.2)) * (0.45 + 0.55 * thin) * np.exp(-np.abs(x - fx) / s(r * 1.8)) + pool
            glow = np.maximum(glow * (1 - front), near * front)
            glow = np.maximum(glow, np.exp(-dist / s(4.5)) * 0.25 * alpha)   # a little on the wax nearby

    P.H, P.A, P.alpha = Hs, A, alpha
    P.gloss[:] = 14                      # wax: a soft, broad sheen, not a hard highlight
    P.spec[:] = 0.3
    P.emit += A * np.array([0.06, 0.04, 0.02], F32)                  # light scattered inside the wax: no dead shadows
    gl = np.clip(glow, 0, 1.2)[..., None]                            # they always burn
    P.A = P.A * (1 + gl * np.array([0.25, 0.08, -0.15], F32))       # warmer where the flame shines through
    P.emit += gl * np.array([1.0, 0.5, 0.14], F32) * 0.85 * alpha[..., None]
    u = ((X0 + X1) / 2) / W                                          # the panel's light falloff here (panel())
    fall = 1 + 0.5 * (0.35 - 0.55 * u) - 0.5 * 0.6 * ((u - 0.45) ** 2 + 0.4 ** 2)
    col, a = P.render(blur=0.7, shadow_len=s(8), shadow_soft=s(1), ao_radius=s(2.2), ao_strength=0.07, ambient=0.24,
                      exposure=1.12 * fall)
    # a contact shadow on the frame below the ledge only: above it there's only the far wall, which the page's own
    # drop shadow covers
    sh = ndi.shift(ndi.gaussian_filter(a, s(1.0)), (s(0.6), s(0.4)), order=1) * 0.35
    sh *= smooth((y - Y(0.3)) / s(0.8))
    out_a = a + sh * (1 - a)
    col = col * (a / np.maximum(out_a, 1e-4))[..., None]
    save(os.path.join(OUT, f'candles-{gi}.png'), col, out_a)
    return col, out_a

def flame():
    """One small candle flame: a soft teardrop, white-gold at its heart, orange at its edge, a little blue at its
    base. The page sways and flickers it."""
    fw, fh = s(FLAME[0]), s(FLAME[1])
    k = 2                                    # drawn twice as fine, then reduced: a smooth edge
    H, W_ = fh * k, fw * k
    y, x = np.mgrid[0:H, 0:W_].astype(F32) + 0.5
    cx, by = W_ / 2, H * FLAME_BASE
    v = np.clip((by - y) / (H * 0.68), -0.5, 1)               # 0 at the base, 1 at the tip
    hw = W_ * 0.2 * np.where(v < 0.25, np.sqrt(np.clip((v + 0.12) / 0.37, 0, 1)), ((1 - v) / 0.75) ** 1.15)
    f = np.abs(x - cx) / np.maximum(hw, 1e-3)
    body = np.clip(1 - f, 0, 1) * (v > -0.12) * (v < 1)
    body = ndi.gaussian_filter(body, k * 0.9)
    core = np.clip(1 - np.hypot((x - cx) / (W_ * 0.09), (y - (by - H * 0.18)) / (H * 0.17)), 0, 1)
    core = ndi.gaussian_filter(core, k * 0.8)
    blue = np.exp(-(((y - by + H * 0.04) / (H * 0.05)) ** 2)) * np.exp(-((x - cx) / (W_ * 0.15)) ** 2) * 0.6
    blue *= 1 - np.clip(core * 3, 0, 1)
    edge = np.clip(body * 2.5, 0, 1)
    col = (np.array([0.95, 0.42, 0.10], F32) * (1 - body[..., None]) +
           np.array([1.0, 0.76, 0.36], F32) * body[..., None])
    col = col * (1 - core[..., None]) + np.array([1.0, 0.96, 0.84], F32) * core[..., None]
    a = np.clip(edge * 0.95 + core, 0, 1)
    col = col * (1 - blue[..., None] * 0.7) + np.array([0.30, 0.42, 0.95], F32) * blue[..., None] * 0.7
    a = np.maximum(a, blue * 0.35)
    # a faint warm halo round it: the light in the air
    halo = np.exp(-(((x - cx) / (W_ * 0.42)) ** 2 + ((y - by + H * 0.25) / (H * 0.42)) ** 2)) * 0.16
    a_out = a + halo * (1 - a)
    col = (col * a[..., None] + np.array([1.0, 0.6, 0.25], F32) * (halo * (1 - a))[..., None]) / np.maximum(a_out, 1e-4)[..., None]
    rgba = np.dstack([np.clip(col, 0, 1), np.clip(a_out, 0, 1)])
    img = Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').resize((fw, fh), Image.LANCZOS)
    img.save(os.path.join(OUT, 'flame.png'), optimize=True)


FLAME_FPS = 15                           # the flames move in steps, like the sprite fires of the old games this
                                         # panel is modelled on: 15 poses a second, every flame on the same beat


def flame_keyframes():
    """The flames' movement as CSS keyframes, one pose per frame (the page holds each: step-end). Flicker: three
    seamless 2 s loops of small changes in height, width, lean and brightness. Gust and gale: what the weather adds
    outdoors, a slow bend now and then (stronger and more often in a gale)."""
    out = []
    def loop(n, seed, harmonics=4):
        rng = np.random.default_rng(seed)
        t = np.arange(n + 1) / n
        f = sum(rng.normal(0, 1 / k ** 0.6) * np.sin(2 * np.pi * (k * t + rng.uniform())) for k in range(1, harmonics + 1))
        return f / (np.abs(f).max() + 1e-6)
    def frames(name, n, pose):
        kf = ' '.join(f'{100 * j / n:.3f}% {{ {pose(j)} }}' for j in range(n + 1))
        out.append(f'@keyframes {name} {{ {kf} }}')
    n = 2 * FLAME_FPS
    for v in range(3):
        sy, sx, sk, op = (loop(n, 1600 + 10 * v + q, 6) for q in range(4))
        frames(f'flicker{v}', n, lambda j: f'transform: scale({1 - 0.5 * 0.045 * sy[j] + 0.012 * sx[j]:.3f}, '
                                            f'{1 + 0.045 * sy[j]:.3f}) skewX({1.8 * sk[j]:.2f}deg); opacity: {0.95 + 0.05 * op[j]:.3f}')
    for name, secs, strength, every in (('gust', 6, 7, 0.45), ('gale', 4, 12, 0.85)):
        n = secs * FLAME_FPS
        t = np.arange(n + 1) / n
        rng = np.random.default_rng(1650 + secs)
        bend = np.clip(loop(n, 1660 + secs, 3) * 0.5 + 0.5 + every - 0.9, 0, 1)        # mostly calm, now and then a gust
        bend = bend * (0.85 + 0.15 * loop(n, 1670 + secs, 8))
        frames(name, n, lambda j: f'transform: skewX({strength * bend[j]:.2f}deg) scaleY({1 - 0.16 * bend[j] * strength / 12:.3f})')
    return out


LIGHT_TOP = 120                          # how far down the panel the candles' light reaches (CSS px)


def candle_lights():
    """Where the candles' light comes from (CSS px on the panel): each flame's middle, and its strength."""
    return [(wx, wy - 5 * k, k) for wx, wy, k in candle_wicks()]


def candle_light():
    """The candles' light on the panel: the frame and its gilding near them as the six flames light them, on top of
    the panel's usual light (candlelight.webp, the top LIGHT_TOP px). Lit like everything else, from the panel's own
    height maps: each flame is a small warm point light just in front of the frame's top edge, so the upward-facing
    bevels, the rope's ridges and the title plaque's rim catch it, with the shadows the relief casts. The picture is
    the lit panel where the light adds something and clear elsewhere (alpha: how much it adds), so the page can fade
    it over the panel at any strength (index.html, by the time of day) without a blend mode. The candles' own wax is
    left out: it's already lit from inside.
    And the dark the light leaves (candle-dark.png): far from the candles the panel falls a little darker, which the
    page shows at night, when the candles are the panel's main light. Soft, at a third of the size."""
    base, a = panel(out=None)
    P = LAST['P']
    rows = s(LIGHT_TOP)
    H = P.H[:rows + s(4)]
    gy, gx = np.gradient(H)
    nx, ny = -gx, -gy
    ln = np.sqrt(nx * nx + ny * ny + 1)
    nx, ny, nz = nx / ln, ny / ln, 1 / ln
    h, w = H.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    zl = float(H[:s(5)].max()) + s(4)                 # the flames stand just in front of the frame's top edge
    metal, gem = P.metal[:h], P.gem[:h]
    lite = P.ramp[:h, :, 1, :]
    add = np.zeros((h, w, 3), F32)
    for lx, ly, k in candle_lights():
        vx, vy, vz = s(lx) - xx, s(ly) - yy, zl - H
        d = np.sqrt(vx * vx + vy * vy + vz * vz) + 1e-3
        Lx, Ly, Lz = vx / d, vy / d, vz / d
        diff = np.clip(nx * Lx + ny * Ly + nz * Lz, 0, 1)
        # the relief's shadows, marched toward the flame over the height field
        lxy = np.sqrt(Lx * Lx + Ly * Ly) + 1e-6
        dx, dy, rise = Lx / lxy, Ly / lxy, Lz / lxy
        occ = np.zeros_like(H)
        for j in range(1, 17):
            st = j * S * 0.75
            hs = ndi.map_coordinates(H, [yy + dy * st, xx + dx * st], order=1, mode='nearest')
            occ = np.maximum(occ, hs - H - st * rise)
        shadow = 1 - 0.8 * np.clip(occ / 3.0, 0, 1)
        hx, hy, hz = Lx, Ly, Lz + 1
        hn = np.sqrt(hx * hx + hy * hy + hz * hz)
        spec = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0, 1) ** P.gloss[:h] * P.spec[:h]
        dc = d / S                                     # CSS px
        de = np.sqrt(dc * dc + 8 ** 2)                 # never quite at the flame: no hot spot right under it
        fall = k / (1 + (de / 30) ** 2) * np.clip(1 - dc / 120, 0, 1) ** 2
        stone = P.A[:h] * diff[..., None]
        gold = lite * (0.35 * diff)[..., None] + (spec * 0.8)[..., None] * (0.5 + 0.5 * lite)
        m = metal[..., None]
        add += (stone * (1 - m) + gold * m) * (shadow * fall)[..., None]
    # strong enough to warm the stone a hand's width down; where it would burn out (the frame's top right beside a
    # flame was a hard pale band) it rolls off softly instead, to at most CMAX
    add *= 18
    lum = add.max(-1, keepdims=True) + 1e-6
    add = add / lum * CMAX * (1 - np.exp(-lum / CMAX))
    add *= np.array([1.0, 0.70, 0.40], F32)              # the candles' warm light
    add *= (1 - gem)[..., None]

    # the candles' wax, already lit: left out
    wax = np.zeros((h, w), F32)
    for gi, g in enumerate(CANDLE_GROUPS):
        x0, y0, x1, y1 = candle_box(g)
        im = Image.open(os.path.join(OUT, f'candles-{gi}.png')).resize((s(x1 - x0), s(y1 - y0)), Image.LANCZOS)
        ca = np.asarray(im, F32)[..., 3] / 255
        r0, r1 = s(y0), s(y1)
        top = max(0, -r0)
        wax[max(r0, 0):r1, s(x0):s(x1)] = np.maximum(wax[max(r0, 0):r1, s(x0):s(x1)], ca[top:top + r1 - max(r0, 0)])
    wax = ndi.grey_dilation(wax, size=(3, 3))

    add, base_, a_ = add[:rows], base[:rows], a[:rows] * (1 - wax[:rows])
    al = np.clip((add @ np.array([0.3, 0.59, 0.11], F32)) * 10, 0, 1) * a_
    col = np.clip(base_ + add / np.maximum(al, 1e-3)[..., None] * a_[..., None], 0, 1)
    col = np.where(al[..., None] > 1e-3, col, base_)
    rgb = to_srgb8(col)
    img = Image.fromarray(np.dstack([rgb, (al * 255 + 0.5).astype(np.uint8)]), 'RGBA')
    img.save(os.path.join(OUT, 'candlelight.webp'), quality=90, method=6)

    # the dark: how far each point is from the light (a soft nearest flame), as a dimming of up to DARK
    lo = 3
    hh, ww = H_ * lo // 3, W * lo // 3
    yy, xx = np.mgrid[0:hh, 0:ww].astype(F32) * 3 / lo
    e = sum(k * np.exp(-np.hypot(xx - lx, yy - ly) / 70) for lx, ly, k in candle_lights())
    dist = -70 * np.log(e + 1e-9)
    dark = DARK * np.clip((dist - 50) / 300, 0, 1) ** 1.3
    pa = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((ww, hh), Image.BOX), F32) / 255
    Image.fromarray(np.dstack([np.zeros((hh, ww, 3), np.uint8), (dark * pa * 255 + 0.5).astype(np.uint8)]),
                    'RGBA').save(os.path.join(OUT, 'candle-dark.png'), optimize=True)


DARK = 0.24                                # how much darker the panel's far corners fall at night
CMAX = 0.52                                # the most the candles' light adds to any point (linear)


def candle_pieces():
    for gi in range(len(CANDLE_GROUPS)):
        candles(gi)
    flame()


# ------------------------------------------------------------------ positions for the page
def write_layout():
    r = [f'.panel {{ width: {W}px; height: {H_}px; }}']
    n = lambda v: f'{round(v, 2):g}'
    def box(sel, b): r.append(f'{sel} {{ left: {n(b[0])}px; top: {n(b[1])}px; width: {n(b[2]-b[0])}px; height: {n(b[3]-b[1])}px; }}')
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
    for name, *_ in L['shelter']:
        box(f'.shelter-{name}', shelter_box(name))
    cx, cy, rr = L['seal']
    box('.seal', (cx - rr, cy - rr, cx + rr, cy + rr))
    for i, (gx, gy, gr) in enumerate(GEMS):
        box(f'.gemlight.g{i}', (gx - gr, gy - gr, gx + gr, gy + gr))
    # the candles: each group's picture, and each flame's box (its base on the wick)
    for gi, g in enumerate(CANDLE_GROUPS):
        box(f'.candles.c{gi}', candle_box(g))
        r.append(f'.candles.c{gi} {{ background-image: url(img/candles-{gi}.png); }}')
    box('.candlelight', (0, 0, W, LIGHT_TOP))
    wicks = candle_wicks()
    rng = np.random.default_rng(1590)
    for i, (wx, wy, k) in enumerate(wicks):
        fw, fh = FLAME[0] * k, FLAME[1] * k
        fx, fy = wx - fw / 2, wy - fh * FLAME_BASE
        box(f'.flame.f{i}', tuple(round(v, 2) for v in (fx, fy, fx + fw, fy + fh)))
        # each flame its own flicker, started at a different frame (always a whole frame, so they all step together)
        r.append(f'.flame.f{i} i i {{ animation-name: flicker{i % 3}; animation-delay: -{rng.integers(0, 30) / FLAME_FPS:.3f}s; }} '
                 f'.flame.f{i} > i {{ animation-delay: -{rng.integers(0, 60) / FLAME_FPS:.3f}s; }}')
    r += flame_keyframes()
    r.append(f'.flame, .flame i {{ transform-origin: 50% {FLAME_BASE * 100:g}%; }}')
    over = -min(wy - FLAME[1] * k * FLAME_BASE for wx, wy, k in wicks)
    r.append(f'.panel {{ --candle-groups: {len(CANDLE_GROUPS)}; --flames: {len(wicks)}; --overhang: {int(np.ceil(over))}; }}')
    r.append(f'.arrow::before {{ background-size: {6 * (ARROW + 2 * PAD)}px {ARROW + 2 * PAD}px; }}')
    r.append(f'.knob {{ width: {KNOB[0]}px; height: {KNOB[1]}px; }}')
    r.append(f'.bolt .slide {{ width: {BOLT_KNOB}px; height: {BOLT_KNOB}px; top: {(BOLT[1] - BOLT_KNOB) / 2}px; '
             f'--from: {BOLT_SLOT[0] + 0.5}px; --to: {BOLT_SLOT[1] - BOLT_KNOB - 0.5}px; }}')
    open(os.path.join(OUT, '..', 'layout.css'), 'w').write('/* written by tools/ui-lab/slate2.py */\n' + '\n'.join(r) + '\n')


def gauges():
    gauge('threat', (0.74, 0.07, 0.05)); gauge('eerie', (0.40, 0.20, 0.74))
    gauge_flows()


PIECES = {'panel': panel, 'keys': keys, 'sockets': sockets, 'seal': lambda: (seal('play'), seal('pause')),
          'arrows': arrows, 'bolt': lambda: (bolt_plate(), bolt_knob()), 'knob': knob, 'gauges': gauges,
          'goldleaf': goldleaf, 'shelter': shelter_icons, 'listen': listen_sprites, 'candle': candle_sprites, 'candles': candle_pieces, 'candlelight': candle_light, 'wall': wall, 'layout': write_layout}
if __name__ == '__main__':
    for name in sys.argv[1:] or PIECES:
        PIECES[name]()
        print('rendered', name, flush=True)
