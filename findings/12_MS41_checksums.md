# Siemens MS41 checksums

Reproduced with this project's own code on real MS41 files: three 256 KB full
reads and two families of 24 KB calibration files, covering **five different
calibrations** and **two different programs** whose stored checksums are all valid.

## The checksums

CRC-16, polynomial `0x8005` reflected (`0xA001`), no final XOR, stored
little-endian: the same CRC as MS42 and MS43. Addresses below are ECU addresses.

| Block | Start value | Covers | Stored at |
|---|---|---|---|
| Boot | `0x4711` | `0x0000-0x1C13` | `0x1C80` |
| Program | two ID digits at `0x2066` | `0x2100`, `0x4000` and `0x20000`, each up to an end address | `0x2050` |
| Calibration, 15 or 16 sections | two ID digits at calibration `+0x0E` | one section each | straight after the section |
| Calibration index | same as the calibration | `+0x5DFE` up to its checksum | `+0x5E20` or `+0x5E22` |

Start values are read big-endian, for example digits `12` give `0x3132`.

### Calibration sections
The calibration is 24 KB at `0x10000`. The first word of each section is the offset
of that section's checksum, and the next section starts straight after it. The chain
ends at `0xFFFF`.

The index at `+0x5DFE` is built the same way and lists every section start + 2, then
the end of the last section. The tool requires the chain and the index to agree
before it touches anything.

### Program end addresses
The program holds them as a table of jump records at `0x22EC`:
`FA 03 <end3>  FA 00 F0 22  FA 00 <end2>  FA 00 <end1>  FA 00 14 1C`.
`end3` is in segment 3. The last record is the end of the boot block. In all three
full reads these are also exactly where the data stops and the `0xFF` fill starts.

## File layouts
| File | Order |
|---|---|
| 256 KB programmer read | every pair of 16 KB pages swapped: file offset = ECU address XOR `0x4000`. Calibration at `0x14000` |
| 256 KB read through the ECU | ECU order. Calibration at `0x10000` |
| 24 KB | calibration only |

The tool recognises all three. The page's MS41 region map had the calibration at
`0x38000`, which was wrong; it now follows this table.

## Results
| File | Calibration ID | Calibration | Boot | Program |
|---|---|---|---|---|
| Alpina B3 3.2, 1430144, full | `42011110` | 17 of 17 | `0xF0DB` OK | `0x1902` OK |
| MS41.2 1406464, full (both orders) | `12011110` | 17 of 17 | `0xF0DB` OK | `0x990F` OK |
| US M3 1999, 24 KB | `12011110` | 17 of 17 | - | - |
| E30 swap original, 24 KB | `60011110` | 17 of 17 | - | - |
| E30 swap MS41.0 file, 24 KB | `41011110` | 16 of 16 | - | - |
| Alpina B3 3.2, 1432402, full | `41011110` | all blank (`0xFFFF`) | `0xF0DB` OK | `0x7BB4` stored, `0xD3AB` calculated |

- The second Alpina file has its calibration check switched off and its calibration
  checksums left blank. Its program end table matches its data, so its program was
  most likely changed without redoing the checksum. That can't be proven from the file.
- Twelve later tunes of the E30 file fail only in some sections. All have the
  calibration check switched off.

## Switches that turn the ECU's own checks off
Reported by the Diolum and CAATZ projects, not traced in the program here:
- calibration byte 7, bit 4 (`0x10`) set: calibration check off. The files above fit this.
- `0x205C` = `0xFF` (normally `0x30`): program check off.

The tool reports these and never changes them. Diolum also reports that a wrong
checksum sets fault 100. Whether the engine still starts was **not checked**.

## Limits
- Not run on an ECU: a corrected file has not been flashed yet.
- All three full reads carry the same boot code, so the boot rule is one data point.
- No full read of an MS41.0 with program 1429861, or of MS41.3, was available. If the end
  table isn't found, the tool leaves the boot and program checksums alone.

## Sources
The CRC and block locations were first published by
[gbeaty/ms41-checksum](https://github.com/gbeaty/ms41-checksum),
[kimfreding/Siemens_MS41_Checksum](https://github.com/kimfreding/Siemens_MS41_Checksum),
[CAATZ/MS41-BSL-Unbricker](https://github.com/CAATZ/MS41-BSL-Unbricker) and
[Diolum/Siemens-MS41-definitive-definitions](https://github.com/Diolum/Siemens-MS41-definitive-definitions).
The index checksum and the end table were found here. Test files, not bundled:
[ms4x-net/alpina](https://github.com/ms4x-net/alpina),
[OpenMS41/pyms41](https://github.com/OpenMS41/pyms41), gbeaty (above) and
[davidkerny/E30_MS41](https://github.com/davidkerny/E30_MS41).

Re-run the check: `python findings/12_MS41_checksums_scripts/verify_ms41.py FILE.bin ...`
