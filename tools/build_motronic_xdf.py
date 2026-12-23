"""Build map definitions for the older Bosch Motronic DMEs (M1.1, M1.3, V12 M1.7, M3.1, M3.3, M3.3.1).

    python tools/build_motronic_xdf.py READ.bin [READ.bin ...]

One definition is written per software number, and xdf/index.json is updated. The reads are not in this
repository; findings/18_older_DMEs.md lists the ones used. Every map address, size and axis comes from the
list of maps the ECU holds itself. Names come from the older definitions already in xdf/, each made for one
software version. They are carried to another version only where the same run of maps, with the same axes,
stands in both lists, or where one map there has the same axes and nearly the same values. The S38 has no older
definition; its main maps are named by comparison with the M1.3. Everything else is listed as an unidentified
map with raw values.
The 4-cylinder M1.7 units have their own script, build_m17_xdf.py.
"""
import difflib
import gzip
import json
import os
import re
import sys
import zlib
from xml.sax.saxutils import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ecutool  # noqa: E402
from build_m17_xdf import MAIN, Read as M17Read, bosch, embedded, labels  # noqa: E402
import m331_names  # noqa: E402

RAW, FUEL, SPEED = ("raw", "x", 0), ("factor", "x*0.0078125", 3), ("rpm", "x*10", 0)
DEG22, DEG45 = ("° BTDC", "x*0.75-22.5", 2), ("° BTDC", "x*0.75-45", 2)
LOAD, VOLT, MS = ("ms", "x*0.05", 2), ("V", "x*0.0681", 1), ("ms", "x*0.01", 2)
TEMP1, TEMP3 = ("°C", "x*0.633-31.6", 1), ("°C", "x*0.75-48", 1)
FUELC, IGNC, IDLEC, SENS, VANOS, LIMC, OTHER = ("Fuel", "Ignition Timing", "Idle Speed Target", "Sensors", "VANOS", "Limiters",
                                                "Unidentified maps")
IGN = "ignition"       # the scale differs between versions; see ign_scale


def ax(name, scale):
    return (name, *scale)


RPM = ("Engine speed", "rpm", "x*40", 0)


def axes1(rpm, load):
    return {rpm: RPM, load: ax("Load", LOAD), 0x38: ax("Coolant temperature", TEMP1), 0x37: ax("Intake air temperature", TEMP1),
            0x36: ax("Battery voltage", VOLT)}


def axes3(rpm, load, ect, bat, extra=()):
    return {rpm: RPM, load: ax("Load", LOAD), ect: ax("Coolant temperature", TEMP3), bat: ax("Battery voltage", VOLT), **dict(extra)}


M33 = axes3(0xD0, 0xD5, 0xD7, 0xD8, {0xCC: ax("Throttle", RAW), 0x1C: ("Road speed", "km/h", "x*1.102", 0)}.items())
M31A, M31B = axes3(0xCD, 0xD2, 0xD4, 0xD5), axes3(0xCF, 0xD5, 0xD7, 0xD8)
SENSOR = ("Sensor reading", "raw", "x", 0)

DWELL = ("Ignition - Coil Dwell", IGNC, RAW, "Coil charging by engine speed and battery voltage.")
CURVE = ("Temperature Sensor Curve", SENS, "temp", "Turns a temperature sensor reading into temperature.")
FACTOR = "Fuel factor on the measured load; 1.000 is no change and higher is richer."
ANGLE = "Ignition angle; a higher number is earlier."
ENRICH = "Extra fuel while the engine is cold."
IDLE = "Target idle speed by coolant temperature."


def fuel(t, more=""):
    return "Fuel - " + t, FUELC, FUEL, FACTOR + more


def ign(t, more=""):
    return "Ignition - " + t, IGNC, IGN, ANGLE + more


def raw(t, cat, desc=""):
    return t, cat, RAW, desc


SETS = " The ECU holds several sets; which one it uses was not worked out, so change them all alike."
INJ = raw("Fuel - Injector Dead Time", FUELC, "Injector opening delay by battery voltage.")
ACCEL = raw("Fuel - Acceleration Enrichment", FUELC, "Extra fuel when the throttle opens.")

