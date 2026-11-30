"""Stackable walls for the grid plates.   python generator/walls.py            (everything)
                                          python generator/walls.py --shape=window_round --pattern=brick --top=peg

One wall = one cell edge (LW long), WT thick, HB high (clear room between two floors, 1 in).
  * bottom: a TONGUE (TG wide, 1.6 high) that sits in the groove of the grid / of the wall below, plus two PEGS under
    it that go through the grid's biscuit slots (same positions as the slots: +-5.5 mm from the centre).
  * top (choose):  peg    tongue + two pegs  -> goes into the groove + slots on the underside of the grid of the floor
                           above (a multi-storey dungeon), or into the sockets of another wall (no, that needs 'socket')
                   socket groove + two sockets -> receives the tongue + pegs of the wall stacked on top
                   flat   plain cut-off top: no joint, the wall just ends (last floor, or a free-standing wall)
Shapes: intact, window_round, window_square, door (+ separate hinged leaf), rune, cage, broken, crenel.
broken / crenel always have a flat top (the profile is the top). Faces carry an SVG relief pattern (patterns/wall_*.svg)
on both sides; the cage is open bars, no pattern; the door leaf is planks.

STL / 3MF are written lying flat on the face (print orientation): pegs and tongues are then in the layer plane.
"""
import math
import os
import random
import struct
import sys

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType
from PIL import Image

import grid
from tiles import Pattern, RES, VB, write_stl as _write_tri_stl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")

# ---- dimensions (mm) -------------------------------------------------------------------------------------------------
LW = grid.P - 0.4            # wall length: one pitch minus 0.2 each end
WT = 6.0                      # wall thickness, whole wall (rib is 7.0 wide: 0.5 mm of rib stays visible on each side)
HB = 25.4                     # body height = clear height between floors
GD = grid.GROOVE_D           # 1.6: tongue height = groove depth
TG = 2.0                      # tongue width (groove is 2.2 -> 0.1 per side)
PEG_L, PEG_T, PEG_H = grid.SLOT_L - 0.4, grid.SLOT_W - 0.4, 2.6   # peg 0.2 mm smaller per side than the slot (slot 4.0 x 2.2 x 3.0 deep); plate is 3.8 mm
SOCK_L, SOCK_T, SOCK_D = grid.SLOT_L, grid.SLOT_W, 3.0
PEG_X = grid.SLOT_OFF        # as the slots of the grid
AMP = 0.4                     # relief depth per face
STEP = 0.25


# ---------------------------------------------------------------------------------------------------------------
# wall patterns (svg, 100 x 100, white = peak). Different from the floors: more vertical, deeper joints.
# ---------------------------------------------------------------------------------------------------------------
def w_brick(rng):
    p = Pattern(0.0)
    rows, bw = 10, 25.0
    rh = VB / rows
    for r in range(rows):
        off = -bw / 2 if r % 2 else 0
        x = off
        while x < VB:
            p.rect(x + 1.0, r * rh + 1.0, bw - 2.0, rh - 2.0, rng.uniform(.78, 1.0), r=.8)
            x += bw
    return p


def w_blocks(rng):
    """Big ashlar blocks, 3 courses of different height, chipped corners."""
    p = Pattern(0.0)
    y = 0.0
    for rh in (36, 30, 34):
        x = -rng.uniform(0, 20)
        while x < VB:
            w = rng.uniform(34, 52)
            h = rng.uniform(.78, 1.0)
            p.rect(x + 1.8, y + 1.8, w - 3.6, rh - 3.6, h, r=2.2)
            p.ellipse(x + w * rng.uniform(.25, .75), y + rh * rng.uniform(.3, .7), rng.uniform(1.2, 3), rng.uniform(1, 2), h - .15)
            x += w
        y += rh
    return p


