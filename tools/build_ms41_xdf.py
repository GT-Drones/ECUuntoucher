#!/usr/bin/env python3
"""Build the MS41 map definitions in xdf/ from the ms4x-net definition of software 1429861.

    python build_ms41_xdf.py Siemens_MS41_1429861_ENG_24K_v1.0.xdf OUT_DIR

The source file (GPL-3.0, https://github.com/ms4x-net/ms41) covers one software version.
ms41_layouts.json says where the same items sit in the others: "shifts" lists [address in
0641, offset to add from there on], "absent" the items that version does not have, and
"unread" the constants its program never reads. How it was worked out and checked is in
findings/12_MS41_maps.md. The layouts of 0643, 0659 and 0985 come from the addresses in
https://github.com/Diolum/Siemens-MS41-definitive-definitions, without a real file to check them on.

Also changed from the source: linked axes carry their own scaling, so a viewer that does not
follow TunerPro links shows real units; eight engine speed limits had the value range of a
vehicle speed; two tables of bytes were marked as floating point.
"""
import copy
import gzip
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

VERSIONS = {   # first four digits of the software ID in the calibration: (file name, title)
    "0641": ("MS41.0_0641_1429861", "MS41.0, software 0641 (1429861)"),
    "0643": ("MS41.0_0643", "MS41.0, software 0643"),
    "0659": ("MS41.0_0659", "MS41.0, software 0659"),
    "0941": ("MS41.1_0941_1432402", "MS41.1, software 0941 (1432402)"),
    "0942": ("MS41.1_0942_1430144", "MS41.1, software 0942 (1430144)"),
    "0960": ("MS41.1_0960_1437806", "MS41.1, software 0960 (1437806)"),
    "0985": ("MS41.1_0985", "MS41.1, software 0985"),
    "0912": ("MS41.2_0912_1406464", "MS41.2, software 0912 (1406464)"),
}
UNCHECKED = {"0643", "0659", "0985"}
# MS41.2 replaces two rev limit constants and one VANOS table by tables over vehicle speed.
# (title, description, address, address of the rpm axis or None); the other axis is vehicle speed.
# Addresses and gearbox assignment: Diolum/Siemens-MS41-definitive-definitions; the axis pointers match real files.
SPEED_AXIS = ("ldpm_vs__n_max", 0x1382, 5)
M_TABLES = [
    ("id_n_max_at__vs", "Engine speed limit over vehicle speed, automatic gearbox (c_n_max in other versions)", 0x193E, None),
    ("id_n_max_max_at__vs", "Maximum engine speed limit over vehicle speed, automatic gearbox (c_n_max_max in other versions)", 0x1946, None),
    ("id_n_max_max_mt__vs", "Maximum engine speed limit over vehicle speed, manual gearbox (c_n_max_max in other versions)", 0x194E, None),
    ("id_n_max_mt__vs", "Engine speed limit over vehicle speed, manual gearbox (c_n_max in other versions)", 0x1956, None),
    ("id_ivvt_n_fl_at__n__vs", "VANOS switching at full load over engine speed and vehicle speed, automatic gearbox (1 = on)", 0x19CC, 0x14C3),
    ("id_ivvt_n_fl_mt__n__vs", "VANOS switching at full load over engine speed and vehicle speed, manual gearbox (1 = on)", 0x19F4, 0x14C3),
]


def z_of(item):
    return item if item.tag == "XDFCONSTANT" else item.find("XDFAXIS[@id='z']")


def address(holder):
    a = holder.find("EMBEDDEDDATA").get("mmedaddress")
    return None if a is None else int(a, 16)


def set_text(el, tag, text):
    k = el.find(tag)
    if k is None:
        k = ET.SubElement(el, tag)
    k.text = text


def link_axes(root):
    """Give every linked axis the address, size, sign, units and scaling of the axis table it points to."""
    by_id = {t.get("uniqueid").lower(): t for t in root.findall("XDFTABLE")}
    for t in root.findall("XDFTABLE"):
        for ax in t.findall("XDFAXIS"):
            link = ax.find("embedinfo")
            if link is None:
                continue
            src = z_of(by_id[link.get("linkobjid").lower()])
            for tag in ("EMBEDDEDDATA", "MATH"):
                i = list(ax).index(ax.find(tag))
                ax.remove(ax[i])
                ax.insert(i, copy.deepcopy(src.find(tag)))
            e = ax.find("EMBEDDEDDATA")
            for k in ("mmedrowcount", "mmedcolcount"):
                e.attrib.pop(k, None)
            if src.findtext("units"):
                set_text(ax, "units", src.findtext("units"))


def fix_source(root):
    for m in root.iter("MATH"):
        m.set("equation", " ".join(m.get("equation").split()))
    for item in root:
        if item.tag not in ("XDFCONSTANT", "XDFTABLE"):
            continue
        e = z_of(item).find("EMBEDDEDDATA")
        flags = int(e.get("mmedtypeflags") or "0", 16)
        if flags & 4:                                          # byte tables marked as floating point
            e.set("mmedtypeflags", hex(flags & ~4))
        if item.tag == "XDFCONSTANT" and item.find("rangelow") is not None:
            eq = re.fullmatch(r"X\*(32)", item.find("MATH").get("equation"))
            if eq and float(item.findtext("rangelow")) < 0:    # an rpm value with the range of a speed
                item.find("rangelow").text, item.find("rangehigh").text = "0.000000", "8160.000000"


