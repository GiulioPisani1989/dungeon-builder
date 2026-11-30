"""Writes site/demos/castle.json: the 4-floor demo (lake, lawn, path, a two-wall high castle with a great hall,
rooms above, curtain wall + tower, battlements).   python scripts/make_demo.py

Same format as the "Save .json" button of the tool. Coordinates are cells: x to the right, y up (away from the front).
"""
import json
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

STONE, SAND, WOOD, GRASS, RED, WATER, PALE, DARK = "#8E9089", "#D9C48A", "#6B4A2F", "#4F8A2B", "#9D432C", "#3F7FBF", "#E8E4DC", "#2B2B2B"
FLOOR = "#B9B4A6"
CN = 5


class Floor:
    def __init__(self, gx, gy, ox=0, oy=0, floor=True):
        self.L = {"gx": gx, "gy": gy, "ox": ox, "oy": oy, "floor": floor}
        self.cx, self.cy = gx * CN, gy * CN
        self.tiles = [[None] * self.cx for _ in range(self.cy)]
        self.hw = [[None] * self.cx for _ in range(self.cy + 1)]
        self.vw = [[None] * (self.cx + 1) for _ in range(self.cy)]

    def tile(self, i, j, tid, face, color):
        self.tiles[j][i] = {"id": tid, "face": face, "color": color}

    def stair(self, i, j, levels, color):
        self.tiles[j][i] = {"stair": levels, "color": color}

    def wall(self, k, i, j, *stack):
        arr = self.hw if k == "h" else self.vw
        arr[j][i] = list(stack)

    def ring(self, x0, y0, x1, y1, *stack):
        for i in range(x0, x1):
            self.wall("h", i, y0, *stack)
            self.wall("h", i, y1, *stack)
        for j in range(y0, y1):
            self.wall("v", x0, j, *stack)
            self.wall("v", x1, j, *stack)

    def fill(self, x0, y0, x1, y1, tid, face, color):
        for j in range(y0, y1):
            for i in range(x0, x1):
                self.tile(i, j, tid, face, color)


def W(shape="intact", pat="blocks", top="socket", color=STONE):
    return {"shape": shape, "pattern": pat, "top": top, "color": color}


