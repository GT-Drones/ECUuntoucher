# BMW DME Toolbox (web page)

> **At a glance:** ✅ inspect · compare · map edit + save · MS41/MS42/MS43/M5.2/BMS43/BMS46/M1.x/M3.x/MS40 checksums — working &nbsp;·&nbsp; 🟡 binary patches (engine done; EWS/checksum payloads ship as blank templates), OBD flash read (backup), EEPROM programmer & K-line — experimental &nbsp;·&nbsp; ❌ OBD flash writing — ships inert. Full matrix below.

A single-page tool for inspecting, comparing and editing BMW DME dumps: Siemens MS41 / MS42 / MS43 (and the MS43X community firmware), S54 MSS54 / MSS54HP / CSL, Bosch Motronic M5.2 (M44 4-cyl), and a range of older Motronic DMEs; MS45 (PowerPC) is carried as a flash driver. It reads and edits files entirely in your browser; nothing is uploaded anywhere. Two sections can write to hardware — a multi-ECU flash writer (MS43/MS45 over OBD) and a bench pogo-pin EEPROM programmer — and both ship inert: the flash writer until its procedure is bench-verified (no *secret* key and no RAM kernel for this generation — MS43 does use a weak, public unlock handshake to flash; see below), the EEPROM programmer until you connect a bench programmer running the companion firmware.

**Live page:** https://gt-drones.github.io/ECUuntoucher/ (served from the repo root; if you keep the files inside an `ecu-page/` subfolder it is https://gt-drones.github.io/ECUuntoucher/ecu-page/ instead).

> ⚠️ **Use at your own risk** — see the [disclaimer](DISCLAIMER.md) (no warranty; the author and GT Drones accept no liability for damage). Your files never leave your device — see the [privacy statement](PRIVACY.md).

## What the tool can do

Legend: ✅ done & verified · 🟡 partial / unverified · ❌ not available (or intentionally out)

| Capability | | Notes |
|---|:--:|---|
| Inspect — detect family, software ID, size | ✅ | MS4x, S54, M5.2, M1.x, M3.x and older DMEs |
| Compare / diff two dumps (hash + byte diff) | ✅ | |
| Map viewer — edit calibration tables | ✅ | "Find best match" ranks the built-in definitions |
| Save edited file (original never changed) | ✅ | checksums auto-fixed where supported (below) |
| Checksum correction | 🟡 | ✅ MS41, MS42, MS43, M5.2, S54, BMS43, BMS46, M1.x, M3.x, MS40 & MSS50 · ❌ all other families |
| Binary patches (checkbox) | 🟡 | engine done & tested (version-lock, original-byte guard, auto program/boot checksum fix); EWS/checksum patches ship as blank, version-locked templates you populate |
| OBD flash **write** | ❌ | ships **inert**. MS43 field-encoding **resolved & simulator-proven** (pending a spare-DME bench test, see note 4 and [`BENCH_TEST_MS43.md`](BENCH_TEST_MS43.md)); MS45/M5.2 decoded, pending bench verify |
| OBD flash **read** (backup) | 🟡 | DS2/KWP memory-read; reads twice and hash-compares; experimental, unverified on a car |
| Bench EEPROM programmer | 🟡 | browser side done; you supply the programmer hardware |
| K-line diagnostics | 🟡 | ✅ ident / battery · 🟡 live values & faults (experimental) |
| Secret seed/key or login needed to flash? | ❌ none | no cryptographic challenge-response on any family. MS43 does use a weak, *public* unlock handshake to flash (not a secret key); see note 4 and the security table |

## Per-ECU support

| ECU | Detect | Map defs | Checksums | Edit + save | OBD flash |
|---|:--:|:--:|:--:|:--:|:--:|
| **MS42** `0110C6` | ✅ | ✅ ²² | ✅ | ✅ | ❌ bench |
| **MS43** `430069` | ✅ | ✅ ²² | ✅ ³ | ✅ | ❌ inert, bench-ready ⁴ |
| MS43X001 firmware | ✅ | ✅ ¹ | ✅ ¹ | ✅ | ❌ inert, bench-ready ⁴ |
| MS41 | ✅ | ✅ ¹³ | ✅ ¹⁴ | ✅ | ❌ bench |
| S54 (MSS54 / HP / CSL) | ✅ | ✅ | ✅ ⁵ | ✅ | ❌ bench ⁵ |
| MSS52 (E39 M5, Z8) | ✅ | 🟡 `0201`, `1301`, `1601` | ✅ | ✅ | ❌ bench |
| MSS50 (E36 M3 3.2 Euro) | ✅ ²¹ | 🟡 ²¹ | ✅ ²¹ | ✅ | ❌ bench |
| M5.2 (M44) | ✅ | ✅ ⁶ | ✅ ¹² | ✅ | ❌ inert ¹¹ |
| MS45 (PowerPC) | ✅ ⁷ | ✅ ⁷ | ✅ ⁷ | ✅ | ❌ inert ⁴ |
| M1.7 | ✅ | ✅ ⁸ | ✅ ¹⁷ | ✅ | ❌ chip |
| M43 BMS46 (E46) | ✅ | ✅ ¹⁵ | ✅ ¹⁶ | ✅ | ❌ bench |
| M43 BMS43 (E36) | ✅ | ✅ ⁹ | ✅ ⁹ | ✅ | ❌ bench |
| M1.1 / M1.3 / V12 (M20, M30, M40, M70) | ✅ | 🟡 ¹⁸ | ✅ ¹⁸ | ✅ | ❌ chip |
| M3.1 / M3.3 / M3.3.1 (M50, M60, E36 M3) | ✅ | 🟡 ¹⁸ | ✅ ¹⁸ | ✅ | ❌ chip |
| MS40 (M50TU 2.0) | ✅ | 🟡 ¹⁹ | ✅ ¹⁸ | ✅ | ❌ bench |
| Early Motronic chips, 4-16 KB (`059`, `061`, `071` S14, `073`, `081`) | ✅ | 🟡 ²⁰ | none needed ²⁰ | ✅ | ❌ chip |
| E34 M5 3.6 S38 `350` | ✅ | 🟡 ²⁰ | ❌ ²⁰ | 🟡 ² | ❌ chip |
| Other old DMEs (`027`, 745i) | 🟡 | 🟡 ¹⁰ | ❌ | 🟡 ² | ❌ chip |

