"""Give an M1.7 definition whose read isn't at hand the names of a sibling version.

    python findings/14_M17_scripts/carry_names.py xdf/M1.7_TARGET.xdf.gz xdf/M1.7_SIBLING.xdf.gz

Both must come from tools/build_m17_xdf.py. Maps are paired by address, or by their order in the ECU's map directory
where a version has one map more or less; paired maps must have the same axes. Addresses and breakpoints stay
those of the target. xdf/index.json is updated.
"""
import gzip
import json
import os
import re
import sys
import zlib

ITEM = re.compile(r"<(XDFTABLE|XDFCONSTANT) .*?</\1>", re.S)


def load(path):
    text = gzip.open(path).read().decode("utf-8")
    cats = {str(int(i) + 1): n for i, n in re.findall(r'<CATEGORY index="(\d+)" name="(.*?)"/>', text)}
    return text, cats, [m[0] for m in ITEM.finditer(text)]


def address(item):
    return int(re.findall(r'mmedaddress="0x([0-9A-F]+)"', item)[-1], 16)


def axes(item):
    """Inputs, sizes and value count: what must agree between two maps."""
    return re.findall(r'input="(0x\w+)" count="(\d+)"', item) + re.findall(r'mmedrowcount="(\d+)" mmedcolcount="(\d+)"', item)


def main(target, sibling):
    text, _, items = load(target)
    _, cats, named = load(sibling)
    items, named = sorted(items, key=address), sorted(named, key=address)
    pairs = {address(b): a for a, b in zip(items, named)} if len(items) == len(named) else {}
    if not pairs:                                     # one list has extra maps: walk both and drop those
        i = j = 0
        while i < len(items) and j < len(named):
            if axes(items[i]) == axes(named[j]) and [axes(x) for x in items[i:i + 6]] == [axes(x) for x in named[j:j + 6]][:len(items[i:i + 6])]:
                pairs[address(named[j])] = items[i]
                i += 1
            elif axes(items[i]) == axes(named[j]) and len(items) - i == len(named) - j - 1:
                pairs[address(named[j])] = items[i]   # just before the extra map
                i += 1
            j += 1
        assert i == len(items), "the two lists do not line up"
    sw, out, order = re.search(r"software (\d+)", text)[1], [], []
    for old in load(sibling)[2]:                      # the sibling's order of items
        mine = pairs.get(address(old))
        if not mine:
            print("no such map in the target:", re.search("<title>(.*?)</title>", old)[1])
            continue
        assert axes(mine) == axes(old), (hex(address(mine)), hex(address(old)))
        title = re.search("<title>(.*?)</title>", old)[1]
        cat = cats[re.search(r'category="(\d+)"', old)[1]]
        order += [cat] * (cat not in order)
        if title.startswith("Map "):                  # numbered by place in the target's own directory
            title = re.search("<title>(.*?)</title>", mine)[1]
            assert title.startswith("Map "), title
        head = (f'uniqueid="0x{zlib.crc32(f"{sw}/{title}".encode()) & 0xFFFFFF:X}"><title>{title}</title>'
                + re.search("<description>.*?</description>", old, re.S)[0] + f'<CATEGORYMEM index="0" category="{order.index(cat) + 1}"/>')
        new = re.sub(r'uniqueid=.*?<CATEGORYMEM [^>]*/>', lambda _: head, mine, count=1, flags=re.S)
        if "<XDFTABLE" in new:                        # value scale and column axis label come from the sibling
            z = re.search(r"/><units>[^<]*</units><decimalpl>\d+</decimalpl><MATH [^>]*/></XDFAXIS></XDFTABLE>", old)[0]
            new = re.sub(r"/><units>[^<]*</units><decimalpl>\d+</decimalpl><MATH [^>]*/></XDFAXIS></XDFTABLE>", lambda _: z, new)
            x = lambda s: re.search(r'<XDFAXIS id="x">.*?</XDFAXIS>', s, re.S)[0]
            eq = lambda s: re.search(r'<MATH equation="(.*?)"', s)[1]
            mine_x, old_x = x(new), x(old)
            if "<BOSCHAXIS" in mine_x and eq(mine_x) != eq(old_x):       # the sibling knows a scale for this input
                assert eq(mine_x) == "x", title
                scaled = lambda m: f'value="{eval(eq(old_x), {"__builtins__": {}}, {"x": int(m[1])}):.0f}"'
                mine_x = re.sub(r'value="(\d+)"', scaled, mine_x).replace('<MATH equation="x"', f'<MATH equation="{eq(old_x)}"')
            label = re.search("<units>.*?</units>", old_x)[0]
            new = new.replace(x(new), re.sub("<units>.*?</units>", lambda _: label, mine_x, count=1))
        out.append(new)
    assert len(out) == len(items)
    text = re.sub(r"<CATEGORY index=.*?(?=</XDFHEADER>)", lambda _: "".join(f'<CATEGORY index="{i}" name="{n}"/>' for i, n in enumerate(order)), text, flags=re.S)
    start, end = text.index("</XDFHEADER>") + 12, text.index("</XDFFORMAT>")
    with open(target, "wb") as f:
        f.write(gzip.compress((text[:start] + "".join(out) + text[end:]).encode("utf-8"), 9, mtime=0))
    unknown = sum("<title>Map " in x for x in out)
    path = os.path.join(os.path.dirname(os.path.abspath(target)), "index.json")
    index = json.load(open(path, encoding="utf-8"))
    entry = next(e for e in index if e["file"] == os.path.basename(target))
    entry["app"] = re.sub(r"\d+ named items(.*?)plus \d+ unidentified", lambda m: f"{len(out) - unknown} named items{m[1]}plus {unknown} unidentified", entry["app"])
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
    print(f"{os.path.basename(target)}: {len(out)} items, {unknown} unidentified")


if __name__ == "__main__":
    main(*sys.argv[1:]) if len(sys.argv) == 3 else sys.exit(__doc__)
