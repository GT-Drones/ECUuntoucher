#!/usr/bin/env python3
"""Build the stock MS42 and MS43 map definitions in xdf/ from the ms4x-net ones.

    python build_ms4x_xdf.py MS42_DEFINITIONS_DIR MS43_DEFINITIONS_DIR OUT_DIR

The directories are "definitions" in https://github.com/ms4x-net/ms42 and .../ms43 (GPL-3.0).
Changed from the source: the header says where the file comes from, and in 430037 two axes
sat one byte too low. How they were checked is in findings/21_more_definitions.md.
"""
import gzip
import re
import sys
from pathlib import Path

MS43 = "MS43_{sw}_64kb_v1.16", "Siemens_MS43_MS{sw}_ENG_64K_v1.16.xdf"
FILES = [("MS42", "MS42_0110C6_32kb_v1.3", "Siemens_MS42_0110C6_ENG_32K_v1.3.xdf", "0110C6")]
FILES += [("MS43", MS43[0].format(sw=s), MS43[1].format(sw=s), s) for s in ("430037", "430055", "430056", "430064", "430066", "430069")]
# {software: {title: (address in the source, right address)}}: the point count in front of the axis shows it
MOVED = {"430037": {"ldp_ftl__t_rough_leak_test": (0x477D, 0x477E), "ldp_vs__amp_raw_cor": (0x4205, 0x4206)}}


def move(text, title, old, new):
    """Correct an axis table and every table axis that names the same address."""
    at = re.compile(rf'(mmedaddress=")0x0*{old:X}(")', re.I)
    if f"<title>{title}</title>" not in text or not at.search(text):
        raise SystemExit(f"{title} is not at 0x{old:X} in this source file")
    return at.sub(rf"\g<1>0x{new:X}\2", text)


def main():
    dirs = {"MS42": Path(sys.argv[1]), "MS43": Path(sys.argv[2])}
    out = Path(sys.argv[3])
    for ecu, name, source, sw in FILES:
        text = (dirs[ecu] / source).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
        for title, (old, new) in MOVED.get(sw, {}).items():
            text = move(text, title, old, new)
        note = (f"<!-- {source} from https://github.com/ms4x-net/{ecu.lower()}, licence GPL-3.0 (LICENSE-GPL-3.0.txt). "
                f"Modified 2026-12 by tools/build_ms4x_xdf.py in GT-Drones/ECUuntoucher: this note"
                f"{', and two axis addresses corrected' if sw in MOVED else ''}. -->\n")
        text, n = re.subn(r"(<XDFFORMAT\b)", lambda m: note + m[1], text, count=1)
        if not n:
            raise SystemExit(f"{source} is not an XDF")
        (out / f"{name}.xdf.gz").write_bytes(gzip.compress(text.encode("utf-8"), 9, mtime=0))
        print(f"{name}: {len(re.findall('<XDF(?:TABLE|CONSTANT|FLAG)[ >]', text))} items")


if __name__ == "__main__":
    main()
