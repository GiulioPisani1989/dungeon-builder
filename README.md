# Dungeon Builder

**A free, modular, print-in-place dungeon system for tabletop RPGs (D&D and friends) – and the web tool to design it.**

Design your dungeon in the browser, press one button and get ready-to-print **3MF files for the Bambu Lab A1 mini**
(180 × 180 mm bed): single double-sided floor tiles, stackable walls, doors and window frames, and the interlocking base
grids that hold everything together. No supports, one colour per plate, no account, no install.

> **Open the tool: https://giuliopisani1989.github.io/dungeon-builder/**

![Dungeon Builder](docs/screenshot.png)

![Demo castle: 4 floors, turning and adding / removing floors](makerworld/images/Dungeon-Builder_09_castle_turntable.gif)

*The built-in demo (button **Demo castle**): lake, lawn, path and a small graveyard on floor 1, a two-wall high castle with a furnished great hall, bedroom, treasury and bath, furnished rooms above, curtain wall + tower, battlements.*

## What is it?

A "Lego-like" dungeon system built around a **base grid** that every other piece plugs into:

| Piece | What it does |
|---|---|
| **Base grid 5 × 5** | A 167 mm plate with 25 square cells. Each cell holds one loose tile **from the top or from the bottom**. The ribs between the cells carry the walls. Grids interlock side by side (alternating tabs/notches, 0.3 mm total tolerance) so you can build any size. White PLA. |
| **Tiles (25.0 mm)** | Loose, double-sided floor tiles that sit in standard **25.4 mm (1 inch)** cells. 5 tiles × 2 faces = 10 terrains: Flagstone / Gravel, Dirt / Planks, Grass / Tiles, Sand / Cracked earth, Water / Ice. Pick any colour per tile. Flip them over to change terrain. |
| **Walls** | One wall per cell edge, 25.4 mm tall, with pegs underneath that lock into the grid. The top can be a **socket** (another wall or a whole new floor plugs on top, so the dungeon extends upwards), **double pegs**, or **flat** (truncated). Shapes: intact, round window, square window, door, runes, cage, broken, crenellated. 10 stone/brick/wood patterns. |
| **Doors & window frames** | Separate parts that snap into holes in the wall (the door leaf really swings; the window frames are cross-barred inserts). |
| **Spiral stairs** | A one-cell staircase (1, 2 or 3 walls high) that drops into a cell like a tile and rises through the empty cell of the next floor's grid. Solid steps, prints upright without supports. |
| **Objects** | Columns (round / square, 1-3 walls high: the top ends at the wall layer so a column carries the next floor), furniture (bed, bathtub, cart, table, chair, chest, barrel, wardrobe, wash basin, toilet, safe), decoration (altar, candelabra, fire pit, explosives, tomb, skulls and bones, statue) and trees. Each one is built **on the tile you have selected** (same face, same colour) and printed **fused with it**. Bed, bathtub and cart need two neighbouring tiles: they are printed as one piece, joined by a small bridge over the grid rib. Props larger than a tile are scaled down to fit (23.4 mm). |
| **2D mode** | Only want a flat battle map? Switch it on: a much thinner and lighter grid (0.85 mm, ~80 % less plastic than the wall grid) with the same tiles (they drop in from the top) and joints, no walls. |

Everything is designed to print **without supports**: 45° chamfers instead of overhangs, walls laid flat, pegs sized with 0.2 mm
clearance per side.

## How to use it

1. Open the tool and pick the number of **floors** and **grids** (each grid is 5 × 5 cells). A floor can also have *no*
   printed grid: its walls then stack directly on the walls of the floor below.
2. Choose the **Tile** tool: pick a terrain pill (the two faces are side by side – click the one you want on top) and a colour,
   then click cells.
