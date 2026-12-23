"""Build map definitions for the early Bosch Motronic chips (4, 8 and 16 KB) that hold a list of their maps.

    python tools/build_m10_xdf.py READ.bin [READ.bin ...]

One definition is written per chip number (the last two bytes of the chip), and xdf/index.json is updated. The
reads are not in this repository; findings/18_older_DMEs.md lists the ones used. Addresses, sizes and axes come
from the ECU's own list of maps. Names come from the older definitions for the 059, 081 and 071 DMEs: all these
lists begin with the same maps in the same order.
"""
import gzip
import json
import os
import sys
import zlib
from xml.sax.saxutils import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ecutool  # noqa: E402
from build_m17_xdf import RAW, embedded, labels, bosch  # noqa: E402
from build_motronic_xdf import (CURVE, FUEL, FUELC, IGNC, IDLEC, LIMC, LOAD, OTHER, RPM, SENS, SENSOR, SETS, TEMP1, VOLT,  # noqa: E402
                                ANGLE, FACTOR, ax, header)

# chip size -> (address of the list of maps, bytes from the rev limit to it, bytes from the air flow meter curve to it)
PLACES = {0x1000: (0x1E0, 0x6F, 0xEC), 0x2000: (0x11E0, 0x6F, 0xEC), 0x4000: (0x2210, 0x5F, 0xE0)}
AXES = {0x37: RPM, 0x49: ax("Load", LOAD), 0x4B: ax("Load", LOAD), 0x13: ax("Coolant temperature", TEMP1),
        0x12: ax("Intake air temperature", TEMP1), 0x11: ax("Battery voltage", VOLT), 0x14: ax("Air pressure", RAW)}
SPEED = ("rpm", "x*40", 0)
IGN = " The angle scale of these early units is not confirmed, so the values are raw; the correction maps read 20 where they change nothing."
FROM = "Name from the older definitions for the 059, 081 and 071 DMEs, which fit these reads."


def maps(d):
    """[(row axis or None, column axis, address of the values)] in the order of the ECU's list."""
    at, base = PLACES[len(d)][0], 0x1000 if len(d) == 0x1000 else 0
    be = lambda a: (d[a] << 8 | d[a + 1]) - base
    starts = [be(a) for a in range(at, be(at), 2)]
    starts = [a for a in dict.fromkeys(starts) if be(at) <= a < len(d) - 8]       # 0xFFFF and 0 are unused places
    out, behind = [], []                                     # behind: the 059 keeps a second group of maps right after the listed ones
    for a in starts:
        nxt = min((b for b in starts if b > a), default=None)
        one = header(d, a)
        assert one and one[2][0] >= 0, hex(a)
        two = header(d, one[3])
        if nxt == one[3] + len(one[2]):
            two = None
        elif nxt and two and nxt >= two[3] + len(one[2]) * len(two[2]):
            pass
        elif not two or two[0] not in AXES or len(two[2]) < 2:
            two = None
        shape = (one, two, two[3]) if two else (None, one, one[3])
        size = len(shape[1][2]) * (len(one[2]) if two else 1)
        assert not nxt or shape[2] + size <= nxt, hex(a)
        out.append(shape)
        if not nxt and shape[2] + size + 8 < len(d):
            more = header(d, shape[2] + size)
            if more and more[2][0] >= 0 and len(more[2]) >= 4:
                starts.append(shape[2] + size)               # the loop goes on with it
                behind.append(hex(starts[-1]))
    if behind:
        print("  not listed, but standing right behind the listed maps:", *behind)
    return out


def name(d, i, all_maps):
    """(title, category, scale, description) without a set number, or None."""
    rows, cols, val = all_maps[i]
    cells = d[val:val + len(cols[2]) * (len(rows[2]) if rows else 1)]
    mean = sum(cells) / len(cells)
    kind = [a[0] for a in (rows, cols) if a]
    load = len(d) == 0x4000 and 0x4B or 0x49
    fuel, ign = ("Fuel", FUELC, FUEL, FACTOR), ("Ignition", IGNC, RAW, ANGLE + IGN)
    which = fuel if mean > 95 else ign
    if kind == [0x37, load] and len(rows[2]) >= 12 and len(cols[2]) >= 12:
        part = "Part Load"
    elif kind == [0x37] and len(cols[2]) == 16:
        part = "Full Load"
    elif kind == [0x37] and len(cols[2]) == 8 or i == 22 and kind == [0x37] and len(d) != 0x4000 and which is fuel:
        part = "Idle"
    elif kind == [0x04]:
        return CURVE[0], SENS, TEMP1, CURVE[3] + " " + FROM
    elif kind == [0x37, 0x11]:
        return "Ignition - Coil Dwell", IGNC, RAW, "Coil charging by engine speed and battery voltage. " + FROM
    elif i == 15 and kind == [0x12]:
        return "Fuel - Intake Air Temperature Trim", FUELC, FUEL, FACTOR + " " + FROM
    elif i == 16 and kind == [0x14] and len(cols[2]) > 2:
        return "Fuel - Air Pressure Trim", FUELC, FUEL, FACTOR + " " + FROM
    else:
        return None
    if which is fuel and min(cells) < 90:                    # a fuel factor stays near 128
        return None
    return f"{which[0]} - {part}", which[1], which[2], which[3] + SETS + " " + FROM