**Notes**
1. Checked entry by entry on the 5 release bins: every axis table matches the ECU's own length bytes, and maps shared with stock `430069` read the same values. Two mistakes in the published definition are corrected. All three CRC16 match on all 5 bins. An edited file has not been run on an ECU. (`findings/13`)
2. **Edit + save works, but no checksum is computed** — the page saves the file and warns; fix the checksum with another tool before flashing.
3. Three CRC16 (boot `0x2D2D` / program `0x3030` / calibration `0x3936`) pinned and verified on 13 stock reads; ranges read from the file. The two 32-bit `_mon` additions (`0x6FDAE`, `0x72FFC`) are **preserved, not recomputed** — they only change if you edit monitoring parameters. (`findings/10`)
4. **MS43:** the DS2 flash **field-encoding is now resolved** (`findings/19`) — one `0x07` routine (erase `07 0F`, prepare `07 06`, write `07 02`; read `06 00`), 24-bit big-endian **flash** addresses, with the file↔flash map corrected (program at file `0x10000` = flash `0x90000`; cal 1:1). Cross-checked against two independent public flashers (nfsx/ms42-wiki and a decompile of the MS4x Flasher) and proved to round-trip against a simulated ECU (`findings/19_.../sim_ms43_flash.py`). **Correction:** flashing MS43 *does* need a security-access unlock (seed `90 "BMW" nonce` → key; erase returns `0xA2` without it) — the earlier "no seed/key" held for *reading* only; the algorithm is weak and public, not a secret key. No RAM kernel. The writer **stays disabled** until a spare-DME bench run clears it ([`BENCH_TEST_MS43.md`](BENCH_TEST_MS43.md)). MS45 (KWP2000 from `ms450ds0.prg`) remains decoded, not yet resolved to this level.
5. Calibration and program CRC16 for both processors, matching 84 stock calibration files and 13 full reads. The boot sums are checked but never rewritten. The CVN compensator is left out on purpose: an edited file reports its own CVN, and the page shows it. A corrected file has not yet been run on an ECU. (`findings/20_MSS5x.md`) Full erase/program would need an MSS54 programming SGBD, not yet available.
6. One definition each for hardware 40 and 34 (EU) and 23 (USA), with every map in the ECU's own map directory and live axes. 185 (EU) and 156 (USA) items are named, including the fuel and ignition maps; the other 49 maps in each are raw values under "Unidentified maps". About a third of the names are marked "Likely, not certain" in their description. No edited map has been run on an ECU. (`findings/11_M52_maps.md`)
7. PowerPC (MPC5xx) DME: calibration is a 116 KB partial, or the `0x40000` window of a 1 MB full read. Detected by software family (ten known), and the **two calibration checksums** are verified and corrected — CRC-32/MPEG-2 at `0x100` and the 64-bit MO3 code sum — confirmed on 34 real reads. The RSA signature (`0x174`) and the program/boot checksums are **not** recomputed (the signature needs BMW's private key; the program CRC needs the separate MPC image), so a corrected file only suits flash paths that don't verify the signature, such as the open MS45 flasher. Map definitions cover four software families: `4570LO00S` (82 items), `4570LN00S` (80), `4560BO00S` (82) and `4560BN00S` (71), with ignition, VANOS, torque, fuel, idle, limiters, knock and cooling. Every axis matches the point count stored in 84 real reads. The titles are ours. An earlier version of the `4570LO00S` one called two cruise control limits the "vehicle-speed limiter"; the real one is `0x1944`. No edited map has been run on an ECU. (`findings/17`, `findings/21`)
8. One definition for each of 21 software versions (hardware 175, 520, 522, 950, 990, 276, 277, 281, 282, 357, 590, 660), with every map in the ECU's own map directory except one or two entries on the `175` and `660`. 140-205 items each are named, including the fuel and ignition maps; the other 6-13 are raw values under "Unidentified maps". The names come from reading how the ECU's program uses each map, and are not confirmed on an engine. Many maps have no confirmed unit and show raw values. (`findings/14_M17.md`)
9. Program `BE00` (BMW 1429760 and 1429695), 128 KB files: 185 maps, 140 of them named, plus 7 constants. Boot, program and calibration CRC16 match three reads from two different ECUs. Other BMS43 programs have no definition. A corrected file has not yet been run on an ECU. (`findings/16_BMS43.md`)
10. Definitions load but byte order/scaling are untested (no real dumps); 72 tables with non-linear scaling are shown unsupported on purpose.
11. **M44 is not bench-only hardware.** BMW's "Programming FLASH Control Modules" TSB (M44/M52/M62) confirms a **soldered-in flash/EEPROM** reprogrammable over the **K-line** (BMW's MODIC did it; nominal ~13 reflash cycles). A DS2 flash procedure is decoded (`findings/03`, from the **M62/M52** `FLASH053`: erase `0x06` / write `0x07` / read `0x0D`, no seed/key), but the **M44-specific** job is unverified, so the writer stays **inert**. **Version-locked:** a `0261203667` (EU) image flashes only a 667 DME — the `…668` (US) differs and cross-flashing bricks it. (`findings/03_flash_DS2/M5_2_memory_and_kline_notes.md`)
12. Calibration, second data block and program CRC16, decoded from the ECU's own check routine and matching all four clean M5.2 reads (two programs, three calibrations). A corrected file has not yet been run on an ECU. (`findings/11`)
13. Software `0641` (MS41.0), `0941`, `0942`, `0960` (MS41.1) and `0912` (MS41.2, US M3), 825-857 items each, for 24 KB and 256 KB files. Every table's axes match real files; constants were checked as a group, not one by one. The ~270 US-only OBD items are not included. Software `0643`, `0659` (MS41.0) and `0985` (MS41.1) also have definitions, but no real file of them was available, so look at the "Definition fit" line on yours. (`findings/12_MS41_maps.md`, `findings/21_more_definitions.md`)
14. Boot, program and all calibration section CRC16, matching real reads (two programs, five calibrations). Works on 256 KB full reads and 24 KB calibration reads. A corrected file has not yet been run on an ECU. (`findings/12`)
15. Programs `F000` (1430940, 250 items), `EF00` (1430186, 250) and `D100` (1430633, 209), for 256 KB and 32 KB files. Every map header matches real files. `D100` was worked out here from one 32 KB read. Names and scalings come from public sources and are not all confirmed. (`findings/15_BMS46.md`)
16. Calibration, program and boot CRC16, matching real reads (ten calibrations, two programs, one boot code). A 32 KB file has only the calibration one. Byte-swapped reads are detected and can be saved in the right order. A corrected file has not yet been run on an ECU. (`findings/15`)
17. One byte sum over the 32 KB EPROM (64 KB on the `0261203660`), matching reads of 21 M1.7 and 8 M1.3 software versions. A corrected file has not yet been run on an ECU. (`findings/14_M17.md`)
18. Byte sums matched on real reads of every listed part number. 51 definitions come from the ECUs' own map lists; 12-75 items each are named, including the main fuel and ignition maps, and the others are listed as raw values. The V12 ignition maps are raw. A corrected file has not yet been run on an ECU. (`findings/18_older_DMEs.md`)
19. Calibrations `904401` and `904804`: all 143 maps from the ECU's own lists plus 5 rev limit values. 50 items are named by comparison with the MS41, including the injection time map, both ignition maps and knock control; the rev limit was traced in the program. The other 98 are raw values. No edited map has been run on an ECU. (`findings/18_older_DMEs.md`)
20. Six definitions for the early chips, from the ECU's own map list, with 16-46 named items each. These chips hold no checksum: the program was searched for one and has none. The S38 `350` has a definition with 36 named items, but its checksum is neither checked nor corrected, because only one read of it is known. (`findings/18_older_DMEs.md`)
21. Checked on one real MSS50 read, version 4.16: all six checksums, and the maps in both definitions. Works on 32 KB calibration files and 512 KB full reads. On another version (3.18, 4.13), the page corrects checksums only if at least one of the two calibration checksums already fits. The new definition has 20 maps and 4 constants, and the older one many unnamed maps. No edited file has been run on an ECU. (`findings/20_MSS5x.md`)
22. The ms4x-net definitions: MS42 `0110C6` v1.3 (2,308 items) and MS43 v1.16 for `430037`, `430055`, `430056`, `430064`, `430066` and `430069` (3,406-3,745 items each). Every axis matches the point count stored in real reads of `0110C6`, `430037`, `430055`, `430056` and `430069`; no real read of `430064` or `430066` was available. Two axis addresses in the `430037` one are corrected. Other MS42 software, such as `0110AD`, has other addresses and no definition. (`findings/21_more_definitions.md`)

