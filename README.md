# BMW DME Toolbox

**Version 2.0 beta.** See [CHANGELOG.md](CHANGELOG.md). It stays "beta" until a car has run on an ECU written by the cable writer.

A web page for inspecting, comparing and editing BMW engine computer (DME) files. It detects the ECU, shows and edits its maps, and corrects its checksums. It covers Siemens MS40 to MS45, the M cars' MSS50 to MSS54, the M43's BMS43 and BMS46, and Bosch Motronic from the early 4 KB chips to M5.2. Everything runs in your browser and no file is uploaded.

**Live page:** https://gt-drones.github.io/ECUuntoucher/

> ⚠️ **Use at your own risk.** See the [disclaimer](DISCLAIMER.md) (no warranty; the author and GT Drones accept no liability for damage) and the [privacy statement](PRIVACY.md) (your files never leave your device).

**Where it stands**
- ✅ **Working:** inspect, compare, edit maps, correct checksums, save a new file.
- 🟡 **Experimental:** K-line diagnostics, reading a backup over the cable, the bench EEPROM programmer, binary patches.
- ⚠️ **Enabled:** writing to a DME over the cable is **unlocked** for MS43 (full), MS45 (calibration) and M5.2 (calibration) at the owner's request. The **MS43 full flash has been proven on a real ECU** (software 430056, on the bench, 2026-12-30 — it recovered a non-running DME), and the **M5.2 calibration write has worked once** (bench, 2027-01-02, 14 V supply); MS45 is still **untested**. A bad or interrupted write can still brick the ECU — use a spare; see the [bench test](BENCH_TEST_MS43.md).

**No file edited or corrected here has been run on a real ECU yet.** The checksums and maps are checked against real reads, not on an engine. Try your first file on a spare DME.

