#!/usr/bin/env python3
"""Reads the warning limits for the wireless live display out of an MS43 read, using the matching XDF.

    python tools/live_display_limits.py MY_READ.bin                 # just show them
    python tools/live_display_limits.py MY_READ.bin --at --write    # automatic gearbox, update limits.h

The XDF says where each value sits in the 512 KB file and how to scale it; the read says what your tune sets it to.
"""
import argparse, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import ecutool  # noqa: E402

OUT = os.path.join(ROOT, "firmware", "live_display", "limits.h")


def cells(d, root, base, title):
    e = next((e for e in root if (e.findtext("title") or "").strip() == title), None)
    if e is None:
        sys.exit(f"{title} is not in this definition.")
    z = e if e.tag == "XDFCONSTANT" else next(a for a in e.findall("XDFAXIS") if a.get("id") == "z")
    emb = z.find("EMBEDDEDDATA")
    flags, size = int(emb.get("mmedtypeflags") or "0", 0), int(emb.get("mmedelementsizebits") or "8", 0) // 8
    n = max(1, int(emb.get("mmedrowcount") or "1", 0)) * max(1, int(emb.get("mmedcolcount") or "1", 0))
    if e.tag == "XDFTABLE" and n == 1:   # the count can be on the axes instead
        for a in e.findall("XDFAXIS"):
            if a.get("id") != "z":
                n *= int(a.findtext("indexcount") or "1", 0)
    math = z.find("MATH")
    eq, at = math.get("equation") if math is not None else "X", base + int(emb.get("mmedaddress"), 0)
    out = [ecutool.map_value(d, at + i * size, size, bool(flags & 1), not flags & 2, eq) for i in range(n)]
    if any(v.startswith("raw") for v in out):
        sys.exit(f"{title}: can't work out the scaling {eq!r}.")
    return [float(v) for v in out]


def limits(d, gearbox):
    v = ecutool.detect_version(d)
    if v["family"] != "MS43" or len(d) != 524288:
        sys.exit("This needs a full 512 KB MS43 read.")
    entry, root = ecutool.ms4x_definition(v["cal_ver"])
    get = lambda t: cells(d, root, entry["base512"], t)
    soft, hard = get(f"id_n_max_{gearbox}__gear"), get(f"id_n_max_max_{gearbox}__gear")
    return v["cal_ver"], soft, hard, max(get("id_tco_sp_ect__n__maf_sub") + get("id_tco_sp_ect_acin__n__maf_sub") + get("c_tco_sp_toil_min"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--at", action="store_true", help="automatic gearbox (default: manual)")
    ap.add_argument("--write", action="store_true", help="write firmware/live_display/limits.h")
    a = ap.parse_args()
    with open(a.file, "rb") as f:
        ver, soft, hard, target = limits(f.read(), "at" if a.at else "mt")
    box = "automatic" if a.at else "manual"
    print(f"Software {ver}, {box} gearbox\n  soft limiter by gear: {soft}\n  hard limiter by gear: {hard}\n  highest coolant target: {target:g} C")
    rpm = int(min(soft))   # the display does not know the gear, so it uses the lowest
    if not 3000 <= rpm <= 9500 or not 70 <= target <= 115:
        sys.exit("Those numbers don't look like real limits, so nothing was written.")
    cool = min(round(target) + 12, 120)
    print(f"  display: red at {rpm} rpm and at {cool} C coolant")
    if a.write:
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"// Written by tools/live_display_limits.py from an MS43 {ver} read, {box} gearbox. Run it again after a new tune.\n"
                    f"#pragma once\n#define LIMIT_RPM {rpm}   // lowest soft limiter over all gears\n"
                    f"#define LIMIT_COOLANT_C {cool}   // 12 C above the highest target your tune asks the thermostat for\n")
        print("Wrote", os.path.relpath(OUT))


if __name__ == "__main__":
    main()
