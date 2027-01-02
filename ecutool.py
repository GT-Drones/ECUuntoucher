#!/usr/bin/env python3
"""
ecutool.py - one toolchain for decoding, checking and talking to older BMW DMEs.

  python ecutool.py profiles
  python ecutool.py inspect FILE.bin             detect ECU/software, verify checksums
  python ecutool.py checksum FILE.bin --out FIXED.bin [--fix-all --yes]
  python ecutool.py swap FILE.bin --out SWAPPED.bin   swap every pair of bytes (some BMS46 reads)
  python ecutool.py diff a.bin b.bin
  python ecutool.py maps FILE.bin [--compare STOCK.bin]   the Basic maps of an MS42 or MS43, and which ones differ
  python ecutool.py dump MS42 --chip <flashrom chip> --out ms42_car1
  python ecutool.py ident  --port COM3           (or /dev/ttyUSB0)
  python ecutool.py live   --port COM3 [--all]
  python ecutool.py faults --port COM3 [--prg MS420DS0.prg]
  python ecutool.py hw-lookup --hwnr HWNR.DA2 1430844 7511570  DME hardware number -> BMW family (from your own file)
  python ecutool.py fault-text --prg MS420DS0.prg 1 2 7        look up fault location numbers offline
  python ecutool.py faults-clear --port COM3 --yes
  python ecutool.py readmem --port COM3 --addr 0x48000 --len 64   (experimental)
  python ecutool.py eeprom read  --port COM3 --chip 95160 --out eeprom_backup.bin
  python ecutool.py eeprom write --port COM3 --chip 95160 --in new.bin --yes   (bench; see warning)

Profiles: MS43, MS42, MS41, MS40, S54 (MSS54), MSS50, MSS52, M5.2 (Bosch M44), BMS43 and BMS46 (M43), M1.x, M3.x, MS45 (PowerPC).
Requires: pip install pyserial (K-line and eeprom commands); flashrom (dump only).
The `eeprom` command talks to the companion firmware in firmware/eeprom_programmer/.

What is verified and what is not is listed in README.md. In short: MS42 0110C6 and
MS43 430069 detection/checksums, and M5.2, MS40, MS41, BMS43, BMS46, M1.x and M3.x checksums, were checked against real files; the K-line
all-values, fault-clear and memory-read commands come from BMW's MS42/MS43 diagnostic job files and
have NOT been tested on a car. Fault reading was checked against a real MS43 (7519308) reply. This tool never writes to an ECU over its diagnostic port. The separate `eeprom` command
can write an external EEPROM chip through a bench programmer (backup + --yes + verify),
matching the page's EEPROM programmer.
"""
import argparse, gzip, hashlib, json, os, re, stat, struct, subprocess, sys
import xml.etree.ElementTree as ET


def data_dir():
    """Where the bundled data (xdf/, tunes/, patches/) lives: the PyInstaller bundle
    directory when frozen into an .exe, otherwise the folder holding this script."""
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


PROFILES = {
    "MS43": {"cars": "E46/E39 M54, Z3/Z4", "proto": "ds2", "addr": 0x12,
             "programmer": "ch341a_spi", "chip": None, "notes": "C167 MCU"},
    "MS42": {"cars": "E46 328i / E36 M52TU", "proto": "ds2", "addr": 0x12,
             "programmer": "ch341a_spi", "chip": None, "notes": "C167 MCU"},
    "MS41": {"cars": "E36 M50/M52 6-cyl", "proto": "ds2", "addr": 0x12,
             "programmer": "ch341a_spi", "chip": None, "notes": "C167 MCU"},
    "S54":  {"cars": "E46 M3, Z3/Z4 M, CSL (MSS54)", "proto": None, "addr": None,
             "programmer": "ch341a_spi", "chip": None,
             "notes": "MSS54 protocol not configured here; bench read/edit; checksums on 32/64 KB and full files"},
    "MSS50": {"cars": "E36 M3 3.2 Euro (S50B32)", "proto": None, "addr": None,
              "programmer": "ch341a_spi", "chip": None,
              "notes": "32 KB calibration files and 512 KB full reads; checksums confirmed on one 4.16 read"},
    "M5.2": {"cars": "Bosch M44 4-cyl (318is/ti, Z3 1.9)", "proto": None, "addr": None,
             "programmer": "ch341a_spi", "chip": None,
             "notes": "Bosch Motronic, not a C167; bench/chip"},
    "BMS43": {"cars": "M43 4-cyl (E36 316i/318i, Z3 1.8)", "proto": None, "addr": None,
              "programmer": "ch341a_spi", "chip": None,
              "notes": "Motorola 68k MCU, 128 KB image; DS2 not wired here"},
    "BMS46": {"cars": "M43 4-cyl (E46 316i/318i, late E36)", "proto": None, "addr": None,
              "programmer": "ch341a_spi", "chip": None,
              "notes": "MC68336 MCU, 256 KB flash; DS2 not wired here"},
    "M1.7": {"cars": "E30/E36 4-cyl M40/M42/M43 (Motronic 1.7)", "proto": None, "addr": None,
             "programmer": "ch341a_spi", "chip": None,
             "notes": "32 KB EPROM; confirm protocol and chip"},
    "M1.x": {"cars": "E28/E30/E32/E34 M20, M30 and M70 (Motronic 1.1, 1.2, 1.3, V12 1.7)", "proto": None, "addr": None,
             "programmer": "ch341a_spi", "chip": None,
             "notes": "32 KB EPROM (27C256); needs an EPROM programmer"},
    "M3.x": {"cars": "E34/E36 M50, M60 V8, E36 M3 (Motronic 3.1, 3.3, 3.3.1)", "proto": None, "addr": None,
             "programmer": "ch341a_spi", "chip": None,
             "notes": "32 or 64 KB EPROM; needs an EPROM programmer"},
    "MS40": {"cars": "E36 320i, E34 520i M50TU (Siemens MS40)", "proto": None, "addr": None,
             "programmer": "ch341a_spi", "chip": None,
             "notes": "64 KB EPROM; checksums only, no maps known"},
    "MS45": {"cars": "late M54 / early N52 (E46/E60/E83/E85)", "proto": None, "addr": None,
             "programmer": None, "chip": None,
             "notes": "PowerPC MPC5xx; KWP2000 OBD flash. Cal checksums only (findings/17)"},
}

WRITE_CHECKLIST = """BEFORE YOU WRITE THIS TO A DME:
 - Keep an untouched backup of the original (read twice, compare hashes).
 - Practise on a spare DME with the same hardware number first.
 - Stable 12 V supply, ignition on, engine off, laptop must not sleep. An interrupted write can leave the ECU unable to start or talk.
 - A 512 KB file read over OBD must only be written with OBD software.
 - Do not change the bootloader area or the ISN: it is one-time programmable, and a changed ISN can desync the EWS.
 - Confirm the software ID and hardware number match your ECU."""


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ---------------------------------------------------------------- file inspection
def ascii_at(d, a, n):
    return "".join(chr(b) for b in d[a:a + n] if 32 <= b < 127)


M52_FULL, M52_PARTIAL = 0x20000, 0x4000    # whole M5.2 chip, or just the 16 KB at 0x8000


# MS41 (C16x, 256 KB). A programmer read has address line A14 crossed, so every pair of
# 16 KB pages is swapped; a read through the ECU itself is in CPU order. XOR-ing a CPU
# address with `flip` gives the file offset in either. The 24 KB file is the calibration only.
MS41_FULL, MS41_CAL = 0x40000, 0x6000


def ms41_layout(d):
    """(calibration's CPU address in this file, flip), or None if this isn't an MS41 file."""
    for size, cal, flip in ((MS41_FULL, 0x10000, 0x4000), (MS41_FULL, 0x10000, 0), (MS41_CAL, 0, 0)):
        at = cal ^ flip
        if len(d) == size and d[at:at + 4] == b"\x4e\x00\xff\xff" and d[at + 14:at + 22].isdigit():
            return cal, flip
    return None


# Bosch Motronic M1.x (8051 family, 32 KB EPROM). The checksum and a label stand together at 0x1F00, on the
# V12 units at 0x1E00. The label holds the Bosch hardware, Bosch software and BMW numbers, each written
# backwards. The sum covers the ROM inside the processor, which is not in a read, so it needs that ROM's
# own sum: 0xB51F, or 0xDF85 on the oldest units.
M17_SIZE, M17_ROM_SUM, M11_ROM_SUM = 0x8000, 0xB51F, 0xDF85
M17_HW = ("0261200175", "0261200352", "0261200520", "0261200522", "0261200950", "0261200990", "0261203069", "0261203276",
          "0261203277", "0261203281", "0261203282", "0261203357", "0261203590", "0261203660")
M13_HW = ("0261200157", "0261200172", "0261200173", "0261200178", "0261200179", "0261200380", "0261200381")
M11_HW = ("0261200150", "0261200152", "0261200153", "0261200156", "0261200164")


def m17_ident(d):
    """Numbers and coding byte of an M1.x EPROM read, or None if this isn't one."""
    if len(d) not in (M17_SIZE, 0x10000):
        return None
    for at in (0x1F00, 0x1E00) if len(d) == M17_SIZE else (0xFF00,):     # 64 KB: only the 0261203660 is known
        hw, sw, bmw = (ascii_at(d, at + a, n)[::-1] for a, n in ((2, 10), (12, 10), (22, 7)))
        if re.fullmatch(r"0261\d{6}", hw) and re.fullmatch(r"1267\d{6}", sw):
            break
    else:
        return None
    if at == 0xFF00 and sum(d[:0x2000]) & 0xFFFF != M17_ROM_SUM:       # a 32 KB read stored twice or padded, not a full image
        return None
    coding = None               # 6-byte records, each byte stored three times; the last one written counts
    for a in range(at + 0x48, at + 0x90, 6):
        if d[a:a + 6] == b"\xff" * 6:
            break
        coding = d[a] & d[a + 1] | d[a] & d[a + 2] | d[a + 1] & d[a + 2]
    return {"hw": hw, "sw": sw, "bmw": bmw if re.fullmatch(r"\d{7}", bmw) else None, "coding": coding, "at": at,
            "type": "M1.7" if hw in M17_HW else "M1.3" if hw in M13_HW else "M1.2" if hw == "0261200156"
            else "M1.1" if hw in M11_HW else "M1.x"}


# Bosch Motronic M3.x (80C196). A 32 KB EPROM sits at CPU 0x8000, a 64 KB one at 0. Near its end the
# program holds five big-endian addresses: calibration start, two parts of it, the list of maps, and the
# calibration end. See findings/18.
M3_TYPES = {"0261200400": "M3.1", "0261200402": "M3.1", "0261200403": "M3.1", "0261200405": "M3.1", "0261200404": "M3.3",
            "0261203484": "M3.3", "0261200412": "M3.3", "0261203075": "M3.3", "0261200413": "M3.3.1", "0261203506": "M3.3.1"}
M3_TABLES = {0x8000: ((0x7DD6, 8), (0x7DF6, 8), (0x7E20, 8)), 0x10000: ((0xFE04, 8), (0xFE14, 8), (0xFDAE, 20), (0xFE20, 8))}


def m3_ident(d):
    """Numbers and calibration addresses (as file offsets) of an M3.x EPROM read, or None if this isn't one."""
    base = 0x8000 if len(d) == 0x8000 else 0
    be = lambda a: (d[a] << 8 | d[a + 1]) - base
    for at, end in M3_TABLES.get(len(d), ()):
        t = [be(at + a) for a in (0, 2, 4, 6, end)]
        if 0x4000 < t[0] < t[1] < t[2] < t[3] and t[2] + 0x202 < t[4] <= at and be(at + 6) < at:
            break
    else:
        return None
    tail = bytes(d[-0x280:])
    m = re.search(rb"(\d{6}1620)(\d{6}7621)(\d{7})?", tail)      # backwards, like M1.x
    hw, sw, bmw = (x.decode()[::-1] if x else None for x in m.groups()) if m else (None, None, None)
    alpina = re.search(rb"(\d{6}1620)(\d-\d{3})", tail)
    if alpina:                                                    # Alpina's own number, e.g. SW677-1
        hw, sw = alpina[1].decode()[::-1], "SW" + alpina[2].decode()[::-1]
    elif not m:
        m = re.search(rb"(0261\d{6})\D{0,4}(1267\d{6})\D{0,4}(\d{7})?", tail)
        if not m:
            return None
        hw, sw, bmw = (x.decode() if x else None for x in m.groups())
    return {"hw": hw, "sw": sw, "bmw": bmw, "table": t, "base": base, "type": M3_TYPES.get(hw, "M3.x"),
            "upper": len(d) == 0x10000 and at == 0xFE20}             # laid out like a 32 KB one; the lower half has no checksum of its own


# Early Bosch Motronic (4, 8 or 16 KB chips). No checksum: the 8 and 16 KB chips hold the whole program, and no
# routine in it adds up the chip. The last two bytes are a number that edits leave alone. See findings/18.
M10_LIST = {0x1000: (0x1E0, 0x1280), 0x2000: (0x11E0, 0x1280), 0x4000: (0x2210, 0x2300)}     # size -> list of maps, its first entry
M10_CHIPS = {"4K-008C": ("0261200059", "E28/E24/E23 M30"), "4K-006C": ("0261200061", "E28 535i M30B34"),
             "4K-008F": ("0261200073", "E30 325i M20B25"), "8K-00F6": ("0261200073", "E30 325i M20B25"),
             "8K-010F": ("0261200081", "E30 325i M20B25"), "16K-00C2": ("0261200071", "E30 M3 S14"),
             "4K-0092": ("0261200027", "E30 M20"), "8K-0092": ("0261200013", "E23 745i M106")}


def m10_ident(d):
    """Chip number and part of an early Motronic chip read, or None if this isn't one. list: does it hold a list of its maps?"""
    if len(d) not in M10_LIST:
        return None
    at, first = M10_LIST[len(d)]
    listed = d[at] << 8 | d[at + 1] == first
    if not listed and bytes(d[:12]) != bytes.fromhex("7100f820bef823aef8435ef8"):
        return None
    key = f"{len(d) // 1024}K-{d[-2]:02X}{d[-1]:02X}"
    hw, car = M10_CHIPS.get(key, (None, None))
    return {"key": key, "hw": hw, "car": car, "list": listed}


# Siemens MS40 (80C196, 64 KB). See findings/18.
def ms40_ident(d):
    """Texts of an MS40 EPROM read, or None if this isn't one."""
    if len(d) != 0x10000 or not re.fullmatch(rb"\d{6}", bytes(d[0xCDAC:0xCDB2])):
        return None
    m = re.search(rb"(MS40\d)\d{10}(\d{7})E", bytes(d[0xFD00:0xFF00]))
    return {"type": m[1].decode(), "bmw": m[2].decode(), "cal": d[0xCDAC:0xCDB2].decode()} if m else None


def one_copy(d):
    """The first half of an image that holds one 32 KB Motronic read twice, or the image itself."""
    half = d[:0x8000]
    return half if len(d) == 0x10000 and half == d[0x8000:] and (m17_ident(half) or m3_ident(half)) else d


# BMS46 (M43, MC68336, 256 KB). Addresses are ECU addresses. A 32 KB read holds the calibration
# only and starts at 0x8000 or 0x8010, depending on the tool that made it.
BMS46_FULL, BMS46_CAL = 0x40000, 0x8000
BMS43_FULL = 0x20000                          # E36 M43; a different ECU with the same checksum method


def bms46_layout(d):
    """(ECU address of the first byte, software ID, bytes swapped?), or None if this isn't a BMS46 file."""
    for start in {BMS46_FULL: (0,), BMS46_CAL: (0x8000, 0x8010)}.get(len(d), ()):
        ident = bytes(d[0x8010 - start:0x8020 - start])
        if re.fullmatch(rb"011197[0-9A-Z]{10}", ident) and d[0x8040 - start:0x8043 - start] == b"BMS":
            return start, ident.decode(), False
        if re.fullmatch(rb"101179[0-9A-Z]{10}", ident):
            return start, ident.decode(), True
    return None


def bms43_layout(d):
    """(software ID, bytes swapped?) of a 128 KB BMS43 file, or None."""
    ident = bytes(d[0x2000:0x2010]) if len(d) == BMS43_FULL else b""
    if re.fullmatch(rb"011183[0-9A-Z]{10}", ident):
        return ident.decode(), False
    if re.fullmatch(rb"101138[0-9A-Z]{10}", ident):
        return ident.decode(), True
    return None


# Siemens MSS50 (E36 M3 3.2), MSS52 (E39 M5), MSS54 / MSS54HP / CSL (S54). Two processors, each with its
# own flash. A partial holds both calibrations, slave first; a full read holds both chips, master first.
# The calibration ID stands three times at 0x3FB8 of the master's calibration. See findings/20.
MSS_TYPES = {b"211318": "MSS50", b"211321": "MSS52", b"211322": "MSS54", b"211323": "MSS54HP", b"211325": "MSS54HP"}


def mss_layout(d):
    """{type, id, version, full, hp, half, cal: {processor: file offset}} of an MSS5x file, or None."""
    n = len(d)
    if n not in (0x8000, 0x10000, 0x80000, 0x100000):
        return None
    full, hp, half = n >= 0x80000, n in (0x10000, 0x100000), n // 2
    for sector in (0x8000, 0x4000) if full else (0,):             # an MSS50 chip has its calibration at 0x4000
        cal = {"Slave": half + sector, "Master": sector} if full else {"Slave": 0, "Master": half}
        at = cal["Master"] + 0x3FB8
        ident = bytes(d[at:at + 16])
        kind = MSS_TYPES.get(ident[:6])
        if (not kind or not re.fullmatch(rb"2113\d{8}[0-9A-Z]{4}", ident) or bytes(d[at:at + 48]) != ident * 3
                or hp != (kind == "MSS54HP") or (full and (sector == 0x4000) != (kind == "MSS50"))):
            continue
        # an MSS50 also spells its version out, as "Version: 416" for 4.16
        spelt = re.match(rb"MSS50\r\nVersion: (\d)(\d\d)\r\n", bytes(d[at - 0x38:at])) if kind == "MSS50" else None
        return {"type": kind, "csl": ident[:6] == b"211325", "id": ident.decode(),
                "version": b".".join(spelt.groups()).decode() if spelt else ident[8:12].decode(),
                "full": full, "hp": hp, "half": half, "cal": cal}
    return None


