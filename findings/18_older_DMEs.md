# Older BMW DMEs: Motronic M1.1, M1.2, M1.3, V12 M1.7, M3.1, M3.3, M3.3.1 and Siemens MS40

These are the EPROM units from before M5.2, MS41 and BMS43. The 4-cylinder M1.7 units are in
[`14_M17.md`](14_M17.md). Addresses are file offsets unless they say CPU.

| DME | Bosch / Siemens number | Chip | Checksums | Maps |
|---|---|---|---|---|
| M1.1 | `0261200150`, `152`, `153`, `164` | 32 KB | yes | yes |
| M1.2 V12 | `0261200156` | 32 KB | yes | yes, ignition raw |
| M1.3 | `0261200157`, `172`, `173`, `178`, `179`, `380`, `381` | 32 KB | yes | yes |
| M1.7 V12 | `0261200352`, `0261203069` | 32 KB | yes | yes, ignition raw |
| M3.1 | `0261200400`, `402`, `403`, `405` | 32 KB | yes | yes |
| M3.3 | `0261200404`, `0261200412`, `0261203075`, `0261203484` | 32 or 64 KB | yes | yes |
| M3.3.1 | `0261200413`, `0261203506`, Alpina `SW677-1` | 64 KB | yes | yes |
| MS40 | 5WK9002, 5WK9003 | 64 KB | yes | none known |

## Checksums
All of them are plain 16-bit byte sums.

### M1.x
The rule in `14_M17.md`: `C + everything in the EPROM except the label block`, stored big-endian in front of the label.

- `C` is the sum of the ROM inside the processor. It is `0xB51F` for M1.3 and M1.7 and `0xDF85` for the M1.1 and M1.2
  units.
- The label block is `0x1F00-0x1FFF`. On the V12 units `352` and `3069` it is `0x1E00-0x1FFF`, so the sum is stored at `0x1E00`.
- `0xDF85` was not read from a processor. It is the one value that fits all 10 reads (9 software versions, 5 part numbers).

### M3.x
The processor is an 80C196. A 32 KB EPROM sits at CPU `0x8000`, a 64 KB one at `0`. Near the end of the file the program
holds five big-endian addresses: calibration start, two parts of it, the list of maps, and the calibration end. They
stand at `0x7DD6`, `0x7DF6` or `0x7E20` (32 KB) and at `0xFE04`, `0xFE14` or `0xFDAE` (64 KB; at `0xFDAE` the end address is
20 bytes in).

| Sum | Covers | Stored |
|---|---|---|
| Calibration | calibration start up to its end - 3 | big-endian at its end - 2 |
| Program, 32 KB | `0` up to the calibration | little-endian at `0x7FFC` |
| Program, 64 KB | `0x4000` up to the calibration | little-endian at `0xFFFC` |
| Program 2, 64 KB | `0x2080-0x3FFF` | little-endian at `0xFFFA` |

`0261203484` stores its two program sums big-endian. The check routine was found in the program code of M3.1, M3.3.1
and `484`, and covers the same ranges. The word at `0x7FFA` of the 32 KB files is the sum of the processor's own ROM, which
isn't in the file, so it can't be checked.

### MS40
Everything is stored little-endian. `0xCDAC` holds the calibration number.

- **Program**: `0x1C00` up to the address held at `0xFCCA`, stored there.
- **Calibration**: 14 sections from `0xCDA0`. The first word of each is the address of its checksum, right after it.
- **Index**: the list of those sections at `0xFC8E`, with a checksum of its own. MS41 works much the same way, with a CRC.

### Results
| Reads | Result |
|---|---|
| M1.1 and M1.2: 10 | all match |
| M1.3 and V12 M1.7 | all match except three edited or bad ones: a `173` tune, a second copy of `173` software 1267355794, and the only read of `380` software 1267355740 |
| M3.1, M3.3.1, `404` and `484` | all match, including one tuned `506` file |
| M3.3 `0261203075` software 1267357934 | matches |
| M3.3 `0261203075` software 1267357081 and `0261200412` | program sum matches, calibration sum is wrong by `0x5` and `0x82` |
| MS40: 6 | all match |

Changing one byte in any covered range breaks the sum.

**The M3.3 calibration sum of the 6-cylinder units rests on one good read** (1267357934). The other two were edited or
misread; which is not known. The rule is the same as on M3.1 and M3.3.1.

## Map definitions
Every M1.x and M3.x program holds a list with the address of each map (big-endian on M1.x, little-endian on M3.x). Maps
start with `[input][count][steps]` per axis, with steps that count back from 256, so the page reads the axes live. A map
must end where the next one starts. On M3.3 and M3.3.1 some maps have no axes of their own and use the ones listed
just before them; the script pairs them by size.

47 definitions, made with `tools/build_motronic_xdf.py`:

| DME | Software | Car | Items | Named | Read used, SHA-256 |
|---|---|---|---|---|---|
| M1.1 `0261200150` | 1267355450 | M30 6-cyl | 178 | 15 | `a93e862ae5c4` |
| M1.1 `0261200150` | 1267355566 | M30 6-cyl | 178 | 15 | `d37f97d72989` |
| M1.1 `0261200152` | 1267355365 | E30/E34 M20 6-cyl | 100 | 22 | `a7cf7186c0c4` |
| M1.1 `0261200152` | 1267355487 | E30/E34 M20 6-cyl | 100 | 22 | `e56c6a6fb26a` |
| M1.1 `0261200153` | 1267355367 | E30 325i M20 | 100 | 22 | `da9695cfc832` |
| M1.1 `0261200153` | 1267355408 | E30 325i M20 | 100 | 22 | `1536a1edce30` |
| M1.1 `0261200153` | 1267355489 | E30 325i M20 | 100 | 22 | `4d90ff711715` |
| M1.2 `0261200156` | 1267356101 | E32 750iL M70 V12 | 108 | 11 | `0e90f69c2ed4` |
| M1.3 `0261200157` | 1267355610 | E30/E36 M40 4-cyl | 140 | 37 | `d6415a96172d` |
| M1.3 `0261200157` | 1267355693 | E30/E36 M40 4-cyl | 140 | 37 | `a842fa23ffaa` |
| M1.3 `0261200157` | 1267356165 | E30/E36 M40 4-cyl | 158 | 39 | `051f63ad83e6` |
| M1.1 `0261200164` | 1267355472 | E30 M20 6-cyl | 100 | 18 | `d3aac28f4863` |
| M1.3 `0261200172` | 1267355518 | M20 6-cyl | 227 | 56 | `02f3832d89e7` |
| M1.3 `0261200172` | 1267355793 | M20 6-cyl | 228 | 60 | `0d29a1ca3ca1` |
| M1.3 `0261200173` | 1267355705 | E30/E34 M20B25 | 224 | 67 | `acfe52d4dc8c` |
| M1.3 `0261200173` | 1267355794 | E30/E34 M20B25 | 224 | 67 | `e3ddeb26fbda` |
| M1.3 `0261200173` | 1267356288 | E30/E34 M20B25 | 224 | 66 | `48c2c2ca9c05` |
| M1.3 `0261200178` | 1267355548 | M30 6-cyl | 183 | 18 | `ee319ae9c7ea` |
| M1.3 `0261200179` | 1267355549 | M30B35 | 183 | 21 | `7dce252898b7` |
| M1.3 `0261200179` | 1267356334 | M30B35 | 183 | 21 | `b43a2cb53ee1` |
| M1.7 `0261200352` | 1267356566 | E31/E32 M70 V12 | 132 | 19 | `e439262406b3` |
| M1.3 `0261200380` | 1267355740 | M20B25 | 224 | 67 | `7087cb44d509` (bad checksum) |
| M1.3 `0261200380` | 1267356204 | M20B25 | 224 | 67 | `83d3ef44a5dc` |
| M1.3 `0261200380` | 1267356425 | M20B25 | 224 | 66 | `55042cc7416f` |
| M1.3 `0261200381` | 1267355741 | M20 6-cyl | 228 | 60 | `dbbd6320ec8c` |
| M1.3 `0261200381` | 1267356205 | M20 6-cyl | 228 | 60 | `7172841ac21c` |
| M3.1 `0261200400` | 1267356300 | M50 6-cyl | 99 | 16 | `1c98b41f873d` |
| M3.1 `0261200402` | 1267357027 | E34 M50 6-cyl | 103 | 10 | `6348d7fe22e1` |
| M3.1 `0261200402` | 1267357098 | E34 M50 6-cyl | 103 | 10 | `3f67095b94e4` |
| M3.1 `0261200402` | 1267357949 | E34 M50 6-cyl | 105 | 10 | `7c7d49f2e5c0` |
| M3.1 `0261200402` | 1267358599 | E34 M50 6-cyl | 105 | 10 | `b06be6e2409b` |
| M3.1 `0261200403` | 1267356547 | E36 M50 6-cyl | 99 | 16 | `d75b0e866494` |
| M3.1 `0261200403` | 1267357950 | E36 M50 6-cyl | 101 | 16 | `b3e1b017f000` |
| M3.3 `0261200404` | 1267357689 | M60 V8 | 127 | 10 | `2912947a8f43` |
| M3.1 `0261200405` | 1267356474 | M50 6-cyl | 99 | 16 | `5eaf24c0a955` |
| M3.1 `0261200405` | 1267356548 | M50 6-cyl | 99 | 16 | `f97873854438` |
| M3.1 `0261200405` | 1267357951 | M50 6-cyl | 101 | 16 | `03d3c88b8f9f` |
| M3.3 `0261200412` | 1267357122 | E34 M5 S38 6-cyl | 126 | 10 | `fc1b00c1d956` (bad checksum) |
| M3.3.1 `0261200413` | 1267357609 | M50TU / S50US / Alpina B3 | 147 | 41 | `36dd72121a67` |
| M3.3.1 `0261200413` | 1267357623 | M50TU / S50US / Alpina B3 | 148 | 41 | `5853d10a6f24` |
| M3.3.1 `0261200413` | 1267358715 | M50TU / S50US / Alpina B3 | 148 | 41 | `b8e9bf87641d` |
| M3.3.1 `0261200413` | SW677-1 | M50TU / S50US / Alpina B3 | 147 | 41 | `a03bc34ce2b3` |
| M1.7 `0261203069` | 1267357954 | E31 850CSi S70 V12 | 137 | 18 | `688cb2fd0251` |
| M3.3 `0261203075` | 1267357081 | E36 M3 3.0 Euro | 123 | 11 | `10c3e0858a1f` (bad checksum) |
| M3.3 `0261203075` | 1267357934 | E36 M3 3.0 Euro | 124 | 11 | `da1d6ce1af3a` |
| M3.3 `0261203484` | 1267358582 | M60 V8 | 127 | 9 | `204f0222b258` |
| M3.3.1 `0261203506` | 1267357965 | E36 M3 S50US | 148 | 41 | `45a9bf3dabb2` |

