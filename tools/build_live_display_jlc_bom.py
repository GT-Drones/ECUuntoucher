#!/usr/bin/env python3
"""Write JLCPCB-ready parts lists for the two boards ordered separately on its Economic assembly service.

Only the parts the board house fits are listed. Reads the plain BOMs in docs/live_display/order.
"Basic" parts carry no loading fee; "Extended" ones cost US$3.07 per part type per order (January 2027).
"""
import csv, os
ORDER = os.path.join(os.path.dirname(__file__), "..", "docs", "live_display", "order")
JLC = {  # text at the start of the plain BOM line: (what to order, LCSC number)
    "47 uF 50 V electrolytic": ("47uF 50V electrolytic 6.3x7.7mm, Lelon VEJ470M1HTR-0607", "C134775"),
    "100 nF 50 V": ("100nF 50V X7R 0805", "C49678"),
    "22 uF 16 V": ("22uF 25V X5R 1206", "C12891"),
    "SMBJ22A": ("SMBJ22A one-way TVS", "C113993"),
    "SS16": ("SS210 100V 2A Schottky SMA (replaces SS16)", "C14996"),
    "SS14": ("SS14 Schottky SMA", "C2480"),
    "green LED": ("Green LED 0805", "C2297"),
    "Littelfuse 1812L050/60MR": ("1812L050/60MR resettable fuse", "C87383"),
    "510 ohm": ("510R 5% 0.75W 2010", "C2980182"),
    "10 k": ("10k 1% 0805", "C17414"),
    "100 k": ("100k 1% 0805", "C149504"),
    "1 k": ("1k 1% 0805", "C17513"),
    "ST L9637D": ("L9637D013TR SO-8", "C153038"),
}
for name in ("obd_dongle", "screen_power"):
    fitted = [r for r in csv.DictReader(open(os.path.join(ORDER, name + "_bom.csv"))) if r["Fitted by"] != "you"]
    placed = {r["Designator"] for r in csv.DictReader(open(os.path.join(ORDER, name + "_placement.csv")))}
    assert {d for r in fitted for d in r["Designator"].split(",")} == placed, name
    with open(os.path.join(ORDER, name + "_jlcpcb_bom.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
        for r in fitted:
            (part, number), = [v for k, v in JLC.items() if r["Comment"].startswith(k)]
            w.writerow([part, r["Designator"], r["Footprint"], number])
