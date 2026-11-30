"""Props that are fused with a tile.   python generator/objects.py -> output/objects/*.stl

The STL files in objects/ are the low-poly props of the original 2D dungeon library. Here every prop is brought into the
frame used by the tool and the 3MF export:  centred on x/y, bottom on z = 0, long axis along +x, scaled down if it does not
fit on a tile (23.4 mm usable on a 25.0 mm tile) or on two tiles.

  * 1 cell objects sit on one tile; 2 cell objects (bed, bathtub, cart) sit on two neighbouring tiles that are printed as ONE
    piece, joined by a small bridge over the grid rib.
  * columns are stretched in the shaft to a height of N walls (the top ends exactly at the top of the wall layer, so a column
    carries the grid of the next floor).
  * the object is later placed EMBED mm inside the tile so that the two shells overlap: the slicer fuses them into one solid.
"""
import math
import os
import struct

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "objects")
USABLE = 23.4          # usable width on a 25 mm tile
LEN2 = 54.0            # usable length over two tiles (2 * 32.4 - 7.4 rib gap, minus margin)
WALL_H = 25.4
EMBED = 1.4            # object bottom sits this far above the tile bottom (inside the solid, under the relief)
TILE_TOP_SOLID = 1.8

# id -> (label, group, file, cells)    cells: 1 or 2 (long axis becomes +x)
CATALOG = [
    ("column_round", "Column (round)", "Architecture", "column_round", 1),
    ("column_square", "Column (square)", "Architecture", "column_square", 1),
    ("bed", "Bed (2 tiles)", "Furniture", "bed", 2),
    ("bathtub", "Bathtub (2 tiles)", "Furniture", "bathtub", 2),
    ("cart", "Cart (2 tiles)", "Furniture", "cart", 2),
    ("table", "Table", "Furniture", "table", 1),
    ("chair", "Chair", "Furniture", "chair", 1),
    ("chest", "Chest", "Furniture", "chest", 1),
    ("barrel", "Barrel", "Furniture", "barrel", 1),
    ("wardrobe", "Wardrobe", "Furniture", "wardrobe", 1),
    ("bath", "Wash basin", "Furniture", "bath", 1),
    ("toilet", "Toilet", "Furniture", "toilet", 1),
    ("safe", "Safe", "Furniture", "safe", 1),
    ("altar", "Altar", "Decoration", "altar", 1),
    ("candelabra", "Candelabra", "Decoration", "candelabra", 1),
    ("fire_pit", "Fire pit", "Decoration", "fire_pit", 1),
    ("explosives", "Explosives", "Decoration", "explosives", 1),
    ("tree_bare", "Tree (bare)", "Nature", "tree_bare", 1),
    ("tree_leafy", "Tree (leafy)", "Nature", "tree_leafy", 1),
]
STRETCH = {"column_round": (4.5, 22.5), "column_square": (5.0, 23.0)}


def load_stl(name):
    b = open(os.path.join(SRC, name + ".stl"), "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return a["v"].astype(np.float64)            # (n, 3, 3)


def frame(tri, cells):
    """centre x/y on the bbox, bottom z = 0, long axis +x, scale to fit"""
    v = tri.reshape(-1, 3)
    mn, mx = v.min(0), v.max(0)
    if (mx[1] - mn[1]) > (mx[0] - mn[0]):                       # long axis -> x (rotate 90 degrees)
        tri = np.stack([-tri[..., 1], tri[..., 0], tri[..., 2]], axis=-1)
        v = tri.reshape(-1, 3)
        mn, mx = v.min(0), v.max(0)
    l, w = mx[0] - mn[0], mx[1] - mn[1]
    s = min(1.0, USABLE / w, (LEN2 if cells == 2 else USABLE) / l)
    c = np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])
    return (tri - c) * s


def stretch(tri, name, height):
    """shaft of a column stretched so that the whole column is `height` mm high"""
    z0, z1 = STRETCH[name]
    v = tri.reshape(-1, 3)
    top = v[:, 2].max()
    d = height - top
    z = v[:, 2].copy()
    mid = (z > z0) & (z < z1)
    f = (z1 - z0 + d) / (z1 - z0)
    z = np.where(z >= z1, z + d, np.where(mid, z0 + (z - z0) * f, z))
    out = v.copy()
    out[:, 2] = z
    return out.reshape(-1, 3, 3)


def column_height(levels):
    return levels * WALL_H + 0.8 - EMBED


def mesh_for(oid, levels=None):
    for i, label, grp, fn, cells in CATALOG:
        if i == oid:
            tri = load_stl(fn)
            if oid in STRETCH:
                tri = stretch(frame(tri, 1), oid, column_height(levels or 1))
            else:
                tri = frame(tri, cells)
            return tri
    raise KeyError(oid)


def to_stl(tri):
    tri = tri.astype("<f4")
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    return b"dungeon-builder".ljust(80, b" ") + struct.pack("<I", len(tri)) + rec.tobytes()


def all_meshes():
    """[(file name without extension, triangles)]"""
    out = []
    for oid, label, grp, fn, cells in CATALOG:
        if oid in STRETCH:
            for lv in (1, 2, 3):
                out.append(("obj_%s_%d" % (oid, lv), mesh_for(oid, lv)))
        else:
            out.append(("obj_" + oid, mesh_for(oid)))
    return out


def main():
    d = os.path.join(HERE, "..", "output", "objects")
    os.makedirs(d, exist_ok=True)
    for name, tri in all_meshes():
        v = tri.reshape(-1, 3)
        print("%-22s tris %5d  size %s" % (name, len(tri), np.round(v.max(0) - v.min(0), 1)))
        open(os.path.join(d, name + ".stl"), "wb").write(to_stl(tri))


if __name__ == "__main__":
    main()
