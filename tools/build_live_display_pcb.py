#!/usr/bin/env python3
"""Lays out and routes a board of the live display from its schematic, checks it, and writes the order files.

    python tools/build_live_display_pcb.py obd_unit        # or obd_dongle, or screen_power; needs KiCad 7 and the Python that KiCad installs (pcbnew)
"""
import csv, heapq, math, os, re, subprocess, sys, tempfile, zipfile
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "docs", "live_display", "kicad"))
ORDER = os.path.normpath(os.path.join(OUT, "..", "order"))
LIB = "/usr/share/kicad/footprints"
NAME = sys.argv[1] if len(sys.argv) > 1 else "obd_unit"
DONGLE = NAME == "obd_dongle"                    # the OBD plug is soldered to the board
OBD = NAME == "obd_unit" or DONGLE
W, H = (44, 44) if DONGLE else (80, 48) if OBD else (68, 28)             # board size, mm
mm = lambda x, y: VECTOR2I(FromMM(x), FromMM(y))

# ref: x, y, rotation, reference text offset
PLACE = {
    "J1": (1.9, 8, 90, (4.6, -2.4)), "F1": (11, 40.5, 0, (0, 0)), "D2": (18.4, 40.5, 180, (0, -2.75)), "D1": (11.6, 35.5, 180, (0, 0)), "U2": (12, 28, 180, (0, 0)),
    "C4": (9.9, 31.95, 0, (-2.6, 0)), "C5": (13.9, 31.95, 0, (2.8, -1.7)), "R1": (18.8, 33.5, 90, (0, 0)), "R2": (18.8, 26.5, 0, (0, -1.7)),
    "R3": (10, 21.5, 0, (0, -1.7)), "R4": (14.6, 21.5, 0, (0, -1.7)), "C6": (19.2, 21.5, 0, (0, -1.7)), "J2": (10.19, 4.5, 90, (3.8, -2.4)),
    "U1": (26.6, 40.4, 0, (2.5, -3)), "C1": (27.8, 29.3, 0, (0, 0)), "C2": (26, 23.2, 0, (0, 1.7)), "C3": (37.4, 38.6, 90, (0, -3.2)), "D3": (41.3, 30, 270, (-2.6, 0)),
    "R5": (33.4, 23.4, 90, (0, 2.6)), "D4": (36.6, 23.4, 90, (0, 3.1)), "U3": (33.5, 11, 270, (-8, 0)),
} if DONGLE else {
    "J1": (10, 11.3, 0, (0, -3.2)), "F1": (18.5, 6.5, 0, (0, -2.9)), "D1": (18.5, 13.5, 90, (0, 4.6)), "D2": (25.9, 6.5, 180, (0, -2.4)),
    "C1": (34.4, 7, 0, (0, -4.4)), "C2": (35.5, 13.2, 0, (0, 1.7)), "U1": (43, 9.2, 0, (2.5, 3.2)), "C3": (53.5, 9, 90, (0, 3.1)), "D3": (59, 5, 180, (0, -2.4)),
    "R1": (20.5, 24, 90, (-2.4, 0)), "U2": (33, 24, 180, (0, -3.5)), "C4": (27.5, 28.5, 0, (0, 1.8)), "C5": (38.8, 28.5, 0, (0, 1.8)),
    "R2": (43.5, 24, 90, (0, -2.7)), "R3": (43.5, 30, 0, (0, 1.8)), "R4": (48.5, 30, 0, (0, 1.8)), "C6": (48.5, 26.5, 0, (0, -1.7)),
    "R5": (53, 22, 90, (0, -2.7)), "D4": (53, 28, 90, (0, 3)), "U3": (69.5, 17, 270, (-9.5, 0)), "J2": (10, 44.81, 180, (32, -8)),
} if OBD else {
    "J1": (10, 11.5, 0, (0, -3.2)), "F1": (18.5, 6.5, 0, (0, -2.9)), "D1": (18.5, 13.5, 90, (0, 4.6)), "D2": (25.9, 6.5, 180, (0, -2.4)),
    "C1": (34.4, 7, 0, (0, -4.4)), "C2": (35.5, 13.2, 0, (0, 1.7)), "U1": (43, 9.2, 0, (2.5, 3.2)), "C3": (53.5, 9, 90, (0, 3.1)),
    "R1": (47, 19, 0, (0, -1.8)), "D3": (47, 23, 180, (0, 1.9)), "J2": (59.5, 9.5, 0, (0, -2.6)),
}
BYHAND = ("J1", "J2", "U1") + (("U3",) if OBD else ())
FIRST = ["K_OBD", "K_RX", "K_TX"]                # short hops at the transceiver, before the wide supply tracks fill the space
POWER = {"VPROT": 0.6, "+5V": 0.7, "5V_MCU": 0.7}