# software of the older definition -> (its name in xdf/, {place in the ECU's map list: (title, category, scale, description)})
N705 = {1: CURVE, 11: INJ, 21: ACCEL, 27: fuel("Idle"), 40: raw("Fuel - Engine Temperature Enrichment 1", FUELC, ENRICH),
        39: raw("Fuel - Engine Temperature Enrichment 2", FUELC, ENRICH), 69: raw("Fuel - Cranking 1", FUELC), 31: raw("Fuel - Cranking 2", FUELC),
        118: ign("Idle"), 114: ign("Cranking 1"), 135: ign("Cranking 2"), 127: DWELL,
        88: ign("Coolant Temperature Addition", " 0 is no change."), 113: ign("Engine Speed Addition", " 0 is no change."),
        164: raw("Fuel - Lambda Adaptation", FUELC), 168: raw("Fuel Tank Vent Valve 1", "Emissions"), 174: raw("Fuel Tank Vent Valve 2", "Emissions"),
        204: ("Idle Speed - Automatic in Drive, A/C Off", IDLEC, SPEED, IDLE), 205: ("Idle Speed - Automatic in Drive, A/C On", IDLEC, SPEED, IDLE),
        206: ("Idle Speed - Park or Neutral", IDLEC, SPEED, IDLE + " Manual cars should use this one.")}
N705.update({i: fuel(f"Full Load - Set {n}", SETS) for n, i in enumerate((28, 46, 79, 66), 1)})
N705.update({i: fuel(f"Part Load - High Load - Set {n}", SETS) for n, i in enumerate((82, 84, 85, 87), 1)})
N705.update({i: fuel(f"Part Load - Low Load - Set {n}", SETS) for n, i in enumerate((83, 86), 1)})
N705.update({i: ign(f"Full Load - Set {n}", SETS) for n, i in enumerate((119, 130, 140, 148), 1)})
N705.update({i: ign(f"Part Load - High Load - Set {n}", SETS) for n, i in enumerate((153, 155, 157, 159), 1)})
N705.update({i: ign(f"Part Load - Low Load - Set {n}", SETS) for n, i in enumerate((156, 154, 158), 1)})
N705.update({i: raw(f"Fuel - Intake Air Temperature Trim {n}", FUELC) for n, i in enumerate((18, 45, 57, 78), 1)})
N705.update({i: raw(f"Ignition - Coolant and Intake Air Correction {n}", IGNC) for n, i in enumerate((122, 150), 1)})
N705.update({i: raw(f"Automatic Gearbox Torque Control {n}", "Gearbox") for n, i in enumerate((123, 133, 151, 144), 1)})
N705.update({i: raw(f"Closed Loop Idle Speed {n}", "Idle Control") for n, i in enumerate((184, 185, 189, 190, 191), 1)})

N179 = {1: CURVE, 37: fuel("Full Load 1"), 50: fuel("Full Load 2", " The older definition calls this one idle, but it covers every engine speed up to the limit."),
        64: fuel("Part Load - Low Load 1", SETS), 65: fuel("Part Load - Low Load 2", SETS), 67: fuel("Part Load - High Load", SETS), 83: ign("Idle"),
        92: DWELL, 111: ign("Full Load"), 124: ign("Part Load - Low Load 1", SETS), 129: ign("Part Load - Low Load 2", SETS),
        130: ign("Part Load - High Load", SETS), 169: ("Idle Speed - A/C On", IDLEC, SPEED, IDLE), 170: ("Idle Speed - A/C Off", IDLEC, SPEED, IDLE)}
N153 = {1: CURVE, 8: INJ, 15: raw("Fuel - Intake Air Temperature Trim", FUELC), 18: ACCEL, 24: fuel("Idle"), 25: fuel("Full Load"),
        37: raw("Fuel - Engine Temperature Enrichment", FUELC, ENRICH), 39: fuel("Part Load - High Load"), 40: fuel("Part Load - Low Load"),
        53: ign("Idle"), 54: ign("Full Load"), 62: DWELL, 66: ign("Part Load - High Load"), 67: ign("Part Load - Low Load"),
        74: raw("Closed Loop Idle Speed", "Idle Control"), 75: raw("Idle Speed on Deceleration", "Idle Control"),
        84: raw("Open Loop Idle", "Idle Control"), 90: raw("Idle Valve Voltage Correction", "Idle Control"),
        95: raw("Lambda Control", FUELC)}
V12IGN = " The angle scale of the V12 is not confirmed, so the values are raw."


def v12ign(t):
    return "Ignition - " + t, IGNC, RAW, ANGLE + V12IGN


N352 = {1: CURVE, 15: raw("Fuel - Intake Air Temperature Trim", FUELC), 23: fuel("Idle"), 24: fuel("Full Load"), 43: fuel("Part Load - High Load"),
        44: fuel("Part Load - Low Load"), 67: v12ign("Full Load"), 75: DWELL, 82: v12ign("Idle"), 86: v12ign("Part Load - High Load"),
        87: v12ign("Part Load - Low Load 1"), 88: v12ign("Part Load - Low Load 2"),
        **{i: (f"Idle Speed {n}", IDLEC, SPEED, IDLE) for n, i in enumerate((105, 107, 114), 1)}}