def build(d, m):
    at, rev, afm = PLACES[len(d)]
    found, items, cats = maps(d), [], {}

    def begin(tag, title, desc, cat):
        uid = zlib.crc32(f"{m['key']}/{title}".encode()) & 0xFFFFFF
        return (f'<{tag} uniqueid="0x{uid:X}"><title>{escape(title)}</title><description>{escape(desc)}</description>'
                f'<CATEGORYMEM index="0" category="{cats.setdefault(cat, len(cats) + 1)}"/>')

    def table(title, desc, cat, cells, scale, x="", y=""):
        unit, eq, dp = scale
        items.append(begin("XDFTABLE", title, desc, cat) + x + y + '<XDFAXIS id="z">' + cells
                     + f'<units>{escape(unit)}</units><decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFAXIS></XDFTABLE>')

    unit, eq, dp = SPEED
    items.append(begin("XDFCONSTANT", "Rev Limit", "Fuel is cut above this engine speed. " + FROM, LIMC)
                 + f'<units>{unit}</units>{embedded(at - rev)}<decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFCONSTANT>')
    a, sect = at - afm, labels("x", "Sensor reading from", [i * 32 for i in range(8)])
    note = " Air flow = factor x fine factor x 2^exponent. The top 3 bits of the sensor reading pick the section, the lower 5 the fine factor."
    table("Air Flow Meter - Factors", "Air flow meter curve, one factor per section." + note, SENS, embedded(a, 8, 1, 8), RAW, sect)
    table("Air Flow Meter - Exponents", "Air flow meter curve, power of two per section." + note, SENS, embedded(a + 8, 8, 1, 8, True), RAW, sect)
    table("Air Flow Meter - Fine Factors", "Air flow meter curve inside a section." + note, SENS, embedded(a + 16, 8, 1, 32), RAW,
          labels("x", "Sensor reading, added to the section start", range(32)))

    names = [name(d, i, found) for i in range(len(found))]
    titles, seen = [n and n[0] for n in names], {}
    look = lambda h: AXES.get(h[0], (f"Input 0x{h[0]:02X}", "raw", "x", 0))
    for i in sorted(range(len(found)), key=lambda i: names[i] is None):
        rows, cols, val = found[i]
        n_rows, n_cols, x_axis = len(rows[2]) if rows else 1, len(cols[2]), look(cols)
        if names[i]:
            title, cat, scale, desc = names[i]
            seen[title] = seen.get(title, 0) + 1
            if titles.count(title) > 1:
                title = f"{title} - Set {seen[title]}"
            if cols[0] == 0x04:
                x_axis = SENSOR
        else:
            what = " x ".join(look(h)[0].lower() for h in (rows, cols) if h)
            title, cat, scale = f"Map {i:03d}: {what} ({n_rows}x{n_cols})", OTHER, RAW
            desc = "Found through the ECU's own list of maps. What it controls is not known, so the values are raw bytes."
        table(title, desc, cat, embedded(val, 8, n_rows, n_cols), scale, bosch("x", cols, x_axis), bosch("y", rows, look(rows)) if rows else "")

    file, named = f"M1.0_{m['hw']}_chip{m['key']}", sum(n is not None for n in names) + 4
    head = (f"<XDFHEADER><flags>0x1</flags><fileversion>1.0</fileversion><deftitle>BMW early Bosch Motronic {m['hw']}, chip {m['key']}</deftitle>"
            "<description>Map addresses and axes read from the ECU's own list of maps. Bosch axes are stored as differences, which plain XDF "
            "cannot express: the page reads them live from BOSCHAXIS, and the labels hold the breakpoints of the read used for other "
            "editors.</description><author>this project</author><BASEOFFSET offset=\"0\" subtract=\"0\"/>"
            '<DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="0" float="0"/>'
            f'<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x{len(d):X}" regionflags="0x0" name="EPROM" desc="EPROM"/>'
            + "".join(f'<CATEGORY index="{i - 1}" name="{escape(n)}"/>' for n, i in cats.items()) + "</XDFHEADER>")
    text = f'<?xml version="1.0" encoding="utf-8"?>\n<XDFFORMAT version="1.50">{head}{"".join(items)}</XDFFORMAT>'
    with open(os.path.join(ROOT, "xdf", file + ".xdf.gz"), "wb") as f:
        f.write(gzip.compress(text.encode("utf-8"), 9, mtime=0))
    print(f"{file}: {len(items)} items, {named} named")
    return {"file": file + ".xdf.gz", "name": file, "binSize": len(d), "mask": f"{m['car']} (early Motronic, {m['hw']})",
            "app": f"Early Bosch Motronic {m['hw']}, {len(d) // 1024} KB chip number {m['key'][-4:]}. {named} named items including the fuel and "
                   f"ignition maps, plus {len(items) - named} unidentified maps shown as raw values",
            "version": m["key"], "m10": m["key"], "checked": True}


def main(paths):
    entries = {}
    for p in paths:
        d = open(p, "rb").read()
        m = ecutool.m10_ident(d)
        if not m or not m["list"] or not m["hw"]:
            sys.exit(f"{p}: not a read this script knows")
        e = build(d, m)
        entries[e["file"]] = e
    path = os.path.join(ROOT, "xdf", "index.json")
    index = json.load(open(path, encoding="utf-8"))
    index = [entries.pop(e["file"], e) for e in index] + list(entries.values())
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1:]) if len(sys.argv) > 1 else sys.exit(__doc__)
