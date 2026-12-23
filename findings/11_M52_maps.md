# Bosch M5.2 (M44) maps

How the three M5.2 definitions in `xdf/` are built. Offsets are into the 16 KB calibration; add `0x8000`
for a 128 KB read. Checked on the four clean reads in `dumps/`.

## The map directory
The calibration lists its own maps. The directory is a run of ascending little-endian ECU addresses, and its
first word is its own address.

| Hardware | Directory | Entries after the first |
|---|---|---|
| 40 (EU, 0261203667) | `0x0D32` | 232 |
| 34 (EU, 0261203667) | `0x0D30` | 232 |
| 23 (USA, 0261203668) | `0x0C44` | 204 |

Entry numbers mean the same thing in 40 and 34, whose maps sit 2 bytes apart. The USA numbering differs.

## Map layout
`[input][count][steps]`, then either the values, or a second `[input][count][steps]` and then the values.
With two axes the first runs down and the second across, stored row by row.

- **input** is the ECU's RAM address of the axis signal: `6C` engine speed x40, `71` load x0.05 ms, `73` coolant
  and `6F` intake air (x0.75 - 48 °C), `74` battery (x0.0943 V), `68` throttle (x0.39 %), `6B` air flow (x4 kg/h), `6D`
  idle speed error (x10 rpm), `AD` idle speed target (x10 rpm). `E0`, `E2` and `E4` are scratch bytes that different
  maps use for different signals. Other inputs are not identified.
- **steps** are differences counted back from 256: the last breakpoint is `256 - last step`, and each earlier one
  is the next breakpoint minus its own step. This is what RomRaider calls `bosch_subtract`.

A few entries are an axis alone, shared by the entries after it (knock and one 5 x 5 map). Which axis goes with
those curves is taken from their order and matching length.

**Why this is right:** the counts read from the headers make every map end exactly where the next begins, for all
map entries in all three calibrations. The ECU's own lookup routine (`0x2936` in the USA read for one axis, `0x29B0`
for two) adds the steps back from the last one in the same way. The breakpoints always ascend and land on round values (3600, 4000 and
6000 rpm; -30, 0, 20 and 60 °C). The addresses and sizes also equal the ones published in `ba114/M5.2`.

## Names
About 30 map names and their scalings come from `ba114/M5.2` and were not re-derived. Changes made here:

- **Knock Detection Factor** is 4 curves of 16 speeds, not 16 rows of 4: the directory points to each curve.
- **Calculated TPS** down axis is throttle in %, not rpm.
- **USA maps** the source does not list were matched to the EU ones by position, axes and values.
- **Idle Speed - Unknown A, B, C** now have names, from the program: the target with the A/C on, the target while
  starting, and a speed threshold used while starting (not a target). The two USA idle targets that could not be told
  apart are settled the same way.
- **Unidentified maps** are every other directory entry, titled by number, axes and size, with raw values.

## Names from the program code
The other names (the `TRACED` list in `tools/build_m52_xdf.py`) come from the program itself. Every map read passes
twice the entry number to a lookup routine, so each read can be tied to its map, and the code around it shows when the
map is used and what happens to the result. This was done on the hw 40 and hw 23 full reads. The hw 34 file is a
calibration only, so its names rest on having the same map numbering as hw 40.

A name is given without a warning when the code shows the role directly. Examples, from the hw 40 read:

- **Part throttle fuel and ignition pairs** (`0xDB97`, `0x1A2ED`): the ECU reads a 0-255 share by coolant temperature and
  blends the two maps with it. So Part Throttle 1 and Ignition Variant 1 are the cold maps, and 2 the warm ones. The
  source did not say which was which.
- **Fuel Scalar - Full Load**: the USA program reads directory entry 38 when the full load flag is set. The EU program
  reads a plain list instead (`0xDB6B`), which is not in the directory: 78 values from 800 rpm in steps of 80, at
  `0x900` (hw 40) and `0x8FE` (hw 34). It agrees with the USA map to within one count at 21 of its 22 speeds; the last
  differs by two.
- **Ignition Efficiency** and **Ignition Retard for Wanted Efficiency** are the same curve with its axes swapped.
- **Catalyst Temperature Model**: air flow, mixture, ignition efficiency and road speed are combined into one value,
  and that value blocks the overrun fuel cut and gates the rear O2 heater.

When the role is inferred from the shape of the values or from nearby code, the description starts with "Likely, not
certain". That is 58 of the 174 EU names and 49 of the 146 USA names. Values are left raw where the scale is not proven.

## In the XDF files
XDF has no axis type for this, so each axis carries a `BOSCHAXIS` element that the page reads live, plus fixed
labels with the stock breakpoints for other editors. The files have not been opened in TunerPro. If the input and
count bytes are not where the definition expects, the page says the map does not match. "Find best match" uses the
same test: the right definition scores 100% on each read and the wrong ones 0%.

## Limits
- Axes are shown but not editable.
- No edited map has been run on an ECU.

Rebuild: `python tools/build_m52_xdf.py`. It stops if any map does not fill its slot.
