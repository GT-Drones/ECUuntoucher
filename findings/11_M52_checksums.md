# Bosch M5.2 (M44) checksums

Decoded from the ECU's own check code and reproduced on every clean M5.2 read in
`dumps/`: two 128 KB full reads (EU, USA Z3) and two 16 KB partials. Those hold
**two different programs and three different calibrations** (the Z3 hw40 partial
has the same calibration as the EU full read).

The USA Z3 read includes the low 16 KB (`0x0000-0x3FFF`), which the EU read does
not. That area holds the check routine, 80C196-family code at `0x2D78`, with the
CRC function at `0x2900` and its table at `0x4398`.

## The checksums

CRC = CRC-16, polynomial `0x1021`, not reflected, start 0, no final XOR.
Addresses are file offsets in a 128 KB read; for a 16 KB read subtract `0x8000`.

| Block | Method | Covers | Stored at |
|---|---|---|---|
| Calibration | CRC | `0x8002` to the end address minus 3 | last two bytes before the end address, **big-endian** |
| Data 2 | CRC | the block that follows the calibration | straight after that block, little-endian |
| Program | CRC | the ranges in the header at `0x4006` | `0x4000`, little-endian |
| Descriptor | 16-bit sum of bytes | 24 bytes of the descriptor record | the two bytes after them, big-endian |

| Read | Calibration | Data 2 | Program | Descriptor |
|---|---|---|---|---|
| EU full | `0xAE6E` at `0xA9D6` | `0x8A83` at `0xB970` | `0xB224` | `0x04E3` |
| USA Z3 full | `0xD67C` at `0xA279` | `0x94BD` at `0xB9FA` | `0xD03C` | `0x0445` |
| EU 318ti partial | `0x4FC7` at `0xA9D4` | `0x72CE` at `0xB96E` | not in file | `0x04DB` |
| Z3 hw40 partial | `0xAE6E` at `0xA9D6` | `0x8A83` at `0xB970` | not in file | `0x04E3` |

### Finding the calibration end
The end address differs per calibration. The ECU scans down from `0xBC52` in
16-byte steps for the first record that is all `0xFF`; the record above it is the
current one (`0xBC42` in all four reads). The end address is big-endian at record
offset `0x14`. The descriptor sum covers record offsets `0x00-0x17` and is stored
at `0x18`. The routine runs these checks only if `0xBFFA` holds `A5 5A`.

### Finding Data 2
The program holds start, length and store address as constants (EU code at file
`0x17DC4`, USA at `0x17ABB`). In all four reads the block starts at the calibration
end rounded up to an even address, and its checksum is the last word before the
`0xFF` fill. A 16 KB read has no code in it, so the tool uses that rule there; in a
full read it also requires the code constants to agree.

### Program header, `0x4000`
`[crc LE16] [marker bank] [marker address LE16 at 0x4004] [start, length LE16 at 0x4006]
[calibration start at 0x400A] [start, length] x 4 from 0x400C`

The first range is `0x4002` onward. The other four are the `0xC000-0xFFFF` window
with banks 3, 0, 1, 2 selected in that order, which are file offsets `0xC000`,
`0x10000`, `0x14000` and `0x18000`. One CRC runs through all five.

## What the running program does with the result
At USA `0x17A89` / EU `0x17D92` the program runs these checks and, on a mismatch,
calls a routine with an error number. A calibration-only mismatch is ignored if a
calibration word (`0x851E` USA, `0x84FA` EU) is `0xFFFF`. That routine was not
traced further, so whether the engine still starts is **not known**.

## Limits
- Not run on an ECU: a corrected file has not been flashed yet.
- The descriptor sum is verified but never rewritten. If it is wrong, the end
  address can't be trusted, so the tool refuses to correct the file.
- The low 16 KB in the USA read has its own CRC (`0x2200-0x3FFB`, stored at
  `0x3FFC`, `0x83C1`, matches). The tool does not check it.
- Bytes from `0xBC42` up (descriptor, part numbers, coding) are outside both
  calibration CRCs.

Re-run the check: `python findings/11_M52_checksums_scripts/verify_m52.py`
