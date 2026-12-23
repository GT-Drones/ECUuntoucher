# M5.2 / M5.2.1 (M44) — memory type and K-line flash applicability

Why the writer keeps M5.2/M5.2.1 on the bench even though the DS2 flash
procedure is decoded (see `DS2_FLASH_PROTOCOL.txt` in this folder): whether a
given unit can be flashed over the wire at all depends on the **memory chip**.

## The DS2 flash path exists
`FLASH053.PRG` / `FLASH_L.PRG` (ECU string "DME 5.2 M62 und MS41.x M52") decode
to a DS2 flash job at DME address `0x12`, with **no seed/key**:

| step | cmd | telegram |
|------|-----|----------|
| erase | `0x06` | `12 09 06 <addr4> 02` |
| write | `0x07` | `12 09 07 <addr…>` (after a K-line param set) |
| read  | `0x0D` | `12 04 0D` — note `0x0D`, unlike MS43's `0x0A` |

Third-party tuning tools list the same capability — e.g. an MPPS coverage table
shows **BMW Series 3 1.9L, Bosch M5.2, K-line: Read yes, Write yes** (checksum
support varies by tool). So "M5.2 has no OBD/DS2 flash path" (an earlier note in
the driver) was wrong; the diagnostic path is real.

## But only for in-system FLASH units
The DS2 write job programs an **in-system flash** device. Early Motronic units
instead carry the program/calibration in an **EPROM**:

- A **UV-erasable EPROM** has a quartz **window** on top (usually under the
  label) that must see UV light to erase. These are socketed and swapped/burned
  on a bench programmer.
- **A windowless chip is NOT automatically OTP.** No window only rules out a
  UV-EPROM. A windowless device can be either:
  - **flash / EEPROM** — electrically reprogrammable, in-system (over K-line) or
    on the bench; **or**
  - an **OTP** (one-time-programmable) EPROM — readable but not erasable, so the
    only way to change it is to replace the chip.
  The two look identical from the outside. **Only the real part number under the
  sticker settles it** (e.g. `28F200` / `29F200` / `N28F…` = flash; `27C256` /
  `27C512` with no window = OTP). M5.2.1 (M44) units very commonly use an onboard
  **flash**, which is exactly why tuning tools can K-line read/write them.

Bosch frequently relabels the Intel silicon with its own **house numbers**, so
the markings don't name the real part. On the M44 board examined (owner photo):
the large QFP marked `B 58 244 0003` (© 1986 1991) is the **microcontroller**;
the **calibration/program memory is a separate PLCC** carrying the BMW software
sticker (e.g. `V804187 / E03667`). That PLCC is the chip to identify for
tuning — lift the sticker and read the silicon part number to learn flash vs
OTP. A windowless package alone does **not** decide it (see above). A small
SO-8 near the main filter cap is most likely the serial EEPROM holding
adaptation / immobiliser data (the target of the pogo clip), not the tune.
(House-number→Intel hints relayed from a ferrarichat thread; the window/erase
facts are from BMW's own EPROM/EEPROM training material.)

## Confirmed for the M44 DME (0 261 203 667 / BMW 1 438 877)
BMW's own TSB "Programming FLASH Control Modules" (July 1996, models **M44,
M52, M62**) settles the memory question for this unit: these modules "no longer
contain a removable EPROM but rather a **soldered-in EEPROM** which can be
reprogrammed/updated **13 times** using the MODIC." BMW MODIC P11.0 lists DME
**flash programming** for "M5.2 318/Z3 (M44)". So:

- The M44 DME is **soldered-in flash/EEPROM**, NOT a removable or OTP EPROM. The
  earlier "no window → chip swap" worry does **not** apply to this unit — it's
  reflashable in place, over the K-line (BMW did it with MODIC; tuning tools do
  it over K-line). The windowless package was consistent with flash all along.
- `0 261 203 667` is the **EU** M44 DME. Its US twin is `…668`. Community note:
  a **667 file only flashes to a 667 DME** (668 maps/locations differ) — so any
  patch/calibration is version-locked to the exact variant, the same rule the
  patch engine enforces. Reflash budget is nominally ~13 cycles (BMW's figure).
- Variant work / maps: see the community repo `ba114/M5.2.1` (the same source
  the page's M5.2 XDF definitions came from).

## Practical rule for this project
1. Identify the memory chip. **No window = OTP** → bench **chip swap** only; the
   decoded DS2 write cannot help.
2. **Flash-equipped** M5.2.1 units → the decoded DS2/K-line path applies. It is
   still kept **inert** in the writer: our telegram field-encoding is **not
   bench-verified**, exactly as for MS43.
3. The tool now corrects the M5.2 checksums (`findings/11_M52_checksums.md`).
   They match four stock reads, but no corrected file has been flashed yet.

Sources: `FLASH053.PRG` decode (this folder); BMW ST406 "Coding & Programming"
training (EPROM window / UV-erase); third-party tuning-tool coverage tables
(M5.2 K-line read/write); owner-relayed chip photos (house-number → Intel part).
Treat the third-party and relayed items as leads to confirm on your own unit,
not as verified-by-us facts.
