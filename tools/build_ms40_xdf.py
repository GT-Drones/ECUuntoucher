"""Build map definitions for the Siemens MS40 (M50TU 2.0) from 64 KB EPROM reads.

    python tools/build_ms40_xdf.py READ.bin [READ.bin ...]

One definition is written per calibration number, and xdf/index.json is updated. The reads are not in this
repository; findings/18_older_DMEs.md lists the ones used. Every section of the MS40 calibration starts with a list
of its maps, and the address of each map's axes stands right before its values, so addresses, sizes and axes are the
ECU's own. The names come from comparing sections with the MS41, which keeps the same maps in the same order; only
maps that agree in place, size, axes and values are named.
"""
import gzip
import json
import os
import re
import sys
import zlib
from xml.sax.saxutils import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import ecutool  # noqa: E402

FUELC, IGNC, IDLEC, SENS, LAMC, KNOCK, LIMC, OTHER = ("Fuel", "Ignition Timing", "Idle Speed Control", "Sensors", "Lambda Control",
                                                      "Knock Control", "Limiters", "Unidentified maps")
RAW, RPM32, DEG = ("raw", "X", 0), ("rpm", "X*32", 0), ("° BTDC", "X*0.375-23.625", 2)
CORR, STEP, WINDOW = ("° (+ is earlier)", "X*0.375-48", 2), ("°", "X*0.00146484", 3), ("° crank", "X*6", 0)
MS, PART, DUTY = ("ms", "X*0.00533333", 3), ("fraction added", "X*0.00390627", 3), ("%", "X*0.390627", 1)
THROTTLE, FACTOR, KNK = ("° throttle", "X*0.468627", 1), ("factor", "X*0.0312475", 2), ("factor", "X*0.00390627", 3)
VALVE, INTEG = ("% duty", "X*0.390627-50", 1), ("% duty", "X*0.00152588-50", 2)