N156 = {1: CURVE, 13: raw("Fuel - Intake Air Temperature Trim", FUELC, "The older definition calls this one idle fuel, but its axis is intake air temperature."),
        22: fuel("Full Load"), 41: fuel("Part Load - High Load"), 42: fuel("Part Load - Low Load"), 63: DWELL,
        69: v12ign("Part Load - High Load 1"), 72: v12ign("Part Load - High Load 2"),
        70: v12ign("Part Load - Low Load 1"), 71: v12ign("Part Load - Low Load 2"), 73: v12ign("Part Load - Low Load 3")}

RET, ADV = " - VANOS Retarded", " - VANOS Advanced"
N965 = {2: CURVE, 1: fuel("Cranking"), 19: ("Fuel - Injector Dead Time", FUELC, MS, "Injector opening delay by battery voltage."), 20: ACCEL,
        3: raw("VANOS Part Load Dwell - Retarded", VANOS), 4: raw("VANOS Part Load Dwell - Advanced", VANOS),
        5: raw("VANOS Full Load Dwell - Retarded", VANOS), 6: raw("VANOS Full Load Dwell - Advanced", VANOS),
        11: ("VANOS Minimum Load to Advance", VANOS, LOAD, ""), 12: ("VANOS Maximum Load to Retard", VANOS, LOAD, ""),
        34: raw("Fuel - Engine Temperature Enrichment - Park or Neutral", FUELC, ENRICH),
        35: raw("Fuel - Engine Temperature Enrichment - Automatic in Drive", FUELC, ENRICH), 38: raw("Fuel - Cold Idle Enrichment", FUELC, ENRICH),
        45: fuel("Idle"), 46: fuel("Full Load" + RET), 47: fuel("Full Load" + ADV), 48: fuel("Part Load" + RET), 49: fuel("Part Load" + ADV),
        55: ("Limp Mode Load (Air Mass Meter Failed)", SENS, LOAD, "Load by engine speed and throttle."),
        66: ("Rev Limit by Road Speed", LIMC, ("rpm", "x*40", 0), "Fuel is cut above this engine speed."),
        72: ign("Idle Temperature Correction 1", " 0 is no change."), 73: ign("Idle Temperature Correction 2", " 0 is no change."),
        75: ign("Idle 1"), 76: ign("Idle 2 (automatic in Drive)"), 77: ign("Full Load" + RET), 78: ign("Full Load" + ADV),
        84: ign("Part Load" + RET), 85: ign("Part Load" + ADV), 90: DWELL, 93: raw("Fuel Tank Vent Valve", "Emissions"),
        111: raw("Idle Air Control", "Idle Control"), 112: raw("Deceleration Fuel", FUELC),
        **{102 + n: (f"Lambda Control Off Above Load {n}", FUELC, LOAD, "") for n in range(1, 5)},
        **{i: (f"Idle Speed {n}", IDLEC, SPEED, IDLE + " The older definitions disagree on which gearbox and A/C state each one is for.")
           for n, i in enumerate((121, 122, 123, 125), 1)}}
LIMP = raw("Injection Time Correction - Limp Mode", FUELC)
N951 = {0: CURVE, 13: LIMP, 14: raw("Fuel - Engine Temperature Enrichment - Park or Neutral", FUELC, ENRICH),
        18: raw("Fuel - Engine Temperature Enrichment - Automatic in Drive", FUELC, ENRICH), 24: fuel("Idle"), 25: fuel("Full Load"), 26: fuel("Part Load"),
        54: ign("Idle"), 56: ign("Full Load"), 57: ign("Part Load"), 61: DWELL,
        86: ("Idle Speed - Base", IDLEC, SPEED, IDLE), 87: ("Idle Speed - A/C On", IDLEC, SPEED, IDLE), 88: ("Idle Speed - Automatic in Drive", IDLEC, SPEED, IDLE)}
N599 = {0: CURVE, 13: LIMP, 24: fuel("Idle"), 25: fuel("Full Load"), 26: fuel("Part Load"), 56: ign("Idle"), 58: ign("Full Load"), 59: ign("Part Load")}
N404 = {3: CURVE, 16: raw("Injection Time Correction", FUELC), 28: fuel("Idle"), 29: fuel("Full Load"), 30: fuel("Part Load"), 55: ign("Idle"),
        57: ign("Full Load"), 62: ign("Part Load"), 67: DWELL}
