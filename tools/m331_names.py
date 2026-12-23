"""Extra names, scales and constants for the M3.3.1 definitions (DME 413 and 506).

What each map does comes from the community's shared notes on these DMEs (a Google sheet with emulator tests by olafu,
hairyscreech and others, and https://github.com/NomecOne/BMW-DME-M3.3.1). Only the facts are used, in this project's own
words, and every one was held against the axes and values in the reads. See findings/18.

    python tools/m331_names.py          brings the published M3.3.1 definitions up to date (running it twice does no harm)

build_motronic_xdf.py calls improve() on every M3.3.1 definition it builds.
"""
import gzip
import json
import os
import re
import sys
import zlib
from xml.sax.saxutils import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW, LOAD, RPM, DEGREES = ("raw", "x", 0), ("ms", "x*0.05", 2), ("rpm", "x*40", 0), ("°", "x*0.75-45", 2)
FUEL, IGN, KNOCK, VANOS, IDLE = "Fuel", "Ignition Timing", "Knock", "VANOS", "Idle Control"
TEST = " Known from tests by the community."
LIKELY = " Likely, not certain."
ACC = "Fuel - Acceleration Enrichment - "
RPM10, NOISE = "engine speed (1x10)", "engine speed x load (16x2)"

# place in the map list of the 506 -> (shape as in the old title, new title, category, scale, description)
MAPS = {
    13: ("coolant temperature (1x6)", "VANOS Coolant Temperature Factor", VANOS, RAW, "How coolant temperature changes the VANOS switching." + LIKELY),
    14: ("engine speed (1x8)", "VANOS Throttle Threshold - Lower", VANOS, RAW,
         "Throttle position that overrides the VANOS load limits. The lower and upper table keep it from switching back and forth." + LIKELY),
    15: ("engine speed (1x8)", "VANOS Throttle Threshold - Upper", VANOS, RAW,
         "Throttle position that overrides the VANOS load limits. The lower and upper table keep it from switching back and forth." + LIKELY),
    18: ("engine speed (1x4)", "Load Limit", FUEL, LOAD,
         "The measured load is cut to this value, which hides the air rush when the throttle snaps open. Every fuel and ignition map uses the "
         "cut load. An engine that breathes more, or is boosted, can need higher values." + TEST),
    58: ("engine speed x load (4x4)", ACC + "Amount", FUEL, RAW, "Extra fuel when load rises quickly. Higher is more fuel." + TEST),
    59: ("coolant temperature (1x4)", ACC + "Coolant Temperature Factor", FUEL, RAW, "Multiplies the amount." + TEST),
    60: ("engine speed x coolant temperature (4x4)", ACC + "Fade-out Rate", FUEL, RAW,
         "How quickly the extra fuel ends. Higher is quicker. 0 leaves it on, so never use 0." + TEST),
    61: ("engine speed x coolant temperature (4x4)", ACC + "Load Rise Threshold", FUEL, RAW,
         "How much load has to rise. Higher gives less enrichment. 0 lets sensor noise set it off." + TEST),
    62: ("coolant temperature (1x4)", "Fuel Cut on Overrun - Engine Speed", FUEL, RPM, "Engine speed for cutting fuel with the throttle closed." + LIKELY),
    79: ("coolant temperature (1x4)", "Ignition - Coolant Temperature Correction", IGN, DEGREES,
         "Added to the ignition angle, 0 is no change. It takes timing out of a hot engine. Named in this project from its axis and values." + LIKELY),
    80: ("coolant temperature (1x6)", "Ignition - Cold Engine Correction", IGN, DEGREES, "Added to the ignition angle while the engine is cold, 0 is no change."),
    87: ("coolant temperature x intake air temperature (3x4)", "Knock Prevention - Temperature", KNOCK, RAW,
         "Takes out ignition and adds fuel when intake air and coolant are hot. It is multiplied by the part load or full load table. 0 turns it off." + TEST),
    88: ("engine speed x load (12x5)", "Knock Prevention - Part Load", KNOCK, RAW, "Multiplied by the temperature table. 0 turns it off." + TEST
         + " Older notes call it load data for the automatic gearbox."),
    89: ("engine speed (1x16)", "Knock Prevention - Full Load", KNOCK, RAW, "Multiplied by the temperature table. 0 turns it off." + TEST
         + " Older notes call it load data for the automatic gearbox."),
    127: ("engine speed x load (10x2)", "Knock Window Start", KNOCK, RAW, "Crank angle at which the ECU starts listening for knock." + LIKELY),
    130: (RPM10, "Knock Window Length", KNOCK, RAW, "How long the ECU listens for knock, as a crank angle." + LIKELY),
    131: (RPM10, "Knock Control Above Load", KNOCK, LOAD, "Knock control works above this load. Setting it high turns knock control off and leaves the engine unprotected."),
    132: (RPM10, "Knock Retard - Recovery Rate", KNOCK, RAW, "How the timing comes back after knock." + LIKELY),
    133: (RPM10, "Knock Retard - Maximum", KNOCK, RAW, "The most timing knock control may take out. The unit is probably 0.75° a step." + LIKELY),
    134: (RPM10, "Knock Retard - Step", KNOCK, RAW, "Timing taken out for each knock. The unit is probably 0.75° a step." + LIKELY),
    135: (RPM10, "Knock Sensor Fault Threshold", KNOCK, RAW, "Used for fault codes 69 and 70." + LIKELY),
    **{138 + n: (NOISE, f"Knock Background Noise - Cylinder {c}", KNOCK, RAW, "Normal engine noise the knock sensor signal is compared with.")
       for n, c in enumerate((5, 3, 6, 2, 4, 1))},
    **{144 + n: (NOISE, f"Knock Background Noise - Unused {n + 1}", KNOCK, RAW, "Place for a seventh and eighth cylinder. It holds 128 throughout on the six-cylinder.")
       for n in range(2)},
}
INJ = ("Older definitions call this VANOS dwell, but community tests point to injection timing: higher ends the injection earlier, by about 3° a step." + LIKELY)
# old title -> (new title, category, new description)
RENAMED = {
    "Fuel - Acceleration Enrichment": ("Load Damping", FUEL, "How quickly the load used by the maps follows the measured load, up and down. Lower is slower. Older definitions call "
                                       "it acceleration enrichment, which has its own maps." + TEST),
    "Deceleration Fuel": ("Idle Valve Opening on Overrun", IDLE, "Idle valve opening with the throttle closed at speed. Older definitions call it deceleration fuel." + TEST),
    "VANOS Part Load Dwell - Retarded": ("Injection Timing - Part Load - VANOS Retarded", FUEL, INJ),
    "VANOS Part Load Dwell - Advanced": ("Injection Timing - Part Load - VANOS Advanced", FUEL, INJ),
    "VANOS Full Load Dwell - Retarded": ("Injection Timing - Full Load - VANOS Retarded", FUEL, INJ),
    "VANOS Full Load Dwell - Advanced": ("Injection Timing - Full Load - VANOS Advanced", FUEL, INJ),
    "Ignition - Coil Dwell": ("Ignition - Coil Dwell", IGN, "When the coil is switched on before the spark, by engine speed and battery voltage. Charging time in ms = value x 125 / rpm." + TEST),
}
KMH, SHIFT = ("km/h", "x", 0), " On SW677-1 (Alpina) this is 254, so there is no limit."
# title -> (category, scale, bits, description, {software: address})
CONSTANTS = {
    "Speed Limiter": ("Limiters", KMH, 8, "Fuel is cut at this speed plus the buffer, and comes back below this speed." + SHIFT,
                      {"1267357623": 0xD094, "1267358715": 0xD092, "SW677-1": 0xD092, "1267357965": 0xD092}),
    "Speed Limiter Buffer": ("Limiters", KMH, 8, "Added to the speed limiter before fuel is cut.",
                             {"1267357623": 0xD095, "1267358715": 0xD093, "SW677-1": 0xD093, "1267357965": 0xD093}),
    "Rev Limit Without Speed Signal": ("Limiters", RPM, 8, "Rev limit while the road speed signal is missing.",
                                       {"1267357623": 0xD27E, "1267358715": 0xD280, "SW677-1": 0xD280, "1267357965": 0xD27C}),
    "Target Lambda": (FUEL, ("lambda", "x*0.0078125", 3), 8, "The mixture the fuel calculation aims for. 1 suits petrol.",
                      {"1267357623": 0xD06A, "1267358715": 0xD068, "SW677-1": 0xD068, "1267357965": 0xD068}),
    "Injector Constant": (FUEL, RAW, 16, "Turns load into injection time. The load axis of every map depends on it, so do not change it on its own.",
                          {"1267357623": 0xD030, "1267358715": 0xD030, "SW677-1": 0xD030, "1267357965": 0xD030}),
}
AXES = {"0xD3": ("Intake air temperature, °C", "x*0.75-48", "{:.1f}", lambda v: v * 0.75 - 48), "0xD6": ("Load before limit and damping, ms", "x*0.05", "{:.2f}", lambda v: v * 0.05)}
INPUTS = {"input 0xd3": "intake air temperature", "input 0xd6": "load before limit and damping"}


