"""Build the static site:  python scripts/build_site.py  ->  dist/

Generates every printable piece as a gzip-compressed binary STL (dist/meshes/*.stl.gz) with the Python generators and
copies site/ next to them. The result is plain static files (GitHub Pages / any web server), no backend needed.

Pieces (the names are what site/index.html asks for):
  grid, grid2d                       the 5x5 base plates (with wall grooves / thin 2D version)
  tile_<id>_view, tile_<id>          double-sided tiles, light mesh for the 3D view / full resolution for printing
  stair_1..3                         spiral staircases (one cell, 1-3 walls high)
  obj_<id>[_<walls>]                 props fused with a tile (furniture, columns, trees...), see generator/objects.py
  leaf, frame_round, frame_square    door leaf and window frames
  wall_<shape>_<pattern>_<top>       every wall variant
"""
import gzip
import os
import shutil
import struct
import sys
import time

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "generator"))

import grid       # noqa: E402
import tiles      # noqa: E402
import walls      # noqa: E402
import stairs     # noqa: E402
import objects    # noqa: E402

DIST = os.path.join(ROOT, "dist")
MESHES = os.path.join(DIST, "meshes")

SHAPES_WITH_PATTERN = ["intact", "window_round", "window_square", "door"]


def stl(V, T):
    tri = np.asarray(V, dtype="<f4")[np.asarray(T)]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    return b"dungeon-builder".ljust(80, b" ") + struct.pack("<I", len(tri)) + rec.tobytes()


def manifold_stl(m):
    mesh = m.to_mesh()
    return stl(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))


def save(name, data):
    with open(os.path.join(MESHES, name + ".stl.gz"), "wb") as f:
        f.write(gzip.compress(data, 6, mtime=0))


def wall_variants():
    """(shape, pattern, top) for everything the builder can place"""
    out = []
    for sh in SHAPES_WITH_PATTERN:
        for pat in walls.WALL_PATTERNS:
            for top in ("socket", "peg", "flat"):
                out.append((sh, pat, top))
    for top in ("socket", "peg", "flat"):
        out.append(("rune", "runes", top))
        out.append(("cage", "brick", top))
    for sh in ("broken", "crenel"):
        for pat in walls.WALL_PATTERNS:
            out.append((sh, pat, "flat"))
    return out


def main():
    t0 = time.time()
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(MESHES)
    shutil.copytree(os.path.join(ROOT, "site"), DIST, dirs_exist_ok=True)

    save("grid", manifold_stl(grid.build(5)))
    save("grid2d", manifold_stl(grid.build_flat(5)))
    for k in range(len(tiles.TILES)):
        save("tile_%d_view" % k, stl(*tiles.tile_one(k, 0.5)))
        save("tile_%d" % k, stl(*tiles.tile_one(k)))
        save("tile2d_%d_view" % k, stl(*tiles.tile_one(k, 0.5, plug=False)))     # 2D plate: plain tile, no plug under the bed
        save("tile2d_%d" % k, stl(*tiles.tile_one(k, plug=False)))
    for lv in (1, 2, 3):
        save("stair_%d" % lv, manifold_stl(stairs.build(lv)))
    for name, tri in objects.all_meshes():
        save(name, objects.to_stl(tri))
    save("leaf", manifold_stl(walls.build_door_leaf()))
    save("frame_round", manifold_stl(walls.build_window_frame("round")))
    save("frame_square", manifold_stl(walls.build_window_frame("square")))
    variants = wall_variants()
    for i, (sh, pat, top) in enumerate(variants, 1):
        save("wall_%s_%s_%s" % (sh, pat, top), manifold_stl(walls.build_wall(sh, pat, top)))
        if i % 20 == 0:
            print("walls %d / %d" % (i, len(variants)), flush=True)
    total = sum(os.path.getsize(os.path.join(MESHES, f)) for f in os.listdir(MESHES))
    print("done: %d meshes, %.1f MB compressed, %.0f s -> %s" % (len(os.listdir(MESHES)), total / 1e6, time.time() - t0, DIST))


if __name__ == "__main__":
    main()