SPEED, LOAD, COOL, VOLT = ("Engine speed", RPM32), ("Load", RAW), ("Coolant temperature", RAW), ("Battery voltage", RAW)
PEDAL, DIFF = ("Throttle position", THROTTLE), ("Engine speed minus idle target", RAW)
SAME = " Which of the two applies when was not worked out, so change both alike."
# (section, place in the section's list): (title, category, scale, column axis, row axis or None, description)
NAMES = {
    (4, 0): ("Substitute Throttle Angle", SENS, THROTTLE, ("Air mass", RAW), SPEED, "Used when the throttle sensor has failed."),
    (4, 1): ("Substitute Load - From Throttle", SENS, RAW, PEDAL, SPEED, "Load used when the air mass meter has failed."),
    (4, 2): ("Substitute Load - No Throttle Sensor", SENS, RAW, SPEED, None, "Load used when the air mass meter and the throttle sensor have failed."),
    (4, 3): ("Limp Mode Rev Limit by Throttle", LIMC, RPM32, PEDAL, None, "Highest engine speed with an idle valve fault. The values are the MS41's own."),
    (5, 5): ("Idle Valve Linearisation", IDLEC, ("% duty", "X*0.00152588", 1), ("Wanted opening", ("%", "X*0.390627", 1)), None, "Idle valve drive for a wanted opening."),
    (5, 9): ("Fuel - Injector Dead Time", FUELC, RAW, VOLT, None, "Injector opening delay by battery voltage. The time scale is not confirmed."),
    (6, 2): ("Fuel - Base Injection Time", FUELC, MS, LOAD, SPEED, "Main fuel map: basic injection time. Higher is richer."),
    (6, 3): ("Fuel - Full Load Enrichment", FUELC, PART, SPEED, None, "Extra fuel at full load, added to the basic injection time."),
    (6, 4): ("Ignition - Base Map 1", IGNC, DEG, LOAD, SPEED, "Main ignition map. A higher number is earlier." + SAME),
    (6, 5): ("Ignition - Base Map 2", IGNC, DEG, LOAD, SPEED, "Main ignition map. A higher number is earlier." + SAME),
    (6, 9): ("Fuel - Full Load Threshold", FUELC, THROTTLE, SPEED, None, "Full load enrichment starts above this throttle position."),
    (9, 14): ("Idle Control - Integral, Decreasing", IDLEC, INTEG, DIFF, None, "Idle valve integrator step."),
    (9, 15): ("Idle Control - Integral, Increasing", IDLEC, INTEG, DIFF, None, "Idle valve integrator step."),
    (9, 16): ("Idle Control - Proportional", IDLEC, VALVE, DIFF, None, "Idle valve correction by speed error."),
    (9, 21): ("Ignition - Idle", IGNC, DEG, LOAD, SPEED, "Ignition angle at idle."),
    (9, 22): ("Ignition - Idle Stabilisation Weight", IGNC, KNK, COOL, None, "How much of the idle stabilisation is used."),
    (9, 23): ("Ignition - Idle Stabilisation", IGNC, CORR, DIFF, None, "Ignition correction by speed error at idle."),
    (9, 24): ("Ignition - Idle Coolant Trim", IGNC, CORR, COOL, None, "Ignition correction by coolant temperature at idle."),
    (11, 0): ("Lambda Control - Integral, Negative", LAMC, RAW, LOAD, SPEED, ""),
    (11, 1): ("Lambda Control - Proportional, Negative", LAMC, RAW, LOAD, SPEED, ""),
    (11, 2): ("Lambda Control - Integral, Positive", LAMC, RAW, LOAD, SPEED, ""),
    (11, 3): ("Lambda Control - Proportional, Positive", LAMC, RAW, LOAD, SPEED, ""),
    (11, 4): ("Lambda Sensor Heater Duty", LAMC, DUTY, LOAD, SPEED, ""),
    (12, 0): ("Knock Control - Minimum Load", KNOCK, RAW, COOL, SPEED, "Knock control works above this load."),
    (12, 1): ("Knock Control - Signal Gain", KNOCK, KNK, SPEED, None, ""),
    (12, 2): ("Ignition - Knock Control Fault", IGNC, CORR, LOAD, SPEED, "Ignition limit used when knock control has failed."),
    (12, 22): ("Knock Control - Ignition Recovery Step", KNOCK, STEP, SPEED, None, "Ignition given back per step while there is no knock."),
}
for i in range(6):
    NAMES[12, 3 + i] = (f"Knock Control - Threshold Factor - Cylinder {i + 1}", KNOCK, FACTOR, LOAD, SPEED, "A lower number makes knock control more sensitive.")
    NAMES[12, 9 + i] = (f"Knock Control - Window Start - Cylinder {i + 1}", KNOCK, WINDOW, LOAD, SPEED, "")
    NAMES[12, 15 + i] = (f"Knock Control - Window End - Cylinder {i + 1}", KNOCK, WINDOW, LOAD, SPEED, "")
FROM = "Name and scale from the MS41, which has the same map at the same place."
SIZES = {4: 5, 5: 11, 6: 13, 7: 37, 8: 11, 9: 25, 10: 3, 11: 8, 12: 23, 13: 7}           # maps per section, the same in both known calibrations
# The program loads one of three limits, compares it with the engine speed, and has a second, higher limit behind it.
LIMITS = re.compile(rb"\xB3\x85(..)\x6C\x20\x0C\xB3\x85(..)\x6C\x20\x05\xB3\x85(..)\x6C\x9B\x85..\x9D\xDB", re.S)
ALLCUT = re.compile(rb"\x9B\x85(..)\x9D\xDB.\x5B\x85(..)\x6C\x68", re.S)
CUT = " The program compares this value with the engine speed and cuts fuel above it."


def sections(d):
    """[(section start, addresses of its maps or [])]. The list at 0xFC8E is the ECU's own."""
    le = lambda a: d[a] | d[a + 1] << 8
    starts = sorted(le(a) - 2 for a in range(0xFC90, le(0xFC8E), 2))[:-1]
    out = []
    for s in starts:
        n = le(s + 2)
        ptr = [le(s + 4 + 2 * i) for i in range(n)] if 0 < n < 200 else []
        out.append((s, ptr if ptr and all(s < p < le(s) for p in ptr) else []))
    return out


