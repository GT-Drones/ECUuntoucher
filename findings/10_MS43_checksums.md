# MS43 checksums (software 430069) — empirically pinned

All values below were derived from **13 stock MS43 430069 reads** (512 KB each;
M54B22/25/30, E39/E46/E53) and verified to reproduce every stored checksum on
all 13 files. Nothing here is from a datasheet; it is measured.

## Three CRC16 checksums

- **Algorithm:** CRC-16, polynomial 0x8005 *reflected* (table built from 0xA001),
  reflected in and out, **no final XOR**, stored little-endian.
- **Per-block init (start) value** — all three are ASCII pairs, like MS42:

  | Block | Checksum stored at | Init | ASCII | Range table |
  |-------|--------------------|------|-------|-------------|
  | Boot | `0x3C24` | `0x2D2D` | `"--"` | in file at `0x3C24` |
  | Program | `0x6FDE0` | `0x3030` | `"00"` | in file at `0x6FDE0` |
  | Calibration | `0x73FE0` | `0x3936` | `"96"` | in file at `0x73FE0` |

- **Range table layout** (same as MS42): at the checksum address,
  `[crc LE16][count LE16]` then `count × [start LE32][end LE32]`.
- **Address mapping:** the **Program** table stores *ECU* addresses
  (`0x90000`–`0xEEFFF`); map each into the 512 KB image with `& 0x7FFFF`
  (e.g. `0x90000 → 0x10000`). Boot and Calibration tables already hold direct
  file offsets, so the mask is a no-op for them. Applying `& 0x7FFFF` to all
  three is therefore always safe.
- The CRC is computed over the bytes in the block's own range table, in table
  order, seeded with the init value. Verified: the computed CRC equals the
  stored CRC for Boot, Program **and** Calibration on all 13 bins.

Example (bin `080e1091…M54B25`): Boot stored `0xC6D5`, Program `0x727E`,
Calibration `0xC2F1` — all reproduced.

## Two 32-bit addition checksums (`_mon`, system monitoring)

- **Stored at:** Program `0x6FDAE`, Calibration `0x72FFC` (both 4 bytes, LE,
  surrounded by `0xFF` padding).
- The calibration one lies **inside** the calibration CRC range
  (`[0x70000,0x72FFF]`); the program one sits in the un-CRC'd metadata zone
  (`0x6F000`–`0x6FFFF`, alongside the CRC range tables and a pointer table at
  `0x6FDC0`).
- These are **not** a simple contiguous sum. Exhaustive testing against the 13
  bins (every contiguous region, both word sizes, both endiannesses, and the
  two's-complement / init-seeded variants) found **no** contiguous range that
  reproduces the stored values with a fixed rule. The structure — a pointer
  table at `0x6FDC0` referencing scattered parameters — matches a sum over a
  *pointer-referenced `_mon` parameter set*, which cannot be reconstructed from
  static images alone without the parameter map.
- The whole **program section** (`0x10000`–`0x6F000`) is **byte-identical**
  across all 13 bins, so the program `_mon` addition never changes under
  calibration tuning.

### Why the tool preserves, not recomputes, the additions

Normal map tuning edits calibration map cells, which the three CRC16 cover; the
tool recomputes those and the file is valid. The `_mon` additions only change if
you edit the monitoring parameters themselves — uncommon in tuning. Because the
exact summed set is not safely known, the page and `ecutool.py`:

1. recompute and correct the three CRC16 (proven), and
2. **preserve** the two addition checksums as stored, warning if the edit
   touched `_mon` data — in which case correct them with a bench-verified tool.

Fabricating an addition value from an unproven rule could brick the ECU
(no-start), which is exactly what this project refuses to risk.

## Scripts

`10_MS43_checksums_scripts/ms43crc.py` (seed finder via CRC linearity — 17
passes, not 65536), `ms43final.py` (verification of all three seeds +
containment checks), and `verify_page_logic.js` (the page's own functions re-run
on all 13 bins) reproduce these results. Point them at a folder of stock 430069
reads.