3. Choose the **Wall** tool: pick shape, top connection, pattern and colour, then click the edge you want. Use **Erase** to remove. **Save / Load .json** keeps your dungeon.
4. Walls **stack**: click a wall that has a *socket* top again and the new wall is added on top (up to 4 high, whatever its own top is); Erase removes the top one. A floor is as high as its tallest stack. Each floor can have its own position (in grids), so an upper floor can cover just part of the one below; tick *hide the floors above* to work on a lower floor.
5. **Object** tool: pick the tile (face + colour) first, then an object, set its height in walls (stairs and columns), turn it with the rotate button next to *Object* (&#8635;), and click a cell. Stairs: leave the same cell empty on the floor above. Erase removes an object together with its tile(s).
6. Click a section title in the side panel to fold it. Orbit with the middle mouse button (you can also look from below), pan with the right button, zoom with the wheel, or use the view cube.
7. **Parts list** shows exactly what you need to print. **3MF** builds the files: open them in **Bambu Studio** and print.

### What you need to print

- A **Bambu Lab A1 mini** (180 × 180 mm bed). The files are made for it; the plate size (167 mm) is the reason the grid is 5 × 5.
- **PLA**, 0.4 mm nozzle, 0.2 mm layers. Textured PEI plate recommended (what the exported project selects).
- Filament colours as you like; the export uses up to 4 per file (AMS slots) and **never mixes colours on one plate**.
  If you pick more than 4 colours you get several files.
- **Settings:** the exported 3MF uses the **stock Bambu Studio A1 mini profile** (0.20mm Standard, Generic PLA, Textured PEI, no supports): no custom Z offset, first-layer speed or flow tweaks. If your nozzle is too close to the bed on the first layer, adjust the Z offset / first layer in your own printer calibration.
- Calibrated printer: the joints use **0.3 mm total** (0.15 mm per side) and the tiles **0.2 mm per side**. If your parts are too tight or
  too loose, change `JOINT_CLR` / `CLEAR` in `generator/grid.py` and rebuild.

### Assembling

1. Press the grids together side by side – the tabs of one fit the notches of the next and click into one plate.
2. Drop the tiles into the cells (from the top or from the bottom); push them out from the other side to change them.
3. Stand the walls on the ribs: the tongue goes into the groove and the pegs through the slots. Stack walls with socket tops to build up.
4. Put a grid on top of a wall layer to start the next floor.
5. Doors and window frames: lift the leaf/frame about 0.7 mm so the pins go into the holes and drop it in place.

## Let Claude design it for you (Claude Code skill)

The repo contains a Claude Code skill, [`.claude/skills/dungeon-builder/SKILL.md`](.claude/skills/dungeon-builder/SKILL.md). Open the
repository folder in [Claude Code](https://claude.com/claude-code) and describe the dungeon you want, for example
*"a ruined castle with a lake, a two-wall high keep with a great hall, bedrooms upstairs, a spiral stair and a tower with battlements"*.
Claude writes a small script with the skill's `dungeon_lib.py`, checks it with `validate_dungeon.py` (stacking, stairs, 2-tile
props...) and gives you a `my-dungeon.json`. Claude can also show it to you straight away: `python .claude/skills/dungeon-builder/scripts/preview_dungeon.py my-dungeon.json` opens your browser on it, `--online` opens this web tool with the dungeon inside the link, `--png` / `--gif` render an image headlessly. You can also drop the .json file on the page, or open `...?load=file.json` / `...#d=<gzip+base64url>` links. Then tweak it and press **3MF**.
`example_castle.py` (the demo castle) is the worked example.

**Install as a plugin** (inside Claude Code):

```text
/plugin marketplace add GiulioPisani1989/dungeon-builder
/plugin install dungeon-builder@dungeon-builder
```

**Already have a project?** The skill is self-contained: copy just that folder into your project (`<your-repo>/.claude/skills/dungeon-builder`) or into `~/.claude/skills/` (available everywhere). No need to clone or build the rest:

```bash
git clone --depth 1 https://github.com/GiulioPisani1989/dungeon-builder.git /tmp/dungeon-builder
cp -r /tmp/dungeon-builder/.claude/skills/dungeon-builder <your-repo>/.claude/skills/        # or ~/.claude/skills/
```

Then ask Claude in that project for a dungeon. Optional, for screenshots: `pip install playwright pillow && playwright install chromium`.

## Run it yourself

The site is 100 % static. The printable pieces are generated by the Python scripts in `generator/` and compressed into
`dist/meshes/`:

```bash
pip install -r requirements.txt        # manifold3d, numpy, Pillow
python scripts/build_site.py           # ~40 s, writes dist/ (about 80 MB of compressed STL)
cd dist && python -m http.server 8000  # open http://localhost:8000
```

Opening `index.html` straight from the disk does not work (browsers block `fetch` on `file://`), use any static server.

Every push to `main` is built and deployed by GitHub Actions (`.github/workflows/pages.yml`). To use your own fork:
*Settings → Pages → Source: GitHub Actions*.

### Change the dimensions

All sizes are plain constants at the top of the generator files:

- `generator/grid.py` – cell pitch, rib width, plate thickness, chamfer, joint tolerance, slots, 2D grid (`FLAT_*`)
- `generator/tiles.py` – tile size, relief depth, the 10 surface patterns (each one is also exported as an SVG in `patterns/`)
- `generator/walls.py` – wall thickness/height, patterns, shapes, door and window-frame parameters

Run `python scripts/build_site.py` again and the tool picks up the new parts.

## Repository layout

```
generator/   Python (manifold3d) generators: grid.py, tiles.py, walls.py, stairs.py, objects.py
objects/     the low-poly prop STL files (furniture, columns, trees...) used by objects.py
scripts/     build_site.py – generates all pieces and assembles the static site
.claude/     the Claude Code skill (dungeon-builder) with its own scripts: dungeon_lib.py, validate_dungeon.py, preview_dungeon.py, example_castle.py
site/        the web tool (index.html, export3mf.js, three.js, 3MF settings for the A1 mini)
patterns/    the surface patterns as SVG
docs/        screenshots
makerworld/  one 3MF with every part + a zip with all STL files, PDF guide, cover images and video, and the MakerWorld listing/form text
```

## Status and roadmap

This is a first public version. Done since: wall stacking, floors with an offset, spiral stairs, demo castle. Planned: combining tiles and walls into larger prefab rooms, colour-change (multi-colour per plate) printing, corner
pieces for walls, more terrains and wall styles. Ideas and pull requests are welcome.

## License

- **Code** (generators, web tool, scripts): [MIT](LICENSE)
- **Models, 3MF/STL files and patterns:** [CC BY-NC 4.0](LICENSE-MODELS.md) – free to print and remix for non-commercial use, with credit.

Not affiliated with Bambu Lab. "Bambu Lab" and "A1 mini" are trademarks of their owners; the bundled project settings are
the stock Bambu Studio A1 mini profile.
