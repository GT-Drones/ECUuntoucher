#!/usr/bin/env python3
"""Puts the one-piece OBD board and the screen's 12 V input board on one snap-apart (V-cut) panel, checks it, and writes the order files.

    python tools/build_live_display_panel.py      # needs KiCad 7 and its Python (pcbnew). Run build_live_display_pcb.py for both boards first

Every score runs straight across the whole panel, as board makers require. What a score can't separate is a 2 mm milled slot.
The input board's part names get +100 here (C1 becomes C101), since both boards have a C1.
"""
import csv, os, re, subprocess, tempfile, zipfile
from collections import defaultdict
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
HERE = os.path.dirname(os.path.abspath(__file__))
KI = os.path.normpath(os.path.join(HERE, "..", "docs", "live_display", "kicad"))
ORDER = os.path.normpath(os.path.join(KI, "..", "order"))
NAME = "both_boards_panel"
mm = lambda x, y: VECTOR2I(FromMM(x), FromMM(y))
RAIL, BAR, SLOT, W = 7, 5, 2, 80                  # end rails, middle bar, milled slots, panel width
PWR = ("screen_power", 0, RAIL, 68, 28, "P_", 100)           # file, x, y, width, height, net prefix, added to part numbers
OBD = ("obd_dongle", 0, RAIL + 28 + BAR, 44, 44, "O_", 0)
H = OBD[2] + OBD[4] + RAIL
SCORES = [PWR[2], PWR[2] + PWR[4], OBD[2], OBD[2] + OBD[4]]
EDGE = 0.5                                        # copper to board edge. Makers ask for 0.4 from a score

panel = pcbnew.BOARD()
ds = panel.GetDesignSettings()
ds.m_CopperEdgeClearance = FromMM(0.4); ds.m_MinClearance = FromMM(0.2); ds.m_TrackMinWidth = FromMM(0.2); ds.m_ViasMinSize = FromMM(0.6); ds.m_MinThroughDrill = FromMM(0.3)
want = {}                                         # (ref, pad) -> net, to compare afterwards


def shift(ref, add): return re.sub(r"\d+$", lambda m: str(int(m[0]) + add), ref) if add else ref


for name, dx, dy, w, h, pre, add in (PWR, OBD):
    src = pcbnew.LoadBoard(os.path.join(KI, name + ".kicad_pcb"))
    nets = {}
    for n in src.GetNetsByName().values():
        if n.GetNetname(): nets[n.GetNetname()] = pcbnew.NETINFO_ITEM(panel, pre + n.GetNetname()); panel.Add(nets[n.GetNetname()])
    def adopt(item, old):
        if old: item.SetNet(nets[old])
    for fp in src.GetFootprints():
        c = pcbnew.FOOTPRINT(fp); panel.Add(c); c.Move(mm(dx, dy))
        c.SetReference(shift(fp.GetReference(), add))
        if add: c.Reference().SetTextSize(mm(0.8, 0.8)); c.Reference().SetTextThickness(FromMM(0.12))      # one more digit in the same room
        for p, q in zip(c.Pads(), fp.Pads()):
            adopt(p, q.GetNetname())
            if q.GetNetname(): want[(c.GetReference(), q.GetNumber())] = pre + q.GetNetname()
    for t in src.GetTracks():
        c = t.Duplicate(); panel.Add(c); c.Move(mm(dx, dy)); adopt(c, t.GetNetname())
    for d in src.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts: continue
        c = d.Duplicate(); panel.Add(c); c.Move(mm(dx, dy))
    for z in src.Zones():
        c = z.Duplicate(); o = c.Outline(); o.RemoveAllContours(); o.NewOutline()
        for x, y in ((EDGE, EDGE), (w - EDGE, EDGE), (w - EDGE, h - EDGE), (EDGE, h - EDGE)): o.Append(mm(dx + x, dy + y))
        panel.Add(c); adopt(c, z.GetNetname())


def seg(a, b, layer=pcbnew.Edge_Cuts, width=0.1, board=panel, mid=None):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC if mid else pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(FromMM(width))
    s.SetArcGeometry(mm(*a), mm(*mid), mm(*b)) if mid else (s.SetStart(mm(*a)), s.SetEnd(mm(*b)))
    board.Add(s); return s
