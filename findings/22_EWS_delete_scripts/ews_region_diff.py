#!/usr/bin/env python3
"""Reproduce the EWS-region evidence in findings/22_EWS_delete.md.

Usage:
    python ews_region_diff.py DIR_OR_FILES...

Give it the stock MS43 430069 reads (13 of them in the project reference set).
It reports, per region, whether the bytes are identical across every file, so
you can see that the boot+program area (0x00000-0x6FFFF) is byte-identical in
the stock reference set while only the calibration (0x70000-0x7FFFF) varies -
i.e. the set carries no per-car EWS/ISN pairing to derive a delete from.

It also greps a directory tree (pass --scan DIR) for any XDF or map JSON that
defines an EWS/immobiliser parameter.
"""
import sys, os, glob, re

REGIONS = [
    ("boot + EWS low", 0x00000, 0x08000),
    ("0x8000-0xFFFF",  0x08000, 0x10000),
    ("program",        0x10000, 0x70000),
    ("calibration",    0x70000, 0x80000),
]

def collect(args):
    files = []
    for a in args:
        if os.path.isdir(a):
            files += sorted(glob.glob(os.path.join(a, "*.bin")))
        else:
            files.append(a)
    return files

def region_report(files):
    bins = [open(f, "rb").read() for f in files]
    n = len(bins)
    if not n:
        print("no files given"); return
    size = len(bins[0])
    print(f"{n} file(s), size 0x{size:X}")
    if any(len(b) != size for b in bins):
        print("  (sizes differ - region report assumes a common size)")
    for name, lo, hi in REGIONS:
        if hi > size:
            continue
        ref = bins[0][lo:hi]
        same = all(b[lo:hi] == ref for b in bins)
        print(f"  {name:16} 0x{lo:05X}-0x{hi-1:05X}  "
              + ("IDENTICAL across all" if same else "VARIES"))
    # first differing byte below the calibration
    first = None
    for off in range(0, min(0x70000, size)):
        b0 = bins[0][off]
        if any(b[off] != b0 for b in bins):
            first = off; break
    print("  first differing byte below 0x70000: "
          + (f"0x{first:X}" if first is not None else "none (0x0-0x6FFFF byte-identical)"))

def scan(root):
    pat = re.compile(r"ews|immobil|wegfahr", re.I)
    hits = []
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if not fn.lower().endswith((".xdf", ".json")):
                continue
            p = os.path.join(dp, fn)
            try:
                txt = open(p, "r", errors="ignore").read()
            except OSError:
                continue
            if pat.search(txt):
                hits.append(p)
    print(f"EWS/immobiliser parameter found in: {hits or 'none'}")

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--scan" in args:
        i = args.index("--scan")
        scan(args[i + 1])
        args = args[:i] + args[i + 2:]
    if args:
        region_report(collect(args))