Only `0110C6` (MS42) and `430069` (MS43) are the versions whose checksums and layout are tested; other versions load with a warning. Depth for every line is in `findings/`.

## Which DME is in which car

| ECU | Cars | Years (approx.) |
|---|---|---|
| MS41 | E36 6-cyl: 325i / 328i (M50 / M52) | 1993-1995 |
| **MS42** | E36 6-cyl later cars, **E46 328i (M52TUB25 / M52TUB28)** | 1996-2000 |
| **MS43** | E46 325i/330i, E39 525i/530i, E53 X5, Z3/Z4 (M54) | 2000-2006 |
| S54 (MSS54 / MSS54HP / CSL) | E46 M3, Z3 M, Z4 M, CSL | 2000-2008 |
| MSS50 | E36 M3 3.2 Euro (S50B32) | 1995-1999 |
| M5.2 (Bosch Motronic) | E36 318is/ti, Z3 1.9 (M44 4-cyl) | 1996-2000 |

(These are the families this tool carries map definitions for. MS45 (late M54 / early N52, PowerPC) has calibration detection, checksums and map definitions for four software families; the fuller community table sets are not bundled (no licence). Adjacent ECUs like MSV70 and the GS-series transmission units are not covered.)

Of this project's three cars: the **E46 328i runs MS42**, the **6-cyl E36 (M52) runs MS41** (MS43 only starts with the later M54 engine, which this car predates), and the **4-cyl E36** runs one of three separate, older DMEs depending on the engine and year — none of them Siemens MS4x:

| 4-cyl engine | Years | DME | Manufacturer |
|---|---|---|---|
| M42 (1.8L DOHC) | 1990-1995 | DME 175/990/282 ("red label" style) | Bosch Motronic M1.7/M1.7.2 |
| M43 (1.8L/1.9L SOHC) | 1995-2001 | BMS43 (E36) / BMS46 (E46) | Motorola 68k ECUs, 128 KB and 256 KB. The first E36 M43 cars have Bosch M1.7 |
| M44 (1.9L DOHC) | 1996-2000 | 0261203667 (EU) / 0261203668 (US) | Bosch Motronic M5.2 |

M42 is covered by the M1.7 definitions, plus the older supplied ones (`BMW_175_318i_soft378`, `BMW_990_318i_soft070`, `BMWdme282Chip626`). Some of the M1.7 numbers are M40 and early M43 cars. M43 and M44 are in the per-ECU table above. The **M44** DME (`0261203667`, BMW `1438877`) carries a **soldered-in flash/EEPROM**, reprogrammable over the K-line — not a removable or OTP EPROM (BMW TSB, M44/M52/M62); its calibration is **667-locked** (a 667 file flashes only a 667 DME). Details in `findings/03_flash_DS2/M5_2_memory_and_kline_notes.md`.

**The page never writes to an ECU on its own.** It reads and edits files on your computer. Two sections — the multi-ECU flash writer and the pogo-pin EEPROM programmer below — can write, but both ship inert. Over the cable, MS43 and MS45 (cal-only) are the OBD write targets; MS42/MS41/M5.2 are prepared here and flashed on the bench.

### Which ECUs can flash over OBD, and which are bench-only

OBD writing is **locked on every ECU** until the MS43 bench test passes, so for now everything is flashed on the bench or with other software. Grouped by how each one is set up in this toolbox:

**OBD (K-line)**
- **MS43** — full flash. First in line and the one being readied for the bench test (note 4).
- **MS45** — calibration only. Program and boot need the bench (PowerPC BDM).

**Bench for now, OBD possible later**
- **MS42** — the most likely next one after MS43 (DS2, same `0x07` routine family, 1:1 addressing; nfsx flashes it over DS2). Not enabled here; prepared and flashed on the bench.
- **M5.2 (M44)** — BMW's own TSB says the M44 DME is a soldered-in flash reprogrammable over the K-line (note 11), but the M44-specific procedure isn't confirmed, so it stays bench + inert.

**Bench only in the toolbox**
- **MS41** — boot mode.
- **S54 (MSS54 / MSS54HP / CSL)** — no MSS54 programming SGBD available, and the CVN compensator isn't ported.
- **MSS50 / MSS52** — no OBD path worked out.
- **BMS43 / BMS46 / MS40** — no OBD path worked out.

**Chip programming (EPROM)**
- **M1.1 / M1.3 / M1.7 / M3.1 / M3.3 / M3.3.1** — remove the chip and program or swap it.

"Bench only" here means what *this toolbox* supports. Other tools may be able to flash some of these over OBD.

## Files

- `index.html` - the page.
- `xdf/` - 151 built-in map definitions (gzip) and `index.json`. The eight MS41 files, the MS42 file and the seven MS43 files are modified from the ms4x-net projects and are GPL-3.0 (`xdf/LICENSE-GPL-3.0.txt`), not MIT. The BMS43 and BMS46 files use names and scalings from two MIT projects (`xdf/LICENSE-BMS46.txt`). Keep this folder beside `index.html`.
- `dumps/` - built-in sample reads and `index.json`, loadable from the inspector's **Sample dumps** picker: the 16-file MS42 `0110C6` stock reference set (E36/Z3/E38/E39/E46, M52TUB20/24/25/28) and four Bosch M5.2 (M44) reads. Keep this folder beside `index.html`. It also holds one deliberately corrupted M5.2 read, kept for reference and not listed as loadable.
- `tools/build_m52_xdf.py` - builds the three M5.2 definitions in `xdf/` from the reads in `dumps/`. Not part of the page.
- `tools/build_ms41_xdf.py`, `tools/ms41_layouts.json` - build the eight MS41 definitions from the ms4x-net one. Not part of the page.
- `tools/build_ms4x_xdf.py` - builds the MS42 and stock MS43 definitions from the ms4x-net ones. Not part of the page.
- `tools/build_mss52_xdf.py` - builds the MSS52 `1601` definition from kmalinich/MSS52-XDF (MIT; its licence text is inside the file). Not part of the page.
- `tools/build_mss52_0201_xdf.py`, `tools/mss52_0201_maps.json` - build the MSS52 `0201` definition. Not part of the page.
- `tools/build_ms45_xdf.py`, `tools/ms45_maps.json` - build the four MS45 definitions. Not part of the page.
- `tools/build_m17_xdf.py` - builds the 21 M1.7 definitions from EPROM reads you supply, with the map names in `tools/m17_slots.py`. Not part of the page.
- `tools/build_motronic_xdf.py` - the same for the 51 M1.1, M1.3, V12, S38 and M3.x definitions.
- `tools/build_m10_xdf.py`, `tools/build_ms40_xdf.py` - the same for the early 4-16 KB chips and the MS40.
- `tools/build_bms46_xdf.py`, `tools/bms46_maps.json`, `tools/bms43_maps.json` - build the BMS43 and BMS46 definitions. Not part of the page.
- `findings/` - the BMW DME reverse-engineering package behind the security and flash notes: `best2dis.py` (the BEST/2 disassembler), the seed/key and flash-job disassemblies, the job catalogues, `FINDINGS.md`, `05_MS45/` (the full MS45.0 PowerPC write-up), `08_MS42_MS43_flash_authoritative.md` (the DS2 flash procedures from the `MDSxx` programming SGBDs), `09_S54_flash/` (the MSS54 DS2 memory primitives), and `10_MS43_checksums.md` (the empirically pinned MS43 CRC16 start values and the `_mon` addition-checksum analysis, with verification scripts in `10_MS43_checksums_scripts/`), and `11_M52_checksums.md` (the M5.2 checksums, with `verify_m52.py`), `11_M52_maps.md` (the M5.2 map directory and axis format), `12_MS41_maps.md` (how the MS41 map addresses were found and checked), `13_MS43X001_definition.md` (the MS43X001 definition check and checksum start value), `14_M17.md` (the M1.7 checksum and maps, with `verify_m17.py`), and `15_BMS46.md` (the BMS46 checksums and maps, with `verify_bms46.py`), `16_BMS43.md` (the same for BMS43), and `18_older_DMEs.md` (M1.1 to M3.3.1 and MS40, with `verify_older.py`), and `19_MS43_flash_fieldencoding.md` (the resolved MS43 DS2 flash field-encoding and file↔flash map, with `sim_ms43_flash.py`, which proves it round-trips against a simulated ECU). Reference material, not used by the page.
- [`BENCH_TEST_MS43.md`](BENCH_TEST_MS43.md) - the step-by-step spare-DME bench-test procedure that must pass before the MS43 OBD writer is enabled (ident → verified full backup → cal-only write → full write).
- `docs/` - build docs for the pogo-pin hardware: `ui/` (annotated UI walkthrough), `jig/` (SOIC-8 pin map), `wiring/` (programmer wiring + on-ECU usage), `models/` (3D-printable jig and clamshell STLs + parametric sources).
- `firmware/eeprom_programmer/eeprom_programmer.ino` - companion MCU firmware (Arduino / RP2040) for the pogo-pin EEPROM programmer. Flash it to a Pico/Arduino; the page talks to it over Web Serial. Only needed if you use the EEPROM programmer.
- `ecutool.py` / `ecutool_gui.py` - command-line and desktop versions. They share the page's checksum and binary-patch engine — same version-lock and original-byte safety checks — but have no map viewer.
- `patches/ms43_patches.json` - the binary-patch definitions (version-locked templates; see the Binary patches section).

