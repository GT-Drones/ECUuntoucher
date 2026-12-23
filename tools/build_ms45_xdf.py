#!/usr/bin/env python3
"""Build xdf/MS45_4570LO00S_ZHP.xdf.gz from tools/ms45_maps.json.

A small, calibration-scoped TunerPro XDF for the MS45.1 ZHP (4570LO00S) family.
Addresses are offsets into the 116 KiB calibration region; the page rebases for a
1 MiB full read. See findings/17_MS45_checksums.md.
"""
import gzip, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPEC = json.load(open(os.path.join(HERE, "ms45_maps.json")))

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

CONST = '''  <XDFCONSTANT uniqueid="{uid}">
    <title>{title}</title>
    <EMBEDDEDDATA mmedaddress="{addr}" mmedelementsizebits="{bits}" mmedmajorstridebits="0" mmedminorstridebits="0" />
    <units>{unit}</units>
    <datatype>0</datatype>
    <unittype>0</unittype>
    <min>{mn}</min>
    <max>{mx}</max>
    <DALINK index="0" />
    <MATH equation="{eq}"><VAR id="X" /></MATH>
  </XDFCONSTANT>
'''

TABLE = '''  <XDFTABLE uniqueid="{uid}" flags="0x0">
    <title>{title}</title>
    <XDFAXIS id="x" uniqueid="0x0">
      <indexcount>{cols}</indexcount><datatype>0</datatype><unittype>0</unittype>
      <DALINK index="0" /><MATH equation="X"><VAR id="X" /></MATH>
    </XDFAXIS>
    <XDFAXIS id="y" uniqueid="0x0">
      <indexcount>{rows}</indexcount><datatype>0</datatype><unittype>0</unittype>
      <DALINK index="0" /><MATH equation="X"><VAR id="X" /></MATH>
    </XDFAXIS>
    <XDFAXIS id="z">
      <EMBEDDEDDATA mmedaddress="{addr}" mmedelementsizebits="{bits}" mmedrowcount="{rows}" mmedcolcount="{cols}" mmedmajorstridebits="0" mmedminorstridebits="0" />
      <units>{unit}</units><decimalpl>0</decimalpl><outputtype>1</outputtype>
      <min>{mn}</min><max>{mx}</max>
      <MATH equation="{eq}"><VAR id="X" /></MATH>
    </XDFAXIS>
  </XDFTABLE>
'''


def main():
    out = [HEAD.format(title=SPEC["name"], desc=SPEC["note"].replace("&", "&amp;").replace("<", "&lt;"))]
    uid = 0x4000
    for t in SPEC["tables"]:
        uid += 1
        common = dict(uid=hex(uid), title=t["title"], addr=t["addr"], bits=t["bits"],
                      eq=t["equation"], unit=t.get("unit", ""),
                      mn=t.get("min", 0), mx=t.get("max", 0))
        if t["kind"] == "scalar":
            out.append(CONST.format(**common))
        else:
            out.append(TABLE.format(rows=t["rows"], cols=t["cols"], **common))
    out.append("</XDFFORMAT>\n")
    xml = "".join(out).encode("utf-8")
    dst = os.path.join(ROOT, "xdf", "MS45_4570LO00S_ZHP.xdf.gz")
    with gzip.open(dst, "wb") as f:
        f.write(xml)
    print(f"wrote {dst} ({len(xml)} bytes XML)")


if __name__ == "__main__":
    main()
