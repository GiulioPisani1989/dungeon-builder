"""Check a dungeon JSON (Save .json of the tool, or dungeon_lib.save) against the rules of the system.

    python scripts/validate_dungeon.py my-dungeon.json

Errors (the tool would refuse or the print would not work) -> exit code 1. Warnings are design hints.
"""
import json
import sys

PATTERNS = {"brick", "blocks", "rubble", "planks", "rock", "courses", "herringbone", "logs", "timber", "cobblemix", "runes"}
SHAPES = {"intact", "window_round", "window_square", "door", "rune", "cage", "broken", "crenel"}
TOPS = {"socket", "peg", "flat"}
OBJECTS = {"column_round": 1, "column_square": 1, "bed": 2, "bathtub": 2, "cart": 2, "table": 1, "chair": 1, "chest": 1, "barrel": 1,
           "wardrobe": 1, "bath": 1, "toilet": 1, "safe": 1, "altar": 1, "candelabra": 1, "fire_pit": 1, "explosives": 1, "tomb": 1,
           "skulls": 1, "statue": 1, "tree_bare": 1, "tree_leafy": 1}
VARIABLE_HEIGHT = {"column_round", "column_square"}
MAX_STACK, MAX_FLOORS, MAX_GRIDS, CN = 4, 6, 4, 5
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def main(path):
    d = json.load(open(path))
    err, warn = [], []
    n = d["n"]
    if not 1 <= n <= MAX_FLOORS:
        err.append("floors must be 1..%d (got %d)" % (MAX_FLOORS, n))
    heights = []
    for l in range(n):
        L = d["layers"][l]
        gx, gy = L["gx"], L["gy"]
        cx, cy = gx * CN, gy * CN
        tag = "floor %d" % (l + 1)
        if not (1 <= gx <= MAX_GRIDS and 1 <= gy <= MAX_GRIDS):
            err.append("%s: grids must be 1..%d per side" % (tag, MAX_GRIDS))
        T, HW, VW = d["tiles"][l], d["hw"][l], d["vw"][l]
        if len(T) != cy or any(len(r) != cx for r in T):
            err.append("%s: tiles array is not %dx%d" % (tag, cx, cy))
            continue
        if len(HW) != cy + 1 or len(VW) != cy:
            err.append("%s: wall arrays have the wrong size" % tag)
            continue
        h = 1
        for arr, kind in ((HW, "h"), (VW, "v")):
            for j, row in enumerate(arr):
                for i, st in enumerate(row):
                    if not st:
                        continue
                    h = max(h, len(st))
                    if len(st) > MAX_STACK:
                        err.append("%s: %swall (%d,%d) is %d high (max %d)" % (tag, kind, i, j, len(st), MAX_STACK))
                    for k, w in enumerate(st):
                        if w["shape"] not in SHAPES or w["top"] not in TOPS or w["pattern"] not in PATTERNS:
                            err.append("%s: %swall (%d,%d) level %d has an unknown shape/top/pattern" % (tag, kind, i, j, k))
                        if k < len(st) - 1 and w["top"] != "socket":
                            err.append("%s: %swall (%d,%d) level %d has top '%s': only a socket top can carry another wall" % (tag, kind, i, j, k, w["top"]))
                        if w["shape"] in ("broken", "crenel") and w["top"] != "flat":
                            warn.append("%s: %swall (%d,%d) %s is always printed with a flat top" % (tag, kind, i, j, w["shape"]))
        heights.append(h)
        for j in range(cy):
            for i in range(cx):
                c = T[j][i]
                if not c:
                    continue
                if not L["floor"]:
                    err.append("%s has no floor grid but has tiles" % tag)
                    break
                if "stair" in c:
                    if c["stair"] not in (1, 2, 3):
                        err.append("%s: stair (%d,%d) height must be 1..3" % (tag, i, j))
                    continue
                if "link" in c:
                    m = T[j + c["link"][1]][i + c["link"][0]] if 0 <= j + c["link"][1] < cy and 0 <= i + c["link"][0] < cx else None
                    if not m or "obj" not in m:
                        err.append("%s: linked tile (%d,%d) has no object cell to point at" % (tag, i, j))
                    continue
                if "obj" in c:
                    o = c["obj"]
                    if o not in OBJECTS:
                        err.append("%s: unknown object '%s' at (%d,%d)" % (tag, o, i, j))
                        continue
                    if c["rot"] not in (0, 90, 180, 270):
                        err.append("%s: object (%d,%d) rot must be 0/90/180/270" % (tag, i, j))
                        continue
                    if OBJECTS[o] == 2:
                        dx, dy = DIRS[c["rot"] // 90]
                        i2, j2 = i + dx, j + dy
                        p = T[j2][i2] if 0 <= i2 < cx and 0 <= j2 < cy else None
                        if not p or p.get("link") != [-dx, -dy]:
                            err.append("%s: %s at (%d,%d) needs a linked second tile at (%d,%d)" % (tag, o, i, j, i2, j2))
                        else:                                          # a wall between the two tiles
                            e = HW[max(j, j2)][i] if dy else VW[j][max(i, i2)]
                            if e:
                                err.append("%s: a wall stands between the two tiles of %s at (%d,%d)" % (tag, o, i, j))
                    if o in VARIABLE_HEIGHT and c.get("h") not in (1, 2, 3):
                        err.append("%s: %s at (%d,%d) needs h = 1..3 (walls)" % (tag, o, i, j))
    # relations between floors
    for l in range(n):
        L = d["layers"][l]
        if l and L["floor"]:
            lo = d["layers"][l - 1]
            if not lo["floor"] and l - 1 == 0:
                warn.append("floor %d: the floor below has no grid" % (l + 1))
            if L["ox"] < lo["ox"] or L["oy"] < lo["oy"] or L["ox"] + L["gx"] > lo["ox"] + lo["gx"] or L["oy"] + L["gy"] > lo["oy"] + lo["gy"]:
                warn.append("floor %d sticks out of floor %d: the overhang has nothing to stand on" % (l + 1, l))
        for j, row in enumerate(d["tiles"][l]):
            for i, c in enumerate(row):
                if c and "stair" in c:
                    if l + 1 < n:
                        U = d["layers"][l + 1]
                        ui, uj = i + (L["ox"] - U["ox"]) * CN, j + (L["oy"] - U["oy"]) * CN
                        inside = U["floor"] and 0 <= ui < U["gx"] * CN and 0 <= uj < U["gy"] * CN
                        if inside and d["tiles"][l + 1][uj][ui]:
                            warn.append("floor %d stair (%d,%d): the cell above must be EMPTY (no tile) so the stair can come through" % (l + 1, i, j))
                        if c["stair"] != heights[l]:
                            warn.append("floor %d stair (%d,%d) is %d high but the floor is %d walls high: it will not meet the floor above" % (l + 1, i, j, c["stair"], heights[l]))
                    else:
                        warn.append("floor %d stair (%d,%d) leads nowhere (last floor)" % (l + 1, i, j))
                if c and c.get("obj") in VARIABLE_HEIGHT and c.get("h") != heights[l] and l + 1 < n:
                    warn.append("floor %d column (%d,%d) is %d high but the floor is %d walls high" % (l + 1, i, j, c["h"], heights[l]))
    walls = sum(len(st) for l in range(n) for arr in (d["hw"][l], d["vw"][l]) for r in arr for st in r if st)
    objs = sum(1 for l in range(n) for r in d["tiles"][l] for c in r if c and "obj" in c)
    stairs = sum(1 for l in range(n) for r in d["tiles"][l] for c in r if c and "stair" in c)
    tiles = sum(1 for l in range(n) for r in d["tiles"][l] for c in r if c and "id" in c and "obj" not in c and "link" not in c)
    print("%d floors (heights in walls: %s) | %d walls | %d tiles | %d objects | %d stairs" % (n, heights, walls, tiles, objs, stairs))
    for w in warn:
        print("warning:", w)
    for e in err:
        print("ERROR:", e)
    if not err:
        print("OK" + (" (with warnings)" if warn else ""))
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
