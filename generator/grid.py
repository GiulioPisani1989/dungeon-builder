"""5x5 modular base grid (v2). python generator/grid.py  ->  output/grid/grid_5x5.stl

Concept
  * 5 x 5 cells, pitch P. Between neighbouring cells there is a rib (width R): it is the slot where a wall stands,
    and it has through biscuit slots (SLOT_L x SLOT_W) for wall biscuits.
  * Every cell is a through opening with a thin lip in the middle: a SINGLE loose tile (TILE x TILE) drops in from
    the top OR from the bottom, flush with that face, and can be pushed out from the other side.
  * Grids snap together with plain side tabs. The outer rib is half as wide as the inner ones (R/2), so two plates side
    by side form a full rib. Along every outer edge the 5 segments alternate: where the wall rib is PRESENT (full
    width, with the wall groove + slots, sticking out R/2 beyond the plate) the neighbour is ABSENT (half rib cut away
    to receive it). E and N: present on even segments; W and S: present on odd segments, so all plates are identical
    and two plates just slide together from above (JOINT_CLR is the tolerance, no biscuit, no dovetail).
    The inner ribs keep two wall slots per segment.
"""
import os
import struct

import numpy as np
from manifold3d import Manifold, OpType

# ---- parameters (mm) -------------------------------------------------------------------------------------------
N = 5                 # cells per side (fixed)
P = 32.4              # cell pitch = 25.4 (standard 1" miniature base) + rib R. N*P + R must stay <= 180 (A1 mini bed)
R = 7.0               # gap between tiles (rib) that holds the wall; wide enough for 3+ perimeters on each side of the groove and of the joints
H = 3.8               # plate thickness (was 5.0: 0.6 mm taken off each face)
CH = 0.6              # 45 degree chamfer of the cell opening on each face (no supports needed; tile seats on it)
SLOT_W = 2.2          # biscuit slot thickness = wall groove width (through, rounded ends)
SLOT_L = 4.0          # biscuit slot length (two per rib segment, SLOT_OFF each side of the centre: 3.0 mm of material between them)
SLOT_OFF = 3.5
TAB_D = 2.5            # joint depth: tab sticks out this far, notch is this deep (outer rib R/2 = 3.5 keeps 1.0 mm at the notches)
JOINT_CLR = 0.15      # joint tolerance per side (0.3 total)
CORNER_LEAD = 1.75    # on segment 0 the notch/tab starts this much later: a half-rib stub keeps the corner node attached
GROOVE_W = 2.2        # wall slot: groove along the rib on both faces (2.0 mm wall + 0.2 clearance)
GROOVE_D = 1.0        # groove depth per face
GROOVE_V = 0.2        # straight part of the groove; the rest is a 45 degree chamfer to a 0.6 mm flat (no bridge when printed)
CLEAR = 0.2          # tile clearance per side (for the matching tile later)

W = N * P             # plate side (outer ribs are R/2 wide), tabs add TAB_D on E and N
O = P - R             # cell opening (tile pocket) side
TILE = O - 2 * CLEAR  # tile side the pockets are made for


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def groove_profile(hw, depth=GROOVE_D, v=GROOVE_V):
    """(across, height) outline of a groove / tongue: straight to height v, then 45 degree chamfers to the tip."""
    t = hw - (depth - v)
    return [(-hw, 0.0), (hw, 0.0), (hw, v), (t, depth), (-t, depth), (-hw, v)]


def prism_x(pts, x0, x1, z_base, flip=False):
    """profile (a = y, b = height) extruded along x from x0 to x1, base at z_base (upside down when flip)"""
    from manifold3d import CrossSection
    sgn = -1.0 if flip else 1.0
    p = [(a, sgn * b) for a, b in pts]
    if flip:
        p = p[::-1]
    m = Manifold.extrude(CrossSection([p]), x1 - x0)          # (a, b, t)
    M = np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, z_base]], dtype=float)
    return m.transform(M)


