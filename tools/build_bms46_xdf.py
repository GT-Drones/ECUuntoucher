#!/usr/bin/env python3
"""Build the BMS43 and BMS46 (M43) map definitions in xdf/ from bms43_maps.json and bms46_maps.json.

    python tools/build_bms46_xdf.py [OUT_DIR]

The JSON files hold, for every map, its name, scalings and the place it has in each known
program: [address, header]. The header is what the ECU itself stores in front of the map
(RAM addresses of the inputs and the output, then the size), so it says how large the map is, and the
page uses it to check that a file matches. All addresses are ECU addresses, which are also the file
offsets of a full read. findings/15_BMS46.md and findings/16_BMS43.md say where the names come from and what was checked.
"""
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREDIT = ("Names: BMS46-Wiki, (c) 2025 Bartek0x00, and bms46-wiki, (c) 2026 emdzej, both MIT; see LICENSE-BMS46.txt.")
BMS46_NOTE = ("Addresses are file offsets in a 256 KB read. For a 32 KB read set the base offset to subtract 0x8010 or 0x8000 "
              "(findings/15_BMS46.md); the toolbox page does this itself. " + CREDIT)
BMS43_NOTE = ("Addresses are file offsets in a 128 KB read. Maps were named by comparing them with BMS46 (findings/16_BMS43.md). " + CREDIT)
BMS43 = ("BMS43_BE00", "BMS43, program 01118300BE00")
VERSIONS = {   # characters 9-12 of the software ID: (file name, title)
    "F000": ("BMS46_F000_1430940", "BMS46, program 01119700F000 (1430940)"),
    "EF00": ("BMS46_EF00_1430186", "BMS46, program 01119700EF00 (1430186)"),
    "D100": ("BMS46_D100_1430633", "BMS46, program 01119700D100 (1430633)"),
}


def num(v):
    return f"{v:.10f}".rstrip("0").rstrip(".")


def equation(factor, offset):
    eq = "X" if factor == 1 else f"X*{num(factor)}"
    return eq + (f"+{num(offset)}" if offset > 0 else f"-{num(-offset)}" if offset < 0 else "")


def decimals(factor):
    return 0 if factor == int(factor) else 3 if factor < 0.01 else 2


def sub(parent, tag, text=None, **attrs):
    e = ET.SubElement(parent, tag, attrs)
    e.text = text
    return e


def axis(table, name, scale, addr, count, bits, rows=None, cols=None):
    label, factor, offset, unit = scale
    ax = sub(table, "XDFAXIS", id=name, uniqueid="0x0")
    data = {"mmedaddress": f"0x{addr:X}", "mmedelementsizebits": str(bits)}
    if rows:
        data.update(mmedrowcount=str(rows), mmedcolcount=str(cols))
    sub(ax, "EMBEDDEDDATA", **data)
    sub(ax, "units", unit if rows else f"{label} [{unit}]" if unit else label)
    if not rows:
        sub(ax, "indexcount", str(count))
    sub(ax, "decimalpl", str(decimals(factor)))
    if rows:
        sub(ax, "min", num(offset))
        sub(ax, "max", num((2 ** bits - 1) * factor + offset))
    sub(sub(ax, "MATH", equation=equation(factor, offset)), "VAR", id="X")


def add_table(root, uid, m, category, addr, header):
    raw, size, two = bytes.fromhex(header), m["width"] // 8, "y" in m
    # The header ends with one count byte per axis, or one 16-bit count. x is the first axis in the file. With two axes it runs down and the second across.
    n1, n2 = (raw[-2], raw[-1]) if two else (int.from_bytes(raw[-2:], "big"), 1)
    ax1 = addr + len(raw)
    ax2 = ax1 + n1 * size
    data = ax2 + (n2 * size if two else 0)
    t = sub(root, "XDFTABLE", uniqueid=f"0x{uid:X}", flags="0x0")
    sub(t, "title", m["name"])
    notes = [m["desc"], "The name is a guess." if m.get("confidence") == "low" else
             "The name is likely, not certain." if m.get("confidence") == "medium" else "", f"Output: {m['z'][0]}."]
    sub(t, "description", " ".join(x if x.endswith(".") else x + "." for x in notes if x))
    sub(t, "CATEGORYMEM", index="0", category=str(category))
    sub(t, "MAPHEADER", address=f"0x{addr:X}", bytes=header)
    if two:
        axis(t, "x", m["y"], ax2, n2, m["width"])
        axis(t, "y", m["x"], ax1, n1, m["width"])
        axis(t, "z", m["z"], data, 0, m["width"], n1, n2)
    else:
        axis(t, "x", m["x"], ax1, n1, m["width"])
        y = sub(t, "XDFAXIS", id="y", uniqueid="0x0")
        sub(y, "EMBEDDEDDATA", mmedelementsizebits="8")
        sub(y, "indexcount", "1")
        sub(y, "LABEL", index="0", value=m["z"][3] or "value")
        sub(sub(y, "MATH", equation="X"), "VAR", id="X")
        axis(t, "z", m["z"], data, 0, m["width"], 1, n1)


def add_constant(root, uid, c, category, addr):
    e = sub(root, "XDFCONSTANT", uniqueid=f"0x{uid:X}", flags="0x0")
    sub(e, "title", c["name"])
    sub(e, "description", c["desc"])
    sub(e, "CATEGORYMEM", index="0", category=str(category))
    sub(e, "EMBEDDEDDATA", mmedaddress=f"0x{addr:X}", mmedelementsizebits="8")
    sub(e, "units", c["unit"])
    sub(e, "decimalpl", str(c["decimals"]))
    sub(sub(e, "MATH", equation=c["equation"]), "VAR", id="X")


def build(program, src, title, note, size):
    items = [i for i in src["maps"] + src["constants"] if program in i["at"]]
    cats = sorted({i["category"] for i in items})
    root = ET.Element("XDFFORMAT", version="1.60")
    head = sub(root, "XDFHEADER")
    sub(head, "flags", "0x1")
    sub(head, "deftitle", title)
    sub(head, "description", note)
    sub(head, "BASEOFFSET", offset="0", subtract="0")
    sub(head, "DEFAULTS", datasizeinbits="8", sigdigits="2", outputtype="1", signed="0", lsbfirst="0", float="0")
    sub(head, "REGION", type="0xFFFFFFFF", startaddress="0x0", size=f"0x{size:X}", regionflags="0x0", name="Binary File", desc="")
    for i, c in enumerate(cats):
        sub(head, "CATEGORY", index=f"0x{i:X}", name=c)
    for uid, i in enumerate(items, 0x100):
        cat = cats.index(i["category"]) + 1
        if "equation" in i:
            add_constant(root, uid, i, cat, int(i["at"][program], 16))
        else:
            add_table(root, uid, i, cat, int(i["at"][program][0], 16), i["at"][program][1])
    return root, len(items)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "xdf"
    bms43, bms46 = (json.loads((ROOT / "tools" / f"{n}_maps.json").read_text(encoding="utf-8")) for n in ("bms43", "bms46"))
    jobs = [(p, bms46, name, title, BMS46_NOTE, 0x40000) for p, (name, title) in VERSIONS.items()]
    for program, src, name, title, note, size in jobs + [("BE00", bms43, *BMS43, BMS43_NOTE, 0x20000)]:
        root, n = build(program, src, title, note, size)
        ET.indent(root, " ")
        data = b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="utf-8") + b"\n"
        (out / f"{name}.xdf.gz").write_bytes(gzip.compress(data, 9, mtime=0))
        print(f"{name}: {n} items")


if __name__ == "__main__":
    main()
