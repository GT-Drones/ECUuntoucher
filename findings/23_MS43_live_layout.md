# MS43 live data: which byte is which value

`12 05 0B 03` ("general values") returns a different block on MS42 and MS43. The toolbox had only the
MS42 layout (from `MS420DS0`), so an MS43 such as `7519308` got raw bytes and nothing else.

## Where the layout comes from

The bytecode of `ms430ds0.prg` is not in this repo, only its decoded name list (`findings/06`).
`ms450ds0.prg` is no help: MS45 speaks KWP2000 and has another reply. So the layout is read from the
**DME's own program**, which decides what goes on the wire: the code that builds the `0B 03` reply copies one
RAM byte after another into the send buffer.

| | MS42 `0110C6` (`7500255`) | MS43 `430056` (`7519308`) | MS43 `430069` (`7551615`) |
|---|---|---|---|
| reply builder at file offset | `0x20274` | `0x2573E` | `0x25E86` |
| length byte | `0x26` | `0x2D` | `0x2D` |
| data bytes | 34 | 41 | 41 |
| battery at byte | 20 | 22 | 22 |

The same reading of the MS42 program gives the `MS420DS0` layout back, which confirms the method. `430056` and
`430069` have the same order; only the RAM addresses differ.

## MS43 layout

"Moved" compares with the MS42 position of the same value.

| byte | value (`ms430ds0` name) | scaling | MS42 byte | how it was identified |
|---|---|---|---|---|
| 0-1 | MOTORDREHZAHL | 1 rpm | 0-1 | OBD PID 0C |
| 2 | GESCHWINDIGKEIT | 1 km/h | 2 | OBD PID 0D |
| 3-4 | PWG_WINKEL | 0.00183105° | 3 (1 byte) | compared with `c_pvs_av_*` |
| 5-6 | DKP_WINKEL | 0.00183105° | 4 (1 byte) | OBD PID 11, `c_tps_av_*` |
| 7-8 | LMM_MASSE | 0.25 kg/h | 5-6 | OBD PID 10 |
| 9 | AN_LUFTTEMPERATUR | 0.75x - 48 °C | 7 | `c_tia_*` |
| 10 | MOTORTEMPERATUR | 0.75x - 48 °C | 8 | `c_tco_*` |
| 11 | OEL_TEMPERATUR | 0.79608x - 48 °C | 9 | `c_toil_*` |
| 12 | KUEHLW_AUSL_TEMPERATUR | 0.75x - 48 °C | 10 | `c_tco_ex_*` |
| 13 | ZUENDWINKEL | 72 - 0.375x ° | 11 | OBD PID 0E |
| 14-15 | EINSPRITZZEIT | **0.0053333 ms** | 12-13 (0.004 ms) | clamped to `c_ti_min_iv` |
| 16-17 | LL_INTEGRATOR | 0.0015259 %, **signed** | 14-15 | position; signed arithmetic in the program |
| 18-19 | LL_STELLER_TV | 0.0015259 % | 16-17 | `c_isapwm_*` |
| 20 | VANOS_NW_LAGE_EINLASS | 0.375x + 60 °CRK | not decoded | starts at `c_cam_ini_in` |
| 21 | VANOS_NW_LAGE_AUSLASS | -0.375x - 60 °CRK | not decoded | starts at `c_cam_ini_ex` |
| 22 | KL15 | 0.10196 V | 20 (UBATT) | main relay check, see below; Logger.S calls it battery |
| 23-24 | LAMBDA_INTEGRATOR_1 | 0.5 + x/65536 | 21-22 | OBD PID 06 |
| 25-26 | LAMBDA_INTEGRATOR_2 | 0.5 + x/65536 | 23-24 | OBD PID 08 |
| 27, 28 | LS_VKAT_HEIZUNG_TV_1, _2 | 0.390625 % | 25, 26 | `c_abc_inc_lsh_up`, bank flags |
| 29, 30 | LS_NKAT_HEIZUNG_TV_1, _2 | 0.390625 % | 27, 28 | `c_abc_inc_lsh_down`, bank flags |
| 31-32 | LAST | 0.021195 mg/stroke | 29-30 | OBD PID 04, computed from air mass and rpm |
| 33-34 | K_MW_2 | 0.0000778 V | - | clamped to `c_nl_max`; index 4 = cylinder 2 |
| 35-36 | K_MW_5 | 0.0000778 V | - | clamped to `c_nl_max`; index 1 = cylinder 5 |
| 37 | DREHZAHL_E_LUEFTER_VON_AC | 0.390625 % | 33 | clamped to `c_ecfpwm_min/max` |
| 38-39 | LUFTDRUCK | 0.082921 hPa | - | `c_amp_*` |
| 40 | UBATT | 0.10196 V | - | `c_vb_*`, main relay check, see below |

- `c_...` names and scalings are from the 430056 v1.16 XDF: the program compares or clamps the RAM value with that
  constant, so they share a unit. "OBD PID" means the program's own OBD-II handler converts the same RAM value.
- The knock values are stored in firing order (1-5-3-6-2-4), as the misfire codes per index show
  (`c_dtc_mis_1_2` = P0305, `c_dtc_mis_4_2` = P0302).
- `ms430ds0` lists exactly 28 `..._MWB` values. These 28 use all 41 bytes with none left over.
- Heaters: the fault check on 27 and 28 uses `c_abc_inc_lsh_up` (before the cat), on 29 and 30 `c_abc_inc_lsh_down`
  (after it). 27 and 29 clear flags in the bank 1 lambda status word, 28 and 30 in bank 2's.
- Supplies: the main relay check waits until byte 22's value exceeds `c_v_igk_rly_main_diag` (ignition key voltage),
  then faults the relay if byte 40's value stays too far from it (`c_v_dif_igk_rly_main_max`). So 22 is the
  ignition-switched supply and 40 the battery voltage behind the relay. This follows the firmware; which name
  `ms430ds0` gives each byte could not be checked.

## How the toolbox picks a layout

By the reply's own length: 34 data bytes is MS42, 41 is MS43. For a part number whose battery position is
documented, that must agree too. If the length is unknown or the two disagree, only the raw bytes are shown. A
part number not in the list is decoded by length and the output says so.

## Checked on a real reply

One read from a `7519308` (ignition on, engine off):

`00 00 00 00 00 c0 cc 00 00 00 00 00 00 b0 00 00 00 00 19 9a b0 78 76 80 00 80 00 00 00 00 00 00 00 07 00 07 00 00 2f 61 75`

- 41 data bytes; rpm, speed, air mass, injection time and load all 0.
- Bytes 20 and 21 (`b0`, `78`) equal `c_cam_ini_in` and `c_cam_ini_ex` in the full read of the same DME. The stock
  file has `a0` for the first, so this is that DME's own setting showing up at the predicted byte.
- Air pressure 1006 hPa, supplies 12.03 and 11.93 V, both lambda factors exactly 1.00.
- All four temperatures are raw 0 (-48 °C) and throttle is 90°, which looks like sensors that are not connected.
  Those bytes, the heaters (0) and everything that needs a running engine are therefore not confirmed by this read.

`python findings/23_MS43_live_layout_scripts/verify_live_layout.py` repeats the check on the reads in `dumps/`
and compares the page with `ecutool.py`.
