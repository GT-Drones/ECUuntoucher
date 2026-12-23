# Siemens MS41 map definitions

Five built-in definitions, one per calibration layout. They work on 24 KB calibration
files and on 256 KB files in either byte order.

| File in `xdf/` | Software ID starts with | Program | Items | Real files it was checked on |
|---|---|---|---|---|
| `MS41.0_0641_1429861` | `0641` | 1429861 (Europe) | 857 | 1 calibration |
| `MS41.1_0941_1432402` | `0941` | 1432402 (US) | 838 | 1 full read |
| `MS41.1_0942_1430144` | `0942` | 1430144 (US) | 838 | 1 full read |
| `MS41.1_0960_1437806` | `0960` | 1437806 (US) | 838 | 1 calibration and 12 later tunes of it |
| `MS41.2_0912_1406464` | `0912` | 1406464 (US M3, S52) | 825 | 1 calibration and 1 full read in both byte orders |

The software ID is the text at calibration `+0x0C`. The page reads it and picks the
definition from it. Software `0659`, `0643` and `0985` also exist; no file of them was
available to check against, so they have no definition here and the page says so.

## Where the content comes from
- **Names, scalings, descriptions:** [ms4x-net/ms41](https://github.com/ms4x-net/ms41) v1.0,
  GPL-3.0, made for software 1429861. The five files are modified copies, so they are
  GPL-3.0 too (`xdf/LICENSE-GPL-3.0.txt`), unlike the MIT code around them.
- **Addresses in 0942, 0960 and 0912:** the published addresses in
  [Diolum/Siemens-MS41-definitive-definitions](https://github.com/Diolum/Siemens-MS41-definitive-definitions) v1.6.
  That file has no licence, so none of its text is copied.
- **Addresses in 0941:** worked out here. Matching its program against 0942 shows three
  constants missing at 0942 `+0x375` to `+0x377`. Constants after them sit 3 bytes lower, and
  everything from `+0x3B0` on sits 2 bytes lower.

`tools/ms41_layouts.json` holds the result and `tools/build_ms41_xdf.py` builds the files.

## How the addresses were checked
**Tables.** In front of every table the calibration stores the address of each axis, and in
front of each axis the number of points. A definition is right only if both agree:

| Software | Tables that agree | Best score of any other definition |
|---|---|---|
| 0641, 0941, 0942, 0960 | 250 of 250 | 0 |
| 0912 | 245 of 245 | 0 |

The page runs this test when an MS41 definition is loaded, in place of the value-range test:
nearly every MS41 value range is as wide as the stored number allows, so a wrong
definition still scored about 90% on it.

**Constants.** They have no such pointers. The evidence is that most keep their value between
versions. Counting how many equal the 0641 file, at the mapped address and shifted by 1 to 3 items:

| File | At the mapped address | Best shifted address |
|---|---|---|
| 0960 | 342 of 401 | 34 |
| 0942 | 322 of 401 | 35 |
| 0941 | 319 of 401 | 35 |
| 0912 | 270 of 392 | 37 |

This holds for the blocks as a whole. A single constant whose value differs between versions is not
proven by it.

Asking whether the program reads each address was also tried and dropped: addresses shifted by one
passed as often as the right ones, because the program reads nearly every byte there.

## Changes from the source definition
- Linked axes carry their own scaling, so they show rpm and mg/stroke instead of raw numbers.
- Eight engine speed limits had the value range of a vehicle speed.
- Two tables of bytes were marked as floating point, which the page refuses.
- 0912 has the rev limits and the full-load VANOS switch as tables over vehicle speed. Seven items were
  added for them. Which one is automatic or manual follows Diolum.
- Constants that 0941, 0942 or 0912 never read say so in their description. Most are
  from the catalyst variant set (`cat_var`).

## Software 0643, 0659 and 0985
Added later from Diolum's address lists, with no real file to check them on. See `findings/21_more_definitions.md`.

## Limits
- About 270 US-only items (misfire, EVAP, secondary air, rear O2 sensors) are not included.
- 19 constants of 0641 have no known place in the US versions and are left out there; 0912 lacks
  39 addresses in total.
- The 0941 file's program checksum is wrong as found (`findings/12_MS41_checksums.md`), so its
  program may have been edited.
- Scalings come from the source and were checked for plausible values only, not on an engine.
- No file edited with these definitions has been flashed yet.

Re-run the table check: `python findings/12_MS41_maps_scripts/verify_ms41_defs.py FILE.bin ...`
The test files are listed in `findings/12_MS41_checksums.md`.
