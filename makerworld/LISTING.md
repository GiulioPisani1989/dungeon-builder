# MakerWorld listing – ready to paste

## Title
**Dungeon Builder – modular snap-together dungeon system + free web tool (A1 mini, no supports)**

## Short summary (one line)
Design your dungeon in the browser, print it without supports: interlocking 5×5 base grids, loose double-sided tiles (1-inch cells), stackable walls with doors and windows, multi-floor and a light 2D mode.

## Description (paste as is)

**Dungeon Builder** is a free, modular, "Lego-like" dungeon system for D&D and other tabletop RPGs, made for the **Bambu Lab A1 mini**.
Everything plugs into a 5 × 5 **base grid**, so you can build any room, any size, over several floors – and take it apart and store it again.

**🔧 Free web tool – design it, then get the 3MF files:**
https://giuliopisani1989.github.io/dungeon-builder/
Place tiles and walls in 3D, choose colours, press **3MF** and open the files in Bambu Studio. No install, no account. The tool lists exactly what you need to print.

**What is in the system**
- **Base grid 5 × 5** – 167 mm plate, 25 cells. Grids click together side by side (alternating tabs and notches, 0.3 mm total tolerance), so you can expand to any size. Cells take **standard 25.4 mm (1 inch) miniature bases**.
- **Tiles** – loose, **double-sided** floor tiles (5 tiles × 2 faces = 10 terrains): Flagstone / Gravel, Dirt / Planks, Grass / Tiles, Sand / Cracked earth, Water / Ice. Drop them in from the top or the bottom, flip them to change terrain, print them in any colour.
- **Walls** – 25.4 mm tall, stackable. Pegs underneath lock into the grid; the top is a **socket** (extendable: another wall or a whole new floor on top), **double pegs**, or **flat**. Shapes: intact, round window, square window, hinged door, runes, cage, broken, crenellated. 10 stone / brick / wood patterns.
- **Doors and window frames** – separate inserts that snap into the wall (the door leaf really opens).
- **2D grid** – a very thin (0.85 mm), light grid for flat battle maps: same tiles and joints, no walls, much less plastic.

**Designed to print without supports** – 45° chamfers, walls printed lying flat, 0.2 mm clearance. One colour per plate.

**Files in this upload**
- **`Dungeon-Builder_ALL-PARTS.3mf`** – one project with every part, ready for Bambu Studio, **one colour per plate** (6 plates, 29 parts, one piece of each; use *Arrange / clone* for more):
  plate 1 the 3D base grid (white) · plate 2 the thin 2D grid (white) · plate 3 grey: all wall shapes (intact, round window, square window, door, runes, cage, broken, crenellated), the 10 wall patterns, the socket / double-peg / flat tops, plus the flagstone/gravel and water/ice tiles · plate 4 brown: dirt/planks tile, door leaf and window frames · plate 5 green: grass/tiles tile · plate 6 tan: sand/cracked-earth tile.
  The colours are only suggestions – recolour any plate in the slicer.
- **`Dungeon-Builder_ALL-STL.zip`** – the same 29 parts as individual STL files (print orientation), sorted in folders: grids, tiles, walls, doors_and_windows.
For bigger dungeons use the web tool: it counts everything and exports the plates for you.

**Quick guide for one 5 × 5 room:** 1 base grid · 25 tiles (any mix) · about 20 walls (4 sides of 5, windows and a door as you like).

**Print settings** (the included 3MF uses the stock Bambu Studio A1 mini profile): PLA · 0.4 mm nozzle · 0.20 mm layer · Textured PEI plate · **no supports**. No custom Z offset or first-layer tweaks are embedded – if your nozzle is too close on the first layer, adjust the Z offset in your own calibration.

**Assembly**
1. Press the grids together side by side. 2. Drop in the tiles. 3. Stand the walls on the ribs (tongue in the groove, pegs through the slots). 4. Stack walls or add a grid on top for the next floor. 5. Doors and window frames: lift the insert ~0.7 mm so the pins enter the holes, then drop it.
If the fit is too tight or too loose on your printer, change `JOINT_CLR` / `CLEAR` in the open-source generator and rebuild.

**Claude skill (optional):** if you use Claude Code, tell it: *Install the dungeon-builder skill from github.com/GiulioPisani1989/dungeon-builder*. Then just describe the dungeon you want and it writes the file for the web tool.

**Open source & license**
Code (generators + web tool): MIT. Models, STL/3MF files and patterns: **CC BY-NC 4.0** (free to print and remix for non-commercial use, with credit).
Source: https://github.com/GiulioPisani1989/dungeon-builder

*Not affiliated with Bambu Lab.*

## Tags (space-separated single words, max 100 characters in total)
dungeon dnd tabletop rpg terrain modular tiles walls battlemap miniatures nosupports a1mini snapfit

## Category / license
Category: Toys & Games → Tabletop / Role-playing. License on MakerWorld: **Creative Commons – Attribution – Non-Commercial (CC BY-NC)**.

## Suggested gallery pictures
`docs/screenshot.png` (the web tool). Add photos of the printed grid, a built room and the door/window frame close-ups.

---

# Repository description (GitHub "About" box)

**Description:** Free modular print-in-place dungeon system for D&D (Bambu A1 mini) + browser tool that exports ready-to-print 3MF files.
**Website:** https://giuliopisani1989.github.io/dungeon-builder/
**Topics:** `dungeon` `dnd` `tabletop-rpg` `3d-printing` `bambu-lab` `3mf` `terrain` `threejs` `manifold3d` `github-pages`

# Deploy notes

- Pages source: **GitHub Actions** (Settings → Pages). Every push to `main` runs `.github/workflows/pages.yml`: it installs the requirements,
  runs `scripts/build_site.py` (≈40 s, generates the 160 pieces as compressed STL) and publishes `dist/`.
- Live site: https://giuliopisani1989.github.io/dungeon-builder/ (the browser caches pages for 10 minutes: Ctrl+F5 after a deploy).
- Local test: `pip install -r requirements.txt && python scripts/build_site.py && cd dist && python -m http.server 8000`.
