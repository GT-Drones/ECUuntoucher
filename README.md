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
- Fault memory read and clear, and the full live-values table are **experimental**: the requests and layouts come from the MS420DS0 / MS430DS0 diagnostic files you supplied, and none of it has been tested on a car. The fault record layout has not been confirmed. Fault location numbers are shown as numbers only, with no text.
- Live values beyond battery voltage decode only on ECUs whose battery byte is at position 20 (the layout in the MS420DS0 file). Other ECUs, including 7511570 where it is at 22, show the raw payload instead.
- MS43: its diagnostic file uses a different set of requests for live values, which I haven't added.
- ISN and VIN locations (the page shows raw bytes only; the EWS category lists just the two immobilizer settings in the definition).
- Pogo-pin / EEPROM chip reading hardware support.

## Safety notes

- Keep an untouched backup. Read twice and compare hashes.
- Practise on a spare DME of the same hardware number.
- Use a stable 12 V supply and do not let the laptop sleep during a write.
- Do not change the bootloader area or the ISN. Both are one-time programmable and a change can desync the immobilizer (EWS).
- A 512 KB file read over OBD must only be written back with OBD software.
- Trust the "Definition fit" line over a definition's file name.

## Credits

Map definitions are from the TunerPro community and ms4x.net. Stock-file references are from the `ms4x-net` repositories.
