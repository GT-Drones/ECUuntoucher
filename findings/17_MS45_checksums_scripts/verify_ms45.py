#!/usr/bin/env python3
"""Reproduce the Siemens MS45.0 / MS45.1 checksums, over real reads. See findings/17.

Usage:  python verify_ms45.py FILE [FILE ...]
        python verify_ms45.py --program FLASH_FULL.bin MPC.bin   (program/boot/ROM-test sums)

Calibration sums (a 116 KiB partial, or the 0x40000 window of a 1 MiB full read):
  CRC-32/MPEG-2  poly 0x04C11DB7, init 0xFFFFFFFF, no reflection, xor-out 0,
                 over cal 0x200..0x1D000, stored big-endian at cal 0x100.
  MO3            64-bit additive sum of big-endian 32-bit words over cal 0x240..0x7C8,
                 seed 0x0123456789ABCDEF, stored (high,low as BE u32) at a per-family
                 offset; the switch byte 0x1D before it is 0xA5 when the ECU's own
                 check is off.
The RSA signature at cal 0x174..0x1B3 cannot be recomputed (BMW private key) and is
never a checksum.
"""
import struct, sys

# CRC-32/MPEG-2
_T = []
for _i in range(256):
    _c = _i << 24
    for _ in range(8):
        _c = ((_c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if _c & 0x80000000 else (_c << 1) & 0xFFFFFFFF
    _T.append(_c)


def crc32_mpeg2(d, c=0xFFFFFFFF):
    for b in d:
        c = ((c << 8) & 0xFFFFFFFF) ^ _T[(c >> 24) ^ b]
    return c


assert crc32_mpeg2(b"123456789") == 0x0376E6E7

# Where each software family stores its MO3 pair, and the switch byte 0x1D before it.
# Proven by temoprime-dev/torquex across 239 calibration reads; reproduced here.
MO3_OFFSET = {
    "4560BL00S": 0x587C, "4560BL30S": 0x589C, "4560BM00S": 0x5780,
    "4560BN00S": 0x57AC, "4560BO00S": 0x5820, "4570LL00S": 0x5A80,
    "4570LL30S": 0x5AA4, "4570LM00S": 0x5714, "4570LN00S": 0x5740,
    "4570LO00S": 0x57DC,
}
CAL = 0x1D000                 # calibration-region length
CRC_AT, CRC_RANGE = 0x100, (0x200, 0x1D000)
MO3_RANGE, MO3_SEED = (0x240, 0x7C8), 0x0123456789ABCDEF


def family(cal):
    head = cal[:0x60]
    for fam in MO3_OFFSET:
        if fam.encode() in head:
            return fam
    return None


def cal_window(d):
    if len(d) == CAL:
        return d
    if len(d) == 0x100000:
        return d[0x40000:0x40000 + CAL]
    return None


def mo3(cal):
    t = MO3_SEED
    for (w,) in struct.iter_unpack(">I", cal[MO3_RANGE[0]:MO3_RANGE[1]]):
        t = (t + w) & 0xFFFFFFFFFFFFFFFF
    return t


def check(path):
    d = open(path, "rb").read()
    cal = cal_window(d)
    if cal is None:
        print(f"{path}: {len(d)} bytes - not a 116 KiB partial or 1 MiB full read; skipped")
        return
    fam = family(cal)
    scope = "116K partial" if len(d) == CAL else "1 MiB full"
    stored_crc = struct.unpack_from(">I", cal, CRC_AT)[0]
    calc_crc = crc32_mpeg2(cal[CRC_RANGE[0]:CRC_RANGE[1]])
    pair = mo3(cal)
    pb = struct.pack(">Q", pair)
    off = MO3_OFFSET.get(fam)
    mo3_ok = off is not None and cal[off:off + 8] == pb
    sw = cal[off - 0x1D] if off else None
    print(f"{path}  ({scope}, family {fam or '?'})")
    print(f"  CRC-32  stored {stored_crc:08X}  calc {calc_crc:08X}  {'OK' if stored_crc == calc_crc else 'MISMATCH'}")
    if off is None:
        print(f"  MO3     pair {pair:016X}  (family unknown: storage offset not in the table)")
    else:
        print(f"  MO3     pair {pair:016X}  stored at 0x{off:X}  {'OK' if mo3_ok else 'MISMATCH'}"
              + (f"  [cal check SWITCHED OFF, 0x{off - 0x1D:X}=0xA5]" if sw == 0xA5 else ""))


# ---- program-region sums: need the external flash (1 MiB) and the MPC image (448 KiB) ----
def check_program(flash_path, mpc_path):
    flash = open(flash_path, "rb").read()
    mpc = open(mpc_path, "rb").read()
    if len(flash) != 0x100000 or len(mpc) != 0x70000:
        print("--program needs a 1 MiB external flash and a 448 KiB MPC image.")
        return
    EXT = 0xFFF00000
    c = crc32_mpeg2(flash[0x60608:0xFFF40], crc32_mpeg2(mpc[0:0x70000]))
    for at in (0x60000, 0x60340):
        s = struct.unpack_from(">I", flash, at)[0]
        print(f"  Program CRC   stored@{at:#x} {s:08X}  calc {c:08X}  {'OK' if s == c else 'MISMATCH'}")
    total = 0x0123456789ABCDEF
    for i in range(3):
        s, e = struct.unpack_from(">II", flash, 0x60608 + 8 * i)
        data = flash[s - EXT:e - EXT] if s >= EXT else mpc[s:e]
        for (w,) in struct.iter_unpack(">I", data):
            total = (total + w) & 0xFFFFFFFFFFFFFFFF
    st = struct.unpack_from(">Q", flash, 0x60600)[0]
    print(f"  ROM-test sum  stored {st:016X}  calc {total:016X}  {'OK' if st == total else 'MISMATCH'}")
    s, e = struct.unpack_from(">II", flash, 0x1F808)
    if s != 0xFFFFFFFF:
        init = struct.unpack_from(">I", flash, 0x1F9F0)[0]
        bc = crc32_mpeg2(flash[s - EXT:e - EXT + 1], init)
        bs = struct.unpack_from(">I", flash, 0x1F800)[0]
        print(f"  Boot CRC      stored {bs:08X}  calc {bc:08X}  {'OK' if bs == bc else 'MISMATCH'}  (range {s:#x}..{e:#x})")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--program":
        check_program(a[1], a[2])
    elif a:
        for p in a:
            check(p)
    else:
        sys.exit(__doc__)