def poly_prism(pts, z0, z1):
    from manifold3d import CrossSection
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]
    return Manifold.extrude(CrossSection([pts]), z1 - z0).translate((0, 0, z0))


# edge frames: (base point on the plate edge for segment centre m, outward vector, along vector, tab parity)
def _frames(m):
    return {"E": ((W, m), (1, 0), (0, 1), 0), "W": ((0, m), (-1, 0), (0, 1), 1),
            "N": ((m, W), (0, 1), (1, 0), 0), "S": ((m, 0), (0, -1), (1, 0), 1)}


def _joint(frame, depth_sign, c, k=1):
    """Rectangle sticking out of (+1) / sunk into (-1) the edge, as long as the clear rib segment (P - R), c = shrink.
    Segment 0 starts CORNER_LEAD later (corner end), leaving a stub of plain half rib there."""
    (bx, by), n, t, _ = frame
    h = (P - R) / 2 + c
    lo = -h + (CORNER_LEAD if k == 0 else 0.0)
    hi = h - (CORNER_LEAD if (k == N - 1 and N % 2 == 0) else 0.0)     # even N: the NE corner needs the same stub
    loc = [(-1.0, lo), (TAB_D, lo), (TAB_D, hi), (-1.0, hi)]
    return [(bx + n[0] * depth_sign * x + t[0] * y, by + n[1] * depth_sign * x + t[1] * y) for x, y in loc]


def build(n=5, walls=True, bottom_cone=True):
    """n x n cells (the real plate is 5; smaller ones are for fit tests). walls=False: no wall grooves / biscuit slots."""
    global N, W
    N, W = n, n * P
    plate = box(0, 0, 0, W, W, H)
    cut = []
    def frustum(zs, wa, wb, x0, y0):
        """square wa at zs[0] -> square wb at zs[1], centred on the cell opening (x0, y0 = its lower corner)"""
        c = O / 2
        pts = []
        for z, w in zip(zs, (wa, wb)):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    pts.append((x0 + c + sx * w / 2, y0 + c + sy * w / 2, z))
        return Manifold.hull_points(pts)
    OT = O - 2 * CH                                  # throat
    for i in range(N):
        for j in range(N):
            x0 = i * P + R / 2                       # opening starts half a rib after the grid line
            y0 = j * P + R / 2
            cut.append(frustum((H - CH, H), OT, O, x0, y0))                 # top chamfer (widens upwards)
            cut.append(frustum((H, H + 1), O, O, x0, y0))
            if bottom_cone:
                cut.append(frustum((CH - 0.01, H - CH + 0.01), OT, OT, x0, y0))  # throat
                cut.append(frustum((0, CH), O, OT, x0, y0))                     # bottom chamfer
                cut.append(frustum((-1, 0), O, O, x0, y0))
            else:                                                               # 2D plate: tiles only enter from the top, straight throat down to the bed
                cut.append(frustum((-1, H - CH + 0.01), OT, OT, x0, y0))
    # biscuit slots: one long rounded slot (through) in the middle of every INNER rib segment
    def slot(cx, cy, along_x, w=SLOT_W, ln=SLOT_L):
        r, L = w / 2, ln - w
        if along_x:
            parts = [box(cx - L / 2, cy - r, -1, cx + L / 2, cy + r, H + 1)]
            ends = [(cx - L / 2, cy), (cx + L / 2, cy)]
        else:
            parts = [box(cx - r, cy - L / 2, -1, cx + r, cy + L / 2, H + 1)]
            ends = [(cx, cy - L / 2), (cx, cy + L / 2)]
        parts += [Manifold.cylinder(H + 2, r, circular_segments=24).translate((ex, ey, -1)) for ex, ey in ends]
        return Manifold.batch_boolean(parts, OpType.Add)
    for line in range(N + 1 if walls else 0):
        c = line * P
        for sg in range(N):
            m = (sg + 0.5) * P
            for o in (-SLOT_OFF, SLOT_OFF):
                # vertical ribs (slots along y): W edge odd segments, E edge even segments; horizontal: S odd, N even
                if line == 0 and sg % 2 == 0 or line == N and sg % 2 == 1:
                    continue
                cut.append(slot(m + o, c, True))
                cut.append(slot(c, m + o, False))
    # side tabs: 5 per side, alternating tab / notch
    tabs = []
    for k in range(N):
        for name, fr in _frames((k + 0.5) * P).items():
            has_tab = (k % 2 == 0) if name in ("E", "N") else (k % 2 == 1)
            if has_tab:      # wall rib present 100% on this side: full-width rib sticking out into the neighbour
                tabs.append(poly_prism(_joint(fr, +1, -JOINT_CLR, k), 0, H))
            else:            # wall rib absent: the half rib is cut away, the neighbour's tab goes in
                cut.append(poly_prism(_joint(fr, -1, 0.0, k), -1, H + 1))
    plate = plate + Manifold.batch_boolean(tabs, OpType.Add)
    # wall groove along every rib, open on the top face and on the bottom face (also across the tabs); 45 degree ceiling
    gp = groove_profile(GROOVE_W / 2)
    for line in range(N + 1 if walls else 0):
        c = line * P
        for flip, zb in ((False, -0.0), (True, H)):
            gx = prism_x(gp, -1, W + 3, 0.0 if not flip else H, flip=flip)
            cut.append(gx.translate((0, c, 0)))
            cut.append(gx.rotate((0, 0, 90)).translate((c, 0, 0)))
    plate = plate - Manifold.batch_boolean(cut, OpType.Add)
    # the SW corner node is cut off from the rest by the two notches next to it: drop that loose chip
    return max(plate.decompose(), key=lambda p: p.volume())


