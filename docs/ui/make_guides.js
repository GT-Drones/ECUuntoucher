// Retakes the annotated screenshots in this folder and the PDF that holds all five.
// Needs Playwright. Serve the repository first:  python -m http.server 8123
// Then:  node docs/ui/make_guides.js YOUR_MS43_READ.bin [http://localhost:8123/]
const { chromium } = require("playwright"), path = require("path"), fs = require("fs");
const [, , BIN, URL_ = "http://localhost:8123/"] = process.argv;

// Each step: [selector the badge sits on, text]
const GUIDES = {
  inspect: ["Inspect — read a file and check its checksums", [
    ["#profile", "Pick your ECU family (here MS43). The tabs and the flash driver follow this choice."],
    ["#inspFile", "Choose your .bin file. Nothing is uploaded; it all runs in your browser."],
    ["#inspBtn", "Inspect: shows the size, the ident string and the software number."],
    ["#csVerify", "Verify checksums: recalculates them and reports OK or MISMATCH. All three are OK here."],
    ["#csFixAll", "Fix all checksums: changes only the checksum bytes and saves a new file. Your original is never changed."],
    ["#gotoBtn", "Hex viewer: jump to an address, the ident string or the boot data, or search for text or hex."]]],
  maps: ["Maps — edit calibration tables", [
    ["#xdfFind", "Find best match: ranks the built-in definitions for the file you inspected and selects the best one."],
    ["#xdfBuiltinLoad", "Load: opens the selected definition. Check the “Definition fit” line in the log before you trust a value."],
    ["#xdfSearch", "Search by name, then click a map in the list to open its table."],
    ["#tuneSet", "Tuning tools: drag across cells, then set, add, change by %, blend or smooth the block."],
    ["#tuneView", "Show your values, the original ones or the difference. Undo covers every step."],
    ["#mapReset", "Discard edits: goes back to the file as loaded."],
    ["#tuneShow", "List all changes: everything that differs from the file as loaded."],
    ["#mapSave", "Save edited file: corrects the three MS43 CRC16 and saves a new file. The two _mon sums are kept as they are."]]],
  flash: ["Flash — the writer is locked", [
    ["#flEcu", "The driver follows your ECU. MS43 and MS45 are set up for OBD; MS42, MS41 and M5.2 are only prepared here."],
    ["#flFile", "Choose the .bin file."],
    ["#flInspect", "Check image: looks at the size, the ECU family and the boot checksum."],
    ["#flWrite", "Write to ECU stays disabled until the procedure has passed a bench test on a spare DME."],
    ["#flRead", "Read ECU → backup: experimental. Connect the cable in the K-line tab first. It reads twice and compares."]]],
  eeprom: ["EEPROM — bench programmer", [
    ["#eeConnect", "Connect the programmer you built. This is for the chip on the bench, not the car."],
    ["#eeRead", "Read & back up the chip first."],
    ["#eeArm", "Confirm that you have a verified backup of this chip."],
    ["#eeWrite", "Write & verify: writes the file you chose and reads every byte back."]]],
  kline: ["K-line — diagnostics over a cable", [
    ["#connect", "Connect a USB K-line cable, in desktop Chrome or Edge."],
    ["#ident", "Read Ident: shows which ECU is on the other end."],
    ["#lvGen", "Read general values: battery voltage. “All values” is experimental."],
    ["#fsRead", "Read or clear the fault memory. Experimental, not yet tested on a car."]]]
};

(async () => {
  const b = await chromium.launch(), ctx = await b.newContext({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: 2 });
  const p = await ctx.newPage(), shots = [];
  p.on("dialog", d => d.accept());
  await p.goto(URL_, { waitUntil: "networkidle" });
  await p.check("#gateDisc"); await p.check("#gatePriv"); await p.click("#gateAccept");
  await p.selectOption("#profile", "ms43");
  const log = re => p.waitForFunction(s => new RegExp(s).test(document.getElementById("log").textContent), re);
  await p.setInputFiles("#inspFile", { name: "ms43_example.bin", mimeType: "application/octet-stream", buffer: fs.readFileSync(BIN) });
  await p.click("#inspBtn"); await log("Calibration software ID");
  for (const [name, [title, steps]] of Object.entries(GUIDES)) {
    await p.evaluate(() => document.querySelectorAll(".guide").forEach(e => e.remove()));
    await p.click(`.tab-btn[data-tab="${name}"]`);
    if (name === "inspect") { await p.click("#csVerify"); await log("Calibration: stored"); }
    if (name === "maps") {
      await p.click("#logClear"); await p.click("#xdfFind"); await p.waitForTimeout(6000);
      await p.click("#xdfBuiltinLoad"); await log("Definition fit");
      await p.fill("#xdfSearch", "ip_iga"); await p.waitForTimeout(500);
      if (await p.locator("#xdfList option").count()) { await p.locator("#xdfList").selectOption({ index: 0 }); await p.waitForTimeout(500); }
    }
    if (name === "flash" || name === "eeprom" || name === "kline") await p.click("#logClear");
    await p.evaluate(([title, steps]) => {
      scrollTo(0, 0);                                   // the sidebar sticks to the top of the window
      const dot = "display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:50%;background:#d97706;color:#fff;font:bold 13px sans-serif;";
      steps.forEach(([sel], i) => {
        const r = document.querySelector(sel).getBoundingClientRect(), e = document.createElement("div");
        e.className = "guide"; e.textContent = i + 1;
        e.style.cssText = dot + `border:2px solid #fff;position:absolute;z-index:99;left:${r.right + scrollX - 12}px;top:${r.top + scrollY - 13}px`;
        document.body.append(e);
      });
      const s = document.createElement("div"); s.className = "guide";
      s.style.cssText = "position:absolute;left:0;width:100%;box-sizing:border-box;padding:16px 36px 20px;background:#fafaf5;border-top:1px solid #cfcab8;color:#1f2937;font:15px/1.5 'DejaVu Sans',sans-serif;top:" + (document.getElementById("status").getBoundingClientRect().bottom + scrollY + 24) + "px";
      s.innerHTML = `<div style="font-weight:bold;font-size:18px;margin-bottom:8px"></div>`; s.firstChild.textContent = title;
      steps.forEach(([, t], i) => { const l = document.createElement("div"); l.style.cssText = "display:flex;gap:10px;align-items:center;margin:5px 0"; l.innerHTML = `<span style="${dot}flex:none">${i + 1}</span><span></span>`; l.lastChild.textContent = t; s.append(l); });
      document.body.append(s);
    }, [title, steps]);
    const h = await p.evaluate(() => { const r = [...document.querySelectorAll(".guide")].pop().getBoundingClientRect(); return Math.ceil(r.bottom + scrollY); });
    const file = path.join(__dirname, name + "_guide.png");
    await p.screenshot({ path: file, fullPage: true, clip: { x: 0, y: 0, width: 1500, height: h } });
    shots.push([file, h]);
  }
  const H = Math.max(...shots.map(s => s[1])), d = await ctx.newPage();
  await d.setContent(`<style>@page{size:1500px ${H}px;margin:0}body{margin:0}img{display:block;width:1500px;break-after:page}img:last-child{break-after:auto}</style>` +
    shots.map(([f]) => `<img src="data:image/png;base64,${fs.readFileSync(f).toString("base64")}">`).join(""), { waitUntil: "load" });
  await d.pdf({ path: path.join(__dirname, "BMW_ECU_Toolbox_UI_guide.pdf"), preferCSSPageSize: true, printBackground: true });
  await b.close();
})();
