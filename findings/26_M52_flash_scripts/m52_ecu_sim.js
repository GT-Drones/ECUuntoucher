// Runs the Bosch M5.2's own code (8xC196-family CPU) against simulated flash, timers, serial port and programming voltage.
// It executes the real boot ROM (file 0x2000-0x3FFF of the USA full read) and the real program of whatever image is loaded.
// Assumed, not read from the chip: what the hardware registers listed in rd8/wr8 do. See findings/26_M52_flash.md.
(function (root) {
  const BY = o => o & 1;
  class M52Ecu {
    constructor(image, bootRom, opt = {}) {          // image: 128 KB; bootRom: 8 KB from 0x2000
      this.flash = Uint8Array.from(image); this.boot = Uint8Array.from(bootRom);
      this.page = new Uint8Array(0x2000).fill(0xFF);  // the 8 KB area the boot ROM uses as scratch during an erase (selector 2)
      this.vpp = opt.vpp !== false; this.quiet = !!opt.quiet; this.gap = opt.gap === undefined ? 40 : opt.gap;   // gap: ms between a reply and the next command
         // quiet: without the voltage the flash reports "done" and changes nothing
       this.eraseMs = opt.eraseMs || 2000;
      this.ops = { erase: [], program: 0, badProgram: 0 }; this.resets = 0; this.onTx = () => {};
      this.cutAt = null;                             // optional (ecu) => bool, checked on each flash operation: cut the power there
      this.powerOn();
    }
    powerOn() {
      this.r = new Uint8Array(0x200); this.ram = new Uint8Array(0x2000); this.us = 0; this.horizon = 0; this.pc = 0x2080;
      this.C = this.Z = this.N = this.V = this.I = 0; this.ovf = 0; this.cmd = 0; this.busyTill = 0; this.stat = 0; this.pend = null;
      this.rx = []; this.rxAt = 0; this.txAt = 0; this.txB = this.txHold = -1; this.tiAt = 0; this.ser = 0; this.off = false; this.mode = "start"; this.r[2] = this.r[3] = 0xFF;
      for (let i = 0; i < 5e6 && this.mode === "start"; i++) this.step();
      if (this.mode === "start") throw new Error("DME did not start, pc " + this.pc.toString(16));
    }
    // ---- memory
    faddr(a) { return a < 0xC000 ? a : [0x10000, 0x14000, 0x18000, 0xC000][this.ram[0xC1A] & 3] + a - 0xC000; }
    rd8(a) {
      a &= 0xFFFF;
      if (a < 0x200) return a < 2 ? 0 : a < 4 ? 0xFF : this.r[a];
      if (a < 0x600) return this.page[(this.ram[0xC1C] & 7) * 0x400 + a - 0x200];
      if (a < 0x2000) {
        if (a === 0xC12) { this.settle(); return this.stat; }
        if (a === 0x1F9E) return this.us & 0xFF; if (a === 0x1F9F) return this.us >> 8 & 0xFF;   // free-running, 1 us
        if (a === 0x1F9A || a === 0x1F9B) return 0;                                              // crank pulses: engine not turning
        if (a === 0x1FB9) { const v = this.ser; this.ser = 0; return v; }
        if (a === 0x1FAA) return 0;                                                              // A/D conversion finished
        return this.ram[a];
      }
      if (a < 0x4000) return this.boot[a - 0x2000];
      const v = this.flash[this.faddr(a)];
      return this.ram[0xC18] & 2 ? v ^ 0xFF : v;      // the routine only checks that this switch changes what it reads
    }
    wr8(a, v) {
      a &= 0xFFFF; v &= 0xFF;
      if (a < 0x200) { if (a > 3) this.r[a] = v; return; }
      if (a < 0x600) return this.prog(a, v);
      if (a < 0x2000) {
        if (a === 0xC12) { this.armErase = v & 1; if (!v) this.stat = 0; return; }
        if (a === 0xC07) { this.cmd = v; if ((v & 0x3F) === 4 && this.armErase) this.startErase(v); return; }
        if (a === 0x1FBA) { if (this.txB < 0) this.shift(v); else this.txHold = v; return; }
        this.ram[a] = v; return;
      }
      if (a >= 0x4000) this.prog(a, v);
    }
    // Serial output, 11 bits at 9600. The DME is told at the start of the stop bit that the next byte may be loaded.
    shift(v) { this.txB = v; this.txAt = this.us + 1146; this.tiAt = this.us + 1042; }
    rd16(a) { return this.rd8(a) | this.rd8(a + 1) << 8; }
    wr16(a, v) { this.wr8(a, v); this.wr8(a + 1, v >> 8); }
    // ---- flash: programming can only clear bits, and nothing happens without the programming voltage
    vppOn() { return this.vpp && !(this.ram[0x1FCD] & 4); }
    hit() { if (this.cutAt && this.cutAt(this)) this.off = true; return this.off; }
    prog(a, v) {
      if (this.cmd !== 1) return;
      if (!this.vppOn()) { this.stat = this.quiet ? 0x80 : 0x88; return; }
      if (this.hit()) return;
      const m = a < 0x600 ? this.page : this.flash, i = a < 0x600 ? (this.ram[0xC1C] & 7) * 0x400 + a - 0x200 : this.faddr(a);
      if ((m[i] & v) !== v) this.ops.badProgram++;
      m[i] &= v; this.ops.program++; this.stat = 0; this.busyTill = this.us + 15; this.pend = null;
      if (m === this.flash) (this.touched = this.touched || new Set()).add(i >> 14);
    }
    startErase(v) {
      if (!this.vppOn()) { this.stat = this.quiet ? 0x80 : 0x88; this.pend = null; return; }
      this.stat = 0; this.busyTill = this.us + this.eraseMs * 1000; this.pend = v & 0xC0; this.armErase = 0;
      if (this.hit()) { this.fillErase(0.5); this.pend = null; }
      this.bad = this.badErase && this.badErase[0] === this.pend;   // badErase: [block bits, part of the block that gets erased]: ends with the error bit
    }
    fillErase(part) {
      const f = this.flash, b = this.pend;
      this.ops.erase.push(b === 0x40 ? "page" : b === 0x80 ? "calibration" : "program");
      if (b === 0x40) this.page.fill(0xFF);
      else if (b === 0x80) f.fill(0xFF, 0x8000, 0x8000 + 0x4000 * part);
      else { f.fill(0xFF, 0x4000, 0x8000); f.fill(0xFF, 0xC000, 0x20000); }
    }
    settle() {
      if (this.stat & 0x80 || this.us < this.busyTill || !this.busyTill) return;
      if (this.pend !== null) { if (this.hit()) return; if (!this.bad || this.badErase[1]) this.fillErase(this.bad ? this.badErase[1] : 1); this.pend = null; if (this.bad) { this.stat = 0xA0; this.busyTill = 0; this.bad = false; return; } }
      this.stat = 0x80; this.busyTill = 0;
    }
    // ---- CPU helpers
    f8() { const v = this.rd8(this.pc); this.pc = this.pc + 1 & 0xFFFF; return v; }
    f16() { const l = this.f8(); return l | this.f8() << 8; }
    push(v) { const s = this.rd16(0x18) - 2 & 0xFFFF; this.wr16(0x18, s); this.wr16(s, v); }
    pop() { const s = this.rd16(0x18), v = this.rd16(s); this.wr16(0x18, s + 2 & 0xFFFF); return v; }
    psw() { return (this.Z << 7 | this.N << 6 | this.V << 5 | this.C << 3 | this.I << 1) << 8 | this.r[8]; }
    setPsw(v) { this.r[8] = v & 0xFF; v >>= 8; this.Z = v >> 7 & 1; this.N = v >> 6 & 1; this.V = v >> 5 & 1; this.C = v >> 3 & 1; this.I = v >> 1 & 1; }
    src(m, byte) {                                    // operand of the four addressing modes
      if (m === 0) { const a = this.f8(); return byte ? this.rd8(a) : this.rd16(a); }
      if (m === 1) return byte ? this.f8() : this.f16();
      const a = this.ea(m, byte); return byte ? this.rd8(a) : this.rd16(a);
    }
    ea(m, byte) {
      const x = this.f8();
      if (m === 0) return x;
      if (m === 2) { const p = x & 0xFE, a = this.rd16(p); if (x & 1) this.wr16(p, a + (byte ? 1 : 2) & 0xFFFF); return a; }
      if (x & 1) { const o = this.f16(); return o + this.rd16(x & 0xFE) & 0xFFFF; }
      const d = this.f8(); return (d > 127 ? d - 256 : d) + this.rd16(x) & 0xFFFF;
    }
    nz(v, byte) { const m = byte ? 0xFF : 0xFFFF; v &= m; this.Z = v ? 0 : 1; this.N = v >> (byte ? 7 : 15) & 1; return v; }
    add(a, b, c, byte) { const s = a + b + c, m = byte ? 0xFF : 0xFFFF, h = byte ? 0x80 : 0x8000; this.C = s > m ? 1 : 0; this.V = (~(a ^ b) & (a ^ s) & h) ? 1 : 0; return this.nz(s, byte); }
    sub(a, b, c, byte) { return this.add(a, ~b & (byte ? 0xFF : 0xFFFF), c, byte); }   // carry set = no borrow
    fail(o) { throw new Error(`opcode ${o.toString(16)} at ${(this.pc - 1).toString(16)} not handled`); }
    step() {
      const at = this.pc;
      if (at === 0x4122 && this.mode === "start") return this.enterApp();   // start-up checks passed: the program runs
      if (at === 0x2353 && this.mode === "start") this.mode = "boot";       // stayed in the boot ROM's programming mode
      // Nothing to do until the next byte or the next service: jump there instead of counting through the wait loop.
      if (at === 0x2361 && !this.ser) {
        let to = this.us + Math.max(0, (this.mode === "app" ? 42000 : 9990) - (this.us - this.rd16(0xE0) & 0xFFFF));
        for (const t of [this.horizon, this.rx.length ? this.rxAt : Infinity, this.txB >= 0 ? this.txAt : Infinity, this.tiAt || Infinity]) if (t > this.us) to = Math.min(to, t); else if (t === this.rxAt) to = this.us;
        if (to > this.us) { if (Math.floor(to / 65536) > Math.floor(this.us / 65536)) this.r[0x12] |= 2; this.us = to; }
      }
      // The running program serves the cable less often than the boot ROM's 10 ms loop; how often is not known, 42 ms here.
      if (at === 0x236F && this.mode === "app" && this.rd16(0xE4) < 42000) this.wr16(0xE4, 0);
      const o = this.f8(); this.us++;
      if ((this.us & 0xFFFF) === 0) this.r[0x12] |= 2;
      this.exec(o);
      if (this.tiAt && this.us >= this.tiAt) { this.tiAt = 0; this.ser |= 0x20; this.r[9] |= 1; }
      if (this.txB >= 0 && this.us >= this.txAt) { const b = this.txB, n = this.txHold; this.txB = this.txHold = -1; if (n >= 0) this.shift(n); this.onTx(b); }
      if (this.rx.length && this.us >= this.rxAt) { const b = this.rx.shift(); this.rxAt = this.us + 1146; if (this.ram[0x1FBB] & 8) { this.ram[0x1FB8] = b; this.ser |= 0x40; this.r[9] |= 2; } }
      if (this.I) {
        const lo = this.r[8] & this.r[9], hi = this.r[0x13] & this.r[0x12];
        if (lo || hi) {
          const w = hi || lo, n = 31 - Math.clz32(w); this.r[hi ? 0x12 : 9] &= ~(1 << n);
          this.push(this.pc); this.pc = this.rd16((hi ? 0x2030 : 0x2000) + 2 * n);
        }
      }
    }
    // The running program: its own command table, its own handlers in bank 2, and the boot ROM's serial service.
    enterApp() {
      this.mode = "app"; this.r.fill(0, 4); this.ram.fill(0, 0xC00); this.r[2] = this.r[3] = 0xFF; this.wr16(0x18, 0x200);
      this.ram[0xC1A] = 2; this.ram[0x1FCD] = 0xFF; this.r[0x5F] = 0xFF; this.ram[0x1FBB] = 0x0F; this.r[0x5A] = 2; this.r[8] = 2; this.r[0x13] = 2; this.I = 1;
      this.pc = 0x2353;
    }
    exec(o) {
      const byte = o & 0x10, m = o & 3;
      if (o >= 0x40 && o < 0x60) {
        const b = this.src(m, byte), a = this.f8(), x = byte ? this.rd8(a) : this.rd16(a), d = this.f8();
        return this.alu(o & 0xC, x, b, d, byte);
      }
      if (o >= 0x60 && o < 0x80) { const b = this.src(m, byte), d = this.f8(); return this.alu(o & 0xC, byte ? this.rd8(d) : this.rd16(d), b, d, byte); }
      if (o >= 0x80 && o < 0xC0) {
        const k = o & 0xEC, b = this.src(m, byte || k === 0xAC), d = this.f8(), x = byte ? this.rd8(d) : this.rd16(d), w = v => byte ? this.wr8(d, v) : this.wr16(d, v);
        if (k === 0x80) { this.C = this.V = 0; return w(this.nz(x | b, byte)); }
        if (k === 0x84) { this.C = this.V = 0; return w(this.nz(x ^ b, byte)); }
        if (k === 0x88) { this.sub(x, b, 1, byte); return; }
        if (k === 0x8C) { if (byte) { const n = this.rd16(d); this.wr8(d, Math.floor(n / b)); this.wr8(d + 1, n % b); } else { const n = this.rd16(d) + this.rd16(d + 2) * 65536; this.wr16(d, Math.floor(n / b)); this.wr16(d + 2, n % b); } return; }
        if (k === 0xA0) return w(b);
        if (k === 0xA4 || k === 0xA8) { const z = this.Z, v = k === 0xA4 ? this.add(x, b, this.C, byte) : this.sub(x, b, this.C, byte); this.Z &= z; return w(v); }
        if (k === 0xAC) return this.wr16(d, byte && b > 127 ? b | 0xFF00 : b);
      }
      if (o >= 0x20 && o < 0x30) { let d = (o & 7) << 8 | this.f8(); if (d & 0x400) d -= 0x800; if (o & 8) this.push(this.pc); this.pc = this.pc + d & 0xFFFF; return; }
      const rel = ok => { const d = this.f8(); if (ok) this.pc = this.pc + (d > 127 ? d - 256 : d) & 0xFFFF; };
      if (o >= 0x30 && o < 0x40) { const v = this.rd8(this.f8()) >> (o & 7) & 1; return rel(o & 8 ? v : !v); }
      if (o >= 0xD0 && o < 0xE0) {
        const t = [0, this.C && !this.Z, !this.Z && !this.N, this.C, 0, this.V, !this.N, !this.Z][o & 7];   // JH, JGT, JC, JV, JGE, JNE
        switch (o) { case 0xD0: return rel(true); case 0xD8: case 0xDC: return rel(false); case 0xD4: return rel(true);
          case 0xD1: return rel(!t); case 0xD9: return rel(t); case 0xD2: return rel(t); case 0xDA: return rel(!t); case 0xD3: return rel(!t); case 0xDB: return rel(t);
          case 0xD5: return rel(!t); case 0xDD: return rel(t); case 0xD6: return rel(t); case 0xDE: return rel(!t); case 0xD7: return rel(t); case 0xDF: return rel(!t); }
      }
      const un = (v, d) => byte ? this.wr8(d, v) : this.wr16(d, v);
      switch (o) {
        case 0x00: this.f8(); return; case 0xFD: return;
        case 0x01: case 0x11: this.C = this.V = this.N = 0; this.Z = 1; return un(0, this.f8());
        case 0x02: case 0x12: { const d = this.f8(); return un(this.nz(~(byte ? this.rd8(d) : this.rd16(d)), byte), d); }
        case 0x03: case 0x13: { const d = this.f8(); return un(this.sub(0, byte ? this.rd8(d) : this.rd16(d), 1, byte), d); }
        case 0x05: case 0x15: { const d = this.f8(); return un(this.sub(byte ? this.rd8(d) : this.rd16(d), 1, 1, byte), d); }
        case 0x07: case 0x17: { const d = this.f8(); return un(this.add(byte ? this.rd8(d) : this.rd16(d), 1, 0, byte), d); }
        case 0x08: case 0x09: case 0x18: case 0x19: case 0x0C: case 0x0D: {
          let n = this.f8(); const d = this.f8(); if (n > 15) n = this.rd8(n) & 31;
          const w = byte ? 8 : o & 4 ? 32 : 16; let v = byte ? this.rd8(d) : o & 4 ? this.rd16(d) + this.rd16(d + 2) * 65536 : this.rd16(d); this.C = 0;
          for (; n; n--) if (o & 1) { this.C = v >= 2 ** (w - 1) ? 1 : 0; v = v * 2 % 2 ** w; } else { this.C = v % 2; v = Math.floor(v / 2); }
          this.Z = v ? 0 : 1; this.N = v >= 2 ** (w - 1) ? 1 : 0;
          if (w === 32) { this.wr16(d, v % 65536); return this.wr16(d + 2, Math.floor(v / 65536)); } return un(v, d);
        }
        case 0xC0: case 0xC2: case 0xC3: case 0xC4: case 0xC6: case 0xC7: { const b = o & 4, a = this.ea(m, b), d = this.f8(); return b ? this.wr8(a, this.rd8(d)) : this.wr16(a, this.rd16(d)); }
        case 0xC8: case 0xC9: case 0xCA: case 0xCB: return this.push(this.src(m, 0));
        case 0xCC: { const d = this.f8(); return this.wr16(d, this.pop()); }
        case 0xE0: { const d = this.f8(), v = this.rd8(d) - 1 & 0xFF; this.wr8(d, v); return rel(v); }
        case 0xE1: { const d = this.f8(), v = this.rd16(d) - 1 & 0xFFFF; this.wr16(d, v); return rel(v); }
        case 0xE3: this.pc = this.rd16(this.f8()); return;
        case 0xE7: case 0xEF: { const d = this.f16(); if (o & 8) this.push(this.pc); this.pc = this.pc + d & 0xFFFF; return; }
        case 0xF0: this.pc = this.pop(); return;
        case 0xF2: this.push(this.psw()); this.setPsw(0); return;
        case 0xF3: this.setPsw(this.pop()); return;
        case 0xF4: this.push(this.psw()); this.setPsw(0); this.push(this.r[0x13]); this.r[0x13] = 0; return;
        case 0xF5: this.r[0x13] = this.pop() & 0xFF; this.setPsw(this.pop()); return;
        case 0xF8: this.C = 0; return; case 0xF9: this.C = 1; return; case 0xFA: this.I = 0; return; case 0xFB: this.I = 1; return; case 0xFC: return;
        case 0xFF: this.resets++; return this.powerOn();
      }
      this.fail(o);
    }
    alu(k, x, b, d, byte) {
      const w = v => byte ? this.wr8(d, v) : this.wr16(d, v);
      if (k === 0) { this.C = this.V = 0; return w(this.nz(x & b, byte)); }
      if (k === 4) return w(this.add(x, b, 0, byte));
      if (k === 8) return w(this.sub(x, b, 1, byte));
      const p = x * b; this.wr16(d, p & 0xFFFF); if (!byte) this.wr16(d + 2, Math.floor(p / 65536));
    }
    // ---- test side: send one request, return the whole reply ([] if none)
    send(bytes, maxMs = 3000) {
      const out = []; if (this.off) return out;
      this.onTx = b => out.push(b); this.run(this.gap); this.rx = [...bytes]; this.rxAt = this.us + 1146;
      const end = this.horizon = this.us + maxMs * 1000;
      while (this.us < end && !this.off) { this.step(); if (out.length > 1 && out.length >= out[1] && this.txB < 0) break; }
      return this.off ? [] : out;
    }
    run(ms) { const end = this.horizon = this.us + ms * 1000; while (this.us < end && !this.off) this.step(); }
  }
  root.M52Ecu = M52Ecu; if (typeof module !== "undefined") module.exports = M52Ecu;
})(typeof window !== "undefined" ? window : globalThis);