def w_rubble(rng):
    """Small rounded stones in loose mortar."""
    p = Pattern(0.0)
    for _ in range(520):
        r = rng.uniform(3.4, 6.2)
        p.ellipse(rng.uniform(-3, 103), rng.uniform(-3, 103), r, r * rng.uniform(.6, .85), rng.uniform(.5, 1.0))
    return p


def w_planks(rng):
    """Vertical planks with grain and nails."""
    p = Pattern(0.0)
    n = 6
    pw = VB / n
    for i in range(n):
        h = rng.uniform(.8, 1.0)
        p.rect(i * pw + 1.1, 0, pw - 2.2, VB, h, r=.5)
        for _ in range(4):
            gx = i * pw + rng.uniform(.25, .75) * pw
            gy = rng.uniform(5, 70)
            p.line([(gx, gy), (gx + rng.uniform(-1, 1), gy + rng.uniform(15, 35))], .8, h - .25)
        for ny in (12, 88):
            p.ellipse(i * pw + pw / 2, ny, 1.5, 1.5, 1.0)
    return p


def w_rock(rng):
    """Natural rock face: jagged overlapping slabs."""
    p = Pattern(0.15)
    for _ in range(70):
        cx, cy = rng.uniform(0, 100), rng.uniform(0, 100)
        m = rng.randint(5, 8)
        r0 = rng.uniform(9, 20)
        pts = [(cx + math.cos(t / m * 6.28 + rng.uniform(-.3, .3)) * r0 * rng.uniform(.6, 1.1),
                cy + math.sin(t / m * 6.28 + rng.uniform(-.3, .3)) * r0 * rng.uniform(.5, .9)) for t in range(m)]
        p.poly(pts, rng.uniform(.3, 1.0))
    return p


def w_courses(rng):
    """Irregular flat stones laid in uneven courses (dry-stone wall)."""
    p = Pattern(0.0)
    y = 0.0
    while y < VB:
        rh = rng.uniform(11, 19)
        x = -rng.uniform(0, 15)
        while x < VB:
            w = rng.uniform(12, 30)
            p.rect(x + .9, y + .9, w - 1.8, rh - 1.8, rng.uniform(.55, 1.0), r=rng.uniform(1.5, 3.5))
            x += w
        y += rh
    return p


def w_herringbone(rng):
    """Chevron / herringbone brickwork: slanted bricks, the slant flips every column."""
    p = Pattern(0.0)
    cw, hb, sl = 9.0, 13.0, 4.5
    for c in range(-1, 12):
        x0 = c * cw
        s = sl if c % 2 == 0 else -sl
        for r in range(-3, 10):
            y0 = r * hb + (0 if c % 2 == 0 else sl)
            q = [(x0, y0), (x0 + cw, y0 + s), (x0 + cw, y0 + s + hb), (x0, y0 + hb)]
            cx = sum(a for a, _ in q) / 4
            cy = sum(b for _, b in q) / 4
            k = 0.88
            p.poly([(cx + (a - cx) * k, cy + (b - cy) * k) for a, b in q], rng.uniform(.72, 1.0))
    return p


def w_logs(rng):
    """Horizontal log wall: round logs with end rings and grain."""
    p = Pattern(0.0)
    n = 7
    lh = VB / n
    for i in range(n):
        h = rng.uniform(.8, 1.0)
        p.rect(-2, i * lh + .7, 104, lh - 1.4, h, r=lh / 2 - .8)
        for _ in range(3):
            gy = i * lh + rng.uniform(.3, .7) * lh
            gx = rng.uniform(0, 60)
            p.line([(gx, gy), (gx + rng.uniform(15, 40), gy + rng.uniform(-.8, .8))], .7, h - .25)
        if rng.random() < .5:
            kx = rng.uniform(15, 85)
            p.ellipse(kx, i * lh + lh / 2, 2.2, 2.2, h - .35)
    return p