N075 = {0: CURVE, 24: fuel("Idle"), 25: fuel("Full Load"), 26: fuel("Part Load"), 50: ign("Idle"), 52: ign("Full Load"), 57: ign("Part Load"), 62: DWELL,
        85: ("Idle Speed 1", IDLEC, SPEED, IDLE), 87: ("Idle Speed 2", IDLEC, SPEED, IDLE)}
# The S38 (one read, no older definition). Its list has the same groups in the same order as the M1.3 list: full load
# fuel by engine speed, part load fuel in low and high load tables, dwell, full load ignition, part load ignition.
NS38 = {1: CURVE, 118: DWELL}
NS38.update({i: fuel(f"Full Load - Set {n}", SETS) for n, i in enumerate((28, 58, 74), 1)})
NS38.update({i: fuel(f"Part Load - High Load - Set {n}", SETS) for n, i in enumerate((79, 83, 86), 1)})
NS38.update({i: fuel(f"Part Load - Low Load - Set {n}", SETS) for n, i in enumerate((80, 81, 82, 84, 85, 87, 88), 1)})
NS38.update({i: ign(f"Full Load - Set {n}", SETS) for n, i in enumerate((111, 122, 128, 135, 136), 1)})
NS38.update({i: ign(f"Part Load - High Load - Set {n}", SETS) for n, i in enumerate((137, 139, 144, 147, 149), 1)})
NS38.update({i: ign(f"Part Load - Low Load - Set {n}", SETS) for n, i in enumerate((138, 140, 141, 142, 143, 145, 146, 148, 150, 151), 1)})
S38 = "1267356163"

ANCHORS = {"1267355705": ("BMW_M20B25_ecu173_sw705", N705), "1267356334": ("BMW_DME_179", N179), "1267355367": ("BMW87_E30_153dme", N153),
           "1267356566": ("BMW_850i_ecu352_soft566", N352), "1267356101": ("750iL_156", N156), "1267357965": ("BMW_506_CHIP_965__public", N965),
           "1267357951": ("BMW_dme405_soft951", N951), "1267358599": ("BMW_ecu402_soft599", N599), "1267357689": ("BMW_dme_404", N404),
           "1267357081": ("E36_EuroM3_dme075", N075),
           S38: (None, NS38),                                   # named in this project
           "1267356378": ("M1.7_0261200175_1267356378", None)}      # names come from build_m17_xdf.py

# hardware -> (DME type, car, software whose names apply, axis inputs)
A1, A1OLD = axes1(0x3B, 0x40), axes1(0x3A, 0x42)
HARDWARE = {"0261200150": ("M1.1", "M30 6-cyl", "1267356334", A1OLD), "0261200152": ("M1.1", "E30/E34 M20 6-cyl", "1267355367", A1OLD),
            "0261200153": ("M1.1", "E30 325i M20", "1267355367", A1OLD), "0261200164": ("M1.1", "E30 M20 6-cyl", "1267355367", A1OLD),
            "0261200156": ("M1.2", "E32 750iL M70 V12", "1267356101", A1OLD), "0261200352": ("M1.7", "E31/E32 M70 V12", "1267356566", A1),
            "0261203069": ("M1.7", "E31 850CSi S70 V12", "1267356566", A1), "0261200172": ("M1.3", "M20 6-cyl", "1267355705", A1),
            "0261200173": ("M1.3", "E30/E34 M20B25", "1267355705", A1), "0261200380": ("M1.3", "M20B25", "1267355705", A1),
            "0261200381": ("M1.3", "M20 6-cyl", "1267355705", A1), "0261200178": ("M1.3", "M30 6-cyl", "1267356334", A1),
            "0261200179": ("M1.3", "M30B35", "1267356334", A1), "0261200157": ("M1.3", "E30/E36 M40 4-cyl", "1267356378", A1),
            "0261200350": ("M1.x", "E34 M5 S38B36", S38, A1OLD),
            "0261200400": ("M3.1", "M50 6-cyl", "1267357951", M31A), "0261200402": ("M3.1", "E34 M50 6-cyl", "1267358599", M31B),
            "0261200403": ("M3.1", "E36 M50 6-cyl", "1267357951", M31A), "0261200405": ("M3.1", "M50 6-cyl", "1267357951", M31A),
            "0261200404": ("M3.3", "M60 V8", "1267357689", M33), "0261203484": ("M3.3", "M60 V8", "1267357689", M33),
            "0261200412": ("M3.3", "E34 M5 S38 6-cyl", "1267357081", M33), "0261203075": ("M3.3", "E36 M3 3.0 Euro", "1267357081", M33),
            "0261200413": ("M3.3.1", "M50TU / S50US / Alpina B3", "1267357965", M33), "0261203506": ("M3.3.1", "E36 M3 S50US", "1267357965", M33)}


