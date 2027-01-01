# Wireless live display for the MS41, MS42, MS43 and M5.2

A small unit plugs into the OBD socket, reads the engine computer over the K-line, and sends the values over encrypted Bluetooth to a separate screen. No phone, router or laptop.

**Status:** the firmware compiles for both boards and passes a test against a simulated ECU. The boards have not been made, and nothing here has run on a real ECU yet.

![Screens, drawn with made-up driving values](screens.png)

The OBD unit has its own small black and white screen, one line of six characters:

![Small screen](small_screen.png)

| | OBD unit | Screen |
|---|---|---|
| Board | Seeed XIAO ESP32C3 | Sunton ESP32-8048S050C: 5 inch, 800x480, capacitive touch (the last C matters) |
| Extra parts | the OBD unit board, and a 0.91 inch 128x32 OLED (SSD1306, I2C, 4 pins) | the 12 V input board |
| Power | OBD pin 16 | the car's 12 V from a fuse tap, turned into 5 V by the input board ([wiring](screen_power_wiring.pdf)) |
| Radio | Bluetooth Low Energy, accepts one paired screen | Bluetooth Low Energy |

## Which cars

The same boards and firmware work out by themselves which of these four they are plugged into, from the length of the ECU's reply:

| ECU | Shows | Doesn't send |
|---|---|---|
| MS41 | rpm, speed, coolant, intake air, battery, load, throttle, ignition, injection, idle valve, cam, both fuel trims | oil temperature, air mass |
| MS42 | all of the MS41's, plus oil, radiator, air mass and pedal | (the cam bytes aren't decoded yet) |
| MS43 | everything | |
| M5.2 | rpm in steps of 40, throttle, load, intake air, coolant, battery | speed and the rest aren't decoded yet |

A value the ECU doesn't send shows `--` on the first page and is left out of the others.

![The other ECUs](screens_ecus.png)

- **Cars with the round 20-pin socket under the bonnet:** many E36, early E39 and early Z3 cars have no 16-pin OBD socket, or one that isn't wired to the engine computer for this. Use a BMW 20-pin to 16-pin adapter that connects K-line, 12 V and ground. Check with a meter that the adapter's pin 16 has 12 V and pins 4 and 5 are ground before plugging the unit in.
- **MS41 coolant** can read a few degrees above INPA. INPA's straight-line conversion reads low on a hot engine; the display uses the ECU's own sensor table ([findings/25](../../findings/25_MS41_live_layout.md)).
- **Rev limits:** MS43 comes from your tune. MS41 (6496) and MS42 (6528) are from stock manual files, and M5.2 (6200) is chosen by hand. Change them in `ecus.h`. The 111 °C coolant warning is used for all four.

## OBD unit circuit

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
| J2 | 0.91 inch OLED, 128x32, SSD1306, address 0x3C, about 38 x 12 mm | shows the pairing code, faults, rpm, coolant and battery |

U3 pins, by the names printed on it: `5V` from the diode D3, `GND`, `3V3` to U2 pin 3 and R2, `D2` from U2 pin 1, `D3` to U2 pin 4, `D1` from the R3/R4 divider, `D10` to R5, `D4` to the OLED's SDA, `D5` to its SCL.

## One-piece version: the plug on the board

![One-piece OBD unit](one_piece_obd_unit.png)

The same circuit and firmware on a 44 x 44 mm board with the OBD plug soldered to its edge, so there is no cable. Order files start with `obd_dongle` ([schematic](obd_dongle_schematic.pdf)). Order either this one or the cable version, not both.

- **Plug (J1):** an OBD-II male plug, 16 pin, 90 degree, for a circuit board, 12 V type: Jiatel CR-PG001 or the same shape. Not the "reverse" type, whose rows are swapped. **Buy the plug first and check that its pins fit a 1:1 paper print of the board.** The holes are two rows of 8, 4.00 mm apart, with 3.00 mm between the rows.
- **Before powering it**, check with a meter that the plug's pin 16 reaches F1, pin 7 reaches U2 pin 6, and pins 4 and 5 reach GND.
- **Small screen (J2):** it stands over the small parts on a 4-way socket 8.5 mm high. Solder and test everything else first.
- **It needs a case** that holds the plug's body, so that pulling the unit out doesn't strain the solder joints.
- It sticks out about 45 mm from the OBD socket. Check that your foot can't catch it.

## Screen input board circuit

![Schematic](screen_power_schematic.png)

[PDF](screen_power_schematic.pdf), [KiCad file](kicad/screen_power.kicad_sch). F1, D1, D2, C1, C2, U1 and C3 are the same parts as in the OBD unit. R1 (1 kΩ) and D3 (green LED) show that 5 V is on. The maker gives the screen's draw as about 0.32 A at 5 V, and U1 can supply 1 A.

J2 follows the order of the screen's P1 socket: 5V, TX, RX, GND. The 4-pin cable that comes with the screen should fit both. TX and RX aren't used. Unplug it from the input board whenever the screen is on USB.