def main():
    # ---------------------------------------------------------------- floor 1: landscape + castle base (2 walls high)
    f1 = Floor(4, 2)
    f1.fill(0, 0, 20, 10, 2, 0, GRASS)                                        # lawn
    for j in range(10):
        for i in range(20):
            d = math.hypot(i - 3.0, j - 2.5)
            if d < 2.7:
                f1.tile(i, j, 4, 0, WATER)                                     # lake
            elif d < 3.5:
                f1.tile(i, j, 3, 0, SAND)                                      # shore
    for (i, j) in [(0, 7), (1, 7), (2, 7), (2, 8), (3, 8), (4, 8), (5, 8), (5, 7), (6, 7), (7, 7), (8, 7), (9, 7)]:
        f1.tile(i, j, 1, 0, WOOD)                                              # path (dirt)
    f1.tile(7, 3, 2, 1, GRASS)
    f1.tile(8, 1, 2, 1, GRASS)
    f1.fill(10, 0, 20, 10, 0, 0, FLOOR)                                        # castle floor
    f1.fill(12, 4, 18, 9, 2, 1, RED)                                           # great hall carpet (tiles)
    f1.stair(12, 8, 2, "#D9C48A")                                              # spiral stair to floor 2
    lo, hi = W("intact", "blocks", "socket"), W("intact", "blocks", "socket")
    f1.ring(10, 0, 20, 10, lo, hi)
    f1.wall("v", 10, 7, W("door", "blocks", "socket", "#6B4A2F"), W("intact", "blocks", "socket"))        # gate
    for i in (12, 16):
        f1.wall("h", i, 10, lo, W("window_round", "blocks", "socket"))
        f1.wall("h", i, 0, lo, W("window_round", "blocks", "socket"))
    for j in (2, 5):
        f1.wall("v", 20, j, lo, W("window_round", "blocks", "socket"))
    for i in range(10, 20):                                                    # hall / north rooms
        f1.wall("h", i, 3, lo, hi)
    f1.wall("h", 11, 3, W("door", "blocks", "socket", WOOD), hi)
    f1.wall("h", 18, 3, W("door", "blocks", "socket", WOOD), hi)
    for i in (14, 16):
        for j in range(0, 3):
            f1.wall("v", i, j, lo, hi)
    f1.wall("v", 14, 1, W("door", "blocks", "socket", WOOD), hi)
    f1.wall("v", 16, 1, W("door", "blocks", "socket", WOOD), hi)

    # ---------------------------------------------------------------- floor 2: rooms over the castle (2 walls high)
    f2 = Floor(2, 2, 2, 0)
    f2.fill(0, 0, 10, 10, 1, 1, WOOD)                                          # planks
    f2.tiles[8][2] = None                                                      # hole for the stair coming up from floor 1
    f2.stair(4, 4, 2, "#D9C48A")                                               # stair to floor 3 (cell empty on floor 3)
    b = W("intact", "brick", "socket", "#9D432C")
    f2.ring(0, 0, 10, 10, b, b)
    for i in (2, 7):
        f2.wall("h", i, 0, W("window_square", "brick", "socket", "#9D432C"), b)
        f2.wall("h", i, 10, W("window_square", "brick", "socket", "#9D432C"), b)
    for j in (2, 7):
        f2.wall("v", 0, j, W("window_square", "brick", "socket", "#9D432C"), b)
        f2.wall("v", 10, j, W("window_square", "brick", "socket", "#9D432C"), b)
    for j in range(10):
        f2.wall("v", 5, j, b, b)
    for i in range(10):
        f2.wall("h", i, 5, b, b)
    d = W("door", "brick", "socket", WOOD)
    for j in (2, 7):
        f2.wall("v", 5, j, d, b)
    for i in (2, 7):
        f2.wall("h", i, 5, d, b)

    # ---------------------------------------------------------------- floor 3: curtain wall (1 high) + tower (2 high)
    f3 = Floor(2, 2, 2, 0)
    f3.fill(0, 0, 10, 10, 0, 0, "#A39F94")
    f3.fill(4, 4, 6, 6, 1, 1, WOOD)
    f3.tiles[4][4] = None                                                      # the stair from floor 2 comes up here
    f3.ring(0, 0, 10, 10, W("crenel", "courses", "flat", "#8E9089"))
    t1, t2 = W("intact", "courses", "socket"), W("intact", "courses", "socket")
    f3.ring(4, 4, 6, 6, t1, t2)
    f3.wall("h", 4, 4, W("door", "courses", "socket", WOOD), t2)
    f3.wall("h", 5, 6, W("window_round", "courses", "socket"), W("window_round", "courses", "socket"))
    f3.wall("v", 6, 5, W("window_square", "courses", "socket"), t2)

    # ---------------------------------------------------------------- floor 4: battlements on top of the tower (no grid)
    f4 = Floor(2, 2, 2, 0, floor=False)
    f4.ring(4, 4, 6, 6, W("crenel", "courses", "flat"))

    fl = [f1, f2, f3, f4]
    out = {"v": 2, "n": 4, "layers": [f.L for f in fl], "tiles": [f.tiles for f in fl], "hw": [f.hw for f in fl], "vw": [f.vw for f in fl]}
    dst = os.path.join(ROOT, "site", "demos")
    os.makedirs(dst, exist_ok=True)
    with open(os.path.join(dst, "castle.json"), "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    n = sum(len(c) for f in fl for a in (f.hw, f.vw) for r in a for c in r if c)
    print("walls %d, tiles %d, stairs %d" % (n, sum(1 for f in fl for r in f.tiles for c in r if c and "id" in c),
                                              sum(1 for f in fl for r in f.tiles for c in r if c and "stair" in c)))


if __name__ == "__main__":
    main()