def write_stl(m, path):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype("<f4")
    t = np.asarray(mesh.tri_verts)
    tri = v[t]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(path, "wb") as f:
        f.write(b"grid".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"], rec["v"] = n, tri
        f.write(rec.tobytes())


# ---- 2D version: no walls, so no grooves/slots, narrow ribs and a thin plate (much less material) ---------------
FLAT_R, FLAT_H = 5.0, 0.85     # 2D plate: first layer 0.25 + 3 x 0.2 = 0.85 mm (nothing goes under it)
FLAT_TAB = 0.8      # 2D joints: tabs stick out only 0.8 mm; the notches keep 2.5 - 0.8 = 1.7 mm of rib
FLAT_P = 25.4 + FLAT_R


def build_flat(n=5):
    """Grid for tile-only (2D) dungeons: same tile seat and joints, rib 5.0 mm, plate 0.85 mm, nothing for walls."""
    global P, R, H, O, TAB_D, W, N
    old = (P, R, H, O, TAB_D, W, N)
    try:
        P, R, H, TAB_D = FLAT_P, FLAT_R, FLAT_H, FLAT_TAB
        O = P - R
        return build(n, walls=False, bottom_cone=False)
    finally:
        P, R, H, O, TAB_D, W, N = old


def main():
    if "--flat" in __import__("sys").argv:
        m = build_flat()
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "grid")
        os.makedirs(out, exist_ok=True)
        write_stl(m, os.path.join(out, "grid2d_5x5.stl"))
        bb = m.bounding_box()
        print("2D plate %.1f x %.1f x %.1f mm, volume %.1f cm3" % (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2], m.volume() / 1000))
        return
    m = build()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "grid")
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, "grid_5x5.stl")
    write_stl(m, p)
    bb = m.bounding_box()
    print("plate %.1f x %.1f x %.1f mm, volume %.1f cm3, opening %.1f, tile %.2f" %
          (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2], m.volume() / 1000, O, TILE))
    print(p)


if __name__ == "__main__":
    main()
