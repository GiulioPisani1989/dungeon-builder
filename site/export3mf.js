/* Bambu Studio 3MF export (A1 mini, 180 x 180 mm bed) done in the browser.
 *
 *   exportDungeon(spec, loadMesh) -> [{name, blob, plates:[[object names]]}]
 *
 * - every distinct piece is loaded from meshes/*.stl.gz, laid flat in its print pose and welded into an indexed mesh
 * - ONE COLOUR PER PLATE: items are grouped by filament slot and each group is packed on its own plates
 * - at most 4 colours per file (the AMS holds 4 spools): more colours -> more files
 * - the project settings (bambu_a1mini_settings.json) are the stock Bambu Studio A1 mini profile (no custom Z offset or
 *   first-layer tweaks, no supports)
 */
(function (global) {
  "use strict";
  const BED = 180, EDGE = 5, GAP = 4;
  const NL = "\n";

  /* ---------- mesh helpers ---------- */
  function parseStl(buf) {                      // binary STL -> Float32Array of xyz triplets (triangle soup)
    const dv = new DataView(buf), n = dv.getUint32(80, true), pos = new Float32Array(n * 9);
    for (let i = 0; i < n; i++) {
      const o = 84 + i * 50 + 12;
      for (let k = 0; k < 9; k++) pos[i * 9 + k] = dv.getFloat32(o + k * 4, true);
    }
    return pos;
  }
  /* transform ('flat' = wall coordinates -> lying on its back), centre on x/y, put the lowest point on z = 0, weld vertices */
  function printMesh(pos, flat) {
    const n = pos.length / 3, p = new Float64Array(pos.length);
    for (let i = 0; i < n; i++) {
      const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
      if (flat) { p[i * 3] = x; p[i * 3 + 1] = z; p[i * 3 + 2] = -y; } else { p[i * 3] = x; p[i * 3 + 1] = y; p[i * 3 + 2] = z; }
    }
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9;
    for (let i = 0; i < n; i++) {
      x0 = Math.min(x0, p[i * 3]); x1 = Math.max(x1, p[i * 3]);
      y0 = Math.min(y0, p[i * 3 + 1]); y1 = Math.max(y1, p[i * 3 + 1]); z0 = Math.min(z0, p[i * 3 + 2]);
    }
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, map = new Map(), verts = [], tris = new Uint32Array(n);
    for (let i = 0; i < n; i++) {
      const x = p[i * 3] - cx, y = p[i * 3 + 1] - cy, z = p[i * 3 + 2] - z0;
      const key = pos[i * 3] + "," + pos[i * 3 + 1] + "," + pos[i * 3 + 2];      // weld bit-identical vertices only
      let id = map.get(key);
      if (id === undefined) { id = verts.length / 3; map.set(key, id); verts.push(x, y, z); }
      tris[i] = id;
    }
    return { v: verts, t: tris, w: x1 - x0, d: y1 - y0 };
  }
  function meshXml(m) {
    const out = ["<mesh><vertices>"];
    for (let i = 0; i < m.v.length; i += 3) out.push('<vertex x="' + m.v[i].toFixed(4) + '" y="' + m.v[i + 1].toFixed(4) + '" z="' + m.v[i + 2].toFixed(4) + '"/>');
    out.push("</vertices><triangles>");
    for (let i = 0; i < m.t.length; i += 3) out.push('<triangle v1="' + m.t[i] + '" v2="' + m.t[i + 1] + '" v3="' + m.t[i + 2] + '"/>');
    out.push("</triangles></mesh>");
    return out.join("");
  }

  /* ---------- deterministic uuid ---------- */
  function uid() {
    const s = Array.prototype.join.call(arguments, "/");
    let h1 = 0x811c9dc5, h2 = 0x01000193 ^ 0x9e3779b9, hex = "";
    for (let r = 0; r < 4; r++) {
      for (let i = 0; i < s.length; i++) { h1 = Math.imul(h1 ^ s.charCodeAt(i), 16777619); h2 = Math.imul(h2 + s.charCodeAt(i) + r, 2246822519); }
      hex += ((h1 >>> 0).toString(16).padStart(8, "0") + (h2 >>> 0).toString(16).padStart(8, "0"));
    }
    return hex.slice(0, 8) + "-" + hex.slice(8, 12) + "-5" + hex.slice(13, 16) + "-8" + hex.slice(17, 20) + "-" + hex.slice(20, 32);
  }

  /* ---------- packing: one slot (= one colour) per plate ---------- */
  function free(r, placed) {
    if (r[0] < EDGE || r[1] < EDGE || r[2] > BED - EDGE || r[3] > BED - EDGE) return false;
    for (const p of placed) if (!(r[2] + GAP <= p[0] || r[0] >= p[2] + GAP || r[3] + GAP <= p[1] || r[1] >= p[3] + GAP)) return false;
    return true;
  }
  function spot(it, rects) {
    for (let y = EDGE; y + it.d <= BED - EDGE; y++)
      for (let x = EDGE; x + it.w <= BED - EDGE; x++)
        if (free([x, y, x + it.w, y + it.d], rects)) return [x, y];
    return null;
  }
  function packGroup(items) {
    const orders = [i => -i.w * i.d, i => -Math.max(i.w, i.d), i => -i.w, i => -i.d];
    let best = null;
    for (const key of orders) {
      const plates = [];
      for (const it of items.slice().sort((a, b) => key(a) - key(b))) {
        let sp = null, pl = null;
        for (const q of plates) { sp = spot(it, q.rects); if (sp) { pl = q; break; } }
        if (!sp) {
          pl = { rects: [], placed: [] };
          sp = spot(it, pl.rects);
          if (!sp) throw new Error(it.name + " does not fit on a plate");
          plates.push(pl);
        }
        pl.rects.push([sp[0], sp[1], sp[0] + it.w, sp[1] + it.d]);
        pl.placed.push([it, sp[0], sp[1]]);
      }
      if (!best || plates.length < best.length) best = plates;
    }
    return best.map(p => p.placed);
  }
  function plateOrigin(i, n) {
    let cols = Math.floor(Math.sqrt(n));
    if (cols * cols < n) { cols = Math.round(Math.sqrt(n)); if (cols * cols < n) cols++; }
    cols = Math.max(cols, 1);
    return [(i % cols) * BED * 1.2, -Math.floor(i / cols) * BED * 1.2];
  }

  /* ---------- the list of printable pieces for a spec ---------- */
  const TILE_HEX = ["#8E9089", "#9D432C", "#4F8A2B", "#D9C48A", "#3F7FBF"];
  /* 2D plate (rib 5.0, pitch 30.4, 0.85 mm): plain tiles without the plug, 2-tile props use that pitch */
  const is2d = spec => spec.grids2d > 0 || (spec.pitch && spec.pitch < 31);
  function demand(spec) {
    const out = [];
    if (spec.grids) out.push({ key: "grid", mesh: "grid", flat: false, n: spec.grids, color: "#FFFFFF", name: "grid_5x5" });
    if (spec.grids2d) out.push({ key: "grid2d", mesh: "grid2d", flat: false, n: spec.grids2d, color: "#FFFFFF", name: "grid2d_5x5" });
    (spec.tiles || []).forEach(t => out.push({ key: "tile" + t.id + t.color, mesh: (is2d(spec) ? "tile2d_" : "tile_") + t.id, flat: false, n: t.n, color: t.color || TILE_HEX[t.id], name: "tile_" + t.id, flipPrint: t.id === 0 }));
    (spec.stairs || []).forEach(t => out.push({ key: "stair" + t.levels + t.color, mesh: "stair_" + t.levels, flat: false, n: t.n, color: t.color, name: "spiral_stair_" + t.levels + "wall" }));
    (spec.objects || []).forEach(o => {
      const nm = "obj_" + o.obj + (o.h ? "_" + o.h : "");
      out.push({ key: "o" + [o.obj, o.rot, o.h, o.id, o.face, o.color].join("|"), mesh: "compose|" + [o.id, o.face, nm, o.rot, o.span, spec.pitch || 32.4].join("|"),
        compose: { tile: o.id, face: o.face, obj: nm, rot: o.rot, span: o.span, pitch: spec.pitch || 32.4 }, flat: false, n: o.n, color: o.color,
        name: "tile" + o.id + "_" + o.obj + (o.h ? "_" + o.h + "wall" : "") + (o.span === 2 ? "_x2" : "") });
    });
    const leafc = spec.leafColor || "#6b4a2f";
    let leaves = 0; const frames = { round: 0, square: 0 };
    (spec.walls || []).forEach(w => {
      const top = (w.shape === "broken" || w.shape === "crenel") ? "flat" : w.top;
      const pat = w.shape === "rune" ? "runes" : w.shape === "cage" ? "brick" : w.pattern;
      const nm = "wall_" + w.shape + "_" + pat + "_" + top;
      out.push({ key: nm + w.color, mesh: nm, flat: true, n: w.n, color: w.color, name: nm });
      if (w.shape === "door") leaves += w.n;
      if (w.shape === "window_round") frames.round += w.n;
      if (w.shape === "window_square") frames.square += w.n;
    });
    if (leaves) out.push({ key: "leaf", mesh: "leaf", flat: true, n: leaves, color: leafc, name: "door_leaf" });
    ["round", "square"].forEach(k => { if (frames[k]) out.push({ key: "frame" + k, mesh: "frame_" + k, flat: true, n: frames[k], color: leafc, name: "window_frame_" + k }); });
    return out;
  }

  /* ---------- a prop fused with its tile(s): the shells overlap, the slicer joins them into one solid ---------- */
  const T = 25, TH = 2.4, EMBED = 1.4, DIRS = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  function boxSoup(x0, y0, z0, x1, y1, z1) {
    const q = [[x0, y0, z1, x1, y0, z1, x1, y1, z1, x0, y1, z1], [x0, y0, z0, x0, y1, z0, x1, y1, z0, x1, y0, z0],
      [x0, y0, z0, x1, y0, z0, x1, y0, z1, x0, y0, z1], [x1, y1, z0, x0, y1, z0, x0, y1, z1, x1, y1, z1],
      [x0, y1, z0, x0, y0, z0, x0, y0, z1, x0, y1, z1], [x1, y0, z0, x1, y1, z0, x1, y1, z1, x1, y0, z1]], o = [];
    q.forEach(a => { o.push(...a.slice(0, 9), ...a.slice(0, 3), ...a.slice(6, 12)); });
    return Float32Array.from(o);
  }
  function composeSoup(c, tile, obj) {
    const dd = DIRS[(c.rot / 90) | 0], parts = [], P = c.pitch;
    const putTile = (ox, oy) => {
      const a = new Float32Array(tile.length);
      for (let i = 0; i < tile.length; i += 3) {
        a[i] = (c.face ? T - tile[i] : tile[i]) + ox; a[i + 1] = tile[i + 1] + oy; a[i + 2] = c.face ? TH - tile[i + 2] : tile[i + 2];
      }
      parts.push(a);
    };
    putTile(0, 0);
    let cx = T / 2, cy = T / 2;
    if (c.span === 2) {
      putTile(dd[0] * P, dd[1] * P);
      cx += dd[0] * P / 2; cy += dd[1] * P / 2;
      const m = 0.5;                                                       // bridge over the rib: overlaps m into both tiles
      const rng = d => d > 0 ? [T - m, P + m] : d < 0 ? [T - P - m, m] : [T / 2 - 11, T / 2 + 11];
      const [X0, X1] = rng(dd[0]), [Y0, Y1] = rng(dd[1]);
      parts.push(boxSoup(X0, Y0, 1.0, X1, Y1, 2.1));
    }
    const co = Math.cos(c.rot * Math.PI / 180), si = Math.sin(c.rot * Math.PI / 180), b = new Float32Array(obj.length);
    for (let i = 0; i < obj.length; i += 3) { b[i] = obj[i] * co - obj[i + 1] * si + cx; b[i + 1] = obj[i] * si + obj[i + 1] * co + cy; b[i + 2] = obj[i + 2] + EMBED; }
    parts.push(b);
    let n = 0; parts.forEach(p => { n += p.length; });
    const all = new Float32Array(n); let o = 0; parts.forEach(p => { all.set(p, o); o += p.length; });
    return all;
  }

  /* ---------- 3MF ---------- */
  async function build3mf(items, slots, settings, plates, fileName) {
    const proj = JSON.parse(JSON.stringify(settings)), nfil = proj.filament_colour.length;
    slots.forEach((hx, i) => { proj.filament_colour[i] = hx; proj.filament_type[i] = "PLA"; });
    const NS = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" ' +
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"';
    const partXml = [], asm = [], build = [], objCfg = [], plateLists = plates.map(() => []);
    const xmlCache = new Map();
    let pid = 1, aid = items.length + 1;
    const where = new Map();
    plates.forEach((pl, pi) => pl.forEach(([it, x, y]) => where.set(it, [pi, x + it.w / 2, y + it.d / 2])));
    items.forEach((it, n) => {
      if (!xmlCache.has(it.mesh)) xmlCache.set(it.mesh, meshXml(it.mesh));
      partXml.push('<object id="' + pid + '" p:UUID="' + uid(it.name, it.slot, "p") + '" type="model">' + xmlCache.get(it.mesh) + "</object>");
      asm.push('<object id="' + aid + '" p:UUID="' + uid(it.name, "a") + '" type="model"><components><component p:path="/3D/Objects/object_1.model" objectid="' + pid +
        '" p:UUID="' + uid(it.name, it.slot, "c") + '" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></components></object>');
      const [pi, px, py] = where.get(it), o = plateOrigin(pi, plates.length);
      build.push('<item objectid="' + aid + '" p:UUID="' + uid(it.name, "b") + '" transform="1 0 0 0 1 0 0 0 1 ' + (o[0] + px).toFixed(4) + " " + (o[1] + py).toFixed(4) + ' 0" printable="1"/>');
      objCfg.push('  <object id="' + aid + '">' + NL + '    <metadata key="name" value="' + it.name + '"/>' + NL + '    <metadata key="extruder" value="' + it.slot + '"/>' + NL +
        '    <part id="' + pid + '" subtype="normal_part">' + NL + '      <metadata key="name" value="' + it.name + "_e" + it.slot + '"/>' + NL +
        '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>' + NL + '      <metadata key="extruder" value="' + it.slot + '"/>' + NL +
        '      <mesh_stat face_count="' + it.mesh.t.length / 3 + '" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>' + NL +
        "    </part>" + NL + "  </object>");
      plateLists[pi].push([aid, 100 + n, it.name]);
      pid++; aid++;
    });
    const objModel = '<?xml version="1.0" encoding="UTF-8"?>' + NL + '<model unit="millimeter" xml:lang="en-US" ' + NS + ">" + NL +
      ' <metadata name="BambuStudio:3mfVersion">1</metadata>' + NL + " <resources>" + partXml.join("") + "</resources>" + NL + "<build/>" + NL + "</model>";
    const mainModel = '<?xml version="1.0" encoding="UTF-8"?>' + NL + '<model unit="millimeter" xml:lang="en-US" ' + NS + ">" + NL +
      ' <metadata name="Application">BambuStudio-02.05.00.66</metadata>' + NL + ' <metadata name="BambuStudio:3mfVersion">1</metadata>' + NL +
      ' <metadata name="Title">dungeon builder</metadata>' + NL + " <resources>" + NL + asm.join(NL) + NL + " </resources>" + NL +
      ' <build p:UUID="' + uid("build", fileName) + '">' + NL + build.join(NL) + NL + " </build>" + NL + "</model>";
    const plateCfg = plateLists.map((lst, i) => {
      const inst = lst.map(([a, idn]) => "    <model_instance>" + NL + '      <metadata key="object_id" value="' + a + '"/>' + NL +
        '      <metadata key="instance_id" value="0"/>' + NL + '      <metadata key="identify_id" value="' + idn + '"/>' + NL + "    </model_instance>" + NL).join("");
      return "  <plate>" + NL + '    <metadata key="plater_id" value="' + (i + 1) + '"/>' + NL + '    <metadata key="plater_name" value=""/>' + NL +
        '    <metadata key="locked" value="false"/>' + NL + '    <metadata key="filament_map_mode" value="Auto For Flush"/>' + NL +
        '    <metadata key="filament_maps" value="' + new Array(nfil).fill("1").join(" ") + '"/>' + NL +
        '    <metadata key="filament_volume_maps" value="' + new Array(nfil).fill("0").join(" ") + '"/>' + NL + inst + "  </plate>";
    });
    const modelSettings = '<?xml version="1.0" encoding="UTF-8"?>' + NL + "<config>" + NL + objCfg.join(NL) + NL + plateCfg.join(NL) + NL + "</config>";
    proj.wipe_tower_x = plates.map(() => "15"); proj.wipe_tower_y = plates.map(() => "140.972");
    const rt = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel";
    const relHead = '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">';
    const z = new JSZip();
    z.file("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>' + NL + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
      '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>');
    z.file("_rels/.rels", relHead + '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="' + rt + '"/></Relationships>');
    z.file("3D/3dmodel.model", mainModel);
    z.file("3D/_rels/3dmodel.model.rels", relHead + '<Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="' + rt + '"/></Relationships>');
    z.file("3D/Objects/object_1.model", objModel);
    z.file("Metadata/model_settings.config", modelSettings);
    z.file("Metadata/project_settings.config", JSON.stringify(proj, null, 4));
    const blob = await z.generateAsync({ type: "blob", compression: "DEFLATE", compressionOptions: { level: 6 } });
    return { name: fileName, blob: blob, plates: plateLists.map(l => l.map(e => e[2])) };
  }

  /* ---------- public entry point ---------- */
  async function exportDungeon(spec, loadMesh, settings, onProgress) {
    const dem = demand(spec), colours = [];
    dem.forEach(d => { if (colours.indexOf(d.color) < 0) colours.push(d.color); });
    const chunks = []; const maxC = spec.maxColors || 4; for (let i = 0; i < colours.length; i += maxC) chunks.push(colours.slice(i, i + maxC));
    const cache = new Map(), files = [];
    async function mesh(d) {
      if (!cache.has(d.mesh)) {
        let pos;
        if (d.compose) pos = composeSoup(d.compose, parseStl(await loadMesh((is2d(spec) ? "tile2d_" : "tile_") + d.compose.tile)), parseStl(await loadMesh(d.compose.obj)));
        else pos = parseStl(await loadMesh(d.mesh));
        if (d.flipPrint) {                    // grey flagstone | gravel: print with the FLAGSTONE face on the bed (sticks better); turn 180 deg about y
          pos = Float32Array.from(pos);
          for (let i = 0; i < pos.length; i += 3) { pos[i] = T - pos[i]; pos[i + 2] = TH - pos[i + 2]; }
        }
        cache.set(d.mesh, printMesh(pos, d.flat));
      }
      return cache.get(d.mesh);
    }
    for (let c = 0; c < chunks.length; c++) {
      const mine = chunks[c], items = [];
      for (const d of dem) {
        if (mine.indexOf(d.color) < 0) continue;
        const m = await mesh(d); if (onProgress) onProgress(d.name);
        for (let i = 0; i < d.n; i++) items.push({ name: d.name + "_" + d.color.replace("#", "") + "_" + (i + 1), mesh: m, w: m.w, d: m.d, slot: mine.indexOf(d.color) + 1 });
      }
      const plates = [];
      for (let s = 1; s <= mine.length; s++) packGroup(items.filter(i => i.slot === s)).forEach(p => plates.push(p));
      /* a 3MF is plain XML: keep every file below ~120 MB of XML (big dungeons are split over several files, whole plates each) */
      const size = m => m.v.length / 3 * 52 + m.t.length * 16, LIMIT = spec.xmlLimit || 120e6, groups = [];
      let cur = [], sz = 0;
      plates.forEach(pl => {
        const ps = pl.reduce((a, e) => a + size(e[0].mesh), 0);
        if (cur.length && sz + ps > LIMIT) { groups.push(cur); cur = []; sz = 0; }
        cur.push(pl); sz += ps;
      });
      if (cur.length) groups.push(cur);
      for (let g = 0; g < groups.length; g++) {
        const fname = "dungeon" + (chunks.length > 1 ? "_c" + (c + 1) : "") + (groups.length > 1 ? "_p" + (g + 1) : "") + "_a1mini.3mf";
        files.push(await build3mf(groups[g].flat().map(e => e[0]), mine, settings, groups[g], fname));
      }
    }
    return files;
  }
  global.exportDungeon = exportDungeon;
})(window);
