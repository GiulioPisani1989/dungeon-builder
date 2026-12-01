"""Single double-sided floor tiles for the grid plates.  python generator/tiles.py

One tile = TILE x TILE mm (grid), THICK thick, a relief pattern on BOTH faces (one colour, two different terrains), so
one printed tile gives two floors: flip it. Peaks are flush with the face, valleys AMP deeper (min. core 2*AMP thinner
than THICK is never reached: THICK - 2*AMP = 1.2 mm).

Patterns are drawn as SVG (patterns/<name>.svg, grey level = height, white = peak) by a small script and rasterised with
the same primitives, so the SVGs are exactly what ends up in the STL/3MF. Edit a pattern: change the svg_* function, rerun.

Pairs (one colour each):  grey  flagstone | gravel     brown  dirt | planks     green  grass | tiles
                          tan   sand | cracked earth   blue   water | ice
Output: ../patterns/*.svg, ../output/tiles7/*.stl (one per tile), 
"""
import math
import os
import random
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import grid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
TILE = grid.TILE           # 25.0
CH = grid.CH           # 45 degree chamfer on both faces = the grid chamfer (0.6)
BAND = 1.2                  # straight band at the widest plane
THICK = 2 * CH + BAND       # 2.4: sits on the grid chamfer and sticks out ~1.6 mm; flat faces 23.8 mm
PLUG_W = 24.1               # plug width: grid throat is 24.2, so 0.05 mm per side
PLUG_D = 1.0                # the pattern is extruded this far on each face (plug length below the 25.0 collar chamfer)
PLUG_LEAD = 0.4             # 45 degree lead-in at the end of the plug
AMP = 0.6                   # relief depth per face
STEP = 0.25                 # mesh step (mm)
RES = 400                   # raster size of a pattern
SS = 3                      # supersampling
VB = 100.0                  # svg viewBox


