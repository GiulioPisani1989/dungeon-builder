"""Spiral staircase that fits in one grid cell like a tile.   python generator/stairs.py -> output/stairs/stair_{1,2}.stl

  * The foot is a 25.0 mm tile blank with the same 45 degree double chamfer as the tiles: it drops into a cell of the
    grid exactly like a tile (and it is left in the cell, the next floor's grid has the same cell EMPTY).
  * Above the foot a solid spiral of N sector steps winds round a central newel. Every step is a column that goes down to
    the foot, so there is nothing hanging in the air: it prints upright without supports.
  * Height: LEVELS = 1, 2 or 3 walls. The top step ends exactly at the walking surface of the floor above (tile top of the
    next grid): total = FOOT + LEVELS * WALL_H + GRID_H.  The column passes through the opening of the next grid
    (radius R_OUT leaves ~0.8 mm to the 25.4 mm opening).
"""
import math
import os
import struct

import numpy as np
from manifold3d import CrossSection, Manifold, OpType

TILE = 25.0           # same as tiles.TILE
CH = 0.6              # chamfer of the foot (= grid.CH)
FOOT = 2.4            # same thickness as a tile (2*CH + 1.2 band)
WALL_H = 25.4         # height of one wall (walls.HB)
GRID_H = 3.8          # thickness of the 3D grid plate (grid.H)
R_OUT = 11.9          # outer radius of the steps
R_NEWEL = 3.2         # central post
STEPS_PER_TURN = 12   # 30 degrees per step
ARC_SEG = 4           # polygon segments per step arc


def total_height(levels):
    return FOOT + levels * WALL_H + GRID_H


def foot():
    h = TILE / 2
    a = h - CH
    pts = []
    for z, s in ((0.0, a), (CH, h), (FOOT - CH, h), (FOOT, a)):
        pts += [(x * s, y * s, z) for x in (-1, 1) for y in (-1, 1)]
    return Manifold.hull_points(np.array(pts))


def build(levels):
    ht = total_height(levels)
    n = STEPS_PER_TURN * levels
    rise = (ht - FOOT) / n
    parts = [foot(), Manifold.cylinder(ht - FOOT + 0.2, R_NEWEL, R_NEWEL, 32).translate((0, 0, FOOT - 0.2))]
    da = 2 * math.pi / STEPS_PER_TURN
    for k in range(1, n + 1):
        a0 = (k - 1) * da
        pts = [(R_NEWEL * 0.5 * math.cos(a0), R_NEWEL * 0.5 * math.sin(a0))]
        for s in range(ARC_SEG + 1):
            a = a0 + da * s / ARC_SEG
            pts.append((R_OUT * math.cos(a), R_OUT * math.sin(a)))
        a1 = a0 + da
        pts.append((R_NEWEL * 0.5 * math.cos(a1), R_NEWEL * 0.5 * math.sin(a1)))
        top = FOOT + k * rise
        parts.append(Manifold.extrude(CrossSection([pts]), top - (FOOT - 0.2)).translate((0, 0, FOOT - 0.2)))
    return Manifold.batch_boolean(parts, OpType.Add)


def stl_bytes(m):
    mesh = m.to_mesh()
    V = np.asarray(mesh.vert_properties)[:, :3]
    tri = V[np.asarray(mesh.tri_verts)].astype("<f4")
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    return b"dungeon-builder".ljust(80, b" ") + struct.pack("<I", len(tri)) + rec.tobytes()


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "stairs")
    os.makedirs(out, exist_ok=True)
    for lv in (1, 2, 3):
        m = build(lv)
        bb = m.bounding_box()
        print("stair_%d: volume %.2f cm3, bbox %s, genus %d" % (lv, m.volume() / 1000, [round(v, 2) for v in bb], m.genus()))
        with open(os.path.join(out, "stair_%d.stl" % lv), "wb") as f:
            f.write(stl_bytes(m))


if __name__ == "__main__":
    main()