## Order the boards

![OBD unit board, front and back](obd_unit_board.png)

![Screen input board, front and back](screen_power_board.png)

Two separate boards, both two layers: the OBD unit (80 x 48 mm) and the screen input board (68 x 28 mm). The files are in [`order/`](order), made and checked by `tools/build_live_display_pcb.py`. Do these steps for each, with the files named `obd_unit` or `screen_power`.

1. Upload the `_gerbers.zip` file to a board maker. The usual defaults fit: 2 layers, 1.6 mm, 1 oz copper.
2. To have the small parts fitted, also choose assembly on the **top** side and upload the `_bom.csv` and `_placement.csv` files. Match each part to one in stock.
3. **Check the placement preview before paying.** Makers count rotation differently, so a part can come up turned. On the board, the band of every diode, the + of C1, and pin 1 of U2 must sit at the printed mark.
4. Solder the last parts yourself: U1, the two sockets for U3, the cable, and J2. On the OBD unit, J1's pads carry the OBD pin numbers. Hold the cable with a tie through the two holes beside them.
5. Push U3 in with its USB socket at the board edge marked USB.
6. Solder the OLED into J2, lying over the marked outline, and hold its far end with foam tape. **Compare the four names printed on it with the names on the board first.** Makers differ; if the order is different, join the names with four short wires.

**Already have a rev 2 OBD unit board?** It still works. Wire the OLED to the XIAO's own pins: GND to `GND`, VCC to `3V3`, SDA to `D4`, SCL to `D5`. It also works with no OLED.

Order the minimum quantity first, and pass test 1 below before you use one in a car.

### Cheapest way: two separate orders at JLCPCB

Order `obd_dongle` (44 x 44 mm) and `screen_power` (68 x 28 mm) as two items in one cart, 5 of each, with **Economic** assembly on the top side. Both boards meet its size and one-side limits, and it avoids the Standard service fees that the snap-apart board needs (checked January 2027).

- For each board upload `_gerbers.zip`, `_jlcpcb_bom.csv` and `_placement.csv`. The JLCPCB lists carry its own part numbers and leave out everything you solder yourself. They are made by `tools/build_live_display_jlc_bom.py`.
- **Check stock on every line.** The 47 uF capacitor (C1) is the one most likely to be out. Any 47 uF 50 V part 6.3 mm wide and 7.7 mm high will do.
- **D2 is an SS210 in these lists,** not an SS16: same SMA case, 100 V instead of 60 V, and no loading fee.
- **Cheaper converter (not tested):** YLPTEC K7805M-1000R3, LCSC C5369649, 7-36 V in, 5 V 1 A out, 11.6 x 8 x 10.4 mm, same three pins as the Traco. Don't buy the 17.5 mm high version some makers sell. Try one on a 12 V supply before soldering the rest.

![The two separate boards](separate_boards.png)

**Cheaper screen (not tested):** Elecrow DLE06050B, 5 inch, US$29.90 in January 2027. On paper it matches the Sunton ESP32-8048S050C: 800 x 480, GT911 touch, 16 MB flash and 8 MB PSRAM, 137 x 84 mm board, mounting holes 130 x 77 mm. Its wiki lists the same pins, apart from one line (DE shown as IO46, which clashes with its own blue row), so load the firmware on one before buying more. Elecrow only documents 5 V in through USB-C. Check its 4-pin UART0 socket with a meter for a 5 V pin; if there is none, feed the USB-C socket from J2's 5V and GND instead.

![One full set with that screen and the cheaper converter](one_full_set.png)

### Both boards on one snap-apart board

![Snap-apart board, front and back](both_boards_panel.png)

![Everything fitted](everything_fitted.png)

The one-piece OBD unit and the screen input board on one 80 x 91 mm board. Files start with `both_boards_panel` in [`order/`](order), made and checked by `tools/build_live_display_panel.py`. One panel makes one full set.

- **Order it as** a customer-made panel, 2 different designs, 80 x 91 mm, 1.6 mm thick, with V-cut. The four V-cut lines are in the outline file and run straight across. They stick out past the board on purpose, so type the size in if the site reads it wrong. Ask the maker to confirm the V-cuts and the two milled slots before production.
- **If they fit the small parts,** upload the panel's own `_bom.csv` and `_placement.csv`. JLCPCB only assembles V-cut panels under its Standard service, not Economic (checked January 2027).
- **Part names:** the screen input board's parts have 100 added, so its C1 is C101 on the panel and C1 on its schematic.
- **Snap first, then solder the tall parts** (both TSR converters, the XIAO sockets, the OLED, J102) and the OBD plug. Bend each score over a table edge, close to the line, and don't bend the part of the board that carries components.
- File the snapped edges smooth. The printed OBD case leaves 0.5 mm around the board.

## Load the firmware

![Screens for the four engine computers](screens_four_ecus.png)

Everything is in [`firmware/live_display`](../../firmware/live_display). It is one sketch for both boards; the board you select decides which half is built.

