"""A tiny offline material renderer for pre-rendered, 90s-style game UI.

Every asset is built as a height field plus material maps (albedo, metalness, gloss), then lit once:
directional light from the top left, soft cast shadows, ambient occlusion in crevices, and a fake
environment reflection for metal. The result is saved as PNG and placed in a page with live text on top.
"""
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont

F32 = np.float32
FONTS = 'C:/Windows/Fonts/'


# ------------------------------------------------------------------ noise
def noise(h, w, sigma, seed):
    n = np.random.default_rng(seed).standard_normal((h, w)).astype(F32)
    if sigma > 0:
        n = ndi.gaussian_filter(n, sigma, mode='wrap')
    return n / (n.std() + 1e-8)


def fbm(h, w, sigmas, weights, seed):
    out = np.zeros((h, w), F32)
    for i, (s, wt) in enumerate(zip(sigmas, weights)):
        out += wt * noise(h, w, s, seed + 101 * i)
    return out


def cracks(h, w, sigma, width, density, seed):
    """Thin branching cracks: where a smooth noise crosses zero, masked so only some show."""
    n = noise(h, w, sigma, seed)
    line = np.exp(-(n / width) ** 2)
    keep = np.clip(noise(h, w, sigma * 3, seed + 7) - (1 - density) * 2, 0, 1)
    return line * keep


# ------------------------------------------------------------------ shapes (signed distance, negative inside)
def grid(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(F32)
    return x + 0.5, y + 0.5


def sd_box(x, y, x0, y0, x1, y1, r=0.0, chamfer=0.0):
    cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    qx, qy = np.abs(x - cx) - hw + r, np.abs(y - cy) - hh + r
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    if chamfer:
        diag = (np.abs(x - cx) + np.abs(y - cy) - (hw + hh - chamfer)) / np.sqrt(2)
        d = np.maximum(d, diag)
    return d


def sd_circle(x, y, cx, cy, r):
    return np.hypot(x - cx, y - cy) - r


def sd_segment(x, y, ax, ay, bx, by):
    px, py, dx, dy = x - ax, y - ay, bx - ax, by - ay
    t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - t * dx, py - t * dy)


def cover(d, soft=0.7):
    """Antialiased coverage of a shape from its distance."""
    return np.clip(0.5 - d / soft, 0, 1)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def profile(u, pts):
    """Height along a molding: u is 0 at the outer edge and 1 at the inner edge."""
    us, hs = zip(*pts)
    return np.interp(u, us, hs).astype(F32)


def text_mask(h, w, text, font, size, cx, cy, tracking=0, align='c'):
    """Antialiased mask (0..1) of text; (cx, cy) is its centre ('c'), left middle ('l') or right middle ('r')."""
    img = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONTS + font, size)
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    asc, desc = f.getmetrics()
    x = {'c': cx - total / 2, 'l': cx, 'r': cx - total}[align]
    ytop = cy - (asc - desc * 0.2) / 2 - desc * 0.4
    for ch, cw in zip(text, widths):
        d.text((x, ytop), ch, font=f, fill=255)
        x += cw + tracking
    return np.asarray(img, F32) / 255


