# Siemens MSS5x checksums: S54 (MSS54, MSS54HP, CSL), MSS52 and MSS50

These DMEs have two processors, a master and a slave. Each has its own flash chip, calibration, program and checksums.

| DME | Car | Calibration ID starts | Checksums | Maps |
|---|---|---|---|---|
| MSS54 | E46 M3, Z3 M | `211322` | proven on real reads | 6 definitions |
| MSS54HP, CSL | E46 M3, Z4 M, M3 CSL | `211323`, `211325` | proven on real reads | 7 definitions |
| MSS52 | E39 M5, Z8 | `211321` | same rule as MSS54, all six sums match on one full read (0201) | `hw1301` |
| MSS50 | E36 M3 3.2 Euro | `211318` | proven on one real read, version 4.16 | 2 definitions, checked on that read |

## Files
| File | Size | Order |
|---|---|---|
| Calibration, MSS50 / MSS52 / MSS54 | 32 KB | slave 16 KB, master 16 KB |
| Calibration, MSS54HP / CSL | 64 KB | slave 32 KB, master 32 KB |
| Full read, MSS50 / MSS52 / MSS54 | 512 KB | master 256 KB, slave 256 KB |
| Full read, MSS54HP / CSL | 1 MB | master 512 KB, slave 512 KB |

In a full read (MSS50: see below) each processor's calibration is at `0x8000` of its half and its program at `0x10000`. The calibration
ID stands three times at `0x3FB8` of the master's calibration, and characters 9 to 12 are the software number.

## Checksums
For the MSS50 see its own section. All are CRC-16 (polynomial `0x8005`, reflected, start 0, no final XOR), stored big-endian, one set per processor.

| Sum | Covers | Stored |
|---|---|---|
| Calibration | `0x4000-0x7FFF` of the 32 KB sector first, then `0x0000-0x3FFB` | calibration `0x3FFC` |
| Program | `0x10000` up to the stored word | where the pointer at `0x10224` (master) or `0x10288` (slave) says |
| Boot | `0x0000` up to the stored word | `0x3FFE` (master), `0x3FE2` (slave) |

- MSS54 calibrations are 16 KB, so the upper half of the sector is erased. A 32 KB file leaves it out. 16 KB of `0xFF`
  leaves the CRC in the same state as the single byte `0xF0`, the "prefix" other tools use.
- The boot sector holds a table with the program's start, end and pointer (entry at `0x3DB2`, HP `0x3E1C`). If it doesn't
  match, the program checksum is left alone.
- **The boot sums are reported and never rewritten.** HP-to-CSL conversions leave the master one wrong.

### Results
| Files (identical copies counted once) | Result |
|---|---|
| 85 calibration files with a BMW ID as file name: 37 MSS54, 41 MSS54HP, 7 CSL | 84 match. `211325000301PD71` has no checksum words (`FFFF`) |
| 20 full reads: 4 MSS54, 5 MSS54HP, 11 CSL | 13 match in all six sums. The other 7 are edited or converted files with stale sums |

Changing one byte in any covered range breaks the sum.

## Verification number (CVN)
The car reports a number built from the two calibration checksums: master high byte, slave low, slave high, master
low, each XORed with `5452` in ASCII. `211322002801J469` gives `7DCC4B79`, the value published for that file.

An edited calibration therefore reports another CVN. Some tools add bytes that bring the old checksum back, so that the
car reports the stock number. The toolbox doesn't do that. It shows the number the file will really give.

## MSS50
Checked on **one real read, version 4.16** (calibration `211318010402K134`): a 512 KB full read and the 32 KB calibration
file cut from it. All checksums in it match, so nothing was changed without correcting them. That alone can't prove that
the file is stock.

### Layout and checksums
An MSS50 chip isn't laid out like the later ones. Its sectors are 16 KB, and the same CRC-16 is used throughout.

| Sum | Covers | Master | Slave |
|---|---|---|---|
| Calibration | `0x4000-0x7FFB` of the chip | stored at `0x7FFC` | stored at `0x7FFC` |
| Program | `0x20000` up to the stored word | pointer at `0x202A4` | pointer at `0x20288` |
| Boot | `0x0000` up to the stored word | `0x3EFE`, pointer `0x3EE0` | `0x279E`, pointer `0x279A` |

- The calibration sum has no "upper half", as p0lar's `checksum.pl` says. With the MSS54 prefix it doesn't match.
- The program's start and end are in the boot sector's own table (`0x3E6E` master, `0x2736` slave). The program checksum is
  used only if that table fits and nothing but `0xFF` follows the checksum word.
- Both calibrations spell the version out at `0x3F80`: `Version: 416`. The page shows it as 4.16.
- **Safeguard for other versions.** 3.18 and 4.13 have not been seen. On those, checksums are corrected only if at least one
  of the two calibration checksums already fits the rule.

### Maps
`xdf/MSS50_318_416` (20 maps, 4 constants) is made with `tools/build_mss50_xdf.py`. Its addresses were published for version
3.18. On the 4.16 read:

- Every axis rises from first to last, and every map value is inside its limits.
- The rev limiter reads 7600 rpm, the speed limiters 258 and 261 km/h, full-throttle ignition -2.2 to 28.5 degrees.
- Idle ignition at `0x4048`, left out before, is 8 x 3 with its axes directly in front. It is now included.

The older `M3-MSS50_1_5WK9` lines up too: the axes of all but one of its maps rise. The exception is "Fuel map 8x2?" at
`0x2A2`, which lies inside the idle fuel map at `0x29A` and isn't a map.

**It called VANOS maps ignition maps**, at `0x992`, `0xAD4` and `0xC92`; the titles are corrected. The read supports that:
the values run from 0 to 60 (intake) and 0 to 40 (exhaust), and the slave holds them, as on the MSS54. The main ignition
map, at `0x40BE`, was missing from it.

The two sources scale the load axis differently (/ 100 and / 1000), so it is shown raw. The older definition also shows the
fuel maps as an air-fuel ratio, which gives about 9:1 at part throttle. The new one shows them as a factor.

### Still open
An unedited read of version 3.18 or 4.13 would show whether the same rule and addresses hold there.

## Limits
- No corrected or edited file has been run on an ECU.
- A read of one chip alone is not recognised. A master and slave pair, also byte-swapped, can be joined with "Join master + slave".
- `hw1301` was listed as an E46 M3 definition, but its number `211321001301` is MSS52. The list now says so.

## Reproduce
    python findings/20_MSS5x_scripts/verify_mss5x.py YOUR_READ.bin [...]
    python findings/20_MSS5x_scripts/check_mss50_maps.py YOUR_MSS50_READ.bin
    python tools/build_mss50_xdf.py

The reads are not in this repository.

## Sources
- [emdzej/mss5x-wiki](https://github.com/emdzej/mss5x-wiki) (MIT): layout, checksum ranges and CVN, checked here on the reads.
- [saildot4k/MSS54-XDFs](https://github.com/saildot4k/MSS54-XDFs): `checksum.pl` by p0lar, the MSS50 rule, a published CVN.
- [kaivyy/apexecuvault](https://github.com/kaivyy/apexecuvault), [YulCmr/MSS54_HP_CSL_Clone_info_gathering](https://github.com/YulCmr/MSS54_HP_CSL_Clone_info_gathering): the reads.
- [Rustle333/MSS50](https://github.com/Rustle333/MSS50): MSS50 3.18 addresses and scales.