def make_xiao():
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID(NAME, "XIAO_Sockets"))
    for i in range(14):                          # USB at the top, pin 1 (D0) top left, 14 (5V) top right
        x, y = (-7.62, -7.62 + 2.54 * i) if i < 7 else (7.62, 7.62 - 2.54 * (i - 7))
        pad(fp, str(i + 1), x, y, 1.7, 1.0, square=i == 0)
    for l, m in ((pcbnew.F_SilkS, 0.0), (pcbnew.F_CrtYd, 0.25)):
        rect(fp, -8.9 - m, -10.2 - m, 8.9 + m, 10.5 + m, l)
    line(fp, -4.5, -10.2, -4.5, -6, pcbnew.F_SilkS); line(fp, 4.5, -10.2, 4.5, -6, pcbnew.F_SilkS); line(fp, -4.5, -6, 4.5, -6, pcbnew.F_SilkS)
    return fp


def make_cable():
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID("obd_unit", "OBD_Cable"))
    for i, n in enumerate(("16", "7", "4", "5")):  # pads carry the OBD pin numbers
        pad(fp, n, 0, 3.81 * i, 2.6, 1.3, square=i == 0)
    rect(fp, -1.75, -1.75, 1.75, 13.2, pcbnew.F_SilkS); rect(fp, -2, -2, 2, 13.45, pcbnew.F_CrtYd)
    return fp


def make_plug():
    """OBD-II male plug, 90 degree PCB type: 2 rows of 8, 4.00 mm apart, rows 3.00 mm apart (Jiatel CR-PG001 drawing; Macchina's CCBDM20 has the same holes).
    The plug points to -y. Pins 1-8 are the row nearer the plug; its rear face is 2.25 mm in front of them, just off the board."""
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID(NAME, "OBD_Plug"))
    for i in range(16): pad(fp, str(i + 1), -4 * (i % 8), 3 * (i // 8), 2.3, 1.45, square=i == 0)
    rect(fp, -34.13, -22.25, 6.13, -2.25, pcbnew.F_Fab); rect(fp, -34.4, -22.5, 6.4, -2, pcbnew.F_CrtYd)
    return fp


def make_car():
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID("screen_power", "Car_Cable"))
    for i in range(2): pad(fp, str(i + 1), 0, 5.08 * i, 2.6, 1.3, square=i == 0)
    rect(fp, -1.75, -1.75, 1.75, 6.83, pcbnew.F_SilkS); rect(fp, -2, -2, 2, 7.08, pcbnew.F_CrtYd)
    return fp


def pad(fp, n, x, y, size, drill, square=False):
    p = pcbnew.PAD(fp); p.SetNumber(n); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetShape(pcbnew.PAD_SHAPE_RECT if square else pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(pcbnew.VECTOR2I(FromMM(size), FromMM(size))); p.SetDrillSize(pcbnew.VECTOR2I(FromMM(drill), FromMM(drill)))
    p.SetLayerSet(p.PTHMask()); p.SetPosition(mm(x, y)); p.SetPos0(mm(x, y)); fp.Add(p)


def line(fp, x1, y1, x2, y2, layer):
    s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(FromMM(0.05 if layer == pcbnew.F_CrtYd else 0.15))
    s.SetStart0(mm(x1, y1)); s.SetEnd0(mm(x2, y2)); s.SetDrawCoord(); fp.Add(s)
def rect(fp, x1, y1, x2, y2, layer):
    for a in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)): line(fp, *a, layer)


