#!/usr/bin/env python3
"""Rebuild xdf/MS43X001_64kb.xdf.gz from the ms4x-net release definition.

Applies the two corrections described in findings/13_MS43X001_definition.md.
Every replacement must match exactly once, so a changed upstream file stops
the script instead of being patched wrongly.

    python fix_ms43x001_xdf.py Siemens_MS43_MS43X001_64K.xdf OUT.xdf.gz
"""
import gzip
import re
import sys

NOTE = ("&#013;&#010;&#013;&#010;Modified for the BMW ECU Toolbox: ldp_toil__toil_pl_mres address corrected "
        "(0x46FC to 0x49D2), stale ldpm_map_1 removed. See findings/13_MS43X001_definition.md.")


def table(text, title):
    """Return the full <XDFTABLE> element with this title."""
    hits = [m.group(0) for m in re.finditer(r"  <XDFTABLE\b.*?</XDFTABLE>\r?\n", text, re.S)
            if f"<title>{title}</title>" in m.group(0)]
    if len(hits) != 1:
        sys.exit(f"{title}: expected 1 table, found {len(hits)}")
    return hits[0]


def once(text, old, new):
    if text.count(old) != 1:
        sys.exit(f"expected exactly one match for {old[:60]!r}, found {text.count(old)}")
    return text.replace(old, new)


def main(src, dst):
    with open(src, encoding="utf-8", newline="") as f:
        text = f.read()

    toil = table(text, "ldp_toil__toil_pl_mres")
    text = once(text, toil, once(toil, 'mmedaddress="0x46FC"', 'mmedaddress="0x49D2"'))

    stale = table(text, "ldpm_map_1")
    uid = re.search(r'uniqueid="(0x[0-9A-Fa-f]+)"', stale).group(1)
    if f'linkobjid="{uid}"' in text:
        sys.exit("ldpm_map_1 is used as an axis; not removing it")
    text = once(text, stale, "")

    text = once(text, "could contain errors so use at your own risk</description>",
                "could contain errors so use at your own risk" + NOTE + "</description>")

    with open(dst, "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as z:
        z.write(text.encode("utf-8"))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