# ---------------------------------------------------------------------------------------------------------------
# tiny shape layer: every pattern is a list of shapes in 0..100 coordinates, h = height 0..1
# ---------------------------------------------------------------------------------------------------------------
class Pattern:
    def __init__(self, base=0.5, level=0.5):
        self.base, self.level, self.shapes = base, level, []

    def rect(self, x, y, w, h, hgt, r=0):
        self.shapes.append(("rect", (x, y, w, h, r), hgt))

    def ellipse(self, cx, cy, rx, ry, hgt):
        self.shapes.append(("ellipse", (cx, cy, rx, ry), hgt))

    def poly(self, pts, hgt):
        self.shapes.append(("poly", (pts,), hgt))

    def line(self, pts, width, hgt):
        self.shapes.append(("line", (pts, width), hgt))

    # -- output ----------------------------------------------------------------------------------------------
    def svg(self):
        g = lambda h: "#%02x%02x%02x" % ((int(round(max(0.0, min(1.0, h)) * 255)),) * 3)
        out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g" width="400" height="400">' % (VB, VB),
               '<rect width="%g" height="%g" fill="%s"/>' % (VB, VB, g(self.base))]
        for kind, a, h in self.shapes:
            c = g(h)
            if kind == "rect":
                x, y, w, hh, r = a
                out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f" fill="%s"/>' % (x, y, w, hh, r, c))
            elif kind == "ellipse":
                out.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s"/>' % (*a, c))
            elif kind == "poly":
                out.append('<polygon points="%s" fill="%s"/>' % (" ".join("%.2f,%.2f" % p for p in a[0]), c))
            else:
                out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" '
                           'stroke-linejoin="round"/>' % (" ".join("%.2f,%.2f" % p for p in a[0]), c, a[1]))
        out.append("</svg>")
        return "\n".join(out)

    def raster(self):
        n = RES * SS
        k = n / VB
        img = Image.new("L", (n, n), int(round(self.base * 255)))
        d = ImageDraw.Draw(img)
        P = lambda pts: [(x * k, y * k) for x, y in pts]
        for kind, a, h in self.shapes:
            c = int(round(max(0.0, min(1.0, h)) * 255))
            if kind == "rect":
                x, y, w, hh, r = a
                box = [x * k, y * k, (x + w) * k, (y + hh) * k]
                d.rounded_rectangle(box, radius=r * k, fill=c) if r else d.rectangle(box, fill=c)
            elif kind == "ellipse":
                cx, cy, rx, ry = a
                d.ellipse([(cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k], fill=c)
            elif kind == "poly":
                d.polygon(P(a[0]), fill=c)
            else:
                pts, w = a
                d.line(P(pts), fill=c, width=max(1, int(w * k)), joint="curve")
                for x, y in P(pts)[:: max(1, len(pts) - 1)]:      # round caps
                    d.ellipse([x - w * k / 2, y - w * k / 2, x + w * k / 2, y + w * k / 2], fill=c)
        img = img.resize((RES, RES), Image.LANCZOS)
        h = np.asarray(img, dtype=np.float64) / 255.0
        # every raised stone gets exactly the same height (flush with the face, so it all touches the bed when printed
        # face down); everything below `level` is the joint/valley. Binary map, then an "opening" removes specks and
        # hairlines thinner than ~0.3 mm: a bit of relief lower than the bed plane would skip the first layer and tear.
        m = Image.fromarray(((h >= self.level) * 255).astype(np.uint8))
        m = m.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
        return np.asarray(m, dtype=np.float64) / 255.0


# ---------------------------------------------------------------------------------------------------------------
# patterns
# ---------------------------------------------------------------------------------------------------------------
def svg_flagstone(rng):
    """Big irregular stones in loose rows, deep joints."""
    p = Pattern(0.0, level=0.35)
    y, rows = 0.0, [27, 22, 29, 22]
    for ri, rh in enumerate(rows):
        x = -rng.uniform(0, 12)
        while x < VB:
            w = rng.uniform(22, 38)
            hgt = rng.uniform(0.72, 1.0)
            p.rect(x + 1.6, y + 1.6, w - 3.2, rh - 3.2, hgt, r=rng.uniform(3, 6))
            for _ in range(2):                       # chips on the stone
                p.ellipse(x + rng.uniform(.2, .8) * w, y + rng.uniform(.2, .8) * rh, rng.uniform(1, 2.4), rng.uniform(1, 2), hgt - 0.12)
            x += w
        y += rh
    return p


def svg_gravel(rng):
    p = Pattern(0.15, level=0.5)
    for _ in range(420):
        r = rng.uniform(2.0, 5.2)
        p.ellipse(rng.uniform(-2, 102), rng.uniform(-2, 102), r, r * rng.uniform(.65, 1), rng.uniform(0.35, 1.0))
    return p


def svg_dirt(rng):
    p = Pattern(0.45, level=0.5)
    for _ in range(260):                              # soft clods
        r = rng.uniform(1.5, 4.5)
        p.ellipse(rng.uniform(0, 100), rng.uniform(0, 100), r, r * rng.uniform(.6, 1), rng.uniform(0.25, 0.8))
    for _ in range(26):                               # a few pebbles
        r = rng.uniform(2.0, 3.4)
        p.ellipse(rng.uniform(4, 96), rng.uniform(4, 96), r, r * .8, rng.uniform(0.85, 1.0))
    for _ in range(14):                               # scratches
        x, y = rng.uniform(0, 100), rng.uniform(0, 100)
        a = rng.uniform(0, math.pi)
        p.line([(x, y), (x + math.cos(a) * 9, y + math.sin(a) * 9)], 1.1, 0.15)
    return p


def svg_planks(rng):
    p = Pattern(0.0, level=0.5)
    n = 5
    ph = VB / n
    for i in range(n):
        y = i * ph
        h = rng.uniform(0.78, 1.0)
        x0 = rng.uniform(-30, 0)
        cuts = [x0]
        while cuts[-1] < VB:
            cuts.append(cuts[-1] + rng.uniform(55, 85))
        for a, b in zip(cuts, cuts[1:]):
            p.rect(a + 1.4, y + 1.3, b - a - 2.8, ph - 2.6, h if rng.random() > .3 else h - .1, r=1.2)
            for _ in range(3):                         # grain
                gy = y + rng.uniform(0.25, 0.75) * ph
                gx = a + rng.uniform(3, 20)
                p.line([(gx, gy), (gx + rng.uniform(12, 30), gy + rng.uniform(-1, 1))], 0.7, h - 0.22)
            for nx in (a + 5, b - 5):                  # nails
                p.ellipse(nx, y + ph / 2, 1.3, 1.3, min(1.0, h + .05))
    return p


def svg_grass(rng):
    p = Pattern(0.35, level=0.45)
    for _ in range(700):
        x, y = rng.uniform(-3, 103), rng.uniform(-3, 103)
        a = math.radians(rng.uniform(-80, -100)) + rng.uniform(-.5, .5)
        ln = rng.uniform(5, 11)
        mid = (x + math.cos(a + .35) * ln * .55, y + math.sin(a + .35) * ln * .55)
        p.line([(x, y), mid, (x + math.cos(a) * ln, y + math.sin(a) * ln)], rng.uniform(1.1, 1.7), rng.uniform(0.5, 1.0))
    return p


def svg_tiles(rng):
    """Square floor tiles ('mattonelle') with grout, a few cracked/worn."""
    p = Pattern(0.0, level=0.5)
    n = 4
    s = VB / n
    for i in range(n):
        for j in range(n):
            p.rect(i * s + 1.8, j * s + 1.8, s - 3.6, s - 3.6, rng.uniform(.82, 1.0), r=1.6)
            if rng.random() < .35:                       # crack
                x, y = i * s + rng.uniform(.25, .5) * s, j * s + 3
                p.line([(x, y), (x + rng.uniform(-4, 4), y + 8), (x + rng.uniform(-6, 6), y + 15)], 0.9, 0.3)
    return p


def svg_sand(rng):
    p = Pattern(0.5, level=0.55)
    for i in range(14):
        y = i * 7.6 + rng.uniform(-1, 1)
        amp, ph = rng.uniform(2, 3.6), rng.uniform(0, 6.28)
        pts = [(x, y + math.sin(x / 100 * 6.28 * 1.5 + ph) * amp) for x in range(-5, 106, 5)]
        p.line(pts, 3.6, 0.82 if i % 2 else 0.62)
    for _ in range(90):
        p.ellipse(rng.uniform(0, 100), rng.uniform(0, 100), 0.9, 0.9, rng.uniform(.3, .9))
    return p


def svg_cracked(rng):
    """Dry cracked earth: shrunk plates between deep cracks."""
    p = Pattern(0.0, level=0.4)
    n = 5
    s = VB / n
    pts = [[(i * s + (rng.uniform(-.28, .28) * s if 0 < i < n else 0), j * s + (rng.uniform(-.28, .28) * s if 0 < j < n else 0))
            for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            q = [pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]]
            cx = sum(a for a, _ in q) / 4
            cy = sum(b for _, b in q) / 4
            f = 0.82
            p.poly([(cx + (a - cx) * f, cy + (b - cy) * f) for a, b in q], rng.uniform(.72, 1.0))
    return p


def svg_water(rng):
    p = Pattern(0.55, level=0.6)
    for _ in range(9):
        cx, cy = rng.uniform(5, 95), rng.uniform(5, 95)
        for k, r in enumerate((4, 8.5, 13)):
            pts = [(cx + math.cos(t / 20 * 6.28) * r * 1.5, cy + math.sin(t / 20 * 6.28) * r * .8) for t in range(21)]
            p.line(pts, 1.5, 0.9 - .12 * k)
    for i in range(6):                                   # long swell
        y = 8 + i * 17
        p.line([(x, y + math.sin(x / 100 * 12.5 + i) * 2.4) for x in range(-5, 106, 5)], 2.0, 0.28)
    return p


def svg_ice(rng):
    p = Pattern(0.3, level=0.45)
    cells = [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(34)]
    for (cx, cy) in cells:                                # irregular shards: triangles fanned around seed points
        m = rng.randint(5, 7)
        r0 = rng.uniform(9, 14)
        poly = [(cx + math.cos(t / m * 6.28 + rng.uniform(-.2, .2)) * r0 * rng.uniform(.75, 1.05),
                 cy + math.sin(t / m * 6.28 + rng.uniform(-.2, .2)) * r0 * rng.uniform(.75, 1.05)) for t in range(m)]
        p.poly(poly, rng.uniform(.55, 1.0))
    for _ in range(9):                                    # hairline cracks on top
        x, y = rng.uniform(5, 95), rng.uniform(5, 95)
        p.line([(x, y), (x + rng.uniform(-14, 14), y + rng.uniform(-14, 14)), (x + rng.uniform(-24, 24), y + rng.uniform(-24, 24))], 0.8, 0.2)
    return p


# colour -> (tile name, face A, face B, extruder slot in the Bambu project, hex)
TILES = [
    ("grey",  "flagstone_gravel",  svg_flagstone, svg_gravel,   1, "#8E9089"),
    ("brown", "dirt_planks",       svg_dirt,      svg_planks,   4, "#9D432C"),
    ("green", "grass_tiles",       svg_grass,     svg_tiles,    3, "#4F8A2B"),
    ("tan",   "sand_crackedearth", svg_sand,      svg_cracked,  2, "#D9C48A"),
    ("blue",  "water_ice",         svg_water,     svg_ice,      1, "#3F7FBF"),
]
SVG_NAMES = {"svg_flagstone": "flagstone", "svg_gravel": "gravel", "svg_dirt": "dirt", "svg_planks": "planks",
             "svg_grass": "grass", "svg_tiles": "tiles", "svg_sand": "sand", "svg_cracked": "cracked_earth",
             "svg_water": "water", "svg_ice": "ice"}


# ---------------------------------------------------------------------------------------------------------------
# height field -> closed solid
# ---------------------------------------------------------------------------------------------------------------
def sample(h, n):
    """RES x RES height map -> (n+1) x (n+1) samples (bilinear on the box-filtered map)."""
    img = Image.fromarray((h * 65535).astype(np.uint16)).resize((n + 1, n + 1), Image.BILINEAR)
    return np.asarray(img, dtype=np.float64) / 65535.0


def tile_mesh(face_top, face_bottom, step=None):
    """Watertight mesh (vertices, triangles): top face = pattern A (z = THICK - AMP*(1-h)), bottom face = pattern B
    mirrored in x so that it reads correctly when the tile is flipped over (z = AMP*(1-h))."""
    step = step or STEP
    n = int(round(TILE / step))
    ht = sample(face_top, n)
    hb = sample(face_bottom, n)[:, ::-1]                      # flipping the tile around the y axis mirrors x
    xs = np.linspace(0, TILE, n + 1)
    ys = np.linspace(0, TILE, n + 1)
    MID = THICK / 2
    def dist(i, j):
        return min(i, j, n - i, n - j) * step
    V = []
    top = {}
    bot = {}
    for j in range(n + 1):
        for i in range(n + 1):
            d = dist(i, j)
            top[i, j] = len(V); V.append((xs[i], ys[j], min(THICK - AMP * (1 - ht[j, i]), MID + BAND / 2 + d)))
    for j in range(n + 1):
        for i in range(n + 1):
            d = dist(i, j)
            bot[i, j] = len(V); V.append((xs[i], ys[j], max(AMP * (1 - hb[j, i]), MID - BAND / 2 - d)))
    T = []
    for j in range(n):
        for i in range(n):
            a, b, c, d = top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]
            T += [(a, b, c), (a, c, d)]                       # up
            a, b, c, d = bot[i, j], bot[i + 1, j], bot[i + 1, j + 1], bot[i, j + 1]
            T += [(a, c, b), (a, d, c)]                       # down
    for i in range(n):                                        # sides
        for (p, q, flip) in (((i, 0), (i + 1, 0), False), ((i + 1, n), (i, n), False)):
            a, b, c, d = bot[p], bot[q], top[q], top[p]
            T += [(a, b, c), (a, c, d)]
    for j in range(n):
        for (p, q) in (((n, j), (n, j + 1)), ((0, j + 1), (0, j))):
            a, b, c, d = bot[p], bot[q], top[q], top[p]
            T += [(a, b, c), (a, c, d)]
    return np.array(V), np.array(T)


def plug_mesh(face_top, face_bottom, step=None):
    """Tile with a plug: the pattern is extruded PLUG_D further on BOTH faces as a straight 'plug' (PLUG_W wide, a
    little narrower than the 24.2 mm throat of the grid cell), so the tile goes deep into the hole, is guided by it and
    no longer pops out. The old 25.0 mm collar (45 degree chamfers that seat on the grid chamfer, the band) is kept
    exactly where it was, so everything else (objects, stairs, walls, heights of the grid) stays unchanged.
    z runs from -PLUG_D to THICK + PLUG_D; the collar band is still at THICK/2 +- BAND/2."""
    from manifold3d import Manifold, Mesh
    global TILE, THICK, BAND
    old = (TILE, THICK, BAND)
    off = (TILE - PLUG_W) / 2
    try:
        TILE, THICK, BAND = PLUG_W, old[1] + 2 * PLUG_D, old[1] + 2 * PLUG_D - 2 * PLUG_LEAD
        V, T = tile_mesh(face_top, face_bottom, step)
    finally:
        TILE, THICK, BAND = old
    V = V + np.array([off, off, -PLUG_D])
    core = Manifold(Mesh(vert_properties=V.astype(np.float32), tri_verts=T.astype(np.uint32)))
    mid, hb = THICK / 2, BAND / 2
    pts = []
    for z, w in ((mid - hb - 0.5, TILE - 2 * 0.5 - 0.0), (mid - hb, TILE), (mid + hb, TILE), (mid + hb + 0.5, TILE - 2 * 0.5)):
        for sx in (0, 1):
            for sy in (0, 1):
                pts.append((TILE / 2 + (sx - .5) * w, TILE / 2 + (sy - .5) * w, z))
    out = (core + Manifold.hull_points(pts)).to_mesh()
    return np.asarray(out.vert_properties)[:, :3].astype(np.float64), np.asarray(out.tri_verts).astype(np.int64)


def tile_one(k, step=None, plug=True):
    """(V, T) of TILES[k] (face A on top). plug=False: the plain tile for the 2D plate (no plug under the bed)."""
    color, name, fa, fb, slot, hx = TILES[k]
    rng = random.Random(7000 + k)
    pa, pb = fa(rng), fb(rng)
    return (plug_mesh if plug else tile_mesh)(pa.raster(), pb.raster(), step)


def write_stl(path, V, T):
    tri = V[T].astype("<f4")
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(T), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = nrm, tri
    with open(path, "wb") as f:
        f.write(b"tiles".ljust(80, b" "))
        f.write(struct.pack("<I", len(T)))
        f.write(rec.tobytes())


def signed_volume(V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)


def build_all(write=True):
    """-> [(color, name, V, T, slot, hex)] ; writes the svgs and the stls."""
    pdir = os.path.join(ROOT, "patterns")
    sdir = os.path.join(ROOT, "output", "tiles")
    os.makedirs(pdir, exist_ok=True)
    os.makedirs(sdir, exist_ok=True)
    out = []
    for k, (color, name, fa, fb, slot, hx) in enumerate(TILES):
        rng = random.Random(7000 + k)
        pa, pb = fa(rng), fb(rng)
        if write:
            for fn, pat in ((fa, pa), (fb, pb)):
                with open(os.path.join(pdir, SVG_NAMES[fn.__name__] + ".svg"), "w", encoding="utf-8") as f:
                    f.write(pat.svg())
        V, T = tile_mesh(pa.raster(), pb.raster())
        assert signed_volume(V, T) > 0, name
        if write:
            write_stl(os.path.join(sdir, "tile_%s_%s.stl" % (color, name)), V, T)
        out.append((color, name, V, T, slot, hx))
    return out


def main():
    tiles = build_all()
    for color, name, V, T, slot, hx in tiles:
        print("%-5s %-20s %6d tris  %.1f cm3  slot %d" % (color, name, len(T), signed_volume(V, T) / 1000, slot))
    print(os.path.join(ROOT, "output", "tiles"))


if __name__ == "__main__":
    main()
