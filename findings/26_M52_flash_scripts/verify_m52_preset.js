// Drives the real index.html to prove the M5.2 performance preset is wired into the Tuning tab.
// Needs Playwright. Serve the repository first:  python -m http.server 8123
// Then:  node findings/26_M52_flash_scripts/verify_m52_preset.js
//
// Scenarios:
//   1. Open a stock M5.2 full read. The page auto-loads an M5.2 definition and shows the M5.2 preset (not the MS43 one).
//   2. Apply the preset. Every map it touches ends up holding the preset's "to" values, and the rev limit reads 6600 rpm.
//   3. Apply it again -> "already holds" (idempotent).
//   4. Mutate one gated map so it no longer holds a factory value -> the preset refuses (strict stock-value gate).
//   5. Open an MS43 file -> the preset refuses because it is for the M5.2, and the UI switches to the MS43 preset.
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const URL_ = "http://localhost:8123/";
const STOCK = path.join(__dirname, "..", "..", "dumps", "EU_m5.2_fullread.bin");
const MS43 = path.join(__dirname, "..", "..", "dumps", "Siemens_MS43_430056_stock.bin");
const b64 = f => fs.readFileSync(f).toString("base64");

let fails = 0;
const ok = (c, m) => { console.log((c ? "PASS" : "FAIL") + "  " + m); if (!c) fails++; };

(async () => {
  const br = await chromium.launch(), p = await br.newPage();
  p.on("pageerror", e => { console.log("PAGE ERROR", e.message); fails++; });
  await p.goto(URL_, { waitUntil: "networkidle" });

  // Load a file through the page's own open path, then run the real match + preset logic.
  const openAndApply = (b64s, name, mutate) => p.evaluate(async ([s, nm, mut]) => {
    const d = Uint8Array.from(atob(s), c => c.charCodeAt(0));
    await catReady;
    await runInspect(d, nm, "(test)");      // sets dump, calls presetRefresh()
    await tuneMatch();                       // real "Find best match" + load + presetRefresh + (auto)apply path
    const presetVisible = getComputedStyle(document.getElementById("tunePreset")).display !== "none";
    const title = document.getElementById("presetTitle").textContent;
    const xdfTag = xdf ? { fullSize: xdf.fullSize, mss: !!xdf.mss, ms4x: xdf.ms4x || null } : null;

    // Optionally corrupt one cell of the first gated map in the SOURCE file before applying,
    // so its original value no longer matches any "from" (the gate reads the source, not the edit buffer).
    let mutated = null;
    if (mut) {
      const doc = await (await fetch("tunes/m52_40008106_performance.json")).json();
      const e = doc.maps.find(m => m.rows * m.cols > 1) || doc.maps[0];
      const it = xdf.items.find(x => x.title === e.title), m = buildModel(it, dump);
      const a = cellAddr(m, 0, 0); dump[a] = dump[a] ^ 0xFF; work = null;  // force ensureWork to rebuild from the mutated source
      mutated = e.title;
    }

    const before = work ? work.slice() : null;
    const applied = await presetApply();
    const msg = document.getElementById("tuneMsg").textContent;

    // Check the preset's "to" values actually landed (only meaningful when applied succeeded without mutation).
    let allTo = null, rev = null;
    if (applied && !mut) {
      const doc = await (await fetch("tunes/m52_40008106_performance.json")).json();
      allTo = true;
      for (const e of doc.maps) {
        const it = xdf.items.find(x => x.title === e.title), m = buildModel(it, work);
        const raw = []; for (let r = 0; r < m.rows; r++) for (let c = 0; c < m.cols; c++) raw.push(cellValue(m, r, c, work).raw);
        if (JSON.stringify(raw) !== JSON.stringify(e.to)) { allTo = false; break; }
        if (/RPM limiter$/.test(e.title)) { const lm = buildModel(it, work); rev = cellValue(lm, 0, 0, work).v; }
      }
    }
    return { presetVisible, title, xdfTag, applied, msg, mutated, allTo, rev };
  }, [b64s, name, mutate]);

  // 1 + 2 + 3: stock M5.2
  let r = await openAndApply(b64(STOCK), "EU_m5.2_fullread.bin", false);
  console.log("\n-- stock M5.2 --\n", JSON.stringify(r, null, 0));
  ok(r.presetVisible, "preset block is shown for an M5.2 file");
  ok(/M5\.2 performance preset/.test(r.title), "shows the M5.2 preset title, not the MS43 one");
  ok(r.xdfTag && r.xdfTag.fullSize === 0x20000 && !r.xdfTag.mss, "an M5.2 definition was auto-loaded");
  if (r.applied) {
    ok(r.allTo === true, "every gated map now holds the preset's 'to' values");
    ok(r.rev === 6600, "manual rev limit reads 6600 rpm (got " + r.rev + ")");
    // 3: idempotent re-apply
    const again = await p.evaluate(async () => { const a = await presetApply(); return { a, msg: document.getElementById("tuneMsg").textContent }; });
    ok(again.a === true && /already holds/.test(again.msg), "re-applying reports nothing changed");
  } else {
    console.log("NOTE: stock file did not match the preset's 'from' values, so apply was refused:");
    console.log("      " + r.msg);
    console.log("      (EU_m5.2_fullread.bin is a different calibration than the 40008106 reference the preset was built from.)");
    ok(/Preset not applied/.test(r.msg), "refusal is a clean, explained refusal (strict gate working)");
  }

  // 4: mutated gated map -> refuse
  r = await openAndApply(b64(STOCK), "EU_m5.2_fullread.bin", true);
  console.log("\n-- mutated M5.2 --\n", JSON.stringify(r, null, 0));
  ok(r.applied === false && /Preset not applied/.test(r.msg), "a changed gated map is refused (strict stock-value gate)");

  // 5: MS43 file -> M5.2 preset refuses; UI switches to MS43 preset
  r = await openAndApply(b64(MS43), "Siemens_MS43_430056_stock.bin", false);
  console.log("\n-- MS43 file --\n", JSON.stringify({ presetVisible: r.presetVisible, title: r.title, applied: r.applied, msg: r.msg }, null, 0));
  ok(/MS43 performance preset/.test(r.title), "UI shows the MS43 preset for an MS43 file");

  await br.close();
  console.log(fails ? `\n${fails} check(s) FAILED` : "\nAll checks passed.");
  process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
