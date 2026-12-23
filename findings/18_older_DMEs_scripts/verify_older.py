#!/usr/bin/env python3
"""Check the checksum rules and built-in definitions for the older DMEs on reads you supply.

    python verify_older.py FILE.bin [FILE.bin ...]

Covers Bosch Motronic M1.x (32 KB), M3.x (32 or 64 KB) and Siemens MS40 (64 KB). For each file every
stored checksum must equal the calculated one, and changing one byte in any covered range must break it.
If the software has a definition, every map in it must have the stored axis inputs and point counts, and
definitions for other software are tried as a control.
"""
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ecutool as e


def maps(path):
    """[[(address of the steps, input, count), ...] per map] of a definition."""
    out = []
    for t in ET.fromstring(gzip.decompress(path.read_bytes())).findall("XDFTABLE"):
        ax = [(int(b.get("address"), 16), int(b.get("input"), 16), int(b.get("count"))) for b in t.iter("BOSCHAXIS")]
        if ax:
            out.append(ax)
    return out


def matching(d, tabs):
    return sum(all(at + n <= len(d) and d[at - 2] == src and d[at - 1] == n and sum(d[at:at + n]) <= 256 for at, src, n in axes)
               for axes in tabs)


index = json.loads((ROOT / "xdf" / "index.json").read_text(encoding="utf-8"))
defs = {x.get("m17") or x.get("m3"): maps(ROOT / "xdf" / x["file"]) for x in index if x.get("m17") or x.get("m3")}
failed = False
for name in sys.argv[1:]:
    d, short = e.one_copy(Path(name).read_bytes()), Path(name).name
    v = e.detect_version(d)
    if v["family"] not in ("M1.7", "M3.x", "MS40"):
        print(f"SKIP {short}: not an M1.x, M3.x or MS40 read")
        continue
    st = e.cs_status(d)
    if not all(b["layout_ok"] for b, *_ in st):
        print(f"SKIP {short}: {v['ident']} does not use a known rule, so the tool leaves it alone")
        continue
    ok = all(x[3] for x in st)
    line = f"{v['ident']} {v['cal_ver']}: {sum(x[3] for x in st)} of {len(st)} checksums match"
    if ok:
        for i, (blk, *_) in enumerate(st):
            for a, b in blk["ranges"]:
                for at in {a, (a + b) // 2, b}:
                    x = bytearray(d)
                    x[at] ^= 1
                    ok &= e.cs_compute(bytes(x), blk) != st[i][1]
    if v["cal_ver"] in defs:
        mine = defs[v["cal_ver"]]
        good = matching(d, mine)
        others = [matching(d, t) / len(t) for t in defs.values() if t != mine]
        ok &= good == len(mine) and max(others) < 1
        line += f"; {good} of {len(mine)} maps fit, other layouts at most {max(others):.0%}"
    failed |= not ok
    print(f"{'OK  ' if ok else 'FAIL'} {line}  {short}")
sys.exit(failed)
