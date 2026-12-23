#!/usr/bin/env python3
"""Build xdf/MSS52_1601_kmalinich.xdf.gz from mss52.xdf in https://github.com/kmalinich/MSS52-XDF (MIT).

    python build_mss52_xdf.py mss52.xdf OUT_DIR

The source holds a few control characters that XML does not allow; those are taken out. The
licence text goes into the file as a comment, because the MIT licence asks for it.
"""
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main():
    source = Path(sys.argv[1])
    text = source.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    text = re.sub(r"&#0*(?:[0-8]|1[124-9]|2\d|3[01]);", "", text)
    licence = (source.parent / "LICENSE").read_text().strip()
    note = (f"<!-- mss52.xdf from https://github.com/kmalinich/MSS52-XDF. Modified 2026-12 by tools/build_mss52_xdf.py in "
            f"GT-Drones/ECUuntoucher: invalid control characters removed, this note added.\n\n{licence.replace('--', '- -')}\n-->\n")
    text = text.replace("<XDFFORMAT", note + "<XDFFORMAT", 1)
    ET.fromstring(text)
    (Path(sys.argv[2]) / "MSS52_1601_kmalinich.xdf.gz").write_bytes(gzip.compress(text.encode("utf-8"), 9, mtime=0))


if __name__ == "__main__":
    main()