def maps(d):
    """{(section, place): (column axis, row axis or None, address, bits)}; an axis is (address, count, bits)."""
    le, out = lambda a: d[a] | d[a + 1] << 8, {}
    for k, (s, ptr) in enumerate(sections(d)):
        if not ptr:
            continue
        assert len(ptr) == SIZES.get(k) and ptr == sorted(ptr), k
        lo, end, first, a = s + 4 + 2 * len(ptr), le(s), min(ptr), 0
        axis_at = lambda q: q if lo <= q < first - 1 else None
        heads = []
        for p in ptr:
            one, two = axis_at(le(p - 2)), axis_at(le(p - 4))
            heads.append((two, one) if two is not None and one is not None else (one, None))
        used = sorted({a for h in heads for a in h if a is not None})
        first_head = first - 2 * sum(a is not None for a in heads[0])
        axes = {}
        for a, nxt in zip(used, used[1:] + [first_head]):
            n, room = d[a], nxt - a - 1
            wide = room > 2 * n - 1 and n > 1 and (a + 2 & ~1) + 2 * n <= nxt and all(
                le((a + 2 & ~1) + 2 * i) < le((a + 2 & ~1) + 2 * i + 2) for i in range(n - 1))
            axes[a] = ((a + 2 & ~1) if wide else a + 1, n, 16 if wide else 8)
            vals = [le(axes[a][0] + 2 * i) if wide else d[a + 1 + i] for i in range(n)]
            assert vals == sorted(set(vals)), hex(a)
        for i, p in enumerate(ptr):
            cols, rows = (axes[a] if a is not None else None for a in heads[i])
            cells = cols[1] * (rows[1] if rows else 1)
            behind = 2 * sum(a is not None for a in heads[i + 1]) if i + 1 < len(ptr) else 0
            room = (ptr[i + 1] if i + 1 < len(ptr) else end) - p - behind
            bits = 16 if room == 2 * cells else 8
            assert room in (cells, cells + 1, 2 * cells), (k, i, room, cells)
            out[k, i] = (cols, rows, p, bits)
    return out


def limits(d):
    """Addresses of (rev limit, limit with a speed sensor fault, limit with an idle valve and throttle fault, all-cylinder cut, hysteresis)."""
    base = sections(d)[3][0] + 2                              # the program adds its offsets to this
    three, cut = LIMITS.findall(d[:0xCDA0]), ALLCUT.findall(d[:0xCDA0])
    assert len(three) == len(cut) == 1
    off = [int.from_bytes(x, "little") for x in three[0] + cut[0]]
    return [base + o for o in (off[2], off[1], off[0], off[3], off[4])]


def emb(at, bits, rows=1, cols=1):
    return (f'<EMBEDDEDDATA mmedtypeflags="0x2" mmedaddress="0x{at:X}" mmedelementsizebits="{bits}" '
            f'mmedrowcount="{rows}" mmedcolcount="{cols}"/>')


def axis(letter, a, label):
    name, (unit, eq, dp) = label
    return (f'<XDFAXIS id="{letter}">{emb(a[0], a[2], a[1], 1) if letter == "y" else emb(a[0], a[2], 1, a[1])}'
            f'<units>{escape(name)}, {escape(unit)}</units><indexcount>{a[1]}</indexcount><decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFAXIS>')


