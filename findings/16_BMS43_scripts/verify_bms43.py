#!/usr/bin/env python3
"""Check the BMS43 checksum rule and the built-in map definition on 128 KB reads you supply.

    python verify_bms43.py FILE.bin [FILE.bin ...]

For each file: every stored checksum must equal the calculated one, one changed byte at the start and
end of each covered range must break it, and every map in the definition must have its header in
the file. The program must also hold the address of every map, except the few listed in UNUSED.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ecutool as e

UNUSED = {0x2146, 0x2BEC, 0x30C0}      # the program holds 0x2146 as a 16-bit address; no use of the other two was found
MAPS = json.loads((ROOT / "tools" / "bms43_maps.json").read_text(encoding="utf-8"))["maps"]

failed = False
for name in sys.argv[1:]:
    d = Path(name).read_bytes()
    v = e.detect_version(d)
    if v["family"] != "BMS43" or v["swapped"]:
        print(f"SKIP {Path(name).name}: not a BMS43 read, or its bytes are swapped")
        continue
    ok, sums = True, []
    for blk, stored, calc, good in e.cs_status(d):
        sums.append(f"{blk['name']} {stored:04X}" + ("" if good else f" (should be {calc:04X})"))
        ok &= good
        for a, b in blk["ranges"]:
            for at in (a, b):
                x = bytearray(d)
                x[at] ^= 1
                ok &= e.cs_compute(bytes(x), blk) != calc
    found = 0
    for m in MAPS:
        at, head = int(m["at"]["BE00"][0], 16), bytes.fromhex(m["at"]["BE00"][1])
        n1 = head[-2] if "y" in m else int.from_bytes(head[-2:], "big")
        size = m["width"] // 8
        points = [int.from_bytes(d[at + len(head) + i * size:][:size], "big") for i in range(n1)]
        good = d[at:at + len(head)] == head and points == sorted(set(points))
        good &= at in UNUSED or at.to_bytes(4, "big") in d[0x4900:0x17B56]
        found += good
    ok &= found == len(MAPS)
    failed |= not ok
    print(f"{'OK  ' if ok else 'FAIL'} {v['cal_ver']} Bosch {v['bosch']} BMW {v['ident']}: {', '.join(sums)}; {found} of {len(MAPS)} maps in place  {Path(name).name}")
sys.exit(failed)
