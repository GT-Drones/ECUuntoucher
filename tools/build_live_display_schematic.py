#!/usr/bin/env python3
"""Writes the wireless display's two circuits (KiCad 7 or later) to docs/live_display/kicad:
obd_unit.kicad_sch, obd_dongle.kicad_sch (the same circuit with the OBD plug soldered to the board), and screen_power.kicad_sch, the 12 V input board of the 5 inch screen.

    python tools/build_live_display_schematic.py [folder with KiCad's symbol libraries]
"""
import os, re, sys, uuid
LIB = sys.argv[1] if len(sys.argv) > 1 else "/usr/share/kicad/symbols"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "live_display", "kicad")
NS = uuid.UUID("6f1d3c52-6f0b-4b34-9d5e-0d6b6d53a7c1")
count = 0
def uid():
    global count; count += 1
    return str(uuid.uuid5(NS, str(count)))      # stable, so rebuilding gives the same file
ROOT, NAME = uid(), "obd_unit"
q = lambda s: '"' + s.replace('"', '\\"') + '"'
G = 2.54


def block(text, start):
    depth = i = 0
    instr = False
    for i in range(start, len(text)):
        c = text[i]
        if c == '"' and text[i - 1] != "\\": instr = not instr
        elif not instr:
            depth += (c == "(") - (c == ")")
            if depth == 0: return text[start:i + 1]


def stock(lib, name):
    t = open(os.path.join(LIB, lib + ".kicad_sym"), encoding="utf-8").read()
    b = block(t, t.index(f'(symbol "{name}"'))
    pins = {}
    for m in re.finditer(r"\(pin ", b):
        p = block(b, m.start())
        x, y = map(float, re.search(r"\(at (\S+) (\S+)", p).groups())
        pins[re.search(r'\(number "([^"]*)"', p).group(1)] = (x, y)
    return b.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1), pins


def box(name, ref, w, h, pins):
    """pins: (number, name, type, side, offset from the top in grid steps)"""
    s, at = "", {}
    for n, label, kind, side, k in pins:
        x, y, a = {"L": (-w / 2 - G, h / 2 - k * G, 0), "R": (w / 2 + G, h / 2 - k * G, 180), "B": (-w / 2 + k * G, -h / 2 - G, 90)}[side]
        at[n] = (x, y)
        s += f'(pin {kind} line (at {x} {y} {a}) (length {G}) (name {q(label)} (effects (font (size 1.27 1.27)))) (number {q(n)} (effects (font (size 1.27 1.27)))))\n'
    prop = "".join(f'(property "{k}" {q(v)} (at 0 0 0) (effects (font (size 1.27 1.27)){"" if i < 2 else " hide"}))\n' for i, (k, v) in enumerate([("Reference", ref), ("Value", name), ("Footprint", ""), ("Datasheet", "")]))
    return (f'(symbol "LiveDisplay:{name}" (in_bom yes) (on_board yes)\n{prop}(symbol "{name}_0_1" (rectangle (start {-w/2} {h/2}) (end {w/2} {-h/2}) (stroke (width 0.254) (type default)) (fill (type background))))\n'
            f'(symbol "{name}_1_1"\n{s}))'), at


SYM = {k: stock(*k.split(":")) for k in ("Device:R", "Device:C", "Device:C_Polarized", "Device:D_Schottky", "Device:D_TVS", "Device:Polyfuse", "Device:LED", "power:GND", "power:PWR_FLAG")}
SYM["Device:D_Zener"] = stock("Device", "D_Zener")
SYM["LiveDisplay:OBD2_PLUG"] = box("OBD2_PLUG", "J", 5 * G, 10 * G, [("16", "+12V", "passive", "R", 1), ("7", "K-LINE", "passive", "R", 5), ("4", "GND", "passive", "R", 7), ("5", "GND", "passive", "R", 9)])
SYM["LiveDisplay:TSR_1-2450"] = box("TSR_1-2450", "U", 6 * G, 4 * G, [("1", "VIN", "power_in", "L", 1), ("3", "+5V", "power_out", "R", 1), ("2", "GND", "power_in", "B", 3)])
SYM["LiveDisplay:L9637D"] = box("L9637D", "U", 6 * G, 8 * G, [("6", "K", "bidirectional", "L", 1), ("8", "LI", "input", "L", 3), ("7", "VS", "power_in", "L", 5), ("5", "GND", "power_in", "L", 7),
                                                         ("3", "VCC", "power_in", "R", 1), ("1", "RX", "output", "R", 3), ("4", "TX", "input", "R", 5), ("2", "LO", "output", "R", 7)])