def header(d, at):
    """(input, address of the steps, breakpoints, address after) of the axis header at `at`, or None."""
    n = d[at + 1] if at + 1 < len(d) else 0
    if not 1 <= n <= 40 or at + 2 + n > len(d):
        return None
    pts, v = [], 256
    for step in reversed(d[at + 2:at + 2 + n]):
        v -= step
        pts.insert(0, v)
    if v < 0 or any(b <= a for a, b in zip(pts, pts[1:])):
        return None
    return d[at], at + 2, pts, at + 2 + n


class Read:
    """The list of maps in one read. shape[address] = (row axis or None, column axis, address of the values)."""

    def __init__(self, d, m3=None):
        self.d, self.shape, self.skipped = d, {}, []
        be = lambda a: d[a] << 8 | d[a + 1]
        if m3:
            le, base = lambda a: d[a] | d[a + 1] << 8, m3["base"]
            self.cal, _, self.mid, lst, end = m3["table"]
            end = end if end > lst else lst + 0x400           # an edited file may end its checksum early
            self.maps, a = [], lst + 2
            top = lst + 2 if lst > self.mid + 0x800 else end      # Alpina keeps the list in front of the maps
            while a < end and self.cal < le(a) - base < top:
                self.maps.append(le(a) - base)
                a += 2
            last = lst if top != end else end - 2
        else:                                      # the longest run of addresses that starts with the lowest one
            self.maps, last = [], None
            for t in range(0x4000, 0x7000, 2):
                lo, run, x = be(t), [], t
                if not t + 160 < lo < t + 0x500 or not header(d, lo):
                    continue
                while x < lo and lo <= be(x) < min(0x7F00, lo + 0x1C00):
                    run.append(be(x))
                    x += 2
                if len(run) > len(self.maps):
                    self.maps = run
        assert len(self.maps) >= 90, f"map list not found ({len(self.maps)} maps)"
        starts = sorted(set(self.maps))
        shared = []                                # axis headers without values; the maps after them use these
        for at, end in zip(starts, starts[1:] + [last]):
            s = self.measure(at, end, shared, bool(m3)) if end else None
            if s == "axis":
                continue
            if s:
                self.shape[at] = s
            else:
                self.skipped.append(at)

    def measure(self, at, end, shared, m3):
        d, one = self.d, header(self.d, at)
        if m3 and shared and end - at == len(shared[-1][2]):
            return None, shared[-1], at
        if m3 and len(shared) > 1 and end - at == len(shared[-1][2]) * len(shared[-2][2]) and shared[-1][3] == at - self.gap:
            self.gap += end - at
            return shared[-2], shared[-1], at
        if one and one[3] == end and m3:
            if shared and shared[-1][3] != at:
                shared.clear()
            shared.append(one)
            self.gap = 0
            return "axis"
        if one and one[3] + len(one[2]) == end:
            return None, one, one[3]
        two = one and header(d, one[3])
        if two and two[3] + len(one[2]) * len(two[2]) == end:
            return one, two, two[3]
        return None

    def sigs(self, axes):
        """Per place in the list, the axes of the map there, written so that lists can be compared."""
        out = []
        for m in self.maps:
            s = self.shape.get(m)
            out.append(" ".join(f"{axes.get(a[0], (hex(a[0]),))[0]}/{len(a[2])}" for a in s[:2] if a) if s else "none")
        return out


def rev_limits(d):
    """M1.3 and V12: addresses of the rev limit bytes, one per parameter block, as in build_m17_xdf.py."""
    be = lambda a: d[a] << 8 | d[a + 1]
    cmp = list(re.finditer(rb"\x74(.)\x93\xb5\x3e.\x74(.)\x93\xb5\x3d", d, re.S))
    if not cmp:
        return []
    exp, mant = cmp[-1][1][0], cmp[-1][2][0]
    ptr = sorted({be(m.start() + 0x7001) for m in re.finditer(rb"\x90[\x41-\x46]", d[0x7000:0x7FFD])})
    return [p + mant for p in ptr if d[p + exp] == 3 and 0x80 <= d[p + mant] <= 0xB0]


def ign_scale(kind, sw):
    # 30 raw is "no correction" in the M1.x, M3.1 and early M3.3 maps, 60 in the later ones; see findings/18
    return DEG45 if kind == "M3.3.1" or sw in ("1267357689", "1267358582", "1267357934") else DEG22


