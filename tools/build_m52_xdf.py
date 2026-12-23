"""Build the three Bosch M5.2 (BMW M44) map definitions in xdf/ from the dumps in dumps/.

Table names, scalings and scalar addresses come from the RomRaider definitions by ba114 and
contributors (github.com/ba114/M5.2). Map addresses, sizes and axes are read from the ECU's own
map directory, so nothing here is a hand-copied map address. How that works: findings/11_M52_maps.md

    python tools/build_m52_xdf.py
"""
import gzip
import os
import zlib
from xml.sax.saxutils import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SIZE = 0x4000                       # the 16 KB calibration; ECU address = offset + 0x8000

# axis source byte (the ECU's RAM address of the input) -> name, unit, equation, decimals
RPM, LOAD = ("Engine speed", "rpm", "x*40", 0), ("Load", "ms", "x*0.05", 2)
ECT, IAT = ("Coolant temperature", "°C", "x*0.75-48", 0), ("Intake air temperature", "°C", "x*0.75-48", 0)
AXES = {0x6C: RPM, 0x71: LOAD, 0x73: ECT, 0x6F: IAT,
        0x74: ("Battery voltage", "V", "x*0.094309", 1), 0x68: ("Throttle position", "%", "x*0.390625", 1)}
SENSOR_V = ("Sensor voltage", "V", "x*0.019608", 2)
THROTTLE = ("Throttle position", "%", "x*0.390625", 1)
AIRFLOW = ("Air flow", "kg/h", "x*0.5", 0)

DEG = ("°BTDC", "x*0.75-45", 2)
FUEL = ("factor", "x*0.0078125", 3)
IDLE = ("rpm", "x*10", 0)
TEMP = ("°C", "x*0.75-48", 2)
RETARD = ("° retard", "x*0.75", 2)
PCT = ("%", "x*0.390625", 2)

