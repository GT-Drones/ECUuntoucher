"""Check the fault-memory readout against the DME firmware and a real capture, and the page against ecutool.py.

    python findings/24_MS43_fault_memory_scripts/verify_faults.py        (needs node for the page half)

1. Rebuilds every reply of a real 7519308 capture from its 13 records with the framing rule read from the
   firmware (NN = first record to send), and compares length and checksum with what the ECU sent.
2. Compares MS43_FAULTS in ecutool.py and the page with the fault table in the 430056 program.
3. Runs both readers against a simulated ECU, including lists that change or replies that fail.
"""
import json, os, re, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import ecutool  # noqa: E402

RECS = [bytes.fromhex(x) for x in """45 62 01 28 00 00 67 4c 00 00
73 f1 05 28 26 d9 47 00 00 00
44 74 01 28 00 00 6a 00 00 00
00 e4 04 28 00 8b 6a 00 00 00
70 71 01 28 f8 00 00 00 00 00
71 72 01 28 f8 00 00 00 00 00
35 74 01 28 00 00 00 ff 00 00
1b 74 01 28 00 00 00 ff 00 00
15 74 01 28 75 01 00 00 00 00
13 74 01 28 75 01 00 00 00 00
7d 62 01 28 00 00 00 73 00 00
7c 72 01 28 00 00 00 75 00 00
7b 72 01 28 00 00 00 75 00 00""".splitlines()]
# (length byte, checksum) of the ECU's replies to 12 05 04 00 .. 12 05 04 0D
CAPTURE = [(0x09, 0xB6), (0x7D, 0x97), (0x7D, 0xE7), (0x73, 0xFE), (0x69, 0x97), (0x5F, 0x88), (0x55, 0x52),
           (0x4B, 0x9E), (0x41, 0x03), (0x37, 0xCC), (0x2D, 0xEA), (0x23, 0xDE), (0x19, 0xA1), (0x0F, 0xE5)]


def reply(recs, n):
    """What the program at file 0x23FE0 (430056) sends for 12 05 04 n."""
    body = bytes([len(recs)]) + (bytes(4) if n == 0 else b"".join(recs[n - 1:n + 11]))
    f = bytes([0x12, len(body) + 4, 0xA0]) + body
    x = 0
    for b in f:
        x ^= b
    return f + bytes([x])


def firmware_table():
    d = open(os.path.join(ROOT, "dumps", "Siemens_MS43_430056_stock.bin"), "rb").read()
    out = {}
    for i in range(154):
        w = struct.unpack_from("<11H", d, 0x6CF9A + 22 * i)     # number, 4 P-code pointers, 4 freeze-frame pointers, ...
        assert w[0] & 255 not in out
        out[w[0] & 255] = " ".join("%04X" % (struct.unpack_from("<H", d, 0x70000 + p)[0] & 0x3FFF) for p in w[1:5])
    return out


def main():
    for n, (length, chk) in enumerate(CAPTURE):
        r = reply(RECS, n)
        assert (r[1], r[-1]) == (length, chk), (n, r.hex(" "))
    print("framing: all 14 captured replies reproduced")

    fw = firmware_table()
    assert fw == {k: v[1] for k, v in ecutool.MS43_FAULTS.items()}
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    src = re.search(r"const hex = .*\n", page)[0] + page[page.index("const MS43_FAULTS = {"):page.index('$("fsRead").onclick')]
    js = src + """
const inp = JSON.parse(require("fs").readFileSync(0, "utf8"));
(async () => {
  const out = [];
  for (const c of inp.cases) {
    const asked = [];
    const r = await readFaultList(async n => { asked.push(n); const x = c.replies[n]; return x ? { ok: true, payload: x } : { ok: false, why: "no reply" }; });
    out.push({ asked, count: r.count, problem: r.problem, lines: r.recs.map(x => faultLine(c.ecu, x)) });
  }
  console.log(JSON.stringify({ faults: MS43_FAULTS, parts: MS43_PARTS, wired: MS43_WIRED, out }));
})();"""

    def case(ecu, recs, edit=None):
        rep = {n: list(reply(recs, n)[3:-1]) for n in range(len(recs) + 1)}
        if edit:
            edit(rep)
        return {"ecu": ecu, "replies": rep}

    every = [bytes([k, 0x60 | 1 << b, 2, 40, 0, 0, 0, 0, 0, 0]) for k in list(fw) + [0, 4] for b in range(4)]
    cases = [case("7519308", RECS), case("7551615", RECS), case("9999999", RECS), case("7519308", []),
             case("7519308", RECS[:12]),
             case("7519308", RECS, lambda r: r.pop(13)),                       # second request fails
             case("7519308", RECS, lambda r: r[13].__setitem__(0, 14)),        # a fault was added meanwhile
             case("7519308", RECS, lambda r: r.__setitem__(1, r[1][:-3])),     # not whole records
             case("7519308", RECS, lambda r: r.__setitem__(1, r[1][:1]))]      # no records at all
    cases += [case("7519308", every[i:i + 100]) for i in range(0, len(every), 100)]
    res = json.loads(subprocess.run(["node", "-e", js], input=json.dumps({"cases": cases}), capture_output=True,
                                    text=True, check=True).stdout)
    assert {int(k): tuple(v) for k, v in res["faults"].items()} == ecutool.MS43_FAULTS
    assert set(res["parts"]) == ecutool.MS43_PARTS and set(res["wired"]) == ecutool.MS43_WIRED
    print(f"fault table: {len(fw)} numbers and P-codes match the 430056 program in both tools")

    for c, got in zip(cases, res["out"]):
        asked = []

        def ask(n):
            asked.append(n)
            return (True, bytes(c["replies"][n]), "") if n in c["replies"] else (False, b"", "no reply")
        recs, count, problem = ecutool.read_fault_list(ask)
        mine = {"asked": asked, "count": count, "problem": problem, "lines": [ecutool.fault_line(c["ecu"], r) for r in recs]}
        assert mine == got, (mine, got)
        assert problem or len(recs) == count
    a = res["out"]
    assert a[0]["asked"] == [0, 1, 13] and len(a[0]["lines"]) == 13 and a[3]["asked"] == [0] and a[4]["asked"] == [0, 1]
    assert [bool(x["problem"]) for x in a[:9]] == [False] * 5 + [True] * 4
    print(f"readers: page and ecutool.py agree on {len(cases)} cases\n\nThe capture, decoded:")
    print("\n".join(a[0]["lines"]) + "\nOK")


if __name__ == "__main__":
    main()
