// Builds tunes/ms43_m54b30_performance.json, the preset on the Tuning tab, from a tuned MS43 3.0 (M54B30) read.
// Needs Playwright. Serve the repository first:  python -m http.server 8123
// Then:  node tools/build_ms43_preset.js TUNED.bin STOCK_3.0.bin [more stock 3.0 files...]
// Both kinds may have different MS43 software: maps are matched by name, and must have the same size and scaling.
// "to" is the tuned file's value, "from" the factory ones (raw numbers). The page writes "to"; "from" only tells it what was there before.
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const URL_ = "http://localhost:8123/", OUT = path.join(__dirname, "..", "tunes", "ms43_m54b30_performance.json");
const MAPS = {
  "Ignition timing": ["ip_iga_ron_98_pl_ivvt__n__maf", "ip_iga_ron_91_pl_ivvt__n__maf", "ip_iga_tco_1_pl_ivvt__n__maf", "ip_iga_optm_tco_1__n__maf", "ip_iga_optm_tco_2__n__maf"],
  "Full-load fuel": ["ip_ti_fl__n"],
  "Throttle response": ["ip_tps_sp_pvs__pvs__n"],
  "VANOS": ["ip_cam_sp_tco_1_ex_pl__n__maf_iv", "ip_cam_sp_tco_1_in_pl__n__maf_iv", "ip_cam_sp_tco_2_ex_pl__n__maf_iv", "ip_cam_sp_tco_2_in_pl__n__maf_iv", "ip_cam_sp_tco_2_ex_fl__n"],
  "Rev limit, manual gearbox": ["id_n_max_mt__gear", "id_n_max_max_mt__gear"],
  "Coolant target": ["id_tco_sp_ect__n__maf_sub", "id_tco_sp_ect_acin__n__maf_sub", "c_tco_sp_toil_min"],
};
// Factory 3.0 maps that the tune leaves alone and that differ on the 2.2 and 2.5: these say which engine a file is for.
const ENGINE = ["ip_ti_tco_1_pl_ivvt_1__n__maf", "ip_ti_tco_2_pl_ivvt_1__n__maf", "ip_maf_1_diag__n__tps_av"];

(async () => {
  const [tuned, ...stock] = process.argv.slice(2);
  if (!stock.length) { console.error("Give the tuned file and at least one stock 3.0 file."); process.exit(2); }
  const b = await chromium.launch(), p = await b.newPage();
  await p.goto(URL_, { waitUntil: "networkidle" });
  const read = file => p.evaluate(async ([b64, titles]) => {
    const d = Uint8Array.from(atob(b64), c => c.charCodeAt(0)), sw = ms4xSoftware(d);
    xdf = await catFetch(catalog.find(e => e.ms4x === sw)); xdf.base = xdf.base512;
    return Object.fromEntries(titles.map(t => { const m = presetModel(t, d); return [t, { ...presetShape(m), raw: presetRaw(m, d) }]; }));
  }, [fs.readFileSync(file).toString("base64"), Object.values(MAPS).flat().concat(ENGINE)]);
  const to = await read(tuned), from = [];
  for (const f of stock) from.push(await read(f));
  await b.close();
  const same = (x, y) => JSON.stringify(x) === JSON.stringify(y), shape = ({ raw, ...s }) => s, uniq = l => [...new Set(l.map(x => JSON.stringify(x)))].map(x => JSON.parse(x));
  for (const t in to) if (from.some(f => !same(shape(f[t]), shape(to[t])))) throw new Error(`${t}: size, scaling or axes differ between the files`);
  for (const t of ENGINE) if (from.some(f => !same(f[t].raw, to[t].raw))) throw new Error(`${t}: not the same in every file, so it can't tell the engine`);
  const maps = Object.entries(MAPS).flatMap(([group, l]) => l.map(t => ({ group, title: t, ...shape(to[t]), from: uniq(from.map(f => f[t].raw)), to: to[t].raw })));
  for (const m of maps) if (m.from.some(r => same(r, m.to))) throw new Error(`${m.title}: the tune does not change it`);
  const doc = { format: "bmw-dme-preset/1", name: "MS43 performance tune, 3.0 (M54B30)", family: "MS43", engine: ENGINE.map(t => ({ title: t, ...shape(to[t]), raw: to[t].raw })), maps };
  fs.writeFileSync(OUT, JSON.stringify(doc).replace(/\{"(group|title)"/g, '\n{"$1"') + "\n");
  console.log(`${maps.length} maps, ${maps.reduce((n, m) => n + m.to.filter((v, i) => v !== m.from[0][i]).length, 0)} changed values, ${fs.statSync(OUT).size} bytes`);
})().catch(e => { console.error(e.message); process.exit(1); });
