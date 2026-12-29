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

Pass --verify to check the EWS-delete 'original' bytes (from the open-source
patchers, mirrored in patches/ms43_patches.json and patches/ms42_patches.json)
against the stock reads you give it, so you can confirm an offset is right for a
software version before trusting it.
"""
import sys, os, glob, re

# (software id) -> list of (patch name, file offset, expected original bytes)
EWS_ORIGINALS = {
    "430069": [("Jump", 0x600D8, "DA 0A 6C DD"),
               ("Code", 0x53BF8, "00 00 FF FF FF FF FF FF"),
               ("DTC",  0x70A6E, "02")],
    "430066": [("Jump", 0x600D8, "DA 0A 64 DD"),
               ("Code", 0x53BF8, "00 00 FF FF FF FF FF FF"),
               ("DTC",  0x70A77, "02")],
    "430056": [("Jump",  0x57D76, "DA 0B 40 20"),              # Method A (trampoline)
               ("Code",  0x53BB2, "00 00 FF FF FF FF FF FF"),  # Method A stub free space
               ("Entry", 0x32040, "88 70 88 60 8A 19 02 90"),  # Method B entry patch (in place)
               ("DTC",   0x70A14, "02")],
    "430037": [("Jump", 0x54E8C, "DA 0B 5A 1C"),
               ("Code", 0x5350C, "00 00 FF FF FF FF FF FF"),
               ("DTC",  0x7099B, "02")],
    "0110C6": [("EWS",  0x283BA, "88 90 88 60 8A 0E 02 F0 EA 00")],
    "0110C7": [("EWS",  0x283BA, "88 90 88 60 8A 0E 02 F0 EA 00")],
    "0110CA": [("EWS",  0x283BA, "88 90 88 60 8A 0F 02 10 EA 00")],
    "0110AD": [("EWS",  0x26A0C, "88 90 88 60 8A 0D 02 80 EA 00")],
}


def verify(files):
    for f in files:
        d = open(f, "rb").read()
        name = os.path.basename(f)
        ver = next((v for v in EWS_ORIGINALS if v in name), None)
        if ver is None:
            for at in (0x70008, 0x48008):          # MS43 / MS42 ascii id
                tag = d[at:at + 6].decode("latin1", "replace")
                if tag in EWS_ORIGINALS:
                    ver = tag; break
        if ver is None:
            print(f"{name}: no known EWS software id — skipped"); continue
        print(f"{name}  [{ver}]")
        for pname, off, hexs in EWS_ORIGINALS[ver]:
            want = bytes.fromhex(hexs.replace(" ", ""))
            cur = bytes(d[off:off + len(want)])
            ok = cur == want
            print(f"   {pname:5} @0x{off:05X}  {'OK' if ok else 'MISMATCH'}"
                  + ("" if ok else f"  file={cur.hex(' ')} want={want.hex(' ')}"))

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
    do_verify = "--verify" in args
    args = [a for a in args if a != "--verify"]
    if do_verify:
        verify(collect(args))
    elif args:
        region_report(collect(args))
