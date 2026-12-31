# MS41 live data: which byte is which value

`12 05 0B 03 1F` works on the MS41 too. The reply is 29 bytes long (`12 1D A0`, 25 data bytes, checksum), so its
length tells it apart from MS42 (34 data bytes), MS43 (41) and M5.2 (54).

## Layout

The order is read from the code that builds the reply, in three MS41 programs. It is the same in all three; only a few
RAM addresses move.

| data byte | RAM (1406464) | value | scaling |
|---|---|---|---|
| 0-1 | `FC3A` | engine speed | 1 rpm |
| 2 | `F19A` | road speed | 1 km/h |
| 3 | `E8D7` | throttle sensor | 0.47°, about 18° when closed |
| 4-5 | `FC52` | load | 0.021195 mg/stroke |
| 6 | `E9EF` | intake air sensor | raw voltage, see below |
| 7 | `F691` | coolant sensor | raw voltage, see below |
| 8 | `E989` | ignition angle | 0.373x - 23.6° |
| 9-10 | `EF7E` | injection time | 0.00534 ms |
| 11-12 | `E8FC` | idle controller term | 0.00153 % |
| 13-14 | `E904` | idle valve duty | 0.00153 % |
| 15 | `FC9C` | VANOS angle | 0.3745° |
| 16 | `FA9C` | battery, converter value / 4 | 0.10196 V |
| 17-18, 19-20 | `F01E`, `F0CA` | lambda integrators, bank 1 and 2 | 0.5 + x/65536 |
| 21-24 | `F189` `F191` `F064` `F110` | lambda heaters | 0.390625 % |

Names and scalings come from [jjshoots/e36cli](https://github.com/jjshoots/e36cli) (`research/`), which collects the
RomRaider forum's work. Its RAM addresses for load, injection time, ignition and both integrators agree with the code
here. Bytes 13-14 are listed there as unknown; "idle valve duty" is my reading, because the MS42 sends the controller
term and then the valve duty in the same place, and the logged values (42 to 53 %) fit.

## The temperatures are not degrees

Bytes 6 and 7 carry the sensor voltage, which falls as it gets hotter. The usual straight-line formula
(`108 - 0.45x` for coolant) can never show more than 108 °C and reads low on a hot engine. The ECU itself uses a table,
`ip_tco__v_tco` and `ip_tia__v_tia`, and so does the display:

| coolant byte | straight line | the ECU's table |
|---|---|---|
| 65 (idle) | 78.8 °C | 80.8 °C |
| 51 (2000 rpm) | 85.1 °C | 91.2 °C |
| 31 | 94.1 °C | 111.2 °C |

So the display can show several degrees more than INPA. The tables are the same in 1406464, 1430144, 1432402 and an
MS41.0 calibration.

## Checked

- `findings/25_MS41_live_layout_scripts/verify_ms41_live.py` repeats the check on full reads of 1406464 (from
  [OpenMS41/pyms41](https://github.com/OpenMS41/pyms41)), 1430144 and 1432402
  ([ms4x-net/alpina](https://github.com/ms4x-net/alpina)).
- Published replies from a running MS41 decode to sensible values: 703 rpm at idle, 1987 rpm with 21° ignition, 13 V.

**Not checked:** a full MS41.0 program, so its order is assumed to be the same. For 1429373 (an MS41.0), e36cli found the
ignition byte stuck at one value. Nothing here has run on our own MS41.
