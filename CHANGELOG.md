# Changelog

All notable changes to the BMW DME Toolbox (the web page, `ecutool.py` and `ecutool_gui.py`).
Dates are when the change merged. Source and definition credits live in [CREDITS.md](CREDITS.md).

## v2.0 beta — 2027-01-02

The release that turned the toolbox from a file inspector and editor into one that can also
read and write real ECUs over the cable. It stays **beta** until a car has run on an ECU
written by the cable writer; the MS43 full flash and the M5.2 calibration write have each run
once on a single bench DME with the engine not yet started.

### Added
- **Cable writing (experimental).** MS43 full flash over DS2, with erase, block-valid markers,
  finalize and a post-write integrity check; recorded as bench-proven on one ECU.
- **M5.2 (M44) calibration writing over the cable**, with a 14 V supply requirement, a
  programming-voltage check that proves the flash takes data, timestamped logging and a safe
  stop on a failed erase. Proven once on one bench DME; the engine has not been run on it.
- **M5.2 cable read** (read-only), about 3× faster after tuning, decoding its live values, and
  stopping when the wrong ECU is selected.
- **Use the K-line cable from an Android phone** (FTDI over WebUSB), so reading, editing and
  writing work from a phone as well as a computer. Writing from a phone is not yet proven on a
  real ECU.
- **MS43 performance preset** on the Tuning tab: the values of a tuned 3.0 (M54B30) in one step.
- **M5.2 performance preset** on the Tuning tab: a tuned M5.2 (M44) calibration, applied only
  when every map it touches still holds a known factory value, with the calibration checksum
  corrected on save. Not proven on a running engine, and the tune's original author is unknown.
- **`ecutool.py preset`**: applies a built-in preset (MS43 or M5.2) to a bin file offline and
  fixes the calibration checksum. Its output matches the web page byte-for-byte.
- **Wireless live display** for MS41, MS42, MS43 and M5.2, with companion firmware and hardware.
- **Graphical Tuning tab**: an editable 3D surface (for two-axis maps) and 2D lines, full map
  names and descriptions, maps grouped into Basic and Advanced, and per-gear rev limiters.
- MS43: decode all live values, read and name the fault list, and read the MS43 ISN location
  (read-only). M5.2 checksum verify and correct. Read 93C86 EEPROMs.
- MS43 EWS-delete methods (program-side), surfaced in the Patches tab for confirmed software.
- How-to instructions on the page and in the PDF guide; a stock MS43 430056 reference dump.

### Changed
- The OBD/cable write path is enabled at the owner's request for the MS43 full flash, the MS45
  calibration and the M5.2 calibration; MS45 and phone writing remain unproven on a real ECU.
- Source and definition credits moved out of the README and the tools into CREDITS.md.
- Version set to 2.0 beta across the page, the README and both Python tools.

### Fixed
- MS43 flash reliability on a real car: wait for the erase to finish before prepare, re-assert
  security access if it drops mid-flash, a long read timeout for prepare, write the block-valid
  markers correctly, and a marker-write regression.
- MS43 full reads no longer show a false "UNVERIFIED"; the 430056 read is correctly identified
  as a tuned file, not a stock reference.
- Gate the MS43/MS45 OBD write on the ident and checksums before writing.
- Offer the 3D surface only for maps with two axes.
- Corrected stale disclaimer and privacy notes.

## v1.0 — December 2026

Initial release: a browser page and a Python toolchain (`ecutool.py`, `ecutool_gui.py`) for
inspecting, comparing and editing BMW DME files and correcting their checksums, covering
Siemens MS40–MS45, the M cars' MSS50–MSS54, the M43's BMS43 and BMS46, and Bosch Motronic from
the early chips to M5.2. Everything runs locally; no file is uploaded.