SYM["LiveDisplay:XIAO_ESP32C3"] = box("XIAO_ESP32C3", "U", 12 * G, 10 * G, [("14", "5V", "power_in", "L", 1), ("12", "3V3", "power_out", "L", 3), ("3", "D2 (GPIO4)", "input", "L", 5), ("4", "D3 (GPIO5)", "output", "L", 7), ("13", "GND", "power_in", "L", 9),
                                                                 ("2", "D1 (GPIO3)", "input", "R", 5), ("11", "D10 (GPIO10)", "output", "R", 7), ("5", "D4 (GPIO6)", "bidirectional", "R", 1), ("6", "D5 (GPIO7)", "output", "R", 3)])
SYM["LiveDisplay:OLED_128x32"] = box("OLED_128x32", "J", 6 * G, 8 * G, [("1", "GND", "power_in", "L", 7), ("2", "VCC", "power_in", "L", 5), ("3", "SCL", "input", "L", 3), ("4", "SDA", "bidirectional", "L", 1)])
SYM["LiveDisplay:CAR_12V"] = box("CAR_12V", "J", 6 * G, 5 * G, [("1", "+12V", "passive", "R", 1), ("2", "GND", "passive", "R", 4)])
SYM["LiveDisplay:TO_SCREEN_P1"] = box("TO_SCREEN_P1", "J", 6 * G, 5 * G, [("1", "+5V", "passive", "L", 1), ("2", "TX, not used", "passive", "L", 2), ("3", "RX, not used", "passive", "L", 3), ("4", "GND", "passive", "L", 4)])
body, pinpos, npwr, wires, dots = [], {}, 0, [], []


CENTRE, CENTRE2 = (-2.2, -0.5), (-2.2, 0.5)     # text centred on the left of a turned symbol


def place(lib, ref, value, x, y, rot=0, fp="", tref=None, tval=None, hide=False):
    x, y = x * G, y * G
    pins = SYM[lib][1]
    for n, (px, py) in pins.items():
        c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]
        pinpos[(ref, n)] = (round((x + px * c - py * s) / G, 3), round((y - px * s - py * c) / G, 3))
    tr, tv = tref or (1, -0.5), tval or (1, 0.5)
    prop = ""
    for k, v, (dx, dy), hid in (("Reference", ref, tr, lib.startswith("power")), ("Value", value, tv, hide or lib == "power:PWR_FLAG"), ("Footprint", fp, (0, 0), True), ("Datasheet", "", (0, 0), True)):
        just = "" if dx == 0 or k == "Reference" and tref == CENTRE or k == "Value" and tval == CENTRE2 else " (justify left)" if dx > 0 else " (justify right)"
        # KiCad turns the text with the symbol; this keeps it level
        prop += f'(property "{k}" {q(v)} (at {x + dx * G} {y + dy * G} {90 if rot in (90, 270) else 0}) (effects (font (size 1.27 1.27)){just}{" hide" if hid else ""}))\n'
    body.append(f'(symbol (lib_id "{lib}") (at {x} {y} {rot}) (unit 1) (in_bom {"no" if lib.startswith("power") else "yes"}) (on_board yes) (dnp no) (uuid {uid()})\n{prop}'
                + "".join(f'(pin "{n}" (uuid {uid()}))\n' for n in pins) + f'(instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')


def wire(*pts):
    pts = [pinpos[p] if isinstance(p[0], str) else p for p in pts]
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], (a, b)
        wires.append((a, b))
