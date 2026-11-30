---
name: dungeon-builder
description: Design a printable modular D&D dungeon from a plain-language description (floors, rooms, walls, doors, windows, stairs, furniture, terrain) and produce a JSON file that the Dungeon Builder web tool opens ("Load .json") and exports as 3MF for the Bambu Lab A1 mini. Use when the user asks to create, design, generate or modify a dungeon, castle, tower, tavern, crypt, house or map with this project.
---

# Dungeon Builder skill

> **Where the scripts are:** `scripts/` next to this SKILL.md (`dungeon_lib.py`, `validate_dungeon.py`, `preview_dungeon.py`,
> `example_castle.py`). Below, `$SKILL` means this skill's folder (e.g. `.claude/skills/dungeon-builder` in a project, or
> `~/.claude/skills/dungeon-builder` when installed for the user). Nothing else from the repository is needed.

You turn a description like *"a two-floor tavern with a cellar bar, three bedrooms upstairs, a garden with a well"* into a
dungeon file for this repository's web tool. You do not need a browser or a printer: you write a small Python script
with `$SKILL/scripts/dungeon_lib.py`, check it with `$SKILL/scripts/validate_dungeon.py`, and hand the user a `.json` file.

## Workflow

1. **Understand the request.** Size (how many 5 x 5 grids), number of floors, rooms and what is in them, outdoor terrain, doors,
   windows, stairs, mood/materials. If something important is missing, make a sensible choice and say what you chose;
   ask only when the answer changes the whole layout.
2. **Sketch on a cell grid first** (write the room rectangles and floor plan as comments in the script). One cell = 25.4 mm
   (1 inch, a standard miniature base). One grid = 5 x 5 cells = 167 mm plate; grids snap together side by side (max 4 x 4 per floor).