`14_M17.md` lists the two M1.7 definitions added at the same time (`990` and `3282`). A definition only fits files with its
own software number, or one of the same layout: on its own read every map lines up. The page picks by that number and
warns on a mismatch. A few entries whose size doesn't add up are left out rather than guessed.

### Names
The names come from the older definitions that were already in `xdf/`, each made for one software version. Nearly every
table in those lands exactly on an entry of the ECU's own list, which confirms their addresses. A name moves to another
version only if at least six maps in a row have the same axes in both lists. The other maps are listed under
"Unidentified maps" as raw values. Corrected on the way:

- `BMW_DME_179` calls a full load fuel map "idle", and `750iL_156` calls an intake air correction "idle fuel".
- The M3.1 rev limit is a little-endian word of four times the engine speed (26000 = 6500 rpm). The older
  definitions read it the other way round and subtract 30000.

Older definitions disagree on which gearbox or air conditioning state each idle speed map belongs to.

### Scales
| Value | Scale | Basis |
|---|---|---|
| Engine speed | x 40 rpm | older definitions |
| Load | x 0.05 ms | older definitions |
| Fuel factor | x / 128 | 128 is "no change" |
| Ignition, M1.x and M3.1 | x 0.75 - 22.5° | step from older definitions; correction maps hold 30 where nothing is corrected |
| Ignition, M3.3.1, `404`, `484`, `3075` software 7934 | x 0.75 - 45° | the same with 60. Software 7934 holds the same map as 7081, 30 higher |
| Ignition, `412`, `3075` software 7081 | x 0.75 - 22.5° | the same with 30 |
| Ignition, V12 | raw | no "no correction" value found, and older definitions guess |
| Temperature | M1.x x 0.633 - 31.6 °C, M3.x x 0.75 - 48 °C | measured on M1.7; public M3.x definitions |
| Dwell, enrichment, VANOS dwell | raw | no confirmed scale |

## Not supported
| What | Why, and what would help |
|---|---|
| S38 `0261200350` (E34 M5 3.6) | needs `0x2BA9`, but only one read was found, so nothing confirms that value. A second read with other software would settle it |
| Early 4, 8 and 16 KB chips (`027`, `059`, `061`, `073`, `081`, 745i, S14) | no label and no checksum found in them. The older definitions still load, untested |
| `0261203660` (E36 316i) | another layout |
| MS40 maps | no public definition to take names from |
| `0261203484` software 1267357980 | the only read has an erased calibration |

## Limits
- No corrected or edited file has been run on an ECU.
- Car names come from file names and older definitions.
- M1.x software 1267355740 and M3.3 1267357081 and 1267357122 have definitions made from reads with a wrong checksum. All
  their maps line up, but values shown in those files may be edited ones.

## Reproduce
    python findings/18_older_DMEs_scripts/verify_older.py YOUR_READ.bin
    python tools/build_motronic_xdf.py READ.bin [READ.bin ...]

The reads are not in this repository.

## Sources
- [kaivyy/apexecuvault](https://github.com/kaivyy/apexecuvault): the reads.
- [matiss/motronic-checksum](https://github.com/matiss/motronic-checksum) (MIT): the M3.1 and M3.3.1 ranges, checked here against the program code and the reads.
- The older definitions in `xdf/`: names and most scales.
- [rustle333/m3.3.1](https://github.com/rustle333/m3.3.1): compared for the M3.x temperature scale only; nothing was copied.