# Siemens MS45.0 / MS45.1 (PowerPC MPC5xx). The calibration region is a 116 KiB
# (0x1D000) partial on its own, or the 0x40000 window of a 1 MiB full read.
# Two sums over that region (see findings/17):
#   CRC-32/MPEG-2  over cal 0x200..0x1CFFF, stored big-endian at cal 0x100.
#   MO3            64-bit sum of big-endian 32-bit words over cal 0x240..0x7C7,
#                  seed 0x0123456789ABCDEF, stored (high,low BE) at a per-family
#                  offset; byte 0x1D before it is 0xA5 when the ECU check is off.
# Program/boot/signature are out of scope here (findings/17 §"What is NOT recomputed").
MS45_CAL = 0x1D000
MS45_MO3_RANGE, MS45_MO3_SEED = (0x240, 0x7C8), 0x0123456789ABCDEF
MS45_MO3_OFFSET = {                           # from torquex's 239-read survey; reproduced here
    "4560BL00S": 0x587C, "4560BL30S": 0x589C, "4560BM00S": 0x5780,
    "4560BN00S": 0x57AC, "4560BO00S": 0x5820, "4570LL00S": 0x5A80,
    "4570LL30S": 0x5AA4, "4570LM00S": 0x5714, "4570LN00S": 0x5740,
    "4570LO00S": 0x57DC,
}