## Contents
- [What it can do](#what-it-can-do)
- [Supported ECUs](#supported-ecus)
- [How each ECU gets flashed: OBD, bench or chip](#how-each-ecu-gets-flashed-obd-bench-or-chip)
- [How to use the page](#how-to-use-the-page)
- [Safety notes](#safety-notes)
- [What has been checked, per ECU](#what-has-been-checked-per-ecu)
- [Flash tab: writer and backup](#flash-tab-writer-and-backup)
- [Security access and keys](#security-access-and-keys)
- [Binary patches](#binary-patches)
- [Python tool](#python-tool)
- [EEPROM programmer](#eeprom-programmer)
- [Bootloader recovery for a dead DME](#bootloader-recovery-for-a-dead-dme)
- [Files in this repository](#files-in-this-repository)
- [Diagnostic trace attempt](#diagnostic-trace-attempt)
- [Privacy, disclaimer and licences](#privacy-disclaimer-and-licences)

## What it can do

✅ works, checked on real files · 🟡 partial or unproven · ❌ not available

| Feature | | Notes |
|---|:--:|---|
| Inspect a file | ✅ | ECU family, software number, size, checksums, hex view |
| Compare files | ✅ | hashes and byte differences |
| Edit maps | ✅ | 151 built-in definitions, or your own `.xdf`. "Find best match" ranks them |
| Tune | ✅ | Maps split into Basic and Advanced, 3D and 2D graphs you can drag, colour-shaded table, change blocks of cells, blend, smooth, undo, compare with the original, list every change, keep a tune file |
| Correct checksums | ✅ | every family in the table below, except where it says otherwise |
| Save | ✅ | always a new file; the original is never changed |
| Binary patches | 🟡 | the engine works; MS43/MS42 EWS-delete patches are filled and original-checked on stock reads but not bench-tested (so still gated), checksum patches are blank templates |
| K-line diagnostics | 🟡 | MS41, MS42, MS43. Ident, battery voltage and reading faults (by name on the MS43); other live values and clearing faults are untested on a car |
| Read a backup over the cable | 🟡 | read twice and compared; not yet proven on an ECU |
| EEPROM programmer | 🟡 | needs a programmer you build yourself |
| Write to a DME over the cable | ⚠️ | MS43 full flash and M5.2 calibration **proven on a real ECU** (bench, one DME each); MS45 (cal) still **untested** |

## Supported ECUs

The last column says how the ECU gets flashed with *this toolbox's* files. It is explained in the [next section](#how-each-ecu-gets-flashed-obd-bench-or-chip).

| ECU | Cars and engines | Maps | Checksums | EWS delete | Flashing |
|---|---|:--:|:--:|:--:|---|
| [**MS43**](#ms43-and-ms43x) | M54: E46, E39, X3, X5, Z3 | ✅ | ✅ | 🟡 | OBD, enabled (full flash bench-proven) |
| [MS43X001](#ms43-and-ms43x) | community firmware for the MS43 | ✅ | ✅ | ❌ | OBD, enabled (untested) |
| [**MS45**](#ms45) | late M54: E46, E60, X3, Z4 | ✅ | ✅ calibration only | ❌ | OBD cal, enabled (untested) |
| [**MS42**](#ms42) | M52TU: E46, E39, E38, Z3 | ✅ | ✅ | 🟡 | bench |
| [M5.2](#m52-m44) | M44: E36 318is / 318ti, Z3 1.9 | ✅ | ✅ | ❌ | OBD, calibration only (proven once on the bench; needs 14 V, also on the programming pin) |
| [MS41](#ms41) | M52: E36, E39, Z3; US E36 M3 (S52) | ✅ | ✅ | 🟡 | bench |
| [MSS54, MSS54HP, CSL](#s54-mss52-and-mss50) | S54: E46 M3, M3 CSL, Z3 M, Z4 M | ✅ | ✅ not boot | ❌ | bench |
| [MSS52](#s54-mss52-and-mss50) | S62: E39 M5, Z8 | 🟡 | ✅ not boot | ❌ | bench |
| [MSS50](#s54-mss52-and-mss50) | S50B32: E36 M3 3.2 Euro | 🟡 | ✅ | ❌ | bench |
| [BMS46](#bms46-and-bms43-m43) | M43: E46 316i / 318i, late E36 | ✅ | ✅ | ❌ | bench |
| [BMS43](#bms46-and-bms43-m43) | M43: E36 316i / 318i, Z3 1.8 | ✅ | ✅ | ❌ | bench |
| [MS40](#ms40) | M50TU 2.0: E36 320i, E34 520i | 🟡 | ✅ | — | chip |
| [M1.7](#m17) | M40, M42, early M43: E30 and E36 4-cyl | ✅ | ✅ | — | chip |
| [M1.1, M1.2, M1.3, V12 M1.7](#older-motronic) | M20, M30, M40, M70, S70 | 🟡 | ✅ | — | chip |
| [M3.1, M3.3, M3.3.1](#older-motronic) | M50, M50TU, M60 V8, E34 M5 3.8, E36 M3 3.0 | 🟡 | ✅ | — | chip |
| [Early Motronic, 4 to 16 KB](#older-motronic) | M20, M30, S14 (E30 M3) | 🟡 | none in the chip | — | chip |
| [S38 `0261200350`](#older-motronic) | E34 M5 3.6 | 🟡 | ❌ | — | chip |
| [`027`, 745i](#older-motronic) | early E30, E23 745i | 🟡 untested | none in the chip | — | chip |

**EWS delete** column: ✅ proven on a car · 🟡 derived but not bench-tested (MS43/MS42 filled and original-checked on stock reads; MS41 is a documented coding-bit method, not a shipped patch) · ❌ none worked out here · — no immobiliser gate (pre-EWS or EWS1). Detail and the "only on a car you own" caution are in [EWS delete](#ews-delete-immobiliser-delete).

🟡 under Maps means that many maps are unnamed, or that only some software versions have a definition. Map addresses change with the software version, so a definition only fits its own. Your car may also have another DME than the table suggests, because years overlap: go by the number on the label.

**4-cylinder E36 cars** come with one of four:

| Engine | DME |
|---|---|
| M40 | M1.7 |
| M42 | M1.7 (`0261200990`, `0261203282`; the E30 318is has `0261200175`) |
| M43 | M1.7 in the first cars, then BMS43, and BMS46 in some late ones |
| M44 | M5.2 (`0261203667` in Europe, `0261203668` in the USA) |

The three cars this project is built around are an E46 328i (MS42), an E36 with the M52 (MS41) and a 4-cylinder E36.

MSV70, the N52's DME, and the GS-series gearbox units are not covered.

## How each ECU gets flashed: OBD, bench or chip

| Way | What you connect to | What happens |
|---|---|---|
| **OBD** | the car's diagnostic port | The DME stays in the car, and its own software erases and writes the memory over the K-line. |
| **Bench** | the DME's connector or board | The DME is out of the car on a bench supply. The memory chip stays on the board. Boot mode, used for the MS41, is one example. |
| **Chip** | the memory chip itself | The tune is on a separate EPROM. You take it out, program that chip or a new one in an EPROM programmer, and put it back. The DME is not powered. |

The MS43 test uses the OBD method, over the same K-line, with the DME lying on the bench.

**Cable writing is enabled for MS43 (full), MS45 (calibration) and M5.2 (calibration), at the owner's request. The MS43 full flash has been proven on a real ECU (bench, 2026-12-30), and the M5.2 calibration write has worked once (bench, 2027-01-02); MS45 is still untested. A bad or interrupted write can still brick the ECU. Every other ECU stays bench/chip.** Prepare the file here and, for the rest, write it with other software or on the bench. This is how each one is set up:

**OBD**
- **MS43:** program and calibration. First in line, and the one the bench test is for.
- **MS45:** calibration only. Program and boot need a BDM programmer on the bench.
- **M5.2 (M44):** calibration only, with a 14 V supply that also feeds the DME's programming pin (60). Worked once on a real DME on the bench (2027-01-02, engine not run yet); an earlier try at 12 V stopped at the erase and left the tune unchanged. ([findings/26](findings/26_M52_flash.md))

**Bench for now, OBD possible later**
- **MS42:** the most likely next one. It uses the same flash routine as the MS43.

**Bench only in this toolbox**
- **MS41:** boot mode.
- **MSS54, MSS54HP, CSL, MSS52, MSS50:** no OBD procedure worked out. BMW's programming file for the MSS54 isn't available to the project.
- **BMS43, BMS46:** no OBD procedure worked out.

**Chip**
- **MS40 and every Motronic before M5.2:** remove the EPROM and program or swap it.

"Bench only" describes this toolbox. Other tools may be able to flash some of these over OBD.

## How to use the page

**Step-by-step instructions** are in the page's [Help tab](https://gt-drones.github.io/ECUuntoucher/#help) and at the front of the [PDF guide](docs/ui/BMW_ECU_Toolbox_UI_guide.pdf). In short:

For anything with a cable, use Chrome or Edge on a computer. The K-line cable also works in Chrome on an Android phone, through a USB OTG adapter, if it has an FTDI chip. That is new and hasn't been tried on a real ECU yet, so read before you write. iPhones can't use the cable. The rest works in any current browser. Each time the page opens, you accept the disclaimer and privacy statement first.

Pick your ECU at the top left. The tabs that don't apply to it disappear: K-line is for MS41, MS42, MS43 and M5.2; Patches is for MS41, MS42 and MS43; Flash and EEPROM are for those plus MS45 and M5.2.

1. **Inspect.** Choose a `.bin` file, or a built-in sample dump, and press Inspect. You see the ECU family, software number, and whether a map definition exists for it.
2. **Check the checksums.** Press "Verify checksums". A wrong program or boot checksum in a file whose code you didn't change usually means a bad read.
3. **Edit maps.** Press "Open ECU file" in the Tuning tab. The matching definition is found and loaded for you; look at the "Definition fit" line in the log before you trust a value. Edit, then press "Save edited file". See [Tuning](#tuning).
4. **Saving.** The page corrects the calibration checksums it knows, runs its checks and shows any warnings. It refuses to save a file whose checksums it can tell are wrong.
5. **Fix checksums without editing.** "Fix calibration checksum" is the normal one. "Fix all checksums" also covers program and boot and asks first. On the MS45, only the first one applies.
6. **Compare.** Hash several reads of one ECU to prove they are identical, or list the bytes that differ between two files.
7. **K-line.** Connect a K-line cable to read the ident, battery voltage and stored faults (by name on the MS43) and, experimentally, live values. Clearing faults asks first. The command sender sends whatever you type, and asks first for anything but its two known read-only requests.
8. **Notes and log.** Notes are kept in your browser for each ECU type. The log can be saved.

Special files:
- **Byte-swapped BMS43 or BMS46 reads:** press "Save byte-swapped copy" and use that copy.
- **64 KB Motronic files that hold the same 32 KB twice:** press "Save 32 KB half".
- **Separate MSS5x master and slave chips:** "Join master + slave" makes one image, and "Split into chip files" takes it apart again. It also handles byte-swapped chips.

### Tuning

The Tuning tab works like other map editors: a tree of maps on the left, and a graph, the tools and a colour-shaded table on the right. If no built-in definition clearly matches your file, none is loaded, and you can choose one yourself under "Map definition".

- **Find a map** in the tree or search names and descriptions. "Changed" at the top holds every map you have edited. Below it, the tree has two parts:
  - **Basic:** the maps that set air, fuel, spark or boost directly, for power or response: pedal to throttle and load limits, main fuel maps and injector values, main ignition maps, and boost target and wastegate duty (MS43X001 only). On the MS42 and MS43 it also has the other maps a street tune changes:
    - **Air and pedal:** the full-load pedal thresholds for VANOS and DISA.
    - **Fuel:** the air mass meter (MAF) table.
    - **VANOS:** the part-load cam targets.
    - **Cooling:** the coolant targets.
    - **Idle, rev and speed limits:** idle speed, the soft and hard rev limits for each gear, top speed, and the rev limit used when the speed signal fails.
    - **Monitors and knock learning:** O2 sensor configuration, misfire cylinder shut-off, anti-jerk start temperature and octane learning. These add no power and most protect the engine or catalyst, so read the Help tab first.
  - **Advanced:** everything else, in the definition's own categories: the rest of VANOS, knock control and idle, torque, DISA, corrections, sensors and so on. A map whose role is unclear is here too.
  - The split goes by map names and descriptions (the `BASIC` list in `index.html`), checked against all 151 built-in definitions but not on an engine. The Help tab explains both parts and a sensible order.
- **3D surface,** for maps with two axes: drag to turn it. Click a point to select it and Shift+click for a block, then drag a selected point up or down to change the whole selection.
- **2D lines:** drag any point of the blue line. Click a grey line to work on that one. "Swap axes" changes which axis runs along the bottom.
- The dashed line or mesh is the original.

- **Select in the table** by dragging, by clicking a row or column heading, or with Shift and the arrow keys. The top-left corner selects the whole map.
- **1 step up or down** (Ctrl+Up, Ctrl+Down) is the smallest change the ECU can store.
- **Set, Add, Change by %** use the number in the Value box on every selected cell.
- **Across, Down, From corners** keep the ends of the selection and fill a straight line between them, following the axis values. **Smooth** moves each cell halfway to the average of its neighbours.
- **Copy and paste** blocks with Ctrl+C and Ctrl+V, also to and from a spreadsheet.
- **Show** switches between your values, the original values and the difference. Changed cells are bold and underlined.
- **Undo and Redo** cover every step, "Discard edits" included.
- **List all changes** shows each map, constant and switch that differs from the file you loaded. Read it before you save.
- **MS43 performance preset:** "Apply preset" sets timing, full-load fuel, throttle response, VANOS, manual rev limits and coolant target to the values of a tuned 3.0 (M54B30), as one step you can undo. Tick the box to apply it now and to each MS43 file you open. It refuses files whose fuel and airflow maps aren't the factory 3.0 ones, such as a 2.2 or 2.5. The values are in `tunes/`, made by `tools/build_ms43_preset.js`. Not proven on an engine by this project.
- **M5.2 performance preset:** the same "Apply preset" button puts a tuned M5.2 (M44) calibration into an open M5.2 file once a definition is loaded — the part-throttle fuel scalars, several ignition tables and the manual rev limit (raised to 6600 rpm). It leaves the id/coding block and the auto/manual configuration byte alone, and corrects the calibration checksum when you save. It is applied only if every map it touches still holds a known factory value, so a different software version or an already-modified file is refused rather than part-written. The values are in `tunes/`, made by `tools/build_m52_preset.js`. **Not proven on a running engine, and the tune's original author is unknown** (it was read over the cable from an already-tuned ECU) — use premium fuel and check mixture and knock.
- **Tune file:** a small `.json` with only your changes. It loads only onto the same software and definition, and only if every original value matches, so a tune for one engine variant isn't put on another. It is not a flashable file.

The ECU stores whole steps, so a small change can round to nothing. The page says when that happens. It also warns about values outside a definition's limits, and about MS43 monitoring (`_mon`) values, whose second sum it can't recompute.

The tools change numbers; they don't know what is safe for an engine. Make small changes, and check mixture and knock on the car after each one.

### Screenshots

All six are also in the [PDF guide](docs/ui/BMW_ECU_Toolbox_UI_guide.pdf), after the instructions. `docs/ui/make_guides.js` retakes them (including the Patches/EWS-delete one) and copies the Help tab's text into the PDF when the page changes.

**Inspect**, with a real MS43 read whose three CRC16 are OK:

![Inspect tab](docs/ui/inspect_guide.png)

**Tuning**, where you edit the maps on a graph or in the table:

![Tuning tab](docs/ui/maps_guide.png)

**Flash**, with "Write to ECU" enabled for MS43 (full flash bench-proven), MS45 (calibration, untested) and M5.2 (calibration, proven once on the bench) — use a spare:

![Flash tab](docs/ui/flash_guide.png)

**EEPROM**, for the bench programmer:

![EEPROM tab](docs/ui/eeprom_guide.png)

**Wireless live display**, a separate screen for live values from an MS41, MS42, MS43 or M5.2: [circuit, firmware and build notes](docs/live_display/README.md). Not built or tested on a car yet.

**K-line**, for live diagnostics:

![K-line tab](docs/ui/kline_guide.png)

## Safety notes

- Keep an untouched backup. Read twice and compare the hashes.
- Practise on a spare DME with the same hardware number.
- Use a stable 12 V supply and don't let the laptop sleep during a write.
- Check that software and hardware numbers match your ECU. A file for another version can stop it from starting.
- Leave the bootloader area and the ISN alone. They are one-time programmable, and a change can desync the immobiliser (EWS).
- Write a 512 KB file that was read over OBD only with OBD software. Writing it in boot mode permanently deletes the ECU's unique keys.
- Trust the "Definition fit" line over a definition's file name.

## What has been checked, per ECU

The full evidence is in `findings/`. For all of them: the checksum rules match real reads, and no edited or corrected file has been run on an ECU.

### MS43 and MS43X
- **Checksums:** boot, program and calibration CRC16, verified on 13 stock `430069` reads. They need a full 512 KB read. ([findings/10](findings/10_MS43_checksums.md))
- **Not recomputed:** two 32-bit sums over the monitoring (`_mon`) values. They are kept as they are, and only matter if you change such a value.
- **Maps:** definitions for `430037`, `430055`, `430056`, `430064`, `430066` and `430069`, with 3,406 to 3,745 items each. Every axis matches real reads, except on `430064` and `430066`, where no read was available. Checksums and layout are tested on `430069` only, and the page warns on the others. ([findings/21](findings/21_more_definitions.md))
- **MS43X001:** checked entry by entry on the five release files, with two mistakes in the original definition corrected. All three CRC16 match on all five. ([findings/13](findings/13_MS43X001_definition.md))
- **EWS delete:** filled for `430069` (OBD program-side, two edits) with the `original` bytes confirmed at their offsets on all 13 stock reads; `430037`, `430056` and `430066` filled the same way but unconfirmed here. Not bench-tested, so still gated behind the unverified override. ([findings/22](findings/22_EWS_delete.md))

### MS42
- **Checksums:** calibration and boot verified on 16 stock `0110C6` reads. The program rule rests on one reference, and the page says so. They need a full 512 KB read.
- **Maps:** one definition, for `0110C6`, with 2,308 items. Every axis matches. Other software, such as `0110AD`, has other addresses and no definition. ([findings/21](findings/21_more_definitions.md))
- **EWS delete:** filled for `0110C6` (one program-side edit) with the `original` bytes confirmed at `0x283BA` on all 16 stock reads; `0110AD`, `0110C7` and `0110CA` filled the same way but unconfirmed here. Not bench-tested, and the MS42 is bench-only here for now. ([findings/22](findings/22_EWS_delete.md))

### MS41
- **Checksums:** boot, program and all 16 or 17 calibration sums, on 256 KB and 24 KB files. Verified on two programs and five calibrations. ([findings/12](findings/12_MS41_checksums.md))
- **File order:** a programmer read has every pair of 16 KB pages swapped, a read through the ECU doesn't. The page recognises both and warns when you save. Never write one in place of the other.
- **Maps:** `0641`, `0941`, `0942`, `0960` and `0912` (US M3), with 825 to 857 items each and axes that match real files. Single values were checked as a group, not one by one. `0643`, `0659` and `0985` have definitions that no real file has confirmed. About 270 US-only OBD items are left out. ([maps](findings/12_MS41_maps.md))

### MS45
- **Files:** the 116 KB calibration or a 1 MB full read. Ten software families are recognised.
- **Checksums:** the calibration's CRC-32 and MO3 sum, confirmed on 34 real reads. ([findings/17](findings/17_MS45_checksums.md))
- **Not recomputed:** the RSA signature, which needs BMW's private key, and the program and boot checksums. A corrected file only suits flashing tools that don't check the signature.
- **Maps:** `4570LO00S`, `4570LN00S`, `4560BO00S` and `4560BN00S`, with 71 to 82 main items each. The axes match 84 real reads. ([findings/21](findings/21_more_definitions.md))

### M5.2 (M44)
- **Checksums:** both calibration blocks and the program, on 128 KB and 16 KB files, matching all four clean reads. A 16 KB file has no program checksum in it. ([findings/11](findings/11_M52_checksums.md))
- **Maps:** hardware 40 and 34 (Europe) with 185 named items, and 23 (USA) with 156. Another 49 maps in each are unidentified raw values. About a third of the names say "Likely, not certain". ([maps](findings/11_M52_maps.md))
- **Version lock:** a `0261203667` file only fits a 667 DME. The US `0261203668` has other addresses, and cross-flashing bricks it.
- **Reading over the cable:** the Flash tab can read it at 9600 baud, the only speed its DS2 code sets, and checks the checksums. It reads a second time only what they don't cover. Decoded from the DME's own code; a full read hasn't been confirmed on one yet. Two areas are left as `FF`, so it isn't a complete chip image. ([notes](findings/03_flash_DS2/M5_2_memory_and_kline_notes.md))
- **Writing over the cable:** the Flash tab can write the calibration. Decoded from the DME's boot ROM and tested on that ROM in an emulator, then used once on a real DME (bench). It needs a 14 V supply, also on the programming pin (60) and tests for it before erasing. "Check programming voltage" runs only that test, with no file and no erase. ([findings/26](findings/26_M52_flash.md))
- **Memory:** BMW's bulletin for the M44, M52 and M62 describes a soldered-in flash that can be rewritten about 13 times. ([notes](findings/03_flash_DS2/M5_2_memory_and_kline_notes.md))

### S54, MSS52 and MSS50
- **S54 checksums:** calibration and program for both processors, matching 84 stock calibration files and 13 full reads. The boot sums are checked but never rewritten. ([findings/20](findings/20_MSS5x.md))
- **Verification number (CVN):** an edited file reports its own number, and the page shows it. The toolbox doesn't disguise it.
- **S54 maps:** 13 `hwNNNN` definitions and two for E30 engine swaps, which are untested. No dump was available for `hw1401`. About 97 items in each `hwNNNN` file have a 32-bit layout the page can't show.
- **MSS52:** the checksums match on one full read. `0201` has 199 items placed on that read, without rev and speed limits. `1301` and `1601` had no real file to check them on.
- **MSS50:** checksums and both definitions are checked on one real read, version 4.16. On 3.18 and 4.13, checksums are corrected only if at least one calibration checksum already fits.

### BMS46 and BMS43 (M43)
- **BMS46:** calibration, program and boot CRC16, checked on 23 reads. Definitions for programs `F000`, `EF00` and `D100`, with 209 to 250 items; not all names and scales are confirmed. What other definitions call the "hard limiter" doesn't cut fuel; the real one is "Rev limiter". ([findings/15](findings/15_BMS46.md))
- **BMS43:** all three CRC16 match on three reads from two ECUs. One definition, for program `BE00`, with 185 maps (140 named) and 7 constants. Ignition is blended from a cool-air and a hot-air map, so change both. ([findings/16](findings/16_BMS43.md))

### MS40
- **Checksums:** all match on six reads.
- **Maps:** calibrations `904401` and `904804`, with 50 named items, including injection time, ignition and the rev limits. Another 98 are raw values, and so are the load, temperature and voltage axes. ([findings/18](findings/18_older_DMEs.md))

### M1.7
- **Checksum:** one byte sum over the EPROM, matching reads of the 21 software versions with a definition here.
- **Maps:** 140 to 205 named items each, and 6 to 13 raw ones. The names come from reading the ECU's program, not from an engine, and many maps have no confirmed unit.
- **Map sets:** the ECU holds several fuel and ignition sets. The page tells you whether your file uses the ones marked "(default)". ([findings/14](findings/14_M17.md))

### Older Motronic
Everything here is in [findings/18](findings/18_older_DMEs.md).
- **M1.1, M1.2, M1.3, V12 M1.7, M3.1, M3.3, M3.3.1:** the byte sums match on real reads of every listed part number. There is one definition per software version, made from the ECU's own map list. The M3.3.1 ones have 70 to 75 named items, the others 12 to 67, always with the main fuel and ignition maps. The rest are raw values, and so are the V12 ignition maps.
- **Early chips** (`0261200059`, `061`, `071`, `073`, `081`): six definitions with 16 to 46 named items. These chips hold no checksum.
- **S38 `0261200350`:** maps only. Just one read is known, so its checksum rule can't be confirmed. The page leaves the checksum alone and warns you; correct it with another tool before you program the chip.
- **`027`, 745i and the other older definitions:** included as supplied. Byte order and scales are untested, and 72 tables with non-linear scales are shown as unsupported.

## Flash tab: writer and backup

**The writer is enabled for MS43, MS45 and M5.2. The MS43 full flash has been proven on a real ECU (bench, software 430056, 2026-12-30 — it recovered a non-running DME), and the M5.2 calibration write has worked once (bench, 2027-01-02); MS45 is still untested.** Their "Write to ECU" button is active (`procedure.verified` is `true` for all three in `index.html`) at the owner's request; a bad or interrupted write can still brick the ECU, so use a spare and keep the backup. The backup, ident, checksum report, arming checkbox and read-back verify all stay in force. For MS42 and MS41, the tab offers "Prepare image" instead, which checks size, ident, blank regions and checksums and writes nothing.

| ECU | Protocol | State |
|---|---|---|
| MS43 | DS2 over K-line | **Enabled; full flash bench-proven (2026-12-30).** Commands and address map agree with two independent implementations and pass a simulated-ECU test; a full flash has since run on a real MS43 (software 430056) and recovered a non-running DME — one ECU, bench only (engine not run). A faster K-line baud is available: 38400 drove that flash, with the backup reading back identical to a 9600 read. ([findings/19](findings/19_MS43_flash_fieldencoding.md)) |
| MS45 | KWP2000 | **Enabled, calibration only (untested, lower confidence than MS43).** Cal area confirmed at `0x40000` and BMW's flash commands decoded (now wired into the page), but the write sequence is not simulator-checked and the page can't recompute the cal checksum/RSA signature. ([findings/07](findings/07_MS45_region_map.md)) |
| M5.2 | DS2 over K-line | **Enabled, calibration only (worked once on a real DME, bench, 2027-01-02).** Decoded from the DME's own boot ROM and run against that ROM in an emulator, including power cuts. Needs 14 V on the DME's programming pin. ([findings/26](findings/26_M52_flash.md)) |

The writer stops at file `0x7FFEE` (calibration) and `0x6FFEF` (program), the ranges confirmed in [findings/19](findings/19_MS43_flash_fieldencoding.md). The 16 bytes above each (`0x7FFF0`, `0x6FFF0`) are a block-valid marker the ECU sets itself, not a checksum, so the writer leaves them alone.

Three things about the MS43 correct what earlier versions of this README said:
- **It needs an unlock.** The ECU refuses to erase without a short handshake. The formula is weak and public, not a secret BMW key.
- **The program isn't where the file has it.** It stands at `0x10000` in the file and at `0x90000` in the ECU's flash. The calibration is at `0x70000` in both.
- **The erase, write and read commands differ** from the ones first decoded in `findings/08`. `findings/19` replaces them.

No RAM kernel is uploaded: the ECU's own bootloader does the work.

The writer is unlocked; these guards stay in force:
- It never writes protected areas, even in a "full" write. On the MS43 these are the bootloader, the EWS/ISN area and everything else below `0x10000`. On the MS45 it is everything but the calibration.
- It reads and downloads a full backup before it erases anything.
- It names the exact address ranges and asks you to confirm.
- It compares every written byte before it resets the ECU. On a mismatch it stops and tells you not to cut the power.
- It has an abort button that stops at the next safe point.

The [bench test](BENCH_TEST_MS43.md) goes in steps: ident, a verified full backup, a calibration-only write, then a full write.

### Reading a backup

"Read ECU → backup" reads the full image or the calibration for MS41, MS42, MS43 and MS45. Connect the cable in the K-line tab first. Reading doesn't change the ECU. The page reads twice and offers the file as good only if both passes match. If they differ, the log lists where.

On the MS43, file `0xE000-0xFFFF` is not read and stays `FF`, as in a stock file. The ECU shows its live memory there, so two passes would not match ([findings/19](findings/19_MS43_flash_fieldencoding.md)).

This works against a simulated MS43. One full read of a real MS43 came back with all three checksums correct, but a matching pair of passes is still to come:
- **Time:** a full MS43 read should take about half an hour per pass, so an hour in all. The calibration alone takes about four minutes per pass. These are estimates.
- **MS45:** the K-line tab is hidden for it, and the cable opens with the DS2 settings of the older ECUs. That this works for an MS45 is unconfirmed.

Compare a backup with a bench read before you rely on it for a restore. If you need to flash over OBD today, use an established flashing tool.

## Security access and keys

**None of the DMEs decoded here uses a secret key for flashing.** This comes from disassembling BMW's diagnostic files:

| DME | Security jobs in BMW's file | Secret key? |
|---|---|---|
| MS41 | none | No |
| MS42 | `SEED_KEY`, passes data along only | No. Public unlock |
| MS43 | `SEED_KEY`, really an adaptation status | No. Public unlock |
| MSS54 (S54) | `LOGIN_REQUEST`, `LOGIN_OKAY`, `STAT_LOGIN`, `SEED_KEY` | No |
| M5.2 | none | No. Same public unlock as the MS43 |

- **MS42 and MS43** do need the public unlock before an erase. It is not in those diagnostic files; it was worked out separately ([findings/19](findings/19_MS43_flash_fieldencoding.md)). The page has it for the MS43 only.
- **The MS43's `SEED_KEY` job** has a misleading name. It sends one fixed request and returns an engine start value.
- **The S54's `SEED_KEY` job** does some arithmetic, but on the PC's clock, not on anything the ECU sent. So it is no challenge and response either. `LOGIN_REQUEST` is a fixed command.
- **Wrong ECU selected:** before a DS2 cable read or write the page asks the ECU for its part number, and stops if that number is known to be another family.
- **MS45:** no login is known to be needed. Its calibration does carry an RSA signature, which this toolbox can't renew.

Two other things are also called "keys":
- **Flasher activation:** some flashing tools need a licence file for your PC. That has nothing to do with the ECU.
- **ISN and EWS:** the immobiliser pairing in the DME's bootloader area. It can only be changed in boot mode, and this project deliberately stays out of it.

`findings/FINDINGS.md` and `findings/08` still say "no seed/key" for the MS43. They were written before the unlock was found.

## Binary patches

The Patches tab, and `patch-list` / `patch-apply` in the Python tool, apply named byte changes from a JSON file, so you don't edit hex by hand. The original file is never overwritten.

- **Right file only.** A patch applies only if the software version matches and the bytes in the file are the expected ones. Otherwise nothing is changed.
- **All or nothing.** Every edit is checked before the first one is made.
- **Program and boot checksums are always corrected.** So is the calibration's, if the patch edits it. Only a patch that says so may switch off the calibration check.
- **Monitoring values.** A patch marked as touching the `_mon` area needs an extra confirmation, because that sum can't be recomputed here.

**The EWS-delete patches are filled; the checksum patches are still blank.** `patches/ms43_patches.json` and `patches/ms42_patches.json` now carry real EWS-delete bytes (see below). Their "Checksum Bypass" entries are still templates without addresses or bytes, so the tool refuses those until you fill in what you have worked out on your own ECU.

### EWS delete (immobiliser delete)

For an engine swap or a track car **you own**, so a DME runs without being paired to that car's EWS module and key. It is a small **program-side** edit that makes the DME always release fuel and spark, not a change to the EWS/ISN pairing data — that pairing lives in the one-time-programmable boot area the toolbox never writes, and changing it ("virginising") is a boot-mode job this toolbox does not do.

> ⚠️ EWS delete is also how a stolen DME is made to run. Only do this on a car you own or are authorised to work on.

✅ proven on a car · 🟡 derived, not bench-tested · ❌ none worked out

| ECU | EWS delete | Where it stands |
|---|:--:|---|
| [**MS43**](#ms43-and-ms43x) (M54) | 🟡 | `430069` filled and the expected-original bytes checked on all 13 stock reads; `430037` / `430056` / `430066` filled the same way, unchecked here. Not bench-tested, so still gated. |
| [**MS42**](#ms42) (M52TU) | 🟡 | `0110C6` filled and checked on all 16 stock reads; `0110AD` / `0110C7` / `0110CA` filled the same way, unchecked here. Not bench-tested; bench-only flash here. |
| [**MS41**](#ms41) (M52, US S52) | 🟡 | Documented method only: set bit 7 (`+0x80`) of the EWS coding byte ("byte 8") in the coding block. It is a per-car coding bit, not a fixed byte patch, so it isn't shipped as a patch; no MS41 read here to pin the offset or verify. Needs your read. |
| [**MS45**](#ms45) (N42/N46) | ❌ | No public bytes found (file services only). Its delete sits in a PowerPC **program** region this toolbox does not flash, so it needs the bench even once found. |
| [**M5.2**](#m52-m44) (M44) | ❌ | Sold as a file service; no public byte-level offset found. We hold two M5.2 reads, so a located offset could be checked here — it needs the offset or a bench step. |
| [**MSS50 / MSS52 / MSS54**](#s54-mss52-and-mss50) | ❌ | File services only. Community XDFs cover DTC suppression, not the EWS check itself. No S5x read here. |
| [**BMS43 / BMS46**](#bms46-and-bms43-m43) (M43) | ❌ | No public bytes found. Needs a read and derivation. |
| MS40 and older Motronic | — | Pre-immobiliser or EWS1; no program-side EWS gate to delete. |

The **MS43** and **MS42** deletes are filled in with bytes from outside this project ([credits](CREDITS.md)), then cross-checked here: for `430069` and `0110C6` — the versions we hold stock reads of — the patch's expected-original bytes were confirmed to sit at the stated offsets in every one of our 13 and 16 reads. The other listed versions are filled from the same source but unconfirmed here; the expected-original guard still rejects a wrong file, so that is safe.

**They are still `verified: false`, because none has been started on a car.** The tool keeps refusing them unless you pass `--force-unverified` (or tick the unverified box on the page) — the deliberate "my own bytes, my own car" override. The file the tool produces is well-formed and checksum-correct (the MS43 and page engines give byte-identical output); what remains is a real start-and-run test, after which you set `verified: true` for that software.

The wider search for the ❌ rows turned up only closed file services, except the MS41 coding-bit method above. Full per-ECU detail and sources are in [findings/22](findings/22_EWS_delete.md).

## Python tool

`ecutool.py` (command line) and `ecutool_gui.py` (window) use the same checksum and patch rules as the page. For MS42 and MS43 files, `maps` lists the page's Basic maps and compares them with a second file; to see or edit individual maps, use the page. `preset` applies a whole performance preset (MS43 or M5.2) to a file offline and fixes the calibration checksum, with output identical to the page's "Apply preset". Neither tool can flash a DME.

```
python ecutool.py profiles                                   list the supported ECUs
python ecutool.py inspect FILE.bin                           family, software number, checksums
python ecutool.py checksum FILE.bin --out FIXED.bin          correct the calibration checksum
python ecutool.py checksum FILE.bin --out FIXED.bin --fix-all --yes      also program and boot; read the warning first
python ecutool.py swap FILE.bin --out SWAPPED.bin            swap every pair of bytes
python ecutool.py diff a.bin b.bin                           list the differences
python ecutool.py maps FILE.bin [--compare STOCK.bin]        Basic maps of an MS42 or MS43, and which ones differ
python ecutool.py preset FILE.bin --out TUNED.bin            apply the MS43 or M5.2 performance preset and fix the cal checksum

python ecutool.py patch-list FILE.bin --patches patches/ms43_patches.json
python ecutool.py patch-apply FILE.bin --patches MY_PATCHES.json --select ID,ID --out patched.bin
python ecutool.py virginize                                  explains what it takes; does nothing

python ecutool.py ident --port COM3
python ecutool.py live --port COM3 [--all]                   battery voltage; --all is experimental
python ecutool.py faults --port COM3 [--prg MS420DS0.prg] [--english]    names built in for the MS43
python ecutool.py faults-clear --port COM3 --yes
python ecutool.py readmem --port COM3 --addr 0x48000 --len 64            experimental, read-only

python ecutool.py dump MS42 --chip CHIP --out car1           three flashrom reads, compared
python ecutool.py eeprom ping  --port COM3 --chip 95160
python ecutool.py eeprom read  --port COM3 --chip 95160 --out backup.bin
python ecutool.py eeprom write --port COM3 --chip 95160 --in new.bin --yes

python ecutool.py fault-text --prg MS420DS0.prg 1 2 7 [--english]        look up fault numbers
python ecutool.py hw-lookup --hwnr HWNR.DA2 1430844 7511570              hardware number to BMW family
```

- **Needs:** `pip install pyserial` for the cable and EEPROM commands, `flashrom` for `dump`, and Tk for the window. Keep both files in one folder, with the `xdf` folder beside them for `maps`.
- **Your own BMW files:** fault texts and hardware numbers come from a `.prg` or `HWNR.DA2` file that you supply. Fault texts also need `decoderPrg.py` next to `ecutool.py`; [CREDITS.md](CREDITS.md) says where to get it. `--english` is a rough word-by-word translation.
- **`eeprom write` makes no backup.** It asks for `--yes` and checks the result, so run `eeprom read` first.
- **First run:** you accept the terms once. For scripts, set `ECUTOOL_ACCEPT_TERMS=1`.
- **The window** has buttons for reading a chip three times, ident, comparing, inspecting, listing the Basic maps, live values, faults and patches.

**Tested:** `inspect` and `checksum` match the page, and `maps` lists the same Basic maps as the page for all eight MS42 and MS43 definitions (`tools/check_basic_maps.js`). The patch engine was tested on a made-up MS43 image, and the page, command line and window gave identical results. `fault-text` and `hw-lookup` were tested on real BMW files. `faults` was checked against a real MS43 (7519308) capture, not run on it since ([findings/24](findings/24_MS43_fault_memory.md)). **Not tested on a car:** `live --all`, `faults-clear` and `readmem`. The rest of the window has only had a syntax check.

## EEPROM programmer

The EEPROM tab reads and writes the DME's small serial EEPROM through a programmer you build from a Raspberry Pi Pico or Arduino. The firmware is in [`firmware/eeprom_programmer/`](firmware/eeprom_programmer/eeprom_programmer.ino).

**The tune is not in this chip.** On MS41, MS42 and MS43 it holds the immobiliser pairing (EWS/ISN), adaptation values and, on some modules, the mileage. The fuel and ignition maps are in the DME's main flash. So this is for backups, replacing a dead chip, or fitting a donor DME to a car you own. The tool reads and writes the bytes as they are. It has no EWS-delete or mileage feature, on purpose.

> ⚠️ Only write EWS/ISN data back to the exact ECU and car it came from.

1. Press "Read & back up". The file is downloaded and hashed, and it is your only way back.
2. To write, load a `.bin` of the right size and tick the box that says you have a verified backup.
3. Press "Write & verify". Every byte is read back and compared.

Supported chips: M95040, M95080, M95160, M95320, 95P08, 24C02 and 24C04. The 93C86 (Microwire, 2 KB) can be read but not written. It was found on an MS43 (`5WK90015`), and its pins differ from the 95-series: see the wiring notes at the top of the sketch.

### Building the hardware

- **Board:** a Raspberry Pi Pico (RP2040) works at 3.3 V, so a 3.3 V EEPROM needs no level shifting. The firmware's default pins are its SPI0 and I²C0. Match the voltage to your chip.
- **Wiring:** 28 to 30 AWG stranded wire, 15 to 20 cm at most, with a 2×5 IDC or JST-XH connector.
- **Firmware:** build it yourself in the Arduino IDE. The protocol is described at the top of the sketch.
- **In the circuit:** keep the ECU unpowered or its processor in reset, so that the two don't fight over the chip.

![EEPROM programmer wiring](docs/wiring/eeprom_wiring.png)

![How to use the jig and clamshell on the ECU](docs/wiring/eeprom_usage.png)

| Drawing | Shows |
|---|---|
| [`eeprom_jig_pinmap.png`](docs/jig/eeprom_jig_pinmap.png) | SOIC-8 pinouts and jig geometry |
| [`eeprom_wiring.png`](docs/wiring/eeprom_wiring.png) | full schematic, connectors and cable |
| [`eeprom_usage.png`](docs/wiring/eeprom_usage.png) | using the jig or clamshell on the ECU |
| [`clamshell_usage.png`](docs/wiring/clamshell_usage.png) | applying the clamshell, step by step |
| [`clamshell_ikea.png`](docs/models/clamshell_ikea.png), [`clamshell_solid.png`](docs/models/clamshell_solid.png) | assembly sheets, as line drawing and shaded |
| [`steps/`](docs/models/steps/), [`steps_solid/`](docs/models/steps_solid/) | one card per step, with captions (`_w`) or without (`_nw`) |
| [`cards/`](docs/models/cards/) | dimensions and print settings of each part |
| [`clip_incircuit_card.png`](docs/models/clip_incircuit_card.png) | cross-section of the in-circuit clip |
| [`probe_holder_drawing.png`](docs/models/probe_holder_drawing.png) | dimensioned drawing of the probe holders |

| Part to print, in [`docs/models/`](docs/models/) | For | Pitch |
|---|---|:--:|
| `clip_soic8_150mil_incircuit.stl` | reading a narrow SOIC-8 chip without desoldering | 1.27 mm |
| `clip_soic8_208mil_incircuit.stl` | the same for the wide package | 1.27 mm |
| `probe_holder_P50_SOIC8_1.27mm.stl` | SOIC-8 legs, with P50-J1 or B1 probes | 1.27 mm |
| `clamshell_base_P50_SOIC8.stl`, `clamshell_lid_P50_SOIC8.stl` | hands-free clamp in two parts, with a 2 mm hinge pin | 1.27 mm |
| `clamshell_onepiece_P50_SOIC8.stl` | the same clamp with a living hinge | 1.27 mm |
| `probe_holder_2x4_2.54mm.stl`, `probe_holder_1x8_2.54mm.stl` | 0.1″ pads, with P100-E2 probes | 2.54 mm |

- **Probes:** P100-E2 probes are too big for SOIC-8 legs. Use P50 there.
- **Before you print:** measure the distance between your chip's rows of legs and set it in `gen_p50_soic8.py`.
- **Material:** resin for the 1.27 mm parts, or drill the holes afterwards. PETG or PP for the living hinge.
- **Clamshell:** the cut corner marks pin 1 and lets the lid close only one way. The ribbon goes through the side slot and is held by a zip-tie.
- **All at once:** [`GT_jig_kit_plate.stl`](docs/models/print_plate/GT_jig_kit_plate.stl) holds the probe holders and both clamshells on one 177 × 88 mm plate. Delete what you don't need.
- **Changing a part:** edit the values at the top of a `gen_*.py` file and run it (needs `trimesh` and `manifold3d`). The raised GT logo comes from the scripts in `docs/models/branding/`.

## Bootloader recovery for a dead DME

This is a last resort for a DME that no longer answers on the K-line, not a normal way to read or write. It skips the DME's own software and talks to the loader built into its SAK-C167CR-LM processor. **The toolbox doesn't do this.** These notes are from documentation and have not been tried here:

1. With the power off, ground pin 24 of the 29F400BB flash chip, or pin 104 (P0L.4) of the processor.
2. Apply switched +12 V, wait 3 to 6 seconds, then remove the ground.
3. The processor waits on the K-line for a sync byte, then takes a small loader into its RAM.

- **What is known:** starting this family of processors by grounding a pin is public Infineon documentation.
- **What isn't:** the exact pin, timing and loader for this board. Guessing them can turn a recoverable DME into a dead one, so no command for it is included. A log of a real session would make one possible.
- **No protection:** boot mode can overwrite everything, including the immobiliser data. Only write that back to the exact ECU and car it came from. A wrong value doesn't unlock anything; the car just won't start.

## Files in this repository

| Path | What it is |
|---|---|
| `index.html` | the page |
| `xdf/` | 151 map definitions and their `index.json`. Keep it beside `index.html` |
| `dumps/` | sample reads for the Inspect tab: 16 stock MS42 `0110C6` files, one stock MS43 `430056` file (ISN blanked) and four M5.2 reads. A fifth M5.2 file is corrupted, kept for reference and not listed in the page |
| `ecutool.py`, `ecutool_gui.py` | the Python tool |
| `patches/ms43_patches.json`, `patches/ms42_patches.json` | EWS-bypass and checksum-bypass patch templates (blank, version-locked) |
| [`BENCH_TEST_MS43.md`](BENCH_TEST_MS43.md) | the bench test for cable writing (MS43 full flash now proven on a real ECU; MS45 still untested) |
| `findings/` | how everything was worked out, with scripts to repeat the checks |
| `tunes/` | the values of the MS43 performance preset. Keep it beside `index.html` |
| `tools/` | scripts and data that build the map definitions, `build_ms43_preset.js`, which makes the MS43 preset, and `check_basic_maps.js`, which checks that the page and the Python tool agree on the Basic maps. The page doesn't use them |
| `firmware/`, `docs/` | EEPROM programmer firmware, wiring, printable parts and screenshots |

To run the page on your own computer, serve the folder over HTTP, for example with `python -m http.server`. Opened as a plain file, it can't load the built-in definitions and sample dumps.

**In `findings/`:**

| File | About |
|---|---|
| [`FINDINGS.md`](findings/FINDINGS.md), `01` to `06` | BMW's diagnostic files: disassembler, seed/key and flash jobs, job lists, MS45 firmware |
| [`07`](findings/07_MS45_region_map.md), [`17`](findings/17_MS45_checksums.md) | MS45 memory map; checksums |
| [`08`](findings/08_MS42_MS43_flash_authoritative.md), [`19`](findings/19_MS43_flash_fieldencoding.md) | MS42 and MS43 flash procedure. `19` is the current one |
| [`09`](findings/09_S54_flash/S54_FLASH.md), [`20`](findings/20_MSS5x.md) | S54 memory commands; MSS5x checksums and maps |
| [`10`](findings/10_MS43_checksums.md), [`13`](findings/13_MS43X001_definition.md) | MS43 checksums; MS43X001 |
| `11`: [checksums](findings/11_M52_checksums.md), [maps](findings/11_M52_maps.md) | M5.2 |
| `12`: [checksums](findings/12_MS41_checksums.md), [maps](findings/12_MS41_maps.md) | MS41 |
| [`14`](findings/14_M17.md), [`18`](findings/18_older_DMEs.md) | M1.7; older Motronic and MS40 |
| [`15`](findings/15_BMS46.md), [`16`](findings/16_BMS43.md) | BMS46; BMS43 |
| [`21`](findings/21_more_definitions.md) | MS42, MS43, MS45, MSS52 and further MS41 definitions |
| [`22`](findings/22_EWS_delete.md) | EWS (immobiliser) delete: per-ECU status, evidence, what each still needs |
| [`23`](findings/23_MS43_live_layout.md) | MS43 live-data reply (`12 0B 03`): which byte is which value, and how the layout is detected |
| [`25`](findings/25_MS41_live_layout.md) | MS41 live-data reply: layout, and why the temperatures need the ECU's own sensor table |
| [`26`](findings/26_M52_flash.md) | M5.2 calibration write: commands, login, programming voltage, and what happens when a write is cut off |

## Diagnostic trace attempt

An attempt to record a real diagnostic session with an E46 328i (MS42, `MS420DS0.PRG`) never reached the ECU. The interface failed to start (`IFH_0018`), most likely because of the COM port or an unpowered DME.

The software then ran in simulation, which only reads BMW's file. That confirmed the file's list of 187 jobs, and that none of them reads or writes the flash. Those jobs are in separate programming files, covered in `findings/08`.

BMW's own `.ipo` flash scripts are left out on purpose. They are proprietary, and nothing here is taken from them.

## Privacy, disclaimer and licences

- **[Privacy](PRIVACY.md):** no uploads, accounts, analytics, cookies or trackers.
- **[Disclaimer](DISCLAIMER.md):** provided as is. The author and GT Drones are not responsible for damage of any kind, including bricked ECUs, a desynced immobiliser, or legal and emissions problems. Only work on hardware you own or are authorised to work on.
- **Licence:** [MIT](LICENSE), except for some of the map definitions in `xdf/`. The MS41, MS42 and MS43 ones are [GPL-3.0](xdf/LICENSE-GPL-3.0.txt).
- **[Credits](CREDITS.md):** outside sources and their licences, file by file.
