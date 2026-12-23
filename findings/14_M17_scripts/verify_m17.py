#!/usr/bin/env python3
"""Check the M1.7 checksum rule and the built-in M1.7 map definitions on reads you supply (32 KB, or 64 KB for 0261203660).

    python verify_m17.py FILE.bin [FILE.bin ...]

For each file: the stored checksum must equal the calculated one, and one changed byte in any
covered region must break it. If the software has a definition, every map in it must have the
stored axis inputs and point counts in front of it. As a control the other definitions are tried
too: only those for a software with the same map addresses may fit completely.
"""
import gzip
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ecutool as e


def maps(path):
    """[[(address of the steps, input, count, breakpoints), ...] per map] of a definition."""
    out = []
    for t in ET.fromstring(gzip.decompress(path.read_bytes())).findall("XDFTABLE"):
        ax = [(int(b.get("address"), 16), int(b.get("input"), 16), int(b.get("count"))) for b in t.iter("BOSCHAXIS")]
        if ax:
            out.append(ax)
    return out


def matching(d, tabs):
    good = 0
    for axes in tabs:
        good += all(d[at - 2] == src and d[at - 1] == n and sum(d[at:at + n]) <= 256 for at, src, n in axes)
    return good


defs = {p.name.split("_")[2][:10]: maps(p) for p in sorted((ROOT / "xdf").glob("M1.7_*.xdf.gz"))}
failed = False
for name in sys.argv[1:]:
    d, short = Path(name).read_bytes(), Path(name).name
    m = e.m17_ident(d)
    if not m:
        print(f"SKIP {short}: not an M1.x read")
        continue
    blk, stored, calc, ok = e.cs_status(d)[0]
    if not blk["layout_ok"]:
        print(f"SKIP {short}: {m['hw']} {m['sw']} does not use this checksum rule, so the tool leaves it alone")
        continue
    line = f"{m['type']} {m['hw']} {m['sw']}: stored 0x{stored:04X}, calculated 0x{calc:04X}"
    if ok:
        for at in (0x0000, 0x1EFF, 0x2000, 0x5000, 0x7FFF) if len(d) == 0x8000 else (0x2000, 0x5000, 0xFEFF):
            x = bytearray(d)
            x[at] ^= 1
            ok &= not e.cs_status(bytes(x))[0][3]
        for at in (blk["at"] + 2, len(d) - 1 if len(d) > 0x8000 else 0x1FFF):                # the label and coding are not covered
            x = bytearray(d)
            x[at] ^= 1
            ok &= e.cs_compute(bytes(x), blk) == calc
    if m["sw"] in defs:
        mine = defs[m["sw"]]
        good, total = matching(d, mine), len(mine)
        others = {k: matching(d, t) / len(t) for k, t in defs.items() if t != mine}
        same = [k for k, t in defs.items() if t == mine and k != m["sw"]]
        ok &= good == total and max(others.values()) < 1
        line += f"; {good} of {total} maps fit, other layouts at most {max(others.values()):.0%}"
        line += f", same addresses as {', '.join(same)}" if same else ""
    failed |= not ok
    print(f"{'OK  ' if ok else 'FAIL'} {line}  {short}")
sys.exit(failed)
