# Siemens MS45 checksums and map definition

MS45.0 / MS45.1 is the PowerPC (Freescale MPC5xx) DME on the late M54 and early
N52 (E46, E60, E83, E85/E86). Unlike the C167 families (MS41/42/43) it keeps its
**program** in the MPC's internal flash (a separate 448 KiB image) and its
**calibration + boot + maps** in an external 1 MiB flash. The part this toolbox
touches is the calibration region, which is what a tuner edits and what the open
MS45 flasher writes.

Addresses below are offsets into the **calibration region**: that is a 116 KiB
(`0x1D000`) partial read on its own, or the `0x40000..0x5CFFF` window of a 1 MiB
full read. The scheme was **derived from the firmware** and checked here on real
reads; it was not carried over from MS42/MS43.

## Checked on
34 well-formed reads across two software families, plus one matched
full-flash + MPC pair:

| Family | Reads | CRC-32 | MO3 |
|---|---|---|---|
| `4570LO00S` (MS45.1, E46 330i ZHP) | 32 | 30/30 stock OK | 32/32 OK |
| `4560BN00S` (MS45.0, E60 523/525i) | 2 | 2/2 OK | 2/2 OK |

The two `4570LO00S` files that fail are edited tunes whose CRC-32 was left stale
after a calibration change (their MO3 pair and layout are still valid) — exactly
the case the corrector exists to fix. Two E60 `MS45.bin` dumps with a garbled
header do not parse and are reported, not corrected.

Sources for the scheme (three independent implementations, cross-checked):
terraphantm/MS45-Flasher (`Checksums_Signatures.cs`), dader34/ms45-emu
(`ms45emu/checksums.py`), temoprime-dev/torquex (`MS45/tools/checksums.py`), and
the ms4x.net "Siemens MS45" checksum note. Reads came from aybGhzz/BMW_ECUs,
shariarpapon/ms45.1-tuning and rkneeshaw/MS45.1-ESS-TS2; none are bundled here.

## The two calibration checksums

### 1. CRC-32/MPEG-2 (primary)
| | |
|---|---|
| Polynomial | `0x04C11DB7` |
| Init | `0xFFFFFFFF` |
| Reflection | none (refin/refout off) |
| XOR-out | `0x00000000` |
| Covers | calibration `0x200..0x1CFFF` |
| Stored | calibration `0x100`, **big-endian** u32 |

Reference vector: `crc32_mpeg2(b"123456789") == 0x0376E6E7`. The descriptor at
`0x104` (`00 00 00 01 | FF E4 02 00 | FF E5 CF FF`) is the ECU's own copy of that
range (count 1, `0xFFE40200..0xFFE5CFFF`); the toolbox uses the fixed range and
checks the descriptor matches.

### 2. MO3 code sum (secondary)
| | |
|---|---|
| Kind | 64-bit additive sum of big-endian 32-bit words |
| Seed | `0x0123456789ABCDEF` |
| Covers | calibration `0x240..0x7C7` (354 words) |
| Stored | `high`,`low` as two big-endian u32, at a **per-family** offset |
| Switch | the byte `0x1D` before the pair; `0xA5` turns the ECU's check off |

The storage offset moves with the software family (the range `0x240..0x7C8` does
not). The table below is from torquex's survey of 239 reads and was reproduced
here by locating the computed pair in each file:

| Family | MO3 at | Family | MO3 at |
|---|---|---|---|
| `4560BL00S` | `0x587C` | `4570LL00S` | `0x5A80` |
| `4560BL30S` | `0x589C` | `4570LL30S` | `0x5AA4` |
| `4560BM00S` | `0x5780` | `4570LM00S` | `0x5714` |
| `4560BN00S` | `0x57AC` | `4570LN00S` | `0x5740` |
| `4560BO00S` | `0x5820` | `4570LO00S` | `0x57DC` |

Order of correction matters: the CRC-32 range **includes** the MO3 storage word,
so write the MO3 pair first, then recompute the CRC-32.

## What is NOT recomputed

- **RSA signature, calibration `0x174..0x1B3`** (16 words). Signed over
  `0x40200..0x5CFFF`, so any map edit invalidates it, and it cannot be
  regenerated without BMW's private key. It is not a checksum and is never
  touched. A corrected file is therefore only valid on flash paths that do **not**
  verify the signature — which is what the open MS45 flasher and WinKFP-style
  paths do. This is stated in the page's warnings.
- **Program CRC / ROM-test sum / boot CRC.** These live in the program region and
  the boot sector, not the calibration, so a calibration edit leaves them valid.
  The scheme is verified here (see the script's `--program` mode, confirmed on the
  `WD25639_0044570` full + MPC pair: program CRC `072EABB4` at `0x60000`/`0x60340`,
  ROM-test `012357D732EBC036` at `0x60600`, boot CRC `8E2696F7`), but it is **not**
  wired into the single-file corrector: the program CRC needs the separate 448 KiB
  MPC image, which the page never loads alongside the external flash.

## Map definition (calibration-scoped)
`tools/ms45_maps.json` + `tools/build_ms45_xdf.py` build
`xdf/MS45_4570LO00S_ZHP.xdf.gz`, a small **own-authored** definition for the ZHP
(`4570LO00S`) calibration. Each table is verified the same way as the MS41/BMS46
definitions: its values decode to a physically sane range and its breakpoint axes
rise monotonically across the real `4570LO00S` reads (32 for the scalars, 27 of
them full enough for the axis checks).

| Table | Cal addr | Shape | Decoded across the reads |
|---|---|---|---|
| Vehicle-speed limiter | `0x5F44` | u16, `x/125` km/h | 205.8 stock, 249.9 delimited |
| Vehicle-speed limiter 2 | `0x5F46` | u16, `x/125` km/h | tracks limiter 1 |
| RPM limiter map | `0x60D4` | 6×9 u16 rpm | 6520 stock, up to 6900 raised |
| Ignition base (spark advance) | `0xAD4C` | 20×16 u8, `0.375x−35.625` °CRK | −18.8 … 41.6 °CRK; load + rpm axes rise |
| Intake VANOS target | `0x1DD9` | 6×6 u8, `0.375x+60` °CRK | 104 … 126 °CRK; axes rise |
| Exhaust VANOS target | `0x1DA5` | 6×6 u8, `−0.375x−40` °CRK | −105 … −97 °CRK; axes rise |

Addresses and scalings come from the zarboz community ZHP definition and the MS4X
Dev Group `457LO02S` A2L-derived definition; they are **re-verified here, not
redistributed**. Addresses are in calibration space; the page rebases `+0x40000`
for a 1 MiB read. The other MS45 software families (e.g. `4560BN00S` on the E60)
do not share these addresses, and no community definition or sufficient reads were
available to build one, so only `4570LO00S` is covered. A comprehensive table set
would mean redistributing the unlicensed A2L XDFs — see ms4x.net for those.

## Re-run
```
python findings/17_MS45_checksums_scripts/verify_ms45.py FILE.bin ...
python findings/17_MS45_checksums_scripts/verify_ms45.py --program FLASH_FULL.bin MPC.bin
python tools/build_ms45_xdf.py        # rebuild the definition
```