## How to use it

The page is organised into tabs down the left sidebar (Inspect, Compare, Maps, K-line, Flash, Patches, EEPROM, Notes). The ECU-type selector, the pre-write checklist and the log/status console stay visible on every tab. Pick your ECU at the top of the sidebar and only the tabs relevant to it are shown — K-line, Flash, Patches and EEPROM hide for ECUs they don't apply to — and the Flash tab's driver follows your selection.

### Visual guide

Annotated screenshots of the main tabs (all five in one file: [`docs/ui/BMW_ECU_Toolbox_UI_guide.pdf`](docs/ui/BMW_ECU_Toolbox_UI_guide.pdf)). The badges on each image match the numbered steps underneath it.

**Inspect** — load a dump and verify its checksums (shown with a real MS43 read; the output confirms all three CRC16 OK):

![Inspect tab](docs/ui/inspect_guide.png)

**Maps** — pick or auto-match a definition and edit calibration tables; Save recomputes all MS43 CRC16:

![Maps tab](docs/ui/maps_guide.png)

**Flash** — the OBD writer, which ships inert: *Write to ECU* stays disabled until the procedure is bench-verified:

![Flash tab](docs/ui/flash_guide.png)

**EEPROM** — the bench pogo-pin programmer: connect, back up, then write and verify:

![EEPROM tab](docs/ui/eeprom_guide.png)

**K-line** — live diagnostics over a DS2 cable:

![K-line tab](docs/ui/kline_guide.png)

1. **Inspect a file.** Choose a `.bin` dump and press Inspect, or pick a built-in **Sample dump** and press Load & inspect. The page shows size, Siemens ident string, ECU family and calibration software ID, and whether that version has been checked. Bosch M5.2 (M44) reads are recognised by their DAMOS tag and Bosch number.
2. **Compare.** Hash and diff two dumps to see exactly which bytes differ.
3. **Hex viewer.** Jump to the ident string or the boot checksum table.
4. **Checksums (MS41, MS42, MS43, M5.2, BMS43, BMS46, M1.x, M3.x, MS40, S54, MSS50).** Verify boot / calibration / program CRC16. M5.2 works on 128 KB reads and 16 KB calibration reads (which have no program checksum in them). "Fix all checksums" corrects them, asks before touching the program or boot checksum, and shows the pre-write checklist. For MS43 the two 32-bit `_mon` additions are preserved, not recomputed (see per-ECU note 3).
5. **Map viewer.** **Find best match** ranks the built-in definitions (a clear winner scores 97%+); or pick one under **Built-in** and Load, or load your own `.xdf`. Edit values in the grid, then **Save edited file** → a new `_edited.bin`; your original is never changed.
6. **Before any save** the page runs its safety checks, shows warnings and the pre-write checklist, and asks you to confirm.
7. **Patches (MS4x).** On the **Patches** tab, load a patchset JSON (or the built-in MS43 template) and your bin, tick the patches that apply, and **Apply** — the page checks the version and the expected-original bytes, edits the image, fixes the program/boot checksums, and offers the patched `.bin`. The shipped EWS/checksum patches are **blank templates you populate first**.
8. **K-line (Chrome/Edge only).** Connect a K-line cable over Web Serial to read ident, battery voltage, and (experimental) live values and fault memory. Clearing faults asks you to confirm first.
9. **Notes and log.** Notes are saved in your browser per ECU type; the log can be copied.

## Details & caveats

Condensed from the per-ECU table above; full write-ups in `findings/`.

