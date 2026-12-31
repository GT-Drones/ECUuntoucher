// Retakes the annotated screenshots in this folder and the PDF that holds the Help tab's text and all five.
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
  maps: ["Tuning — edit maps on a graph or in a table", [
    ["#tuneOpen", "Open ECU file: opens your .bin and finds the matching map definition."],
    ["#xdfSearch", "Pick a map in the tree below, or search names and descriptions."],
    ["#tuneMode", "3D surface or 2D lines. Drag a selected point up or down to change it; dashed is the original."],
    ["#tuneSet", "Tools for the selected block: set, add, one step, change by %, blend or smooth."],
    ["#tuneView", "Colour the table by your values, the original ones or the difference."],
    ["#tuneShow", "List all changes: everything that differs from the file as opened. Undo covers every step."],
    ["#mapSave", "Save edited file: corrects the three MS43 CRC16 and saves a new file. The two _mon sums are kept as they are."]]],
  patches: ["Patches — deleting EWS (immobiliser), for a car you own", [
    ["#pBuiltin", "Load built-in patch template: fills the list for your file's family (MS43 or MS42)."],
    ["#patchList", "Tick \u201cImmobilizer (EWS) Bypass\u201d \u2014 this is the EWS delete."],
    ["#pForce", "Allow unverified patches: required, because the EWS bytes aren't bench-proven yet."],
    ["#pApply", "Apply selected & fix checksums, then download the patched .bin and flash it on a spare first."]]],
  flash: ["Flash — the cable writer is untested, use a spare", [
    ["#flEcu", "The driver follows your ECU. MS43 and MS45 are set up for OBD; MS42, MS41 and M5.2 are only prepared here."],
    ["#flFile", "Choose the .bin file."],
    ["#flInspect", "Check image: looks at the size, the ECU family and the boot checksum."],
    ["#flWrite", "Write to ECU: enabled for MS43 and MS45 but not yet proven on a real ECU. It needs a connected cable, a file and the ticked box."],
    ["#flRead", "Read ECU → backup: experimental. Connect the cable in the K-line tab first. It reads twice and compares."]]],
  eeprom: ["EEPROM — bench programmer", [
    ["#eeConnect", "Connect the programmer you built. This is for the chip on the bench, not the car."],
    ["#eeRead", "Read & back up the chip first."],
    ["#eeArm", "Confirm that you have a verified backup of this chip."],
    ["#eeWrite", "Write & verify: writes the file you chose and reads every byte back."]]],
  kline: ["K-line — diagnostics over a cable", [
    ["#connect", "Connect a USB K-line cable, in Chrome or Edge on a computer or Chrome on an Android phone."],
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
      await p.waitForFunction(() => /Pick a map on the left/.test(document.getElementById("tuneMsg").textContent));
      await p.click("#logClear"); await p.fill("#xdfSearch", "ip_iga_ch_2__n");
      await p.locator("#tuneTree button").first().click(); await p.fill("#xdfSearch", "");
      await p.evaluate(() => { setSel(2, 1, 4, 3); tuneBlock("add 2", v => v + 2); });
    }
    if (name === "patches") {
      await p.click("#pBuiltin");
      await p.waitForSelector("#patchList input[type=checkbox]");
      await p.check("#patchList input[type=checkbox]");   // first patch is the EWS bypass
      await p.check("#pForce");
    }
    if (name === "flash" || name === "eeprom" || name === "kline") await p.click("#logClear");
    await p.evaluate(([title, steps]) => {
      scrollTo(0, 0);                                   // the sidebar sticks to the top of the window
      const dot = "display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:50%;background:#d97706;color:#fff;font:bold 13px sans-serif;";
      steps.forEach(([sel], i) => {
        const t = sel === "#patchList" ? document.querySelector("#patchList input[type=checkbox]") : document.querySelector(sel);
        const r = t.getBoundingClientRect(), e = document.createElement("div");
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
  const help = await p.evaluate(() => document.getElementById("helpText").innerHTML);
  await d.setContent(`<style>@page{size:1500px ${H}px;margin:0}@page help{size:1500px 2120px;margin:90px 130px}
    #help{page:help;font:23px/1.5 'DejaVu Sans',sans-serif;color:#1f2937}#help h1{font-size:44px;margin:0 0 6px}#help h2{font-size:30px;margin:34px 0 8px;break-after:avoid}
    #help li{margin:8px 0;break-inside:avoid}#help p{margin:8px 0 14px}#help tr,#help .warn{break-inside:avoid}#help .warn{border:2px solid #d0b062;background:#fffbe9;border-radius:8px;padding:12px 18px}
    #help table{border-collapse:collapse;font:inherit;break-inside:avoid}#help td,#help th{border:1px solid #aca899;padding:8px 14px;text-align:left;vertical-align:top}
    body{margin:0}img{display:block;width:1500px;break-after:page}img:last-child{break-after:auto}</style><div id="help"><h1>BMW DME Toolbox: how to use it</h1><p>The same text is in the page's Help tab. Annotated screenshots follow after it.</p>${help}</div>` +
    shots.map(([f]) => `<img src="data:image/png;base64,${fs.readFileSync(f).toString("base64")}">`).join(""), { waitUntil: "load" });
  await d.pdf({ path: path.join(__dirname, "BMW_ECU_Toolbox_UI_guide.pdf"), preferCSSPageSize: true, printBackground: true });
  await b.close();
})();
