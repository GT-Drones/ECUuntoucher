# MS43 fault memory: how the reply is framed and what the numbers mean

`ms430ds0.prg` is not in this repo, so both answers are read from the **DME's own program** (`430056`, `7519308`)
and checked against a real read of a bench ECU.

## `12 05 04 NN`: NN is a start position, not a page

The reply builder is at file `0x23FE0` (430056).

| NN | reply payload |
|---|---|
| 0 | number of stored faults, then 4 more bytes (two 16-bit counters, meaning not worked out) |
| 1 or more | number of stored faults, then the records from number NN onwards, 10 bytes each, up to 12 |
| above the number of faults | the count byte and one `00` |

The toolbox took the count for a number of pages, so it asked for NN = 1 to 13 and printed one list of 13 faults 13
times, each time one shorter. Asking only for NN = 1 is not right either: 12 records fit, so the 13th would be lost.
It now asks for NN = 1, then for the first record it does not have yet (here NN = 13), until it has them all.
The MS42 program (`0110C6`, file `0x1C71C`) has the same code.

## The record

| byte | meaning |
|---|---|
| 0 | fault location number |
| 1 | bits 0-3 fault type; bit 4 copied from the fault table; bit 5 stored; bit 6 present now; bit 7 has been absent since it was stored |
| 2 | how often it occurred (stops at 255) |
| 3 | set to 40 (`28`) at each occurrence |
| 4-7 | four values saved when the fault was stored; which four depends on the fault |
| 8-9 | a 16-bit counter saved at the same time, meaning not worked out |

The OBD-II handler (file `0x147A6`) picks the P-code by the fault type bit, so bit 0 goes with `c_dtc_..._0`, up to
bit 3 with `c_dtc_..._3`. For wired sensors and actuators those codes are "high", "low", "open circuit", "implausible".

## The fault table

File `0x6CF9A` in 430056: 154 entries of 22 bytes. Each has the number (low byte of the first word), pointers to four
P-codes in the calibration, pointers to the four saved values, and a function pointer. The P-code addresses are the
`c_dtc_...` constants of the v1.16 XDF, which names every fault. The low bytes are all different.

- 430069 (file `0x6D08E`, 162 entries) uses the same number for the same fault for all 154, checked on 13 stock
  reads, and adds eight (13, 15, 16, 17, 63, 64, 139, 141). Many **P-codes** differ, so the tools show them for `7519308` only.
- The names in the tools are our wording. A public MS41/MS42/MS43 list agrees on the numbers in the capture below.
- **Number 0** is not in the stock table. The tuned 430056 files have entry 80 (number 128, "no signal from the
  immobiliser", `c_dtc_tout_imob`) overwritten with zeros, as part of an EWS delete. The check still runs, so it is stored as 0.

## The capture (7519308, bench)

| no. | fault | type | P-code | seen |
|---|---|---|---|---|
| 69 | Fuel pump relay | low | P0231 | 1 |
| 115 | Throttle adaptation | conditions not met | P1632 | 5 |
| 68 | Tank venting valve | open | P0444 | 1 |
| 0 (128) | No signal from the immobiliser | - | P1661 in stock | 4 |
| 112 | Throttle position sensor 1 | high | P0123 | 1 |
| 113 | Throttle position sensor 2 | low | P0222 | 1 |
| 53 | Idle valve, opening coil | open | P1508 | 1 |
| 27 | Idle valve, closing coil | open | P1504 | 1 |
| 21 | Intake VANOS valve | open | P1525 | 1 |
| 19 | Exhaust VANOS valve | open | P1531 | 1 |
| 125 | Electric cooling fan | - | P0480 | 1 |
| 124 | DISA valve | low | P1512 | 1 |
| 123 | Map-controlled thermostat heater | low | P1619 | 1 |

Saved battery voltage (`FBD5`, 0.10196 V per count, findings/23): 7.7 V for 69 and 7.2 V for 115, against 11.7 to 11.9 V for
19, 21, 123, 124 and 125.

`python findings/24_MS43_fault_memory_scripts/verify_faults.py` rebuilds all 14 captured replies from the 13 records,
compares the table with the firmware, and compares the page with `ecutool.py`.