- **MS43 checksums** — three CRC16 pinned and verified on 13 stock `430069` reads (`findings/10`). The `_mon` additions sum a scattered, pointer-referenced set that can't be reconstructed from static images, so they're preserved and you're warned if an edit touches `_mon` data. The program section is byte-identical across all 13 reads, so its addition never changes under cal tuning.
- **MS42** — cal + boot verified on 16 files; the program checksum rests on one reference and the page warns about it.
- **S54** — 14 `hwNNNN` definitions, big-endian, verified byte-for-byte on 11 full dumps (partials map into full images). `hw1301`/`hw1401` have no published dump, and `hw1301` is for the MSS52 (E39 M5), not the S54. MSS52 software `1601` has its own definition, also without a real file to check it on. MSS52 software `0201` has 199 items placed on a real full read (`findings/21`). Separate master and slave chip files, also byte-swapped, can be joined and split again in the inspector. Checksums are in `findings/20_MSS5x.md`. ~97 items per def are unsupported 32-bit layouts. Two E30-swap donor definitions are included but untested.
- **MS41 checksums** — boot, program and 16-17 calibration CRC16, verified on real files (`findings/12`); not yet run on an ECU.
- **M5.2 checksums** — verified on four clean reads (`findings/11`); not yet run on an ECU.
- **BMS43 (E36 M43)** — checksums and one definition checked on three reads from two different ECUs (`findings/16_BMS43.md`). Maps were named by comparison with BMS46 and by following the program; uncertain names say so. Ignition has a cool-air and a hot-air map that the ECU blends, so change both. Nothing edited has been run on an ECU.
- **BMS46 (M43)** — checksums and definitions checked on 23 reads (`findings/15_BMS46.md`). The calibration that other definitions call the "hard limiter" does not cut fuel; the real one is "Rev limiter". Nothing edited has been run on an ECU, and flashing is not in the toolbox.
- **M5.2 (M44)** — definitions for hw 40, 34 (EU) and 23 (USA), including the fuel and ignition maps with live axes. Every map in the calibration's own directory is listed; the ones nobody has identified are raw values under "Unidentified maps". About 30 names and their scalings come from `ba114/M5.2`; the rest were worked out from the ECU's program, and the weaker ones say "Likely, not certain". Each definition matches its own reads 100% and the other versions 0% (`findings/11_M52_maps.md`). No edited map has been run on an ECU. A RomRaider live-data logger def exists but isn't wired in yet.
- **M1.7** — 21 definitions and the checksum, checked on reads of every version (`findings/14_M17.md`). Addresses differ between software versions, so the page picks by software number and warns on a mismatch. The ECU holds several fuel and ignition sets; the page says whether a file uses the ones marked "(default)". Nothing edited has been run on an ECU.
- **M1.1, M1.3, V12, M3.1, M3.3, M3.3.1** — the page picks the definition by software number. Names were carried over from the older definitions and not confirmed on an engine.
- **MS40 and early Motronic chips** — the page picks the definition by calibration number, or by the number in the last two bytes of the chip. Load, temperature and voltage axes of the MS40 are raw (`findings/18_older_DMEs.md`).
- **Older definitions as supplied** — no real dumps, so scaling is as-written; the `027` and 745i chips hold no checksum; some groups are unnamed ("Group N").
- **Flash / diagnostics** — OBD **read (backup)** is available but **experimental**: the Flash tab reads the full image (or cal region) over the ECU's memory-read primitive (DS2 `12 09 06 …` for MS4x, KWP `0x23` for MS45), does it **twice and hash-compares**, and only offers the file if both passes match. Reading is non-destructive, but the memory-read's address mapping is unverified on a car — confirm against a bench read before trusting a backup for a restore. OBD **write** is inert: for MS43 the DS2 field-encoding and flash/file map are now resolved and simulator-proven (`findings/19`), pending a spare-DME bench test ([`BENCH_TEST_MS43.md`](BENCH_TEST_MS43.md)); MS45/M5.2 remain decoded, pending bench verify. Fault memory and the full live-values table are **experimental and untested on a car**. Live values beyond battery voltage only decode on ECUs with the battery byte at position 20. ISN/VIN are shown as raw bytes only. For a turnkey OBD flash, use MS4x Flasher.

## The Python tool (`ecutool.py`, `ecutool_gui.py`)

The command-line tool and the desktop window share one code path with the page's checks. Neither writes to an ECU over its diagnostic port; the new `eeprom` command writes an external EEPROM chip through the companion bench programmer (backup + `--yes` + verify), matching the page's EEPROM programmer. Both carry the full ECU list (MS43, MS42, MS41, MS40, S54, M5.2, M1.x, M3.x).

```
python ecutool.py inspect FILE.bin                 detect MS40/MS41/MS42/MS43/M5.2/BMS43/BMS46/M1.x/M3.x, software ID, verify checksums
python ecutool.py checksum FILE.bin --out FIXED.bin   fix the MS40/MS41/MS42/MS43/M5.2/BMS43/BMS46/M1.x/M3.x calibration checksum (never overwrites the input)
python ecutool.py checksum FILE.bin --out FIXED.bin --fix-all --yes   also boot and program CRC16 (read the warning first; MS43 _mon additions are preserved, not recomputed)
python ecutool.py swap FILE.bin --out SWAPPED.bin   swap every byte pair (for byte-swapped BMS46 reads)
python ecutool.py diff a.bin b.bin
python ecutool.py dump MS42 --chip <flashrom chip> --out car1      three reads, hash-compared
python ecutool.py ident --port COM3
python ecutool.py live  --port COM3 [--all]
python ecutool.py faults --port COM3 [--prg MS420DS0.prg] [--english]   experimental; --prg adds the fault text
python ecutool.py fault-text --prg MS420DS0.prg 1 2 7 [--english]      look up fault location numbers offline
python ecutool.py faults-clear --port COM3 --yes     asks for --yes first
python ecutool.py readmem --port COM3 --addr 0x48000 --len 64   experimental, read-only
python ecutool.py patch-list FILE.bin --patches patches/ms43_patches.json          list patches and whether they apply to this bin
python ecutool.py patch-apply FILE.bin --patches patches/ms43_patches.json --select ews_bypass,cs_bypass --out patched.bin   apply, fix program/boot checksums, verify
python ecutool.py virginize                        (bootmode-only) explains EWS-clear requirements; does not write
python ecutool.py eeprom read  --port COM3 --chip 95160 --out eeprom_backup.bin   bench EEPROM read
python ecutool.py eeprom write --port COM3 --chip 95160 --in new.bin --yes        bench EEPROM write (see warning)
python ecutool.py hw-lookup --hwnr HWNR.DA2 1430844 7511570    DME hardware number -> BMW family, from your own file
```

Fault text comes from your own BMW `.prg` file at run time. It needs `decoderPrg.py` from the BimmerDaten project (GPL-3.0) placed next to `ecutool.py`; no BMW data is bundled. `--english` runs the text through a small word-by-word German->English glossary (about 170 terms); it is a rough gloss, not a translation. `hw-lookup` reads your own BMW `HWNR.DA2` the same way. Needs `pip install pyserial` for the K-line commands and `flashrom` for dumping. The window (`ecutool_gui.py`, needs Tk) has buttons for inspect, live values, faults and **Patch File…** (the checkbox binary-patcher, same engine as the CLI and the page), and must sit in the same folder as `ecutool.py`.

Verified: `inspect` and `checksum` match the page. MS42 tested on 16 stock files; MS43 CRC16 verified on 13 stock `430069` reads, with a round-trip edit/fix test confirming only the edited byte and the CRC bytes change and the `_mon` additions are left intact. `fault-text` and `hw-lookup` were tested against user-provided `MS420DS0.prg` and `HWNR.DA2` files. Not tested on a car: `live --all`, `faults`, `faults-clear` and `readmem`. The binary **patch engine** (`patch-list` / `patch-apply`, the web Patches tab, and the desktop **Patch File…** dialog) was tested on a synthetic MS43 image: version-lock, template refusal, unverified refusal, expected-original mismatch abort, atomic apply, program/boot CRC16 recompute (verified OK on read-back) and calibration bypass. All three front-ends produce byte-identical results; the desktop dialog was exercised under a real Tk display. The rest of the desktop window is syntax-checked only.

## Attempt to capture a real flash/diagnostic trace

An EDIABAS IfhTrace capture was attempted against a real E46 328i MS42 DME (`MS420DS0.PRG`) through Tool32/BestView. The connection never reached the ECU: `SETECUCOMM` returned `IFH_0018` (interface initialization error), most likely a COM port mismatch or the DME not being powered. The session then switched to EDIABAS Simulation mode, which only reads the job table out of the `.prg` file locally and never touches hardware.

