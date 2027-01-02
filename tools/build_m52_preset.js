// Builds tunes/m52_40008106_performance.json, the M5.2 preset on the Tuning tab, from a tuned Bosch M5.2 (M44) read.
// Needs Playwright. Serve the repository first:  python -m http.server 8123
// Then:  node tools/build_m52_preset.js TUNED.bin STOCK.bin [more stock files of the same version...]
// The tune and stock must be the same M5.2 software (DAMOS tag); maps are matched by title and must share size and scaling.
// "to" is the tuned file's value, "from" the factory one. The preset writes "to"; "from" only says what a file must hold
// for the preset to apply. Only the calibration (0x8000-0xBFFF) is considered, and the id/coding block (0xBD14+) and the
// auto/manual + rear-O2 config byte (0x85AD) are left out, because they are not tuning.
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const URL_ = "http://localhost:8123/", OUT = path.join(__dirname, "..", "tunes", "m52_40008106_performance.json");
const DEF = /M5\.2_hw40_0261203667_EURO/;         // the EU hw40 0261203667 definition; matches the 40008106 family
const CAL = [0x8000, 0xBFFF], ID_BLOCK = 0xBD14, CONFIG = 0x85AD;   // what counts as tuning vs. not

(async () => {
  const [tuned, ...stock] = process.argv.slice(2);
  if (!stock.length) { console.error("Give the tuned file and at least one stock file of the same version."); process.exit(2); }
  const b = await chromium.launch(), p = await b.newPage();
  p.on("pageerror", e => console.log("PAGE ERROR", e.message));
  await p.goto(URL_, { waitUntil: "networkidle" });
  // Read every editable map in the calibration, with its raw values and the file offset of each cell.
  const read = file => p.evaluate(async ([b64, def]) => {
    const d = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
    const v = detectVersion(d);
    xdf = await catFetch(catalog.find(e => new RegExp(def).test(e.file)));   // M5.2 def: its addresses are a slice mapped into the full image
    if (xdf.base512 != null) xdf.base = d.length === 0x80000 ? xdf.base512 : 0;
    if (xdf.seg) xdf.segOn = d.length === xdf.fullSize;                       // 128 KB = full image: remap the cal slice to 0x8000
    const out = { tag: v.m52 && v.m52.tag, maps: [] };
    xdf.items.forEach((it, i) => {
      const m = buildModel(it, d); if (!m || !m.editable) return;
      const raw = [], addrs = [];
      for (let r = 0; r < m.rows; r++) for (let c = 0; c < m.cols; c++) { raw.push(cellValue(m, r, c, d).raw); addrs.push(cellAddr(m, r, c)); }
      let nth = 0; for (let k = 0; k < i; k++) if (xdf.items[k].title === it.title) nth++;
      out.maps.push({ title: it.title, nth, desc: m.desc || "", rows: m.rows, cols: m.cols, bits: m.sp.bits, signed: m.sp.signed,
        step: [m.math.f(0), m.math.f(1)], xs: m.xs, ys: m.ys, raw, lo: Math.min(...addrs), hi: Math.max(...addrs) });
    });
    return out;
  }, [fs.readFileSync(file).toString("base64"), DEF.source]);

  const to = await read(tuned), froms = [];
  for (const f of stock) froms.push(await read(f));
  await b.close();
  const same = (x, y) => JSON.stringify(x) === JSON.stringify(y), key = m => m.title + "#" + m.nth;
  const byKey = o => Object.fromEntries(o.maps.map(m => [key(m), m]));
  const sK = froms.map(byKey), shape = m => ({ rows: m.rows, cols: m.cols, bits: m.bits, signed: m.signed, step: m.step, xs: m.xs, ys: m.ys });

  const changed = [];
  for (const m of to.maps) {
    const fs_ = sK.map(s => s[key(m)]);
    if (fs_.some(f => !f)) continue;                                   // only maps present in every file
    if (fs_.some(f => !same(shape(f), shape(m)))) continue;            // same layout everywhere
    if (!fs_.some(f => !same(f.raw, m.raw))) continue;                 // unchanged -> not part of the tune
    if (m.lo < CAL[0] || m.hi > CAL[1]) { console.log(`skip (outside calibration): ${m.title}`); continue; }
    if (m.lo <= CONFIG && m.hi >= CONFIG) { console.log(`skip (config byte 0x85AD): ${m.title}`); continue; }
    if (m.hi >= ID_BLOCK) { console.log(`skip (id/coding block): ${m.title}`); continue; }
    const fromRaw = [...new Set(fs_.map(f => JSON.stringify(f.raw)))].map(s => JSON.parse(s));
    changed.push({ title: m.title, nth: m.nth, desc: m.desc, rows: m.rows, cols: m.cols, bits: m.bits, signed: m.signed,
      step: m.step, xs: m.xs, ys: m.ys, from: fromRaw, to: m.raw,
      nChanged: m.raw.filter((v, i) => v !== fs_[0].raw[i]).length, at: "0x" + m.lo.toString(16) });
  }
  if (!changed.length) { console.error("No tuning differences found in the calibration."); process.exit(1); }
  const doc = { format: "bmw-dme-preset/1", name: "M5.2 performance tune (40008106)", family: "M5.2", calVer: to.tag, maps: changed.map(({ nChanged, at, ...m }) => m) };
  fs.writeFileSync(OUT, JSON.stringify(doc).replace(/\{"title"/g, '\n{"title"') + "\n");
  console.log(`tune tag ${to.tag}; ${changed.length} maps changed:`);
  for (const m of changed) console.log(`  ${m.at}  ${m.title}  (${m.nChanged}/${m.rows * m.cols} cells)  ${m.desc.slice(0, 48)}`);
  console.log(`wrote ${OUT} (${fs.statSync(OUT).size} bytes)`);
})().catch(e => { console.error(e.message); process.exit(1); });
