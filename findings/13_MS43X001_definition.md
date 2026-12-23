# MS43X001 map definition

MS43X001 is the community custom firmware from
[ms4x-net/MS43X-Custom-Firmware](https://github.com/ms4x-net/MS43X-Custom-Firmware)
(GPL-3.0), built on stock 430069. `xdf/MS43X001_64kb.xdf.gz` is its 64 KB
definition with two corrections. It was checked against the five release bins
(October 2025) and against stock 430069 with the ms4x-net v1.16 definition.
Addresses below are offsets into the 64 KB calibration (add `0x70000` for a
512 KB file).

## Corrections to the published definition

| Entry | Published | Here | Why |
|---|---|---|---|
| `ldp_toil__toil_pl_mres` | `0x46FC` | `0x49D2` | `0x46FC` is a 12-point pedal axis. At `0x49D2` is a 5-point table with the stock oil temperature values, 10 to 90 °C. This is the temperature axis of `ip_toil_pl_mres__toil__fac_pvs_mdres_pl`. |
| `ldpm_map_1` | `0x5252`, 8 points | removed | A stock leftover that no map uses. MS43X001 stores the flex fuel sensor axis `ldp_ff__v_ff` there, so editing this entry would damage it. |

`13_MS43X001_definition_scripts/fix_ms43x001_xdf.py` rebuilds the file from the
published one.

## What was checked

- **Axis tables.** MS43 stores the number of points just before each axis. That
  number matches the definition for 615 of 615 axis entries. Before the
  corrections the two entries above were the only mismatches.
- **Maps shared with stock.** Most common entries hold the same bytes as the
  stock bin for the same car (E46 M54B30 EU4). MS43X001 stores engine load at
  half the stock resolution with a doubled factor, and pressures in kPa instead
  of hPa, so those read the same physical value.
- **All entries.** Every table, constant and switch decodes in the page, and
  every linked axis runs in order.

## Values to treat with care

These load entries kept the stock bytes while their factor doubled, so they read
twice the stock value. Either the calibration was not rescaled or the change is
intended; the bins alone can't settle it. The definition is left as published.

`c_maf_min_int_cdn_tia_plaus`, `ldp_maf_mes__ip_load_clc`, `id_maf_mon2__idx`,
`ldp_maf__iga_ref_mon2`, `ldp_maf__tqi_ref_mon2`

## Calibration checksum start value

The calibration CRC16 starts from the last two characters of the software ID:

| Software | Start value | Characters |
|---|---|---|
| MS43 430069 | `0x3936` | `69` |
| MS43X001 | `0x3130` | `01` |
| MS42 0110C6 | `0x3643` | `C6` |

With `0x3130` the stored calibration CRC is reproduced on all five MS43X001 bins.
The page and `ecutool.py` used `0x3936` for every MS43 before this, so an
MS43X001 file they saved has a wrong calibration checksum. Open it in the
current version and use "Fix calibration checksum". For other MS43 versions the
rule is applied but has not been checked against a real file.
