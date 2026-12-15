# BMW DME Toolbox (web page)

A single-page tool for inspecting, comparing and editing BMW DME dumps (E36 4-cyl, E36 6-cyl M52, E46 328i M52TUB28 / MS42, plus older Motronic DMEs). It runs entirely in your browser. Nothing is uploaded anywhere.

**The page never writes to an ECU.** It reads and edits files on your computer. Flashing is done with a separate tool (for example MS4x Flasher).

## Files

- `index.html` - the page.
- `xdf/` - 44 built-in map definitions (gzip) and `index.json`. Keep this folder beside `index.html`.
- `ecutool.py` / `ecutool_gui.py` - the older command-line and desktop versions. They are behind the page and do not have the map viewer or the safety checks.

## Hosting on GitHub Pages

1. Put `index.html` and the `xdf/` folder in a repository.
2. Settings > Pages > deploy from the main branch.
3. Open the page address. The built-in definition list only works from a web server, not from a double-clicked file. Loading your own `.xdf` file works either way.

## How to use it


1. **Inspect a file.** Choose a `.bin` dump and press Inspect. The page shows its size, the Siemens ident string, the ECU family (MS42 / MS43) and the calibration software ID, and says whether that version has been checked.
2. **Compare.** Hash and diff two dumps to see exactly which bytes differ.
3. **Hex viewer.** Jump to the ident string or the boot checksum table.
4. **Checksums (MS42).** Verify the boot, calibration and program checksums. "Fix all checksums" corrects them, asks before touching the program or boot checksum, and shows the pre-write checklist.
5. **Map viewer.**
   - Press **Find best match** to rank the built-in definitions against your dump. A clear winner scores 97% or more.
   - Pick a definition under **Built-in** and press Load, or load your own `.xdf`.
   - Choose a category, search by name, then select a table. Edit values in the grid.
   - **Save edited file** writes a new `_edited.bin`. Your original is never changed. For MS42 the calibration checksum is corrected automatically.
6. **Before any save** the page runs its safety checks and shows warnings, then the pre-write checklist, and asks you to confirm.
7. **K-line (Chrome/Edge only).** Connect a K-line cable over Web Serial to read the ident, battery voltage, and (experimental) all live values and fault memory. Clearing fault memory asks you to confirm first.
8. **Notes and log.** Notes are saved in your browser per ECU type. The log can be copied.

## What has been verified

| Item | Status |
|---|---|
| MS42 `0110C6`: detection, boot / calibration / program checksums, map definition | Checked against 16 stock files |
| MS43 `430069`: detection, boot checksum, `MS430069` definition at offset 0x70000 | Checked against 18 stock files (98.4% fit) |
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

**MS43**
- Only software `430069` was tested. The `430037`, `430055`, `430056` and `430066` definitions load, but they scored 85-91% on a 430069 dump (as expected for a different version) and have not been tested on their own dumps.
- Only the boot checksum is known. Calibration and program checksums are not implemented, and **saving an edited MS43 file is blocked**.

**MS42**
- The program checksum method rests on one stock reference. The page warns about this.
- Other software versions than `0110C6` are warned about, not checked.

**Not built, because the details could not be found or verified**
- OBD flash read and write. Use MS4x Flasher.
- Fault memory read and clear, and the full live-values table are **experimental**: the requests and layouts come from the MS420DS0 / MS430DS0 diagnostic files you supplied, and none of it has been tested on a car. The fault record layout has not been confirmed. Fault location numbers show as numbers in the page; the Python tool can show the text from your own `.prg` file.
- Live values beyond battery voltage decode only on ECUs whose battery byte is at position 20 (the layout in the MS420DS0 file). Other ECUs, including 7511570 where it is at 22, show the raw payload instead.
- MS43: its diagnostic file uses a different set of requests for live values, which I haven't added.
- ISN and VIN locations (the page shows raw bytes only; the EWS category lists just the two immobilizer settings in the definition).
- Pogo-pin / EEPROM chip reading hardware support.

## The Python tool (`ecutool.py`, `ecutool_gui.py`)

The command-line tool and the desktop window now share one code path with the page's checks. Neither ever writes to an ECU.

