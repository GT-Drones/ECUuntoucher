# Wireless live display for the MS43

A small unit plugs into the OBD socket, reads the engine computer over the K-line, and sends the values over encrypted Bluetooth to a separate screen. No phone, router or laptop.

**Status:** the firmware compiles for both boards and passes a test against a simulated ECU. The board has not been made, and nothing here has run on a real ECU yet.

![Screens, drawn with made-up driving values](screens.png)

| | OBD unit | Screen |
|---|---|---|
| Board | Seeed XIAO ESP32C3 | Sunton ESP32-8048S050C: 5 inch, 800x480, capacitive touch (the last C matters) |
| Extra parts | the circuit board below | none, it comes complete |
| Power | OBD pin 16 | 5 V through its own USB-C port, from a fuse tap and a 12 V to 5 V converter ([wiring](screen_power_wiring.pdf)) |
| Radio | Bluetooth Low Energy, accepts one paired screen | Bluetooth Low Energy |

## Circuit

![Schematic](obd_unit_schematic.png)

[PDF](obd_unit_schematic.pdf), [KiCad file](kicad/obd_unit.kicad_sch) (made by `tools/build_live_display_schematic.py`).

| Ref | Part | Why |
|---|---|---|
| J1 | 4-wire cable to a male OBD-II plug | pin 16 battery, 7 K-line, 4 and 5 ground |
| F1 | Littelfuse 1812L050/60, resettable, 0.5 A | a fault can't heat the wiring |
| D1 | SMBJ22A | clamps spikes to 35.5 V, just inside U1's 36 V limit |
| D2 | SS16 | survives a reversed plug |
| C1 | 47 µF 50 V | steadies the supply |
| C2, C4, C5, C6 | 100 nF 50 V | |
| U1 | Traco TSR 1-2450 | 6.5-36 V in, 5 V out |
| C3 | 22 µF 16 V | radio current peaks |
| D3 | SS14 | keeps USB power out of U1 |
| U2 | ST L9637D | turns the 12 V K-line into 3.3 V signals |
| R1 | 510 Ω, 0.75 W | K-line pull-up |
| R2, R4 / R3 | 10 kΩ / 100 kΩ | R3 and R4 measure the supply |
| R5, D4 | 1 kΩ, green LED | steady: live data. Blinking: no ECU |
| U3 | Seeed XIAO ESP32C3 with its antenna, on two 7-way 2.54 mm sockets | |

U3 pins, by the names printed on it: `5V` from the diode D3, `GND`, `3V3` to U2 pin 3 and R2, `D2` from U2 pin 1, `D3` to U2 pin 4, `D1` from the R3/R4 divider, `D10` to R5.

## Order the board

![Board, front and back](obd_unit_board.png)

80 x 34 mm, two layers. The files are in [`order/`](order), made and checked by `tools/build_live_display_pcb.py`.

1. Upload `obd_unit_gerbers.zip` to a board maker. The usual defaults fit: 2 layers, 1.6 mm, 1 oz copper.
2. To have the small parts fitted, also choose assembly on the **top** side and upload `obd_unit_bom.csv` and `obd_unit_placement.csv`. Match each part to one in stock.
3. **Check the placement preview before paying.** Makers count rotation differently, so a part can come up turned. On the board, the band of D1, D2 and D3, the + of C1, and pin 1 of U2 must sit at the printed mark.
4. Solder the last parts yourself: U1, the two sockets for U3, and the cable. J1's pads carry the OBD pin numbers. Hold the cable with a tie through the two holes beside them.
5. Push U3 in with its USB socket at the board edge marked USB.

Order the minimum quantity first, and pass test 1 below before you use one in a car.

## Load the firmware

Everything is in [`firmware/live_display`](../../firmware/live_display). It is one sketch for both boards; the board you select decides which half is built.