# The other M1.7 names were read from the M1.7 program, and the M1.3 program has not been checked for them.
M17_KEEP = re.compile(r"(Fuel|Ignition) - (Part Load|Idle|Full Load)( - |$)|Ignition - (Coil Dwell|Hot Engine Retard)( - |$)|"
                      r"Fuel - (Injector Dead Time|Intake Air Temperature Correction|Engine Temperature Enrichment)( - |$)|Idle Speed Target|" + CURVE[0])

M17_NUMBERED = {"Idle Speed Target - Automatic in Drive": "Idle Speed Target 2",
                "Idle Speed Target - Automatic in Drive, A/C On": "Idle Speed Target 3",
                "Idle Speed Target - Manual or Neutral": "Idle Speed Target 4"}


def m17_names(d, maps):
    """The names build_m17_xdf.py gives a read, by place in the list of maps. Which set is the default was only worked out there."""
    out = {}
    for at, (title, cat, scale, desc, _) in M17Read(d).names.items():
        if not M17_KEEP.match(title):
            continue
        title = M17_NUMBERED.get(title, title)
        scale = "temp" if title == CURVE[0] else IGN if "BTDC" in scale[0] else scale
        out[maps.index(at)] = title.replace(" (default)", ""), cat, scale, desc.replace(MAIN, SETS.strip()).split(" Name from")[0]
    return out


def carry(names, mine, theirs):
    """Move {place: name} from one list to another through runs of at least six maps with equal axes."""
    if mine == theirs:
        return dict(names)
    out = {}
    for a, b, n in difflib.SequenceMatcher(None, theirs, mine, False).get_matching_blocks():
        if n >= 6:
            out.update({b + i - a: names[i] for i in names if a <= i < a + n})
    return out


def cells(r, at):
    """The bytes of the map at `at`."""
    rows, cols, val = r.shape[at]
    return r.d[val:val + len(cols[2]) * (len(rows[2]) if rows else 1)]


def carry_values(names, mine, theirs, r, ar):
    """Move {place: name} to the one map with the same axes whose bytes are mostly equal, if there is just one."""
    out = {}
    for i, name in names.items():
        if ar.maps[i] not in ar.shape or len(set(cells(ar, ar.maps[i]))) < 4 or len(cells(ar, ar.maps[i])) < 8:
            continue
        a, found = cells(ar, ar.maps[i]), {}
        for j, sig in enumerate(mine):
            if sig == theirs[i]:
                found.setdefault(r.maps[j], (sum(x == y for x, y in zip(a, cells(r, r.maps[j]))) / len(a), j))
        best = sorted(found.values(), reverse=True)
        if best and best[0][0] >= 0.6 and (len(best) < 2 or best[1][0] < best[0][0] - 0.3):
            out[best[0][1]] = name
    return out


def core(title):
    """The name without its number and remarks in brackets."""
    return re.sub(r"( - Set| - Variant)? \d$|\(.*?\)", "", title).strip()


def all_names(sw, hw, r, found):
    """{place: (title, category, scale, description)}. The DME's own older definition comes first; the others add maps it lacks."""
    own, axes = HARDWARE[hw][2], lambda h: HARDWARE.get(h, HARDWARE["0261200157"])[3]
    mine, out, more = r.sigs(axes(hw)), {}, {}
    for anchor in sorted(ANCHORS, key=lambda a: a != own):
        ad, ahw, ar, _ = found[anchor]
        if hasattr(ar, "cal") != hasattr(r, "cal") or anchor == S38 != sw:       # M1.x and M3.x lists have nothing in common
            continue
        names, theirs = ANCHORS[anchor][1] or m17_names(ad, ar.maps), ar.sigs(axes(ahw))
        by_list, by_value = carry(names, mine, theirs), {} if anchor == sw else carry_values(names, mine, theirs, r, ar)
        src = f"Name from the {ANCHORS[anchor][0]} definition"
        for how, got in ((", matched to this software by its place in the ECU's map list and its axes.", by_list),
                         (", matched to this software by its axes and its values.", by_value)):
            for i, (title, cat, scale, desc) in got.items():
                if sw == S38 != anchor and cat != IGNC:          # its idle maps hold quite different values, and the M5 had no automatic
                    continue
                text = desc + " " + ("Named in this project by comparing the ECU's map list, axes and values with the M1.3; no older definition exists."
                                     if anchor == S38 else src + ("." if anchor == sw else how))
                if anchor == own and got is by_list:
                    out[r.maps[i]] = title, cat, scale, text.strip()
                elif got is by_value or "Part Load" not in title:       # these sets differ too much between DMEs to go by place alone
                    if cat == IDLEC:
                        title, text = "Idle Speed", IDLE + " Which gearbox and A/C state it is for is not known. " + src + how
                    more.setdefault(r.maps[i], []).append((core(title), cat, RAW if scale == MS else scale, text.strip()))
    titles = {n[0] for n in out.values()}
    for at in sorted(more, key=r.maps.index):
        if at in out or len({n[0] for n in more[at]}) > 1:             # known already, or the definitions disagree
            continue
        title, *rest = more[at][0]
        n = next(n for n in range(1, 99) if (f"{title} {n}" if n > 1 else title) not in titles and (n > 1 or f"{title} 1" not in titles))
        title = f"{title} {n}" if n > 1 else title
        titles.add(title)
        out[at] = (title, *rest)
    return out