# ------------------------------------------------------------------ materials (albedo in linear-ish 0..1)
def slate(h, w, seed, tone=(0.27, 0.30, 0.34), warm=(0.33, 0.30, 0.27), amp=1.0, crack_density=0.3, scale=1.0):
    """Mottled blue-grey slate with pits and fine cracks. Returns height, albedo."""
    k = scale
    mott = fbm(h, w, [90 * k, 30 * k, 9 * k], [1, 0.6, 0.25], seed)
    grain = fbm(h, w, [0.7 * k, 2 * k], [0.12, 0.22], seed + 3)
    crk = cracks(h, w, 26 * k, 0.045, crack_density, seed + 9) if crack_density else np.zeros((h, w), F32)
    vein = cracks(h, w, 40 * k, 0.03, 0.45, seed + 15)
    pits = np.clip(noise(h, w, 1.4 * k, seed + 11) - 2.4, 0, 1)
    swell = fbm(h, w, [14 * k, 40 * k], [0.8, 1.4], seed + 5)
    H = amp * (grain + 1.6 * swell - 3.0 * crk - 1.6 * pits)
    t = np.clip(0.5 + 0.3 * mott, 0, 1)[..., None]
    A = (np.array(tone, F32) * (1 - t) + np.array(warm, F32) * t)
    A = A * (0.9 + 0.05 * grain[..., None] + 0.05 * swell[..., None])
    A = A * (1 - 0.5 * crk[..., None]) * (1 - 0.3 * pits[..., None]) + vein[..., None] * 0.07
    speck = np.clip(noise(h, w, 0, seed + 13) - 2.9, 0, 1)[..., None]
    A = A + speck * 0.08
    return H.astype(F32), A.astype(F32)


GOLD = ((0.18, 0.11, 0.04), (0.98, 0.80, 0.46))      # (dark, light) for the metal ramp
BRONZE = ((0.06, 0.045, 0.03), (0.80, 0.60, 0.36))
IRON = ((0.05, 0.05, 0.055), (0.55, 0.56, 0.58))
SILVER = ((0.10, 0.11, 0.13), (0.92, 0.93, 0.96))