def w_timber(rng):
    """Half-timbered: dark plaster panels in a raised timber frame."""
    p = Pattern(0.35)
    p.rect(0, 0, 100, 100, 0.35)
    for x in (0, 33, 66, 94):
        p.rect(x, 0, 6, 100, 1.0, r=.5)
    for y in (0, 48, 94):
        p.rect(0, y, 100, 6, 1.0, r=.5)
    p.line([(6, 94), (33, 54)], 4.5, .95)
    p.line([(94, 94), (66, 54)], 4.5, .95)
    for _ in range(60):
        p.ellipse(rng.uniform(8, 92), rng.uniform(8, 92), rng.uniform(.8, 1.8), rng.uniform(.8, 1.8), rng.uniform(.2, .5))
    return p


def w_cobblemix(rng):
    """Mixed masonry: big stones with small ones filling the gaps."""
    p = Pattern(0.0)
    for _ in range(26):
        w, h = rng.uniform(16, 30), rng.uniform(12, 22)
        p.rect(rng.uniform(-5, 85), rng.uniform(-5, 85), w, h, rng.uniform(.55, .95), r=3)
    for _ in range(170):
        r = rng.uniform(2.2, 4)
        p.ellipse(rng.uniform(0, 100), rng.uniform(0, 100), r, r * .8, rng.uniform(.4, 1.0))
    return p


def w_runes(rng):
    """Ashlar blocks with celtic carving: ogham stem with notches + a triskele spiral (engraved = valley)."""
    p = w_blocks(rng)
    cut = 0.0
    # triskele: three spirals
    cx, cy = 50.0, 30.0
    for k in range(3):
        a0 = k * 2 * math.pi / 3
        pts = [(cx + math.cos(a0 + t * .35) * (2 + t * 1.5), cy + math.sin(a0 + t * .35) * (2 + t * 1.5)) for t in range(0, 15)]
        p.line(pts, 3.0, cut)
    p.ellipse(cx, cy, 2.4, 2.4, cut)
    # ogham: one long stem with groups of strokes left / right / across
    p.line([(50, 52), (50, 94)], 2.6, cut)
    ys = [56, 61, 66, 73, 78, 84, 89]
    for i, y in enumerate(ys):
        kind = i % 3
        if kind == 0:
            p.line([(50, y), (40, y + 1.5)], 2.6, cut)
        elif kind == 1:
            p.line([(50, y), (60, y + 1.5)], 2.6, cut)
        else:
            p.line([(41, y + 3), (59, y - 3)], 2.6, cut)
    # corner knots left and right
    for sx in (14, 86):
        p.line([(sx - 6, 62), (sx + 6, 72), (sx - 6, 82), (sx + 6, 92)], 2.6, cut)
        p.line([(sx + 6, 62), (sx - 6, 72), (sx + 6, 82), (sx - 6, 92)], 2.6, cut)
    return p


WALL_PATTERNS = {"brick": w_brick, "blocks": w_blocks, "rubble": w_rubble, "planks": w_planks, "rock": w_rock,
                 "courses": w_courses, "herringbone": w_herringbone, "logs": w_logs, "timber": w_timber,
                 "cobblemix": w_cobblemix}
# default filament slot per pattern in the Bambu project (1 grey, 2 tan, 3 green, 4 brown)
PATTERN_SLOT = {"brick": 4, "blocks": 1, "rubble": 1, "planks": 4, "rock": 1, "courses": 1, "herringbone": 4,
                "logs": 4, "timber": 2, "cobblemix": 1}


def pattern_raster(name, seed=0):
    fn = w_runes if name == "runes" else WALL_PATTERNS[name]
    rng = random.Random(9000 + sum(map(ord, name)) + seed)
    pat = fn(rng)
    return pat


# ---------------------------------------------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------------------------------------------
def _sample(h, nx, nz):
    img = Image.fromarray((h * 65535).astype(np.uint16)).resize((nx + 1, nz + 1), Image.BILINEAR)
    return np.asarray(img, dtype=np.float64) / 65535.0