def new_table(uid, title, desc, category, addr, x, y=None, equation="X", units="", top=255):
    """x and y are (address, count, units, equation) of byte axes; a table over one axis lists it as y."""
    def axis(name, a):
        if a is None:
            return (f'<XDFAXIS id="{name}" uniqueid="0x0"><EMBEDDEDDATA mmedelementsizebits="8"/><indexcount>1</indexcount>'
                    '<LABEL index="0" value="0.00"/><MATH equation="X"><VAR id="X"/></MATH></XDFAXIS>')
        return (f'<XDFAXIS id="{name}" uniqueid="0x0"><EMBEDDEDDATA mmedaddress="0x{a[0]:X}" mmedelementsizebits="8"/>'
                f'<units>{a[2]}</units><indexcount>{a[1]}</indexcount><MATH equation="{a[3]}"><VAR id="X"/></MATH></XDFAXIS>')
    if y is None:
        x, y = None, x
    cols = f' mmedcolcount="{x[1]}"' if x else ""
    return ET.fromstring(
        f'<XDFTABLE uniqueid="0x{uid:X}" flags="0x0"><title>{title}</title><description>{desc}</description>'
        f'<CATEGORYMEM index="0" category="{category}"/>{axis("x", x)}{axis("y", y)}'
        f'<XDFAXIS id="z"><EMBEDDEDDATA mmedaddress="0x{addr:X}" mmedelementsizebits="8" mmedrowcount="{y[1]}"{cols}/>'
        f'<units>{units}</units><decimalpl>0</decimalpl><min>0</min><max>{top}</max>'
        f'<MATH equation="{equation}"><VAR id="X"/></MATH></XDFAXIS></XDFTABLE>')


def add_m_tables(root):
    by_address = {address(z_of(t)): t for t in root.findall("XDFTABLE")}
    cats = {c.get("name"): int(c.get("index"), 16) + 1 for c in root.iter("CATEGORY")}
    name, addr, count = SPEED_AXIS
    speed = (addr, count, "km/h", "X")
    uid = 0xF100
    root.append(new_table(uid, name, "Vehicle speed axis of the MS41.2 engine speed limit and VANOS tables",
                          cats["Axis"], addr, (0, count, "", "X")))
    axis = root[-1].find("XDFAXIS[@id='y']")                   # an axis list has no axis of its own
    axis.find("EMBEDDEDDATA").attrib.pop("mmedaddress")
    for title, desc, addr, rows in M_TABLES:
        uid += 1
        if rows is None:
            root.append(new_table(uid, title, desc, cats["Engine Speed"], addr, speed, equation="X*32", units="rpm", top=8160))
            continue
        z = z_of(by_address[rows])
        n = (address(z), int(z.find("EMBEDDEDDATA").get("mmedrowcount")), z.findtext("units"), z.find("MATH").get("equation"))
        root.append(new_table(uid, title, desc, cats["Vanos"], addr, speed, n, top=1))


def build(source, sw, layout):
    root = copy.deepcopy(source)
    shifts = sorted(layout["shifts"], reverse=True)
    absent, unread = set(layout["absent"]), set(layout["unread"])

    def move(e):
        a = int(e.get("mmedaddress"), 16)
        e.set("mmedaddress", f"0x{a + next(d for start, d in shifts if a >= start):X}")

    for item in list(root):
        if item.tag not in ("XDFCONSTANT", "XDFTABLE"):
            continue
        if address(z_of(item)) in absent:
            root.remove(item)
            continue
        for e in item.iter("EMBEDDEDDATA"):
            if e.get("mmedaddress"):
                move(e)
        if item.findtext("title") in unread:
            item.find("description").text += "\nThis software never reads it, so changing it does nothing."
    if sw == "0912":
        add_m_tables(root)
    head = root.find("XDFHEADER")
    head.find("deftitle").text = "Siemens " + VERSIONS[sw][1]
    head.find("description").text = (
        "24 KB calibration addresses. Names, scalings and descriptions: ms4x-net/ms41 v1.0 (GPL-3.0), made for software 1429861. "
        "Modified 2026-12: addresses moved to this software version, linked axes given their scaling, some value ranges corrected. "
        + ("NOT checked on a real file of this software. " if sw in UNCHECKED else "") +
        "Built by tools/build_ms41_xdf.py in GT-Drones/ECUuntoucher. Licence of this file: GPL-3.0.")
    head.find("REGION").set("size", "0x6000")
    return root


def main():
    source = ET.parse(sys.argv[1]).getroot()
    out = Path(sys.argv[2])
    fix_source(source)
    link_axes(source)
    layouts = json.loads((Path(__file__).parent / "ms41_layouts.json").read_text())
    for sw, (name, _) in VERSIONS.items():
        root = build(source, sw, layouts[sw])
        ET.indent(root, " ")
        data = b'<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="utf-8")
        (out / f"{name}.xdf.gz").write_bytes(gzip.compress(data, 9, mtime=0))
        n = sum(c.tag in ("XDFCONSTANT", "XDFTABLE") for c in root)
        print(f"{name}: {n} items")


if __name__ == "__main__":
    main()
