# Siemens MSS5x checksums: S54 (MSS54, MSS54HP, CSL), MSS52 and MSS50

These DMEs have two processors, a master and a slave. Each has its own flash chip, calibration, program and checksums.

| DME | Car | Calibration ID starts | Checksums | Maps |
|---|---|---|---|---|
| MSS54 | E46 M3, Z3 M | `211322` | proven on real reads | 6 definitions |
| MSS54HP, CSL | E46 M3, Z4 M, M3 CSL | `211323`, `211325` | proven on real reads | 7 definitions |
| MSS52 | E39 M5, Z8 | `211321` | same rule as MSS54, no MSS52 calibration file or full read was available here | `hw1301` |
| MSS50 | E36 M3 3.2 Euro | `211318` | published rule, **not proven** | 2 definitions, not checked on a read |

## Files
| File | Size | Order |
|---|---|---|
| Calibration, MSS50 / MSS52 / MSS54 | 32 KB | slave 16 KB, master 16 KB |
| Calibration, MSS54HP / CSL | 64 KB | slave 32 KB, master 32 KB |
| Full read, MSS52 / MSS54 | 512 KB | master 256 KB, slave 256 KB |
| Full read, MSS54HP / CSL | 1 MB | master 512 KB, slave 512 KB |

In a full read each processor's calibration is at `0x8000` of its half and its program at `0x10000`. The calibration
ID stands three times at `0x3FB8` of the master's calibration, and characters 9 to 12 are the software number.

## Checksums
All are CRC-16 (polynomial `0x8005`, reflected, start 0, no final XOR), stored big-endian, one set per processor.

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
**No real MSS50 read was found**, in the project files or in the public repositories searched. What is used:

- **Checksum.** p0lar's `checksum.pl` lists MSS50 with the calibration rule above but without the upper half, so just
  `0x0000-0x3FFB` of each 16 KB half. That is its only source.
- **Safeguard.** The rule is used only if at least one of the two checksums in the loaded file already fits it. Otherwise
  nothing is corrected and the page says so.
- **Only 32 KB files** are recognised. The layout of a full MSS50 read is not documented.

### Maps
`xdf/MSS50_318` (19 maps, 4 constants) is made with `tools/build_mss50_xdf.py` for version 3.18. It was compared with the
older `M3-MSS50_1_5WK9`, not with a read:

- The addresses and sizes of the 7 maps in both, and the rev limiter address, agree.
- In all 19 maps the axes sit exactly in front of the values, and nothing overlaps. The script checks this.
- Idle ignition at `0x4048` is left out, because its published size doesn't fit its axis addresses.
- The two sources scale the load axis differently (/ 100 and / 1000), so it is shown raw.

**The older definition called VANOS maps ignition maps**, at `0x992`, `0xAD4` and `0xC92`. The other source calls them VANOS.
On the MSS54 the slave holds the VANOS maps, 16 x 16 and in this order, and the ignition maps are in the master's half.
Their titles are corrected. The main ignition map, at `0x40BE`, was missing from it.

### What would settle it
One unedited 32 KB MSS50 read, ideally with its version (3.18, 4.13 or 4.16). It would prove or disprove the checksum rule and
show whether the maps line up.

## Limits
- No corrected or edited file has been run on an ECU.
- Reads of a single chip (one processor), and reads with every pair of bytes swapped, are not recognised.
- `hw1301` was listed as an E46 M3 definition, but its number `211321001301` is MSS52. The list now says so.

## Reproduce
    python findings/20_MSS5x_scripts/verify_mss5x.py YOUR_READ.bin [...]
    python tools/build_mss50_xdf.py

The reads are not in this repository.

## Sources
- [emdzej/mss5x-wiki](https://github.com/emdzej/mss5x-wiki) (MIT): layout, checksum ranges and CVN, checked here on the reads.
- [saildot4k/MSS54-XDFs](https://github.com/saildot4k/MSS54-XDFs): `checksum.pl` by p0lar, the MSS50 rule, a published CVN.
- [kaivyy/apexecuvault](https://github.com/kaivyy/apexecuvault), [YulCmr/MSS54_HP_CSL_Clone_info_gathering](https://github.com/YulCmr/MSS54_HP_CSL_Clone_info_gathering): the reads.
- [Rustle333/MSS50](https://github.com/Rustle333/MSS50): MSS50 3.18 addresses and scales.