That non-hardware run still confirmed the full 187-job list in `MS420DS0.PRG` matches what was extracted from the file's bytecode: `FS_LESEN`, `FS_LOESCHEN`, `SEED_KEY`, `SPEICHER_LIN_LESEN`, the `STATUS_*` live-value jobs and `STEUERN_*` actuator jobs. **No flash read or write job exists in that diagnostic list** — the flash jobs live in the separate WinKFP *programming* SGBDs (`MDSxx` naming: `10MDS42.prg`, `11MDS43.prg`, `ms450ds0.prg`), decoded in `findings/08`. It also confirmed the ECU identity string: `"MS 42.0 fuer M52 mit EWS 3"`, revision 1.32, dated 2001-01-15.

BMW/IFS WinKFP flash-interpreter `.ipo` scripts (for other ECU families) are deliberately excluded: they are BMW's proprietary flash-programming bytecode, and this project does not decode or build on them. Nothing from them appears here.

## Multi-ECU flash writer (experimental)

The "Flash writer" section is a **driver registry** (`FLASH_DRIVERS` in the page source), one entry per DME family, because these ECUs do not share a flashing method. Each entry declares a `transport` and the orchestrator dispatches on it:

- **MS43** (`transport: "ds2-obd"`) — writes a 512 KB MS43/MS430069 image over K-line (**DS2**, address `0x12`), through the application (not boot mode). **No RAM kernel.** The DS2 flash field-encoding is now **resolved** (`findings/19`), cross-checked against two independent public flashers (nfsx/ms42-wiki and a decompile of the MS4x Flasher): one `0x07` routine — erase `07 0F <addr3> 00`, prepare `07 06 <addr3> 00`, write `07 02 <addr3> <n> …`, read `06 00 <addr3> <n>` — with 24-bit big-endian **flash** addresses, and the file↔flash map corrected (program at file `0x10000` = flash `0x90000`; cal 1:1). **Correction to the earlier note:** flashing *does* require a security-access unlock (seed `90 "BMW" nonce` → key; erase returns `0xA2` without it), so `security` is **not** `null` — but the key is a weak, fully public transform, not a secret BMW key. The encoding round-trips against a simulated ECU; `procedure.verified` stays `false` until a spare-DME bench run ([`BENCH_TEST_MS43.md`](BENCH_TEST_MS43.md)), so "Write to ECU" stays disabled.
- **MS45** (`transport: "kwp-obd"`) — late M54 / early N52, a **PowerPC** (MPC5xx) DME flashed over **KWP2000** (not DS2). Added **cal-scoped**: its calibration region (`0x040000–0x060000`) is confirmed (`findings/07`), telegrams authoritative from `ms450ds0.prg` — erase `82 FF F1 11 01`, set-address `89 FF F1 31 02 …`, write `89 FF F1 34 …`. `writeModes` is **cal only**. `procedure.verified` stays `false` pending a read-back verify + bench test. It is the closest any driver is to armable.
- **MS42 / MS41 / M5.2 (M44)** (`transport: "bench"`) — kept bench **by choice**, not for lack of a path. MS42/MS41 DS2 flash is decoded (`10MDS42.prg`). For **M5.2 (M44)** the memory question is now settled: BMW's own *"Programming FLASH Control Modules"* TSB (models M44/M52/M62) confirms these DMEs carry a **soldered-in flash/EEPROM** — **not** a removable or OTP EPROM — reprogrammable in place over the **K-line** (BMW's MODIC did it; nominal ~13 reflash cycles). A DS2 flash procedure is decoded in `findings/03` (from `FLASH053`: erase `0x06` / write `0x07` / read `0x0D`, no seed/key), but that SGBD names the **M62/M52**, so the **M44-specific** job still needs confirming (community ref: `ba114/M5.2.1`). It is **version-locked**: a `0 261 203 667` (EU) image only flashes a 667 DME — the `…668` (US) maps/locations differ and cross-flashing bricks it. Kept bench + **inert** here anyway (the tool has the M44 telegrams are unverified). Note: *other / older* Motronic units can still be a true removable EPROM or OTP (chip-swap) — identify the memory per unit; "no window" alone does not mean OTP. Selecting one of these swaps "Write to ECU" for **Prepare image**: a size/ident check, a blank-region sanity pass and a checksum report, after which you flash the prepared `.bin` on the bench. See `findings/03_flash_DS2/M5_2_memory_and_kline_notes.md`.

Enforced regardless of the driver:
- Per-driver region guards that refuse to write the bootloader (`0x00000-0x03FFF`) or the EWS/ISN area (`0x04000-0x07FFF`) under any setting, even a "full" write.
- A mandatory full backup read, downloaded and hashed, before anything is erased.
- The pre-write checklist and an explicit confirm dialog naming the exact address ranges before any write.
- Byte-for-byte verification of every written range before the ECU is reset; on a mismatch it stops and tells you not to power-cycle.
- An abort button that stops at the next safe point.

The scaffolding uses standard, publicly documented KWP2000 (ISO 14230) service IDs — `0x10` session, `0x27` security access, `0x34`/`0x36`/`0x37` download/transfer/exit, `0x31` routine control, `0x23` read memory, `0x11` reset — not something extracted from any BMW file. There is **no** uploadable kernel and no `0x27` key for this generation.

## Binary patches (checkbox patching)

The **Patches** tab (and `ecutool.py patch-list` / `patch-apply`) applies named byte-patches to a bin so you don't hand-edit hex: tick a patch, apply, and the tool edits the image, corrects the **program and boot** checksums, and writes out a new file. Patches live in a small JSON *patchset* (`patches/ms43_patches.json`); each entry carries a name, the firmware version it applies to, and one or more edits with an **expected original** and a **new** value.

How the safety rules map to the spec:
- **Version lock + original-byte guard** — a patch is applied only if the bin's ident/calibration matches *and* every expected-original matches the file. Any mismatch aborts before a single byte is written, so a patch can't be applied to the wrong build.
- **Program + boot checksums are always recomputed** after patching (reusing the verified MS43 CRC16 engine); they are never bypassed, because a wrong program/boot CRC means the engine won't start.
- **Only the calibration checks are bypassed**, and only by an explicit "Checksum Bypass" patch that disables them in-image — the tool never silently recomputes a cal checksum.
- **Program and calibration edits of one patch are atomic** — all of a patch's edits are verified first, then written together, so you can't leave one section patched and the other not (which would throw a permanent checksum error).
- **The original read is your backup** — `patch-apply` never overwrites the input and prints its hash; keep it.
- **`_mon` guard** — a patch that touches the program `_mon` region is flagged, because the 32-bit `_mon` addition can't be recomputed here; you must acknowledge it.
- **Virginize / clear EWS data is kept separate** and is **bootmode-only** — it rewrites the bootloader/EEPROM area, can't be done over normal flashing, and the tool deliberately does not perform it.

The two shipped patches — **Immobilizer (EWS) Bypass** (program-side) and **Checksum Bypass** (calibration-side) — ship as **version-locked templates with blank payloads and `verified:false`**. The engine refuses to apply a template or an unverified patch: fill the offsets/bytes you've derived and bench-tested on your *own* dump into the patchset JSON, set `verified:true`, and it will then apply them (an explicit override is required for unverified bytes). This is the same stance as the rest of the toolbox — it never fabricates offsets or checksum bytes — and it keeps an EWS-delete to a car you own rather than shipping a turnkey immobiliser defeat. Writing a patched image to the ECU still goes through the Flash tab, which stays **inert**.