# ------------------------------------------------------------------ the scene: a canvas of maps
class Plate:
    """Height + material maps. Paint into it, then call render()."""

    def __init__(self, h, w):
        self.h, self.w = h, w
        self.x, self.y = grid(h, w)
        self.H = np.zeros((h, w), F32)
        self.A = np.zeros((h, w, 3), F32)
        self.metal = np.zeros((h, w), F32)      # 0 stone, 1 metal
        self.ramp = np.zeros((h, w, 2, 3), F32)  # metal dark/light colour
        self.gem = np.zeros((h, w), F32)        # 0..1 gem / glass
        self.gemcol = np.zeros((h, w, 3), F32)
        self.gloss = np.full((h, w), 12, F32)
        self.spec = np.full((h, w), 0.08, F32)
        self.emit = np.zeros((h, w, 3), F32)    # light that ignores shading (glows)
        self.alpha = np.zeros((h, w), F32)

    def paint_metal(self, mask, ramp, tarnish_seed=0, tarnish=0.35):
        m = mask[..., None]
        r = np.array(ramp, F32)
        tn = np.clip(0.5 + 0.5 * fbm(self.h, self.w, [3, 14], [0.6, 1], tarnish_seed), 0, 1) * tarnish
        dark = r[0] * (1 - tn[..., None] * 0.5)
        light = r[1] * (1 - tn[..., None])
        self.ramp[..., 0, :] = self.ramp[..., 0, :] * (1 - m) + dark * m
        self.ramp[..., 1, :] = self.ramp[..., 1, :] * (1 - m) + light * m
        self.metal = self.metal * (1 - mask) + mask
        self.gloss = self.gloss * (1 - mask) + 40 * mask
        self.spec = self.spec * (1 - mask) + 0.9 * mask

    def paint_gem(self, mask, colour):
        self.gem = np.maximum(self.gem, mask)
        self.gemcol = self.gemcol * (1 - mask[..., None]) + np.array(colour, F32) * mask[..., None]
        self.gloss = self.gloss * (1 - mask) + 90 * mask
        self.spec = self.spec * (1 - mask) + 1.4 * mask
        self.metal = self.metal * (1 - mask)

    def render(self, light=(-0.55, -0.75, 0.62), shadow_len=24, shadow_soft=3.0, ao_radius=6, ao_strength=0.05,
               ambient=0.32, blur=0.0, exposure=1.0, falloff=0.0):
        H = ndi.gaussian_filter(self.H, blur) if blur else self.H
        gy, gx = np.gradient(H)
        nx, ny, nz = -gx, -gy, np.ones_like(H)
        ln = np.sqrt(nx * nx + ny * ny + 1)
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        L = np.array(light, F32); L /= np.linalg.norm(L)
        diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)

        # cast shadows: march toward the light over the height field
        dxy = np.array(L[:2]) / np.linalg.norm(L[:2])
        rise = L[2] / np.linalg.norm(L[:2])
        occ = np.zeros_like(H)
        for s in range(1, shadow_len + 1):
            sh = ndi.shift(H, (-dxy[1] * s, -dxy[0] * s), order=1, mode='nearest')
            occ = np.maximum(occ, sh - H - s * rise)
        shadow = 1 - 0.75 * np.clip(occ / shadow_soft, 0, 1)

        ao = np.clip(1 - ao_strength * np.maximum(ndi.gaussian_filter(H, ao_radius) - H, 0), 0.25, 1)
        ao = ao * np.clip(1 - 0.5 * ao_strength * np.maximum(ndi.gaussian_filter(H, ao_radius * 3) - H, 0), 0.4, 1)

        hx, hy, hz = L[0], L[1], L[2] + 1
        hn = np.sqrt(hx * hx + hy * hy + hz * hz)
        ndh = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0, 1)
        spec = (ndh ** self.gloss) * self.spec

        light_term = (ambient + (1 - ambient) * 1.25 * diff) * shadow * ao
        stone = self.A * light_term[..., None] + spec[..., None] * 0.35 * shadow[..., None]

        # metal: reflect the view ray, look up a sky/ground gradient with a bright horizon band
        rx, ry = 2 * nz * nx, 2 * nz * ny
        t = -ry * 0.8 - rx * 0.5
        env = np.clip(0.42 + 0.55 * t + 0.5 * np.exp(-((t - 0.42) / 0.13) ** 2) - 0.25 * np.exp(-((t + 0.35) / 0.2) ** 2), 0, 1.3)
        env = env * (0.55 + 0.45 * shadow) * ao
        dark, lite = self.ramp[..., 0, :], self.ramp[..., 1, :]
        metal = dark + (lite - dark) * np.clip(env, 0, 1)[..., None] + (np.clip(env - 1, 0, 1)[..., None] * 0.6)
        metal = metal + (spec * shadow)[..., None] * (0.5 + 0.5 * lite)

        # gems / glass: light enters top-left and glows out the lower right
        inner = np.clip(1 - diff, 0, 1) ** 1.5
        gem = self.gemcol * (0.18 + 1.25 * inner[..., None]) * ao[..., None] + (spec * shadow)[..., None] * 1.2

        m, g = self.metal[..., None], self.gem[..., None]
        col = stone * (1 - m) + metal * m
        col = col * (1 - g) + gem * g
        if falloff:   # a lamp off to the top left: brighter there, darker toward the far corner and the edges
            u, v = self.x / self.w, self.y / self.h
            f = 1 + falloff * (0.35 - 0.55 * u - 0.75 * v) - falloff * 0.6 * ((u - 0.45) ** 2 + (v - 0.4) ** 2)
            col = col * f[..., None]
        col = col * exposure + self.emit
        return np.clip(col, 0, 1), self.alpha


# ------------------------------------------------------------------ output
def to_srgb8(col):
    return (np.clip(col, 0, 1) ** (1 / 1.15) * 255 + 0.5).astype(np.uint8)


def save(path, col, alpha=None, quality=None):
    rgb = to_srgb8(col)
    if alpha is not None:
        img = Image.fromarray(np.dstack([rgb, (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)]), 'RGBA')
    else:
        img = Image.fromarray(rgb, 'RGB')
    if quality:
        img.convert('RGB').save(path, quality=quality, optimize=True)
    else:
        img.save(path, optimize=True)
    return img