def slab(pat_front, pat_back, w, h, t, amp):
    """w x h face, t thick, relief on both faces, as a Manifold in wall coordinates:
    X -w/2..w/2, Y -t/2..t/2, Z 0..h.  Front (+Y) shows pat_front, back (-Y) shows pat_back (read correctly from behind)."""
    nx, nz = int(round(w / STEP)), int(round(h / STEP))
    hf = _sample(pat_front.raster()[::-1], nx, nz)                   # row 0 = bottom
    hb = _sample(pat_back.raster()[::-1], nx, nz)[:, ::-1]
    xs, zs = np.linspace(-w / 2, w / 2, nx + 1), np.linspace(0, h, nz + 1)
    V, front, back = [], {}, {}
    for j in range(nz + 1):
        for i in range(nx + 1):
            front[i, j] = len(V)
            V.append((xs[i], t / 2 - amp * (1 - hf[j, i]), zs[j]))
    for j in range(nz + 1):
        for i in range(nx + 1):
            back[i, j] = len(V)
            V.append((xs[i], -t / 2 + amp * (1 - hb[j, i]), zs[j]))
    T = []
    for j in range(nz):
        for i in range(nx):
            a, b, c, d = front[i, j], front[i + 1, j], front[i + 1, j + 1], front[i, j + 1]
            T += [(a, b, c), (a, c, d)]
            a, b, c, d = back[i, j], back[i + 1, j], back[i + 1, j + 1], back[i, j + 1]
            T += [(a, c, b), (a, d, c)]
    def side(p, q):
        a, b, c, d = back[p], back[q], front[q], front[p]
        T.extend([(a, b, c), (a, c, d)])
    for i in range(nx):
        side((i, 0), (i + 1, 0))                    # bottom edge (Z = 0)
        side((i + 1, nz), (i, nz))                  # top edge
    for j in range(nz):
        side((0, j + 1), (0, j))                    # left
        side((nx, j), (nx, j + 1))                  # right
    V = np.array(V, dtype=np.float32)
    Tn = np.array(T, dtype=np.uint32)
    for orient in (Tn, Tn[:, ::-1].copy()):          # pick the winding that gives a positive volume
        m = Manifold(Mesh(vert_properties=V, tri_verts=orient))
        if m.status().name == "NoError" and m.volume() > 0:
            return m
    raise RuntimeError("slab mesh invalid")


def bx(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def xz_prism(pts, y0=None, y1=None):
    """Polygon given in (x, z) extruded through the wall thickness (and a bit more)."""
    y0 = -WT / 2 - 1 if y0 is None else y0
    y1 = WT / 2 + 1 if y1 is None else y1
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]
    m = Manifold.extrude(CrossSection([pts]), y1 - y0)       # polygon in XY, extruded along +Z
    return m.rotate((90, 0, 0)).translate((0, y1, 0))       # Rx(90): (x, y, z) -> (x, -z, y)


def peg_set(z0, up):
    """Two stadium-shaped pegs (rounded ends, concentric with the grid slots, 0.2 mm smaller per side)."""
    z_a, z_b = (z0 - GD - 0.2, z0 + PEG_H) if up else (z0 - PEG_H, z0 + GD + 0.2)   # runs back into the wall body (the tongue tip is chamfered)
    r, L = PEG_T / 2, PEG_L - PEG_T
    out = []
    for s in (-1, 1):
        cx = s * PEG_X
        parts = [bx(cx - L / 2, cx + L / 2, -r, r, z_a, z_b)]
        parts += [Manifold.cylinder(z_b - z_a, r, circular_segments=24).translate((cx + e * L / 2, 0, z_a)) for e in (-1, 1)]
        out.append(Manifold.batch_boolean(parts, OpType.Add))
    return out


