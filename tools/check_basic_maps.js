// Checks that `ecutool.py maps` lists the same Basic maps as the page, for every built-in MS42 and MS43 definition.
// Needs Playwright. Serve the repository first:  python -m http.server 8123
// Then:  node tools/check_basic_maps.js [http://localhost:8123/]
const { chromium } = require("playwright"), { execFileSync } = require("child_process"), path = require("path");
const URL_ = process.argv[2] || "http://localhost:8123/";
const PY = `
import json, sys
sys.path.insert(0, sys.argv[1])
import ecutool
vers = [e["ms4x"] for e in json.load(open(sys.argv[1] + "/xdf/index.json", encoding="utf-8")) if e.get("ms4x")]
print(json.dumps({v: [[m[0], m[1], m[3], m[5]] for m in ecutool.basic_maps(ecutool.ms4x_definition(v)[1])] for v in vers}))`;

(async () => {
  const py = JSON.parse(execFileSync("python3", ["-c", PY, path.join(__dirname, "..")], { encoding: "utf8" }));
  const b = await chromium.launch(), p = await b.newPage();
  await p.goto(URL_, { waitUntil: "networkidle" });
  const page = await p.evaluate(async () => {
    const out = {};
    for (const e of catalog.filter(e => e.ms4x)) {
      xdf = await catFetch(e);
      out[e.ms4x] = xdf.items.filter(it => itemBasic(it)).map(it => { const m = buildModel(it, new Uint8Array(65536)); return [itemBasic(it), it.title, m.sp.addr, m.rows * m.cols]; });
    }
    return out;
  });
  await b.close();
  let bad = 0;
  for (const v of new Set([...Object.keys(page), ...Object.keys(py)])) {
    const [x, y] = [page[v], py[v]].map(l => new Set((l || []).map(r => JSON.stringify(r))));
    const diff = [...x].filter(r => !y.has(r)).map(r => "page only " + r).concat([...y].filter(r => !x.has(r)).map(r => "ecutool only " + r));
    console.log(`${v}: ${x.size} Basic maps, ${diff.length ? "DIFFERENT" : "same"}`); diff.forEach(l => console.log("  " + l)); bad += diff.length;
  }
  process.exit(bad ? 1 : 0);
})();
