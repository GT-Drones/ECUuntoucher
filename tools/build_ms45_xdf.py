#!/usr/bin/env python3
"""Build xdf/MS45_<family>.xdf.gz for every family in tools/ms45_maps.json.

One table list, with one address set per software family. Addresses are offsets
into the 116 KiB calibration region; the page rebases for a 1 MiB full read.
How each address was checked against real reads: findings/21.
"""
import gzip, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPEC = json.load(open(os.path.join(HERE, "ms45_maps.json"), encoding="utf-8"))
CATEGORIES = list(dict.fromkeys(t["category"] for t in SPEC["tables"]))

HEAD = '''<!-- Built by tools/build_ms45_xdf.py from tools/ms45_maps.json -->
<XDFFORMAT version="1.70">
  <XDFHEADER>
    <flags>0x1</flags>
    <fileversion>v2.0</fileversion>
    <deftitle>{title}</deftitle>
    <description>Titles by ECUuntoucher; addresses checked against real reads (findings/21).</description>
    <author>ECUuntoucher</author>
    <BASEOFFSET offset="0" subtract="0" />
    <DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="0" float="0" />
    <REGION type="0xFFFFFFFF" startaddress="0x0" size="0x1D000" regioncolor="0x0" regionflags="0x0" name="Calibration" desc="116 KiB MS45 calibration region" />
{cats}  </XDFHEADER>
'''


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def embedded(addr, bits, extra=""):
    return f'<EMBEDDEDDATA mmedaddress="{addr}" mmedelementsizebits="{bits}"{extra} mmedmajorstridebits="0" mmedminorstridebits="0" />'


def math(equation):
    return f'<MATH equation="{esc(equation)}"><VAR id="X" /></MATH>'


def common(t):
    return (f'    <title>{esc(t["title"])}</title>\n    <description>Siemens label: {esc(t["label"])}</description>\n'
            f'    <CATEGORYMEM index="0" category="{CATEGORIES.index(t["category"]) + 1}" />\n')


def constant(uid, t, at):
    return (f'  <XDFCONSTANT uniqueid="{uid}">\n' + common(t) +
            f'    {embedded(at["z"], t["bits"])}\n    <units>{esc(t["unit"])}</units>\n'
            f'    <datatype>0</datatype>\n    <unittype>0</unittype>\n    <DALINK index="0" />\n'
            f'    {math(t["equation"])}\n  </XDFCONSTANT>\n')


def axis(name, t, at):
    """A breakpoint axis read from the file, or a plain index axis."""
    a = t.get(name)
    n = a["n"] if a else t["cols" if name == "x" else "rows"]
    return (f'    <XDFAXIS id="{name}">\n'
            + (f'      {embedded(at[name], a["bits"])}\n' if a else "")
            + f'      <indexcount>{n}</indexcount><datatype>0</datatype><unittype>0</unittype><units>{esc(a["unit"] if a else "")}</units>\n'
            f'      <DALINK index="0" />{math(a["equation"] if a else "X")}\n    </XDFAXIS>\n')


def table(uid, t, at):
    size = f' mmedrowcount="{t["rows"]}" mmedcolcount="{t["cols"]}"'
    return (f'  <XDFTABLE uniqueid="{uid}" flags="0x0">\n' + common(t) + axis("x", t, at) + axis("y", t, at) +
            f'    <XDFAXIS id="z">\n      {embedded(at["z"], t["bits"], size)}\n'
            f'      <units>{esc(t["unit"])}</units><decimalpl>2</decimalpl><outputtype>1</outputtype>\n'
            f'      {math(t["equation"])}\n    </XDFAXIS>\n  </XDFTABLE>\n')


def main():
    cats = "".join(f'    <CATEGORY index="0x{i:X}" name="{esc(c)}" />\n' for i, c in enumerate(CATEGORIES))
    for family, about in SPEC["families"].items():
        out = [HEAD.format(title=esc(f"Siemens MS45 {family} calibration ({about})"), cats=cats)]
        used = [(t, t["at"][family[:-1]]) for t in SPEC["tables"] if family[:-1] in t["at"]]
        for uid, (t, at) in enumerate(used, 0x4001):
            out.append((constant if t["rows"] * t["cols"] == 1 else table)(hex(uid), t, at))
        out.append("</XDFFORMAT>\n")
        xml = "".join(out).encode("utf-8")
        name = f"MS45_{family}.xdf.gz"
        with open(os.path.join(ROOT, "xdf", name), "wb") as f:
            f.write(gzip.compress(xml, 9, mtime=0))
        print(f"wrote xdf/{name}: {len(used)} items")


if __name__ == "__main__":
    main()