for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))): seg(a, b)
SLOTS = []
for _, dx, dy, w, h, _, _ in (PWR, OBD):          # the round ends lie in the waste, so each board keeps square corners
    x1, x2, y1, y2, r = dx + w, dx + w + SLOT, dy - 1, dy + h + 1, SLOT / 2
    SLOTS.append((x1, x2, y1 - r, y2 + r))
    seg((x1, y1), (x1, y2)); seg((x2, y1), (x2, y2))
    seg((x1, y1), (x2, y1), mid=(x1 + r, y1 - r)); seg((x1, y2), (x2, y2), mid=(x1 + r, y2 + r))


def text(t, x, y, size=1.2, layer=pcbnew.F_SilkS, board=panel):
    s = pcbnew.PCB_TEXT(board); s.SetText(t); s.SetPosition(mm(x, y)); s.SetLayer(layer); s.SetTextSize(mm(size, size)); s.SetTextThickness(FromMM(size * 0.15))
    if layer == pcbnew.B_SilkS: s.SetMirrored(True)
    board.Add(s)
text("SNAP OFF", 40, 3.5); text("SNAP OFF", 40, H - 3.5); text("SNAP OFF", 20, PWR[2] + PWR[4] + 2.5); text("SNAP OFF", 63, OBD[2] + 22, 1.6)
text("fit the OBD plug after snapping", 63, OBD[2] + 25, 1)
for y in SCORES:                                  # a dashed mark in the waste beside each score, clear of both boards
    text("V-CUT", W - 3.5, y + (-1.2 if y in (SCORES[0], SCORES[2]) else 1.2), 0.9)
for i, (x, y) in enumerate(((4, 3.5), (W - 4, 3.5), (4, H - 3.5), (W - 4, H - 3.5))):
    f = pcbnew.FootprintLoad("/usr/share/kicad/footprints/MountingHole.pretty", "MountingHole_2.2mm_M2"); f.SetReference(f"T{i+1}"); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    for p in f.Pads(): p.SetSize(mm(2, 2)); p.SetDrillSize(mm(2, 2))
    f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM); panel.Add(f); f.SetPosition(mm(x, y))
FID = [(12, 3.5), (W - 12, 3.5), (12, H - 3.5)]   # three, so a machine can't load the panel the wrong way round
for i, (x, y) in enumerate(FID):
    f = pcbnew.FootprintLoad("/usr/share/kicad/footprints/Fiducial.pretty", "Fiducial_1mm_Mask2mm"); f.SetReference(f"FID{i+1}"); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM); panel.Add(f); f.SetPosition(mm(x, y))

pcb = os.path.join(KI, NAME + ".kicad_pcb")
pcbnew.SaveBoard(pcb, panel); panel = pcbnew.LoadBoard(pcb)     # filling only works on a board that was loaded from a file
pcbnew.ZONE_FILLER(panel).Fill(panel.Zones()); pcbnew.SaveBoard(pcb, panel); panel.BuildConnectivity()

# ---- checks ----
got = {(f.GetReference(), p.GetNumber()): p.GetNetname() for f in panel.GetFootprints() for p in f.Pads() if p.GetNetname()}
assert got == want, set(got.items()) ^ set(want.items())
assert panel.GetConnectivity().GetUnconnectedCount(False) == 0, "unconnected"
where = {"P_": PWR, "O_": OBD}
least = defaultdict(lambda: 99.0)                 # copper to each board's own edge, and every item inside its own board
def inside(net, x1, y1, x2, y2, what):
    _, dx, dy, w, h, _, _ = where[net[:2]]
    for k, d in (("left", x1 - dx), ("right", dx + w - x2), ("top", y1 - dy), ("bottom", dy + h - y2)): least[(net[:2], k)] = min(least[(net[:2], k)], round(d, 3))
for it in [p for p in panel.GetPads() if p.GetNetname()] + list(panel.GetTracks()):
    b = it.GetBoundingBox(); inside(it.GetNetname(), ToMM(b.GetLeft()), ToMM(b.GetTop()), ToMM(b.GetRight()), ToMM(b.GetBottom()), it)