3. **Write a script** `my_dungeon.py` (in the user's project, not inside the skill) that starts with
   `import sys; sys.path.insert(0, r"$SKILL/scripts")` and `from dungeon_lib import *`, and ends with
   `save("my-dungeon.json", [floor1, floor2, ...])`. `$SKILL/scripts/example_castle.py` is a complete worked example
   (4 floors, 296 walls, 60 props, 2 stairs): copy its style.
4. **Validate:** `python $SKILL/scripts/validate_dungeon.py my-dungeon.json`. Fix every `ERROR`; read every `warning` (they usually mean a
   stair that does not meet the floor above). Repeat until `OK`.
5. **Preview, no "Load .json" needed:**
   * `python $SKILL/scripts/preview_dungeon.py my-dungeon.json --png preview.png` renders a screenshot headlessly with the ONLINE tool (needs
     `pip install playwright pillow && playwright install chromium` once; inside the dungeon-builder repo it builds and uses a local copy instead). **Look at the PNG
     yourself** (Read the image) and fix what you see: missing walls, a stair that does not reach the floor above, props in the wrong room.
     `--gif out.gif` makes a turntable.
   * For the user: `python $SKILL/scripts/preview_dungeon.py my-dungeon.json` opens their browser on the dungeon with the web tool
     (the dungeon is inside the link: no install, no Load button); `--link` just prints that link.
6. **Deliver:** give the user the `.json`, the preview image/link, and a short summary (floors, walls, tiles, objects; the tool's
   *Parts list* button gives the exact print numbers). They can edit it in the tool (drop the .json on the page or **Load .json**) and
   press **3MF** for the print files.

## The model (what the JSON holds)

`Floor(gx, gy, ox=0, oy=0, floor=True)`: a floor of `gx x gy` grids (each 5 x 5 cells) whose lower-left grid sits at grid position
`(ox, oy)` (so an upper floor can cover only part of the floor below; always use whole grids). `floor=False` means no printed
plate: the walls of that floor stack directly on the walls below (battlements, a second tower level).

Cells are `(x, y)` with x to the right, y away from the viewer, `0 <= x < 5*gx`.

| call | meaning |
|---|---|
| `f.tile(x, y, id, face, "#hex")` | one tile. `id` 0..4, `face` 0 or 1 (see table) |
| `f.fill(x0, y0, x1, y1, id, face, "#hex")` | tiles in `x0 <= x < x1`, `y0 <= y < y1` |
| `f.wall("h"\|"v", i, j, *stack)` | wall stack on an edge: `"h"` runs along x at y = j above column i, `"v"` runs along y at x = i beside row j |
| `f.ring(x0, y0, x1, y1, *stack)` | walls all around a rectangle (edges `x0..x1`, `y0..y1`) |
| `f.stair(x, y, levels, "#hex")` | spiral staircase, 1..3 walls high |
| `f.obj(x, y, name, "#hex", tid, face, rot=0, h=0, two=False)` | prop fused with a tile of type `tid/face`; `two=True` for 2-tile props |
| `W(shape, pattern, top, "#hex")` | one wall (a stack entry) |

**Tiles (double sided):** id 0 Flagstone / Gravel, 1 Dirt / Planks, 2 Grass / Tiles, 3 Sand / Cracked earth, 4 Water / Ice. Pick the
colour freely (`STONE, SAND, WOOD, GRASS, RED, WATER, PALE, DARK, FLOOR` are defined in `dungeon_lib`). One colour per printed plate.

**Walls:** shapes `intact, window_round, window_square, door, rune, cage, broken, crenel`; patterns `brick, blocks, rubble, planks, rock,
courses, herringbone, logs, timber, cobblemix` (rune uses runes, cage uses brick); tops `socket` (accepts another wall or a grid above),
`peg` (double pegs), `flat`. `broken` and `crenel` always have a flat top. A wall edge holds a **stack**: `f.wall("h", 3, 0, W(top="socket"), W("window_round", top="socket"))`
is two walls high. **Only a wall with a `socket` top may have another wall above it**, and so may a wall that carries a floor above:
give every wall that has something on top a `socket` top. Max 4 high. The wall height of a floor = its tallest stack (min 1);
the next floor's grid sits on top of that (so a floor with a 2-high keep makes the whole next level 2 walls higher).
Doors and windows come with a separate leaf/frame part automatically.

**Objects (`obj`)** are built on the tile you give (same face and colour) and printed fused with it, so the prop takes the tile colour
(use `PALE` for marble/bone, `WOOD` for furniture, `STONE` for iron/stone, `GRASS` for trees, ...):
`column_round, column_square` (needs `h` = 1..3 walls: use the floor's wall height so the column carries the grid above), `table, chair,
chest, barrel, wardrobe, bath` (wash basin), `toilet, safe, altar, candelabra, fire_pit, explosives, tomb, skulls, statue, tree_bare, tree_leafy`
and the 2-tile props `bed, bathtub, cart` (`two=True`; `rot` 0/90/180/270 is the direction of the second tile: 0 = +x, 90 = +y, 180 = -x, 270 = -y;
no wall may stand between the two tiles). Props wider than a tile are scaled down automatically. Rotation matters for beds, tables,
statues, tombs.

**Stairs:** a spiral staircase occupies one cell and rises through the **empty** cell (no tile, no object) of the next floor's grid at
the same position. Its height must equal the floor's wall height (`1, 2 or 3`) so that it meets the floor above (the validator warns
otherwise). Put it in a room with free space; leave the cell above empty. Stairs have their own foot, no tile under them.

## Layout rules that keep a print buildable

* A wall belongs on a cell edge; walls on adjacent rooms share the edge (one wall, not two).
* Give each room at least one door (`W("door")` in the lowest level of a stack) unless it is meant to be sealed. Doors and windows
  are in the wall they replace; put windows above eye level in the second tier of a 2-high wall, or in a 1-high wall.
* Upper floors: place the grid over a lower floor's walls (`ox, oy` in whole grids). Walls under an upper grid should be socket tops.
* Floors above need tiles (or objects) on every cell that people will walk on; leave only stair/stairwell cells empty.
* One colour per print plate: reuse a small palette (4-6 colours total keeps the number of files low). 296 walls + 330 tiles is already a
  big job (dozens of plates): for a "print me this" request aim for something that fits a few plates, and offer the grand version separately.
* The printer is a Bambu Lab A1 mini (180 x 180 mm bed); the tool packs parts automatically. Walls print lying flat, no supports.

## Example (a small two-floor house)

```python
import sys
sys.path.insert(0, r"$SKILL/scripts")      # replace $SKILL with the real folder
from dungeon_lib import *

g = Floor(1, 1)                                   # 5 x 5 cells
g.fill(0, 0, 5, 5, 1, 1, WOOD)                    # planks floor
g.ring(0, 0, 5, 5, W("intact", "timber", "socket", WOOD))
g.wall("h", 2, 0, W("door", "timber", "socket", WOOD))          # front door (lowest tier)
g.wall("v", 0, 2, W("window_square", "timber", "socket", WOOD))
g.obj(3, 3, "table", WOOD, 1, 1)
g.obj(2, 3, "chair", WOOD, 1, 1)
g.obj(0, 4, "bed", WOOD, 1, 1, two=True)                        # bed at (0,4)+(1,4)
g.stair(4, 4, 1, PALE)                            # to the upper floor

up = Floor(1, 1)                                  # same position, 1 wall higher
up.fill(0, 0, 5, 5, 1, 1, WOOD)
up.tiles[4][4] = None                              # stairwell: the stair comes up here
up.ring(0, 0, 5, 5, W("intact", "timber", "flat", WOOD))
save("my-dungeon.json", [g, up])
```

Then `python $SKILL/scripts/validate_dungeon.py my-dungeon.json`.

## Editing an existing dungeon

The tool's **Save .json** and `save()` write the same format: load the JSON, change the arrays (or rebuild with `dungeon_lib`) and
re-validate and preview. Keep the user's existing layout unless asked to change it.

## Licence

Code MIT, models CC BY-NC 4.0 (credit "Dungeon Builder by GiulioPisani1989"). Say so if the user plans to sell prints.