def build(d, m):
    found, items, cats = maps(d), [], {}

    def begin(tag, title, desc, cat):
        uid = zlib.crc32(f"MS40/{m['cal']}/{title}".encode()) & 0xFFFFFF
        return (f'<{tag} uniqueid="0x{uid:X}"><title>{escape(title)}</title><description>{escape(desc)}</description>'
                f'<CATEGORYMEM index="0" category="{cats.setdefault(cat, len(cats) + 1)}"/>')

    rev, vss, idle, allcut, hyst = limits(d)
    for title, at, desc in (
            ("Rev Limit", rev, "Normal limit." + CUT),
            ("Rev Limit - Speed Sensor Fault", vss, "Used while the road speed signal is faulty, by comparison with the MS41." + CUT),
            ("Rev Limit - Idle Valve and Throttle Fault", idle, "Used in limp mode, by comparison with the MS41." + CUT),
            ("Rev Limit - All Cylinders", allcut, "Above this speed fuel is cut on every cylinder at once. Keep it above the normal limit."),
            ("Rev Limit - Hysteresis", hyst, "Fuel comes back this far below the limit.")):
        items.append(begin("XDFCONSTANT", title, desc, LIMC) + f'<units>rpm</units>{emb(at, 8)}<decimalpl>0</decimalpl><MATH equation="X*32"/></XDFCONSTANT>')

    known = {}                                               # an axis shared with a named map is known too
    for key, n in NAMES.items():
        for a, label in zip(found[key][:2], n[3:5]):
            assert (a is None) == (label is None), key
            if a:
                known[a[0]] = label
    unknown = ("Input not known", RAW)
    for key in sorted(found, key=lambda k: (k not in NAMES, k)):
        cols, rows, at, bits = found[key]
        n_rows = rows[1] if rows else 1
        if key in NAMES:
            title, cat, scale, desc = *NAMES[key][:3], (NAMES[key][5] + " " + FROM).strip()
        else:
            what = " x ".join(known.get(a[0], ("unknown",))[0].lower() for a in (rows, cols) if a)
            title, cat, scale = f"Map {key[0] + 1:02d}-{key[1] + 1:02d}: {what} ({n_rows}x{cols[1]})", OTHER, RAW
            desc = "Found through the ECU's own list of maps. What it controls is not known, so the values are raw."
        unit, eq, dp = scale
        items.append(begin("XDFTABLE", title, desc, cat) + axis("x", cols, known.get(cols[0], unknown))
                     + (axis("y", rows, known.get(rows[0], unknown)) if rows else "")
                     + f'<XDFAXIS id="z">{emb(at, bits, n_rows, cols[1])}<units>{escape(unit)}</units><decimalpl>{dp}</decimalpl>'
                       f'<MATH equation="{eq}"/></XDFAXIS></XDFTABLE>')

    file, named = f"MS40_{m['cal']}", len(NAMES) + 5
    head = (f"<XDFHEADER><flags>0x1</flags><fileversion>1.0</fileversion><deftitle>BMW Siemens MS40, calibration {m['cal']}</deftitle>"
            "<description>Map addresses and axes read from the ECU's own lists. Names by comparison with the MS41.</description>"
            '<author>this project</author><BASEOFFSET offset="0" subtract="0"/>'
            '<DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="1" float="0"/>'
            '<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x10000" regionflags="0x0" name="EPROM" desc="EPROM"/>'
            + "".join(f'<CATEGORY index="{i - 1}" name="{escape(n)}"/>' for n, i in cats.items()) + "</XDFHEADER>")
    text = f'<?xml version="1.0" encoding="utf-8"?>\n<XDFFORMAT version="1.50">{head}{"".join(items)}</XDFFORMAT>'
    with open(os.path.join(ROOT, "xdf", file + ".xdf.gz"), "wb") as f:
        f.write(gzip.compress(text.encode("utf-8"), 9, mtime=0))
    print(f"{file}: {len(items)} items, {named} named; rev limit {d[rev] * 32} rpm at 0x{rev:X}, all cylinders {d[allcut] * 32}")
    return {"file": file + ".xdf.gz", "name": file, "binSize": len(d), "mask": f"M50TU 2.0 (Siemens MS40, calibration {m['cal']})",
            "app": f"Siemens {m['type']}, 64 KB EPROM. {named} named items including the injection time map, both ignition maps and the rev "
                   f"limit, plus {len(items) - named} unidentified maps shown as raw values",
            "version": m["cal"], "ms40": m["cal"], "checked": True}


def main(paths):
    entries, layout = {}, {}
    for p in paths:
        d = open(p, "rb").read()
        m = ecutool.ms40_ident(d)
        if not m:
            sys.exit(f"{p}: not an MS40 read")
        shape = (maps(d), limits(d))
        if m["cal"] in layout:
            assert layout[m["cal"]] == shape, p              # other reads of a calibration only check the first
            continue
        layout[m["cal"]] = shape
        e = build(d, m)
        entries[e["file"]] = e
    path = os.path.join(ROOT, "xdf", "index.json")
    index = json.load(open(path, encoding="utf-8"))
    index = [entries.pop(e["file"], e) for e in index] + list(entries.values())
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1:]) if len(sys.argv) > 1 else sys.exit(__doc__)