def add_joints(body, top):
    parts = [body]
    tp = grid.groove_profile(TG / 2)                                          # tongue with 45 degree tip chamfers (fits the grid groove)
    parts.append(grid.prism_x(tp, -LW / 2, LW / 2, 0.01, flip=True))          # bottom tongue
    parts += peg_set(-GD, up=False)                                            # bottom pegs
    cuts = []
    if top == "peg":
        parts.append(grid.prism_x(tp, -LW / 2, LW / 2, HB - 0.01))
        parts += peg_set(HB + GD, up=True)
    elif top == "socket":
        cuts.append(bx(-LW / 2 - 1, LW / 2 + 1, -grid.GROOVE_W / 2, grid.GROOVE_W / 2, HB - GD, HB + 1))
        for s in (-1, 1):
            r_, L_ = SOCK_T / 2, SOCK_L - SOCK_T
            zz = HB - GD - SOCK_D
            cuts.append(bx(s * PEG_X - L_ / 2, s * PEG_X + L_ / 2, -r_, r_, zz, HB - GD + 0.01))
            cuts += [Manifold.cylinder(SOCK_D + 0.01, r_, circular_segments=24).translate((s * PEG_X + e * L_ / 2, 0, zz)) for e in (-1, 1)]
    m = Manifold.batch_boolean(parts, OpType.Add)
    return m - Manifold.batch_boolean(cuts, OpType.Add) if cuts else m


def cage_body(top="flat"):
    """Open bars: frame + vertical bars, no wall face."""
    parts = [bx(-LW / 2, LW / 2, -WT / 2, WT / 2, 0, 3.0), bx(-LW / 2, LW / 2, -WT / 2, WT / 2, HB - 6.0 if top == "socket" else HB - 3.0, HB),
             bx(-LW / 2, LW / 2, -WT / 2 + .3, WT / 2 - .3, HB / 2 - .8, HB / 2 + .8)]
    nb = 6
    bw = 1.8
    gap = (LW - nb * bw) / (nb + 1)
    for i in range(nb):
        x0 = -LW / 2 + gap + i * (bw + gap)
        parts.append(bx(x0, x0 + bw, -WT / 2 + .3, WT / 2 - .3, 0, HB))
    # bars as slightly rounded (diamond) cut would be nicer; plain bars print cleaner
    return Manifold.batch_boolean(parts, OpType.Add)


def broken_profile(rng):
    pts = [(-LW / 2 - 1, HB + 2)]
    x = -LW / 2 - 1
    ys = []
    n = 9
    for k in range(n + 1):
        px = -LW / 2 + LW * k / n
        pts.append((px, rng.uniform(11.0, 22.5)))
    pts.append((LW / 2 + 1, pts[-1][1]))
    pts.append((LW / 2 + 1, HB + 2))
    pts.insert(1, (-LW / 2 - 1, pts[1][1]))
    return pts


def build_wall(shape, pattern="brick", top="peg", seed=0):
    """-> Manifold in wall coordinates (X along, Y thickness, Z up, Z=0 body bottom)."""
    rng = random.Random(4242 + seed + sum(map(ord, shape + pattern)))
    if shape in ("broken", "crenel"):
        top = "flat"
    if shape == "cage":
        return add_joints(cage_body(top), top)
    pat = pattern_raster("runes" if shape == "rune" else pattern, seed)
    body = slab(pat, pat, LW, HB, WT, AMP)
    cuts = []
    if shape == "window_round":
        cuts.append(Manifold.cylinder(WT + 2, 4.5, circular_segments=48).rotate((90, 0, 0)).translate((0, WT / 2 + 1, 12.0)))
        cuts += window_holes()
    elif shape == "window_square":
        cuts.append(bx(-4.5, 4.5, -WT / 2 - 1, WT / 2 + 1, 7.5, 16.5))
        cuts += window_holes()
    elif shape == "door":
        cuts.append(bx(-5.5, 5.5, -WT / 2 - 1, WT / 2 + 1, DOOR_Z0, DOOR_Z1))
        cuts.append(Manifold.cylinder(1.5 + 0.01, 0.9, circular_segments=24).translate((DOOR_HX, 0, DOOR_Z0 - 1.5)))      # sill hole
        cuts.append(Manifold.cylinder(2.0, 0.9, circular_segments=24).translate((DOOR_HX, 0, DOOR_Z1 - 0.01)))            # lintel hole
    elif shape == "broken":
        cuts.append(xz_prism(broken_profile(rng)))
    elif shape == "crenel":
        seg = LW / 5
        for i in (1, 3):
            cuts.append(bx(-LW / 2 + i * seg, -LW / 2 + (i + 1) * seg, -WT / 2 - 1, WT / 2 + 1, HB - 4.0, HB + 1))
    if cuts:
        body = body - Manifold.batch_boolean(cuts, OpType.Add)
    return add_joints(body, top)


