#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""
sim_ms43_flash.py — prove the resolved MS43 DS2 flash field-encoding against a
simulated ECU, WITHOUT any hardware.

This is the "test against a simulated ECU" step from findings/19. It does NOT
flash anything and it does NOT unlock the shipped writer (which stays inert).
It only proves that the resolved telegram field-encoding and the flash<->file
address map are self-consistent: encode a flash of a known image into DS2
telegrams, feed them to a model of the ECU, read the model back, and check the
model's flash matches the image's mapped regions exactly (and that boot/EWS was
never touched).

Run:  python3 -I sim_ms43_flash.py
Exit 0 and "ALL CHECKS PASSED" on success.
"""
import os, sys, random

# ---- resolved MS43 map (findings/19) ---------------------------------------
SIZE = 0x80000
FLASH_MAP = [  # (file_start, file_end_inclusive, flash_start)
    (0x00000, 0x0FFFF, 0x00000),  # boot+EWS+low : 1:1, never written over OBD
    (0x10000, 0x6FFFF, 0x90000),  # program      : file +0x80000
    (0x70000, 0x7FFFF, 0x70000),  # calibration  : 1:1
]
PROGRAM = (0x10000, 0x90000, 393200)   # file_off, flash_off, write length
CAL     = (0x70000, 0x70000, 65519)
SEED_FRAME_LEN = 46   # DS2 len byte value of the seed reply

def file_to_flash(file_addr):
    for fs, fe, fl in FLASH_MAP:
        if fs <= file_addr <= fe:
            return fl + (file_addr - fs)
    raise ValueError(f"file addr {file_addr:#x} outside image")

# ---- DS2 framing (same as the page's ds2Frame) -----------------------------
def ds2(addr, data):
    body = [addr, len(data) + 3] + list(data)
    return bytes(body + [xor(body)])

def xor(b):
    x = 0
    for v in b:
        x ^= v
    return x & 0xFF

def _seed_body():
    # 43 data bytes: [0xA0] + 42 deterministic values -> DS2 frame length byte 46
    return [0xA0] + [(i * 7 + 3) & 0xFF for i in range(42)]

# ---- simulated MS43 ECU ----------------------------------------------------
class SimMS43:
    """A deliberately strict model: it rejects a write/erase before unlock,
    enforces the 0x07 routine shape, and refuses to touch a protected sector.
    If the resolved encoding is wrong, these checks fail loudly."""
    ADDR = 0x12
    PROTECTED = [(0x00000, 0x0FFFF)]   # boot + EWS (flash 1:1), never written

    def __init__(self):
        # flash addressable up to 0x100000; init to 0xFF (erased)
        self.flash = bytearray(b"\xFF" * 0x100000)
        self.unlocked = False
        self.erased = set()   # span-start addresses that have been erased
        self.nonce = None
        # programmable flash spans (findings/19): program then calibration
        self.spans = {0x90000: (0x90000, 0xEFFFF), 0x70000: (0x70000, 0x7FFFF)}

    def _reply(self, data):
        return ds2(self.ADDR, data)

    def request(self, frame):
        assert frame[0] == self.ADDR, "wrong ECU address"
        assert xor(frame[:-1]) == frame[-1], "bad request checksum"
        assert frame[1] == len(frame), "bad length byte"
        d = list(frame[2:-1])
        op = d[0]

        if op == 0x00:                       # IDENT
            return self._reply([0xA0] + [0] * 60)

        if op == 0x90:                       # security access
            if len(d) == 5 and d[1:4] == [0x42, 0x4D, 0x57]:   # seed request "BMW"
                self.nonce = d[4]
                body = _seed_body()          # 43 data bytes -> DS2 len byte 46
                return self._reply(body)
            elif len(d) == 5:                # key submission
                want = self._expected_key()
                if d[1:] == want:
                    self.unlocked = True
                    return self._reply([0xA0])
                return self._reply([0xB0])   # bad key
            raise AssertionError("malformed 0x90")

        if op == 0x06:                       # memory read: 06 00 A2 A1 A0 n
            assert d[1] == 0x00, "read seg byte must be 0"
            a = (d[2] << 16) | (d[3] << 8) | d[4]
            n = d[5]
            assert n <= 123, "read block too large"
            return self._reply([0xA0] + list(self.flash[a:a + n]))

        if op == 0x07:                       # flash routine
            sub = d[1]
            a = (d[2] << 16) | (d[3] << 8) | d[4]
            if sub == 0x0F:                  # erase sector
                if not self.unlocked:
                    return self._reply([0xA2])          # security needed
                self._forbid(a)
                start = self._span_of(a)
                s_, e_ = self.spans[start]
                for i in range(s_, e_ + 1):
                    self.flash[i] = 0xFF
                self.erased.add(start)
                return self._reply([0xA0])
            if sub == 0x06:                  # prepare sector
                assert self.unlocked
                self._forbid(a)
                assert self._span_of(a) in self.erased, "prepare before erase"
                return self._ok_routine()
            if sub == 0x02:                  # write
                assert self.unlocked
                n = d[5]
                data = d[6:6 + n]
                assert n <= 118, "write block too large"
                self._forbid(a)
                assert self._span_of(a) in self.erased, "write before erase"
                self.flash[a:a + n] = bytes(data)
                return self._ok_routine()
            raise AssertionError(f"unknown 0x07 sub {sub:#x}")

        if op == 0x11:                       # reset
            return self._reply([0xA0])

        raise AssertionError(f"unknown op {op:#x}")

    def _ok_routine(self):
        # routine reply with resp[2]=0xA0 and resp[8]=1 (ok). Build a frame
        # whose data bytes put 0x01 at absolute frame index 8.
        # frame = [addr,len, d0..], so data index k is frame index k+2.
        # resp[8] -> data index 6.
        data = [0xA0, 0, 0, 0, 0, 0, 0x01]
        return self._reply(data)

    def _forbid(self, flash_addr):
        for s, e in self.PROTECTED:
            if s <= flash_addr <= e:
                raise AssertionError(f"touched protected flash {flash_addr:#x}")

    def _span_of(self, flash_addr):
        for start, (s, e) in self.spans.items():
            if s <= flash_addr <= e:
                return start
        raise AssertionError(f"flash {flash_addr:#x} is in no programmable span")

    def _expected_key(self):
        f = list(ds2(self.ADDR, _seed_body()))   # exactly what the host receives
        n = self.nonce
        return [(f[(n + i) % f[1]] + f[18 + i] + f[41 + i]) & 0xFF for i in range(4)]


# ---- the host side: the resolved encoding (mirrors the inert driver) -------
class Host:
    ADDR = 0x12

    def __init__(self, ecu):
        self.ecu = ecu

    def unlock(self):
        nonce = random.randint(1, 23)
        seed = self.ecu.request(ds2(self.ADDR, [0x90, 0x42, 0x4D, 0x57, nonce]))
        assert seed[2] == 0xA0
        if seed[1] == 0x05:
            return
        assert seed[1] == SEED_FRAME_LEN, f"seed len {seed[1]:#x}"
        f = list(seed)                       # whole frame
        key = [(f[(nonce + i) % f[1]] + f[18 + i] + f[41 + i]) & 0xFF for i in range(4)]
        rep = self.ecu.request(ds2(self.ADDR, [0x90] + key))
        assert rep[2] == 0xA0, "unlock refused"

    def erase(self, flash_addr):
        r = self.ecu.request(ds2(self.ADDR, [0x07, 0x0F, (flash_addr >> 16) & 0xFF,
                                             (flash_addr >> 8) & 0xFF, flash_addr & 0xFF, 0x00]))
        assert r[2] == 0xA0, f"erase status {r[2]:#x}"

    def prepare(self, flash_addr):
        r = self.ecu.request(ds2(self.ADDR, [0x07, 0x06, (flash_addr >> 16) & 0xFF,
                                             (flash_addr >> 8) & 0xFF, flash_addr & 0xFF, 0x00]))
        assert r[2] == 0xA0 and r[8] == 1, "prepare failed"

    def write_region(self, img, file_off, flash_off, length):
        off = 0
        while off < length:
            # sparse: skip FF FF pairs
            while off + 1 < length and img[file_off + off] == 0xFF and img[file_off + off + 1] == 0xFF:
                off += 2
            if off >= length:
                break
            n = min(118, length - off)
            while n > 2 and img[file_off + off + n - 2] == 0xFF and img[file_off + off + n - 1] == 0xFF:
                n -= 2
            a = flash_off + off
            self.ecu.request(ds2(self.ADDR, [0x07, 0x02, (a >> 16) & 0xFF, (a >> 8) & 0xFF,
                                             a & 0xFF, n] + list(img[file_off + off:file_off + off + n])))
            off += n

    def read(self, flash_addr, length):
        out = bytearray()
        while len(out) < length:
            n = min(123, length - len(out))
            a = flash_addr + len(out)
            r = self.ecu.request(ds2(self.ADDR, [0x06, 0x00, (a >> 16) & 0xFF,
                                                 (a >> 8) & 0xFF, a & 0xFF, n]))
            assert r[2] == 0xA0
            out += r[3:3 + n]
        return bytes(out)


def main():
    random.seed(1)
    # a believable image: FF boot/ews, random-ish program+cal with some FF runs
    img = bytearray(b"\xFF" * SIZE)
    for i in range(0x10000, 0x70000):
        img[i] = (i * 37 + 11) & 0xFF if (i // 64) % 5 else 0xFF   # some FF runs
    for i in range(0x70000, 0x80000):
        img[i] = (i * 13 + 7) & 0xFF if (i // 48) % 4 else 0xFF

    ecu = SimMS43()
    host = Host(ecu)

    # full flash (program + cal), region-start erases (nfsx model)
    host.unlock()
    host.erase(PROGRAM[1]); host.prepare(PROGRAM[1])
    host.write_region(img, PROGRAM[0], PROGRAM[1], PROGRAM[2])
    host.erase(CAL[1]); host.prepare(CAL[1])
    host.write_region(img, CAL[0], CAL[1], CAL[2])

    ok = True
    # program region: file 0x10000..+393200 must equal flash 0x90000..
    prog = host.read(PROGRAM[1], PROGRAM[2])
    if prog != bytes(img[PROGRAM[0]:PROGRAM[0] + PROGRAM[2]]):
        print("FAIL: program region mismatch"); ok = False
    else:
        print(f"OK: program {PROGRAM[2]} bytes round-tripped (file 0x10000 -> flash 0x90000)")

    cal = host.read(CAL[1], CAL[2])
    if cal != bytes(img[CAL[0]:CAL[0] + CAL[2]]):
        print("FAIL: calibration region mismatch"); ok = False
    else:
        print(f"OK: calibration {CAL[2]} bytes round-tripped (file 0x70000 -> flash 0x70000)")

    # boot/EWS flash (0x00000..0x0FFFF) must still be fully erased (never written)
    if any(b != 0xFF for b in ecu.flash[0x00000:0x10000]):
        print("FAIL: boot/EWS flash was modified"); ok = False
    else:
        print("OK: boot/EWS flash (0x00000-0x0FFFF) untouched")

    # a flash with no unlock must be refused
    ecu2 = SimMS43()
    try:
        Host(ecu2).erase(0x90000)
        print("FAIL: erase accepted without unlock"); ok = False
    except AssertionError as e:
        if "status 0xa2" in str(e).lower():
            print("OK: erase refused before unlock (0xA2)")
        else:
            print(f"FAIL: unexpected error {e}"); ok = False

    # the resolved map is NOT identity: file 0x10000 (program) -> flash 0x90000.
    # the old driver used the file offset as the ECU address, so it addressed
    # flash 0x10000, which is in no programmable span (the real program is 0x90000).
    if file_to_flash(0x10000) == 0x90000 and file_to_flash(0x70000) == 0x70000:
        print("OK: file->flash map resolved (program +0x80000, cal 1:1)")
    else:
        print("FAIL: file->flash map wrong"); ok = False
    try:
        ecu._span_of(0x10000)   # what the old file-offset-as-address path would hit
        print("FAIL: old mapping (flash 0x10000) unexpectedly valid"); ok = False
    except AssertionError:
        print("OK: old file-offset-as-address path (flash 0x10000) is in no program span")

    print("\n" + ("ALL CHECKS PASSED" if ok else "CHECKS FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
