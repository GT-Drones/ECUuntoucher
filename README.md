# BMW DME Toolbox (web page)

A single-page tool for inspecting, comparing and editing BMW DME dumps: Siemens MS41 / MS42 / MS43 (and the MS43X community firmware), S54 MSS54 / MSS54HP / CSL, Bosch Motronic M5.2 (M44 4-cyl), and a range of older Motronic DMEs; MS45 (PowerPC) is carried as a flash driver. It reads and edits files entirely in your browser; nothing is uploaded anywhere. Two sections can write to hardware — a multi-ECU flash writer (MS43/MS45 over OBD) and a bench pogo-pin EEPROM programmer — and both ship inert: the flash writer until its procedure is bench-verified (no seed/key and no RAM kernel are needed for this generation — see below), the EEPROM programmer until you connect a bench programmer running the companion firmware (see the flash-writer and EEPROM-programmer sections below).

**Live page:** https://gt-drones.github.io/ECUuntoucher/ (served from the repo root; if you keep the files inside an `ecu-page/` subfolder it is https://gt-drones.github.io/ECUuntoucher/ecu-page/ instead).

## Status at a glance

What is settled versus what is still open. Detail for each line is further down and in `findings/`.

| Squared up | Still open / intentionally not done |
|---|---|
| **Seed/key, all families** — MS41/42/43/S54/M5.2/MS45 proven to use no crypto challenge-response (every driver `security: null`) | **MS43 `_mon` additions** (`0x6FDAE`, `0x72FFC`) — scattered pointer-referenced sum, not derivable from static bins, so preserved not recomputed; only matters if you edit monitoring params |
| **MS42 `0110C6`** — detection, all three checksums, map definition, edit + save (16 stock files) | **MS43 / MS45 OBD flash writers** — decoded but still inert, pending bench verification on a spare DME before arming |
| **MS43 `430069`** — detection, all three CRC16 verified on 13 stock bins, edit + save unblocked, round-trip tested | **S54 flashing + checksum** — full erase/program needs an MSS54 programming SGBD; CVN compensator intentionally not ported (save warns, corrects nothing) |
| **MS43X001** community firmware — boot checksum + calibration offset verified on 5 release bins | **M5.2 (M44)** — ~30 fuel/ignition/idle tables use the cumulative `bosch_subtract` axis encoding, not yet pinned; no M5.2 checksum |
| **Flash procedures decoded** — MS41/42/43 DS2 and MS45 KWP2000 from the `MDSxx` programming SGBDs, plus S54 DS2 memory primitives | **M1.7** — auto-generated XDF (174 maps), unverified |
| **S54 definitions** — 14 `hwNNNN`, big-endian decoding, verified against 11 matching full dumps | **M43** (BMS43/46) — no usable public XDF source; genuine gap. **Older DMEs** (M1.x/M3.x/MSS50) — byte order/scaling as-written, untested |

## Which DME is in which car

| ECU | Cars | Years (approx.) |
|---|---|---|
| MS41 | E36 6-cyl: 325i / 328i (M50 / M52) | 1993-1995 |
| **MS42** | E36 6-cyl later cars, **E46 328i (M52TUB25 / M52TUB28)** | 1996-2000 |
| **MS43** | E46 325i/330i, E39 525i/530i, E53 X5, Z3/Z4 (M54) | 2000-2006 |
| S54 (MSS54 / MSS54HP / CSL) | E46 M3, Z3 M, Z4 M, CSL | 2000-2008 |
| M5.2 (Bosch Motronic) | E36 318is/ti, Z3 1.9 (M44 4-cyl) | 1996-2000 |

(These are the families this tool carries map definitions for. MS45 (late M54 / early N52, PowerPC) is now carried as a cal-scoped flash driver, though it ships no map definitions yet. Adjacent ECUs like MSV70 and the GS-series transmission units are not covered.)

Of this project's three cars: the **E46 328i runs MS42**, the **6-cyl E36 (M52) runs MS41** (MS43 only starts with the later M54 engine, which this car predates), and the **4-cyl E36** runs one of three separate, older DMEs depending on the engine and year — none of them Siemens MS4x:

| 4-cyl engine | Years | DME | Manufacturer |
|---|---|---|---|
| M42 (1.8L DOHC) | 1990-1995 | DME 175/990/282 ("red label" style) | Bosch Motronic M1.7/M1.7.2 |
| M43 (1.8L/1.9L SOHC) | 1995-2001 | BMS43 / BMS46 | Bosch/Siemens joint ECU |
| M44 (1.9L DOHC) | 1996-2000 | 0261203667 (EU) / 0261203668 (US) | Bosch Motronic M5.2 |

M42 is already covered in the catalog below (`BMW_175_318i_soft378`, `BMW_990_318i_soft070`, `BMWdme282Chip626`). M43 and M44 are not, see "What is missing or unverified."

**The page never writes to an ECU on its own.** It reads and edits files on your computer. Two sections — the multi-ECU flash writer and the pogo-pin EEPROM programmer below — can write, but both ship inert: the flash writer refuses to run until its flash procedure is **bench-verified** (the DS2/KWP procedures are decoded; no seed/key and no RAM kernel are needed — see the flash-writer section), and the EEPROM programmer does nothing until a bench programmer running the companion firmware is connected. Over the cable, MS43 and MS45 (cal-only) are the OBD write targets; MS42/MS41/M5.2 are prepared here and flashed on the bench.

