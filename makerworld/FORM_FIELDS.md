# MakerWorld – come compilare i campi (copia/incolla)

File da caricare, tutti in questa cartella (`makerworld/`):

| Dove | File |
|---|---|
| **File del modello (3MF)** | `Dungeon-Builder_ALL-PARTS.3mf` (6 piatti, un colore per piatto, 29 pezzi) |
| **Altri file / STL** | `Dungeon-Builder_ALL-STL.zip` |
| **Documentazione** | `Dungeon-Builder_Guide.pdf` (lista pezzi, impostazioni, assemblaggio) |
| **Video modelli** (≤30 s) | `images/Dungeon-Builder_video_orbit.mp4` (10 s, giro a 360°) |
| **Copertina 4:3** | `images/Dungeon-Builder_01_cover_4x3.jpg` |
| **Copertina 3:4** (app) | `images/Dungeon-Builder_02_cover_3x4.jpg` |
| **Immagini Modello** (4:3) | `images/Dungeon-Builder_03…07_*.jpg` e `08_web_tool.png` |
| **Foto reali** (≥3 viste) | **da fare tu**: le mie sono render, non foto. Vedi sotto. |

## Foto reali (obbligatorie, ≥3)
Scatta con luce morbida e sfondo neutro: (1) la griglia 5×5 stampata con i tile dentro, vista dall'alto; (2) una stanza montata con pareti, porta e finestra, vista a 45°; (3) primo piano di una parete con porta/finestra e di un tile. Se puoi, aggiungi una miniatura sopra una cella (per mostrare la misura da 1 pollice) e la griglia 2D. Finché non le hai, la copertina può restare un render, ma MakerWorld premia le foto vere.

## Informazioni sul modello
- **Nome modello** (≤50 caratteri, qui 49): `Dungeon Builder - Modular D&D Dungeon + Web Tool`
- **Categoria**: cerca `tabletop`, poi `gaming`/`giochi da tavolo` e scegli la voce di giochi di ruolo / terreno da tavolo; in alternativa `dungeon`.
- **Tag** (il separatore è lo **spazio**, quindi solo parole singole; il campo accetta max 100 caratteri in totale, questa riga ne usa 99): incolla
  `dungeon dnd tabletop rpg terrain modular tiles walls battlemap miniatures nosupports a1mini snapfit`
  Se hai spazio, aggiungi altre parole singole come `gaming` o `dungeonmaster`.
- **Licenza** (equivale a CC BY-NC 4.0, la stessa del repo):
  - Consenti la condivisione delle modifiche? → **Sì**
  - Consenti l'uso commerciale? → **No**
  - Consenti la condivisione o ridistribuzione del tuo lavoro o dei suoi derivati? → **Sì**
  - Supportato solo per la stampa tramite Bambu Handy? → **No**
- **Visibilità**: Pubblico (dopo aver caricato foto e file; puoi iniziare Privato e controllare l'anteprima).
- **Descrizione**: incolla il testo "Description (paste as is)" di `LISTING.md` (è in inglese per raggiungere più utenti). Se vuoi, aggiungi in cima una riga in italiano: *"Sistema modulare per dungeon D&D: progetti nel browser, stampi senza supporti. Tool gratuito e open source."*
- **Programma Modelli Esclusivi**: lascialo su *Non idoneo* (il progetto è open source su GitHub e non è esclusivo).
- **Lista materiali (BOM)**: non serve, il progetto non usa parti esterne né Maker's Supply. Lascialo vuoto.
- **Post della community / Documentazione**: carica il PDF della guida; nel testo aggiungi il link al tool e al repo.

## Prima di pubblicare
1. Apri il 3MF in Bambu Studio e controlla i 6 piatti (un colore per piatto). Se vuoi un profilo con la tua calibrazione per le foto di anteprima, cambialo solo sul tuo PC: il file pubblicato resta con il profilo standard.
2. Stampa almeno la griglia, un tile e una parete e fotografali: sono le tue foto reali.
3. Controlla che i link nella descrizione si aprano: tool `https://giuliopisani1989.github.io/dungeon-builder/` e repo `https://github.com/GiulioPisani1989/dungeon-builder`.

## Print profile description (paste in the profile's description field)

**Dungeon Builder – all parts, 6 plates, no supports.**
Stock Bambu Studio profile for the A1 mini: 0.20mm Standard @BBL A1M, 0.4 mm nozzle, Generic PLA, Textured PEI plate, no supports, no custom Z offset or first-layer tweaks.
The project holds every part once (29 parts) with **one colour per plate**: plate 1 = 3D base grid, plate 2 = thin 2D grid, plate 3 = walls + two tiles (grey), plate 4 = dirt/planks tile, door leaf and window frames (brown), plate 5 = grass/tiles tile (green), plate 6 = sand/cracked-earth tile (tan). The colours are only suggestions: assign any filament to any plate.
Need more copies? Select a part and use *Clone* / *Arrange* – or design your own dungeon in the free web tool, which counts everything and exports the plates for you: https://giuliopisani1989.github.io/dungeon-builder/
Tips: print the grid first and check that a tile drops in freely; walls are printed lying flat, which is why no supports are needed. If your parts are too tight or too loose, adjust your printer's flow/XY compensation or change the tolerances in the open-source generator.
