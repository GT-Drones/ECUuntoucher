#!/usr/bin/env python3
"""Check ecutool's M5.2 checksum code against every clean M5.2 read in dumps/.

1. Every stored checksum must be reproduced.
2. Changing one byte in a covered range must break exactly that block.
3. Wrecking a stored value and recomputing it must give back the stock file.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ecutool as e

READS = ["EU_m5.2_fullread", "USA_z3_1.9L_fullread", "EU_318ti_Compact_partial", "Z3_roadster_1.9_hw40_partial"]
failed = False
for name in READS:
    d = (ROOT / "dumps" / f"{name}.bin").read_bytes()
    status = e.cs_status(d)
    names = [b["name"] for b, *_ in status]
    ok = all(x[3] for x in status) and ("Program" in names) == (len(d) == e.M52_FULL)
    for blk, stored, _, _ in status:
        if blk.get("read_only"):
            continue
        for a, b in blk["ranges"]:
            m = bytearray(d)
            m[(a + b) // 2] ^= 1
            ok &= [x[0]["name"] for x in e.cs_status(bytes(m)) if not x[3]] == [blk["name"]]
        m = bytearray(d)
        e.cs_put(m, blk, stored ^ 0x5A5A)
        e.cs_put(m, blk, e.cs_compute(bytes(m), blk))
        ok &= bytes(m) == d
    print(f"{'OK  ' if ok else 'FAIL'} {name}: " + ", ".join(f"{b['name']} 0x{s or 0:04X}" for b, s, *_ in status))
    failed |= not ok
sys.exit(failed)
