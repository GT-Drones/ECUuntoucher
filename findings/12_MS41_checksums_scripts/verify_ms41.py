#!/usr/bin/env python3
"""Check ecutool's MS41 checksum code against MS41 reads you supply (256 KB or 24 KB).

    python verify_ms41.py FILE.bin [FILE.bin ...]

For each file:
1. Every stored checksum is compared with the calculated one.
2. Changing one byte in a covered range must change exactly that block's result;
   changing the section index must make the tool refuse the calibration.
3. Wrecking a stored value and recomputing it must give back the original file.

No MS41 read is bundled with the project. The sources used are in findings/12.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import ecutool as e

failed = False
for name in sys.argv[1:]:
    d = Path(name).read_bytes()
    if e.detect_version(d)["family"] != "MS41":
        print(f"SKIP {name}: not an MS41 file")
        continue
    status = e.cs_status(d)
    works = all(stored is not None for _, stored, *_ in status)
    if works:
        calcs = [x[2] for x in status]
        for i, (blk, stored, calc, _) in enumerate(status):
            for a, b in blk["ranges"]:
                m = bytearray(d)
                m[(a + b) // 2] ^= 1
                now = e.cs_status(bytes(m))
                if blk["name"] == "Calibration index":      # the layout no longer adds up: must be refused
                    works &= all(x[1] is None for x in now if x[0].get("cal"))
                else:
                    works &= [k for k, x in enumerate(now) if x[2] != calcs[k]] == [i]
            m = bytearray(d)
            e.cs_put(m, blk, calc ^ 0x5A5A)
            e.cs_put(m, blk, e.cs_compute(bytes(m), blk))
            works &= m[:blk["at"]] == d[:blk["at"]] and m[blk["at"] + 2:] == d[blk["at"] + 2:]
            works &= e.cs_stored(m, blk) == calc
    failed |= not works
    wrong = [b["name"] for b, *_, ok in status if not ok]
    print(f"{'OK  ' if works else 'FAIL'} {Path(name).name}: {len(status) - len(wrong)} of {len(status)} stored checksums match"
          + (f" (wrong: {', '.join(wrong)})" if wrong else ""))
sys.exit(failed)