# window frames: opening 9 x 9 (round: diameter 9), z 7.5 .. 16.5; the insert has pins top and bottom like the door leaf
WIN_Z0, WIN_Z1 = 7.5, 16.5


def window_holes():
    """pin holes (diameter 1.8) in the sill and the lintel of a window opening, on the centre line"""
    return [Manifold.cylinder(1.5 + 0.01, 0.9, circular_segments=24).translate((0, 0, WIN_Z0 - 1.5)),
            Manifold.cylinder(2.0, 0.9, circular_segments=24).translate((0, 0, WIN_Z1 - 0.01))]


def build_window_frame(kind):
    """Cross-barred frame (kind 'round' or 'square') in wall coordinates, same insertion as the door leaf."""
    z0 = WIN_Z0 + GAP_BOT_W
    h = (WIN_Z1 - WIN_Z0) - GAP_BOT_W - GAP_TOP_W            # 8.2
    cz = z0 + h / 2
    T = LEAF_T
    if kind == "round":
        r = h / 2
        disc = lambda rr: Manifold.cylinder(T, rr, circular_segments=48).rotate((90, 0, 0)).translate((0, T / 2, cz))
        body = disc(r) - disc(r - 1.2).scale((1, 2, 1))
        bars = [bx(-0.5, 0.5, -T / 2, T / 2, z0 + 0.2, z0 + h - 0.2), bx(-r + 0.2, r - 0.2, -T / 2, T / 2, cz - 0.5, cz + 0.5)]
    else:
        w = 8.6
        body = bx(-w / 2, w / 2, -T / 2, T / 2, z0, z0 + h) - bx(-w / 2 + 1.2, w / 2 - 1.2, -T, T, z0 + 1.2, z0 + h - 1.2)
        bars = [bx(-0.5, 0.5, -T / 2, T / 2, z0, z0 + h), bx(-w / 2, w / 2, -T / 2, T / 2, cz - 0.5, cz + 0.5)]
    pins = [Manifold.cylinder(PIN_BOT + 0.6, 0.7, circular_segments=24).translate((0, 0, z0 - PIN_BOT)),
            Manifold.cylinder(PIN_TOP + 0.6, 0.7, circular_segments=24).translate((0, 0, z0 + h - 0.6))]
    return Manifold.batch_boolean([body] + bars + pins, OpType.Add)


# door: opening 11 x 15, sill 2.4, hinge pins at x = DOOR_HX
DOOR_Z0, DOOR_Z1 = 2.4, 17.4
DOOR_HX = -4.4
LEAF_T = 1.4
PIN_BOT, PIN_TOP = 0.6, 1.0     # hinge pins on the leaf, short so they do not snap (holes stay 1.5 / 2.0 deep).
# insertion: lift the leaf by GAP_TOP (top pin goes deeper into the lintel hole) until the bottom pin clears the sill, then drop it
GAP_BOT, GAP_TOP = 0.1, 0.7
GAP_BOT_W, GAP_TOP_W = 0.1, 0.7   # same for the window frames


