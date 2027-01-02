# M5.2 / M5.2.1 (M44) — memory type and K-line flash applicability

> **Superseded for writing:** the write procedure is now decoded from the DME's boot ROM and the page can write the
> calibration. It does need a login (the MS43's) and a 14 V supply that also feeds the programming pin. See [`findings/26`](../26_M52_flash.md).
> The text below is kept as the history of how the memory type was settled.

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

> **Correction (from the DME's own code, below):** `06` is a memory **read**, and `12 09 06 <addr4> 02` is
> "read 2 bytes", not an erase. Erase and write both sit behind `07`. `0D` returns stored
> records, not the flash contents.

## Reading over the K-line: what the DME's code does
Seen on a real DME: a 0261203667 / BMW 1438877 answers `12 04 00` and `12 05 0B 03` at 9600 8E1.
With the MS43 driver selected by mistake, it also answered 123-byte `06` reads and refused address `0x090000`.

The rest is decoded from the reads in `dumps/`, not yet tried on a DME. Addresses are ECU addresses.
The handlers below `0x4000` are readable only in the USA read; the EU read has the same command table at `0x4598`
with the same handler addresses for `06`, `0D`, `0A` and `90`, so the code is very likely the same.

- **Dispatch:** `0x31B6` looks the command up in the table at `0x4598`, handlers from `0x45B4`. `06` goes to `0x343B`,
  in normal mode and in programming mode.
- **Memory read:** `12 09 06 00 <sel> <hi> <lo> <n> <xor>`, reply `12 <n+4> A0 <data> <xor>`. The handler only copies
  bytes to the reply buffer and sets and restores the bank registers. It has no login and no engine check.
  It caps a request at 252 bytes, but the reply length is one byte, so 251 is the most that fits.
- **Speed:** no baud-switch command (`91`) in the table, and the send routine sets 9600 (`0x8067`) for each reply (`0x30E2`).
- **`sel`** (decoded at `0x25A2`): `0` = ECU `0x0000-0xFFFF` with bank 3 at `0xC000`, so file `0x4000-0xFFFF`.
  `1` = banks 0, 1, 2, so file `0x10000-0x1BFFF`; higher is refused with `B0`. `2` = an 8 KB paged area, not identified.
- **Not readable this way:** below `0x4000` the DME shows RAM, registers and processor ROM. File `0x1C000-0x1FFFF` is
  refused; it is all `FF` in the full EU read.
- **Refusals:** `A2`, `B0` (bad parameter), `B1`, `FF` (unknown command).

**General values, `0B 03`, EU program (54 data bytes):** built at `0xEA2C` from the pointer table at `0x7AE4`.

| byte | RAM | value |
|--:|---|---|
| 18 | `6C` | engine speed x40 |
| 19 | `68` | throttle x0.39 % |
| 21 | `71` | load x0.05 ms |
| 22 | `6F` | intake air x0.75 - 48 °C |
| 23 | `73` | coolant x0.75 - 48 °C |
| 28 | `74` | battery x0.0943 V |

The US program (`0261203668`) has the same table at `0x7740`: the same 54 bytes in the same order, and the same addresses for these six.

A real reply had `93` in byte 28, which is 13.86 V, and about -41 °C for both temperatures (bench, no sensors).
The voltage has not been compared with a meter.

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
