#!/usr/bin/env python3
"""Check the BMS46 checksum code and map definitions against BMS46 reads you supply.

    python verify_bms46.py FILE.bin [FILE.bin ...]        256 KB or 32 KB, bytes not swapped

Checksums, for each file:
1. Every stored checksum is compared with the calculated one.
2. Changing one byte in a covered range must change exactly that checksum.
3. Wrecking a stored value and recomputing it must give back the original file.

Maps, for each file:
4. The calibration is searched for map headers without using the definition. What is found must be
   exactly the list in tools/bms46_maps.json: same addresses, same inputs, output and size.
5. Every axis must ascend.

No BMS46 read is bundled with the project. The sources used are in findings/15_BMS46.md.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ecutool as e

SRC = json.loads((ROOT / "tools" / "bms46_maps.json").read_text(encoding="utf-8"))


def scan(d, start, program):
    """Map headers in the calibration: {ECU address: header bytes}, plus the maps whose axis does not ascend."""
    u = lambda a, n: int.from_bytes(d[a - start:a - start + n], "big")
    ram = lambda a: 0xFF8000 <= u(a, 4) < 0xFFA000
    known = {int(m["at"][program][0], 16): m["width"] // 8 for m in SRC["maps"] if program in m["at"]}
    found, bad, a = {}, [], 0x8100
    while a < 0xB800:
        if not (ram(a) and ram(a + 4)):
            a += 2
            continue
        if ram(a + 8):
            n1, n2 = u(a + 12, 1), u(a + 13, 1)
            axes = [[u(a + 14 + i, 1) for i in range(n1)], [u(a + 14 + n1 + i, 1) for i in range(n2)]]
            size, end = 14, a + 14 + n1 + n2 + n1 * n2
        else:
            n, w = u(a + 8, 2), known.get(a, 1)       # the header doesn't say whether values are bytes or words
            axes = [[u(a + 10 + w * i, w) for i in range(n)]]
            size, end = 10, a + 10 + 2 * w * n
        found[a] = bytes(d[a - start:a - start + size]).hex().upper()
        if any(x != sorted(x) for x in axes):
            bad.append(hex(a))
        a = end + (end & 1)
    return found, bad


failed = False
for name in sys.argv[1:]:
    d = Path(name).read_bytes()
    layout = e.bms46_layout(d)
    if not layout or layout[2]:
        print(f"SKIP {name}: not a BMS46 file, or its bytes are swapped")
        continue
    start, ident, _ = layout
    status = e.cs_status(d)
    works = all(stored is not None for _, stored, *_ in status)
    calcs = [x[2] for x in status]
    for i, (blk, _, calc, _) in enumerate(status if works else []):
        for a, b in blk["ranges"]:
            m = bytearray(d)
            m[(a + b) // 2] ^= 1
            works &= [k for k, x in enumerate(e.cs_status(bytes(m))) if x[2] != calcs[k]] == [i]
        m = bytearray(d)
        e.cs_put(m, blk, calc ^ 0x5A5A)
        e.cs_put(m, blk, e.cs_compute(bytes(m), blk))
        works &= m[:blk["at"]] == d[:blk["at"]] and m[blk["at"] + 2:] == d[blk["at"] + 2:]
        works &= e.cs_stored(m, blk) == calc
    program = ident[8:12]
    want = {int(m["at"][program][0], 16): m["at"][program][1] for m in SRC["maps"] if program in m["at"]}
    found, bad = scan(d, start, program)
    in_program = {a: h for a, h in want.items() if a >= 0x10000}
    maps_ok = found == {a: h for a, h in want.items() if a < 0x10000} and not bad
    if start == 0:
        maps_ok &= all(d[a:a + len(h) // 2].hex().upper() == h for a, h in in_program.items())
    failed |= not (works and maps_ok)
    wrong = [b["name"] for b, *_, ok in status if not ok]
    print(f"{'OK  ' if works and maps_ok else 'FAIL'} {ident} {Path(name).name[:48]}: "
          f"{len(status) - len(wrong)} of {len(status)} stored checksums match" + (f" (wrong: {', '.join(wrong)})" if wrong else "")
          + f"; {len(found)} map headers found, {'all as defined' if maps_ok else 'NOT as defined'}" + (f", axes wrong at {bad}" if bad else ""))
sys.exit(failed)
