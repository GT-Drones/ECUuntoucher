"""Check the live-data layouts against the DME firmware itself, and the page against ecutool.py.

    python findings/23_MS43_live_layout_scripts/verify_live_layout.py [more MS42/MS43 512K reads ...]

1. Finds the code that builds the 12 0B 03 reply in each MS42/MS43 read in dumps/ (plus any given) and
   lists which RAM byte lands on which payload byte. Checks the length, that no byte is unaccounted for, and
   that every multi-byte value in LIVE_MS43 is one RAM word sent high byte first.
2. Decodes a made-up reply in both the page (node) and ecutool.py and compares the results, and
   checks that replies that fit no layout are refused.
"""
import glob, json, os, re, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import ecutool  # noqa: E402


def op_len(op):
    return 4 if op & 15 in (2, 3, 4, 5, 6, 7, 0xA) else 2     # C167 instruction size by low nibble


def reply_map(d, total):
    """{payload byte: RAM address, or None if computed} for the 0B 03 builder whose reply length is `total`."""
    head = bytes([0xE7, 0xF8, total, 0, 0xF7, 0xF8])       # MOVB RL4,#total ; MOVB [buf],RL4
    at, found = d.find(head), []
    while at >= 0:
        buf = struct.unpack_from("<H", d, at + 6)[0]
        a, src, m = at + 8, None, {}
        while a < at + 0x300 and len(m) < total - 4:
            op, w = d[a], struct.unpack_from("<H", d, a + 2)[0]
            if op == 0xF3:                                  # MOVB reg,[mem]
                src = w
            elif op == 0xDA:                                # CALLS: value now comes from a conversion routine
                src = None
            elif op == 0xF7 and buf + 2 <= w < buf + total - 2:   # MOVB [mem],reg
                m.setdefault(w - buf - 2, src)
            a += op_len(op)
        if len(m) == total - 4:
            found.append((at, m))
        at = d.find(head, at + 1)
    assert len(found) == 1, f"expected one builder, found {len(found)}"
    return found[0]


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "dumps", "Siemens_MS4[23]*.bin"))) + sys.argv[1:]
    seen = {}
    for f in files:
        d = open(f, "rb").read()
        lay = ecutool.LIVE_LAYOUTS[1 if "MS43" in os.path.basename(f) else 0]
        at, m = reply_map(d, lay["len"] + 4)                # address, length, ack ... checksum
        assert sorted(m) == list(range(lay["len"]))
        for name, o, n, *_ in lay["values"]:
            if abs(n) == 2 and None not in (m[o], m[o + 1]):
                assert m[o] == m[o + 1] + 1 and m[o + 1] % 2 == 0, (f, name, m[o], m[o + 1])
        seen.setdefault((lay["name"], at, tuple(m.items())), []).append(os.path.basename(f))
    for (name, at, m), fs in seen.items():
        print(f"{name}: builder at file 0x{at:05X}, {len(m)} data bytes, same in {len(fs)} read(s), e.g. {fs[0]}")
        if name == "MS43":
            m = dict(m)
            for v, o, n, *_ in ecutool.LIVE_MS43:
                print(f"   byte {o:2}  RAM {m[o + abs(n) - 1]:04X}  {v}")

    # every MS43 payload byte belongs to exactly one value
    used = [o + i for _, o, n, *_ in ecutool.LIVE_MS43 for i in range(abs(n))]
    assert used == list(range(41))
    for lay in ecutool.LIVE_LAYOUTS:
        assert [v for v in lay["values"] if v[1] == lay["bat"]][0][0] == ("KL15" if lay["name"] == "MS43" else "UBATT")

    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    src = page[page.index("const LIVE_BAT_OFFSET"):page.index("const BAT_MUL")]
    src += re.search(r"const LIVE_MS42 = .*\n", page)[0]
    src += page[page.index("const LIVE_MS43 = "):page.index('$("lvAll").onclick')]
    pl43 = bytes.fromhex("0403 00 0400 0500 0060 60 A0 8C 90 80 0300 FFFE 4000 50 60 7B 8000 8100 "
                         "40 41 42 43 1000 2000 2100 20 3000 7A".replace(" ", ""))
    pl42 = bytes(range(1, 35))
    # a real reply: 7519308, ignition on, engine off, sensors reading nothing
    real = bytes.fromhex("00 00 00 00 00 c0 cc 00 00 00 00 00 00 b0 00 00 00 00 19 9a b0 78 76 80 00 80 00 "
                         "00 00 00 00 00 00 07 00 07 00 00 2f 61 75")
    cases = [("7519308", real), ("7519308", pl43), ("9999999", pl43), ("7500255", pl42), ("7519308", pl42), ("7500255", pl43),
             ("7519308", pl43[:-1])]
    js = src + """
const cases = %s;
console.log(JSON.stringify(cases.map(([e, p]) => { const r = liveLayoutFor(e, p.length);
  return r.lay ? liveDecode(r.lay, p).map((v) => [v.name, v.off, v.raw, +v.value.toFixed(4), v.unit]) : r.why; })));
""" % json.dumps([[e, list(p)] for e, p in cases])
    got = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    for (ecu, p), g in zip(cases, got):
        lay, why = ecutool.live_layout_for(ecu, len(p))
        if lay is None:
            assert g == why, (g, why)
            print(f"refused {ecu}, {len(p)} bytes: {why}")
            continue
        want = ecutool.live_decode(lay, p)
        assert len(g) == len(want)
        for a, b in zip(g, want):
            assert a[:3] == list(b[:3]) and a[4] == b[4] and abs(a[3] - b[3]) < 1e-3, (a, b)
        print(f"decoded {ecu}, {len(p)} bytes as {lay['name']}: page and ecutool.py agree on {len(g)} values")
    v = {n: x for n, _, _, x, _ in ecutool.live_decode(ecutool.LIVE_LAYOUTS[1], pl43)}
    assert v["MOTORDREHZAHL"] == 1027 and v["MOTORTEMPERATUR"] == 72 and v["LL_INTEGRATOR"] < 0
    assert abs(v["KL15"] - 12.54) < 0.01
    v = {n: x for n, _, _, x, _ in ecutool.live_decode(ecutool.LIVE_LAYOUTS[1], real)}
    assert v["K_MW_2"] == v["K_MW_5"] and v["K_MW_2"] > 0.1
    assert v["MOTORDREHZAHL"] == v["GESCHWINDIGKEIT"] == v["LMM_MASSE"] == 0
    assert 950 < v["LUFTDRUCK"] < 1050 and 11.5 < v["KL15"] < 12.5 and 11.5 < v["UBATT"] < 12.5
    assert (v["VANOS_NW_LAGE_EINLASS"], v["VANOS_NW_LAGE_AUSLASS"]) == (126, -105)
    assert abs(v["LAMBDA_INTEGRATOR_1"] - 1) < 1e-4 and abs(v["LAMBDA_INTEGRATOR_2"] - 1) < 1e-4
    print("OK")


main()