def build(d, hw, sw, r, names, good):
    kind, car, _, axes = HARDWARE[hw]
    m3 = kind.startswith("M3")
    items, cats, titles, named = [], {}, set(), 0

    def begin(tag, title, desc, cat):
        assert title not in titles, title
        titles.add(title)
        uid = zlib.crc32(f"{sw}/{title}".encode()) & 0xFFFFFF
        return (f'<{tag} uniqueid="0x{uid:X}"><title>{escape(title)}</title><description>{escape(desc)}</description>'
                f'<CATEGORYMEM index="0" category="{cats.setdefault(cat, len(cats) + 1)}"/>')

    def table(title, desc, cat, cells, scale, x="", y=""):
        unit, eq, dp = scale
        items.append(begin("XDFTABLE", title, desc, cat) + x + y + '<XDFAXIS id="z">' + cells
                     + f'<units>{escape(unit)}</units><decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFAXIS></XDFTABLE>')

    def constant(title, desc, cat, cells, scale):
        unit, eq, dp = scale
        items.append(begin("XDFCONSTANT", title, desc, cat)
                     + f'<units>{unit}</units>{cells}<decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFCONSTANT>')

    if m3:
        # the limit follows the injector constant; it is the engine speed times four (26000 = 6500 rpm)
        head = bytes(d[r.cal:r.cal + 0x60])
        at = next((head.index(k) for k in (b"\xD6\xA9\x90\x65", b"\x60\xB4\x90\x65") if k in head), None)
        if at is not None:
            constant("Rev Limit", "Fuel is cut above this engine speed. Stored as engine speed times four.", LIMC,
                     embedded(r.cal + at + 2, 16).replace('flags="0x00"', 'flags="0x02"'), ("rpm", "x*0.25", 0))
        table("Air Mass Meter Curve", "Air mass by meter voltage, 256 steps read left to right and then down. The kg/h scale is from the older "
              "definitions and is approximate.", SENS, embedded(r.mid + 2, 16, 16, 16).replace('flags="0x00"', 'flags="0x02"'), ("kg/h", "x/4.6", 1),
              labels("x", "Step", range(16)), labels("y", "Step, first in the row", range(0, 256, 16)))
    else:
        for i, at in enumerate(rev_limits(d)):
            constant(f"Rev Limit {i + 1}", "Fuel is cut above this engine speed. The ECU keeps a copy in each parameter block, so change them all alike. "
                     "The rpm scale is approximate.", LIMC, embedded(at), ("rpm", "912500/x", 0))
        afm = [i - 16 for i in range(0x4000, 0x7000) if d[i:i + 3] in (b"\x81\x84\x86", b"\x81\x84\x88") and d[i - 16] >= 0x80]
        if afm:
            at, sect = min(afm), labels("x", "Sensor reading from", [i * 32 for i in range(8)])
            note = " Air flow = factor x fine factor x 2^exponent. The top 3 bits of the sensor reading pick the section, the lower 5 the fine factor."
            table("Air Flow Meter - Factors", "Air flow meter curve, one factor per section." + note, SENS, embedded(at, 8, 1, 8), RAW, sect)
            table("Air Flow Meter - Exponents", "Air flow meter curve, power of two per section." + note, SENS, embedded(at + 8, 8, 1, 8, True), RAW, sect)
            table("Air Flow Meter - Fine Factors", "Air flow meter curve inside a section." + note, SENS, embedded(at + 16, 8, 1, 32), RAW,
                  labels("x", "Sensor reading, added to the section start", range(32)))
    extra = len(items)

    order = sorted(r.shape, key=lambda a: (a not in names, r.maps.index(a)))
    for at in order:
        rows, cols, val = r.shape[at]
        look = lambda a: axes.get(a[0], (f"Input 0x{a[0]:02X}", "raw", "x", 0))
        n_rows, n_cols, x_axis = len(rows[2]) if rows else 1, len(cols[2]), look(cols)
        if at in names:
            title, cat, scale, desc = names[at]
            named += 1
            if scale == IGN:
                scale = ign_scale(kind, sw)
            elif scale == "temp":
                scale, x_axis = TEMP3 if m3 else TEMP1, SENSOR
        else:
            what = " x ".join(look(a)[0].lower() for a in (rows, cols) if a)
            title, cat, scale = f"Map {r.maps.index(at):03d}: {what} ({n_rows}x{n_cols})", OTHER, RAW
            desc = "Found through the ECU's own list of maps. What it controls is not known, so the values are raw bytes."
        table(title, desc, cat, embedded(val, 8, n_rows, n_cols), scale, bosch("x", cols, x_axis), bosch("y", rows, look(rows)) if rows else "")

    name = f"{kind}_{hw}_{sw}"
    edited = ". Its checksum rule is not confirmed, because only one read of this unit is known" if sw == S38 else "" if good else ". Made from a read whose checksum is wrong, so that file was edited or misread; the map addresses line up"
    head = (f'<XDFHEADER><flags>0x1</flags><fileversion>1.0</fileversion><deftitle>BMW Bosch Motronic {kind} {hw} software {sw}</deftitle>'
            "<description>Map addresses and axes read from the ECU's own list of maps. Bosch axes are stored as differences, which plain XDF "
            "cannot express: the page reads them live from BOSCHAXIS, and the labels hold the breakpoints of the read used for other "
            "editors.</description><author>this project</author><BASEOFFSET offset=\"0\" subtract=\"0\"/>"
            '<DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="0" float="0"/>'
            f'<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x{len(d):X}" regionflags="0x0" name="EPROM" desc="EPROM"/>'
            + "".join(f'<CATEGORY index="{i - 1}" name="{escape(n)}"/>' for n, i in cats.items()) + "</XDFHEADER>")
    text = f'<?xml version="1.0" encoding="utf-8"?>\n<XDFFORMAT version="1.50">{head}{"".join(items)}</XDFFORMAT>'
    if kind == "M3.3.1":
        text = m331_names.improve(text, sw)
    with open(os.path.join(ROOT, "xdf", name + ".xdf.gz"), "wb") as f:
        f.write(gzip.compress(text.encode("utf-8"), 9, mtime=0))
    rest = len(items) - named - extra
    if kind == "M3.3.1":
        named, rest = m331_names.counts(text)
        extra = 0
    print(f"{name}: {len(items)} items, {extra} constants and sensor curves, {named} names, {rest} unidentified{'' if good else ' (WRONG CHECKSUM)'}"
          + (f", {len(r.skipped)} left out: " + ", ".join(hex(a) for a in r.skipped) if r.skipped else ""))
    main_maps = "including the fuel and ignition maps, " if any("Ignition - Part Load" in t for t in titles) else ""
    return {"file": name + ".xdf.gz", "name": name, "binSize": len(d), "mask": f"{car} ({kind}, {hw})",
            "app": f"Bosch {kind} {hw}, software {sw}. {named + extra} named items {main_maps}plus {rest} unidentified maps shown as raw values{edited}",
            "version": sw, "m3" if m3 else "m17": sw, "checked": good}