IGN, FUELC, IDLEC, KNOCK = "Ignition Timing", "Fuel", "Idle Speed Target", "Knock"
KFWK = "Total correction = this table multiplied by the matching ECT/IAT Compensation table."
# name -> (category, (unit, equation, decimals), description, axis overrides {position: axis})
MAPS = {
    "ECT Sensor Scaling": ("Sensors Scaling", TEMP, "Coolant temperature sensor curve.", {0: SENSOR_V}),
    "IAT Sensor Scaling": ("Sensors Scaling", TEMP, "Intake air temperature sensor curve.", {0: SENSOR_V}),
    "Fuel Scalar - Idle": (FUELC, FUEL, "Idle fuel multiplier. Higher is richer.", {}),
    "Fuel Scalar - Part Throttle - 1": (FUELC, FUEL, "Part load fuel multiplier. Higher is richer.", {}),
    "Fuel Scalar - Part Throttle - 2": (FUELC, FUEL, "Part load fuel multiplier. Higher is richer.", {}),
    "Injector Dead Time": (FUELC, ("ms", "x*0.012", 3), "Injector opening delay by battery voltage.", {}),
    "Fuel Restore - RPM": ("Deceleration", ("rpm", "x*40", 0), "Below this engine speed the injectors come back on during overrun fuel cut.", {}),
    "Ignition Timing - Full Load": (IGN, DEG, "Ignition map at full load.", {}),
    "Ignition Timing - Part Load - Variant 1": (IGN, DEG, "Part load ignition map.", {}),
    "Ignition Timing - Part Load - Variant 2": (IGN, DEG, "Part load ignition map.", {}),
    "Ignition Timing - Part Load - Knock Limited - Variant 1": (IGN, DEG, "Part load ignition map used when knock limited.", {}),
    "Ignition Timing - Part Load - Knock Limited - Variant 2": (IGN, DEG, "Part load ignition map used when knock limited.", {}),
    "Ignition Timing - Base - ECT/IAT Compensation - Nominal": (IGN, ("° crank", "x*-0.75", 2), KFWK, {}),
    "Ignition Timing - Base - ECT/IAT Compensation - Multiplicative": (IGN, ("factor", "x*0.00390625", 2), KFWK, {}),
    "Ignition Timing - Optimal": (IGN, DEG, "Best-torque ignition angle, used by the torque calculation.", {}),
    "Engine torque at optimal ignition angle": ("Torque", ("Nm", "x*2", 0), "Indicated engine torque.", {}),
    "Closed Loop - Maximum Load": ("Closed Loop", ("ms", "x*0.05", 2), "Short term fuel trim is off above this load.", {}),
    "Calculated TPS": ("Throttle", PCT, "Virtual throttle angle from the bypass correction.", {1: AIRFLOW}),
    "Calculated Load": ("Alpha-N", ("ms", "x*0.05", 2), "Load worked out from throttle and engine speed (Alpha-N).", {1: THROTTLE}),
    "Alpha-N IAT Compensation": ("Alpha-N", FUEL, "Multiplier on the Alpha-N load.", {}),
    "Idle Speed - AT in D/R": (IDLEC, IDLE, "Automatic in Drive or Reverse.", {}),
    "Idle Speed - AT in D/R (A/C on)": (IDLEC, IDLE, "Automatic in Drive or Reverse, A/C compressor on.", {}),
    "Idle Speed - MT or AT in P/N": (IDLEC, IDLE, "Manual, or automatic in Park or Neutral.", {}),
    "Idle Speed - Catalyst Heating": (IDLEC, IDLE, "While catalyst heating is active.", {}),
    "Idle Speed - Unknown A": (IDLEC, IDLE, "Conditions not known.", {}),
    "Idle Speed - Unknown B": (IDLEC, IDLE, "Conditions not known.", {}),
    "Idle Speed - Unknown C": (IDLEC, IDLE, "Conditions not known.", {}),
    "Idle Speed - Unconfirmed 1": (IDLEC, IDLE, "One of the plain idle targets (manual / Park or Neutral, or catalyst heating). Which one is not confirmed on this version.", {}),
    "Idle Speed - Unconfirmed 2": (IDLEC, IDLE, "One of the plain idle targets (manual / Park or Neutral, or catalyst heating). Which one is not confirmed on this version.", {}),
    "Minimum Knock Retard": (KNOCK, RETARD, "Smallest retard applied when knock is detected.", {}),
    "Maximum Knock Retard": (KNOCK, RETARD, "Largest retard applied when knock is detected.", {}),
}
EU_MAPS = {1: "IAT Sensor Scaling", 2: "ECT Sensor Scaling", 38: "Fuel Scalar - Idle", 40: "Fuel Scalar - Part Throttle - 1",
           41: "Fuel Scalar - Part Throttle - 2", 60: "Fuel Restore - RPM", 77: "Ignition Timing - Full Load",
           91: "Ignition Timing - Part Load - Variant 1", 92: "Ignition Timing - Part Load - Variant 2",
           93: "Ignition Timing - Part Load - Knock Limited - Variant 1", 94: "Ignition Timing - Part Load - Knock Limited - Variant 2",
           95: "Ignition Timing - Base - ECT/IAT Compensation - Nominal", 96: "Ignition Timing - Base - ECT/IAT Compensation - Multiplicative",
           110: "Maximum Knock Retard", 111: "Minimum Knock Retard", 121: "Injector Dead Time", 153: "Closed Loop - Maximum Load",
           163: "Idle Speed - AT in D/R", 164: "Idle Speed - AT in D/R (A/C on)", 165: "Idle Speed - MT or AT in P/N",
           166: "Idle Speed - Catalyst Heating", 167: "Idle Speed - Unknown A", 168: "Idle Speed - Unknown B", 169: "Idle Speed - Unknown C",
           181: "Calculated TPS", 182: "Calculated Load", 183: "Alpha-N IAT Compensation",
           202: "Engine torque at optimal ignition angle", 203: "Ignition Timing - Optimal"}
US_MAPS = {1: "IAT Sensor Scaling", 2: "ECT Sensor Scaling", 34: "Fuel Scalar - Idle", 35: "Fuel Scalar - Part Throttle - 1",
           36: "Fuel Scalar - Part Throttle - 2", 47: "Fuel Restore - RPM", 74: "Ignition Timing - Part Load - Variant 1",
           75: "Ignition Timing - Part Load - Knock Limited - Variant 1", 76: "Ignition Timing - Base - ECT/IAT Compensation - Nominal",
           77: "Ignition Timing - Base - ECT/IAT Compensation - Multiplicative", 91: "Maximum Knock Retard", 92: "Minimum Knock Retard",
           102: "Injector Dead Time", 133: "Closed Loop - Maximum Load", 145: "Idle Speed - AT in D/R",
           146: "Idle Speed - AT in D/R (A/C on)", 147: "Idle Speed - Unconfirmed 1", 148: "Idle Speed - Unconfirmed 2",
           149: "Idle Speed - Unknown C", 161: "Calculated TPS", 162: "Calculated Load", 163: "Alpha-N IAT Compensation",
           178: "Engine torque at optimal ignition angle", 179: "Ignition Timing - Optimal"}
