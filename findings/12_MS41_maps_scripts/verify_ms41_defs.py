#!/usr/bin/env python3
"""Check the built-in MS41 map definitions against MS41 reads you supply (256 KB or 24 KB).

    python verify_ms41_defs.py FILE.bin [FILE.bin ...]

An MS41 calibration stores the address of each axis in front of its table, and the number of
points in front of each axis. For each file this picks the definition by the file's software
number and requires every table's stored axis addresses and point counts to match it. As a
control, the other definitions are tried too; they must not match.
"""
import gzip
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ecutool as e


def tables(path):
    """[(table address, [(axis address, bytes per point, points), ...]), ...] for tables with stored axes."""
    out = []
    for t in ET.fromstring(gzip.decompress(path.read_bytes())).findall("XDFTABLE"):
        ax = {a.get("id"): a for a in t.findall("XDFAXIS")}
        emb = {k: a.find("EMBEDDEDDATA") for k, a in ax.items()}
        axes = [(int(emb[k].get("mmedaddress"), 16), int(emb[k].get("mmedelementsizebits")) // 8, int(ax[k].findtext("indexcount")))
                for k in "xy" if emb[k].get("mmedaddress")]
        if axes:
            out.append((int(emb["z"].get("mmedaddress"), 16), axes))
    return out


def matching(cal, tabs):
    def word(a):
        return cal[a] | cal[a + 1] << 8
    good = 0
    for z, axes in tabs:
        good += all(word(z - 2 * (len(axes) - i)) == a - n and int.from_bytes(cal[a - n:a], "little") == count
                    for i, (a, n, count) in enumerate(axes))
    return good


defs = {p.name.split("_")[1]: tables(p) for p in sorted((ROOT / "xdf").glob("MS41.*.xdf.gz"))}
failed = False
for name in sys.argv[1:]:
    d = Path(name).read_bytes()
    layout = e.ms41_layout(d)
    if not layout:
        print(f"SKIP {name}: not an MS41 file")
        continue
    base = layout[0] ^ layout[1]
    cal = d[base:base + 0x4000]              # every definition stays below +0x4000
    sw = cal[12:16].decode("ascii", "replace")
    if sw not in defs:
        print(f"SKIP {Path(name).name}: no definition for software {sw}")
        continue
    good = matching(cal, defs[sw])
    others = max(matching(cal, t) for k, t in defs.items() if k != sw)
    ok = good == len(defs[sw]) and others < good / 2
    failed |= not ok
    print(f"{'OK  ' if ok else 'FAIL'} {Path(name).name}: software {sw}, {good} of {len(defs[sw])} tables match; best other definition {others}")
sys.exit(failed)
