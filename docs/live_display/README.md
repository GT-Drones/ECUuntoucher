# Wireless live display for the MS43

A small unit plugs into the OBD socket, reads the engine computer over the K-line, and sends the values by radio to a separate screen. No phone, router or laptop.

**Status:** the firmware compiles for both boards and passes a test against a simulated ECU. The circuit has not been built, and nothing here has run on a real ECU yet.

![Screens, drawn with made-up driving values](screens.png)

| | OBD unit | Screen |
|---|---|---|
| Board | Seeed XIAO ESP32C3 | ESP32-2432S028R ("cheap yellow display", 2.8 inch) |
| Extra parts | the circuit below | none |
| Power | OBD pin 16 | any USB socket or charger, through its own USB port |
| Radio | ESP-NOW broadcast, channel 1 | same |

## Circuit

![Schematic](obd_unit_schematic.png)

[PDF](obd_unit_schematic.pdf), [KiCad file](kicad/obd_unit.kicad_sch) (made by `tools/build_live_display_schematic.py`).

| Ref | Part | Why | Easier to solder by hand |
|---|---|---|---|
| J1 | OBD-II plug, male, 16 pin, with housing | pins 4 and 5 ground, 7 K-line, 16 battery | |
| F1 | resettable fuse, 0.5 A hold, 60 V | a fault can't heat the wiring | |
| D1 | SMBJ22A | clamps spikes to 35.5 V, just inside U1's 36 V limit | P6KE24A |
| D2 | SS36 | survives a reversed plug | SB360 |
| C1 | 47 µF 50 V electrolytic | steadies the supply | |
| C2, C4 | 100 nF 50 V | C4 goes right beside U2 | |
| U1 | Traco TSR 1-2450 | 6.5-36 V in, 5 V out | already through-hole |
| C3 | 22 µF 10 V | radio current peaks | |
| D3 | SS14 | keeps USB power out of U1 | 1N5819 |
| U2 | ST L9637D (SO-8) | turns the 12 V K-line into 3.3 V signals | on an SO-8 to DIP adapter |
| R1 | 510 Ω, 0.5 W | K-line pull-up. A 0.25 W part would overheat | already through-hole |
| R2, R4 | 10 kΩ | | |
| R3 | 100 kΩ | with R4, measures the supply | |
| R5, D4 | 1 kΩ, green LED | status light | |
| C5, C6 | 100 nF | C5 goes right beside U2 | |
| U3 | Seeed XIAO ESP32C3 with its antenna | | |

U3 pins, by the names printed on it: `5V` from the diode D3, `GND`, `3V3` to U2 pin 3 and R2, `D2` from U2 pin 1, `D3` to U2 pin 4, `D1` from the R3/R4 divider, `D10` to R5.

## Load the firmware

Everything is in [`firmware/live_display`](../../firmware/live_display). It is one sketch for both boards; the board you select decides which half is built.

1. Arduino IDE, Boards Manager: install **esp32 by Espressif, version 2.0.17**, the generation this was compiled with. The code allows for 3.x, but that is untested.
2. Library Manager: install **LovyanGFX**.
3. Open `live_display.ino`. For the OBD unit choose **XIAO_ESP32C3** and upload. For the screen choose **ESP32 Dev Module** and upload.
4. If the screen's colours or directions are wrong, set `CYD_ST7789` to 1 and upload again. Some of these screens have a different display chip.

With PlatformIO instead: `pio run -e obd -t upload` and `pio run -e screen -t upload`.

## Test in this order

1. **No car:** power the unit from a 12 V supply at pins 16 and 4, with the XIAO **not fitted**. Expect 5 V after U1 and about 12 V on pin 7. Then fit the XIAO.
2. **Bench ECU:** use the bench harness in `BENCH_TEST_MS43.md`, with the OBD unit in place of the cable. The screen should show the part number and about 12 V. Temperatures show `--` when no sensors are connected.
3. **Car, ignition on, engine off:** on a cold engine, coolant, oil and intake temperature should all be near air temperature. Pedal and throttle should move with your foot.
4. **Warm idle:** compare rpm and coolant with the dash. Only trust the red warnings after this.

Don't use another diagnostic tool at the same time: both would talk on the same wire. If the car still has the round 20-pin socket under the bonnet, leave its cap on, because the OBD socket may not reach the engine computer without it.

Mount the screen where it doesn't block your view or an airbag, and change pages only when parked.

| Screen says | Look at |
|---|---|
| No signal | OBD unit unpowered, or its antenna is missing |
| Ignition off? | ignition, pin 7, the round socket's cap |
| K-line fault | the unit can't hear itself: U2, R1, or pin 7 shorted |
| Not an MS43 | another ECU family. Its values sit elsewhere, so nothing is shown |
| Bad data | another tester on the line, or a poor connection |

## Where the values and limits come from

- **Live values** come from the DS2 request `12 05 0B 03 1F`, the one the toolbox uses. Byte positions and scales are in [findings/23](../../findings/23_MS43_live_layout.md). At 9600 baud, the wire itself limits updates to about 15 a second; expect around 10.
- **The XDF** describes tables in the flash, not live values. So it supplies the limits: `tools/live_display_limits.py` uses it to read the rev limiter and coolant target out of your own tune. After a new tune, run it and upload the screen again:

  `python tools/live_display_limits.py MY_READ.bin --write` (add `--at` for an automatic)

- The values now in `limits.h` are from the MS43 430056 performance tune, manual gearbox: soft limiter 6688 rpm, and a coolant warning at 111 °C, 12 °C above the highest target in the tune. The rpm number turns amber 800 rpm before the limiter and red 200 rpm before it.
- The oil warning (130 °C) and low battery warning (12.0 V) are chosen by hand in `ui.h`, not taken from the tune.

## Safety and battery drain

- The firmware can send only two frames: "who are you" and "general values". Both only read. The test fails if anything else is sent. The OBD unit ignores all radio traffic.
- The radio is not encrypted, so someone nearby with the same firmware could read your values.
- Pin 16 is always live. After five minutes without an ECU the unit sleeps, and wakes when the supply passes 13.2 V, which means the engine is running. To see values with the engine off after that, replug it.
- Sleep current should be roughly 2 mA. That is an estimate, so measure yours, and unplug the unit if the car stands for weeks.

## Check the code on a PC

`g++ -std=c++17 -o live_test firmware/live_display/test/test.cpp && ./live_test .`