# Entries that share a separate axis entry instead of carrying their own: entry -> axis entry.
# "sep" is the one map whose two axes are the two entries before it.
EU_SHARED = {"axes": {97: 16, 105: 10, 115: 10}, "curves": {**{i: 97 for i in range(98, 105)}, **{i: 105 for i in range(106, 113)}, 116: 115, 117: 115},
             "plain": (113, 114), "sep": (131, 132, 133), "knock": 101}
US_SHARED = {"axes": {78: 16, 86: 10, 96: 10}, "curves": {**{i: 78 for i in range(79, 86)}, **{i: 86 for i in range(87, 94)}, 97: 96, 98: 96},
             "plain": (94, 95), "sep": (109, 110, 111), "knock": 82}

VERSIONS = [
    dict(hw="40", market="EURO", ecu="0261203667", dump="EU_m5.2_fullread.bin", directory=0xD32, maps=EU_MAPS, shared=EU_SHARED,
         config=0x5AD, ready=0x788, idle=0xACE, full=0xAD2, rpm=0x6D0, maf=0xADA, faults=(0x4C8, 76)),
    dict(hw="34", market="EURO", ecu="0261203667", dump="EU_318ti_Compact_partial.bin", directory=0xD30, maps=EU_MAPS, shared=EU_SHARED,
         config=0x5AD, ready=0x786, idle=0xACC, full=0xAD0, rpm=0x6CE, maf=0xAD8, faults=(0x4C8, 76)),
    dict(hw="23", market="USA", ecu="0261203668", dump="USA_z3_1.9L_fullread.bin", directory=0xC44, maps=US_MAPS, shared=US_SHARED,
         config=0x5DF, ready=0x7C6, idle=0x9E5, full=0x9E9, rpm=0x714, maf=0x9EE, faults=(0x4F2, 79)),
]


def calibration(name):
    d = open(os.path.join(ROOT, "dumps", name), "rb").read()
    return d if len(d) == SIZE else d[0x8000:0x8000 + SIZE]


def directory(d, at):
    """Map start offsets. The directory's first word is its own address; the rest ascend."""
    word = lambda o: d[o] | d[o + 1] << 8
    assert word(at) == at + 0x8000, "map directory not found"
    out = [at]
    while 0x8000 + out[-1] < word(at + 2 * len(out)) < 0x8000 + SIZE:
        out.append(word(at + 2 * len(out)) - 0x8000)
    return out


def breakpoints(d, at, n):
    """Axis steps are stored as differences counted back from 256."""
    out, v = [], 256
    for i in range(n - 1, -1, -1):
        v -= d[at + i]
        out.insert(0, v)
    return out


def header(d, at):
    """(input, address of the steps, breakpoints) of the axis header at `at`."""
    n = d[at + 1]
    pts = breakpoints(d, at + 2, n)
    assert 2 <= n <= 32 and pts[0] >= 0 and all(b > a for a, b in zip(pts, pts[1:])), f"bad axis at 0x{at:X}"
    return d[at], at + 2, pts


def evaluate(eq, x):
    return eval(eq, {"__builtins__": {}}, {"x": x})


def fmt(v, dp):
    return f"{v:.{dp}f}"


def embedded(at, bits, rows=1, cols=1, stride=0):
    return (f'<EMBEDDEDDATA mmedtypeflags="0x2" mmedaddress="0x{at:X}" mmedelementsizebits="{bits}" '
            f'mmedrowcount="{rows}" mmedcolcount="{cols}"' + (f' mmedmajorstridebits="{stride}"' if stride else "") + "/>")