_MS45_CRC = []
for _i in range(256):
    _c = _i << 24
    for _ in range(8):
        _c = ((_c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if _c & 0x80000000 else (_c << 1) & 0xFFFFFFFF
    _MS45_CRC.append(_c)


def ms45_crc32(data, c=0xFFFFFFFF):
    for b in data:
        c = ((c << 8) & 0xFFFFFFFF) ^ _MS45_CRC[(c >> 24) ^ b]
    return c


def ms45_cal(d):
    """The 116 KiB calibration region (base, bytes), or None if this isn't MS45."""
    if len(d) == MS45_CAL:
        cal = bytes(d[:MS45_CAL])
    elif len(d) == 0x100000:
        cal = bytes(d[0x40000:0x40000 + MS45_CAL])
    else:
        return None
    return cal if ms45_family(cal) else None


def ms45_family(cal):
    head = bytes(cal[:0x60])
    for fam in MS45_MO3_OFFSET:
        if fam.encode() in head:
            return fam
    return None


def ms45_mo3(cal):
    t = MS45_MO3_SEED
    for (w,) in struct.iter_unpack(">I", cal[MS45_MO3_RANGE[0]:MS45_MO3_RANGE[1]]):
        t = (t + w) & 0xFFFFFFFFFFFFFFFF
    return t


def ms45_status(d):
    """(family, crc_stored, crc_calc, crc_ok, mo3_off, mo3_ok, switch_off) for an MS45 file."""
    cal = ms45_cal(d)
    fam = ms45_family(cal)
    crc_stored = struct.unpack_from(">I", cal, 0x100)[0]
    crc_calc = ms45_crc32(cal[0x200:0x1D000])
    off = MS45_MO3_OFFSET.get(fam)
    pair = struct.pack(">Q", ms45_mo3(cal))
    mo3_ok = off is not None and cal[off:off + 8] == pair
    switch_off = off is not None and cal[off - 0x1D] == 0xA5
    return fam, crc_stored, crc_calc, crc_stored == crc_calc, off, mo3_ok, switch_off


def detect_version(d):
    r = {"family": None, "ident": None, "cal_ver": None, "size": len(d)}
    mss = mss_layout(d)
    if mss:
        r.update(family="MSS5x", cal_ver=mss["id"], mss=mss)
        return r
    m17 = m17_ident(d)
    if m17:
        r.update(family="M1.7", cal_ver=m17["sw"], ident=m17["hw"], m17=m17)
        return r
    m3 = m3_ident(d)
    if m3:
        r.update(family="M3.x", cal_ver=m3["sw"], ident=m3["hw"], m3=m3)
        return r
    m10 = m10_ident(d)
    if m10:
        r.update(family="M1.0", cal_ver=m10["key"], ident=m10["hw"], m10=m10)
        return r
    ms40 = ms40_ident(d)
    if ms40:
        r.update(family="MS40", cal_ver=ms40["cal"], ident=ms40["bmw"], ms40=ms40)
        return r
    ms41 = ms41_layout(d)
    if ms41:
        cal, flip = ms41
        r.update(family="MS41", cal_ver=ascii_at(d, (cal ^ flip) + 14, 8),
                 ident=ascii_at(d, 0x2025 ^ flip, 7) if len(d) == MS41_FULL else None)
        return r
    bms46 = bms46_layout(d)
    if bms46:
        start, ident, swapped = bms46
        r.update(family="BMS46", cal_ver=ident, swapped=swapped,
                 ident=ascii_at(d, 0x3FCD4, 7) if start == 0 and not swapped else None)
        return r
    bms43 = bms43_layout(d)
    if bms43:
        ident, swapped = bms43
        r.update(family="BMS43", cal_ver=ident, swapped=swapped,
                 ident=None if swapped else ascii_at(d, 0x1A024, 7), bosch=None if swapped else ascii_at(d, 0x4974, 10))
        return r
    if ms45_cal(d) is not None:
        cal = ms45_cal(d)
        fam = ms45_family(cal)
        r.update(family="MS45", cal_ver=fam, ms45=True)
        return r
    if len(d) in (M52_FULL, M52_PARTIAL):
        m = re.search(rb"M5\.2/\d+/\d+", d)      # DAMOS tag, e.g. .../M5.2/11/166/DAMOS40/...
        if m:
            bosch = re.search(rb"0261\d{6}", d)
            r.update(family="M5.2", cal_ver=m[0].decode(), ident=bosch[0].decode() if bosch else None)
        return r
    if len(d) != 0x80000:
        return r
    ident = ascii_at(d, 0x3F80, 64)
    if ident[:4] != "5WK9":
        return r
    r["ident"] = ident
    fam = ascii_at(d, 0x3F94, 4)
    if fam in ("MS42", "MS43"):
        r["family"] = fam
        r["cal_ver"] = ascii_at(d, {"MS42": 0x48000, "MS43": 0x70000}[fam] + 8, 6)
    return r


KNOWN_VERSIONS = {"MS42": ["0110C6"], "MS43": ["430069", "43X001"]}


def _crc_table():
    t = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
        t.append(c)
    return t


CRC_TAB = _crc_table()
# CRC-16 (poly 0x8005, reflected, no final XOR). Each block has a table entry in the file:
# [crc LE16][count LE16][start LE32, end LE32] x count.  Worked out from stock files.
CS_BLOCKS = [
    {"name": "Boot", "at": 0x3C24, "init": 0x2D2D, "ranges": [(0x0, 0x3C23)],
     "note": "confirmed on MS42 and 18 MS43 stock files"},
    {"name": "Calibration", "at": 0x4FEE0, "init": 0x3643, "ranges": [(0x48000, 0x4F843)],
     "note": "confirmed on 16 different stock calibrations"},
    {"name": "Program", "at": 0x50306, "init": 0x3030,
     "ranges": [(0x500A4, 0x50305), (0x50342, 0x52EFD), (0x60000, 0x60C43), (0x70000, 0x7EC65),
                (0x11000, 0x1FFFD), (0x20000, 0x2FFFD), (0x30000, 0x3FFFF)],
     "note": "one data point only (program code is identical in every stock file)"},
]
# MS43 (software 430069 and relatives): three CRC16 blocks, each carrying its
# own range table in the file. Program ranges are stored as ECU addresses and
# map into the 512 KB image with & 0x7FFFF; boot and calibration ranges are
# already direct file offsets (mask is a no-op). The three start values were
# pinned empirically against 13 stock 430069 bins and verified to reproduce the
# stored CRC of every block on all 13. The calibration start value is the last
# two characters of the software ID, so it changes with the version: "69" for
# 430069, "01" (0x3130) for 43X001, checked on all 5 MS43X001 release bins.
CS_MS43 = [
    {"name": "Boot", "at": 0x3C24, "init": 0x2D2D, "file_ranges": True, "mask": 0x7FFFF,
     "note": "start 0x2D2D, verified on 13 stock 430069 bins"},
    {"name": "Program", "at": 0x6FDE0, "init": 0x3030, "file_ranges": True, "mask": 0x7FFFF,
     "note": "start 0x3030, ranges read from file, verified on 13 stock bins"},
    {"name": "Calibration", "at": 0x73FE0, "init": 0x3936, "init_from_id": 0x7000C, "file_ranges": True, "mask": 0x7FFFF,
     "note": "start value from the software ID, ranges read from file, verified on 13 stock and 5 MS43X001 bins"},
]
# Two 32-bit addition checksums over the system-monitoring (_mon) parameters.
# They sum a scattered, pointer-referenced parameter set (not a contiguous
# range), so this tool preserves them and never fabricates a value.
CS_MS43_ADD = [("Program _mon addition", 0x6FDAE), ("Calibration _mon addition", 0x72FFC)]
CS_BOOT_MS43 = CS_MS43[0]


# Bosch M5.2 (M44). Decoded from the ECU's own check routine (0x2D78 onwards in the
# USA Z3 full read) and confirmed on every clean M5.2 read in dumps/. See findings/11.
# CRC-16/CCITT: poly 0x1021, not reflected, start 0, no final XOR.
#   Program      LE16 at 0x4000. Covers the start/length pairs in the header at 0x4006,
#                then banks 3, 0, 1, 2 of the 0xC000 window (file 0xC000, 0x10000, ...).
#   Calibration  BE16 in the last two bytes of the calibration. Covers 0x8002 up to
#                there; the end address is in the descriptor.
#   Data 2       LE16 straight after the data that follows the calibration. The ECU's
#                program holds its start, length and store address as constants, so
#                they are read from that code; a 16 KB read has no code, so there
#                they come from where the data ends.
#   Descriptor   byte sum of 24 bytes, BE16. It guards the record holding that end
#                address, so it is checked but never rewritten.
M52_BANKS = (0xC000, 0x10000, 0x14000, 0x18000)


def _crc_ccitt_table():
    t = []
    for i in range(256):
        c = i << 8
        for _ in range(8):
            c = (c << 1) ^ 0x1021 if c & 0x8000 else c << 1
        t.append(c & 0xFFFF)
    return t


CRC_CCITT = _crc_ccitt_table()


def cs_m52_blocks(d):
    full = len(d) == M52_FULL
    base = 0 if full else -0x8000             # ECU address + base = file offset
    le = lambda a: struct.unpack_from("<H", d, a)[0]
    be = lambda a: struct.unpack_from(">H", d, a)[0]
    out = []
    if full:
        pairs = [(le(a), le(a + 2)) for a in (0x4006, 0x400C, 0x4010, 0x4014, 0x4018)]
        # end marker 5A A5 sits in the bank named at 0x4003
        bank, mark = M52_BANKS[(d[0x4003] + 1) & 3], le(0x4004)
        ok = (pairs[0][0] == 0x4002 and 0 < pairs[0][1] <= 0x3FFE
              and all(a >= 0xC000 and a + n <= 0x10000 for a, n in pairs[1:])
              and 0xC000 <= mark < 0xFFFF and le(bank + mark - 0xC000) == 0xA55A)
        ranges = [(pairs[0][0], pairs[0][0] + pairs[0][1] - 1)]
        ranges += [(b + a - 0xC000, b + a - 0xC000 + n - 1) for b, (a, n) in zip(M52_BANKS, pairs[1:])]
        out.append({"name": "Program", "at": 0x4000, "m52": True, "layout_ok": ok,
                    "ranges": [(a, b) for a, b in ranges if b >= a],
                    "note": "confirmed on 2 full reads with different program code"})
    # The ECU scans down from 0xBC52 in 16-byte steps for the first blank record;
    # the record above it is the current one.
    last = 0xBC71
    for a in range(0xBC52, 0xBB32, -16):
        if d[a + base:a + base + 16] == b"\xff" * 16:
            last = a + 31
            break
    desc, end = last - 15, be(last + 5 + base)
    marked = le(0xBFFA + base) == 0x5AA5
    descriptor = {"name": "Descriptor", "at": desc + 24 + base, "m52": True, "be": True, "sum": True,
                  "read_only": True, "layout_ok": marked, "ranges": [(desc + base, desc + 23 + base)],
                  "note": "byte sum over the record that says where the calibration ends"}
    desc_ok = marked and cs_compute(d, descriptor) == be(descriptor["at"])
    cal_ok = desc_ok and (not full or le(0x400A) == 0x8002) and 0x8004 < end <= 0xBC42
    start2, store2 = end + (end & 1), 0xBC42
    while store2 > start2 and d[store2 - 1 + base] == 0xFF:
        store2 -= 1
    store2 += (store2 & 1) - 2
    ok2 = cal_ok and store2 > start2
    if ok2 and full:
        # LD E4,#start / LD E6,#length / CLR E8 / LCALL crc / CMP E8,store
        hits = re.findall(rb"\xa1(..)\xe4\xa1(..)\xe6\x01\xe8\xef..\x8b\x01(..)\xe8", d[0xC000:0x1C000], re.S)
        ok2 = hits == [tuple(struct.pack("<H", x) for x in (start2, store2 - start2, store2))]
    out.insert(0, {"name": "Data 2", "at": store2 + base, "m52": True, "cal": True, "layout_ok": ok2,
                   "ranges": [(start2 + base, store2 - 1 + base)],
                   "note": "second data block; confirmed on 3 different calibrations"})
    out.insert(0, {"name": "Calibration", "at": end - 2 + base, "m52": True, "be": True,
                   "layout_ok": cal_ok,
                   "ranges": [(0x8002 + base, end - 3 + base)],
                   "note": "confirmed on 3 different calibrations"})
    out.append(descriptor)
    return out


# Siemens MS41. CRC-16 as on MS42/MS43, stored little-endian. Addresses here are CPU
# addresses. Reproduced on real files from five calibrations; see findings/12.
#   Boot         0x0000-0x1C13, start 0x4711, stored at 0x1C80.
#   Program      0x2100, 0x4000 and 0x20000 up to three end addresses the program holds as
#                a table at 0x22EC. Start value: two ID digits at 0x2066. Stored at 0x2050.
#   Calibration  15 or 16 sections. The first word of a section is the offset of its
#                checksum, and the next section follows that. Start value: two ID digits at +0x0E.
#   Index        list of those sections at +0x5DFE, built and checked like a section.
def cs_ms41_blocks(d):
    cal, flip = ms41_layout(d)
    full = len(d) == MS41_FULL
    le = lambda a: struct.unpack_from("<H", d, a ^ flip)[0]
    be = lambda a: struct.unpack_from(">H", d, a ^ flip)[0]

    def spans(a, end):                        # CPU range [a, end) as file ranges, page by page
        out = []
        while a < end:
            b = min(end, (a | 0x3FFF) + 1)
            out.append((a ^ flip, (b - 1) ^ flip))
            a = b
        return out

    # ---- calibration ----
    init, starts, stores, at = be(cal + 14), [], [], 0
    while len(starts) < 32 and at < 0x5DFE and le(cal + at) != 0xFFFF:
        nxt = le(cal + at)
        if nxt <= at or nxt > 0x5DFC or nxt & 1:
            break
        starts.append(at)
        stores.append(nxt)
        at = nxt + 2
    idx = le(cal + 0x5DFE)
    ok = bool(starts) and le(cal + at) == 0xFFFF and 0x5E00 < idx <= 0x5EFE and not idx & 1
    # the index lists every section start + 2, then where the last one ends
    ok = ok and {le(cal + a) for a in range(0x5E00, idx, 2)} == {a + 2 for a in starts} | {at}
    ignored = bool(d[(cal + 7) ^ flip] & 0x10)
    cal_blk = lambda name, a, b: {"name": name, "at": (cal + b) ^ flip, "init": init, "cal": True, "layout_ok": ok,
                                  "ranges": spans(cal + a, cal + b), "ignored": ignored, "note": "calibration section"}
    if not ok:
        out = [dict(cal_blk("Calibration", 0, 2), ranges=[])]
    else:
        out = [cal_blk(f"Calibration {i + 1}", a, b) for i, (a, b) in enumerate(zip(starts, stores))]
        out.append(cal_blk("Calibration index", 0x5DFE, idx))
    if not full:
        return out

    # ---- boot and program ----
    # table of JMPS records at 0x22EC: FA 03 <end>, FA 00 F0 22, FA 00 <end> x 3
    t = bytes(d[(0x22EC ^ flip):(0x22EC ^ flip) + 20])
    end3, end2, end1, boot_end = (struct.unpack_from("<H", t, i)[0] for i in (2, 10, 14, 18))
    table = (t[0:2] == b"\xfa\x03" and t[4:8] == b"\xfa\x00\xf0\x22" and t[8:10] == t[12:14] == t[16:18] == b"\xfa\x00"
             and boot_end == 0x1C14 and 0x2100 < end1 <= 0x4000 < end2 <= 0x8000 and end3 > 0)
    out.append({"name": "Boot", "at": 0x1C80 ^ flip, "init": 0x4711, "ranges": spans(0, 0x1C14), "layout_ok": table,
                "note": "confirmed on 3 full reads, all with the same boot code"})
    out.append({"name": "Program", "at": 0x2050 ^ flip, "init": be(0x2066), "layout_ok": table,
                "ranges": spans(0x2100, end1) + spans(0x4000, end2) + spans(0x20000, 0x30000 + end3) if table else [],
                "ignored": d[0x205C ^ flip] == 0xFF, "note": "confirmed on 2 full reads with different program code"})
    return out


# Bosch M1.x: one 16-bit byte sum over the ECU's code space 0x0000-0x9EFF (V12: 0x9DFF), stored
# big-endian straight after it, at EPROM 0x1F00 (V12: 0x1E00). CPU 0x0000-0x1FFF is ROM inside the
# processor, not in an EPROM read; its bytes add up to 0xB51F, or 0xDF85 on the M1.1 and M1.2 units.
# CPU 0x8000 is EPROM 0x0000. The 0261203660 has a 64 KB EPROM image at CPU 0x0000 that includes a copy
# of that ROM; its sum covers 0x0000-0xFEFF and stands at 0xFF00. See findings/14 and 18. A part number that isn't listed only counts if
# its sum already fits.
def cs_m17_blocks(d):
    m = m17_ident(d)
    if m["at"] == 0xFF00:
        b = {"name": "EPROM", "at": 0xFF00, "m52": True, "be": True, "sum": True, "cal": True, "init": 0, "ranges": [(0x0000, 0xFEFF)],
             "note": "one byte sum over the whole EPROM"}
        b["layout_ok"] = m["type"] == "M1.7" or cs_compute(d, b) == cs_stored(d, b)
        return [b]
    b = {"name": "EPROM", "at": m["at"], "m52": True, "be": True, "sum": True, "cal": True, "init": M17_ROM_SUM,
         "ranges": [(0x0000, m["at"] - 1), (0x2000, 0x7FFF)], "note": "one byte sum over program and maps"}
    if m["hw"] in M11_HW or m["type"] == "M1.x" and cs_compute(d, b) != cs_stored(d, b):
        b["init"] = M11_ROM_SUM
    b["layout_ok"] = m["type"] != "M1.x" or cs_compute(d, b) == cs_stored(d, b)
    return [b]


# Bosch M3.x: plain 16-bit byte sums, found in the ECU's own code and on every clean read; see findings/18.
#   Calibration  from its start up to its end - 2, stored there big-endian.
#   Program      32 KB: 0 up to the calibration, stored little-endian at 0x7FFC.
#                64 KB: 0x4000 up to the calibration at 0xFFFC, and 0x2080-0x3FFF at 0xFFFA.
# Hardware 0261203484 stores its program sums big-endian. A part number that isn't listed only counts if its
# program sums already fit.
def cs_m3_blocks(d):
    m = m3_ident(d)
    start, end, be = m["table"][0], m["table"][4], m["hw"] == "0261203484"
    blk = lambda name, at, a, b, **k: {"name": name, "at": at, "m52": True, "sum": True, "init": 0, "layout_ok": True,
                                       "ranges": [(a, b)], "note": "byte sum", **k}
    prog = ([blk("Program", 0x7FFC, 0, start - 1)] if len(d) == 0x8000 else [blk("Program", 0xFFFC, 0x8000, start - 1)] if m["upper"] else
            [blk("Program", 0xFFFC, 0x4000, start - 1, be=be), blk("Program 2", 0xFFFA, 0x2080, 0x3FFF, be=be)])
    out = [blk("Calibration", end - 2, start, end - 3, be=True, cal=True)] + prog
    if m["type"] == "M3.x" and any(cs_compute(d, b) != cs_stored(d, b) for b in prog):
        for b in out:
            b["layout_ok"] = False
    return out


# Siemens MS40: plain 16-bit byte sums, stored little-endian. All six known reads match; see findings/18.
#   Program      0x1C00 up to the address held at 0xFCCA, stored there.
#   Calibration  14 sections. The first word of each is the address of its checksum, which follows it.
#   Index        list of those sections at 0xFC8E, built the same way.
def cs_ms40_blocks(d):
    le = lambda a: struct.unpack_from("<H", d, a)[0]
    blk = lambda name, a, b, ok, **k: {"name": name, "at": b if ok else 0, "m52": True, "sum": True, "init": 0, "layout_ok": ok,
                                       "ranges": [(a, b - 1)] if ok else [], "note": "byte sum", **k}
    idx, end = le(0xFC8E), le(0xFCCA)
    starts = sorted(le(a) - 2 for a in range(0xFC90, idx, 2))[:-1] if 0xFC94 <= idx <= 0xFCC8 and not idx & 1 else []
    ok = bool(starts) and starts[0] >= 0xC000 and all(a + 2 < le(a) < b for a, b in zip(starts, starts[1:] + [0xFC8E]))
    out = [blk(f"Calibration {i + 1}", a, le(a), True, cal=True) for i, a in enumerate(starts)] if ok else []
    out.append(blk("Calibration index", 0xFC8E, idx, ok, cal=True))
    out.append(blk("Program", 0x1C00, end, 0x8000 < end < (starts[0] if ok else 0)))
    return out


# BMS46. CRC-16 as on MS4x, start 0, stored big-endian. Reproduced on real reads; see findings/15.
#   Boot         0x0000 up to the address held at 0x3F42, stored there.
#   Program      ranges and end pointers from the table at 0x14200 (group 1), one running CRC.
#   Calibration  0x8040 up to the address held at 0xFFF6, stored there.
def cs_bms46_blocks(d):
    start, _, swapped = bms46_layout(d)
    if swapped:
        return []
    be = lambda a: struct.unpack_from(">I", d, a - start)[0]
    end = be(0xFFF6)
    ok = 0x8040 < end <= 0xFFFA and be(0xFFFC) == 0x0055FFAA
    out = [{"name": "Calibration", "at": end - start, "init": 0, "be": True, "cal": True, "layout_ok": ok,
            "ranges": [(0x8040 - start, end - 1 - start)] if ok else [], "note": "confirmed on 10 different calibrations"}]
    if start:
        return out
    ranges, store, ok, a = [], 0, True, 0x14200
    while a < 0x14250 and d[a] != 0xFF:
        if d[a + 1] == 1:                     # group 1 is the program
            first, last, ptr = be(a + 4), be(a + 8), be(a + 12)
            to = be(ptr) if ptr < 0x3FFFC else 0
            if first < 0x10000 or to <= first or to > 0x3FFFE:
                ok = False
                break
            ranges.append((first, min(to - 1, last)))
            store = to
        a += 16
    ok = ok and bool(ranges) and d[a] == 0xFF
    out.append({"name": "Program", "at": store, "init": 0, "be": True, "layout_ok": ok, "ranges": ranges if ok else [],
                "note": "confirmed on 2 different programs"})
    boot = be(0x3F42)
    if be(0) != 0xFFFFFFFF:                   # many tools can't read the boot area and leave it blank
        out.append({"name": "Boot", "at": boot, "init": 0, "be": True, "layout_ok": 0x400 < boot < 0x3FFE,
                    "ranges": [(0, boot - 1)], "note": "confirmed on full reads, all with the same boot code"})
    return out


# BMS43. The same CRC-16. Every range and end pointer comes from the table at 0xB850, which the ECU
# uses too: [id, block, mask] [start] [highest end] [pointer to the end address], 16 bytes each.
# Blocks: 0 boot, 1 program, 3 calibration. Matches all three known reads; see findings/16.
def cs_bms43_blocks(d):
    if bms43_layout(d)[1]:
        return []
    be = lambda a: struct.unpack_from(">I", d, a)[0]
    found, ok, a = {}, True, 0xB850
    while a < 0xB890 and d[a] != 0xFF:
        first, last, ptr = be(a + 4), be(a + 8), be(a + 12)
        to = be(ptr) if ptr < 0x1FFFC else 0
        if to <= first or to > 0x1FFFE or to - 1 > last:
            ok = False
            break
        b = found.setdefault(d[a + 1], {"ranges": []})
        b["ranges"].append((first, to - 1))
        b["at"] = to
        a += 16
    ok = ok and d[a] == 0xFF and {0, 1, 3} <= found.keys()
    return [{"name": name, "at": found[n]["at"] if ok else 0, "init": 0, "be": True, "cal": n == 3, "layout_ok": ok,
             "ranges": found[n]["ranges"] if ok else [], "note": "confirmed on two different ECUs"}
            for name, n in (("Calibration", 3), ("Program", 1), ("Boot", 0))]


# MSS5x. CRC-16 (0x8005 reflected, start 0), big-endian, one set per processor; see findings/20.
#   Calibration  at 0x3FFC. Covers the sector's upper 16 KB first, then 0x0000-0x3FFB. MSS52 and MSS54
#                calibrations are 16 KB, so their upper half is erased; a partial leaves it out, and
#                16 KB of 0xFF leaves the CRC in the same state as the one byte 0xF0.
#                MSS50: only 0x0000-0x3FFB. Its calibration sector is 16 KB and has no upper half.
#   Program      from 0x10000 up to the word that the pointer at 0x10224 (master) or 0x10288 (slave) names.
#   Boot         up to 0x3FFE (master) or 0x3FE2 (slave). Reported, never rewritten.
#   MSS50        program from 0x20000, pointers at 0x202A4 and 0x20288; boot up to 0x3EFE and 0x279E.
MSS50_NOTE = "confirmed on one MSS50 full read, version 4.16"


def cs_mss_blocks(d):
    m = mss_layout(d)
    out = []
    for cpu, at in m["cal"].items():
        ranges = [(at + 0x4000, at + 0x7FFF)] if m["type"] != "MSS50" and (m["hp"] or m["full"]) else []
        out.append({"name": f"{cpu} calibration", "at": at + 0x3FFC, "be": True, "cal": True, "layout_ok": True,
                    "init": 0 if ranges or m["type"] == "MSS50" else CRC_TAB[0xF0], "ranges": ranges + [(at, at + 0x3FFB)],
                    "note": MSS50_NOTE if m["type"] == "MSS50"
                    else "confirmed on 84 stock 32 and 64 KB files"})
    if not m["full"]:
        return out
    be = lambda a: struct.unpack_from(">I", d, a)[0]
    if m["type"] == "MSS50":
        for cpu, base, line, ptr, bptr, boot in (("Slave", m["half"], 0x2736, 0x20288, 0x279A, 0x279E),
                                                 ("Master", 0, 0x3E6E, 0x202A4, 0x3EE0, 0x3EFE)):
            end = be(base + ptr)
            ok = (be(base + line) == 0x20000 and be(base + line + 4) == m["half"] and 0x20400 < end < m["half"] - 1 and end % 2 == 0
                  and all(x == 0xFF for x in d[base + end + 2:base + m["half"]]))       # nothing follows the checksum
            out.append({"name": f"{cpu} program", "at": base + end if ok else 0, "init": 0, "be": True, "layout_ok": ok,
                        "ranges": [(base + 0x20000, base + end - 1)] if ok else [], "note": MSS50_NOTE})
            out.append({"name": f"{cpu} boot", "at": base + boot, "init": 0, "be": True, "report_only": True,
                        "layout_ok": be(base + bptr) == boot,
                        "ranges": [(base, base + boot - 1)], "note": MSS50_NOTE})
        return out
    for cpu, base, ptr, boot in (("Slave", m["half"], 0x10288, 0x3FE2), ("Master", 0, 0x10224, 0x3FFE)):
        entry = base + (0x3E1C if m["hp"] else 0x3DB2)            # the program's line in the boot sector's own table
        first, last, where, end = be(entry + 4), be(entry + 8), be(entry + 12), be(base + ptr)
        ok = first == 0x10000 and where == ptr and 0x10400 < end < min(last, m["half"] - 1) and end % 2 == 0
        out.append({"name": f"{cpu} program", "at": base + end if ok else 0, "init": 0, "be": True, "layout_ok": ok,
                    "ranges": [(base + first, base + end - 1)] if ok else [], "note": "confirmed on 13 full reads"})
        out.append({"name": f"{cpu} boot", "at": base + boot, "init": 0, "be": True, "report_only": True, "layout_ok": True,
                    "ranges": [(base, base + boot - 1)], "note": "confirmed on 13 full reads"})
    return out


def mss_cvn(d):
    """The calibration verification number the car reports over OBD (mode 9), as hex."""
    m = mss_layout(d)
    crc = {cpu: struct.unpack_from(">H", d, at + 0x3FFC)[0] for cpu, at in m["cal"].items()}
    raw = (crc["Master"] >> 8, crc["Slave"] & 0xFF, crc["Slave"] >> 8, crc["Master"] & 0xFF)
    return bytes(a ^ b for a, b in zip(raw, b"5452")).hex().upper()


def mss50_unproven(d):
    """True for an MSS50 file of another version than 4.16 in which neither calibration checksum fits the rule."""
    m = mss_layout(d)
    return bool(m) and m["type"] == "MSS50" and m["version"] != "4.16" and not any(x[3] for x in cs_status(d) if x[0].get("cal"))


MSS50_REFUSAL = ("Neither calibration checksum in this file fits the MSS50 rule, and that rule is proven on version 4.16 only. "
                 "This file doesn't say it is 4.16, so it can't be told whether the file was edited or the rule is wrong, "
                 "and nothing was corrected. Start from an unedited read.")


def cs_blocks_for(d):
    f = detect_version(d)["family"]
    if f == "MSS5x":
        return cs_mss_blocks(d)
    if f == "M1.7":
        return cs_m17_blocks(d)
    if f == "M3.x":
        return cs_m3_blocks(d)
    if f == "MS40":
        return cs_ms40_blocks(d)
    if f == "BMS43":
        return cs_bms43_blocks(d)
    if f == "BMS46":
        return cs_bms46_blocks(d)
    if f in ("MS41", "M5.2"):
        return cs_ms41_blocks(d) if f == "MS41" else cs_m52_blocks(d)
    return CS_BLOCKS if f == "MS42" else CS_MS43 if f == "MS43" else []


def cs_stored(d, blk):
    return struct.unpack_from(">H" if blk.get("be") else "<H", d, blk["at"])[0]


def cs_put(d, blk, value):
    struct.pack_into(">H" if blk.get("be") else "<H", d, blk["at"], value)


def cs_entry(d, at):
    stored, cnt = struct.unpack_from("<HH", d, at)
    ranges = [struct.unpack_from("<II", d, at + 4 + 8 * i) for i in range(min(cnt, 16))]
    return stored, ranges


def cs_ranges(d, blk):
    if not blk.get("file_ranges"):
        return [tuple(r) for r in blk["ranges"]]
    m = blk.get("mask", 0x7FFFF)
    return [(a & m, b & m) for a, b in cs_entry(d, blk["at"])[1]]


def cs_layout_ok(d, blk):
    if "layout_ok" in blk:
        return blk["layout_ok"]
    if blk.get("file_ranges"):
        r = cs_ranges(d, blk)
        return 1 <= len(r) <= 16 and all(a <= b and b < len(d) for a, b in r)
    _, ranges = cs_entry(d, blk["at"])
    return [tuple(r) for r in ranges] == [tuple(r) for r in blk["ranges"]]


def cs_init(d, blk):
    at = blk.get("init_from_id")
    if at and all(0x30 <= x <= 0x39 for x in d[at:at + 2]):
        return d[at] | d[at + 1] << 8
    return blk["init"]


def cs_compute(d, blk):
    if blk.get("m52"):
        c = blk.get("init", 0)
        for a, b in blk["ranges"]:
            for x in d[a:b + 1]:
                c = c + x if blk.get("sum") else (c << 8 & 0xFFFF) ^ CRC_CCITT[c >> 8 ^ x]
        return c & 0xFFFF
    c = cs_init(d, blk)
    for a, b in cs_ranges(d, blk):
        for i in range(a, b + 1):
            c = (c >> 8) ^ CRC_TAB[(c ^ d[i]) & 0xFF]
    return c & 0xFFFF


def cs_add_stored(d, at):
    return struct.unpack_from("<I", d, at)[0]


def cs_status(d):
    out = []
    for blk in cs_blocks_for(d):
        if not cs_layout_ok(d, blk):
            out.append((blk, None, None, False))
            continue
        stored, calc = cs_stored(d, blk), cs_compute(d, blk)
        out.append((blk, stored, calc, stored == calc))
    return out


def print_cs_status(d):
    status = cs_status(d)
    if detect_version(d)["family"] in ("MS40", "MS41"):  # up to 17 calibration checksums: list only the wrong ones
        cal = [x for x in status if x[0].get("cal")]
        if cal[0][1] is not None:
            good = sum(x[3] for x in cal)
            print(f"  {'Calibration':12} {good} of {len(cal)} checksums correct  {'OK' if good == len(cal) else 'MISMATCH'}")
            status = [x for x in status if not (x[0].get("cal") and x[3])]
        for name, off in {("calibration" if b.get("cal") else "program", b.get("ignored")) for b, *_ in cs_status(d)}:
            if off:
                print(f"  Note: the ECU's own {name} check is switched off in this file.")
    for blk, stored, calc, ok in status:
        if stored is None:
            print(f"  {blk['name']:12} block table differs from the known layout; not checked")
        else:
            print(f"  {blk['name']:12} stored 0x{stored:04X} calculated 0x{calc:04X}  {'OK' if ok else 'MISMATCH'}  ({blk['note']})")


def cmd_inspect(a):
    d = open(a.file, "rb").read()
    print(f"{a.file}: {len(d)} bytes  SHA-256 {hashlib.sha256(d).hexdigest()}")
    v = detect_version(d)
    if v["family"] == "M5.2":
        print(f"Bosch Motronic M5.2 (BMW M44)  Bosch no. {v['ident'] or 'not found'}  DAMOS tag {v['cal_ver']}")
        print_cs_status(d)
        if len(d) == M52_PARTIAL:
            print("  16 KB calibration-only read: the program checksum is not in this file.")
        return
    if v["family"] == "M1.7":
        m = v["m17"]
        print(f"Bosch Motronic {m['type']}  Bosch no. {m['hw']}  software {m['sw']}" + (f"  BMW no. {m['bmw']}" if m["bmw"] else ""))
        print_cs_status(d)
        return
    if v["family"] == "M3.x":
        m = v["m3"]
        print(f"Bosch Motronic {m['type']}  Bosch no. {m['hw']}  software {m['sw']}" + (f"  BMW no. {m['bmw']}" if m["bmw"] else ""))
        print_cs_status(d)
        return
    if v["family"] == "M1.0":
        m = v["m10"]
        print("Early Bosch Motronic  " + (f"Bosch no. {m['hw']}  {m['car']}" if m["hw"] else "part number not known to this tool") + f"  chip number {m['key'][-4:]}")
        print("  This chip holds no checksum, so there is nothing to verify or correct after an edit.")
        return
    if v["family"] == "MS40":
        m = v["ms40"]
        print(f"Siemens {m['type']} (BMW M50TU)  calibration {m['cal']}  BMW no. {m['bmw']}")
        print_cs_status(d)
        return
    if v["family"] == "MS41":
        print(f"Siemens MS41 (BMW M52)  calibration ID {v['cal_ver']}" + (f"  BMW no. {v['ident']}" if v["ident"] else ""))
        print_cs_status(d)
        if len(d) == MS41_CAL:
            print("  24 KB calibration-only read: the boot and program checksums are not in this file.")
        return
    if v["family"] == "MSS5x":
        m = v["mss"]
        car = {"MSS50": "E36 M3 3.2, S50B32", "MSS52": "E39 M5 / Z8, S62"}.get(m["type"], "E46 M3 CSL, S54" if m["csl"] else "S54")
        size = f"{len(d) // 1024} KB " + ("full read" if m["full"] else "calibration file")
        print(f"Siemens {m['type']} ({car})  calibration {m['id']}  software {m['version']}  ({size})")
        print_cs_status(d)
        if m["type"] == "MSS50":
            if mss50_unproven(d):
                print("  " + MSS50_REFUSAL)
        else:
            print(f"  Calibration verification number (CVN) the car reports with this file: {mss_cvn(d)}")
        if not m["full"]:
            print("  Calibration only: the boot and program checksums are not in this file.")
        return
    if v["family"] == "MS45":
        fam, cs, cc, cok, off, mok, swoff = ms45_status(d)
        scope = "116 KB calibration read" if len(d) == MS45_CAL else "1 MB full read"
        print(f"Siemens MS45 (BMW M54/N52, PowerPC)  software family {fam}  ({scope})")
        print(f"  Calibration CRC-32  stored 0x{cs:08X} calculated 0x{cc:08X}  {'OK' if cok else 'MISMATCH'}")
        if off is None:
            print("  MO3 code sum: software family not in the storage-offset table; not checked.")
        else:
            print(f"  MO3 code sum        stored at 0x{off:X}  {'OK' if mok else 'MISMATCH'}"
                  + ("   [the ECU's own calibration check is switched OFF in this file]" if swoff else ""))
        print("  Only the calibration CRC-32 and MO3 are checked here. The RSA signature (0x174) and the")
        print("  program/boot checksums are not: see findings/17. Any map edit invalidates the signature,")
        print("  so a corrected file only suits flash paths that do not verify it.")
        return
    if v["family"] in ("BMS43", "BMS46"):
        print(f"{v['family']} (BMW M43)  software {v['cal_ver']}" + (f"  BMW no. {v['ident']}" if v["ident"] else "")
              + (f"  Bosch no. {v['bosch']}" if v.get("bosch") else ""))
        if v["swapped"]:
            print("  Every pair of bytes is swapped in this file. Use `swap` and work on that copy; if your tool")
            print("  reads files this way round, swap the finished file back before writing it.")
            return
        print_cs_status(d)
        if len(d) == BMS46_CAL:
            print(f"  32 KB calibration-only read starting at 0x{bms46_layout(d)[0]:X}: the program checksum is not in this file.")
        return
    if one_copy(d) is not d:
        print("Bosch Motronic EPROM image: this 64 KB file holds the same 32 KB read twice. Cut it in half and use the first 32 KB.")
        return
    if not v["ident"]:
        print("No MS42/MS43 ident string at 0x3F80, so this is not a recognised 512 KB MS42 or MS43 dump.")
        print("(Older-DME and other files: use the web page's map viewer; this tool has no checksum rules for them.)")
        return
    print("Ident:", v["ident"])
    print(f"Family {v['family']}, calibration software {v['cal_ver']}")
    known = v["family"] and v["cal_ver"] in KNOWN_VERSIONS.get(v["family"], [])
    print("Version has been checked against real dumps." if known else
          "WARNING: this software version has not been checked. Layouts and checksum tables may differ.")
    print_cs_status(d)
    if v["family"] == "MS43":
        print("  MS43: boot, program and calibration CRC16 start values are pinned from 13 stock and 5 MS43X001 bins.")
        for name, at in CS_MS43_ADD:
            print(f"  {name:28} stored 0x{cs_add_stored(d, at):08X}  (32-bit addition over _mon params; preserved, not recomputed)")


def cmd_swap(a):
    d = open(a.file, "rb").read()
    if len(d) % 2:
        sys.exit("Odd number of bytes; they can't be swapped in pairs.")
    if os.path.exists(a.out):
        sys.exit(f"{a.out} already exists; choose another name.")
    out = bytearray(len(d))
    out[0::2], out[1::2] = d[1::2], d[0::2]
    open(a.out, "wb").write(out)
    print(f"Wrote {a.out}. Write a file back only in the byte order your tool reads.")


def ms45_checksum(a, d):
    """Correct the two MS45 calibration sums (MO3 first, then CRC-32), in place."""
    fam, cs, cc, cok, off, mok, swoff = ms45_status(bytes(d))
    if off is None:
        sys.exit(f"MS45 software family {fam or '(unknown)'} is not in the checksum table, so this "
                 "file can't be corrected. Only the ten known families are supported; see findings/17.")
    base = 0 if len(d) == MS45_CAL else 0x40000
    # 1) MO3 pair, at the family offset (inside the CRC range, so do it first)
    pair = struct.pack(">Q", ms45_mo3(bytes(d[base:base + MS45_CAL])))
    mo3_was = bytes(d[base + off:base + off + 8])
    d[base + off:base + off + 8] = pair
    # 2) CRC-32 over the (now updated) 0x200..0x1CFFF, stored big-endian at 0x100
    crc = ms45_crc32(bytes(d[base + 0x200:base + 0x1D000]))
    crc_was = struct.unpack_from(">I", d, base + 0x100)[0]
    struct.pack_into(">I", d, base + 0x100, crc)
    changed = []
    if mo3_was != pair:
        changed.append(f"MO3 code sum @ 0x{off:X}")
    if crc_was != crc:
        changed.append(f"calibration CRC-32 0x{crc_was:08X} -> 0x{crc:08X}")
    if not changed:
        print("Both MS45 calibration checksums are already correct; nothing to fix.")
        return
    # re-check
    _, _, cc2, cok2, _, mok2, _ = ms45_status(bytes(d))
    if not (cok2 and mok2):
        sys.exit("Re-check failed after correction; nothing was saved.")
    if swoff:
        print(f"Note: the ECU's own calibration check is switched off in this file (byte 0x{off - 0x1D:X} = 0xA5).")
    print("Corrected: " + "; ".join(changed))
    print("The RSA signature at calibration 0x174 is NOT recomputed (needs BMW's private key) and is now "
          "stale. This file only suits flash paths that do not verify the signature. "
          "Program/boot checksums live outside the calibration and are untouched. See findings/17.")
    if os.path.abspath(a.out) == os.path.abspath(a.file):
        sys.exit("--out must differ from the input; originals are never overwritten.")
    open(a.out, "wb").write(bytes(d))
    print(f"Saved {a.out}  SHA-256 {hashlib.sha256(bytes(d)).hexdigest()}")
    print(WRITE_CHECKLIST)


def cmd_checksum(a):
    d = bytearray(open(a.file, "rb").read())
    v = detect_version(bytes(d))
    if v["family"] == "MS45":
        return ms45_checksum(a, d)
    if v["family"] == "M1.0":
        sys.exit("This early Motronic chip holds no checksum, so there is nothing to correct.")
    if not cs_blocks_for(bytes(d)):
        sys.exit("Checksum correction is only available for MS42 and MS43 (512 KB), MS41 (256 KB or 24 KB), "
                 "M5.2 (128 KB or 16 KB), BMS43 (128 KB), BMS46 (256 KB or 32 KB), both with bytes not swapped, "
                 "MS40 (64 KB), M1.x (32 KB), M3.x (32 or 64 KB), MSS52 and MSS54 (32, 64, 512 KB or 1 MB) "
                 "and MSS50 (32 or 512 KB) files.")
    if mss50_unproven(bytes(d)):
        sys.exit(MSS50_REFUSAL)
    for blk, _, _, ok in cs_status(bytes(d)):
        if blk.get("read_only") and not ok:
            sys.exit(f"Refusing: the {blk['name']} checksum is wrong, so the address saying where the "
                     "calibration ends can't be trusted. Re-read the ECU instead of correcting this file.")
    before = {b["name"]: ok for b, _, _, ok in cs_status(bytes(d))}
    names = ["Calibration"] + (["Boot", "Program", "Program 2", "Slave program", "Master program"] if a.fix_all else [])
    if a.fix_all and not a.yes:
        prog_note = ("" if v["family"] in ("MS43", "MS41") else
                     "The program method rests on one stock reference, and ")
        if v["family"] in ("M5.2", "BMS43", "BMS46", "M3.x", "MS40", "MSS5x"):
            sys.exit("--fix-all rewrites the program checksum too. If you did not change program code "
                     "yourself, a wrong value points to a bad read. Re-run with --yes to go ahead.")
        sys.exit("--fix-all rewrites the boot and program checksums too. " + prog_note +
                 "a changed boot area needs boot-mode flashing. Re-run with --yes if you understand that.")
    changed = []
    for blk in cs_blocks_for(bytes(d)):
        if blk["name"] not in names and not blk.get("cal"):
            continue
        if not cs_layout_ok(bytes(d), blk):
            print(f"{blk['name']}: block table differs from the known layout; NOT touched.")
            continue
        was, calc = cs_stored(d, blk), cs_compute(bytes(d), blk)
        if was != calc:
            cs_put(d, blk, calc)
            changed.append(blk["name"])
            print(f"{blk['name']}: 0x{was:04X} -> 0x{calc:04X}")
    if not changed:
        print("Nothing to fix.")
        for blk, _, _, ok in cs_status(bytes(d)):
            if not ok:
                print(f"{blk['name']} is still wrong or unreadable; see `inspect`.")
        return
    for blk, stored, calc, ok in cs_status(bytes(d)):
        if before.get(blk["name"]) and not ok:
            sys.exit(f"Refusing to save: the result would fail {blk['name']}, which passed before.")
    if v["family"] == "MSS5x" and v["mss"]["type"] != "MSS50":
        print(f"The car will report calibration verification number {mss_cvn(d)} with this file. "
              "The boot sector and its checksum are never changed here.")
    if v["family"] == "MS43":
        print("The two 32-bit _mon addition checksums (program 0x6FDAE, calibration 0x72FFC) are "
              "preserved as stored and were NOT recomputed. If you edited any monitoring (_mon) "
              "parameter, correct those with a bench-verified tool before flashing.")
    if os.path.abspath(a.out) == os.path.abspath(a.file):
        sys.exit("--out must differ from the input; originals are never overwritten.")
    open(a.out, "wb").write(bytes(d))
    print(f"Saved {a.out}  SHA-256 {hashlib.sha256(bytes(d)).hexdigest()}")
    print(WRITE_CHECKLIST)


# ---------------------------------------------------------------- binary patches
# A "patchset" is a JSON file listing named patches. Each patch is version-locked
# (matched against the bin's ident/cal string) and carries a list of byte edits,
# each with an EXPECTED ORIGINAL and a NEW value. A patch is applied only if the
# firmware matches AND every expected-original matches the bytes in the file -
# that is the guard against corrupting the wrong build.
#
# This tool ships the EWS/checksum patches as TEMPLATES (offset/bytes blank,
# verified=false). It will not fabricate offsets, and it refuses to apply a patch
# whose payload is blank or whose verified flag is false (override is explicit and
# intended only for bytes you derived and bench-tested on your own dump).  After
# patching it recomputes the boot and program CRC16 (never bypassed); calibration
# checks are only ever disabled in-image by an explicit "bypass" patch, never
# silently recomputed. The 32-bit _mon addition checksums cannot be recomputed by
# this tool, so a patch that touches that region must be acknowledged.
PATCH_FORMAT = "bmw-dme-patchset/1"


def _parse_hexbytes(s):
    if s is None:
        return None
    h = "".join(ch for ch in str(s) if ch in "0123456789abcdefABCDEF")
    if len(h) % 2:
        raise ValueError("hex byte string has an odd number of nibbles")
    return bytes.fromhex(h)


def _parse_off(v):
    if v is None or v == "":
        return None
    return v if isinstance(v, int) else int(str(v), 0)


def load_patchset(path):
    with open(path) as fh:
        ps = json.load(fh)
    if ps.get("format") != PATCH_FORMAT:
        raise ValueError(f"{path}: not a {PATCH_FORMAT} file")
    for p in ps.get("patches", []):
        for e in p.get("edits", []):
            e["_off"] = _parse_off(e.get("offset"))
            e["_orig"] = _parse_hexbytes(e.get("original"))
            e["_new"] = _parse_hexbytes(e.get("patched"))
    return ps


def patch_complete(p):
    """True only if every edit has an offset and equal-length, non-empty bytes."""
    if not p.get("edits"):
        return False
    for e in p["edits"]:
        if e["_off"] is None or not e["_orig"] or not e["_new"]:
            return False
        if len(e["_orig"]) != len(e["_new"]):
            return False
    return True


def patch_applies_to(d, p):
    v = detect_version(d)
    a = p.get("applies_to", {})
    if a.get("family") and a["family"] != v["family"]:
        return False, f"firmware family is {v['family']}, patch wants {a['family']}"
    if a.get("cal_ver") and a["cal_ver"] != v["cal_ver"]:
        return False, f"calibration is {v['cal_ver']}, patch wants {a['cal_ver']}"
    return True, "ok"


def patch_check_originals(d, p):
    """Return list of (edit, actual_bytes) where the file does not match expected."""
    bad = []
    for e in p["edits"]:
        cur = bytes(d[e["_off"]:e["_off"] + len(e["_orig"])])
        if cur != e["_orig"]:
            bad.append((e, cur))
    return bad


def apply_patchset(d, patchset, select, force_unverified=False, ack_mon=False):
    """Return (new_bytes, report_lines). Raises ValueError on any safety stop."""
    buf = bytearray(d)
    chosen = [p for p in patchset.get("patches", []) if p.get("id") in select]
    missing = set(select) - {p.get("id") for p in chosen}
    if missing:
        raise ValueError(f"unknown patch id(s): {', '.join(sorted(missing))}")
    if not chosen:
        raise ValueError("no patches selected")

    bypass, edited_sections, mon_touch = set(), set(), False
    # ---- pre-flight: nothing is written until every selected patch passes ----
    for p in chosen:
        ok, why = patch_applies_to(bytes(buf), p)
        if not ok:
            raise ValueError(f"[{p['id']}] wrong firmware: {why} - aborting (no bytes written)")
        if not patch_complete(p):
            raise ValueError(f"[{p['id']}] payload is a TEMPLATE (offset/bytes not filled in). "
                             "Populate 'original' and 'patched' with values you verified on your "
                             "own dump before this patch can be applied.")
        if not p.get("verified") and not force_unverified:
            raise ValueError(f"[{p['id']}] verified=false. Refusing to apply an unverified patch. "
                             "Use --force-unverified only for bytes you derived and bench-tested "
                             "yourself; a wrong patch bricks the DME.")
        bad = patch_check_originals(bytes(buf), p)
        if bad:
            e, cur = bad[0]
            raise ValueError(f"[{p['id']}] expected-original mismatch at 0x{e['_off']:X}: file has "
                             f"{cur.hex()}, patch expects {e['_orig'].hex()}. Wrong version/build - "
                             "aborting so the image is not corrupted.")
        if p.get("touches_mon"):
            mon_touch = True
        bypass |= {x.lower() for x in p.get("bypass_checksums", [])}
        for e in p["edits"]:
            edited_sections.add(str(e.get("section", "")).lower())

    if mon_touch and not ack_mon:
        raise ValueError("a selected patch edits the program _mon region. The 32-bit _mon addition "
                         "checksum cannot be recomputed by this tool and the DME may fault on it. "
                         "Re-run with --i-understand-mon to proceed anyway.")

    report = []
    # ---- apply (all edits already verified above) ----
    for p in chosen:
        for e in p["edits"]:
            buf[e["_off"]:e["_off"] + len(e["_new"])] = e["_new"]
            report.append(f"[{p['id']}] wrote {len(e['_new'])} byte(s) at 0x{e['_off']:X} "
                          f"({e.get('section', '?')})")

    # ---- checksum correction ----
    # boot + program are ALWAYS recomputed (never bypassed). calibration is
    # recomputed only if a cal edit happened and no patch bypassed it.
    # M5.2 and MS41 have more than one calibration checksum, marked "cal".
    want = {"boot", "program"}
    if "calibration" in edited_sections and "calibration" not in bypass:
        want |= {"calibration", "data 2"}
        want |= {b["name"].lower() for b in cs_blocks_for(bytes(buf)) if b.get("cal")}
    blocks = {b["name"].lower(): b for b in cs_blocks_for(bytes(buf))}
    for name in dict.fromkeys(["boot", "program", "calibration", "data 2", *blocks]):
        if name in bypass:
            report.append(f"checksum[{name}] BYPASSED by patch (check disabled in-image; not recomputed)")
            continue
        if name not in want:
            continue
        blk = blocks.get(name)
        if not blk:
            continue
        if not cs_layout_ok(bytes(buf), blk):
            raise ValueError(f"checksum[{name}] block table is not in the known layout; refusing to "
                             "guess. Image left unwritten.")
        was = cs_stored(buf, blk)
        calc = cs_compute(bytes(buf), blk)
        cs_put(buf, blk, calc)
        report.append(f"checksum[{name}] 0x{was:04X} -> 0x{calc:04X}"
                      + ("  (unchanged)" if was == calc else ""))
    if mon_touch:
        report.append("NOTE: program _mon 32-bit addition (0x6FDAE) was NOT recomputed - correct it "
                      "with a bench-verified tool or the DME may still fault.")
    return bytes(buf), report


def cmd_patch_list(a):
    d = open(a.file, "rb").read()
    ps = load_patchset(a.patches)
    v = detect_version(d)
    print(f"{a.file}: family {v['family']} calibration {v['cal_ver']}")
    print(f"patchset: {a.patches} ({len(ps.get('patches', []))} patches)\n")
    for p in ps.get("patches", []):
        ok, why = patch_applies_to(d, p)
        comp = patch_complete(p)
        tags = ["applies" if ok else f"N/A ({why})",
                "verified" if p.get("verified") else "UNVERIFIED",
                "payload-set" if comp else "TEMPLATE (no bytes yet)"]
        if ok and comp:
            bad = patch_check_originals(d, p)
            tags.append("originals-OK" if not bad else f"ORIGINAL-MISMATCH @0x{bad[0][0]['_off']:X}")
        print(f"  [{p['id']}] {p['name']}")
        print(f"      {p.get('description', '')}")
        print(f"      {', '.join(tags)}")
        if p.get("touches_mon"):
            print("      touches the program _mon region (needs --i-understand-mon)")
    print("\nNothing here is applied. Use `patch-apply --select <id,...> --out patched.bin`.")


def cmd_patch_apply(a):
    d = open(a.file, "rb").read()
    if os.path.abspath(a.out) == os.path.abspath(a.file):
        sys.exit("--out must differ from the input; originals are never overwritten.")
    ps = load_patchset(a.patches)
    select = [s.strip() for s in a.select.split(",") if s.strip()]
    try:
        new, report = apply_patchset(d, ps, select, a.force_unverified, a.i_understand_mon)
    except ValueError as ex:
        sys.exit("ABORT: " + str(ex))
    open(a.out, "wb").write(new)
    print(f"Input  {a.file}  SHA-256 {hashlib.sha256(d).hexdigest()}  (unchanged - keep as backup)")
    for line in report:
        print("  " + line)
    print("Resulting checksums:")
    for blk, stored, calc, ok in cs_status(new):
        state = "OK" if ok else ("BYPASSED/edited" if blk["name"].lower() in
                                 {x.lower() for pid in select for p in ps["patches"]
                                  if p.get("id") == pid for x in p.get("bypass_checksums", [])}
                                 else "MISMATCH")
        print(f"  {blk['name']:12} stored 0x{stored:04X} calc 0x{calc:04X}  {state}")
    print(f"Saved  {a.out}  SHA-256 {hashlib.sha256(new).hexdigest()}")
    print(WRITE_CHECKLIST)


def cmd_virginize(a):
    print("VIRGINIZE / clear immobiliser (EWS) data - BOOTMODE-ONLY, not a normal flash.")
    print("This writes the bootloader/EEPROM area. It CANNOT be done over ordinary flashing and")
    print("is deliberately NOT performed by this tool as a live action.")
    print("To do it you need: the boot pin grounded (bootmode), a full verified backup first,")
    print("and a recovery plan if the write fails. It is kept separate from `patch-apply` on")
    print("purpose - patching the running firmware and rewriting the bootloader are different and")
    print("carry different brick risks.")
    sys.exit(2)


# ---------------------------------------------------------------- chip dump / diff
def cmd_profiles(_):
    for k, p in PROFILES.items():
        print(f"{k:5} {p['cars']:32} proto={p['proto']} chip={p['chip']}")


def cmd_dump(a):
    p = PROFILES[a.profile]
    chip = a.chip or p["chip"]
    if not chip:
        sys.exit("No chip set. Pass --chip (see `flashrom -L`).")
    hashes = []
    for i in range(3):
        path = f"{a.out}_read{i}.bin"
        subprocess.run(["flashrom", "-p", p["programmer"], "-c", chip, "-r", path], check=True)
        hashes.append(sha(path))
        print(i, hashes[-1])
    if len(set(hashes)) != 1:
        sys.exit("MISMATCH: check wiring, voltage, MCU interference.")
    golden = f"{a.out}_BACKUP.bin"
    os.replace(f"{a.out}_read0.bin", golden)
    os.chmod(golden, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    print(f"OK: 3 identical reads. Backup: {golden} (read-only). Edit copies only.")


def cmd_diff(a):
    x, y = open(a.a, "rb").read(), open(a.b, "rb").read()
    if len(x) != len(y):
        print(f"Size differs: {len(x)} vs {len(y)}")
    start, n = None, min(len(x), len(y))
    for i in range(n + 1):
        d = i < n and x[i] != y[i]
        if d and start is None:
            start = i
        elif not d and start is not None:
            print(f"0x{start:06X}-0x{i-1:06X} ({i-start} bytes)")
            start = None


# ---------------------------------------------------------------- Basic maps (MS42 and MS43)
# The same maps as the page's Basic group (BASIC in index.html). tools/check_basic_maps.js compares the two.
BASIC_MS4X = [
    ("Air and pedal", r"ip_tps_sp_pvs(_tco_\d)?__pvs__n|id_(pvs|maf)_fl__n|id_pvs_fl_(ivvt__n|vim__n_vim)|ip_fac_tq_req_driv"),
    ("Fuel", r"ip_ti_tco_\d_pl_ivvt(_\d)?__n__maf|ip_ti_fl__n|ip_af_target_\w+__maf__n|ip_lamb_(bas_\d|fl__n)|ip_mff_cor_\d"
             r"|c_fac_mff_ti_stnd_\d|c_ti_as|(c_)?t_ti_as_\d|c_inj_flow|ip_ti_add_dly(__vb)?|id_maf_tab__v_maf_1__v_maf_2"),
    ("Spark", r"ip_iga_(ron_?9[18]|tco_\d|e85)_pl(_ivvt)?__n__maf|ip_iga_bas_ron_\d+__n__maf"),
    ("Boost", r"ip_bc_(fixed_pwm__n|pwm_pilot__map_req__n|map_req_(ron98|e85)__gear__n|map_req_fac__pvs_av)"),
    ("VANOS", r"ip_cam_sp_tco_[12]_(in|ex)_pl__n__maf_iv(vt)?"),
    ("Cooling", r"id_tco_sp_ect(_acin)?__n__maf_sub|c_tco_sp_toil_min"),
    ("Idle, rev and speed limits", r"ip_n_sp_is__tco|id_n_max(_max)?_[am]t__gear|c_vs_max_[am]t_1|c_n_max_vs_diag"),
    ("Monitors and knock learning", r"c_conf_cat|c_mis_max_nr_off_iv|c_mis_nr_off_iv_igcfb|c_tco_min_aj|ip_fac_ron_(dec|inc)__n"
                                    r"|c_fac_ron_ad_(cold|hot)|id_maf_min_knk_ad_2__n"),
]


def ms4x_definition(cal_ver):
    """The built-in map definition for an MS42 or MS43 software number: (index entry, XML root)."""
    folder = os.path.join(data_dir(), "xdf")
    try:
        with open(os.path.join(folder, "index.json"), encoding="utf-8") as f:
            entry = next((e for e in json.load(f) if e.get("ms4x") == cal_ver), None)
        if entry is None:
            sys.exit(f"No built-in map definition for software {cal_ver or 'unknown'}.")
        with gzip.open(os.path.join(folder, entry["file"])) as f:
            return entry, ET.fromstring(f.read())
    except OSError as e:
        sys.exit(f"Can't read the map definitions: {e}. Keep the xdf folder beside ecutool.py.")


def basic_maps(root):
    """Yields (group, title, description, address, bytes per cell, cells, signed, MSB first, equation) in the page's groups."""
    items = sorted((e for e in root if e.tag in ("XDFTABLE", "XDFCONSTANT")),
                   key=lambda e: (e.tag == "XDFCONSTANT", (e.findtext("title") or "").lower()))
    for group, names in BASIC_MS4X:
        for e in items:
            title = (e.findtext("title") or "").strip()
            if not re.fullmatch(names, re.sub(r" \(Lambda\)$", "", title)):
                continue
            z = e if e.tag == "XDFCONSTANT" else next(a for a in e.findall("XDFAXIS") if a.get("id") == "z")
            emb, flags = z.find("EMBEDDEDDATA"), int(z.find("EMBEDDEDDATA").get("mmedtypeflags") or "0", 0)
            cells = 1
            if e.tag == "XDFTABLE":
                for count, axis in (("mmedrowcount", "y"), ("mmedcolcount", "x")):
                    n = int(emb.get(count) or "0", 0)
                    if not n:
                        n = next((int(a.findtext("indexcount") or "1", 0) for a in e.findall("XDFAXIS") if a.get("id") == axis), 1)
                    cells *= n
            math = z.find("MATH")
            yield (group, title, " ".join((e.findtext("description") or "").split()), int(emb.get("mmedaddress"), 0),
                   int(emb.get("mmedelementsizebits") or "8", 0) // 8, cells, bool(flags & 1), not flags & 2,
                   math.get("equation") if math is not None else "X")


def map_value(d, at, size, signed, msb, equation):
    """One cell in real units, or its raw number if the equation is more than plain arithmetic."""
    raw = int.from_bytes(d[at:at + size], "big" if msb else "little", signed=signed)
    if re.fullmatch(r"(?:\d+\.?\d*|\.\d+|[-+*/()\sXx])+", equation or ""):
        try:
            return f"{eval(equation.upper().replace('X', f'({raw})'), {'__builtins__': {}}):g}"
        except (SyntaxError, TypeError, ZeroDivisionError):
            pass
    return f"raw {raw}"


def cmd_maps(a):
    files = []
    for path in [a.file] + ([a.compare] if a.compare else []):
        with open(path, "rb") as f:
            d = f.read()
        v = detect_version(d)
        if v["family"] not in ("MS42", "MS43"):
            sys.exit(f"{path}: `maps` needs a 512 KB MS42 or MS43 read. For other files use the web page.")
        files.append((d, v["cal_ver"]))
    d, ver = files[0]
    other = files[1][0] if a.compare else None
    if a.compare and files[1][1] != ver:
        sys.exit(f"The files have different software ({ver} and {files[1][1]}), so their maps are at different addresses.")
    entry, root = ms4x_definition(ver)
    print(f"{a.file}: software {ver}, definition {entry['name']}" + (f", compared with {a.compare}" if a.compare else ""))
    group, total, changed = None, 0, 0
    for g, title, desc, at, size, cells, signed, msb, eq in basic_maps(root):
        if g != group:
            group = g
            print(f"\n{g}")
        at += entry["base512"]
        total += 1
        note = f"{cells} cells" if cells > 1 else map_value(d, at, size, signed, msb, eq)
        if other is not None:
            n = sum(d[i:i + size] != other[i:i + size] for i in range(at, at + cells * size, size))
            changed += n > 0
            if not n:
                note += ", same"
            elif cells > 1:
                note = f"CHANGED {n} of {cells} cells"
            else:
                note = f"CHANGED {map_value(other, at, size, signed, msb, eq)} -> {note}"
        print(f"  0x{at:05X}  {title:32} {note}" + (f"  | {desc[:90]}" if desc else ""))
    print(f"\n{total} Basic maps" + (f", {changed} differ. Maps outside this list can differ too: use `diff` or the page." if other is not None else "."))


# ---------------------------------------------------------------- performance presets
# Applies a bundled preset (tunes/*.json, made by tools/build_*_preset.js) to a bin file offline and fixes
# the calibration checksum, then writes a new file. This never talks to an ECU. Map cells are resolved from
# the same built-in XDF definitions and the same addressing rules as the web page (see buildModel/cellAddr/xl
# in index.html): the output is byte-for-byte identical to the page's "Apply preset".
PRESET_DIR = os.path.join(data_dir(), "tunes")
PRESET_INDEX = {"MS43": "ms43_m54b30_performance.json", "M5.2": "m52_40008106_performance.json"}


def _xdf_item(root, title):
    for el in root:
        if el.tag in ("XDFTABLE", "XDFCONSTANT", "XDFFLAG") and (el.findtext("title") or "").strip() == title:
            return el
    return None


def _z_emb(el):
    if el.tag == "XDFTABLE":
        z = next((a for a in el.findall("XDFAXIS") if a.get("id") == "z"), None)
        return z.find("EMBEDDEDDATA") if z is not None else None
    return el.find("EMBEDDEDDATA")


def _default_lsb(root):
    df = root.find("XDFHEADER/DEFAULTS")
    return (df.get("lsbfirst") != "0") if df is not None else True


def _seg_remap(a, seg, seg_on):
    if seg_on and seg:
        for frm, ln, to in seg:
            if frm <= a < frm + ln:
                return a - frm + to
    return a


def _read_raw(d, off, bits, signed, lsb):
    n = bits // 8
    if off < 0 or off + n > len(d):
        return None
    v = sum(d[off + (i if lsb else n - 1 - i)] << (8 * i) for i in range(n))
    if signed and v >= (1 << (bits - 1)):
        v -= (1 << bits)
    return v


def _write_raw(d, off, bits, signed, lsb, raw):
    n = bits // 8
    v = raw + (1 << bits) if raw < 0 else raw
    for i in range(n):
        d[off + (i if lsb else n - 1 - i)] = (v >> (8 * i)) & 0xFF


def _resolve_map(root, base, seg, seg_on, deflsb, m):
    """Cell offsets for preset map m, in the page's row-major i-order, or (None, reason)."""
    el = _xdf_item(root, m["title"])
    if el is None:
        return None, f"the definition has no map called {m['title']}"
    emb = _z_emb(el)
    if emb is None or emb.get("mmedaddress") is None:
        return None, f"{m['title']} has no stored address in the definition"
    flags = int(emb.get("mmedtypeflags") or "0", 0)
    bits = int(emb.get("mmedelementsizebits") or "8", 0)
    if bits != m["bits"]:
        return None, f"{m['title']} is {bits}-bit in the definition but the preset expects {m['bits']}-bit"
    addr = _seg_remap(int(emb.get("mmedaddress"), 0) + base, seg, seg_on)
    signed, lsb = bool(flags & 1), (True if (flags & 2) else deflsb)
    col_major = emb.get("popbycol") == "1"
    rows, cols, els = m["rows"], m["cols"], bits // 8
    cells = []
    for i in range(rows * cols):
        r, c = divmod(i, cols)
        j = (c * rows + r) if col_major else (r * cols + c)
        cells.append((addr + j * els, bits, signed, lsb))
    return cells, None


def _preset_defs(d, v):
    """Candidate (entry, root, base, seg, seg_on, deflsb) definitions for this file's family."""
    folder = os.path.join(data_dir(), "xdf")
    try:
        with open(os.path.join(folder, "index.json"), encoding="utf-8") as f:
            idx = json.load(f)
    except OSError as e:
        sys.exit(f"Can't read the map definitions: {e}. Keep the xdf folder beside ecutool.py.")

    def root_of(entry):
        with gzip.open(os.path.join(folder, entry["file"])) as fh:
            return ET.fromstring(fh.read())

    fam = v["family"]
    if fam == "MS43":
        ent = next((e for e in idx if e.get("ms4x") == v["cal_ver"]), None)
        if ent is None:
            return []
        root = root_of(ent)
        return [(ent, root, ent.get("base512", 0) if len(d) == 0x80000 else 0, None, False, _default_lsb(root))]
    if fam == "M5.2":
        out = []
        for e in idx:
            full = e.get("full")
            if not full or e.get("mss") or e.get("binSize") != 16384 or "M5.2" not in e.get("file", ""):
                continue
            root = root_of(e)
            out.append((e, root, 0, full["seg"], len(d) == full["size"], _default_lsb(root)))
        return out
    return []


def cmd_preset(a):
    d = bytearray(open(a.file, "rb").read())
    v = detect_version(bytes(d))
    fam = v["family"]
    if fam not in PRESET_INDEX:
        sys.exit(f"There is no built-in performance preset for {fam or 'this file'}. "
                 f"Presets exist for {', '.join(PRESET_INDEX)}.")
    if fam == "MS43" and len(d) != 0x80000:
        sys.exit("The MS43 preset needs a full 512 KB read.")
    try:
        with open(os.path.join(PRESET_DIR, PRESET_INDEX[fam]), encoding="utf-8") as f:
            doc = json.load(f)
    except OSError as e:
        sys.exit(f"Can't read the preset: {e}. Keep the tunes folder beside ecutool.py.")

    cands = _preset_defs(bytes(d), v)
    if not cands:
        sys.exit(f"No built-in {fam} definition matches this file, so the preset can't be placed.")

    strict = "engine" not in doc
    resolvable, first_problem = [], None
    for ent, root, base, seg, seg_on, deflsb in cands:
        resolved, problem = {}, None
        for e in list(doc.get("engine", [])) + doc["maps"]:
            cells, why = _resolve_map(root, base, seg, seg_on, deflsb, e)
            if cells is None:
                problem = (ent["name"], why)
                break
            resolved[id(e)] = cells
        if problem:
            first_problem = first_problem or problem
            continue
        others = [e["title"] for e in doc["maps"]
                  if (lambda raw: raw != e["to"] and not any(raw == f for f in e["from"]))(
                      [_read_raw(d, *c) for c in resolved[id(e)]])]
        resolvable.append((len(doc["maps"]) - len(others), ent, root, resolved, others))
    if not resolvable:
        nm, why = first_problem
        sys.exit(f"The preset can't be placed (definition {nm}): {why}.")
    resolvable.sort(key=lambda t: t[0], reverse=True)
    _, ent, root, resolved, others = resolvable[0]

    for e in doc.get("engine", []):
        if [_read_raw(d, *c) for c in resolved[id(e)]] != e["raw"]:
            sys.exit(f"Preset refused: this file's {e['title']} is not the factory value the preset expects, so it is "
                     "a different engine or version. The MS43 preset is only for a 3.0 (M54B30) with the factory "
                     "fuel and airflow maps.")
    if strict and others:
        sys.exit(f"Preset refused: {others[0]} holds neither a known factory value nor the preset's, so this is a "
                 f"different software version or an already-modified file. This preset is only for {doc['name']}.")

    n = 0
    for e in doc["maps"]:
        cells = resolved[id(e)]
        if [_read_raw(d, *c) for c in cells] != e["to"]:
            n += 1
        for (off, bits, signed, lsb), raw in zip(cells, e["to"]):
            _write_raw(d, off, bits, signed, lsb, raw)
    if n == 0:
        print("This file already holds all the preset's values. Nothing to do.")
        return

    # Correct the calibration checksums only (blocks named "Calibration" plus any flagged "cal", e.g. M5.2 "Data 2"),
    # exactly as `checksum` does without --fix-all. Program/boot checksums are left alone: a tune changes only the cal.
    before = {b["name"]: ok for b, _, _, ok in cs_status(bytes(d))}
    cal_block = lambda b: b["name"] == "Calibration" or b.get("cal")
    for blk in cs_blocks_for(bytes(d)):
        if not cal_block(blk):
            continue
        if not cs_layout_ok(bytes(d), blk):
            print(f"{blk['name']}: block layout not recognised; checksum NOT corrected.")
            continue
        was, calc = cs_stored(d, blk), cs_compute(bytes(d), blk)
        if was != calc:
            cs_put(d, blk, calc)
            print(f"{blk['name']} checksum 0x{was:04X} -> 0x{calc:04X}.")
    for blk, _, _, ok in cs_status(bytes(d)):
        if cal_block(blk) and before.get(blk["name"]) and not ok:
            sys.exit(f"Refusing to save: the result would fail {blk['name']}, which passed before.")
    if fam == "MS43":
        print("The two 32-bit _mon addition checksums are preserved as stored, not recomputed. If any monitoring "
              "(_mon) parameter changed, correct those with a bench-verified tool before flashing.")
    if others:
        print(f"Note: {len(others)} map(s) did not hold factory values before and were replaced: {', '.join(others)}.")
    if os.path.abspath(a.out) == os.path.abspath(a.file):
        sys.exit("--out must differ from the input; originals are never overwritten.")
    open(a.out, "wb").write(bytes(d))
    print(f"{doc['name']}: {n} map(s) changed, definition {ent['name']}.")
    print(f"Saved {a.out}  SHA-256 {hashlib.sha256(bytes(d)).hexdigest()}")
    print("Not proven on a running engine" + ("; the tune's original author is unknown" if fam == "M5.2" else "")
          + ". Use premium fuel, and check mixture and log knock before driving hard.")


# ---------------------------------------------------------------- K-line / DS2
def ds2_frame(addr, data=b"\x00"):
    body = bytes([addr, len(data) + 3]) + bytes(data)
    c = 0
    for b in body:
        c ^= b
    return body + bytes([c])


def ds2_parse(r):
    """Returns (ok, payload, why). payload excludes address, length, ack and checksum."""
    if len(r) < 4:
        return False, b"", "reply too short"
    if r[1] != len(r):
        return False, b"", f"length byte {r[1]} but {len(r)} bytes received"
    c = 0
    for b in r:
        c ^= b
    if c:
        return False, b"", "checksum failed"
    return r[2] == 0xA0, bytes(r[3:-1]), f"ack 0x{r[2]:02X}"


class Ds2:
    def __init__(self, port, ser=None):
        if ser is None:
            import serial
            ser = serial.Serial(port, 9600, bytesize=8, parity=serial.PARITY_EVEN, stopbits=1, timeout=1)
        self.s = ser

    def transact(self, addr, data):
        req = ds2_frame(addr, data)
        self.s.reset_input_buffer() if hasattr(self.s, "reset_input_buffer") else None
        self.s.write(req)
        self.s.read(len(req))                     # discard K-line echo
        head = self.s.read(2)                     # address, length
        if len(head) < 2:
            return req, b""
        rest = self.s.read(max(0, head[1] - 2))
        return req, head + rest


# Battery byte position (payload offset) per BMW part number. Source: CREDITS.md.
LIVE_BAT_OFFSET = {"1429764": 20, "1430844": 20, "7526753": 20, "7500255": 20,
                   "7511570": 22, "7519308": 22, "7545150": 22, "7551615": 22}
BAT_MUL = 0.1015625   # some sources use 0.1; see CREDITS.md
# [name, payload byte, bytes (2 = big-endian 16-bit), factor, offset, unit]
# from the MS420DS0 diagnostic job layout (MS42: 34 data bytes, battery at 20).
LIVE_MS42 = [
    ('MOTORDREHZAHL', 0, 2, 1.0, 0.0, '1/min'),
    ('MOTORTEMPERATUR_MWB', 8, 1, 0.75, -48.0, '°C'),
    ('OEL_TEMPERATUR_MWB', 9, 1, 0.7961, -48.0, '°C'),
    ('AN_LUFTTEMPERATUR_MWB', 7, 1, 0.75, -48.0, '°C'),
    ('KUEHLW_AUSL_TEMPERATUR_MWB', 10, 1, 0.75, -48.0, '°C'),
    ('UBATT', 20, 1, 0.10196, 0.0, 'V'),
    ('GESCHWINDIGKEIT', 2, 1, 1.0, 0.0, 'km/h'),
    ('DKP_WINKEL', 4, 1, 0.46862, 0.0, ''),
    ('PWG_WINKEL_OLD', 3, 1, 0.46862, 0.0, ''),
    ('ZUENDWINKEL', 11, 1, -0.375, 72.0, '°'),
    ('LAMBDA_INTEGRATOR_1', 21, 2, 1.5259e-05, 0.5, ''),
    ('LAMBDA_INTEGRATOR_2', 23, 2, 1.5259e-05, 0.5, ''),
    ('DREHZAHL_E_LUEFTER_VON_AC', 33, 1, 1.0, 0.0, ''),
    ('EINSPRITZZEIT', 12, 2, 0.004, 0.0, ''),
    ('LMM_MASSE', 5, 2, 0.25, 0.0, ''),
    ('LL_INTEGRATOR', 14, 2, 0.001526, 0.0, ''),
    ('LL_STELLER_TV', 16, 2, 0.001526, 0.0, ''),
    ('DK_ADAPTION', 32, 1, 0.3922, 0.0, ''),
    ('LS_VKAT_HEIZUNG_TV_1', 25, 1, 0.3906, 0.0, ''),
    ('LS_VKAT_HEIZUNG_TV_2', 26, 1, 0.3906, 0.0, ''),
    ('LS_NKAT_HEIZUNG_TV_1', 27, 1, 0.3906, 0.0, ''),
    ('LS_NKAT_HEIZUNG_TV_2', 28, 1, 0.3906, 0.0, ''),
    ('LAST', 29, 2, 0.02119, 0.0, ''),
    ('K_MW_1', 31, 1, 0.02, 0.0, ''),
    ('K_MW_4', 32, 1, 0.02, 0.0, ''),
    ('INT', 21, 2, 0.0015259, -50.0, ''),
    ('INT_2', 23, 2, 0.0015259, -50.0, ''),
    ('LMM', 5, 2, 0.25, 0.0, ''),
    ('LL_LUFTBEDARF', 5, 2, 0.25, 0.0, ''),
]
# The MS43 reply is laid out differently and carries other values. Order and RAM sources are read from the
# DME's own reply builder (program 430056 = 7519308, identical in 430069 = 7551615); value names are the
# ms430ds0 results. A byte count of -2 is a signed 16-bit value. See findings/23.
LIVE_MS43 = [
    ('MOTORDREHZAHL', 0, 2, 1.0, 0.0, '1/min'),
    ('GESCHWINDIGKEIT', 2, 1, 1.0, 0.0, 'km/h'),
    ('PWG_WINKEL', 3, 2, 0.00183105, 0.0, '°'),
    ('DKP_WINKEL', 5, 2, 0.00183105, 0.0, '°'),
    ('LMM_MASSE', 7, 2, 0.25, 0.0, 'kg/h'),
    ('AN_LUFTTEMPERATUR', 9, 1, 0.75, -48.0, '°C'),
    ('MOTORTEMPERATUR', 10, 1, 0.75, -48.0, '°C'),
    ('OEL_TEMPERATUR', 11, 1, 0.79607843, -48.0, '°C'),
    ('KUEHLW_AUSL_TEMPERATUR', 12, 1, 0.75, -48.0, '°C'),
    ('ZUENDWINKEL', 13, 1, -0.375, 72.0, '°'),
    ('EINSPRITZZEIT', 14, 2, 0.00533333, 0.0, 'ms'),
    ('LL_INTEGRATOR', 16, -2, 0.00152588, 0.0, '%'),
    ('LL_STELLER_TV', 18, 2, 0.00152588, 0.0, '%'),
    ('VANOS_NW_LAGE_EINLASS', 20, 1, 0.375, 60.0, '°CRK'),
    ('VANOS_NW_LAGE_AUSLASS', 21, 1, -0.375, -60.0, '°CRK'),
    ('KL15', 22, 1, 0.10196078, 0.0, 'V'),
    ('LAMBDA_INTEGRATOR_1', 23, 2, 1.52588e-05, 0.5, ''),
    ('LAMBDA_INTEGRATOR_2', 25, 2, 1.52588e-05, 0.5, ''),
    ('LS_VKAT_HEIZUNG_TV_1', 27, 1, 0.390625, 0.0, '%'),
    ('LS_VKAT_HEIZUNG_TV_2', 28, 1, 0.390625, 0.0, '%'),
    ('LS_NKAT_HEIZUNG_TV_1', 29, 1, 0.390625, 0.0, '%'),
    ('LS_NKAT_HEIZUNG_TV_2', 30, 1, 0.390625, 0.0, '%'),
    ('LAST', 31, 2, 0.02119478, 0.0, 'mg/stroke'),
    ('K_MW_2', 33, 2, 7.7821e-05, 0.0, 'V'),
    ('K_MW_5', 35, 2, 7.7821e-05, 0.0, 'V'),
    ('DREHZAHL_E_LUEFTER_VON_AC', 37, 1, 0.390625, 0.0, '%'),
    ('LUFTDRUCK', 38, 2, 0.08292149, 0.0, 'hPa'),
    ('UBATT', 40, 1, 0.10196078, 0.0, 'V'),
]
# Each family's 12 0B 03 reply has a fixed payload length, set by its firmware, so the reply itself says
# which layout it uses. bat is the byte documented as battery voltage; on the MS43 that is the
# ignition-switched supply (KL15), and the battery voltage behind the main relay (UBATT) is byte 40.
LIVE_LAYOUTS = [{"name": "MS42", "len": 34, "bat": 20, "values": LIVE_MS42},
                {"name": "MS43", "len": 41, "bat": 22, "values": LIVE_MS43}]


def live_layout_for(ecu, length):
    """(layout, "") for this reply, or (None, reason) when it can't be placed without guessing."""
    lay = next((x for x in LIVE_LAYOUTS if x["len"] == length), None)
    if lay is None:
        known = " or ".join(f"{x['len']} ({x['name']})" for x in LIVE_LAYOUTS)
        return None, f"the reply holds {length} data bytes; the known layouts have {known}"
    if LIVE_BAT_OFFSET.get(ecu, lay["bat"]) != lay["bat"]:
        return None, (f"the reply length says {lay['name']}, but ECU {ecu} is documented with its battery byte "
                      f"at position {LIVE_BAT_OFFSET[ecu]}, not {lay['bat']}")
    return lay, ""


def live_decode(lay, pl):
    """[(name, payload byte, raw, value, unit)] for a reply payload."""
    out = []
    for name, o, n, f, ofs, unit in lay["values"]:
        raw = int.from_bytes(pl[o:o + abs(n)], "big", signed=n < 0)
        out.append((name, o, raw, raw * f + ofs, unit))
    return out


def need_ds2(a):
    return Ds2(a.port)


def read_id(link):
    req, rep = link.transact(0x12, b"\x00")
    ok, pl, why = ds2_parse(rep)
    print("TX", req.hex(" "), " RX", rep.hex(" "))
    if not ok:
        sys.exit(f"No valid positive reply ({why}).")
    ecu = ascii_at(pl, 0, 7)
    print("ECU id (BMW part number):", ecu)
    return ecu


def cmd_ident(a):
    read_id(need_ds2(a))


def cmd_live(a):
    link = need_ds2(a)
    ecu = read_id(link)
    req, rep = link.transact(0x12, b"\x0B\x03")
    ok, pl, why = ds2_parse(rep)
    print("TX", req.hex(" "), " RX", rep.hex(" "))
    if not ok:
        sys.exit(f"General values: no valid positive reply ({why}).")
    known = ecu in LIVE_BAT_OFFSET
    by_len = next((x["bat"] for x in LIVE_LAYOUTS if x["len"] == len(pl)), 16)
    off = LIVE_BAT_OFFSET.get(ecu, by_len)
    if off < len(pl):
        print(f"Battery voltage: {pl[off] * BAT_MUL:.2f} V (payload byte {off}"
              f"{'' if known else ', a default position that is not confirmed for this ECU'})")
    if not a.all:
        return
    lay, why = live_layout_for(ecu, len(pl))
    if lay is None:
        print(f"Can't place the values for this ECU ({ecu}): {why}. Raw payload, nothing guessed:", pl.hex(" "))
        return
    how = f"which fits {ecu}" if known else f"matched by reply length only, {ecu} is not a known part number"
    print(f"Values per the {lay['name']} layout ({lay['len']} data bytes, {how}) "
          "(EXPERIMENTAL; confirm with a value you know, e.g. cold coolant):")
    for name, o, raw, value, unit in live_decode(lay, pl):
        print(f"  {name:34} {value:10.2f} {unit}   (raw {raw}, byte {o})")


def load_fault_texts(prg):
    """Fault location number -> text, read at run time from your own BMW .prg (e.g. MS420DS0.prg).
    Needs decoderPrg.py (CREDITS.md says where to get it) next to this file or on PYTHONPATH; nothing from BMW is bundled."""
    try:
        import decoderPrg
    except ImportError:
        sys.exit("--prg needs decoderPrg.py in the same folder as ecutool.py. CREDITS.md says where to get it.")
    p = decoderPrg.parse_prg(prg)
    t = next((x for x in p.tables if x.name.upper() == "FORTTEXTE"), None)
    if not t:
        sys.exit(f"{prg} has no FORTTEXTE table (fault location texts).")
    cols = [c.upper() for c in t.columns]
    i_ort, i_txt = cols.index("ORT"), cols.index("ORTTEXT")
    out = {}
    for r in t.rows:
        try:
            out[int(r.values[i_ort], 0)] = r.values[i_txt]
        except (ValueError, IndexError):
            pass
    return out


# Word-level German->English glossary (my own wording, ~170 terms). Applied at run time to text read from your own .prg;
# no BMW table is bundled. Unknown words are left in German, so the output is a rough gloss, not a proper translation.
_GL = {
 "ansteuerung":"control of","zuendung":"ignition","zuendspule":"ignition coil","zylinder":"cylinder","zylindern":"cylinders",
 "einspritzventil":"injector","signal":"signal","bank":"bank","kat":"catalyst","nkat":"rear catalyst","lambdasonde":"O2 sensor",
 "sonde":"sensor","geber":"sensor","plausibilitaet":"plausibility","plausibilitaetsfehler":"plausibility error","vor":"before",
 "nach":"after","magnetventil":"solenoid valve","potentiometer":"potentiometer","fahrerwunsch":"driver demand","leck":"leak",
 "verbrennungsaussetzer":"misfire","drosselklappen":"throttle","drosselklappe":"throttle","motordrosselklappe":"electronic throttle",
 "motordrosselklappen":"electronic throttle","tank":"fuel tank","fuehler":"sensor","auslass":"exhaust","einlass":"intake",
 "lambdasondenheizung":"O2 sensor heater","regel":"control","nockenwelle":"camshaft","nockenwellengeber":"camshaft sensor",
 "kurbelwellengeber":"crankshaft sensor","und":"and","oder":"or","fehler":"fault","diagnose":"diagnosis","diagnosefehler":"diagnosis fault",
 "pumpe":"pump","nicht":"not","maximalwert":"maximum value","minimalwert":"minimum value","ueberschritten":"exceeded",
 "unterschritten":"not reached","kein":"no","heizleistung":"heater power","lambdatrimmregelung":"fuel trim control",
 "kuehlmitteltemperatur":"coolant temperature","kuehlwassertemperatur":"coolant temperature","multifunktionslenkrad":"multifunction steering wheel",
 "tankentlueftung":"evaporative purge","klemmt":"stuck","leerlaufsteller":"idle actuator","leerlaufssteller":"idle actuator",
 "spule":"coil","relais":"relay","bremslichtschalter":"brake light switch","bremslichttestschalter":"brake light test switch",
 "ueberwachung":"monitoring","schnittstelle":"interface","zuendstrommessung":"ignition current measurement","klopfsensor":"knock sensor",
 "selbsttest":"self test","endlage":"end position","position":"position","referenzspannung":"reference voltage","spannungsregler":"voltage regulator",
 "mechanischer":"mechanical","mechanisch":"mechanical","kennfeldkuehlung":"map cooling","instrumemtenkombi":"instrument cluster",
 "botschaft":"message","mehr":"more","kraftstoffsystem":"fuel system","erkannt":"detected","offen":"open","kurzschluss":"short circuit",
 "adaption":"adaptation","spannungshub":"voltage swing","lambdaregelung":"lambda control","regelanschlag":"control limit","spannung":"voltage",
 "langsam":"slow","sprungzeit":"switching time","lambdareglerabweichung":"lambda controller deviation","gross":"large","grosses":"large",
 "kleines":"small","regelfrequenz":"control frequency","fehlerhaft":"faulty","schaltzeit":"switching time",
 "katalysatorwirkungsgrad":"catalyst efficiency","durchsatz":"flow","sekundaerluftsystem":"secondary air system","sekundaerluft":"secondary air",
 "sekundaerluftpumpe":"secondary air pump","sekundaerluftventil":"secondary air valve","gering":"low","unplausibel":"implausible",
 "plausibel":"plausible","luftmassenmesser":"air mass meter","motor":"engine","kuehleraustritt":"radiator outlet","maximale":"maximum",
 "ansauglufttemperatur":"intake air temperature","schliessende":"closing","oeffnende":"opening","kupplungsschalter":"clutch switch",
 "pedalwertgeber":"pedal position sensor","wipptaster":"rocker switch","kraftstoffkreislaufumschaltung":"fuel circuit switching",
 "abgasklappe":"exhaust flap","widerstand":"resistance","kraftstoffpumpe":"fuel pump","klimakompressor":"A/C compressor",
 "steuergeraete":"control units","steuergeraet":"control unit","ansteuertastverhaeltnis":"drive duty cycle","schwergaengig":"sluggish",
 "motoroeltemperatur":"engine oil temperature","saugrohr":"intake manifold","elektroluefter":"electric fan","saugstrahlpumpe":"jet pump",
 "geschlossen":"closed","oeffnet":"opens","schliesst":"closes","verstopfte":"blocked","leitung":"line","feinleck":"fine leak","luftmasse":"air mass",
 "gegenueber":"versus","endstufenabschaltung":"output stage shutdown","interner":"internal","system":"system","leerlaufdrehzahl":"idle speed",
 "leckluft":"leak air","drehzahlueberwachung":"speed monitoring","manipulationsschutz":"tamper protection","an":"at","als":"than",
 "geschwindigkeit":"speed","segmentzeitmessung":"segment time measurement","rundlauf":"smooth running","gestoert":"disturbed",
 "funktionspruefung":"function test","zu":"too",
}
def gloss_en(text):
    import re
    def w(m):
        k = m.group(0).lower()
        return _GL.get(k, m.group(0))
    return re.sub(r"[^\W\d_]+", w, str(text))


def load_hwnr(path):
    """Parse BMW's HWNR.DA2 (hardware number, exchange number, EPROM number, ECU family) from your own copy at run time.
    Nothing from it is bundled. Returns {hwnr: (exchange, family)}."""
    out = {}
    with open(path, "r", encoding="latin-1") as f:
        for ln in f:
            ln = ln.strip()
            if not ln or ln.startswith(";"):
                continue
            p = [x.strip() for x in ln.split(",")]
            if len(p) >= 4 and p[0].isdigit():
                out[p[0]] = (p[1], p[3])
    return out


def cmd_hw_lookup(a):
    t = load_hwnr(a.hwnr)
    for n in a.number:
        r = t.get(n)
        if not r:
            print(f"{n}: not in this file")
            continue
        ex = "none" if r[0] in ("0000000", "9999999") else r[0]
        print(f"{n}: family {r[1]}; exchange (replacement) number {ex}")


def cmd_fault_text(a):
    texts = load_fault_texts(a.prg)
    for c in a.code:
        t = texts.get(c)
        print(f"{c}: {'(not in this file)' if t is None else (gloss_en(t) + '   [' + t + ']' if a.english else t)}")


# Fault location number -> (name, OBD-II codes for fault type bits 0-3), read from the fault table in the MS43 program
# itself (154 entries at file 0x6CF9A in 430056). 430069 uses the same numbers for the same faults, but
# other P-codes, so those are shown for 430056 (7519308) only. Names are my wording. findings/24.
MS43_FAULTS = {
    1: ("Ignition coil, cylinder 2", "0352 1302 0352 0352"),
    2: ("Ignition coil, cylinder 4", "0354 1304 0354 0354"),
    3: ("Ignition coil, cylinder 6", "0356 1306 0356 0356"),
    5: ("Injector, cylinder 2", "0265 0264 0202 0202"),
    6: ("Injector, cylinder 1", "0262 0261 0201 0201"),
    8: ("Air mass meter (MAF)", "0103 0102 0102 0102"),
    10: ("Coolant temperature sensor", "0118 0117 0117 0117"),
    11: ("Radiator outlet temperature sensor", "1112 1111 1111 1111"),
    12: ("Coolant temperature sensor, plausibility", "0116 0116 0116 0116"),
    14: ("Intake air temperature sensor", "0113 0112 0112 0112"),
    18: ("Exhaust camshaft sensor", "0369 0369 0369 0365"),
    19: ("Exhaust VANOS solenoid valve", "1530 1529 1531 1531"),
    21: ("Intake VANOS solenoid valve", "1524 1523 1525 1525"),
    22: ("Injector, cylinder 3", "0268 0267 0203 0203"),
    23: ("Injector, cylinder 6", "0277 0276 0206 0206"),
    24: ("Injector, cylinder 4", "0271 0270 0204 0204"),
    25: ("O2 sensor heater before the cat, bank 1", "0032 0031 0030 0030"),
    27: ("Idle control valve, closing coil", "1502 1503 1504 1504"),
    29: ("Ignition coil, cylinder 1", "0351 1301 0351 0351"),
    30: ("Ignition coil, cylinder 3", "0353 1303 0353 0353"),
    31: ("Ignition coil, cylinder 5", "0355 1305 0355 0355"),
    33: ("Injector, cylinder 5", "0274 0273 0205 0205"),
    35: ("Secondary air pump relay", "1414 1413 1413 1413"),
    36: ("Main relay", "1695 1695 1695 1695"),
    37: ("Main relay, switching delay", "0000 0000 0000 0000"),
    38: ("Clutch switch", "0000 0000 0000 0000"),
    39: ("Brake light switch, plausibility", "0571 0571 0571 0571"),
    42: ("Multifunction steering wheel, message 2", "1565 1565 1565 1565"),
    43: ("Multifunction steering wheel, message 3", "1565 1565 1565 1565"),
    45: ("Multifunction steering wheel, toggle bit", "1567 1567 1567 1567"),
    47: ("Torque limitation", "1605 1605 1605 1605"),
    48: ("Internal monitoring, plausibility", "1602 1602 1602 1602"),
    49: ("Internal monitoring, engine torque", "1603 1603 1603 1603"),
    50: ("Internal monitoring, engine speed limit", "1604 1604 1604 1604"),
    51: ("Internal monitoring, engine speed limit (stored)", "1604 1604 1604 1604"),
    52: ("Exhaust flap", "0478 0477 0477 0477"),
    53: ("Idle control valve, opening coil", "1506 1507 1508 1508"),
    55: ("O2 sensor heater before the cat, bank 2", "0052 0051 0050 0050"),
    56: ("Ignition feedback resistor", "0350 0350 0350 0350"),
    57: ("Knock sensor 1", "0327 0327 0327 0327"),
    59: ("Knock sensor 2", "0332 0332 0332 0332"),
    61: ("O2 sensor heater after the cat, bank 2", "0058 0057 0056 0056"),
    62: ("Secondary air valve", "0413 0414 0414 0414"),
    65: ("Intake camshaft sensor", "0344 0344 0344 0340"),
    68: ("Tank venting (purge) valve", "0443 0445 0444 0444"),
    69: ("Fuel pump relay", "0232 0231 0231 0231"),
    74: ("A/C compressor relay", "0533 0532 0532 0532"),
    79: ("O2 sensor heater after the cat, bank 1", "0038 0037 0036 0036"),
    83: ("Crankshaft sensor", "0339 0339 0339 0335"),
    90: ("Exhaust gas temperature sensor before the cat, bank 1", "0000 0000 0000 0000"),
    91: ("Exhaust gas temperature sensor before the cat, bank 2", "0000 0000 0000 0000"),
    93: ("Exhaust gas temperature sensor after the cat, bank 2", "0000 0000 0000 0000"),
    94: ("Secondary air flow meter", "1419 1419 1419 1419"),
    95: ("Secondary air valve (by air flow)", "0411 0411 0411 0411"),
    96: ("Secondary air pump (by air flow)", "0411 0411 0411 0411"),
    97: ("Secondary air flow too low", "0491 0491 0491 0491"),
    98: ("Secondary air system, configuration", "0411 0411 0411 0411"),
    99: ("Secondary air valve (by air flow), second check", "0411 0411 0411 0411"),
    100: ("ECU internal fault", "0604 0604 0604 0604"),
    103: ("Intake VANOS, reference position", "0011 0011 0011 0011"),
    104: ("Exhaust VANOS, reference position", "0014 0014 0014 0014"),
    105: ("Intake VANOS, mechanical", "0012 0012 0012 0012"),
    106: ("Exhaust VANOS, mechanical", "0015 0015 0015 0015"),
    109: ("Throttle motor drive", "1636 1636 1636 1636"),
    110: ("Pedal position sensor 1", "1123 1122 1122 1122"),
    111: ("Pedal position sensor 2", "1223 1222 1222 1222"),
    112: ("Throttle position sensor 1", "0123 0122 0122 0122"),
    113: ("Throttle position sensor 2", "0223 0222 0222 0222"),
    114: ("Pedal position sensors disagree", "1120 1120 1120 1120"),
    115: ("Throttle adaptation", "1632 1633 1634 1635"),
    117: ("Pedal position sensors, ratio", "1121 1121 1121 1121"),
    118: ("Throttle position sensor 1 against air mass", "0121 0121 0121 0121"),
    119: ("Throttle position sensor 2 against air mass", "0221 0221 0221 0221"),
    120: ("Pedal against brake switch, plausibility", "0000 0000 0000 0000"),
    122: ("Oil temperature sensor", "0198 0197 0197 0197"),
    123: ("Map-controlled thermostat heater", "1620 1619 1619 1619"),
    124: ("DISA intake manifold valve", "1513 1512 1512 1512"),
    125: ("Electric cooling fan", "0480 0480 0480 0480"),
    126: ("Tank leak module (DMTL), supply", "1452 1451 1451 1451"),
    128: ("No signal from the immobiliser (EWS)", "1661 1661 1661 1662"),
    129: ("CAN message from SMG gearbox missing", "1611 1611 1611 1611"),
    130: ("CAN message 1 from ASC/DSC missing", "1613 1613 1613 1613"),
    131: ("CAN message 2 from instrument cluster missing", "1612 1612 1612 1612"),
    132: ("CAN message 3 from instrument cluster missing", "1612 1612 1612 1612"),
    133: ("CAN message 3 from ASC/DSC missing", "1613 1613 1613 1613"),
    134: ("Torque request from SMG gearbox", "1670 1653 1654 1654"),
    135: ("Throttle start check, sensor 1", "1675 1675 1675 1675"),
    136: ("Throttle start check, sensor 2", "1694 1694 1694 1694"),
    137: ("CAN message from power steering missing", "0000 0000 0000 0000"),
    140: ("Tank leak module (DMTL)", "1446 1445 1445 1444"),
    142: ("Tank leak module (DMTL), pump", "1449 1448 1447 1447"),
    143: ("Tank leak found", "0455 0456 0456 0456"),
    146: ("Sensor supply voltage 1", "1624 1624 1624 1624"),
    147: ("Sensor supply voltage 2", "1625 1625 1625 1625"),
    149: ("Air mass meter, plausibility", "0101 0101 0101 0101"),
    150: ("O2 sensor before the cat, bank 1", "0132 0131 0134 0134"),
    151: ("O2 sensor before the cat, bank 2", "0152 0151 0154 0154"),
    152: ("O2 sensor after the cat, bank 1", "0138 0137 0140 0140"),
    153: ("O2 sensor after the cat, bank 2", "0158 0157 0160 0160"),
    160: ("Throttle position control, check 1", "1638 1638 1638 1638"),
    161: ("Throttle position control, check 2", "1639 1639 1639 1639"),
    162: ("Throttle position control, check 3", "1637 1637 1637 1637"),
    168: ("Thermostat, mechanical", "0128 0128 0128 0128"),
    186: ("O2 sensor before the cat stuck, bank 1", "0136 0136 0136 0136"),
    187: ("O2 sensor before the cat stuck, bank 2", "0156 0156 0156 0156"),
    188: ("O2 sensor heater before the cat, performance, bank 1", "0135 0135 0135 0135"),
    189: ("O2 sensor heater before the cat, performance, bank 2", "0155 0155 0155 0155"),
    190: ("O2 sensor heater after the cat, performance, bank 1", "0141 0141 0141 0141"),
    191: ("O2 sensor heater after the cat, performance, bank 2", "0161 0161 0161 0161"),
    196: ("Ambient pressure, plausibility", "1171 1172 1173 1173"),
    197: ("Ambient pressure sensor", "0108 0107 0107 0107"),
    198: ("Catalyst efficiency, bank 1", "0421 0421 0421 0421"),
    199: ("Catalyst efficiency, bank 2", "0431 0431 0431 0431"),
    202: ("Fuel mixture control at its limit, bank 1", "1083 1084 1084 1314"),
    203: ("Fuel mixture control at its limit, bank 2", "1085 1086 1086 1314"),
    204: ("Idle speed control", "0505 0505 0505 0505"),
    209: ("Immobiliser (EWS)", "1666 1666 1660 1660"),
    210: ("Ignition feedback, timing", "0350 0350 0350 0350"),
    211: ("Idle control valve, mechanical", "1500 1501 1501 1501"),
    214: ("Vehicle speed signal", "0500 0500 0500 0500"),
    215: ("O2 sensor after the cat, activity check, bank 1", "1143 1144 1144 1144"),
    216: ("O2 sensor after the cat, activity check, bank 2", "1149 1150 1150 1150"),
    217: ("CAN message from automatic gearbox missing", "0600 0600 0600 0600"),
    219: ("CAN bus off", "1610 1610 1610 1610"),
    220: ("O2 sensor after the cat slow, bank 1", "0139 0139 0139 0139"),
    221: ("O2 sensor after the cat slow, bank 2", "0159 0159 0159 0159"),
    222: ("Time until mixture control starts", "0125 0125 0125 0125"),
    223: ("O2 sensor after the cat, lean check, bank 1", "0139 0139 0139 0139"),
    224: ("O2 sensor after the cat, lean check, bank 2", "0159 0159 0159 0159"),
    225: ("Mixture trim after the cat, bank 1", "2097 2096 2096 2096"),
    226: ("Mixture trim after the cat, bank 2", "2099 2098 2098 2098"),
    227: ("Mixture adaptation at its limit, bank 1", "0171 0172 0172 1314"),
    228: ("Mixture adaptation at its limit, bank 2", "0174 0175 0175 1314"),
    229: ("O2 sensor before the cat, switching frequency, bank 1", "1087 1088 0133 0133"),
    230: ("O2 sensor before the cat, switching frequency, bank 2", "1089 1094 0153 0153"),
    231: ("O2 sensor before the cat, switching time, bank 1", "1088 1088 1178 1119"),
    232: ("O2 sensor before the cat, switching time, bank 2", "1096 1096 1095 1114"),
    233: ("Catalyst, bank 1", "0420 0420 0420 0420"),
    234: ("Catalyst, bank 2", "0430 0430 0430 0430"),
    235: ("Mixture trim before the cat, bank 1", "1090 1092 1092 1092"),
    236: ("Mixture trim before the cat, bank 2", "1091 1093 1093 1093"),
    238: ("Misfire, cylinder 1", "1343 1342 0301 0313"),
    239: ("Misfire, cylinder 2", "1345 1344 0302 0313"),
    240: ("Misfire, cylinder 3", "1347 1346 0303 0313"),
    241: ("Misfire, cylinder 4", "1349 1348 0304 0313"),
    242: ("Misfire, cylinder 5", "1351 1350 0305 0313"),
    243: ("Misfire, cylinder 6", "1353 1352 0306 0313"),
    244: ("Crankshaft wheel adaptation (misfire detection)", "0000 0000 0000 0000"),
    245: ("Secondary air system, bank 1", "0491 0491 0491 0491"),
    246: ("Secondary air system, bank 2", "0492 0492 0492 0492"),
    247: ("Secondary air valve, mechanical", "0411 0411 0411 0411"),
    248: ("O2 sensor after the cat, fuel cut-off check, bank 1", "1097 1097 1097 1097"),
    249: ("O2 sensor after the cat, fuel cut-off check, bank 2", "1098 1098 1098 1098"),
    250: ("Tank venting system, function", "0441 0441 0441 0441"),
}
MS43_PARTS = {"7511570", "7519308", "7545150", "7551615"}
# Faults of a wired sensor or actuator, where the type bits mean the same thing each time.
MS43_WIRED = {5, 6, 8, 10, 11, 14, 19, 21, 22, 23, 24, 25, 27, 33, 35, 52, 53, 55, 61, 68, 69, 74, 79, 110, 111, 112, 113, 122, 123, 124, 126, 197}
WIRED_TYPES = ["signal too high", "signal too low", "open circuit", "implausible"]
THROTTLE_ADAPT_TYPES = ["conditions for adapting not met", "limp-home position not learned", "return spring test failed", "mechanical stop not learned"]
FAULT_BLANKED = ("A fault whose number was blanked in this ECU's program; EWS-delete tunes do this to 128, "
                 "'No signal from the immobiliser (EWS)'")


def decode_fault(ecu, r):
    """One 10-byte fault record -> dict. ecu is the BMW part number, or None/unknown for the raw fields only."""
    kind = next((b for b in range(4) if r[1] >> b & 1), None)
    name, what, pcode = "", "", ""
    if ecu in MS43_PARTS:
        if r[0] == 0:
            name = FAULT_BLANKED
        elif r[0] in MS43_FAULTS:
            name, codes = MS43_FAULTS[r[0]]
            if kind is not None:
                types = WIRED_TYPES if r[0] in MS43_WIRED else THROTTLE_ADAPT_TYPES if r[0] == 115 else None
                what = types[kind] if types else ""
                if ecu == "7519308" and codes.split()[kind] != "0000":
                    pcode = "P" + codes.split()[kind]
    return {"number": r[0], "name": name, "what": what, "pcode": pcode, "present": bool(r[1] & 0x40),
            "came_and_went": bool(r[1] & 0x80), "seen": r[2]}


def fault_line(ecu, r):
    f = decode_fault(ecu, r)
    text = f["name"] or "fault location number (no name known for this ECU)"
    if f["what"]:
        text += ": " + f["what"]
    if f["pcode"]:
        text += f" ({f['pcode']})"
    state = "Present now" if f["present"] else "Stored, not present now"
    if f["came_and_went"]:
        state += ", has come and gone"
    return f"{f['number']:3}  {text}. {state}; seen {f['seen']} time{'' if f['seen'] == 1 else 's'}. Raw {bytes(r).hex(' ')}"


def read_fault_list(ask):
    """(records, count, problem). ask(n) sends 12 05 04 n and returns (ok, payload, why).

    n = 0 returns the number of stored faults. n >= 1 returns that number again, then the records from number n
    onwards, as many as fit (12 of 10 bytes). So n is a start position, not a page."""
    ok, pl, why = ask(0)
    if not ok or not pl:
        return [], None, why if not ok else "empty reply"
    count, recs = pl[0], []
    while len(recs) < count:
        ok, pl, why = ask(len(recs) + 1)
        if not ok:
            return recs, count, why
        if not pl or pl[0] != count:
            return recs, count, "the number of faults changed while reading; read again"
        body = pl[1:]
        if not body or len(body) % 10 or len(recs) + len(body) // 10 > count:
            return recs, count, f"unexpected reply size ({len(body)} bytes of records)"
        recs += [body[i:i + 10] for i in range(0, len(body), 10)]
    return recs, count, ""


def cmd_faults(a):
    prg = getattr(a, "prg", None)
    texts = load_fault_texts(prg) if prg else {}
    link = need_ds2(a)
    ecu = read_id(link)

    def ask(n):
        req, rep = link.transact(0x12, bytes([0x04, n]))
        print("TX", req.hex(" "), " RX", rep.hex(" "))
        return ds2_parse(rep)

    recs, count, problem = read_fault_list(ask)
    if count is None:
        sys.exit(f"No valid positive reply ({problem}). Nothing more was sent.")
    print(f"{count} fault{'' if count == 1 else 's'} stored.")
    for r in recs:
        print(" ", fault_line(ecu, r))
        if texts:
            t = texts.get(r[0], "(not in this file)")
            print("       .prg text:", gloss_en(t) if getattr(a, "english", False) else t)
    if problem:
        print(f"INCOMPLETE: only {len(recs)} of {count} read ({problem}).")
    print("Nothing was cleared." + ("" if texts or ecu in MS43_PARTS else " Add --prg PATH_TO_MS420DS0.prg to show the fault text."))


def cmd_faults_clear(a):
    if not a.yes:
        sys.exit("This sends 12 04 05 (FS_LOESCHEN) and erases stored fault codes and freeze-frame data. "
                 "Read and note them first, then re-run with --yes.")
    link = need_ds2(a)
    req, rep = link.transact(0x12, b"\x04\x05")
    ok, _, why = ds2_parse(rep)
    print("TX", req.hex(" "), " RX", rep.hex(" "))
    print("ECU acknowledged." if ok else f"No positive acknowledgement ({why}).")


def cmd_readmem(a):
    """EXPERIMENTAL read-only memory read: 12 09 06 00 AH AM AL LEN (SPEICHER_LIN_LESEN in MS420DS0/MS430DS0)."""
    if not 1 <= a.len <= 255 or not 0 <= a.addr <= 0xFFFFFF:
        sys.exit("--addr must fit in 24 bits and --len must be 1-255.")
    link = need_ds2(a)
    out = bytearray()
    addr, left = a.addr, a.len
    while left:
        n = min(left, a.chunk)
        data = bytes([0x06, 0x00, (addr >> 16) & 255, (addr >> 8) & 255, addr & 255, n])
        req, rep = link.transact(0x12, data)
        ok, pl, why = ds2_parse(rep)
        print("TX", req.hex(" "), " RX", rep.hex(" "))
        if not ok:
            sys.exit(f"No valid positive reply at 0x{addr:06X} ({why}).")
        out += pl[:n]
        addr += n
        left -= n
    print(out.hex(" "))
    if a.out:
        open(a.out, "wb").write(bytes(out))
        print("Saved", a.out)
    print("Experimental: how the ECU's memory addresses map to file offsets has not been verified.")


# ---------------------------------------------------------------- EEPROM bench programmer
# Talks to the companion firmware (firmware/eeprom_programmer/eeprom_programmer.ino) over
# serial, with the same 4-command protocol as the page's EEPROM programmer. This reads and
# writes the ECU's EXTERNAL serial EEPROM (EWS/ISN pairing + adaptation), not the tune maps.
EE_CHIPS = {
    "95040": {"bus": "spi", "bytes": 0x200,  "page": 16, "addr_bits": 9},
    "95080": {"bus": "spi", "bytes": 0x400,  "page": 32, "addr_bits": 16},
    "95160": {"bus": "spi", "bytes": 0x800,  "page": 32, "addr_bits": 16},
    "95320": {"bus": "spi", "bytes": 0x1000, "page": 32, "addr_bits": 16},
    "95P08": {"bus": "spi", "bytes": 0x400,  "page": 32, "addr_bits": 16},
    "24C02": {"bus": "i2c", "bytes": 0x100,  "page": 8,  "addr_bits": 8, "i2c": 0x50},
    "24C04": {"bus": "i2c", "bytes": 0x200,  "page": 16, "addr_bits": 8, "i2c": 0x50},
    "93C86": {"bus": "mw",  "bytes": 0x800,  "page": 0,  "read_only": True},  # Microwire, needs firmware v2
}

EE_WRITE_WARNING = (
    "This writes the external EEPROM. On MS41/42/43 it holds EWS/ISN pairing and adaptation\n"
    "data (and on some modules mileage), not the fuel/ignition maps. Only ever write a value\n"
    "back to the exact ECU and car you read it from. Read a backup of THIS chip first."
)

def _ee_frame(cmd, payload=b""):
    body = bytes([cmd, len(payload) & 0xFF, (len(payload) >> 8) & 0xFF]) + payload
    return bytes([0x02]) + body + bytes([sum(body) & 0xFF])

class EeProg:
    def __init__(self, port, ser=None):
        if ser is None:
            import serial
            ser = serial.Serial(port, 115200, timeout=2)
        self.s = ser

    def send(self, cmd, payload=b""):
        if hasattr(self.s, "reset_input_buffer"):
            self.s.reset_input_buffer()
        self.s.write(_ee_frame(cmd, payload))
        hdr = self.s.read(4)
        if len(hdr) < 4 or hdr[0] != 0x02:
            raise IOError("no / malformed reply from programmer")
        rc, n = hdr[1], hdr[2] | (hdr[3] << 8)
        data = self.s.read(n)
        self.s.read(1)                                  # trailing checksum
        if rc == (cmd | 0xC0):
            raise IOError("programmer error 0x%02x" % (data[0] if data else 0))
        if rc != (cmd | 0x80):
            raise IOError("unexpected reply 0x%02x" % rc)
        return data

    def config(self, c):
        if c["bus"] == "spi":
            ab = c["addr_bits"]
            p = bytes([0, 0, ab & 0xFF, (ab >> 8) & 0xFF, c["page"] & 0xFF, (c["page"] >> 8) & 0xFF])
        elif c["bus"] == "mw":
            p = bytes([2, 0, 0, 0, 0, 0])
        else:
            p = bytes([1, c["i2c"], c.get("addr_bits", 8), 0, c["page"] & 0xFF, (c["page"] >> 8) & 0xFF])
        self.send(0x02, p)

    def read(self, size):
        out = bytearray()
        while len(out) < size:
            off = len(out); n = min(256, size - off)
            out += self.send(0x03, bytes([off & 0xFF, (off >> 8) & 0xFF, (off >> 16) & 0xFF,
                                          n & 0xFF, (n >> 8) & 0xFF]))[:n]
            print("\rRead %d/%d" % (len(out), size), end="", file=sys.stderr)
        print("", file=sys.stderr)
        return bytes(out)

    def write(self, data, page):
        off = 0
        while off < len(data):
            chunk = min(page, len(data) - off)
            self.send(0x04, bytes([off & 0xFF, (off >> 8) & 0xFF, (off >> 16) & 0xFF]) + data[off:off + chunk])
            off += chunk
            print("\rWrite %d/%d" % (off, len(data)), end="", file=sys.stderr)
        print("", file=sys.stderr)

def cmd_eeprom(a):
    c = EE_CHIPS[a.chip]
    if a.action == "write" and c.get("read_only"):
        sys.exit("%s is read only in this tool." % a.chip)
    link = EeProg(a.port)
    print("Programmer:", link.send(0x01).decode("latin1", "replace").strip())
    if a.action == "ping":
        return
    link.config(c)
    if a.action == "read":
        if not a.out:
            sys.exit("eeprom read needs --out FILE.bin")
        data = link.read(c["bytes"])
        open(a.out, "wb").write(data)
        if len(set(data)) == 1:
            print("WARNING: every byte is 0x%02X - probably not a real read. Check the clip and power." % data[0])
        print("Read %d bytes -> %s" % (len(data), a.out))
        print("sha256", hashlib.sha256(data).hexdigest())
        print("Keep this backup - it is your only undo.")
    else:
        if not a.infile:
            sys.exit("eeprom write needs --in FILE.bin")
        new = open(a.infile, "rb").read()
        if len(new) != c["bytes"]:
            sys.exit("Image is %d bytes; %s is %d. Refusing." % (len(new), a.chip, c["bytes"]))
        print(EE_WRITE_WARNING)
        if not a.yes:
            sys.exit("Refusing to write without --yes.")
        link.write(new, c["page"])
        back = link.read(c["bytes"])
        bad = next((i for i in range(len(new)) if back[i] != new[i]), -1)
        if bad >= 0:
            sys.exit("VERIFY FAILED at 0x%X - restore your backup." % bad)
        print("Write verified OK across %d bytes." % len(new))


ap = argparse.ArgumentParser(description="BMW DME toolchain (never writes to an ECU over diagnostics; the eeprom command writes an external chip on the bench)")
ap.add_argument("--version", action="version", version="BMW DME Toolbox (ecutool.py) v2.0 beta")
sub = ap.add_subparsers(required=True)
sub.add_parser("profiles").set_defaults(f=cmd_profiles)
x = sub.add_parser("inspect"); x.add_argument("file"); x.set_defaults(f=cmd_inspect)
x = sub.add_parser("checksum"); x.add_argument("file"); x.add_argument("--out", required=True)
x.add_argument("--fix-all", action="store_true"); x.add_argument("--yes", action="store_true"); x.set_defaults(f=cmd_checksum)
x = sub.add_parser("swap", help="write a copy with every pair of bytes swapped")
x.add_argument("file"); x.add_argument("--out", required=True); x.set_defaults(f=cmd_swap)
x = sub.add_parser("patch-list", help="list patches in a patchset and whether they apply to this bin")
x.add_argument("file"); x.add_argument("--patches", required=True); x.set_defaults(f=cmd_patch_list)
x = sub.add_parser("patch-apply", help="apply selected binary patches, fix program/boot checksums, write a new bin")
x.add_argument("file"); x.add_argument("--patches", required=True); x.add_argument("--select", required=True,
    help="comma-separated patch ids, e.g. ews_bypass,cs_bypass")
x.add_argument("--out", required=True)
x.add_argument("--force-unverified", action="store_true", help="apply a patch whose verified flag is false (your own bench-tested bytes only)")
x.add_argument("--i-understand-mon", action="store_true", dest="i_understand_mon", help="proceed although a patch touches the un-recomputable _mon region")
x.set_defaults(f=cmd_patch_apply)
x = sub.add_parser("virginize", help="(bootmode-only) clear EWS/immobiliser data - explains requirements, does not write")
x.set_defaults(f=cmd_virginize)
x = sub.add_parser("dump"); x.add_argument("profile", choices=PROFILES); x.add_argument("--chip"); x.add_argument("--out", required=True); x.set_defaults(f=cmd_dump)
x = sub.add_parser("diff"); x.add_argument("a"); x.add_argument("b"); x.set_defaults(f=cmd_diff)
x = sub.add_parser("maps", help="list the Basic maps of an MS42 or MS43 file"); x.add_argument("file")
x.add_argument("--compare", metavar="STOCK.bin"); x.set_defaults(f=cmd_maps)
x = sub.add_parser("preset", help="apply a built-in performance preset (MS43 or M5.2) to a bin and fix the calibration checksum")
x.add_argument("file"); x.add_argument("--out", required=True); x.set_defaults(f=cmd_preset)
x = sub.add_parser("ident"); x.add_argument("--port", required=True); x.set_defaults(f=cmd_ident)
x = sub.add_parser("live"); x.add_argument("--port", required=True); x.add_argument("--all", action="store_true"); x.set_defaults(f=cmd_live)
x = sub.add_parser("faults"); x.add_argument("--port", required=True); x.add_argument("--prg"); x.add_argument("--english", action="store_true"); x.set_defaults(f=cmd_faults)
x = sub.add_parser("fault-text"); x.add_argument("--prg", required=True); x.add_argument("--english", action="store_true", help="rough word-by-word English gloss, original German in brackets"); x.add_argument("code", type=lambda v: int(v, 0), nargs="+"); x.set_defaults(f=cmd_fault_text)
x = sub.add_parser("hw-lookup"); x.add_argument("--hwnr", required=True, help="your own HWNR.DA2"); x.add_argument("number", nargs="+"); x.set_defaults(f=cmd_hw_lookup)
x = sub.add_parser("faults-clear"); x.add_argument("--port", required=True); x.add_argument("--yes", action="store_true"); x.set_defaults(f=cmd_faults_clear)
x = sub.add_parser("readmem"); x.add_argument("--port", required=True)
x.add_argument("--addr", type=lambda v: int(v, 0), required=True); x.add_argument("--len", type=int, required=True)
x.add_argument("--chunk", type=int, default=32); x.add_argument("--out"); x.set_defaults(f=cmd_readmem)
x = sub.add_parser("eeprom", help="bench serial-EEPROM read/write via the companion programmer firmware")
x.add_argument("action", choices=["read", "write", "ping"]); x.add_argument("--port", required=True)
x.add_argument("--chip", required=True, choices=EE_CHIPS)
x.add_argument("--out"); x.add_argument("--in", dest="infile"); x.add_argument("--yes", action="store_true")
x.set_defaults(f=cmd_eeprom)

# ---- one-time terms acceptance (disclaimer + privacy) ----------------------
ACCEPT_MARK = os.path.join(os.path.expanduser("~"), ".bmw_dme_toolbox_accepted")
TERMS = """
============================================================================
 BMW DME Toolbox v2.0 beta — please read before use (shown once)
============================================================================
DISCLAIMER — USE AT YOUR OWN RISK. This software is provided "AS IS", with no
warranty of any kind. The author and GT Drones accept NO responsibility and NO
liability for any damage or loss, including bricked or non-starting ECUs, a
desynchronised immobiliser (EWS/ISN), damaged chips or hardware, lost or
incorrect data, or vehicle damage. Several features are experimental and
unverified on real hardware. Only work on hardware you own or are authorised to
work on, keep verified backups, and comply with all applicable laws (emissions
and road-legality included).  Full text: DISCLAIMER.md

PRIVACY. This tool processes files locally and does not upload them anywhere.
Files you supply at run time (e.g. .prg / .DA2) are read from your disk only and
are never bundled or transmitted.  Full text: PRIVACY.md
============================================================================
"""

def ensure_accepted():
    if os.path.exists(ACCEPT_MARK) or os.environ.get("ECUTOOL_ACCEPT_TERMS") == "1":
        return
    sys.stderr.write(TERMS)
    if not sys.stdin.isatty():
        sys.exit("Terms not accepted. Run once in a terminal, or set "
                 "ECUTOOL_ACCEPT_TERMS=1, to accept.")
    try:
        resp = input("Type 'accept' to agree and continue (shown once): ").strip().lower()
    except EOFError:
        sys.exit("Not accepted.")
    if resp not in ("accept", "yes", "y"):
        sys.exit("Not accepted. Exiting.")
    try:
        open(ACCEPT_MARK, "w").write("accepted\n")
        sys.stderr.write("Accepted. This notice will not be shown again.\n\n")
    except OSError:
        pass  # can't persist (e.g. read-only home) — will prompt again next time


if __name__ == "__main__":
    args = ap.parse_args()
    ensure_accepted()
    args.f(args)