## Files

- `index.html` - the page.
- `xdf/` - 50 built-in map definitions (gzip) and `index.json`. Keep this folder beside `index.html`.
- `dumps/` - built-in sample reads and `index.json`, loadable from the inspector's **Sample dumps** picker: the 16-file MS42 `0110C6` stock reference set (E36/Z3/E38/E39/E46, M52TUB20/24/25/28) and four Bosch M5.2 (M44) reads. Keep this folder beside `index.html`. It also holds one deliberately corrupted M5.2 read, kept for reference and not listed as loadable.
- `tools/romraider_to_xdf_m52.py` - the one-off RomRaider-to-XDF converter used to build the M5.2 definitions. Not part of the page.
- `findings/` - the BMW DME reverse-engineering package behind the security and flash notes: `best2dis.py` (the BEST/2 disassembler), the seed/key and flash-job disassemblies, the job catalogues, `FINDINGS.md`, `05_MS45/` (the full MS45.0 PowerPC write-up incl. the `axis_lookup_frac`/`map_interp2d` table-read engine), `08_MS42_MS43_flash_authoritative.md` (the DS2 flash procedures from the `MDSxx` programming SGBDs), `09_S54_flash/` (the MSS54 DS2 memory primitives), and `10_MS43_checksums.md` (the empirically pinned MS43 CRC16 start values and the `_mon` addition-checksum analysis, with the verification scripts in `10_MS43_checksums_scripts/`). Reference material, not used by the page.
- `firmware/eeprom_programmer/eeprom_programmer.ino` - companion MCU firmware (Arduino / RP2040) for the pogo-pin EEPROM programmer. Flash it to a Pico/Arduino; the page talks to it over Web Serial. Only needed if you use the EEPROM programmer.
- `ecutool.py` / `ecutool_gui.py` - the older command-line and desktop versions. They are behind the page and do not have the map viewer or the safety checks.


## How to use it

The page is organised into tabs down the left sidebar (Inspect, Compare, Maps, K-line, Flash, EEPROM, Notes). The ECU-type selector, the pre-write checklist and the log/status console stay visible on every tab. Pick your ECU at the top of the sidebar and only the tabs relevant to it are shown — K-line, Flash and EEPROM hide for ECUs they don't apply to — and the Flash tab's driver follows your selection. The numbered steps below map to those tabs.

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


1. **Inspect a file.** Choose a `.bin` dump and press Inspect, or pick one of the built-in **Sample dumps** and press Load & inspect. The page shows its size, the Siemens ident string, the ECU family (MS42 / MS43) and the calibration software ID, and says whether that version has been checked. Bosch M5.2 (BMW M44) reads are recognised too: the page reports their DAMOS tag (e.g. `M5.2/11/166`) and Bosch number, then points you to the M5.2 definitions in the map viewer.
2. **Compare.** Hash and diff two dumps to see exactly which bytes differ.
3. **Hex viewer.** Jump to the ident string or the boot checksum table.
4. **Checksums (MS42 and MS43).** Verify the boot, calibration and program CRC16. "Fix all checksums" corrects them, asks before touching the program or boot checksum, and shows the pre-write checklist. For MS43 the three CRC16 are recomputed (start values pinned from 13 stock bins); the two 32-bit `_mon` addition checksums are preserved as stored, not recomputed (see below).
5. **Map viewer.**
   - Press **Find best match** to rank the built-in definitions against your dump. A clear winner scores 97% or more.
   - Pick a definition under **Built-in** and press Load, or load your own `.xdf`.
   - Choose a category, search by name, then select a table. Edit values in the grid.
   - **Save edited file** writes a new `_edited.bin`. Your original is never changed. For MS42 the calibration checksum is corrected automatically; for MS43 all three CRC16 are recomputed on save and the two `_mon` addition checksums are preserved (edit a monitoring parameter and the page tells you to correct them with a bench-verified tool).
6. **Before any save** the page runs its safety checks and shows warnings, then the pre-write checklist, and asks you to confirm.
7. **K-line (Chrome/Edge only).** Connect a K-line cable over Web Serial to read the ident, battery voltage, and (experimental) all live values and fault memory. Clearing fault memory asks you to confirm first.
8. **Notes and log.** Notes are saved in your browser per ECU type. The log can be copied.

## What has been verified