**Reading a backup (read-only).** Separate from writing, the Flash tab has a **Read ECU → backup** button that pulls the full image (or just the calibration region) over the ECU's memory-read primitive — DS2 `12 09 06 00 AH AM AL LEN` for the MS4x families, KWP `0x23` for MS45. Connect the cable in the K-line tab first. Reading cannot harm the ECU, so this is enabled whenever a cable is connected, but it is **experimental**: the read is done **twice and hash-compared**, and the file is only offered when both passes match. The memory-read's address→offset mapping is unverified on a car, so confirm a backup against a bench read before relying on it for a restore.

### Security access by ECU (what actually gates flashing)

A BEST/2 disassembly of each DME's diagnostic SGBD (using EDIABAS's own opcode definitions, validated by clean German result strings decoding out of the bytecode) settled that none of them gate flashing behind a real seed/key challenge:

| ECU | Cars | Security jobs in SGBD | Real seed/key crypto? |
|-----|------|-----------------------|-----------------------|
| MS41 | E36 M50/M52 | none | No |
| MS42 | E36/E46 M52TU | `SEED_KEY` (transport only) | No |
| MS43 | E46/E39/X5/Z4 M54 | `SEED_KEY` (= adaptation status) | No |
| S54 (MSS54) | E46 M3, Z3M, Z4M, CSL | `LOGIN_REQUEST`, `LOGIN_OKAY`, `STAT_LOGIN`, `SEED_KEY` | No* |
| M5.2 | E36 318 / Z3 1.9 M44 | none | No |

\*S54's `SEED_KEY` / `ABGLEICH_LOGIN_REQUEST` (identical code) do contain `mult`/`xor`/`subb` arithmetic, but it runs on the **PC clock** (`time S5`), never on a value received from the ECU, and the result is *sent* to the DME as a random adaptation value (`Z_ZAHL` = Zufallszahl). No seed is received, so it is a random-init ("Abgleich"), not a challenge-response. `LOGIN_REQUEST` is a bare fixed `12 04 FF`.

The Siemens trap: MS43's `SEED_KEY` *looks* like security access (the name, plus a `Schutzmechanismus` comment), but it sends one fixed telegram (`12 04 6d`) and returns an engine "Startwert-Initialisierung" status as `Z_ZAHL`. `Startwert` is "start value," not a crypto seed. A scan of all 644 jobs/results in the MS43 SGBD found only sensor-value scaling, no challenge-response transform anywhere. So **none of the five carries a cryptographic challenge-response.** They are not, however, handshake-free: the open-source MS4x flashers (nfsx and a decompile of the MS4x Flasher) send a **weak, public unlock** before erase — seed `90 "BMW" <nonce>` → `key[i] = f[(nonce+i)%f[1]] + f[18+i] + f[41+i]`, computed by an open formula, not a secret key (the ECU often replies "already unlocked"). So MS43's `security` carries that public transform (`findings/19`), while MS42/MS41/S54/M5.2 still set `security: null` in their (bench) drivers.

### Where the "keys" actually live

Three different things get called a "key" here, and only the first was ever in scope for flashing:

- **Diagnostic flash (what this project models)** — DS2 (MS41/42/43, MSS54, M5.2) or KWP2000 (MS45 and later) program-flash over OBD. **No secret key:** no cryptographic challenge-response on any family. MS43 does gate erase/write behind a *weak, public* unlock handshake (seed→key by an open formula, `findings/19`); it protects nothing but must be sent. Verified across the DS2/KWP2000 generation by full SGBD decode and by the open-source flashers, which call the SGBD's flash jobs through EdiabasLib.
- **Flasher activation** — a tool like the MS4X/MS45 flasher gates *itself* behind a computer-specific activation key file. That is software licensing for the PC tool; it has nothing to do with the ECU.
- **ISN / EWS seed keys** — the immobiliser pairing lives in the DME's **bootloader area** (`0x0000–0x3FFF`, which this project never writes). It can only be read or overwritten in **bootmode** (C167 BSL, by grounding the boot pin on the bench), a separate operation this project deliberately does not do.

So the boot/EWS write-protection in the flash writer isn't just caution — it is the exact line between open diagnostic flashing and the bootmode/ISN territory the project stays out of.

## Pogo-pin EEPROM programmer (experimental, bench)

A separate "Pogo-pin EEPROM programmer" section reads and writes the DME's **external serial EEPROM** — a 95-series SPI or 24-series I2C chip — over Web Serial, through a companion MCU firmware (`firmware/eeprom_programmer/eeprom_programmer.ino`, for a Pico/Arduino). The browser side is complete; it does nothing until that programmer is connected.

**What this chip is — and is not.** On MS41/MS42/MS43 the fuel and ignition maps live in the C167's internal flash, not here. The external EEPROM holds EWS/ISN pairing, adaptation values, and on some modules mileage. So this tool is for EEPROM-level work — reading a backup, replacing a dead chip, aligning an engine-swap donor to the car you own — **not** for flashing a tune. It is a plain chip reader/writer: it never interprets, edits or "corrects" the identity bytes for you, and there is deliberately no EWS-delete or mileage feature.

**Flow and guards.** Read & back up first (the `.bin` is downloaded and SHA-256 hashed — that's your only undo), then optionally load a `.bin` and Write & verify. Writing needs a size match against the selected chip profile and an explicit arm checkbox confirming you hold a verified backup, then reads every byte back and compares. Chip profiles cover M95040/080/160/320 (the 95040's 9-bit-address quirk handled) and 24C02/04.

### Building the pogo-pin jig

| Doc | What it covers |
|---|---|
| [`docs/jig/eeprom_jig_pinmap.png`](docs/jig/eeprom_jig_pinmap.png) | SOIC-8 pinouts (SPI + I²C), pin→signal→programmer wiring, jig geometry |
| [`docs/wiring/eeprom_wiring.png`](docs/wiring/eeprom_wiring.png) | full schematic, board choice, connectors and cable gauge |
| [`docs/wiring/eeprom_usage.png`](docs/wiring/eeprom_usage.png) | how to use the jig/clamshell on the ECU (below) |
| [`docs/wiring/clamshell_usage.png`](docs/wiring/clamshell_usage.png) | step-by-step: applying the clamshell to the ECU (corner key, pin 1, clamp, read) |
| [`docs/models/clamshell_ikea.png`](docs/models/clamshell_ikea.png) | IKEA-style exploded assembly sheet (parts list + build steps) |
| [`docs/models/steps/`](docs/models/steps/) | Per-step assembly cards — `_w` (with captions) and `_nw` (wordless) sets |
| [`docs/models/clamshell_solid.png`](docs/models/clamshell_solid.png) | Solid-body assembly sheet — colour-coded parts, shaded 3D |
| [`docs/models/steps_solid/`](docs/models/steps_solid/) | Solid-body per-step cards — `_w` (captioned) and `_nw` (wordless) sets |
| [`docs/models/cards/`](docs/models/cards/) | Labelled part cards (base, lid, one-piece, P50) — dimensions, features, print settings |
| [`docs/models/clip_soic8_150mil_incircuit.stl`](docs/models/clip_soic8_150mil_incircuit.stl) | **In-circuit** SOIC-8 probe clip — narrow (150-mil) package; reads the chip without desoldering |
| [`docs/models/clip_soic8_208mil_incircuit.stl`](docs/models/clip_soic8_208mil_incircuit.stl) | **In-circuit** SOIC-8 probe clip — wide (208-mil) package |
| [`docs/models/clip_incircuit_card.png`](docs/models/clip_incircuit_card.png) | Cross-section + print notes for the in-circuit clip |
| `docs/models/*.stl` | 3D-printable holders and clamshell (below) |