class Xdf:
    def __init__(self, v):
        self.v, self.cats, self.items, self.titles = v, {}, [], set()

    def begin(self, tag, title, desc, cat):
        assert title not in self.titles, title
        self.titles.add(title)
        c = self.cats.setdefault(cat, len(self.cats) + 1)
        uid = zlib.crc32(f"{self.v['hw']}/{title}".encode()) & 0xFFFFFF
        return (f'<{tag} uniqueid="0x{uid:X}"><title>{escape(title)}</title><description>{escape(desc)}</description>'
                f'<CATEGORYMEM index="0" category="{c}"/>')

    def const(self, title, desc, cat, at, bits, unit, eq, dp):
        self.items.append(self.begin("XDFCONSTANT", title, desc, cat) + f"<units>{escape(unit)}</units>" + embedded(at, bits)
                          + f'<decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFCONSTANT>')

    def table(self, title, desc, cat, at, rows, cols, unit, eq, dp, x="", y="", bits=8):
        self.items.append(self.begin("XDFTABLE", title, desc, cat) + x + y + '<XDFAXIS id="z">' + embedded(at, bits, rows, cols)
                          + f'<units>{escape(unit)}</units><decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFAXIS></XDFTABLE>')

    def write(self):
        v = self.v
        head = (f'<XDFHEADER><flags>0x1</flags><fileversion>1.0</fileversion><deftitle>BMW M44 Bosch M5.2 hw {v["hw"]} ({v["market"]}, {v["ecu"]})</deftitle>'
                '<description>Names and scalings from the RomRaider definitions by ba114 and contributors (github.com/ba114/M5.2); map addresses and axes read from '
                "the ECU's own map directory. Bosch axes are stored as differences, which plain XDF cannot express: the page reads them live from BOSCHAXIS, and the "
                'labels hold the stock breakpoints for other editors.</description>'
                '<author>ba114 and contributors; this project</author><BASEOFFSET offset="0" subtract="0"/>'
                '<DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="1" float="0"/>'
                f'<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x{SIZE:X}" regionflags="0x0" name="Calibration" desc="16 KB at 0x8000 in a full read"/>'
                + "".join(f'<CATEGORY index="{i - 1}" name="{escape(n)}"/>' for n, i in self.cats.items()) + "</XDFHEADER>")
        out = os.path.join(ROOT, "xdf", f'M5.2_hw{v["hw"]}_{v["ecu"]}_{v["market"]}.xdf.gz')
        text = f'<?xml version="1.0" encoding="utf-8"?>\n<XDFFORMAT version="1.50">{head}{"".join(self.items)}</XDFFORMAT>'
        with open(out, "wb") as f:
            f.write(gzip.compress(text.encode("utf-8"), 9, mtime=0))
        return os.path.basename(out)


def labels(letter, unit, values):
    return (f'<XDFAXIS id="{letter}"><units>{escape(unit)}</units><indexcount>{len(values)}</indexcount>'
            + "".join(f'<LABEL index="{i}" value="{escape(str(s))}"/>' for i, s in enumerate(values)) + "</XDFAXIS>")


def bosch(letter, head, axis=None):
    src, at, pts = head
    name, unit, eq, dp = axis or AXES.get(src) or (f"Input 0x{src:02X}", "raw", "x", 0)
    vals = [fmt(evaluate(eq, p), dp) for p in pts]
    return (labels(letter, f"{name}, {unit}", vals)[:-len("</XDFAXIS>")]
            + f'<BOSCHAXIS address="0x{at:X}" input="0x{src:02X}" count="{len(pts)}"/><MATH equation="{eq}"/></XDFAXIS>')


def axis_name(head):
    return AXES.get(head[0], (f"input 0x{head[0]:02X}",))[0].lower()