def netlist():
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, "n.net")
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", f, os.path.join(OUT, NAME + ".kicad_sch")], check=True, capture_output=True)
        s = open(f, encoding="utf-8").read()
    comps = {m[0]: (m[1], m[2]) for m in re.findall(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', s)}
    nets = {}
    for n in s[s.index("(nets"):].split("(net (")[1:]:
        name = re.search('name "([^"]*)"', n).group(1).lstrip("/")
        for ref, pin in re.findall(r'\(node \(ref "([^"]*)"\) \(pin "([^"]*)"', n): nets[(ref, pin)] = name
    return comps, nets


comps, nets = netlist()
assert set(comps) == set(PLACE), set(comps) ^ set(PLACE)
board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.m_CopperEdgeClearance = FromMM(0.3); ds.m_MinClearance = FromMM(0.2); ds.m_TrackMinWidth = FromMM(0.2); ds.m_ViasMinSize = FromMM(0.6); ds.m_MinThroughDrill = FromMM(0.3)
items = {}
for name in sorted({n for n in nets.values()}):
    items[name] = pcbnew.NETINFO_ITEM(board, name); board.Add(items[name])
mine = {"XIAO_Sockets": make_xiao, **({"OBD_Plug": make_plug} if DONGLE else {"OBD_Cable": make_cable})} if OBD else {"Car_Cable": make_car}
for ref, (value, fpname) in comps.items():
    lib, name = fpname.split(":")
    fp = mine[name]() if lib == NAME else pcbnew.FootprintLoad(f"{LIB}/{lib}.pretty", name)
    x, y, rot, (tx, ty) = PLACE[ref]
    fp.SetReference(ref); fp.SetValue(value); fp.SetFPID(pcbnew.LIB_ID(lib, name))
    board.Add(fp); fp.SetPosition(mm(x, y)); fp.SetOrientationDegrees(rot)
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE if ref in BYHAND else pcbnew.FP_SMD)
    r = fp.Reference(); r.SetPosition(mm(x + tx, y + ty)); r.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T)); r.SetLayer(pcbnew.F_SilkS); r.SetVisible(True)
    r.SetTextSize(pcbnew.VECTOR2I(FromMM(1), FromMM(1))); r.SetTextThickness(FromMM(0.15)); fp.Value().SetVisible(False)
    for p in fp.Pads():
        if (ref, p.GetNumber()) in nets: p.SetNet(items[nets[(ref, p.GetNumber())]])

def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.1)); s.SetStart(mm(x1, y1)); s.SetEnd(mm(x2, y2)); board.Add(s)
for a in ((0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)): edge(*a)
HOLES = [(2.7, 2.7), (2.7, H - 2.7)] if DONGLE else [(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5), (4, 13 if OBD else 10.5), (4, 21 if OBD else 17.5)]     # four M3 corners, two for a cable tie
for i, (x, y) in enumerate(HOLES):
    fp = pcbnew.FootprintLoad(f"{LIB}/MountingHole.pretty", "MountingHole_2.2mm_M2" if DONGLE else "MountingHole_3.2mm_M3")
    fp.SetReference(f"H{i+1}"); fp.Reference().SetVisible(False); fp.Value().SetVisible(False); board.Add(fp); fp.SetPosition(mm(x, y))
    fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)

def text(t, x, y, size=1.0, just=pcbnew.GR_TEXT_H_ALIGN_CENTER, layer=pcbnew.F_SilkS):
    s = pcbnew.PCB_TEXT(board); s.SetText(t); s.SetPosition(mm(x, y)); s.SetLayer(layer); s.SetTextSize(pcbnew.VECTOR2I(FromMM(size), FromMM(size))); s.SetTextThickness(FromMM(size * 0.15)); s.SetHorizJustify(just)
    if layer == pcbnew.B_SilkS: s.SetMirrored(True)
    board.Add(s)
L = pcbnew.GR_TEXT_H_ALIGN_LEFT
if DONGLE:
    text("1", 1.9, 5.9, 0.8); text("8", 1.9, 38.2, 0.8); text("16", 4.9, 38.2, 0.8)
    for i, t in enumerate(("GND", "3V3", "SCL", "SDA")): text(t, 10.19 + 2.54 * i, 7, 0.8)
    text("OLED above", 14, 11.5, 1); text("match pin names", 14, 13.5, 0.9)
    text("USB", 41.6, 11, 1); text("OBD DONGLE", 33, 10, 1); text("rev 1", 33, 12, 1)
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT); s.SetLayer(pcbnew.F_Fab); s.SetWidth(FromMM(0.1)); s.SetStart(mm(8, 3)); s.SetEnd(mm(20, 41)); board.Add(s)
    text("MS43 live display", 25, 24, 1.3, layer=pcbnew.B_SilkS); text("one-piece OBD unit rev 1", 25, 26.5, 1.1, layer=pcbnew.B_SilkS)