def dot(x, y):
    dots.append((x, y)); body.append(f'(junction (at {x*G:.4f} {y*G:.4f}) (diameter 0) (color 0 0 0 0) (uuid {uid()}))')
def label(name, x, y, rot=0): body.append(f'(label {q(name)} (at {x*G:.4f} {y*G:.4f} {rot}) (effects (font (size 1.5 1.5) bold) (justify {"left" if rot == 0 else "right"} bottom)) (uuid {uid()}))')
def nc(p): x, y = pinpos[p]; body.append(f'(no_connect (at {x*G:.4f} {y*G:.4f}) (uuid {uid()}))')
def note(t, x, y, size=1.5): body.append(f'(text {q(t)} (at {x*G:.4f} {y*G:.4f} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {uid()}))')
def gnd(x, y):
    global npwr; npwr += 1
    place("power:GND", f"#PWR0{npwr:02}", "GND", x, y, tval=(0, 1.4))
def flag(x, y):
    global npwr; npwr += 1
    place("power:PWR_FLAG", f"#FLG0{npwr:02}", "PWR_FLAG", x, y)


# ---- power, along the top ----
place("LiveDisplay:OBD2_PLUG", "J1", "cable to OBD-II plug", 10, 21, 0, "obd_unit:OBD_Cable", tref=(0, -6.6), tval=(0, -5.7))
Y = 17
place("Device:Polyfuse", "F1", "0.5 A 60 V", 20, Y, 90, "Fuse:Fuse_1812_4532Metric", (0, -1.7), (0, 1.8))
place("Device:D_Zener", "D1", "SMBJ22A", 24, Y + 3, 270, "Diode_SMD:D_SMB", (1, -0.4), (1, 0.6))
place("Device:D_Schottky", "D2", "SS16", 29, Y, 180, "Diode_SMD:D_SMA", (0, -1.7), (0, 1.8))
place("Device:C_Polarized", "C1", "47uF 50V", 34, Y + 3, 0, "Capacitor_SMD:CP_Elec_6.3x7.7")
place("Device:C", "C2", "100nF 50V", 40, Y + 3, 0, "Capacitor_SMD:C_0805_2012Metric")
place("LiveDisplay:TSR_1-2450", "U1", "TSR 1-2450", 51, Y + 1, 0, "Converter_DCDC:Converter_DCDC_TRACO_TSR-1_THT", (0, -3.6), (0, -2.7))
place("Device:C", "C3", "22uF 16V", 58, Y + 3, 0, "Capacitor_SMD:C_1206_3216Metric")
place("Device:D_Schottky", "D3", "SS14", 65, Y, 180, "Diode_SMD:D_SMA", (0, -1.7), (0, 1.8))
wire(("J1", "16"), (16, pinpos[("J1", "16")][1]), (16, Y), ("F1", "1") if pinpos[("F1", "1")][0] < 20 else ("F1", "2"))
wire((21.5, Y), (27.5, Y)); wire((30.5, Y), ("U1", "1")); wire(("U1", "3"), (63.5, Y)); wire((66.5, Y), (74, Y))
for r, x in (("D1", 24), ("C1", 34), ("C2", 40), ("C3", 58)):
    dot(x, Y); wire((x, Y), (x, Y + 1.5)); wire((x, Y + 4.5), (x, Y + 6)); gnd(x, Y + 6)
wire(("U1", "2"), (pinpos[("U1", "2")][0], Y + 6)); gnd(pinpos[("U1", "2")][0], Y + 6)
label("VPROT", 44, Y); label("+5V", 59, Y); label("5V_MCU", 67, Y)
flag(36, Y); dot(36, Y); flag(73, Y); dot(73, Y)
g4, g5 = pinpos[("J1", "4")], pinpos[("J1", "5")]
wire(("J1", "4"), (15, g4[1]), (15, g5[1]), (15, g5[1] + 2)); wire(("J1", "5"), (15, g5[1])); dot(15, g5[1]); gnd(15, g5[1] + 2)
flag(15, g4[1])
k = pinpos[("J1", "7")]; wire(k, (17, k[1])); label("K_OBD", 14, k[1])