def main(paths):
    found = {}
    for p in paths:
        d = ecutool.one_copy(open(p, "rb").read())
        v = ecutool.detect_version(d)
        m = v.get("m17") or v.get("m3")
        if not m or m["hw"] not in HARDWARE and m["sw"] not in ANCHORS:
            sys.exit(f"{p}: not a read this script knows")
        if m["sw"] != S38 and not all(blk["layout_ok"] for blk, *_ in ecutool.cs_status(d)):
            sys.exit(f"{p}: this checksum layout is not known")
        good = all(ok for *_, ok in ecutool.cs_status(d))
        if m["sw"] not in found or good and not found[m["sw"]][3]:
            found[m["sw"]] = (d, m["hw"], Read(d, v.get("m3")), good)
    if set(ANCHORS) - set(found):
        sys.exit("reads of these software numbers are needed for the names: " + ", ".join(sorted(set(ANCHORS) - set(found))))
    entries = []
    for sw, (d, hw, r, good) in sorted(found.items(), key=lambda x: (x[1][1], x[0])):
        if hw not in HARDWARE:
            continue                               # only given for its names
        entries.append(build(d, hw, sw, r, all_names(sw, hw, r, found), good))
    path = os.path.join(ROOT, "xdf", "index.json")
    index = json.load(open(path, encoding="utf-8"))
    new = {e["file"]: e for e in entries}
    index = [new.pop(e["file"], e) for e in index] + list(new.values())
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1:]) if len(sys.argv) > 1 else sys.exit(__doc__)