elif OBD:
    for i, (n, t) in enumerate((("16", "+12V"), ("7", "K"), ("4", "GND"), ("5", "GND"))): text(t, 12.1, 11.3 + 3.81 * i, 0.8, L); text(n, 7.4, 11.3 + 3.81 * i, 0.9)
    text("USB", 77.3, 17, 1); text("OBD UNIT rev 3", 62, 31.2, 1.1)
    for i, t in enumerate(("GND", "VCC 3.3V", "SCL", "SDA")): text(t, 11.7, 44.81 - 2.54 * i, 0.9, L)
    text("0.91 inch OLED sits here", 30, 41, 1); text("match its pin names", 30, 43.2, 1)
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(FromMM(0.15)); s.SetStart(mm(8.2, 35)); s.SetEnd(mm(46.5, 47)); board.Add(s)
    text("MS43 wireless display: OBD unit rev 3", 40, 4, 1.3, layer=pcbnew.B_SilkS); text("Numbers at the cable pads are OBD plug pins", 38, 30.5, 1, layer=pcbnew.B_SilkS)
else:
    text("+12V", 12.1, 11.5, 0.8, L); text("GND", 12.1, 16.58, 0.8, L)
    for i, t in enumerate(("5V", "TX", "RX", "GND")): text(t, 61.2, 9.5 + 2.54 * i, 0.9, L)
    text("to screen P1", 58.5, 20, 1); text("SCREEN POWER rev 1", 30, 25, 1.1); text("12 V in, 5 V out", 30, 22.5, 1)
    text("MS43 display: 12 V input for the screen", 34, 22, 1.2, layer=pcbnew.B_SilkS)

# ---- routing: shortest path on a 0.25 mm grid, two layers; ground is poured afterwards ----
S, CLR = 0.25, 0.22
NX, NY = int(W / S) + 1, int(H / S) + 1
pads = [(p, p.GetNetname(), ToMM(p.GetPosition().x), ToMM(p.GetPosition().y)) for p in board.GetPads()]
done = []                                         # (net, x1, y1, x2, y2, half width, layers)


def blocked(net, half, isvia=False):
    grid = [bytearray(NX * NY), bytearray(NX * NY)]
    def mark(layers, x1, y1, x2, y2, inside):
        for j in range(max(0, math.floor(y1 / S)), min(NY, math.ceil(y2 / S) + 1)):
            for i in range(max(0, math.floor(x1 / S)), min(NX, math.ceil(x2 / S) + 1)):
                if inside(i * S, j * S):
                    for l in layers: grid[l][j * NX + i] = 1
    r = half + CLR
    for p, n, px, py in pads:
        own = n == net and n                      # a via must stay off its own surface-mount pads too, or it drains the solder
        if own and not (isvia and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD): continue
        r = half + (0.1 if own else CLR)
        b = p.GetBoundingBox(); x1, y1, x2, y2 = ToMM(b.GetLeft()), ToMM(b.GetTop()), ToMM(b.GetRight()), ToMM(b.GetBottom())
        ls = [l for l, k in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if p.IsOnLayer(k)] or [0, 1]
        mark(ls if not own else (0, 1), x1 - r, y1 - r, x2 + r, y2 + r, lambda x, y: math.hypot(max(x1 - x, 0, x - x2), max(y1 - y, 0, y - y2)) < r)
    for i, (x, y) in enumerate(HOLES):             # keep signals out from under the corner screw heads
        k = (2.2 if DONGLE else 3.3 if i < 4 else 2.0) + half; mark((0, 1), x - k, y - k, x + k, y + k, lambda a, b: math.hypot(a - x, b - y) < k)
    r = half + CLR
    for n, x1, y1, x2, y2, h, ls in done:
        if n == net: continue
        q, dx, dy = r + h, x2 - x1, y2 - y1
        def near(x, y):
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / ((dx * dx + dy * dy) or 1)))
            return math.hypot(x - x1 - t * dx, y - y1 - t * dy) < q
        mark(ls, min(x1, x2) - q, min(y1, y2) - q, max(x1, x2) + q, max(y1, y2) + q, near)
    e = int((0.4 + half) / S) + 1
    for l in (0, 1):
        for j in range(NY):
            for i in range(NX):
                if i < e or j < e or i >= NX - e or j >= NY - e: grid[l][j * NX + i] = 1
    return grid


