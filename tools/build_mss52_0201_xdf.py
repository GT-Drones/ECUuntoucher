#!/usr/bin/env python3
"""Build xdf/MSS52_0201.xdf.gz from tools/mss52_0201_maps.json (findings/21)."""
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPS = json.loads((ROOT / "tools/mss52_0201_maps.json").read_text(encoding="utf-8"))["maps"]
CATEGORIES = sorted({m["category"] for m in MAPS})


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def axis(name, a, count, size=""):
    flags = ' mmedtypeflags="0x01"' if a["signed"] else ""
    return (f'    <XDFAXIS id="{name}">\n      <EMBEDDEDDATA{flags} mmedaddress="{a["addr"]}" mmedelementsizebits="{a["bits"]}"{size} />\n'
            f'      <units>{esc(a["unit"])}</units>\n      <indexcount>{count}</indexcount>\n      <decimalpl>2</decimalpl>\n'
            f'      <MATH equation="{esc(a["equation"])}"><VAR id="X" /></MATH>\n    </XDFAXIS>\n')


def table(uid, m):
    curve = "z" not in m                                    # a curve is shown as one column of values over its x axis
    rows, cols = (m["y"]["n"], 1) if curve else (m["rows"], m["cols"])
    size = f' mmedrowcount="{rows}" mmedcolcount="{cols}"'
    return (f'  <XDFTABLE uniqueid="0x{uid:X}" flags="0x0">\n    <title>{esc(m["title"])}</title>\n'
            f'    <description>BMW label: {esc(m["label"])}</description>\n'
            f'    <CATEGORYMEM index="0" category="{CATEGORIES.index(m["category"]) + 1}" />\n'
            + ('    <XDFAXIS id="x">\n      <indexcount>1</indexcount>\n      <LABEL index="0" value="Value" />\n    </XDFAXIS>\n' + axis("y", m["x"], rows)
               if curve else axis("x", m["x"], cols) + axis("y", m["y"], rows))
            + axis("z", m["y"] if curve else m["z"], rows * cols, size) + "  </XDFTABLE>\n")


def main():
    cats = "".join(f'    <CATEGORY index="0x{i:X}" name="{esc(c)}" />\n' for i, c in enumerate(CATEGORIES))
    xml = ('<!-- Built by tools/build_mss52_0201_xdf.py. English map names partly from kmalinich/MSS52-XDF, Copyright (c) 2019 Ken Malinich, MIT licence (text in MSS52_1601_kmalinich.xdf.gz). -->\n'
           '<XDFFORMAT version="1.70">\n  <XDFHEADER>\n    <flags>0x1</flags>\n    <deftitle>Siemens MSS52 0201 (211321000201D424)</deftitle>\n'
           '    <description>Maps placed on one real full read (findings/21).</description>\n    <author>ECUuntoucher</author>\n'
           '    <BASEOFFSET offset="0" subtract="0" />\n    <DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="0" float="0" />\n'
           '    <REGION type="0xFFFFFFFF" startaddress="0x0" size="0x8000" regioncolor="0x0" regionflags="0x0" name="Calibration" desc="Slave 16 KB, master 16 KB" />\n'
           + cats + "  </XDFHEADER>\n" + "".join(table(0x5001 + i, m) for i, m in enumerate(MAPS)) + "</XDFFORMAT>\n")
    (ROOT / "xdf/MSS52_0201.xdf.gz").write_bytes(gzip.compress(xml.encode("utf-8"), 9, mtime=0))
    print(f"wrote xdf/MSS52_0201.xdf.gz: {len(MAPS)} items")


if __name__ == "__main__":
    main()