def place(sw, i):
    """Two software versions leave maps out of the 506's list."""
    return i - (sw in ("1267357623", "1267357609") and i > 66) - (sw == "1267357609" and i > 100)


def axis(m):
    """Give the intake air temperature and raw load axes their units."""
    text = m.group(0)
    source = re.search(r'<BOSCHAXIS [^>]*input="(0x\w+)"', text)
    if not source or source.group(1) not in AXES or 'equation="x"' not in text:
        return text
    unit, eq, form, turn = AXES[source.group(1)]
    text = re.sub(r"<units>.*?</units>", f"<units>{unit}</units>", text)
    text = re.sub(r'(<LABEL index="\d+" value=")([^"]+)', lambda x: x.group(1) + form.format(turn(float(x.group(2)))), text)
    return text.replace('equation="x"', f'equation="{eq}"')


def improve(text, sw):
    """The definition with the names, scales and constants above."""
    cats = re.findall(r'<CATEGORY index="\d+" name="([^"]*)"/>', text)
    cats += [c for c in (KNOCK, "Limiters") if c not in cats]
    text = re.sub(r'(<CATEGORY index="\d+" name="[^"]*"/>)+', "".join(f'<CATEGORY index="{i}" name="{c}"/>' for i, c in enumerate(cats)), text, count=1)
    maps = {f"Map {place(sw, i):03d}": what for i, what in MAPS.items()}

    def head(tag, title, desc, cat):
        uid = zlib.crc32(f"{sw}/{title}".encode()) & 0xFFFFFF
        return (f'<{tag} uniqueid="0x{uid:X}"><title>{escape(title)}</title><description>{escape(desc)}</description>'
                f'<CATEGORYMEM index="0" category="{cats.index(cat) + 1}"/>')

    def table(m):
        text = re.sub(r'<XDFAXIS id="[xy]">.*?</XDFAXIS>', axis, m.group(0))
        old = title = re.search("<title>(.*?)</title>", text).group(1)
        for a, b in INPUTS.items():
            title = title.replace(a, b)
        start = r"<XDFTABLE .*?<CATEGORYMEM [^>]*/>"
        if title in RENAMED:
            new, cat, desc = RENAMED[title]
            return re.sub(start, lambda _: head("XDFTABLE", new, desc, cat), text, count=1)
        if title[:7] in maps:
            shape, new, cat, (unit, eq, dp), desc = maps[title[:7]]
            assert title[9:] == shape, (sw, title, shape)
            text = re.sub(start, lambda _: head("XDFTABLE", new, desc, cat), text, count=1)
            return re.sub(r"<units>raw</units><decimalpl>0</decimalpl><MATH equation=\"x\"/></XDFAXIS></XDFTABLE>$",
                          f'<units>{unit}</units><decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFAXIS></XDFTABLE>', text)
        return text.replace(f"<title>{old}</title>", f"<title>{title}</title>", 1)

    text = re.sub("<XDFTABLE .*?</XDFTABLE>", table, text)
    items = ""
    for title, (cat, (unit, eq, dp), bits, desc, at) in CONSTANTS.items():
        if sw in at and f"<title>{title}</title>" not in text:
            items += (head("XDFCONSTANT", title, desc, cat) + f'<units>{unit}</units><EMBEDDEDDATA mmedtypeflags="0x{2 * (bits == 16):02X}" mmedaddress="0x{at[sw]:X}" '
                      f'mmedelementsizebits="{bits}" mmedrowcount="1" mmedcolcount="1"/><decimalpl>{dp}</decimalpl><MATH equation="{eq}"/></XDFCONSTANT>')
    text = text.replace("</XDFHEADER>", "</XDFHEADER>" + items, 1)
    titles = re.findall(r"<XDF(?:TABLE|CONSTANT) [^>]*><title>(.*?)</title>", text)
    assert len(titles) == len(set(titles)), sorted(t for t in titles if titles.count(t) > 1)
    return text


def counts(text):
    """(named items, unidentified maps)"""
    titles = re.findall(r"<XDF(?:TABLE|CONSTANT) [^>]*><title>(.*?)</title>", text)
    unknown = sum(bool(re.match(r"Map \d{3}: ", t)) for t in titles)
    return len(titles) - unknown, unknown


def main():
    path = os.path.join(ROOT, "xdf", "index.json")
    index = json.load(open(path, encoding="utf-8"))
    for e in index:
        if not e["file"].startswith("M3.3.1_"):
            continue
        file = os.path.join(ROOT, "xdf", e["file"])
        text = improve(gzip.decompress(open(file, "rb").read()).decode("utf-8"), e["m3"])
        with open(file, "wb") as f:
            f.write(gzip.compress(text.encode("utf-8"), 9, mtime=0))
        named, unknown = counts(text)
        e["app"] = re.sub(r"\d+ named items", f"{named} named items", re.sub(r"\d+ unidentified", f"{unknown} unidentified", e["app"]))
        print(f"{e['file']}: {named} named, {unknown} unidentified")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    sys.exit(main())
