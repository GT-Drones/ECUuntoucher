#!/usr/bin/env python3
"""Build xdf/MSS50_318.xdf.gz from tools/mss50_maps.json, and check that its addresses are consistent.

Each map must have its axes directly in front of it (x, then y, then the values), and no two items may overlap.
That is a check of the published addresses, not of a real read; see findings/19.
"""
import gzip
import json
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "tools" / "mss50_maps.json").read_text(encoding="utf-8"))
CATS = sorted({t["category"] for t in SPEC["tables"] + SPEC["constants"]})
num = lambda s: int(s, 16)


def check():
    used = []
    for t in SPEC["tables"]:
        axes = [t[a] for a in "xy" if a in t]
        at, cells = num(axes[0]["at"]), 1
        for a in axes:
            assert num(a["at"]) == at, f"{t['title']}: axis not in place"
            at += a["count"] * a["bits"] // 8
            cells *= a["count"]
        assert num(t["at"]) == at, f"{t['title']}: map does not follow its axes"
        used.append((num(axes[0]["at"]), at + cells * t["bits"] // 8, t["title"]))
    used += [(num(c["at"]), num(c["at"]) + c["bits"] // 8, c["title"]) for c in SPEC["constants"]]
    used.sort()
    for (_, end, a), (start, _, b) in zip(used, used[1:]):
        assert end <= start, f"{a} overlaps {b}"
    assert all(start // 0x4000 == (end - 1) // 0x4000 and end % 0x4000 < 0x3FB0 for start, end, _ in used)


def math(eq):
    return f'<MATH equation={quoteattr(eq)}><VAR id="X" /></MATH>'


def axis(name, a):
    if not a:
        return f'<XDFAXIS id="{name}"><indexcount>1</indexcount>{math("X")}</XDFAXIS>'
    return (f'<XDFAXIS id="{name}"><EMBEDDEDDATA mmedaddress="{a["at"]}" mmedelementsizebits="{a["bits"]}" '
            f'mmedcolcount="{a["count"]}" mmedmajorstridebits="{a["bits"]}" mmedminorstridebits="0" />'
            f'<units>{escape(a["unit"])}</units><indexcount>{a["count"]}</indexcount>{math(a["eq"])}</XDFAXIS>')


def head(t):
    return (f'<title>{escape(t["title"])}</title><description>{escape(t["desc"])}</description>'
            f'<CATEGORYMEM index="0" category="{CATS.index(t["category"]) + 1}" />')


def main():
    check()
    out = [f'<!-- Built by tools/build_mss50_xdf.py from tools/mss50_maps.json -->\n<XDFFORMAT version="1.70"><XDFHEADER>'
           f'<deftitle>{escape(SPEC["name"])}</deftitle><description>{escape(SPEC["note"] + " " + SPEC["source"])}</description>'
           '<BASEOFFSET offset="0" subtract="0" /><DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="0" float="0" />'
           '<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x8000" regionflags="0x0" name="Calibration" desc="" />'
           + "".join(f'<CATEGORY index="{i}" name="{escape(c)}" />' for i, c in enumerate(CATS)) + "</XDFHEADER>"]
    uid = 0x5000
    for t in SPEC["tables"]:
        uid += 1
        z, cols, rows = t["z"], t["x"]["count"], t["y"]["count"] if "y" in t else 1
        out.append(f'<XDFTABLE uniqueid="0x{uid:X}" flags="0x0">{head(t)}{axis("x", t["x"])}{axis("y", t.get("y"))}<XDFAXIS id="z">'
                   f'<EMBEDDEDDATA mmedtypeflags="0x0{t["signed"]}" mmedaddress="{t["at"]}" mmedelementsizebits="{t["bits"]}" '
                   f'mmedrowcount="{rows}" mmedcolcount="{cols}" mmedmajorstridebits="0" mmedminorstridebits="0" />'
                   f'<units>{escape(z["unit"])}</units><decimalpl>{z["dp"]}</decimalpl><min>{z["min"]}</min><max>{z["max"]}</max>'
                   f'<outputtype>1</outputtype>{math(z["eq"])}</XDFAXIS></XDFTABLE>')
    for c in SPEC["constants"]:
        uid += 1
        out.append(f'<XDFCONSTANT uniqueid="0x{uid:X}">{head(c)}<EMBEDDEDDATA mmedaddress="{c["at"]}" mmedelementsizebits="{c["bits"]}" '
                   f'mmedmajorstridebits="0" mmedminorstridebits="0" /><units>{escape(c["unit"])}</units>{math(c["eq"])}</XDFCONSTANT>')
    out.append("</XDFFORMAT>\n")
    target = ROOT / "xdf" / "MSS50_318.xdf.gz"
    target.write_bytes(gzip.compress("\n".join(out).encode("utf-8"), mtime=0))
    print(f"Wrote {target.name}: {len(SPEC['tables'])} maps, {len(SPEC['constants'])} constants")


main()