1. Arduino IDE, Boards Manager: install **esp32 by Espressif, version 2.0.17**, the generation this was compiled with. The code allows for 3.x, but that is untested.
2. Library Manager: install **LovyanGFX**, **U8g2** and **NimBLE-Arduino** (version 2).
3. Open `live_display.ino`. For the OBD unit choose **XIAO_ESP32C3** and upload. For the screen choose **ESP32S3 Dev Module**, set Flash Size to **16MB** and PSRAM to **OPI PSRAM**, and upload.
4. If the screen stays black, check the PSRAM setting first.

With PlatformIO instead: `pio run -e obd -t upload` and `pio run -e screen -t upload`.

## Power the screen

![Fuse tap wiring](screen_power_wiring.png)

Use a fuse that is only live with the key on, so that the screen can't drain the battery. Mount the input board on the back of the screen with foam tape or stand-offs, so that nothing on it touches the screen's own board.

## Pair the two units

Do this once. The OBD unit's small screen shows a six-digit code; type it on the 5 inch screen. The green light blinks the same code, for a unit without the small screen, and it is also printed on the XIAO's USB serial port. After that they connect by themselves, usually a few seconds after power-up.

To use a different screen, hold the BOOT button on the XIAO for 3 seconds, and it shows a new code. On a screen that should forget its OBD unit, tap **Pair again** twice on the "No signal" page. If you re-pair the same two units, do both.

## How the link is secured

- **Encryption:** Bluetooth LE Secure Connections with a 128-bit AES key. The two units agree on the key during pairing, and it is never sent over the air. The older, crackable way of pairing is refused.
- **Pairing code:** random, new at every power-up until a screen is paired, and good for one try. After five failed tries the unit stops until it is plugged in again. You have to see the OBD unit to pair.
- **One screen only:** once paired, the OBD unit accepts connections only from that screen, and it sends nothing until the link is encrypted and the screen has proved it holds the key.
- **Read only:** the link has one value and it can't be written. Even a paired device can't send anything to the car.
- **What it doesn't stop:** someone nearby can jam the signal, or, by imitating the screen's address, make you pair again. Someone who takes a unit can read the key out of its memory; if one goes missing, reset the other.

The security comes from the NimBLE library. The settings are in `radio_obd.h` and `radio_screen.h`.

## Test in this order

1. **No car:** power the unit from a 12 V supply at pins 16 and 4, with the XIAO **not fitted**. Limit the supply to 0.2 A if it can. Expect 5 V at C3 and about 12 V on pin 7. Test the screen input board the same way: its light comes on and J2 gives 5 V. Then fit the XIAO, connect the screen, and pair them.
2. **Bench ECU:** use the bench harness in `BENCH_TEST_MS43.md`, with the OBD unit in place of the cable. The screen should show the part number and about 12 V. Temperatures show `--` when no sensors are connected.
3. **Car, ignition on, engine off:** on a cold engine, coolant, oil and intake temperature should all be near air temperature. Pedal and throttle should move with your foot.
4. **Warm idle:** compare rpm and coolant with the dash. Only trust the red warnings after this.

Don't use another diagnostic tool at the same time: both would talk on the same wire. If the car still has the round 20-pin socket under the bonnet, leave its cap on, because the OBD socket may not reach the engine computer without it.

Mount the screen where it doesn't block your view or an airbag, and use the touch buttons only when parked.

| Screen says | Look at |
|---|---|
| No signal | OBD unit unpowered or asleep (replug it), or its antenna is missing |
| Pair, after it worked before | the OBD unit was reset. Type the code it shows |
| Ignition off? | ignition, pin 7, the round socket's cap |
| K-line fault | the unit can't hear itself: U2, R1, or pin 7 shorted |
| Unknown ECU | not one of the four ECUs above, so nothing is shown |
| Bad data | another tester on the line, or a poor connection |

| Small screen says | Meaning |
|---|---|
| six digits | the pairing code |
| REPLUG | five failed codes. Unplug the OBD unit and plug it in again |
| R, T, V | live: rpm, coolant in °C, battery voltage, two seconds each |
| NO BT | the 5 inch screen isn't connected |
| NO ECU, K LINE, ECU ??, BAD | the same as "Ignition off?", "K-line fault", "Unknown ECU" and "Bad data" above |

If the small screen is upside down, change `U8G2_R0` to `U8G2_R2` in `live_display.ino`.

## Where the values and limits come from

- **Live values** come from the DS2 request `12 05 0B 03 1F`, the one the toolbox uses. Byte positions and scales are in `ecus.h`, from [findings/23](../../findings/23_MS43_live_layout.md) (MS42, MS43), [25](../../findings/25_MS41_live_layout.md) (MS41) and [03](../../findings/03_flash_DS2/M5_2_memory_and_kline_notes.md) (M5.2). At 9600 baud, the wire itself limits updates to about 15 a second; expect around 10.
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

## Cases

Printable cases for the OBD unit and a tilting dash pod for the screen are in [cases/](cases/README.md).
