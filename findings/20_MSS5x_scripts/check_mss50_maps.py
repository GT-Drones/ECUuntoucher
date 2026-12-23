#!/usr/bin/env python3
"""Check tools/mss50_maps.json on an MSS50 read you supply (32 KB calibration file or 512 KB full read).

    python check_mss50_maps.py FILE.bin

Every axis must rise from its first to its last value, and every map value must lie inside the limits in the definition.
Prints the range of each map, so that it can also be judged by eye.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ecutool as e

SPEC = json.loads((ROOT / "tools" / "mss50_maps.json").read_text(encoding="utf-8"))
d = Path(sys.argv[1]).read_bytes()
m = e.mss_layout(d)
if not m or m["type"] != "MSS50":
    sys.exit("Not an MSS50 file in a known layout.")
cal = b"".join(d[m["cal"][cpu]:m["cal"][cpu] + 0x4000] for cpu in ("Slave", "Master"))
print(f"MSS50 version {m['version']}, calibration {m['id']}")


def read(at, count, bits, signed=False):
    at, size = int(at, 16), bits // 8
    return [int.from_bytes(cal[at + i * size:at + (i + 1) * size], "big", signed=signed) for i in range(count)]


def scale(eq, x):
    """The definition's equations are X, X/n or X*n."""
    return x / float(eq[2:]) if eq.startswith("X/") else x * float(eq[2:]) if eq.startswith("X*") else x


bad = 0
for t in SPEC["tables"]:
    axes = {a: read(t[a]["at"], t[a]["count"], t[a]["bits"]) for a in "xy" if a in t}
    cells = len(axes["x"]) * len(axes.get("y", [0]))
    z = [scale(t["z"]["eq"], v) for v in read(t["at"], cells, t["bits"], bool(t["signed"]))]
    ok = all(p < q for v in axes.values() for p, q in zip(v, v[1:])) and t["z"]["min"] <= min(z) and max(z) <= t["z"]["max"]
    bad += not ok
    print(f"{'OK  ' if ok else 'FAIL'} {t['title']}: {' x '.join(str(len(v)) for v in axes.values())}, {min(z):g} to {max(z):g} {t['z']['unit']}")
for c in SPEC["constants"]:
    print(f"     {c['title']}: {scale(c['eq'], read(c['at'], 1, c['bits'])[0]):g} {c['unit']}")
print(f"{len(SPEC['tables']) - bad} of {len(SPEC['tables'])} maps fit")
sys.exit(bool(bad))