def route(net, width):
    half, viah = width / 2, 0.35
    g, gv = blocked(net, half), blocked(net, viah, True)
    todo = [[(l, round(y / S) * NX + round(x / S)) for l, k in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if p.IsOnLayer(k)] + [(x, y)] for p, n, x, y in pads if n == net]
    tree = set(todo[0][:-1]); exact = {c[1]: t[-1] for t in todo for c in t[:-1]}; todo = todo[1:]
    while todo:
        goals = {c: t for t in todo for c in t[:-1]}
        heap = [(0, c, None, -1) for c in tree]; heapq.heapify(heap); seen = {}
        end = None
        while heap:
            cost, c, prev, d0 = heapq.heappop(heap)
            if c in seen: continue
            seen[c] = prev
            if c in goals: end = c; break
            l, k = c; i, j = k % NX, k // NX
            for d, (dx, dy) in enumerate(((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))):
                a, b = i + dx, j + dy; m = (l, b * NX + a)
                if 0 <= a < NX and 0 <= b < NY and m not in seen and (not g[l][m[1]]):
                    heapq.heappush(heap, (cost + math.hypot(dx, dy) * (1 if l == 0 else 1.3) + (0 if d0 in (d, -1) else 0.6), m, c, d))
            m = (1 - l, k)
            if m not in seen and not gv[0][k] and not gv[1][k]: heapq.heappush(heap, (cost + 14, m, c, -1))
        if end is None: sys.exit(f"No route for {net}, to {[t[-1] for t in todo]}")
        path = [end]
        while seen[path[-1]] is not None: path.append(seen[path[-1]])
        tree.update(path); todo.remove(goals[end])
        pts = [(l, k, *(exact.get(k) or ((k % NX) * S, (k // NX) * S))) for l, k in path]
        i = 0
        while i < len(pts) - 1:
            a, b = pts[i], pts[i + 1]
            if a[0] != b[0]: via(net, a[2], a[3]); i += 1; continue
            j = i + 1                             # join straight runs into one track
            while j + 1 < len(pts) and pts[j + 1][0] == a[0] and abs((pts[j][2] - a[2]) * (pts[j + 1][3] - a[3]) - (pts[j][3] - a[3]) * (pts[j + 1][2] - a[2])) < 1e-6: j += 1
            b = pts[j]
            t = pcbnew.PCB_TRACK(board); t.SetStart(mm(a[2], a[3])); t.SetEnd(mm(b[2], b[3])); t.SetWidth(FromMM(width)); t.SetLayer((pcbnew.F_Cu, pcbnew.B_Cu)[a[0]]); t.SetNet(items[net]); board.Add(t)
            done.append((net, a[2], a[3], b[2], b[3], half, (a[0],))); i = j


def via(net, x, y):
    v = pcbnew.PCB_VIA(board); v.SetPosition(mm(x, y)); v.SetWidth(FromMM(0.7)); v.SetDrill(FromMM(0.35)); v.SetNet(items[net]); board.Add(v)
    done.append((net, x, y, x, y, 0.35, (0, 1)))


count = {n: sum(1 for p in pads if p[1] == n) for n in items}
wanted = [n for n in items if n != "GND" and count[n] > 1]
fused = nets[("F1", "2")], nets[("J1", "16" if OBD else "1")]
for n in sorted(wanted, key=lambda n: (n not in fused, n not in FIRST, n not in POWER, count[n])):
    route(n, POWER.get(n, 0.7 if n in fused else 0.3))
# a via beside every surface-mount ground pad, then a few more to tie the two ground layers together
gv = lambda: blocked("GND", 0.35, True)
def free(g, x, y): k = round(y / S) * NX + round(x / S); return not g[0][k] and not g[1][k]
for p, n, x, y in pads:
    if n == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
        g, f = gv(), blocked("GND", 0.25)[0]
        near = sorted((math.hypot(i * S - x, j * S - y), i * S, j * S) for i in range(round(x / S) - 14, round(x / S) + 15) for j in range(round(y / S) - 14, round(y / S) + 15) if 0 < i < NX and 0 < j < NY)
        clear = lambda a, b: all(not f[round((y + (b - y) * k / 20) / S) * NX + round((x + (a - x) * k / 20) / S)] for k in range(21))
        spot = next(((a, b) for _, a, b in near if free(g, a, b) and clear(a, b)), None)
        if spot is None: sys.exit(f"No room for a ground via at {p.GetParent().GetReference()}")
        via("GND", *spot)
        t = pcbnew.PCB_TRACK(board); t.SetStart(mm(x, y)); t.SetEnd(mm(*spot)); t.SetWidth(FromMM(0.5)); t.SetLayer(pcbnew.F_Cu); t.SetNet(items["GND"]); board.Add(t)
g = gv()
for x in range(6, W, 8):
    for y in (2, 10, 17, 25, 32, 40, 46):
        if y < H and free(g, x, y) and all(math.hypot(x - q[2], y - q[3]) > 2 for q in pads): via("GND", x, y)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(items["GND"]); z.SetLocalClearance(FromMM(0.25)); z.SetMinThickness(FromMM(0.25)); z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.5))
    o = z.Outline(); o.NewOutline()
    for x, y in ((0.4, 0.4), (W - 0.4, 0.4), (W - 0.4, H - 0.4), (0.4, H - 0.4)): o.Append(FromMM(x), FromMM(y))
    board.Add(z)

# ---- save, check, export ----
os.makedirs(ORDER, exist_ok=True)
pcb = os.path.join(OUT, NAME + ".kicad_pcb")
board.SetFileName(pcb); pcbnew.SaveBoard(pcb, board)
for name, f in mine.items():
    os.makedirs(os.path.join(OUT, NAME + ".pretty"), exist_ok=True)
    pcbnew.FootprintSave(os.path.join(OUT, NAME + ".pretty"), f())
board = pcbnew.LoadBoard(pcb)                   # filling only works on a board that was loaded from a file
pcbnew.ZONE_FILLER(board).Fill(board.Zones()); pcbnew.SaveBoard(pcb, board)
drc = os.path.join(tempfile.gettempdir(), NAME + "_drc.txt")
pcbnew.WriteDRCReport(board, drc, pcbnew.EDA_UNITS_MILLIMETRES, True)
report = open(drc).read(); print(report)
with tempfile.TemporaryDirectory() as t:
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "-o", t, "-l", "F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", pcb], check=True, capture_output=True)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "-o", t + "/", pcb], check=True, capture_output=True)
    with zipfile.ZipFile(os.path.join(ORDER, NAME + "_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(t)): z.write(os.path.join(t, f), f)
        print(sorted(z.namelist()))
PARTS = {"F1": "Littelfuse 1812L050/60MR", "D1": "SMBJ22A (one-way type, not CA)", "D2": "SS16, SMA package", "D3": "SS14, SMA package", "C1": "47 uF 50 V electrolytic, 6.3 x 7.7 mm SMD", "C2": "100 nF 50 V X7R 0805", "C4": "100 nF 50 V X7R 0805",
         "C5": "100 nF 50 V X7R 0805", "C6": "100 nF 50 V X7R 0805", "C3": "22 uF 16 V X5R 1206", "U1": "Traco TSR 1-2450", "U2": "ST L9637D013TR (SO-8)", "U3": "Seeed XIAO ESP32C3, on two 7-way 2.54 mm sockets", "R1": "510 ohm 0.75 W 2010", "R2": "10 k 1% 0805",
         "R3": "100 k 1% 0805", "R4": "10 k 1% 0805", "R5": "1 k 0805", "D4": "green LED 0805", "J1": "4-wire cable to a male OBD-II plug, soldered in", "J2": "0.91 inch 128x32 OLED module, SSD1306, I2C, 4 pins: GND VCC SCL SDA"}
if DONGLE: PARTS["J1"] = "OBD-II male plug, 16 pin, 90 degree, PCB type, 12 V: Jiatel CR-PG001 or the same shape"; PARTS["J2"] += ", on a 4-way 2.54 mm socket 8.5 mm high"
if not OBD: PARTS = {**{k: PARTS[k] for k in ("F1", "D1", "D2", "C1", "C2", "C3", "U1")}, "R1": PARTS["R5"], "D3": PARTS["D4"], "J1": "2-wire cable from the fuse tap and ground, soldered in", "J2": "4-pin 2.54 mm header"}
rows = {}
for r in sorted(PARTS, key=lambda r: (r[0], int(r[1:]))): rows.setdefault((PARTS[r], comps[r][1].split(":")[1], r in BYHAND), []).append(r)
with open(os.path.join(ORDER, NAME + "_bom.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "Fitted by"])
    for (part, fp, hand), refs in rows.items(): w.writerow([part, ",".join(refs), fp, "you" if hand else "board house or you"])
with open(os.path.join(ORDER, NAME + "_placement.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for fp in board.GetFootprints():
        if fp.GetAttributes() & pcbnew.FP_SMD: w.writerow([fp.GetReference(), f"{ToMM(fp.GetPosition().x):.2f}mm", f"{-ToMM(fp.GetPosition().y):.2f}mm", "Top", f"{fp.GetOrientationDegrees() % 360:g}"])