# ---- K-line transceiver, lower left ----
place("LiveDisplay:L9637D", "U2", "L9637D", 34, 40, 0, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", (0, -5.6), (0, -4.7))
pk, li, vs, gd = (pinpos[("U2", n)] for n in "6875")
place("Device:R", "R1", "510R 0.75W", 22, pk[1] - 3, 0, "Resistor_SMD:R_2010_5025Metric")
wire((17, pk[1]), pk); label("K_OBD", 17, pk[1]); dot(22, pk[1]); wire(("R1", "2"), (22, pk[1])); wire(("R1", "1"), (22, pk[1] - 6)); wire((22, pk[1] - 6), (25, pk[1] - 6)); label("VPROT", 22, pk[1] - 6)
wire(vs, (22, vs[1])); label("VPROT", 22, vs[1]); wire(li, (28, li[1]), (28, vs[1])); dot(28, vs[1])
place("Device:C", "C4", "100nF 50V", 26, vs[1] + 2.5, 0, "Capacitor_SMD:C_0805_2012Metric", (-1, -0.5), (-1, 0.5))
wire((26, vs[1]), (26, vs[1] + 1)); dot(26, vs[1]); gnd(26, vs[1] + 4)
wire(gd, (29, gd[1]), (29, vs[1] + 4)); gnd(29, vs[1] + 4)
pv, rx, tx, lo = (pinpos[("U2", n)] for n in "3142")
nc(("U2", "2"))
wire(pv, (46, pv[1])); label("3V3", 44, pv[1]) 
place("Device:C", "C5", "100nF", 40.5, pv[1] - 2.5, 0, "Capacitor_SMD:C_0805_2012Metric", (-1, -0.5), (-1, 0.5))
wire((40.5, pv[1]), (40.5, pv[1] - 1)); dot(40.5, pv[1])
wire((40.5, pv[1] - 4), (40.5, pv[1] - 4.5), (44, pv[1] - 4.5), (44, pv[1] - 3.5)); gnd(44, pv[1] - 3.5)
wire(rx, (46, rx[1])); label("K_RX", 43, rx[1]); wire(tx, (46, tx[1])); label("K_TX", 43, tx[1])
place("Device:R", "R2", "10k", 41, tx[1] + 3, 0, "Resistor_SMD:R_0805_2012Metric")
wire((41, tx[1]), (41, tx[1] + 1.5)); dot(41, tx[1]); wire((41, tx[1] + 4.5), (41, tx[1] + 5.5), (44, tx[1] + 5.5)); label("3V3", 42, tx[1] + 5.5)

# ---- processor, lower right ----
place("LiveDisplay:XIAO_ESP32C3", "U3", "Seeed XIAO ESP32C3", 60, 40, 0, "obd_unit:XIAO_Sockets", (0, -6.6), (0, -5.7))
for n, name in (("14", "5V_MCU"), ("12", "3V3"), ("3", "K_RX"), ("4", "K_TX")):
    x, y = pinpos[("U3", n)]; wire((x - 5, y), (x, y)); label(name, x - 5, y)
x, y = pinpos[("U3", "13")]; wire((x, y), (x - 1, y), (x - 1, y + 2)); gnd(x - 1, y + 2)
# supply voltage divider
x, y = pinpos[("U3", "2")]
place("Device:R", "R3", "100k", 74, y - 3, 0, "Resistor_SMD:R_0805_2012Metric"); place("Device:R", "R4", "10k", 74, y + 3, 0, "Resistor_SMD:R_0805_2012Metric")
place("Device:C", "C6", "100nF", 79, y + 3, 0, "Capacitor_SMD:C_0805_2012Metric")
wire((x, y), (79, y), (79, y + 1.5)); wire((74, y - 1.5), (74, y + 1.5)); dot(74, y); label("VSENSE", 68, y)
wire((74, y - 4.5), (74, y - 6), (77, y - 6)); label("VPROT", 74, y - 6)
for xx in (74, 79): wire((xx, y + 4.5), (xx, y + 6)); gnd(xx, y + 6)
# LED
x, y = pinpos[("U3", "11")]
wire((x, y), (68.5, y), (68.5, y + 1.5)); place("Device:R", "R5", "1k", 68.5, y + 3, 0, "Resistor_SMD:R_0805_2012Metric")
place("Device:LED", "D4", "green", 68.5, y + 6, 90, "LED_SMD:LED_0805_2012Metric", CENTRE, CENTRE2); wire((68.5, y + 7.5), (68.5, y + 8.5)); gnd(68.5, y + 8.5)

# small screen
place("LiveDisplay:OLED_128x32", "J2", "0.91 in OLED, SSD1306", 96, 39, 0, "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical", (0, -5.6), (0, -4.7))
for n, name in (("5", "SDA"), ("6", "SCL")): x, y = pinpos[("U3", n)]; wire((x, y), (x + 4, y)); label(name, x + 1, y)
for n, name in (("4", "SDA"), ("3", "SCL"), ("2", "3V3")): x, y = pinpos[("J2", n)]; wire((x - 4, y), (x, y)); label(name, x - 4, y)
x, y = pinpos[("J2", "1")]; wire((x, y), (x - 1, y), (x - 1, y + 2)); gnd(x - 1, y + 2)

note("SMALL SCREEN", 90, 29); note("Pin order differs between makers:\\nmatch the names, not the positions.", 88, 48, 1.27)
note("POWER: fuse, spike clamp, reverse-polarity diode, 12 V to 5 V", 19, 11); note("K-LINE: 12 V one-wire bus to 3.3 V logic", 17, 29); note("PROCESSOR AND RADIO", 54, 29)
note("D3 stops USB power feeding back into U1.\\nFit the XIAO's own antenna: without it the range is very short.\\nD2 (RX), D3 (TX), D1, D10 are names printed on the XIAO, not the diodes here.", 50, 54.5, 1.27)
note("Only OBD pins 4, 5, 7 and 16 are used. Leave the others unwired.\\nR1 is the tester-side pull-up. R2 keeps the line idle while U3 starts.", 6, 53.5, 1.27)

def finish(title, rev):
    # KiCad only joins wires that end at a junction, so cut them there
    for a, b in wires:
        cut = sorted({a, b} | {d for d in dots if (a[0] == b[0] == d[0] and min(a[1], b[1]) < d[1] < max(a[1], b[1])) or (a[1] == b[1] == d[1] and min(a[0], b[0]) < d[0] < max(a[0], b[0]))})
        for m, n in zip(cut, cut[1:]):
            body.append(f'(wire (pts (xy {m[0]*G:.4f} {m[1]*G:.4f}) (xy {n[0]*G:.4f} {n[1]*G:.4f})) (stroke (width 0) (type default)) (uuid {uid()}))')
    used = [k for k in SYM if any(f'(lib_id "{k}")' in b for b in body)]
    head = f'''(kicad_sch (version 20230121) (generator build_live_display_schematic)
(uuid {ROOT})
(paper "A4")
(title_block (title "{title}") (date "2027-01-01") (rev "{rev}") (company "GT Drones / ECUuntoucher") (comment 1 "Not built or tested in a car yet"))
(lib_symbols
''' + "\n".join(SYM[k][0] for k in used) + "\n)\n"
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, NAME + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
        f.write(head + "\n".join(body) + f'\n(sheet_instances (path "/" (page "1")))\n)\n')


finish("Wireless MS43 live display: OBD unit", 3)
one = open(os.path.join(OUT, "obd_unit.kicad_sch"), encoding="utf-8").read()
for a, b in (("obd_unit:OBD_Cable", "obd_dongle:OBD_Plug"), ("cable to OBD-II plug", "OBD-II plug, on the board"), ("obd_unit", "obd_dongle"), ("OBD unit", "one-piece OBD unit"), ('(rev "3")', '(rev "1")')):
    assert a in one, a; one = one.replace(a, b)
with open(os.path.join(OUT, "obd_dongle.kicad_sch"), "w", encoding="utf-8", newline="\n") as f: f.write(one)

# ================ 12 V input board for the 5 inch screen: the same supply as the OBD unit's ================
NAME, NS = "screen_power", uuid.uuid5(NS, "screen_power")
body, pinpos, npwr, wires, dots, count = [], {}, 0, [], [], 0
ROOT = uid()
Y = 30
place("LiveDisplay:CAR_12V", "J1", "from fuse tap and ground", 11, Y + 1.5, 0, "screen_power:Car_Cable", tref=(0, -4.1), tval=(0, -3.2))
place("Device:Polyfuse", "F1", "0.5 A 60 V", 20, Y, 90, "Fuse:Fuse_1812_4532Metric", (0, -1.7), (0, 1.8))
place("Device:D_Zener", "D1", "SMBJ22A", 24, Y + 3, 270, "Diode_SMD:D_SMB", (1, -0.4), (1, 0.6))
place("Device:D_Schottky", "D2", "SS16", 29, Y, 180, "Diode_SMD:D_SMA", (0, -1.7), (0, 1.8))
place("Device:C_Polarized", "C1", "47uF 50V", 34, Y + 3, 0, "Capacitor_SMD:CP_Elec_6.3x7.7")
place("Device:C", "C2", "100nF 50V", 40, Y + 3, 0, "Capacitor_SMD:C_0805_2012Metric")
place("LiveDisplay:TSR_1-2450", "U1", "TSR 1-2450", 51, Y + 1, 0, "Converter_DCDC:Converter_DCDC_TRACO_TSR-1_THT", (0, -3.6), (0, -2.7))
place("Device:C", "C3", "22uF 16V", 58, Y + 3, 0, "Capacitor_SMD:C_1206_3216Metric")
place("Device:R", "R1", "1k", 64, Y + 3, 0, "Resistor_SMD:R_0805_2012Metric")
place("Device:LED", "D3", "green", 64, Y + 6, 90, "LED_SMD:LED_0805_2012Metric", CENTRE, CENTRE2)
place("LiveDisplay:TO_SCREEN_P1", "J2", "cable to P1 on the screen", 78, Y + 1.5, 0, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", tref=(0, -4.1), tval=(0, -3.2))
top = pinpos[("J1", "1")][1]
wire(("J1", "1"), (16, top), (16, Y), (18.5, Y)); wire((21.5, Y), (27.5, Y)); wire((30.5, Y), ("U1", "1"))
x, y = pinpos[("J2", "1")]; wire(("U1", "3"), (x - 1, Y), (x - 1, y), (x, y))
for r, x in (("D1", 24), ("C1", 34), ("C2", 40), ("C3", 58)):
    dot(x, Y); wire((x, Y), (x, Y + 1.5)); wire((x, Y + 4.5), (x, Y + 6)); gnd(x, Y + 6)
dot(64, Y); wire((64, Y), (64, Y + 1.5)); wire((64, Y + 7.5), (64, Y + 8.5)); gnd(64, Y + 8.5)
wire(("U1", "2"), (pinpos[("U1", "2")][0], Y + 6)); gnd(pinpos[("U1", "2")][0], Y + 6)
label("VPROT", 44, Y); label("+5V", 60, Y); flag(36, Y); dot(36, Y)
x, y = pinpos[("J1", "2")]; wire((x, y), (x + 1, y), (x + 1, y + 2)); gnd(x + 1, y + 2); flag(x + 1, y)
x, y = pinpos[("J2", "4")]; wire((x, y), (x - 1, y), (x - 1, y + 2)); gnd(x - 1, y + 2)
nc(("J2", "2")); nc(("J2", "3"))
note("12 V IN: fuse, spike clamp, reverse-polarity diode", 19, 23); note("5 V OUT", 62, 23)
note("J2 is in the order of the screen's P1 socket: 5V, TX, RX, GND. Check with a meter before plugging in.\\nThe screen draws about 0.3 A at 5 V; U1 can give 1 A. Unplug J2 while the screen is on USB.", 19, 44, 1.27)
finish("Wireless MS43 live display: 12 V input for the 5 inch screen", 1)