**Using it on the ECU**

![How to use the jig/clamshell on the ECU](docs/wiring/eeprom_usage.png)

**Board, wiring & cable.** Use a **Raspberry Pi Pico (RP2040)** — native 3.3 V, so no level-shifting, and the firmware's default pins are its hardware SPI0/I²C0. Wire 8 chip pins + 3V3 + GND with **28–30 AWG** stranded, kept **≤ 15–20 cm**; join the jig to the board with a 2×5 IDC header or a JST-XH. Full schematic in [`docs/wiring/eeprom_wiring.png`](docs/wiring/eeprom_wiring.png).

![EEPROM programmer wiring](docs/wiring/eeprom_wiring.png)

**3D-printable jig models (`docs/models/`).** Parametric probe holders dimensioned to the probes — edit the variables at the top of each `gen_*.py` and re-run (needs `trimesh` + `manifold3d`).

| Model | For | Pitch |
|---|---|:--:|
| `probe_holder_P50_SOIC8_1.27mm.stl` | **SOIC-8 EEPROM legs** (P50-J1/B1 probes); chip-locating pocket | 1.27 mm |
| `probe_holder_2x4_2.54mm.stl`, `probe_holder_1x8_2.54mm.stl` | P100-E2 probes on 0.1″ pads (ISP/breakout) | 2.54 mm |
| `clamshell_base_P50_SOIC8.stl` + `clamshell_lid_P50_SOIC8.stl` | hands-free clamp, two-piece (2 mm hinge pin) | 1.27 mm |
| `clamshell_onepiece_P50_SOIC8.stl` | same clamp as a one-piece **living hinge** — prints flat, fold over | 1.27 mm |

The clamshell lid presses the board onto the pins; the **probes' own springs** give the contact force. A **45° corner key** (chamfered on both halves, CPU-and-socket style) makes the lid close only one way and fixes chip orientation — pin 1 sits at the cut corner. The base has a **built-in strain relief** — thread the ribbon through the side slot and cinch a zip-tie through the two holes.

All the printable parts carry the **GT logo etched on top** (a tag tab on the holders, the lid/base face on the clamshell). The mark is raised (embossed) 0.6 mm on the print-up face of each part; regenerate it with the scripts in `docs/models/branding/`.

The individual part STLs are in `docs/models/`; all six merged onto one ready-to-slice build plate (177 × 88 mm) are in `docs/models/print_plate/GT_jig_kit_plate.stl` (delete any you don't need in the slicer — the one-piece clamshell is an alternative to the base + lid pair).

> ⚠️ **Pitch reality:** the **P100-E2** (1.5 mm head, 2.54 mm min interval) is for 0.1″ targets, **not** direct SOIC-8 legs — use the finer **P50** for those. Print the 1.27 mm parts in resin (or post-drill the bores), **measure your chip's lead-row spacing** and set it in `gen_p50_soic8.py` first, and print the living hinge in PETG/PP. Dimensioned drawing: [`docs/models/probe_holder_drawing.png`](docs/models/probe_holder_drawing.png).

**The EWS/ISN caution applies here too.** Writing this EEPROM is the same mechanism used both to legitimately restore a chip to the ECU it came from and to swap an ECU's identity onto a car it doesn't belong to. Only ever write an ISN/EWS value back to the exact ECU and car you read it from.

**Firmware / protocol.** The firmware implements a small binary frame protocol (`0x02, cmd, len16, payload, sum8`) with four commands — PING, CONFIG, READ, WRITE — documented in the sketch header, with SPI (mode 0) and I2C back-ends, page-aware writes and WIP/ack polling. It is not pre-compiled; build it in the Arduino IDE for your board. Match the chip's logic level (a 3.3 V board such as a Pico for a 3.3 V EEPROM), and for in-circuit pogo reads keep the ECU otherwise unpowered or the main CPU held in reset so the two bus masters don't fight.

## Bootloader (BSL) recovery mode — for a bricked / unresponsive DME

This is a hardware recovery path, separate from everything else in this project: it bypasses the DME's own firmware entirely and talks to the SAK-C167CR-LM microcontroller's built-in Bootstrap Loader (BSL), which ships in the chip's silicon from Infineon and is not BMW-specific code. Use it only when the DME won't respond over normal K-line at all (corrupted flash), not as a routine way to read or write.

**Entry procedure (documented, not independently verified):**
1. With power off, ground pin 24 of the 29F400BB flash chip, or pin 104 / P0L.4 on the SAK-C167CR-LM processor.
2. Apply +12V switched ignition power, wait roughly 3-6 seconds, then remove the ground jumper.
3. The C167 enters BSL mode and listens on K-line (UART) for an auto-baud sync byte, then accepts a small primary loader into internal RAM.

**What's verified and what isn't:**
- The general mechanism (grounding a pin to force a boot-mode selection, then an auto-baud UART handshake) is how the whole Infineon C16x/C166 family's BSL works, and that part is public vendor documentation, not reverse-engineered BMW code.
- The exact pin, timing and loader format for *this* board are unverified and are not in `ecutool.py`. An automatic BSL handshake is intentionally left out until it can be verified against a real capture — guessing at the loader bytes or checksum on a one-time-programmable recovery path can turn a bricked ECU into a permanently dead one.
- A logged BSL exchange from real hardware would allow verified `bsl-read`/`bsl-write` support to be added in place of guessed bytes.

**About the EWS/ISN area specifically:** BSL mode reads and writes the flash chip directly, with none of the application firmware's checks — including the EWS/ISN area the rest of this toolchain treats as off-limits. A raw write there is the same mechanism used to legitimately restore a backed-up dump to the ECU it came from, and also to swap a DME's identity for a car it doesn't belong to. Only ever write an ISN/EWS region back to the exact ECU and car you read it from. A mismatched value does not unlock anything — it desyncs the immobilizer and the car won't start until it's reprogrammed to match.

## Privacy & disclaimer

- **[PRIVACY.md](PRIVACY.md)** — the tool runs entirely in your browser; dumps, definitions and backups never leave your device, and there are no accounts, analytics, cookies or trackers.
- **[DISCLAIMER.md](DISCLAIMER.md)** — provided "AS IS" with no warranty. The author and GT Drones are **not responsible for any damage** (bricked ECUs, EWS/immobiliser desync, hardware or data loss, vehicle damage, or legal/emissions compliance). You use this project at your own risk and only on hardware you own or are authorised to work on.
- **Acceptance required.** The web page shows an accept screen on first use — two checkboxes (disclaimer + privacy) must be ticked and accepted before the tool can be used, and it reappears every time the page is opened. The command-line tool prints the terms and asks you to accept once on first run (stored in `~/.bmw_dme_toolbox_accepted`; set `ECUTOOL_ACCEPT_TERMS=1` to pre-accept for scripts); the desktop window shows the same two-checkbox dialog once.

## Safety notes

- Keep an untouched backup. Read twice and compare hashes.
- Practise on a spare DME of the same hardware number.
- Use a stable 12 V supply and do not let the laptop sleep during a write.
- Do not change the bootloader area or the ISN. Both are one-time programmable and a change can desync the immobilizer (EWS).
- A 512 KB file read over OBD must only be written back with OBD software.
- Trust the "Definition fit" line over a definition's file name.
