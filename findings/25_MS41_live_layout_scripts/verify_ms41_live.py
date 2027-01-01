"""Check the MS41 live-data layout against MS41 programs, and the display's sensor tables against their calibrations.

    python findings/25_MS41_live_layout_scripts/verify_ms41_live.py READ_256K.bin [more ...]

The reads are not in this repo; findings/25 says where the ones used are published. Either file order works.
"""
import os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HEAD, BUF = bytes([0xE7, 0xF8, 0x1D, 0, 0xF7, 0xF8]), 0xE523        # length byte 29 into the send buffer; first data byte


def builder(d):
    hits = [m.start() for m in re.finditer(re.escape(HEAD), d)]
    assert len(hits) == 1, f"expected one builder, found {len(hits)}"
    a, src, out = hits[0] + 8, None, {}
    while len(out) < 25:
        w = struct.unpack_from("<H", d, a + 2)[0]
        if d[a] in (0xF3, 0xF2):                                     # MOVB / MOV reg,[mem]
            src = w
        elif d[a] == 0xF7 and BUF <= w < BUF + 25:                   # MOVB [mem],reg
            out[w - BUF] = src
        a += 4 if d[a] & 15 in (2, 3, 4, 5, 6, 7, 0xA) else 2
    return hits[0], out


def main():
    src = open(os.path.join(ROOT, "firmware", "live_display", "ecus.h"), encoding="utf-8").read()
    tab = {n: [int(x) for x in re.search(n + r"\[16\] = \{([^}]*)\}", src)[1].split(",")] for n in ("MS41_COOL_V", "MS41_COOL_T", "MS41_AIR_V", "MS41_AIR_T")}
    raw = {n: struct.pack("<16H", *v) if n == "MS41_COOL_V" else bytes(v) for n, v in tab.items()}
    for f in sys.argv[1:] or sys.exit(__doc__):
        d = open(f, "rb").read()
        at, m = builder(d)
        for hi in (0, 4, 9, 11, 13, 17, 19):                         # two-byte values: one RAM word, high byte first
            assert m[hi] == m[hi + 1] + 1 and m[hi + 1] % 2 == 0, (f, hi)
        print(f"{os.path.basename(f)}: builder at file 0x{at:05X}\n  " + " ".join(f"{i}:{m[i]:04X}" for i in range(25)))
        print("  sensor tables:", ", ".join(f"{n} {'same' if v in d else 'NOT FOUND'}" for n, v in raw.items()))


main()
