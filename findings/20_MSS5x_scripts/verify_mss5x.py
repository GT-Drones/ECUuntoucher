#!/usr/bin/env python3
"""Check the MSS5x checksum rules on MSS50, MSS52, MSS54, MSS54HP and CSL files you supply.

    python verify_mss5x.py FILE.bin [FILE.bin ...]

Takes 32 and 64 KB calibration files and 512 KB and 1 MB full reads (both processors). For each file every
stored checksum must equal the calculated one, and changing one byte at either end or in the middle of any
covered range must break it. A full read must also give the same calibration checksums as the calibration
file cut out of it. Identical files are counted once.
"""
import hashlib
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ecutool as e

seen, totals, failed = {}, Counter(), False
for name in sys.argv[1:]:
    d, short = Path(name).read_bytes(), Path(name).name
    digest = hashlib.sha256(d).hexdigest()
    if digest in seen:
        print(f"SAME {short}: identical to {seen[digest]}")
        continue
    seen[digest] = short
    m = e.mss_layout(d)
    if not m:
        print(f"SKIP {short}: not an MSS5x file in a known layout")
        continue
    status, caught = e.cs_status(d), True
    for blk, stored, calc, _ in status:
        if stored is None:
            continue
        for a, b in blk["ranges"]:
            for at in {a, (a + b) // 2, b}:
                x = bytearray(d)
                x[at] ^= 1
                caught &= e.cs_compute(bytes(x), blk) != calc
    same = True
    if m["full"]:
        size = 0x8000 if m["hp"] else 0x4000
        part = b"".join(d[m["cal"][cpu]:m["cal"][cpu] + size] for cpu in ("Slave", "Master"))
        same = [x[2] for x in e.cs_status(part)] == [x[2] for x in status if x[0].get("cal")]
    wrong = [f"{blk['name']} {stored:04X} should be {calc:04X}" if stored is not None else f"{blk['name']} not located"
             for blk, stored, calc, ok in status if not ok]
    good = not wrong and caught and same
    failed |= not good
    totals[f"{m['type']}{' CSL' if m['csl'] else ''} {'full read' if m['full'] else 'calibration file'}, {'all match' if good else 'mismatch'}"] += 1
    print(f"{'OK  ' if good else 'FAIL'} {m['type']} {m['id']}{'' if m['type'] == 'MSS50' else ' CVN ' + e.mss_cvn(d)}: {len(status) - len(wrong)} of {len(status)} match"
          + (f" ({'; '.join(wrong)})" if wrong else "") + ("" if caught else "; a changed byte went unnoticed")
          + ("" if same else "; the cut-out calibration gives other checksums") + f"  {short}")
for k, n in sorted(totals.items()):
    print(f"{n:4} {k}")
sys.exit(failed)