for z in panel.Zones():
    assert z.IsFilled()
    for l in z.GetLayerSet().Seq():
        b = z.GetFilledPolysList(l).BBox(); inside(z.GetNetname(), ToMM(b.GetLeft()), ToMM(b.GetTop()), ToMM(b.GetRight()), ToMM(b.GetBottom()), z)
print("least copper to edge, mm:", dict(least)); assert min(least.values()) >= 0.4, least
drc = os.path.join(tempfile.gettempdir(), NAME + "_drc.txt"); pcbnew.WriteDRCReport(panel, drc, pcbnew.EDA_UNITS_MILLIMETRES, True); print(open(drc).read())
print(f"panel {W} x {H} mm, scores at y = {SCORES}, slots {SLOTS}")

# ---- order files ----
with tempfile.TemporaryDirectory() as t:
    sub = lambda *a: subprocess.run(["kicad-cli", "pcb", "export", *a], check=True, capture_output=True)
    sub("gerbers", "-o", t, "-l", "F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask", pcb); sub("drill", "-o", t + "/", pcb)
    cut = pcbnew.LoadBoard(pcb)                   # the maker reads the scores from the outline file, named V-CUT
    for y in SCORES:
        seg((-3, y), (W + 3, y), board=cut); text("V-CUT", W + 7, y, 1.5, pcbnew.Edge_Cuts, cut)
    f = os.path.join(t, NAME + "_cut.kicad_pcb"); pcbnew.SaveBoard(f, cut); g = os.path.join(t, "g"); os.mkdir(g)
    sub("gerbers", "-o", g, "-l", "Edge.Cuts", f)
    e = [x for x in os.listdir(g) if "Edge" in x]; assert len(e) == 1, os.listdir(g)
    os.rename(os.path.join(g, e[0]), os.path.join(t, NAME + "-Edge_Cuts.gm1"))
    with zipfile.ZipFile(os.path.join(ORDER, NAME + "_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for x in sorted(os.listdir(t)):
            if x.startswith(NAME) and not x.endswith((".kicad_pcb", ".kicad_prl", ".kicad_pro", ".gbrjob")): z.write(os.path.join(t, x), x)
bom, place = {}, []
for name, dx, dy, w, h, pre, add in (OBD, PWR):
    for r in csv.DictReader(open(os.path.join(ORDER, name + "_bom.csv"), encoding="utf-8-sig")):
        k = (r["Comment"], r["Footprint"], r["Fitted by"]); bom.setdefault(k, []).extend(shift(x, add) for x in r["Designator"].split(","))
    for r in csv.DictReader(open(os.path.join(ORDER, name + "_placement.csv"), encoding="utf-8-sig")):
        v = lambda s: float(s.replace("mm", ""))
        place.append((shift(r["Designator"], add), f'{v(r["Mid X"]) + dx:.2f}mm', f'{v(r["Mid Y"]) - dy:.2f}mm', r["Layer"], r["Rotation"]))
at = {f.GetReference(): f for f in panel.GetFootprints()}
for d, x, y, _, rot in place:                     # the list must agree with the board itself
    p = at[d].GetPosition(); assert abs(ToMM(p.x) - float(x[:-2])) < .06 and abs(ToMM(p.y) + float(y[:-2])) < .06 and round(at[d].GetOrientationDegrees()) % 360 == round(float(rot)) % 360, (d, x, y, rot, ToMM(p.x), ToMM(p.y), at[d].GetOrientationDegrees())
with open(os.path.join(ORDER, NAME + "_bom.csv"), "w", newline="", encoding="utf-8") as f:
    o = csv.writer(f); o.writerow(["Comment", "Designator", "Footprint", "Fitted by"]); [o.writerow([c, ",".join(d), fp, who]) for (c, fp, who), d in bom.items()]
with open(os.path.join(ORDER, NAME + "_placement.csv"), "w", newline="", encoding="utf-8") as f:
    o = csv.writer(f); o.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]); o.writerows(place)
print(len(place), "placed parts,", len(bom), "BOM lines")