def build_door_leaf():
    """Planked leaf lying in wall coordinates; pins top and bottom on the hinge side, hinge edge rounded."""
    w, h = 10.4, DOOR_Z1 - DOOR_Z0 - GAP_BOT - GAP_TOP          # 10.4 x 14.2
    pat = pattern_raster("planks", 5)
    leaf = slab(pat, pat, w, h, LEAF_T, 0.25)
    z0 = DOOR_Z0 + GAP_BOT
    x_left = -5.5 + 0.4                            # leaf hinge edge
    leaf = leaf.translate((x_left + w / 2, 0, z0))
    pins = [Manifold.cylinder(PIN_BOT + 0.01, 0.7, circular_segments=24).translate((DOOR_HX, 0, z0 - PIN_BOT)),
            Manifold.cylinder(PIN_TOP + 0.01, 0.7, circular_segments=24).translate((DOOR_HX, 0, z0 + h - 0.01))]
    # round the hinge edge: cut a 0.7 mm radius so the leaf swings past the jamb
    round_cut = bx(x_left - 0.1, DOOR_HX - 0.0, -1, 1, z0 - 0.1, z0 + h + 0.1) - \
        Manifold.cylinder(h + 0.2, 0.7, circular_segments=24).translate((DOOR_HX, 0, z0 - 0.1))
    leaf = leaf - round_cut
    return Manifold.batch_boolean([leaf] + pins, OpType.Add)


# ---------------------------------------------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------------------------------------------
def lay_flat(m):
    """Wall coordinates -> print orientation: lying on its back, X along the bed, wall height along Y."""
    m = m.rotate((-90, 0, 0))                       # (x, y, z) -> (x, z, -y): thickness now along Z (flipped)
    bb = m.bounding_box()
    return m.translate((-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]))


def stl_path(name):
    d = os.path.join(ROOT, "output", "walls")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name + ".stl")


SHAPES = ["intact", "window_round", "window_square", "door", "rune", "cage", "broken", "crenel"]
DEFAULT_SLOT = {"cage": 1, "rune": 1}


def catalogue():
    """[(file name, shape, pattern, top)] : every shape x top (default pattern brick), plus a pattern sampler."""
    out = []
    for sh in SHAPES:
        tops = ("flat",) if sh in ("broken", "crenel") else ("peg", "socket", "flat")
        for t in tops:
            out.append(("wall_%s_top-%s" % (sh, t), sh, "brick", t))
    for pat in WALL_PATTERNS:
        out.append(("wall_pattern_%s" % pat, "intact", pat, "peg"))
    return out


def write_patterns():
    d = os.path.join(ROOT, "patterns")
    os.makedirs(d, exist_ok=True)
    for name in list(WALL_PATTERNS) + ["runes"]:
        with open(os.path.join(d, "wall_%s.svg" % name), "w", encoding="utf-8") as f:
            f.write(pattern_raster(name).svg())


def main():
    argv = sys.argv[1:]
    opt = lambda k, d=None: next((a.split("=", 1)[1] for a in argv if a.startswith(k + "=")), d)
    write_patterns()
    if opt("--shape"):
        sh, pat, top = opt("--shape"), opt("--pattern", "brick"), opt("--top", "peg")
        m = lay_flat(build_wall(sh, pat, top))
        p = stl_path("wall_%s_%s_top-%s" % (sh, pat, top))
        grid.write_stl(m, p)
        print(p)
        return
    for fname, sh, pat, top in catalogue():
        m = lay_flat(build_wall(sh, pat, top))
        grid.write_stl(m, stl_path(fname))
        bb = m.bounding_box()
        print("%-34s %.1f x %.1f x %.1f  %.2f cm3  parts %d" % (fname, bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2], m.volume() / 1000,
                                                              len(m.decompose())))
    grid.write_stl(lay_flat(build_door_leaf()), stl_path("door_leaf_planks"))
    print("door_leaf_planks")
    print(os.path.join(ROOT, "output", "walls"))


if __name__ == "__main__":
    main()
