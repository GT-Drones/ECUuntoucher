"""Build the Bosch Motronic M1.7 map definitions in xdf/ from 32 KB EPROM reads.

    python tools/build_m17_xdf.py READ.bin [READ.bin ...]

One definition is written per software number, and xdf/index.json is updated. The reads are not
in this repository; findings/14_M17.md lists the ones used. Map addresses, sizes and axes all
come from the ECU's own map directory and the program code that uses it. The script stops if a map
does not fill its slot. Names: see that same file.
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

SIZE = 0x8000
CARS = {"0261200175": "E30 318is M42", "0261200520": "E36 318i M40", "0261200522": "E36 316i M40",
        "0261200950": "E36 4-cyl", "0261200990": "E36 318i M42", "0261203276": "E36 316i M43", "0261203277": "E36 318i M43",
        "0261203281": "E36 4-cyl", "0261203282": "E36 318i M42", "0261203357": "E36 4-cyl", "0261203590": "E36 318is"}

# axis source byte (the ECU's RAM address of the input) -> name, unit, equation, decimals
AXES = {0x3B: ("Engine speed", "rpm", "x*40", 0), 0x40: ("Load", "raw", "x", 0),
        0x38: ("Coolant temperature", "°C", "x*0.633-31.6", 0), 0x37: ("Intake air temperature", "°C", "x*0.633-31.6", 0),
        0x36: ("Battery voltage", "V", "x*0.0667+0.67", 1), 0x3A: ("Analogue input 5", "raw", "x", 0)}
SENSOR = ("Sensor reading", "raw", "x", 0)

RAW, FUEL = ("raw", "x", 0), ("factor", "x*0.0078125", 3)
IDLE, TEMP = ("rpm", "x*10", 0), ("°C", "x*0.633-31.6", 1)
FUELC, IGNC, IDLEC, OTHER = "Fuel", "Ignition Timing", "Idle Speed Target", "Unidentified maps"
MAIN = ("The ECU holds several sets and picks one by its coding byte. The set marked default is used unless bit 4 is set, "
        "or bit 2 is set with bit 3 clear; coding 0x80 and 0xC0 use it. High load and low load are two halves of one map: they share a load point.")


def header(d, at):
    """(input, address of the steps, breakpoints, address after) of the axis header at `at`, or None."""
    n = d[at + 1]
    if not 1 <= n <= 24:
        return None
    pts, v = [], 256
    for step in reversed(d[at + 2:at + 2 + n]):
        v -= step
        pts.insert(0, v)
    if v < 0 or any(b <= a for a, b in zip(pts, pts[1:])):
        return None
    return d[at], at + 2, pts, at + 2 + n


class Read:
    """The map directory of one EPROM read, and how its program groups the maps."""

    def __init__(self, d):
        self.d = d
        # MOV 73h/74h,#base then MOV 75h/76h,#selector list, in program order
        self.groups = []
        for m in re.finditer(rb"\x75\x73(.)\x75\x74(.)|\x75\x75(.)\x75\x76(.)", d[0x2000:], re.S):
            g = m.groups()
            if g[0] is not None:
                self.groups.append((g[0][0] << 8 | g[1][0], []))
            elif self.groups:
                s = g[2][0] << 8 | g[3][0]
                if s not in self.groups[-1][1]:
                    self.groups[-1][1].append(s)
        self.base = self.groups[0][0]
        self.maps = []
        while 0x4000 <= self.word(self.base + 2 * len(self.maps)) < 0x6000:
            self.maps.append(self.word(self.base + 2 * len(self.maps)))
        self.starts = sorted(set(self.maps))
        assert len(self.maps) >= 140 and self.base + 2 * len(self.maps) <= self.starts[0], "map directory not found"
        self.all_sel = sorted(s for _, ss in self.groups for s in ss)
        self.modern = len(self.groups) == 16      # the E30 program keeps idle and full load maps with the main ones
        assert self.modern or len(self.groups) == 15, "unknown program layout"
        self.names = {}                           # directory address -> (title, category, scale, description, first axis)
        self.name_maps()

    def word(self, a):
        return self.d[a] << 8 | self.d[a + 1]

    def shape(self, at):
        """(row axis or None, column axis, address of the values) of the map starting at `at`."""
        i = self.starts.index(at)
        end = self.starts[i + 1] if i + 1 < len(self.starts) else None
        one = header(self.d, at)
        if one and (end is None or one[3] + len(one[2]) == end):
            return None, one, one[3]
        two = one and header(self.d, one[3])
        if two and two[3] + len(one[2]) * len(two[2]) == end:
            return one, two, two[3]
        return None

    def sig(self, at):
        """Input and count of each axis, e.g. 'rpm12 load7'."""
        s = self.shape(at)
        short = {0x3B: "rpm", 0x40: "load", 0x36: "bat", 0x37: "iat", 0x38: "ect"}
        return " ".join(f"{short.get(a[0], '%02X' % a[0])}{len(a[2])}" for a in s[:2] if a) if s else "?"

    def entry(self, base, e):
        a = self.word(base + (e & 0xFE)) if e != 0xFF else None
        return a if a in self.starts else None

    def lookup(self, group):
        """Slot number -> map per selector list, for the correction lists of a group (not the main map lists)."""
        base, sels = self.groups[group]
        ends = {s: next((x for x in self.all_sel if x > s), s + 40) for s in sels}
        sels = [s for s in sels if ends[s] - s > 5] or sels
        return [[self.entry(base, self.d[s + k]) for s in sels] for k in range(min(ends[s] - s for s in sels))]

    def main_sets(self, group, base):
        """The (high load, low load) map pairs chosen by the two- or four-entry selector lists of a group."""
        out = []
        for s in self.groups[group][1]:
            if next((x for x in self.all_sel if x > s), s + 2) - s > 5:
                continue
            e = [x for x in self.d[s:s + 3 if self.d[s + 1] == 0xFF else s + 2] if x != 0xFF]
            pair = tuple(self.entry(base, x) for x in e)
            assert len(pair) == 2 and all(x & 1 for x in e), f"bad main map list at 0x{s:X}"
            hi, lo = (self.shape(p) for p in pair)
            for x in (hi, lo):
                assert x and x[0][0] == 0x3B and x[1][0] == 0x40 and len(x[0][2]) >= 12
            # one step apart is a factory rounding difference (hardware 590: 2520 and 2560 rpm)
            assert all(abs(a - b) <= 1 for a, b in zip(hi[0][2], lo[0][2], strict=True)) and hi[1][2][0] == lo[1][2][-1], "main map halves do not join"
            out.append(pair)
        assert out
        return out

    def name(self, at, *info):
        assert at not in self.names, (hex(at), info[0], self.names.get(at))
        self.names[at] = info

    def slot(self, group, sig, title, *info, nth=0):
        """Name the maps in the nth slot of a group whose axes match `sig`; one title per distinct map."""
        hits = [row for row in self.lookup(group) if row[0] and re.fullmatch(sig, self.sig(row[0]))]
        if len(hits) <= nth:
            return
        maps = list(dict.fromkeys(m for m in hits[nth] if m and m not in self.names))
        assert all(re.fullmatch(sig, self.sig(m)) for m in maps), title
        for i, m in enumerate(maps):
            self.name(m, title + (f" - Variant {i + 1}" if len(maps) > 1 else ""), *info)

    def name_maps(self):
        ign, fuel = 2, 4
        full = 7 if self.modern else None         # group with the idle and full load maps
        idle = 10 if self.modern else 9
        # Slots 16 (or 20) of the ignition corrections hold one value everywhere: "no correction", which is 0 degrees.
        neutral = {self.d[self.shape(m)[2]] for row in self.lookup(ign)[-1:] for m in row}
        assert neutral in ({30}, {60}), neutral
        self.offset = neutral.pop() * 0.75
        deg = ("° BTDC", f"x*0.75-{self.offset:g}", 2)
        for group, label, cat, scale, what in (
                (fuel, "Fuel - Part Load", FUELC, FUEL, "Fuel factor on the measured load; 1.000 is no change and higher is richer. "),
                (ign, "Ignition - Part Load", IGNC, deg, "Ignition angle; a higher number is earlier. ")):
            pairs = self.main_sets(group, self.groups[full if self.modern else group][0])
            uniq = list(dict.fromkeys(pairs))
            for i, pair in enumerate(uniq):
                blank = all(not any(self.values(m)) for m in pair)
                for m, half in zip(pair, ("High Load", "Low Load")):
                    self.name(m, f"{label} - {half} - Set {i + 1}" + (" (default)" if pair == pairs[-1] else ""), cat, scale,
                              what + MAIN + (" This set is empty (all zero) in this software." if blank else ""), None)
        early = " Name from the 1267356378 definition; matched to this map by its place in the program's list and its axes."
        if self.modern:
            self.slot(full, "rpm8 load3", "Ignition - Idle", IGNC, deg, "Ignition angle at idle." + early, None)
            self.slot(full, "rpm16", "Ignition - Full Load", IGNC, deg, "Ignition angle at full load." + early, None)
            self.slot(full, "rpm4 load3", "Fuel - Idle", FUELC, FUEL, "Fuel factor at idle." + early, None)
            self.slot(full, "rpm16", "Fuel - Full Load", FUELC, FUEL, "Fuel factor at full load." + early, None, nth=1)
        else:
            self.slot(ign, "rpm8 load3", "Ignition - Idle", IGNC, deg, "Ignition angle at idle." + early, None)
            self.slot(ign, "rpm16", "Ignition - Full Load", IGNC, deg, "Ignition angle at full load." + early, None)
            self.slot(fuel, "rpm4 load3", "Fuel - Idle", FUELC, FUEL, "Fuel factor at idle." + early, None)
            self.slot(fuel, "rpm16", "Fuel - Full Load", FUELC, FUEL, "Fuel factor at full load." + early, None)
            self.slot(fuel, "rpm3 load3", "Fuel - Acceleration Enrichment", FUELC, RAW, "Extra fuel when the throttle opens." + early, None)
            self.slot(ign, "ect3 iat4", "Ignition - Hot Engine Retard", IGNC, ("° retard", "x*0.75", 2),
                      "Later ignition for a hot engine and hot intake air.", None)
        self.slot(ign, "rpm12 bat7", "Ignition - Coil Dwell", IGNC, RAW, "Coil charging by engine speed and battery voltage." + early, None)
        self.slot(fuel, "bat4", "Fuel - Injector Dead Time", FUELC, RAW, "Injector opening delay by battery voltage." + early, None)
        self.slot(fuel, "rpm(8|10) iat5", "Fuel - Intake Air Temperature Correction", FUELC, FUEL,
                  "Fuel factor for air density; 1.000 is no change.", None)
        rows = self.lookup(fuel)
        after = next(i for i, r in enumerate(rows) if r[0] and re.fullmatch("rpm(8|10) iat5", self.sig(r[0]))) + 1
        after += rows[after][0] and self.sig(rows[after][0]).startswith("A3")
        ect = [self.sig(r[0]) if r[0] else "" for r in rows]
        self.slot(fuel, "ect6", "Fuel - Engine Temperature Enrichment", FUELC, RAW, "Extra fuel while the engine is cold." + early, None,
                  nth=sum(s == "ect6" for s in ect[:after]))
        for i in range(1, 5):
            row = self.lookup(idle)[i]
            assert all(re.fullmatch("ect[46]", self.sig(m)) for m in row)
            for m in dict.fromkeys(row):
                self.name(m, f"Idle Speed Target {i}", IDLEC, IDLE,
                          "Target idle speed by coolant temperature. The ECU has four of these, for gearbox position and air conditioning. "
                          "Which is which is not confirmed.", None)
        for m in dict.fromkeys(self.lookup(0)[0]):
            self.name(m, "Temperature Sensor Curve", "Sensors", TEMP, "Turns the coolant and intake air sensor readings into temperature.", SENSOR)

    def values(self, at):
        rows, cols, val = self.shape(at)
        return self.d[val:val + len(cols[2]) * (len(rows[2]) if rows else 1)]

    def rev_limits(self):
        """Addresses of the rev limit byte in both parameter blocks."""
        cmp = list(re.finditer(rb"\x74(.)\x93\xb5\x3e.\x74(.)\x93\xb5\x3d", self.d, re.S))[-1]
        exp, mant = cmp[1][0], cmp[2][0]
        ptr = sorted({self.word(m.start() + 0x7001) for m in re.finditer(rb"\x90[\x41-\x46]", self.d[0x7000:0x7FFD])})
        hits = [p + mant for p in ptr if self.d[p + exp] == 3 and 0x80 <= self.d[p + mant] <= 0xB0]
        assert len(hits) == 2 and self.d[hits[0]] == self.d[hits[1]], hits
        return hits

    def air_meter(self):
        """Address of the air flow meter curve: 8 factors, 8 exponents, 32 fine factors."""
        first = self.d.index(b"\x75\x73", 0x7000)
        ptr = [self.word(m.start() + first - 79) for m in re.finditer(rb"\x90..\x22", self.d[first - 80:first], re.S)]
        hits = [p for p in ptr if list(self.d[p + 16:p + 20]) == [129, 132, 134, 136]]
        assert len(hits) == 1, ptr
        return hits[0]


def embedded(at, bits=8, rows=1, cols=1, signed=False):
    return (f'<EMBEDDEDDATA mmedtypeflags="0x{int(signed):02X}" mmedaddress="0x{at:X}" mmedelementsizebits="{bits}" '
            f'mmedrowcount="{rows}" mmedcolcount="{cols}"/>')


def labels(letter, unit, values):
    return (f'<XDFAXIS id="{letter}"><units>{escape(unit)}</units><indexcount>{len(values)}</indexcount>'
            + "".join(f'<LABEL index="{i}" value="{escape(str(s))}"/>' for i, s in enumerate(values)) + "</XDFAXIS>")


def bosch(letter, head, axis=None):
    src, at, pts, _ = head
    name, unit, eq, dp = axis or AXES.get(src) or (f"Input 0x{src:02X}", "raw", "x", 0)
    vals = [f"{eval(eq, {'__builtins__': {}}, {'x': p}):.{dp}f}" for p in pts]
    return (labels(letter, f"{name}, {unit}", vals)[:-len("</XDFAXIS>")]
            + f'<BOSCHAXIS address="0x{at:X}" input="0x{src:02X}" count="{len(pts)}"/><MATH equation="{eq}"/></XDFAXIS>')


def axis_name(head):
    return AXES.get(head[0], (f"input 0x{head[0]:02X}",))[0].lower()


def build(d, hw, sw):
    r, items, cats, titles = Read(d), [], {}, set()

    def begin(tag, title, desc, cat):
        assert title not in titles, title
        titles.add(title)
        uid = zlib.crc32(f"{sw}/{title}".encode()) & 0xFFFFFF
        return (f'<{tag} uniqueid="0x{uid:X}"><title>{escape(title)}</title><description>{escape(desc)}</description>'
                f'<CATEGORYMEM index="0" category="{cats.setdefault(cat, len(cats) + 1)}"/>')

    def table(title, desc, cat, at, rows, cols, scale, x="", y="", signed=False):
        unit, eq, dp = scale
        items.append(begin("XDFTABLE", title, desc, cat) + x + y + '<XDFAXIS id="z">' + embedded(at, 8, rows, cols, signed)
                     + f'<units>{escape(unit)}</units><decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFAXIS></XDFTABLE>')

    for i, at in enumerate(r.rev_limits()):
        items.append(begin("XDFCONSTANT", f"Rev Limit {i + 1}", "Fuel is cut above this engine speed. The ECU keeps two copies in two parameter "
                           "blocks and its coding picks one, so change both. The rpm scale was measured on software 1267356346 in simulation "
                           "and is approximate.", "Limiters")
                     + f'<units>rpm</units>{embedded(at)}<decimalpl>0</decimalpl><MATH equation="933120/x"/></XDFCONSTANT>')
    at, sect = r.air_meter(), labels("x", "Sensor reading from", [i * 32 for i in range(8)])
    note = " Air flow = factor x fine factor x 2^exponent. The top 3 bits of the sensor reading pick the section, the lower 5 the fine factor."
    table("Air Flow Meter - Factors", "Air flow meter curve, one factor per section." + note, "Sensors", at, 1, 8, RAW, sect)
    table("Air Flow Meter - Exponents", "Air flow meter curve, power of two per section." + note, "Sensors", at + 8, 1, 8, RAW, sect, signed=True)
    table("Air Flow Meter - Fine Factors", "Air flow meter curve inside a section." + note, "Sensors", at + 16, 1, 32, RAW,
          labels("x", "Sensor reading, added to the section start", range(32)))

    named, skipped = 0, []
    order = sorted(r.starts, key=lambda a: (a not in r.names, r.maps.index(a)))
    for at in order:
        s = r.shape(at)
        if not s:
            skipped.append(at)
            continue
        rows_head, cols_head, val = s
        rows, cols = len(rows_head[2]) if rows_head else 1, len(cols_head[2])
        if at in r.names:
            title, cat, scale, desc, axis = r.names[at]
            named += 1
        else:
            what = " x ".join(axis_name(h) for h in (rows_head, cols_head) if h)
            title, cat, scale, axis = f"Map {r.maps.index(at):03d}: {what} ({rows}x{cols})", OTHER, RAW, None
            desc = "Found through the ECU's map directory. What it controls is not known, so the values are raw bytes."
        table(title, desc, cat, val, rows, cols, scale, bosch("x", cols_head, axis), bosch("y", rows_head) if rows_head else "")

    head = (f'<XDFHEADER><flags>0x1</flags><fileversion>1.0</fileversion><deftitle>BMW Bosch Motronic M1.7 {hw} software {sw}</deftitle>'
            "<description>Map addresses and axes read from the ECU's own map directory. Bosch axes are stored as differences, which plain XDF "
            "cannot express: the page reads them live from BOSCHAXIS, and the labels hold the breakpoints of the read used for other "
            "editors.</description><author>this project</author><BASEOFFSET offset=\"0\" subtract=\"0\"/>"
            '<DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="0" float="0"/>'
            f'<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x{SIZE:X}" regionflags="0x0" name="EPROM" desc="32 KB EPROM"/>'
            + "".join(f'<CATEGORY index="{i - 1}" name="{escape(n)}"/>' for n, i in cats.items()) + "</XDFHEADER>")
    text = f'<?xml version="1.0" encoding="utf-8"?>\n<XDFFORMAT version="1.50">{head}{"".join(items)}</XDFFORMAT>'
    name = f"M1.7_{hw}_{sw}"
    with open(os.path.join(ROOT, "xdf", name + ".xdf.gz"), "wb") as f:
        f.write(gzip.compress(text.encode("utf-8"), 9, mtime=0))
    print(f"{name}: {len(items)} items, {named} maps named, {len(items) - named - 5} unidentified, ignition offset -{r.offset:g}"
          + (f", {len(skipped)} left out: " + ", ".join(hex(a) for a in skipped) if skipped else ""))
    return {"file": name + ".xdf.gz", "name": name, "binSize": SIZE, "mask": f"{CARS[hw]} (M1.7, {hw})",
            "app": f"Bosch M1.7 {hw}, software {sw}. {named + 5} named items including the fuel and ignition maps, plus "
                   f"{len(items) - named - 5} unidentified maps shown as raw values",
            "version": sw, "m17": sw, "checked": True}


def main(paths):
    found = {}
    for p in paths:
        d = open(p, "rb").read()
        m17 = ecutool.m17_ident(d)
        if not m17 or m17["hw"] not in CARS:
            sys.exit(f"{p}: not an M1.7 read this script knows")
        if not all(ok for *_, ok in ecutool.cs_status(d)):
            sys.exit(f"{p}: checksum is wrong, so the read can't be trusted")
        found[m17["sw"]] = (d, m17["hw"])
    entries = [build(d, hw, sw) for sw, (d, hw) in sorted(found.items(), key=lambda x: (x[1][1], x[0]))]
    path = os.path.join(ROOT, "xdf", "index.json")
    index = json.load(open(path, encoding="utf-8"))
    new = {e["file"]: e for e in entries}
    index = [new.pop(e["file"], e) for e in index] + list(new.values())
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1:]) if len(sys.argv) > 1 else sys.exit(__doc__)
