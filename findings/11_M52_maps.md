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
  and `6F` intake air (x0.75 - 48 °C), `74` battery (x0.0943 V), `68` throttle (x0.39 %). `E0` and `EB` are
  scratch bytes that different maps use for different signals. Other inputs are not identified.
- **steps** are differences counted back from 256: the last breakpoint is `256 - last step`, and each earlier one
  is the next breakpoint minus its own step. This is what RomRaider calls `bosch_subtract`.

A few entries are an axis alone, shared by the entries after it (knock and one 5 x 5 map). Which axis goes with
those curves is taken from their order and matching length.

**Why this is right:** the counts read from the headers make every map end exactly where the next begins, for all
map entries in all three calibrations. The breakpoints always ascend and land on round values (3600, 4000 and
6000 rpm; -30, 0, 20 and 60 °C). The addresses and sizes also equal the ones published in `ba114/M5.2`.

## Names
Names and scalings come from `ba114/M5.2` and were not re-derived. Changes made here:

- **Knock Detection Factor** is 4 curves of 16 speeds, not 16 rows of 4: the directory points to each curve.
- **Calculated TPS** down axis is throttle in %, not rpm.
- **USA maps** the source does not list were matched to the EU ones by position, axes and values: Closed Loop
  Maximum Load, Calculated TPS, Calculated Load, Alpha-N IAT Compensation, Idle Detection, Full Load Detection
  and three idle speed targets. Two more idle targets could not be told apart and are titled "Unconfirmed".
- **Unidentified maps** are every other directory entry, titled by number, axes and size, with raw values.

## In the XDF files
XDF has no axis type for this, so each axis carries a `BOSCHAXIS` element that the page reads live, plus fixed
labels with the stock breakpoints for other editors. The files have not been opened in TunerPro. If the input and
count bytes are not where the definition expects, the page says the map does not match. "Find best match" uses the
same test: the right definition scores 100% on each read and the wrong ones 0%.

## Limits
- Axes are shown but not editable.
- No edited map has been run on an ECU.

Rebuild: `python tools/build_m52_xdf.py`. It stops if any map does not fill its slot.
