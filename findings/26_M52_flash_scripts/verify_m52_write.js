// Runs the page's M5.2 calibration writer against the DME's own code in m52_ecu_sim.js.
//   node findings/26_M52_flash_scripts/verify_m52_write.js [scenario ...] [--ecu=read.bin] [--file=image.bin]     (needs playwright)
// With no scenario named it runs them all, four at a time. cut:N cuts the power at flash operation N.
const fs = require("fs"), path = require("path"), { chromium } = require("playwright");
const ROOT = path.resolve(__dirname, "../.."), args = process.argv.slice(2), opt = n => (args.find(a => a.startsWith("--" + n + "=")) || "").split("=")[1];
const US = fs.readFileSync(path.join(ROOT, "dumps/USA_z3_1.9L_fullread.bin")), EU = fs.readFileSync(path.join(ROOT, "dumps/EU_m5.2_fullread.bin"));
const ecuBin = opt("ecu") ? fs.readFileSync(opt("ecu")) : EU, fileBin = opt("file") ? fs.readFileSync(opt("file")) : null;
// cut = flash operation at which the power goes; the page then writes again after power-on
const S = {
  normal: { fullRead: true }, check: { check: true }, check_novolts: { check: true, vpp: false }, check_noise: { check: true, noise: 0.02 }, check_rom: { check: true, rom: true }, check_silent: { check: true, vpp: false, silent: true }, check_lost: { check: true, vpp: false, lose: 1 }, lowsupply: { supply: 0x7F }, highsupply: { supply: 0xA8 }, check_lowsupply: { check: true, supply: 0x7F }, eraseerr_page: { badErase: [0x40, 1] }, eraseerr_cal: { badErase: [0x80, 0] }, eraseerr_part: { badErase: [0x80, 0.5], cut: 1e9 }, noerase: { drop: [6, "command", 1] }, noerasereply: { drop: [6, "reply", 1] }, nofinal: { drop: [15, "command", 1] }, nofinalreply: { drop: [15, "reply", 1] }, lostwrites: { drop: [2, "command", 5] }, quiet: { vpp: false, quiet: true }, check_quiet: { check: true, vpp: false, quiet: true }, quietdrop: { dropAt: 4000, quiet: true }, silent: { vpp: false, silent: true }, silentdrop: { dropAt: 4000, silent: true }, novolts: { vpp: false }, noise: { noise: 0.02 }, badsum: { badsum: true }, program: { program: true }, rom: { rom: true }, voltsdrop: { dropAt: 4000 },
  cut_page_erase: { cut: 1 }, cut_page_copy: { cut: 300 }, cut_cal_erase: { cut: 750 }, cut_restore: { cut: 1000 }, cut_restored: { cut: 1500 }, cut_early: { cut: 1700 }, cut_mid: { cut: 9000 }, cut_keep_end: { cut: 1499 }, cut_late: { cut: -60 }, cut_last: { cut: -4 }
};
async function run(browser, name) {
  if (/^cut:\d+$/.test(name)) S[name] = { cut: +name.slice(4) };
  const page = await browser.newPage(); page.on("pageerror", e => console.log(name, "PAGE ERROR", e.message));
  const html = fs.readFileSync(path.join(ROOT, "index.html"), "utf8").replace("const sleep = ms", "let sleep = ms");   // so waiting can run the emulated DME
  await page.route("http://localhost/**", r => r.request().url().endsWith("/") ? r.fulfill({ contentType: "text/html", body: html }) : r.abort()); await page.goto("http://localhost/"); await page.addScriptTag({ path: path.join(__dirname, "m52_ecu_sim.js") });
  const out = await page.evaluate(async ({ s, ecu, rom, file }) => {
    const b = x => Uint8Array.from(atob(x), c => c.charCodeAt(0)), img = b(ecu), boot = b(rom); if (s.program) img[0x5000] ^= 1; const e = new M52Ecu(img, boot, { vpp: s.vpp, quiet: s.quiet, gap: 2, eraseMs: 100 }), logs = [];
    say = t => logs.push(t); window.confirm = () => true; let clock = 1e12; Date.now = () => clock; sleep = ms => { clock += ms; e.run(ms); return new Promise(r => setTimeout(r)); }; HTMLAnchorElement.prototype.click = () => {};
    e.badErase = s.badErase; let rnd = 1, unanswered = 0; const noise = () => s.noise && (rnd = rnd * 48271 % 2147483647) / 2147483647 < s.noise;
    let q = [], wake = null; const put = a => { q.push(Uint8Array.from(a)); if (wake) { const w = wake; wake = null; w({ value: q.shift() }); } };
    port = { writable: { getWriter: () => ({ write: async f => { put(f); const g = [...f]; if (noise()) g[3] ^= 8; if (g[2] === 0x0B) e.r[0x74] = s.supply || 0x94; const hit = s.drop && g[2] === 7 && g[3] === s.drop[0] && (g[3] !== 2 || e.ops.erase.length) && s.drop[2]-- > 0, r = hit && s.drop[1] === "command" ? [] : e.send(g, g[2] === 7 && g[3] === 6 ? 20000 : 1500); if (hit) r.length = 0; else if (!r.length && !e.off) unanswered++; if (g[2] === 7 && g[3] !== 15 && (s.silent && !e.vpp || s.lose && s.lose-- > 0)) r.length = 0; if (r.length && noise()) r[r.length - 1] ^= 1; if (r.length) put(r); }, releaseLock() {} }) },
             readable: { getReader: () => ({ read: () => q.length ? Promise.resolve({ value: q.shift() }) : new Promise(r => { wake = r; }), releaseLock() { wake = null; q = []; } }) } };
    if (!s.fullRead) obdReadImage = async () => { const o = e.flash.slice(); o.fill(0xFF, 0, 0x4000); o.fill(0xFF, 0x1C000); return o; };   // the cable read itself is covered by "normal"
    let f = file ? b(file) : img.slice();
    if (!file) { for (let a = 0x8100; a < 0xA900; a += 0x91) f[a] ^= 0x15; csFixCal(f); f.fill(0x33, 0xBD38, 0xBD40); }
    if (s.badsum) f[0x8200] ^= 1; if (s.program) f[0x5000] ^= 1; if (s.rom) e.boot[0x1000] ^= 1;
    const want = img.slice(); want.set(f.subarray(0x8000, 0xBD14), 0x8000);
    $("flEcu").value = "m5.2"; flFw = f; $("flArm").checked = true; flRefresh(); if (s.check) { flFw = null; $("flArm").checked = false; flRefresh(); }
    const enabled = s.check ? !$("flVolt").disabled && $("flWrite").disabled : !$("flWrite").disabled;
    const same = (a, c) => a.every((v, i) => v === c[i]), ops = () => e.ops.program + e.ops.erase.length;
    if (s.dropAt) e.cutAt = x => { if (ops() >= s.dropAt) { x.vpp = false; x.cutAt = null; } return false; };
    if (s.cut) { const total = 17284 - 2; const at = s.cut > 0 ? s.cut : 0; let left = null;
      e.cutAt = x => { if (at ? ops() >= at : (e.flash.subarray(0x8034, 0xBC42).every((v, i) => v === want[0x8034 + i]) && (left === null ? left = 0x34 + s.cut : left--) <= 0)) { x.cutAt = null; return true; } return false; }; }
    await (s.check ? m52VoltCheck() : flRun()); const first = $("status") ? $("status").textContent : "", firstLog = logs.slice(); let mode = null, mid = null;
    if (s.cut || s.dropAt) { mid = e.off ? "power cut" : "error"; e.vpp = true; e.badErase = null; if (s.badErase && mid === "error") mid = "power cut"; if (s.cut) { if (e.flash[0xBFFA] !== 0xA5 || e.flash[0xBFFB] !== 0x5A) want.set(f.subarray(0xBD14, 0xC000), 0xBD14); e.powerOn(); mode = e.mode; } await flRun(); }
    const ok = same(e.flash, want), untouched = same(e.flash, img); e.powerOn();
    return { unanswered, enabled, first, mid, mode, ok, untouched, start: e.mode, bad: e.ops.badProgram, erases: e.ops.erase.join(","), touched: [...(e.touched || [])], status: $("status") ? $("status").textContent : "", log: s.cut ? logs.slice(firstLog.length) : logs };
  }, { s: S[name], ecu: ecuBin.toString("base64"), rom: US.subarray(0x2000, 0x4000).toString("base64"), file: fileBin && fileBin.toString("base64") });
  await page.close();
  const why = { novolts: /no programming voltage/, badsum: /checksums in the file are wrong/, program: /program in the file is not the one/, rom: /routine is not the one/, quiet: /no programming voltage/, check_quiet: /no programming voltage/, check: /the flash took the test word/, check_noise: /the flash took the test word/, check_novolts: /no programming voltage/, check_lost: /no programming voltage/, check_silent: /voltage test failed: no valid reply/, silent: /voltage test failed: no valid reply/, check_rom: /routine is not the one/, lowsupply: /Stopped: set the supply to 14 V/, highsupply: /Stopped: set the supply to 14 V/, check_lowsupply: /Writing needs 14 V/, eraseerr_page: /still reads exactly as in the backup/, eraseerr_cal: /still reads exactly as in the backup/ }[name], refuse = !!why;
  const pass = (!refuse || out.log.some(t => why.test(t))) && out.enabled && out.start === "app" && out.bad === 0 && (refuse ? out.untouched && !/cal/.test(S[name].badErase ? "" : out.erases) && (S[name].badErase || !out.erases) : out.ok) && (refuse ? !out.touched.length : out.touched.every(x => x === 2)) && (!S[name].cut || (out.mid === "power cut"));
  console.log(`${pass ? "PASS" : "FAIL"} ${name.padEnd(15)} ${refuse ? (S[name].check ? "voltage check, flash untouched" : "refused, flash untouched") : "flash = file (own id block kept)"}; erases ${out.erases || "none"}${out.mode ? "; after the power cut it started in: " + out.mode : ""}; starts: ${out.start}; unanswered: ${out.unanswered}`);
  if (!pass || args.includes("--log")) console.log(JSON.stringify({ ...out, log: undefined }), "\n  " + out.log.join("\n  "));
  return pass;
}
(async () => {
  const names = args.filter(a => !a.startsWith("--")), list = names.length ? names : Object.keys(S), browser = await chromium.launch(); let ok = true;
  await Promise.all([0, 1, 2, 3].map(async () => { while (list.length) { const n = list.shift(); try { ok = await run(browser, n) && ok; } catch (e) { ok = false; console.log("FAIL", n, e.message); } } }));
  await browser.close(); process.exit(ok ? 0 : 1);
})();