| Item | Status |
|---|---|
| MS42 `0110C6`: detection, boot / calibration / program checksums, map definition | Checked against 16 stock files |
| MS43 `430069`: detection, all three CRC16 (boot / program / calibration), `MS430069` definition at offset 0x70000 | CRC16 start values pinned and verified on 13 stock files; definition checked against 18 stock files (98.4% fit). The two 32-bit `_mon` addition checksums are preserved, not recomputed — see `findings/10` |
| MS43X001 (community custom firmware, GPL-3.0, ms4x-net): boot checksum, calibration offset | Checked against 5 official release `.bin` files (E39/E46, M54B22/25/30). Boot checksum passes on all 5, matching the stock MS43 method. Comparing all 5 byte-for-byte shows the only region that differs between engine variants is `0x70000-0x7FFFF`, confirming the same base offset as stock 430069 |
| S54 (MSS54 / MSS54HP / CSL): 14 `hwNNNN` definitions, big-endian decoding | Checked against the published partial dumps from `saildot4k/MSS54-XDFs`: 11 of 14 have a dump with the same hardware number. About 88% of limited items sit inside their own limits (the definitions' limits are loose, so the page uses 88% as the normal score for them); byte order is clear-cut (88% big-endian vs 39% reversed) |
| DS2 ident and general-values requests | Taken from published documentation, not tested on a car here |

## What is missing or unverified

**Older DMEs (M1.x, M3.x, MSS50, E30/E34/E36/E32/E31 definitions)**
- No real dump from any of these was available, so byte order and scaling are as written in the definition files and have not been tested.
- Their checksums cannot be calculated. If an edit falls inside a checksum range listed in the definition, saving warns you and names the range; correct it with your flashing tool.
- 72 of the 841 older-DME tables and constants are not decodable and are shown as unsupported. Most are air/fuel-ratio tables with non-linear scaling such as `1881.6/X`. This is deliberate: editing them could write wrong values.
- Some older definitions carry no category names, so those appear as "Group N".

**S54 (MSS54 family)**
- The definitions describe the 32 KB (MSS54) and 64 KB (MSS54HP and CSL) partial dumps. The page also accepts the full 512 KB (MSS54) and 1 MB (MSS54HP and CSL) images and maps the addresses into them. That mapping was verified byte-for-byte on 11 full dumps, and every table reads identically from a full image and its partial.
- `hw1301` and `hw1401` have no matching published dump, so they are untested. `hw1901` was only tested against a neighbouring hardware version.
- Hardware variants of the same ECU have maps in the same places, so "Find best match" often ties. Pick by the hardware number on your DME.
- No S54 checksum is implemented, on purpose. The `checksum_compensator` in the MSS54-XDFs repo is built to keep the emissions CVN unchanged after edits, which I did not port. Saving an edited S54 file shows warnings and corrects nothing, so the checksums must be fixed with another tool before writing.
- About 97 items per definition are not decoded (32-bit and other unsupported layouts).
- Two more definitions were added from the same source (P2GR/MSS54-XDFs) for E30 engine-swap builds: swap-specific items for an MSS54 donor (hw 2601/2801) and an MSS54HP donor (hw 1801/2001/2501/2701). These are untested here, same as the rest of that family; only use them if you're actually doing an S54-into-E30 swap.

**M43 — still a gap, not filled**
- M43 (BMS43/BMS46, a Bosch/Siemens joint ECU) has no solid public XDF source. The only trace found was an unanswered 2016 TunerPro forum request; nothing usable turned up.

**M44 (Bosch Motronic M5.2) — added this session, partially**
- Source: `github.com/ba114/M5.2` on GitHub (RomRaider format, no license on the repo). Three hardware variants converted: `hw40`/`hw34` (EU, ECU 0261203667) and `hw23` (USA, ECU 0261203668), all 16 KB calibration-only partials. The page also accepts the full 128 KB image; the 16 KB region sits at offset `0x8000`, confirmed by diffing the repo's own full and partial dumps byte-for-byte (same method used for MS43X's offset).
- RomRaider's definitions use an inheritance model (one base table set, per-hardware address overrides) and a different table schema (`<roms><rom><table>` with `type="2D"/"3D"`, axes nested as child `<table type="X Axis">` elements) than TunerPro's XDF. I wrote a one-off Python converter (not part of the page) to translate it; each output file was then loaded through this page's own parser in a headless browser to confirm it parses without errors.
- **Only a small subset converted cleanly: 7 items for the EU hardware (Configuration Byte, OBD2 Readiness Monitors, Idle Detection, Full Load Detection, MAF Scaling, and the two RPM limiters), 5 for the USA one.** The rest of that definition file — all of the fuel, ignition-timing, idle-speed, and knock tables, around 30 tables — uses an axis encoding RomRaider calls `dataLayout="bosch_subtract"`. Testing the straightforward readings (plain value, reversed order, `255-value`) against real stock dumps, none produced a sane monotonic RPM/load/temperature axis. A later pass against the hw40 dump showed the encoding is **cumulative** — running a cumulative sum over the raw axis bytes does yield monotonic increasing RPM/load axes — but the exact form is still not pinned down: every axis ends in one oversized byte that produces an implausible final breakpoint (a jump to ~9500 RPM), so a trailing byte or base-offset detail remains unresolved. Rather than guess, these tables are still left out entirely, so the single biggest-value content (the actual ignition and fuel maps) is **not** in the converted definitions yet. One trusted reference axis (e.g. the known full-load RPM breakpoints) would be enough to confirm the transform and convert the whole set.
- Verified against a real dump (one of the repo's own full reads, read locally only to extract these facts — not redistributed): the RPM limiter decodes to 6510 RPM and the MAF scaling curve is smooth and monotonic across all 256 cells, both consistent with a real M44 calibration. The remaining converted items (OBD2 readiness, idle/full-load thresholds, configuration byte) use the same straightforward address+scaling path and weren't individually re-checked, but go through the identical code path.
- If someone later works out the `bosch_subtract` transform (or you get a real K-line/KWP2000 capture confirming it), the rest of that definition can be converted the same way.
- Four M5.2 reads are bundled in `dumps/` as built-in samples and load from the inspector's **Sample dumps** picker: an EU 128 KB full read, a USA Z3 1.9L 128 KB full read, a 318ti Compact 16 KB partial, and a 1996 Z3 roadster 16 KB partial (its ident reads EU hw40 / 0261203667 despite the filename). The inspector recognises any M5.2 image by its DAMOS tag and Bosch number without a definition loaded. There is no M5.2 checksum support. The flash writer's cable-write path is MS43-only; M5.2 (like MS42 and MS41) is a bench driver in the writer, so the page only prepares and sanity-checks the image and you write it on the bench.
- A RomRaider **logger** definition for M5.2 (DS2 live-value parameters: MAF, RPM, load, timing, temperatures, lambda, switch bits) is available but not yet wired into the page's K-line live-data section. It would be read-only polling, consistent with the existing MS42 live data.

**M1.7 (Bosch, E36 4-cyl)**
- One **auto-generated** definition (`0261203277`, 32 KB) was added from an STA XDFGenerator run — 174 maps detected by their axis-reference IDs (`0x3B` rpm, `0x38` temp, `0x40` load). It is **unverified**: map names are the generator's guesses (`vermutlich …`), axes are machine-IDed rather than scaled to engineering units, and it carries the generator's own parallel-map / flat-map legend entries. Use it as a starting point for an M1.7 bin, not a curated definition — rename and scale the maps you actually use.

**MS43**
- Only software `430069` was tested. The `430037`, `430055`, `430056` and `430066` definitions load, but they scored 85-91% on a 430069 dump (as expected for a different version) and have not been tested on their own dumps.
- All three CRC16 (boot, program, calibration) are implemented and **saving an edited MS43 file is unblocked**. Their start values (boot `0x2D2D`, program `0x3030`, calibration `0x3936`) were pinned empirically and verified to reproduce every stored CRC on 13 stock 430069 reads; each block's range table is read from the file, with program ranges mapped by `& 0x7FFFF`. Full write-up in `findings/10_MS43_checksums.md`.
- The two 32-bit `_mon` (system-monitoring) addition checksums at `0x6FDAE` (program) and `0x72FFC` (calibration) are **preserved, not recomputed**. They sum a scattered, pointer-referenced parameter set that cannot be reconstructed from static images, so the page keeps the stored value and warns if your edit touches `_mon` data; correct those with a bench-verified tool. The program section is byte-identical across all 13 reads, so its addition never changes under calibration tuning.
- `MS43X001` (the community's GPL-3.0 custom firmware, successor to the 430069 patch list) uses the same base offset and boot checksum as stock 430069. Its own patch code (new tables, VANOS/boost/launch-control logic) was not checked table-by-table against the XDF; only the boot checksum and the calibration offset were verified.

**MS42**
- The MS43 program checksum start value is verified against 13 stock bins and its range table is read from the file. (The MS42 program checksum still rests on one stock reference, and the page warns about that case.)
- Other software versions than `0110C6` are warned about, not checked.

**Not built, because the details could not be found or verified**
- OBD flash **read** is not built. OBD **write** has inert MS43 and MS45 scaffolds (the multi-ECU flash writer, below); their flash procedures are now decoded (MS43 DS2 from `11MDS43.prg`, MS45 KWP2000 from `ms450ds0.prg`), so they stay disabled only pending **bench verification** of field encoding + checksum on a spare DME. No key and no uploadable kernel are needed. MS42/MS41/M5.2 are bench-only. For a turnkey OBD flash, use MS4x Flasher.
- Fault memory read and clear, and the full live-values table are **experimental**: the requests and layouts come from the MS420DS0 / MS430DS0 diagnostic files you supplied, and none of it has been tested on a car. The fault record layout has not been confirmed. Fault location numbers show as numbers in the page; the Python tool can show the text from your own `.prg` file.
- Live values beyond battery voltage decode only on ECUs whose battery byte is at position 20 (the layout in the MS420DS0 file). Other ECUs, including 7511570 where it is at 22, show the raw payload instead.
- MS43: its diagnostic file uses a different set of requests for live values, which I haven't added.
- ISN and VIN locations (the page shows raw bytes only; the EWS category lists just the two immobilizer settings in the definition).
- Pogo-pin / EEPROM chip access over a bench programmer is now added (the EEPROM-programmer section, below), with companion MCU firmware. The browser side is complete; you supply the programmer hardware + firmware and bench-test any write first. Direct in-ECU BDM of the C167 internal flash is still not built.

## The Python tool (`ecutool.py`, `ecutool_gui.py`)

The command-line tool and the desktop window now share one code path with the page's checks. Neither writes to an ECU over its diagnostic port; the new `eeprom` command writes an external EEPROM chip through the companion bench programmer (backup + `--yes` + verify), matching the page's EEPROM programmer. Both now carry the full ECU list (MS43, MS42, MS41, S54, M5.2, M1.7).

```
python ecutool.py inspect FILE.bin                 detect MS42/MS43, software ID, verify checksums
python ecutool.py checksum FILE.bin --out FIXED.bin   fix the MS42/MS43 calibration CRC16 (never overwrites the input)
python ecutool.py checksum FILE.bin --out FIXED.bin --fix-all --yes   also boot and program CRC16 (read the warning first; MS43 _mon additions are preserved, not recomputed)
python ecutool.py diff a.bin b.bin
python ecutool.py dump MS42 --chip <flashrom chip> --out car1      three reads, hash-compared
python ecutool.py ident --port COM3
python ecutool.py live  --port COM3 [--all]
python ecutool.py faults --port COM3 [--prg MS420DS0.prg] [--english]   experimental; --prg adds the fault text
python ecutool.py fault-text --prg MS420DS0.prg 1 2 7 [--english]      look up fault location numbers offline
python ecutool.py faults-clear --port COM3 --yes     asks for --yes first
python ecutool.py readmem --port COM3 --addr 0x48000 --len 64   experimental, read-only
python ecutool.py eeprom read  --port COM3 --chip 95160 --out eeprom_backup.bin   bench EEPROM read
python ecutool.py eeprom write --port COM3 --chip 95160 --in new.bin --yes        bench EEPROM write (see warning)
python ecutool.py hw-lookup --hwnr HWNR.DA2 1430844 7511570    DME hardware number -> BMW family, from your own file
```

Fault text comes from your own BMW `.prg` file at run time. It needs `decoderPrg.py` from the BimmerDaten project (GPL-3.0) placed next to `ecutool.py`; no BMW data is bundled. `--english` runs the text through a small word-by-word German->English glossary I wrote (about 170 terms); it is a rough gloss, not a translation, and unknown words are left in German with the original shown alongside. `hw-lookup` reads your own BMW `HWNR.DA2` (hardware number file) at run time in the same way; nothing from it is bundled either. Needs `pip install pyserial` for the K-line commands and `flashrom` for dumping. The window (`ecutool_gui.py`, needs Tk) has buttons for inspect, live values and faults. It must sit in the same folder as `ecutool.py`.

Verified: `inspect` and `checksum` match the page. MS42 tested on 16 stock files; MS43 CRC16 start values pinned and verified to reproduce all three stored checksums on 13 stock 430069 reads, with a round-trip edit/fix test confirming only the edited byte and the CRC bytes change and the `_mon` additions are left intact. `fault-text` and `hw-lookup` were tested against the user's own `MS420DS0.prg` and `HWNR.DA2`. Not tested on a car: `live --all`, `faults`, `faults-clear` and `readmem`. The window itself could not be run in my environment (no Tk), so it has only been syntax-checked. `readmem` sends the memory-read request found in the MS42/MS43 diagnostic files (`12 09 06 00 AH AM AL LEN`); how its addresses map to file offsets is not verified. (The MS42/MS43 *diagnostic* SGBDs carry no flash jobs; those live in the separate `MDSxx` *programming* SGBDs — decoded in `findings/08`.)

## Attempt to capture a real flash/diagnostic trace

An EDIABAS IfhTrace capture was attempted against a real E46 328i MS42 DME (`MS420DS0.PRG`) through Tool32/BestView. The connection never reached the ECU: `SETECUCOMM` returned `IFH_0018` (interface initialization error), most likely a COM port mismatch between `OBD.INI` and the K+DCAN cable's assigned port, or the DME not being powered. The session then switched to EDIABAS Simulation mode, which only reads the job table out of the `.prg` file locally and never touches hardware.

That non-hardware run still confirmed the full 187-job list in `MS420DS0.PRG` matches what was already extracted from the file's bytecode (see the DS2/job list in the "Not built" section above): `FS_LESEN`, `FS_LOESCHEN`, `FS_SHADOW_LESEN`, `SEED_KEY`, `SPEICHER_LIN_LESEN`, the `STATUS_*` live-value jobs and `STEUERN_*` actuator-control jobs. **No flash read or write job exists in that diagnostic list** — the flash jobs live in the separate WinKFP *programming* SGBDs (`MDSxx` naming: `10MDS42.prg`, `11MDS43.prg`, `ms450ds0.prg`), decoded later (see `findings/08` and the flash-writer section). It also confirmed the ECU identity string embedded in the file: `"MS 42.0 fuer M52 mit EWS 3"`, revision 1.32, dated 2001-01-15.

A set of `.ipo` files (BMW/IFS WinKFP flash-interpreter scripts, for other ECU families, not MS40/41/42/43) were also offered, including pre-decompiled text versions with a documented decoding method. These were not used: they are BMW's proprietary flash-programming bytecode, and decoding or building on them isn't something this project does, regardless of source or stated permission. They are not part of this toolchain and nothing from them appears here.


## Multi-ECU flash writer (experimental)

The "Flash writer" section is a **driver registry** (`FLASH_DRIVERS` in the page source), one entry per DME family, because these ECUs do not share a flashing method. Each entry declares a `transport` and the orchestrator dispatches on it:

- **MS43** (`transport: "kwp-obd"`) — writes a 512 KB MS43/MS430069 image to a connected ECU over K-line (**DS2**), through the application (not boot mode). **No RAM kernel** (that is a Tricore/BSL concept) and **no seed/key** (its `SEED_KEY` is engine adaptation — see the security-access table below), so `security` is `null`. The DS2 flash procedure is now **authoritative**, decoded from MS43's WinKFP programming SGBD `11MDS43.prg` — the flash SGBDs use the `MDSxx` naming, not `*FLASH*`, so an earlier "no MS43 flash SGBD" conclusion was wrong (`findings/08_MS42_MS43_flash_authoritative.md`). Recorded as `ms43.ds2Flash`: erase `12 09 06 <addr4> 02` (`0x06`), write `0x07` from the loaded bin, read `12 04 0A` — **note `0x0A`, which differs from the M5.2/MS41 family's `0x0D`** (same DS2 family, not an identical set). The SGBD has no block table: write addresses come from WinKFP flash data (`.C0x`/`.P0x`) and the region map is `ms43.regions`. `procedure.verified` stays `false` only for the last mile — the exact address/length field encoding + checksum need **bench verification** on a spare DME, and the page can't yet compute MS43's cal checksum — so "Write to ECU" stays disabled and the executing telegrams remain placeholders until that is wired and proven.
- **MS45** (`transport: "kwp-obd"`) — late M54 / early N52, a **PowerPC** (MPC5xx) DME flashed over **KWP2000** (not DS2). Added **cal-scoped**: its calibration region (`0x040000–0x060000`) is confirmed from partial/full reads (`findings/07_MS45_region_map.md`), and its flash telegrams are authoritative from `ms450ds0.prg` — erase `82 FF F1 11 01`, set-address `89 FF F1 31 02 …`, write `89 FF F1 34 …`. `writeModes` is **cal only** (program/boot protected; the boot sector is PPC BDM, not this writer). `procedure.verified` stays `false`: the page can't compute MS45's cal checksum/signature, and it needs a read-back verify + bench test first. It is the closest any driver is to armable.
- **MS42 / MS41 / M5.2** (`transport: "bench"`) — kept bench **by choice**, not for lack of a procedure: MS42/MS41 DS2 flash is decoded (`10MDS42.prg`, and FLASH053 for MS41/M5.2 — see `findings/08`), and M5.2 is a different Bosch processor (chip/BDM). Selecting one swaps "Write to ECU" for **Prepare image**: a size/ident check, a region-blank sanity pass and a checksum report, after which you flash the prepared `.bin` on the bench. (Wiring any of these to an OBD writer is a later step; their DS2 command sets are in `findings/`.)

What it does have, and what's enforced regardless of the driver:
- Per-driver region guards (each driver's `regions` + `protect`) that refuse to write the bootloader (`0x00000-0x03FFF`) or the EWS/ISN pairing area (`0x04000-0x07FFF`) under any setting, even a "full" write — enforced generically for whichever driver is active.
- A mandatory full backup read, downloaded and hashed, before anything is erased.
- The same pre-write checklist and an explicit confirm dialog naming the exact address ranges before any write starts.
- Byte-for-byte verification of every written range before the ECU is reset; on a mismatch it stops and tells you not to power-cycle.
- An abort button that stops at the next safe point.

The scaffolding (session/security-access/transfer-loop structure) uses the standard, publicly documented KWP2000 (ISO 14230) service IDs — `0x10` session, `0x27` security access, `0x34`/`0x36`/`0x37` download/transfer/exit, `0x31` routine control, `0x23` read memory, `0x11` reset. These are generic automotive diagnostic protocol numbers, not something extracted from any BMW file. MS43's flash **procedure** is now decoded authoritatively from `11MDS43.prg` (`findings/08_MS42_MS43_flash_authoritative.md`); what remains bricking-critical is bench-verifying the exact field encoding + checksum on a spare DME before the executing telegrams are trusted. There is **no** uploadable kernel and no `0x27` key for this generation. (`00FLASH.PRG`/`ms450ds0.prg` are KWP2000 flashers for later ECUs, not the DS2 M54 — see the security-access table below.)

### Security access by ECU (what actually gates flashing)

A BEST/2 disassembly of each DME's diagnostic SGBD (using EDIABAS's own opcode definitions, validated by clean German result strings decoding out of the bytecode) settled that none of them gate flashing behind a real seed/key challenge:

| ECU | Cars | Security jobs in SGBD | Real seed/key crypto? |
|-----|------|-----------------------|-----------------------|
| MS41 | E36 M50/M52 | none | No |
| MS42 | E36/E46 M52TU | `SEED_KEY` (transport only) | No |
| MS43 | E46/E39/X5/Z4 M54 | `SEED_KEY` (= adaptation status) | No |
| S54 (MSS54) | E46 M3, Z3M, Z4M, CSL | `LOGIN_REQUEST`, `LOGIN_OKAY`, `STAT_LOGIN`, `SEED_KEY` | No* |
| M5.2 | E36 318 / Z3 1.9 M44 | none | No |

\*S54's `SEED_KEY` / `ABGLEICH_LOGIN_REQUEST` (identical code) do contain `mult`/`xor`/`subb` arithmetic, but it runs on the **PC clock** (`time S5`), never on a value received from the ECU, and the result is *sent* to the DME as a random adaptation value (`Z_ZAHL` = Zufallszahl) via `12 08 90 'BMW' XX`. No seed is received, so it is a random-init ("Abgleich"), not a challenge-response. `LOGIN_REQUEST` is a bare fixed `12 04 FF`.

The Siemens trap: MS43's `SEED_KEY` *looks* like security access (the name, plus a `Schutzmechanismus` comment), but it sends one fixed telegram (`12 04 6d`) and returns an engine "Startwert-Initialisierung" (SYNC_MODE start-value adaptation) status as `Z_ZAHL`. `Startwert` is "start value," not a crypto seed. A scan of all 644 jobs/results in the MS43 SGBD found only sensor-value scaling (`STATUS_OEL_TEMPERATUR`, `STATUS_VANOS_*`, raw->EU `addc`/`adds`/`lsl`), no challenge-response transform anywhere. That is why the open-source MS4x flashers write MS43/MS42 over K-line with no handshake. The same holds for S54 once the arithmetic is traced (see the footnote), so **none of the five carries a challenge-response**: every driver sets `security: null` and the flash flow skips the login step. `keyFromSeed` remains in the registry schema only for a future ECU that genuinely challenges (e.g. later Tricore DMEs).

### Where the "keys" actually live

Three different things get called a "key" here, and only the first was ever in scope for flashing:

- **Diagnostic flash (what this project models)** — DS2 (MS41/42/43, MSS54, M5.2) or KWP2000 (MS45 and later) program-flash over OBD. **Open: no seed/key, no login.** Verified across the whole DS2/KWP2000 generation by full SGBD decode and by the open-source flashers (MS4X / MS45-Flasher), which just call the SGBD's flash jobs through EdiabasLib rather than reimplementing anything. MS45 is KWP2000 (`82/89 FF F1 ...`, same structure as `00FLASH.PRG`); MS43 is DS2 (`12 ...`) — different protocols, not interchangeable.
- **Flasher activation** — a tool like the MS4X/MS45 flasher gates *itself* behind a computer-specific activation key file (BCrypt/PBKDF2 in the binary, issued by the vendor). That is software licensing for the PC tool; it has nothing to do with the ECU.
- **ISN / EWS seed keys** — the immobiliser pairing lives in the DME's **bootloader area** (`0x0000–0x3FFF`, the boot region this project never writes). It can only be read or overwritten in **bootmode** (C167 BSL, by grounding the boot pin on the bench), a separate operation from diagnostic flash (e.g. the JMGarage-style bootmode 512 KB read/write with ISN). This project deliberately does none of that.

So the boot/EWS write-protection in the flash writer isn't just caution — it is the exact line between open diagnostic flashing and the bootmode/ISN territory the project stays out of.

## Pogo-pin EEPROM programmer (experimental, bench)

A separate "Pogo-pin EEPROM programmer" section reads and writes the DME's **external serial EEPROM** — a 95-series SPI or 24-series I2C chip — over Web Serial, through a companion MCU firmware (`firmware/eeprom_programmer/eeprom_programmer.ino`, for a Pico/Arduino). The browser side is complete; it does nothing until that programmer is connected.

**What this chip is — and is not.** On MS41/MS42/MS43 the fuel and ignition maps live in the C167's internal flash, not here. The external EEPROM holds EWS/ISN pairing, adaptation values, and on some modules mileage. So this tool is for EEPROM-level work — reading a backup, replacing a dead chip, aligning an engine-swap donor to the car you own — **not** for flashing a tune. It is a plain chip reader/writer: it never interprets, edits or "corrects" the identity bytes for you, and there is deliberately no EWS-delete or mileage feature.

**Flow and guards.** Read & back up first (the `.bin` is downloaded and SHA-256 hashed — that's your only undo), then optionally load a `.bin` and Write & verify. Writing needs a size match against the selected chip profile and an explicit arm checkbox confirming you hold a verified backup of that chip, then reads every byte back and compares. Chip profiles cover M95040/080/160/320 (the 95040's 9-bit-address quirk handled) and 24C02/04.

**Jig pin map.** A printable pin map for building a pogo-pin jig — SOIC-8 pinouts for both families, the pin→signal→programmer wiring (Pico and Uno/Nano), jig geometry and probing cautions — is in [`docs/jig/eeprom_jig_pinmap.png`](docs/jig/eeprom_jig_pinmap.png) (PDF and HTML source alongside it).

![EEPROM jig pin map](docs/jig/eeprom_jig_pinmap.png)

### Using it on the ECU

![How to use the jig/clamshell on the ECU](docs/wiring/eeprom_usage.png)

**Wiring, board & cable.** Use a **Raspberry Pi Pico (RP2040)** — native 3.3 V, so no level-shifting, and the firmware's default pins are its hardware SPI0/I²C0. Wire 8 chip pins + 3V3 + GND with **28–30 AWG** stranded, kept **≤ 15–20 cm**; join the jig to the board with a 2×5 IDC header or a JST-XH. Full schematic (SPI primary, I²C alternate), connector and gauge tables: [`docs/wiring/eeprom_wiring.png`](docs/wiring/eeprom_wiring.png).

![EEPROM programmer wiring](docs/wiring/eeprom_wiring.png)

### 3D-printable jig models (`docs/models/`)

Parametric probe holders, dimensioned to the probes and ready to slice. Edit the variables at the top of each `gen_*.py` and re-run (needs `trimesh` + `manifold3d`).

| Model | For | Pitch |
|-------|-----|-------|
| `probe_holder_P50_SOIC8_1.27mm.stl` | **SOIC-8 EEPROM legs** with P50-J1/B1 probes; has a chip-locating pocket | 1.27 mm |
| `probe_holder_2x4_2.54mm.stl`, `probe_holder_1x8_2.54mm.stl` | P100-E2 probes on 0.1″ pads (ISP/breakout) | 2.54 mm |
| `clamshell_base_P50_SOIC8.stl` + `clamshell_lid_P50_SOIC8.stl` | hands-free clamp (two-piece, 2 mm hinge pin) — hinged lid presses the board onto the pins; the probe springs give the force | 1.27 mm |
| `clamshell_onepiece_P50_SOIC8.stl` | same clamp as a **one-piece living hinge** — prints flat, fold the lid over (no pin) | 1.27 mm |

The clamshell **base has a built-in strain relief**: thread the ribbon through the side slot and cinch a zip-tie through the two holes so a tug can't pull the solder joints off the probe tails.

Note the pitch reality: the **P100-E2** (1.5 mm head, 2.54 mm min interval) is for 0.1″ targets, **not** direct SOIC-8 legs — use the finer **P50** for those. Dimensioned drawing: [`docs/models/probe_holder_drawing.png`](docs/models/probe_holder_drawing.png). Print the 1.27 mm parts in resin (or post-drill the bores), and **measure your chip's lead-row spacing** and set it in `gen_p50_soic8.py` before printing. The **one-piece living hinge** prints best in PETG or PP (flex a few times to work it in); the two-piece is sturdier if you print in PLA.

**The EWS/ISN caution applies here too** (see Safety notes and the BSL section): writing this EEPROM is the same mechanism used both to legitimately restore a chip to the ECU it came from and to swap an ECU's identity onto a car it doesn't belong to. Only ever write an ISN/EWS value back to the exact ECU and car you read it from.

**Firmware / protocol.** The firmware implements a small binary frame protocol (`0x02, cmd, len16, payload, sum8`) with four commands — PING, CONFIG, READ, WRITE — documented in the sketch header, with SPI (mode 0) and I2C back-ends, page-aware writes and WIP/ack polling. It has not been compiled in this environment; build it in the Arduino IDE for your board. Voltage matters: match the chip's logic level (a 3.3 V board such as a Pico for a 3.3 V EEPROM), and for in-circuit pogo reads the ECU is normally otherwise unpowered or the main CPU held in reset so the two bus masters don't fight — see the sketch header.

## Bootloader (BSL) recovery mode — for a bricked / unresponsive DME

This is a hardware recovery path, separate from everything else in this project: it bypasses the DME's own firmware entirely and talks to the SAK-C167CR-LM microcontroller's built-in Bootstrap Loader (BSL), which ships in the chip's silicon from Infineon and is not BMW-specific code. Use it only when the DME won't respond over normal K-line at all (corrupted flash), not as a routine way to read or write.

**Entry procedure (as supplied, not independently tested here):**
1. With power off, ground pin 24 of the 29F400BB flash chip, or pin 104 / P0L.4 on the SAK-C167CR-LM processor.
2. Apply +12V switched ignition power, wait roughly 3-6 seconds, then remove the ground jumper.
3. The C167 enters BSL mode and listens on K-line (UART) for an auto-baud sync byte, then accepts a small primary loader into internal RAM.

**What's verified and what isn't:**
- The general mechanism (grounding a pin to force a boot-mode selection, then an auto-baud UART handshake) is how the whole Infineon C16x/C166 family's BSL works, and that part is public vendor documentation, not reverse-engineered BMW code.
- The exact pin, timing and loader format for *this* board have not been tested here and are not in `ecutool.py`. I'm not implementing an automatic BSL handshake in the tool until it's verified against a real capture — guessing at the loader bytes or checksum on a one-time-programmable recovery path is exactly the kind of thing that can turn a bricked ECU into a permanently dead one.
- If you do this on real hardware, log the exchange (same approach as the IfhTrace/COM-monitor captures elsewhere in this project) and send it over; that's what would let me add real `bsl-read`/`bsl-write` support instead of guessed bytes.

**About the EWS/ISN area specifically:** BSL mode reads and writes the flash chip directly, with none of the application firmware's own checks. That includes the EWS/ISN area that the rest of this toolchain treats as off-limits (see Safety notes below). A raw write there is the same mechanism used to legitimately restore a backed-up dump to the ECU it came from — and also the same mechanism used to swap a DME's identity for a car it doesn't belong to. Only ever write an ISN/EWS region back to the exact ECU (and exact car) you read it from. Writing a different or mismatched value does not unlock or bypass anything — it desyncs the immobilizer and the car won't start until it's reprogrammed to match again.

## Safety notes

- Keep an untouched backup. Read twice and compare hashes.
- Practise on a spare DME of the same hardware number.
- Use a stable 12 V supply and do not let the laptop sleep during a write.
- Do not change the bootloader area or the ISN. Both are one-time programmable and a change can desync the immobilizer (EWS).
- A 512 KB file read over OBD must only be written back with OBD software.
- Trust the "Definition fit" line over a definition's file name.