def build(v):
    d, x = calibration(v["dump"]), Xdf(v)
    maps, sh = directory(d, v["directory"]), v["shared"]
    x.const("Configuration Byte", "Bit 2 (value 4): rear O2 sensor enabled. Bit 6 (value 64): automatic gearbox maps. The other bits are not identified.",
            "Configurations", v["config"], 8, "decimal", "x", 0)
    x.table("OBD2 Readiness Monitors", "One byte per readiness monitor. The meaning of the values is not confirmed.", "Configurations", v["ready"], 1, 6,
            "raw", "x", 0, labels("x", "Monitor", ["EGR", "O2 heater", "O2 sensor", "Secondary air", "Evaporative", "Catalyst"]))
    at, n = v["faults"]
    codes = (f'<XDFAXIS id="y">{embedded(at, 8, 1, n, 16)}<units>Fault code</units><indexcount>{n}</indexcount><MATH equation="x"/></XDFAXIS>')
    x.table("Fault Codes", "Fault number and a second byte for each fault slot.", "Fault codes", at, n, 2, "raw", "x", 0, labels("x", "Byte", ["Code", "Second byte"]))
    x.table("Fault Lamp Byte per Fault Code", "One byte per fault slot, listed by fault code. 0 is reported to switch the warning lamp off for that fault.",
            "Fault codes", at + 2 * n, n, 1, "raw", "x", 0, labels("x", "Byte", ["Value"]), codes)
    assert at + 3 * n == v["config"] - 1 + (v["hw"] == "23"), "fault tables do not end at the configuration byte"
    x.const("RPM limiter", "Rev limit.", "Limiters", v["rpm"], 16, "rpm", "x*0.25", 0)
    x.const("RPM limiter (VSS Error)", "Rev limit when there is no road speed signal.", "Limiters", v["rpm"] + 2, 16, "rpm", "x*0.25", 0)
    x.table("Idle Detection", "Throttle below this counts as idle.", "Throttle", v["idle"], 1, 4, *PCT, labels("x", "Engine speed, rpm", [800, 1120, 1440, 1760]))
    x.table("Full Load Detection", "Throttle above this counts as full load.", "Throttle", v["full"], 1, 4, *PCT, labels("x", "Engine speed, rpm", [800, 2080, 3360, 4640]))
    x.table("MAF Scaling", "Air flow meter curve, 256 points laid out 16 x 16.", "Sensors Scaling", v["maf"], 16, 16, "kg/h", "x*0.212", 2,
            labels("x", "Volts, added to the row", [fmt(i * 5 / 256, 2) for i in range(16)]), labels("y", "Volts", [fmt(i * 80 / 256, 2) for i in range(16)]), bits=16)

    named, other = 0, 0
    for i in range(1, len(maps)):
        start = maps[i]
        length = (maps[i + 1] if i + 1 < len(maps) else len(d)) - start
        if i in sh["axes"] or i in sh["sep"][:2]:
            assert length == 2 + d[start + 1]
            continue
        cols_head, rows_head = None, None
        if i in sh["curves"]:
            cols_head, at = header(d, maps[sh["curves"][i]]), start
            assert length == len(cols_head[2])
        elif i == sh["sep"][2]:
            rows_head, cols_head, at = header(d, maps[i - 2]), header(d, maps[i - 1]), start
            assert length == len(rows_head[2]) * len(cols_head[2])
        elif i in sh["plain"]:
            at = start
        else:
            cols_head = header(d, start)
            at = start + 2 + len(cols_head[2])
            if i + 1 == len(maps):
                assert at + len(cols_head[2]) <= len(d)
            elif at + len(cols_head[2]) != start + length:      # not one axis and its values, so a second axis follows
                rows_head, cols_head = cols_head, header(d, at)
                at = cols_head[1] + len(cols_head[2])
                assert at + len(rows_head[2]) * len(cols_head[2]) == start + length, f"map {i} does not fill its slot"
        k = i - sh["knock"]
        if 0 <= k < 4:
            if k == 0:
                x.table("Knock Detection Factor", "Knock threshold factor, one curve per cylinder. Cylinders are in stored order, which may be firing order.",
                        KNOCK, at, 4, len(cols_head[2]), "factor", "x*0.015625", 2, bosch("x", cols_head), labels("y", "Cylinder", [1, 2, 3, 4]))
                named += 1
            continue
        rows, cols = len(rows_head[2]) if rows_head else 1, len(cols_head[2]) if cols_head else length
        if i in v["maps"]:
            title = v["maps"][i]
            cat, scale, desc, over = MAPS[title]
            named += 1
        else:
            what = " x ".join(axis_name(h) for h in (rows_head, cols_head) if h) or "no axis"
            title, cat, scale, over = f"Map {i:03d}: {what} ({rows}x{cols})", "Unidentified maps", ("raw", "x", 0), {}
            desc = "Found through the ECU's map directory. What it controls is not known, so the values are raw bytes."
            other += 1
        last = 1 if rows_head else 0
        x.table(title, desc, cat, at, rows, cols, *scale, bosch("x", cols_head, over.get(last)) if cols_head else "",
                bosch("y", rows_head, over.get(0)) if rows_head else "")
    return x.write(), named, other, len(x.items)


if __name__ == "__main__":
    for version in VERSIONS:
        name, named, other, total = build(version)
        print(f"{name}: {total} items ({named} named maps, {other} unidentified maps)")