1. Arduino IDE, Boards Manager: install **esp32 by Espressif, version 2.0.17**, the generation this was compiled with. The code allows for 3.x, but that is untested.
2. Library Manager: install **LovyanGFX** and **NimBLE-Arduino** (version 2).
3. Open `live_display.ino`. For the OBD unit choose **XIAO_ESP32C3** and upload. For the screen choose **ESP32S3 Dev Module**, set Flash Size to **16MB** and PSRAM to **OPI PSRAM**, and upload.
4. If the screen stays black, check the PSRAM setting first.

With PlatformIO instead: `pio run -e obd -t upload` and `pio run -e screen -t upload`.

## Power the screen

![Fuse tap wiring](screen_power_wiring.png)

Use a fuse that is only live with the key on, so that the screen can't drain the battery. The converter is a ready-made part sold for hard-wiring dash cams: 12 V in, 5 V 3 A out, USB-C plug.

## Pair the two units

Do this once. The OBD unit's green light flickers, then blinks a six-digit code; type it on the screen. The code is also printed on the XIAO's USB serial port. After that they connect by themselves, usually a few seconds after power-up.

To use a different screen, hold the BOOT button on the XIAO for 3 seconds, and it blinks a new code. On a screen that should forget its OBD unit, tap **Pair again** twice on the "No signal" page. If you re-pair the same two units, do both.

## How the link is secured

- **Encryption:** Bluetooth LE Secure Connections with a 128-bit AES key. The two units agree on the key during pairing, and it is never sent over the air. The older, crackable way of pairing is refused.
- **Pairing code:** random, new at every power-up until a screen is paired, and good for one try. After five failed tries the unit stops until it is plugged in again. You have to see the light to pair.
- **One screen only:** once paired, the OBD unit accepts connections only from that screen, and it sends nothing until the link is encrypted and the screen has proved it holds the key.
- **Read only:** the link has one value and it can't be written. Even a paired device can't send anything to the car.
- **What it doesn't stop:** someone nearby can jam the signal, or, by imitating the screen's address, make you pair again. Someone who takes a unit can read the key out of its memory; if one goes missing, reset the other.

The security comes from the NimBLE library. The settings are in `radio_obd.h` and `radio_screen.h`.

## Test in this order

1. **No car:** power the unit from a 12 V supply at pins 16 and 4, with the XIAO **not fitted**. Limit the supply to 0.2 A if it can. Expect 5 V at C3 and about 12 V on pin 7. Then fit the XIAO and pair the screen.
2. **Bench ECU:** use the bench harness in `BENCH_TEST_MS43.md`, with the OBD unit in place of the cable. The screen should show the part number and about 12 V. Temperatures show `--` when no sensors are connected.
3. **Car, ignition on, engine off:** on a cold engine, coolant, oil and intake temperature should all be near air temperature. Pedal and throttle should move with your foot.
4. **Warm idle:** compare rpm and coolant with the dash. Only trust the red warnings after this.

Don't use another diagnostic tool at the same time: both would talk on the same wire. If the car still has the round 20-pin socket under the bonnet, leave its cap on, because the OBD socket may not reach the engine computer without it.

Mount the screen where it doesn't block your view or an airbag, and use the touch buttons only when parked.

| Screen says | Look at |
|---|---|
| No signal | OBD unit unpowered or asleep (replug it), or its antenna is missing |
| Pair, after it worked before | the OBD unit was reset. Type the code it blinks |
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

The three tabs along the bottom change the page. **Dim** lowers the brightness for night driving.

## Safety and battery drain

- The firmware can send only two frames: "who are you" and "general values". Both only read. The test fails if anything else is sent. Nothing received over Bluetooth is passed on.
- Pin 16 is always live. After five minutes without an ECU the unit sleeps, and wakes when the supply passes 13.2 V, which means the engine is running. To see values with the engine off after that, replug it.
- Sleep current should be roughly 2 mA. That is an estimate, so measure yours, and unplug the unit if the car stands for weeks.

## Check the code on a PC

`g++ -std=c++17 -o live_test firmware/live_display/test/test.cpp && ./live_test .`
