"""Small helper library to describe a dungeon in Python and save it as a JSON file the web tool can open ("Load .json").

    from dungeon_lib import *
    f1 = Floor(2, 1)                       # 2 x 1 grids = 10 x 5 cells
    f1.fill(0, 0, 10, 5, 0, 0, FLOOR)      # tiles
    f1.ring(0, 0, 10, 5, W(), W())         # outer wall, two walls high
    save("my-dungeon.json", [f1])

Coordinates are cells: x to the right, y away from the front; a wall sits on a cell EDGE:
  hw[j][i]  horizontal wall along x at y = j, above cell column i      (0 <= j <= cells_y)
  vw[j][i]  vertical wall along y at x = i, next to cell row j          (0 <= i <= cells_x)
Every wall edge holds a STACK (list, bottom first). Only a wall with a "socket" top can have another wall on top.
"""
import json
import os

STONE, SAND, WOOD, GRASS, RED, WATER, PALE, DARK = "#8E9089", "#D9C48A", "#6B4A2F", "#4F8A2B", "#9D432C", "#3F7FBF", "#E8E4DC", "#2B2B2B"
FLOOR = "#B9B4A6"
CN = 5


class Floor:
    def __init__(self, gx, gy, ox=0, oy=0, floor=True):
        self.L = {"gx": gx, "gy": gy, "ox": ox, "oy": oy, "floor": floor}
        self.cx, self.cy = gx * CN, gy * CN
        self.used = set()
        self.tiles = [[None] * self.cx for _ in range(self.cy)]
        self.hw = [[None] * self.cx for _ in range(self.cy + 1)]
        self.vw = [[None] * (self.cx + 1) for _ in range(self.cy)]

    def tile(self, i, j, tid, face, color):
        self.tiles[j][i] = {"id": tid, "face": face, "color": color}

    def stair(self, i, j, levels, color):
        self.tiles[j][i] = {"stair": levels, "color": color}

    def obj(self, i, j, name, color, tid=1, face=1, rot=0, h=0, two=False):
        """a prop fused with a tile; two=True: bed/bathtub/cart also take the neighbour cell in direction rot"""
        dd = [(1, 0), (0, 1), (-1, 0), (0, -1)][rot // 90]
        base = {"id": tid, "face": face, "color": color}
        assert (i, j) not in self.used, (i, j)
        self.used.add((i, j))
        self.tiles[j][i] = dict(base, obj=name, rot=rot, h=h)
        if two:
            assert (i + dd[0], j + dd[1]) not in self.used, (i + dd[0], j + dd[1])
            self.used.add((i + dd[0], j + dd[1]))
            self.tiles[j + dd[1]][i + dd[0]] = dict(base, link=[-dd[0], -dd[1]])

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


def save(path, floors):
    """floors: list of Floor, lowest first. Writes the same JSON as the tool's Save button."""
    out = {"v": 2, "n": len(floors), "layers": [f.L for f in floors], "tiles": [f.tiles for f in floors],
           "hw": [f.hw for f in floors], "vw": [f.vw for f in floors]}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