def parchment(h, w, seed, base=(0.80, 0.68, 0.47)):
    """Rag paper: soft stains, long fibres, a few dark flecks. Returns height, albedo."""
    stain = fbm(h, w, [70, 25, 8], [1, 0.6, 0.3], seed)
    fib = ndi.gaussian_filter(np.random.default_rng(seed + 1).standard_normal((h, w)).astype(F32), (0.6, 7), mode='wrap')
    fib /= fib.std() + 1e-8
    fine = noise(h, w, 0.8, seed + 2)
    fleck = np.clip(noise(h, w, 0.9, seed + 3) - 3.0, 0, 1)
    H = 0.35 * fib + 0.25 * fine + 0.6 * fbm(h, w, [6, 20], [0.6, 1], seed + 4)
    t = np.clip(0.5 + 0.28 * stain, 0, 1)[..., None]
    A = np.array(base, F32) * (1 - 0.35 * t) * (0.94 + 0.04 * fib[..., None] + 0.03 * fine[..., None])
    A = A * (1 - 0.6 * fleck[..., None])
    return H.astype(F32), A.astype(F32)


BRASS = ((0.10, 0.08, 0.05), (0.86, 0.74, 0.50))


# ------------------------------------------------------------------ weathering
def line_mask(h, w, n, length, width, seed, region=None, angle=None):
    """Random thin scratches (0..1). `region`: only keep them where this mask is > 0.5."""
    rng = np.random.default_rng(seed)
    big = Image.new('L', (w * 2, h * 2), 0)
    d = ImageDraw.Draw(big)
    for _ in range(n):
        x0, y0 = rng.uniform(0, w * 2), rng.uniform(0, h * 2)
        a = angle + rng.normal(0, 0.25) if angle is not None else rng.uniform(0, np.pi)
        L = rng.uniform(*length) * 2
        pts = [(x0, y0)]
        for k in range(1, 5):      # slightly wandering strokes
            t = k / 4
            pts.append((x0 + np.cos(a) * L * t + rng.normal(0, 1.2), y0 + np.sin(a) * L * t + rng.normal(0, 1.2)))
        d.line(pts, fill=int(rng.uniform(120, 255)), width=max(1, int(width * 2)))
    m = np.asarray(big.resize((w, h), Image.LANCZOS), F32) / 255
    if region is not None:
        m *= region > 0.5
    return m


def drips(source, length, seed, streakiness=0.7):
    """Grime running down from the underside of `source` (0..1), as vertical streaks."""
    h, w = source.shape
    L = int(length)
    k = np.exp(-np.arange(L) / (L / 3)).astype(F32)
    k = np.concatenate([np.zeros(L - 1, F32), k])         # one-sided: only spreads downward
    run = ndi.convolve1d(source, k[::-1], axis=0, mode='constant') / k.sum() * 3
    st = ndi.gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)).astype(F32), (L / 4, 1.2), mode='wrap')
    st /= st.std() + 1e-8
    return np.clip(run, 0, 1) * np.clip(0.55 + streakiness * st, 0, 1.4) * (1 - np.clip(source * 3, 0, 1))


def patina(P, strength, seed, colour=(0.24, 0.35, 0.30), radius=6):
    """Verdigris settling into the crevices of metal parts (call after all heights are painted)."""
    crev = np.clip((ndi.gaussian_filter(P.H, radius) - P.H) / (radius * 0.35), 0, 1)
    blot = np.clip(0.35 + 0.9 * fbm(P.h, P.w, [radius * 0.8, radius * 3], [0.6, 1], seed), 0, 1)
    p = np.clip(crev * blot * strength, 0, 0.9) * P.metal
    tint = np.array(colour, F32) * (0.75 + 0.5 * blot[..., None])
    P.A = P.A * (1 - p[..., None]) + tint * p[..., None]
    P.metal = P.metal * (1 - p)
    P.gloss = P.gloss * (1 - p) + 6 * p
    P.spec = P.spec * (1 - p) + 0.05 * p
    return p


def glyph(size, draw_fn, oversample=4):
    """Draw an icon with PIL at high resolution (draw_fn(draw, scale)), return a soft 0..1 mask of `size`."""
    big = Image.new('L', (size * oversample, size * oversample), 0)
    draw_fn(ImageDraw.Draw(big), oversample)
    return np.asarray(big.resize((size, size), Image.LANCZOS), F32) / 255
