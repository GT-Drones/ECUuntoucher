#!/usr/bin/env python3
"""Build xdf/MS45_4570LO00S_ZHP.xdf.gz from tools/ms45_maps.json.

A small, calibration-scoped TunerPro XDF for the MS45.1 ZHP (4570LO00S) family.
Addresses are offsets into the 116 KiB calibration region; the page rebases for a
1 MiB full read. Every table is verified in findings/17_MS45_checksums.md.
"""
import gzip, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPEC = json.load(open(os.path.join(HERE, "ms45_maps.json")))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


HEAD = '''<!-- Built by tools/build_ms45_xdf.py from tools/ms45_maps.json -->
<XDFFORMAT version="1.70">
  <XDFHEADER>
    <flags>0x1</flags>
    <fileversion>v1.0</fileversion>
    <deftitle>{title}</deftitle>
    <description>{desc}</description>
    <author>ECUuntoucher (verified against real reads; see findings/17)</author>
    <BASEOFFSET offset="0" subtract="0" />
    <DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="1" signed="0" lsbfirst="0" float="0" />
    <REGION type="0xFFFFFFFF" startaddress="0x0" size="0x1D000" regioncolor="0x0" regionflags="0x0" name="Calibration" desc="116 KiB MS45 calibration region" />
  </XDFHEADER>
'''


def constant(uid, t):
    return (f'  <XDFCONSTANT uniqueid="{uid}">\n'
            f'    <title>{esc(t["title"])}</title>\n'
            f'    <EMBEDDEDDATA mmedaddress="{t["addr"]}" mmedelementsizebits="{t["bits"]}" mmedmajorstridebits="0" mmedminorstridebits="0" />\n'
            f'    <units>{esc(t.get("unit",""))}</units>\n'
            f'    <datatype>0</datatype>\n    <unittype>0</unittype>\n'
            f'    <min>{t.get("min",0)}</min>\n    <max>{t.get("max",0)}</max>\n'
            f'    <DALINK index="0" />\n'
            f'    <MATH equation="{esc(t["equation"])}"><VAR id="X" /></MATH>\n'
            f'  </XDFCONSTANT>\n')


def bp_axis(axis_id, n, ax):
    """A breakpoint axis: real addresses when given, else a plain index axis."""
    if ax:
        return (f'    <XDFAXIS id="{axis_id}">\n'
                f'      <EMBEDDEDDATA mmedaddress="{ax["addr"]}" mmedelementsizebits="{ax["bits"]}" mmedmajorstridebits="0" mmedminorstridebits="0" />\n'
                f'      <indexcount>{ax["n"]}</indexcount><datatype>0</datatype><unittype>0</unittype><units>{esc(ax.get("unit",""))}</units>\n'
                f'      <DALINK index="0" /><MATH equation="{esc(ax.get("equation","X"))}"><VAR id="X" /></MATH>\n'
                f'    </XDFAXIS>\n')
    return (f'    <XDFAXIS id="{axis_id}" uniqueid="0x0">\n'
            f'      <indexcount>{n}</indexcount><datatype>0</datatype><unittype>0</unittype>\n'
            f'      <DALINK index="0" /><MATH equation="X"><VAR id="X" /></MATH>\n'
            f'    </XDFAXIS>\n')


def table(uid, t):
    return (f'  <XDFTABLE uniqueid="{uid}" flags="0x0">\n'
            f'    <title>{esc(t["title"])}</title>\n'
            + bp_axis("x", t["cols"], t.get("xaxis"))
            + bp_axis("y", t["rows"], t.get("yaxis"))
            + f'    <XDFAXIS id="z">\n'
            f'      <EMBEDDEDDATA mmedaddress="{t["addr"]}" mmedelementsizebits="{t["bits"]}" mmedrowcount="{t["rows"]}" mmedcolcount="{t["cols"]}" mmedmajorstridebits="0" mmedminorstridebits="0" />\n'
            f'      <units>{esc(t.get("unit",""))}</units><decimalpl>1</decimalpl><outputtype>1</outputtype>\n'
            f'      <min>{t.get("min",0)}</min><max>{t.get("max",0)}</max>\n'
            f'      <MATH equation="{esc(t["equation"])}"><VAR id="X" /></MATH>\n'
            f'    </XDFAXIS>\n  </XDFTABLE>\n')


def main():
    out = [HEAD.format(title=esc(SPEC["name"]), desc=esc(SPEC["note"]))]
    uid = 0x4000
    for t in SPEC["tables"]:
        uid += 1
        out.append(constant(hex(uid), t) if t["kind"] == "scalar" else table(hex(uid), t))
    out.append("</XDFFORMAT>\n")
    xml = "".join(out).encode("utf-8")
    dst = os.path.join(ROOT, "xdf", "MS45_4570LO00S_ZHP.xdf.gz")
    with gzip.open(dst, "wb") as f:
        f.write(xml)
    print(f"wrote {dst} ({len(xml)} bytes XML, {len(SPEC['tables'])} tables)")


if __name__ == "__main__":
    main()
