// Runs the page's M5.2 calibration writer and cable read over the PHONE transport
// (FtdiUsbPort / WebUSB), not the desktop Web Serial port. It drives the real
// FtdiUsbPort class in index.html with a simulated FTDI device that wraps the same
// DME emulator (m52_ecu_sim.js), so the 8E1 open, the status-byte framing, the
// supply-voltage check and the long erase wait are all exercised the way an
// Android phone would.
//   node findings/26_M52_flash_scripts/verify_m52_phone.js        (needs playwright)
const fs = require("fs"), path = require("path"), { chromium } = require("playwright");
const ROOT = path.resolve(__dirname, "../..");
const US = fs.readFileSync(path.join(ROOT, "dumps/USA_z3_1.9L_fullread.bin"));
const EU = fs.readFileSync(path.join(ROOT, "dumps/EU_m5.2_fullread.bin"));

async function run(browser, name, s) {
  const page = await browser.newPage();
  page.on("pageerror", e => console.log(name, "PAGE ERROR", e.message));
  const html = fs.readFileSync(path.join(ROOT, "index.html"), "utf8").replace("const sleep = ms", "let sleep = ms");
  await page.route("http://localhost/**", r => r.request().url().endsWith("/") ? r.fulfill({ contentType: "text/html", body: html }) : r.abort());
  await page.goto("http://localhost/");
  await page.addScriptTag({ path: path.join(__dirname, "m52_ecu_sim.js") });
  const out = await page.evaluate(async ({ s, ecu, rom }) => {
    const b = x => Uint8Array.from(atob(x), c => c.charCodeAt(0)), img = b(ecu), boot = b(rom);
    const e = new M52Ecu(img, boot, { vpp: s.vpp, gap: 2, eraseMs: 100 }), logs = [];
    say = t => logs.push(t); window.confirm = () => true;
    let clock = 1e12; Date.now = () => clock;
    sleep = ms => { clock += ms; e.run(ms); return new Promise(r => setTimeout(r)); };
    HTMLAnchorElement.prototype.click = () => {};

    // ---- A simulated FTDI device, the shape FtdiUsbPort drives over WebUSB ----
    // Every reply from the DME is handed back the way the real chip does it: each
    // bulk IN packet starts with two modem/line-status bytes, then the data.
    const PKT = 512, ctrl = [];
    let rx = [], phoneBadStatus = 0;
    const dev = {
      deviceVersionMajor: 0, deviceVersionMinor: 6, deviceVersionSubminor: 0, opened: false,
      async open() { this.opened = true; },
      async close() { this.opened = false; },
      async selectConfiguration() {},
      get configuration() { return { interfaces: [{ interfaceNumber: 0, alternate: { endpoints: [
        { direction: "in", type: "bulk", endpointNumber: 1, packetSize: PKT },
        { direction: "out", type: "bulk", endpointNumber: 2, packetSize: PKT }] } }] }; },
      async claimInterface() {},
      async clearHalt() {},
      async controlTransferOut(setup) { ctrl.push(setup); return { status: "ok" }; },
      async transferOut(ep, data) {
        const g = [...new Uint8Array(data.buffer, data.byteOffset || 0, data.byteLength)];
        rx.push({ data: Uint8Array.from(g) });                           // the single-wire K-line echoes what we send
        if (g[2] === 0x0B) e.r[0x74] = s.supply || 0x94;                 // supply reading
        const r = e.send(g, g[2] === 7 && g[3] === 6 ? 20000 : 1500);
        if (r && r.length) {
          if (phoneBadStatus > 0) { phoneBadStatus--; rx.push({ bad: true }); }  // a garbled byte on the line
          else rx.push({ data: Uint8Array.from(r) });
        }
        return { status: "ok", bytesWritten: data.byteLength };
      },
      transferIn(ep, len) {
        return new Promise(resolve => {
          const tick = () => {
            if (!this.opened) return resolve({ status: "ok", data: new DataView(Uint8Array.of(0x01, 0x60).buffer) });
            if (rx.length) {
              const msg = rx.shift();
              if (msg.bad) return resolve({ status: "ok", data: new DataView(Uint8Array.of(0x01, 0x60 | 0x08, 0x00).buffer) }); // framing-error flag on a received byte
              const pkt = new Uint8Array(2 + msg.data.length); pkt[0] = 0x01; pkt[1] = 0x60; pkt.set(msg.data, 2);
              return resolve({ status: "ok", data: new DataView(pkt.buffer) });
            }
            resolve({ status: "ok", data: new DataView(Uint8Array.of(0x01, 0x60).buffer) });   // status-only poll, like an idle FTDI latency tick
          };
          rx.length ? tick() : setTimeout(tick, 1);
        });
      }
    };
    navigator.usb = { requestDevice: async () => dev };

    // Open exactly as the K-line Connect does on a phone.
    port = new FtdiUsbPort(dev);
    await port.open({ baudRate: 9600, dataBits: 8, parity: "even", stopBits: 1 });
    const set8E1 = ctrl.some(c => c.request === 4 && c.value === (8 | (2 << 8)));   // data bits | even parity

    if (s.parity) { phoneBadStatus = 1; let surfaced = false;
      try { await m52Read(FLASH_DRIVERS["m5.2"], 0x8000, 16); } catch (err) { surfaced = /garbled|parity|framing/i.test(err.message); }
      await port.close(); return { set8E1, parity: surfaced, logs };
    }

    // Build a file that differs from the DME (a few cal bytes), fix its checksum.
    let f = img.slice();
    for (let a = 0x8100; a < 0xA900; a += 0x91) f[a] ^= 0x15; csFixCal(f); f.fill(0x33, 0xBD38, 0xBD40);
    const want = img.slice(); want.set(f.subarray(0x8000, 0xBD14), 0x8000);

    let readOk = null;
    if (s.read) { const r = await obdReadImage(FLASH_DRIVERS["m5.2"], "full"); readOk = r.length === img.length && csStatus(r).every(x => x.layoutOk && x.ok); }

    $("flEcu").value = "m5.2"; flFw = f; $("flArm").checked = true; flRefresh();
    const enabled = !$("flWrite").disabled;
    await flRun();
    const same = (a, c) => a.every((v, i) => v === c[i]);
    const res = { set8E1, enabled, readOk, ok: same(e.flash, want), untouched: same(e.flash, img),
      erases: e.ops.erase.join(","), bad: e.ops.badProgram, status: $("status") ? $("status").textContent : "", logs };
    await port.close();
    return res;
  }, { s, ecu: EU.toString("base64"), rom: US.subarray(0x2000, 0x4000).toString("base64") });
  await page.close();

  let pass, detail;
  if (s.parity) { pass = out.set8E1 && out.parity; detail = `8E1 set: ${out.set8E1}; line error surfaced: ${out.parity}`; }
  else if (s.vpp === false) { pass = out.set8E1 && out.untouched && out.logs.some(t => /no programming voltage/i.test(t)); detail = `8E1 set: ${out.set8E1}; voltage check stopped the write, flash untouched`; }
  else { pass = out.set8E1 && out.enabled && (s.read ? out.readOk : true) && out.ok && out.bad === 0; detail = `8E1 set: ${out.set8E1}; cable read: ${s.read ? out.readOk : "n/a"}; flash = file; erases ${out.erases}`; }
  console.log(`${pass ? "PASS" : "FAIL"} ${name.padEnd(12)} ${detail}`);
  if (!pass) console.log("  " + out.logs.join("\n  "));
  return pass;
}

(async () => {
  const browser = await chromium.launch();
  const cases = [["write", { vpp: true, read: true }], ["novolts", { vpp: false }], ["parity", { vpp: true, parity: true }]];
  let ok = true;
  for (const [n, s] of cases) { try { ok = await run(browser, n, s) && ok; } catch (e) { ok = false; console.log("FAIL", n, e.message); } }
  await browser.close(); process.exit(ok ? 0 : 1);
})();