```
python ecutool.py inspect FILE.bin                 detect MS42/MS43, software ID, verify checksums
python ecutool.py checksum FILE.bin --out FIXED.bin   fix the MS42 calibration checksum (never overwrites the input)
python ecutool.py checksum FILE.bin --out FIXED.bin --fix-all --yes   also boot and program (read the warning first)
python ecutool.py diff a.bin b.bin
python ecutool.py dump MS42 --chip <flashrom chip> --out car1      three reads, hash-compared
python ecutool.py ident --port COM3
python ecutool.py live  --port COM3 [--all]
python ecutool.py faults --port COM3 [--prg MS420DS0.prg] [--english]   experimental; --prg adds the fault text
python ecutool.py fault-text --prg MS420DS0.prg 1 2 7 [--english]      look up fault location numbers offline
python ecutool.py faults-clear --port COM3 --yes     asks for --yes first
python ecutool.py readmem --port COM3 --addr 0x48000 --len 64   experimental, read-only
python ecutool.py hw-lookup --hwnr HWNR.DA2 1430844 7511570    DME hardware number -> BMW family, from your own file
```

Fault text comes from your own BMW `.prg` file at run time. It needs `decoderPrg.py` from the BimmerDaten project (GPL-3.0) placed next to `ecutool.py`; no BMW data is bundled. `--english` runs the text through a small word-by-word German->English glossary I wrote (about 170 terms); it is a rough gloss, not a translation, and unknown words are left in German with the original shown alongside. `hw-lookup` reads your own BMW `HWNR.DA2` (hardware number file) at run time in the same way; nothing from it is bundled either. Needs `pip install pyserial` for the K-line commands and `flashrom` for dumping. The window (`ecutool_gui.py`, needs Tk) has buttons for inspect, live values and faults. It must sit in the same folder as `ecutool.py`.

Verified: `inspect` and `checksum` match the page, tested on 16 MS42 and 18 MS43 stock files. `fault-text` and `hw-lookup` were tested against the user's own `MS420DS0.prg` and `HWNR.DA2`. Not tested on a car: `live --all`, `faults`, `faults-clear` and `readmem`. The window itself could not be run in my environment (no Tk), so it has only been syntax-checked. `readmem` sends the memory-read request found in the MS42/MS43 diagnostic files (`12 09 06 00 AH AM AL LEN`); how its addresses map to file offsets is not verified, and the diagnostic files contain no flash read or write jobs.

## Attempt to capture a real flash/diagnostic trace

An EDIABAS IfhTrace capture was attempted against a real E46 328i MS42 DME (`MS420DS0.PRG`) through Tool32/BestView. The connection never reached the ECU: `SETECUCOMM` returned `IFH_0018` (interface initialization error), most likely a COM port mismatch between `OBD.INI` and the K+DCAN cable's assigned port, or the DME not being powered. The session then switched to EDIABAS Simulation mode, which only reads the job table out of the `.prg` file locally and never touches hardware.

That non-hardware run still confirmed the full 187-job list in `MS420DS0.PRG` matches what was already extracted from the file's bytecode (see the DS2/job list in the "Not built" section above): `FS_LESEN`, `FS_LOESCHEN`, `FS_SHADOW_LESEN`, `SEED_KEY`, `SPEICHER_LIN_LESEN`, the `STATUS_*` live-value jobs and `STEUERN_*` actuator-control jobs. **No flash read or write job exists anywhere in that list.** It also confirmed the ECU identity string embedded in the file: `"MS 42.0 fuer M52 mit EWS 3"`, revision 1.32, dated 2001-01-15.

A set of `.ipo` files (BMW/IFS WinKFP flash-interpreter scripts, for other ECU families, not MS40/41/42/43) were also offered, including pre-decompiled text versions with a documented decoding method. These were not used: they are BMW's proprietary flash-programming bytecode, and decoding or building on them isn't something this project does, regardless of source or stated permission. They are not part of this toolchain and nothing from them appears here.

**The flash read/write protocol therefore remains unverified.** The only routes available are: (1) a real IfhTrace or similar capture of a diagnostic session with the DME actually connected and powered (confirms read-side DS2 jobs only, since none of BMW's diagnostic files contain flash jobs), or (2) a monitored capture (COM port monitor or K-line tap) of a licensed flasher performing an actual read and write against a bench DME, which is the only route that could show real flash commands.

## Safety notes

- Keep an untouched backup. Read twice and compare hashes.
- Practise on a spare DME of the same hardware number.
- Use a stable 12 V supply and do not let the laptop sleep during a write.
- Do not change the bootloader area or the ISN. Both are one-time programmable and a change can desync the immobilizer (EWS).
- A 512 KB file read over OBD must only be written back with OBD software.
- Trust the "Definition fit" line over a definition's file name.

## Credits

Map definitions are from the TunerPro community and ms4x.net. Stock-file references are from the `ms4x-net` repositories.
