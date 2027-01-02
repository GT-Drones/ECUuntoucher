# Disclaimer — use at your own risk

**BMW DME Toolbox** is provided free of charge, "AS IS", without warranty of any
kind, express or implied, including but not limited to the warranties of
merchantability, fitness for a particular purpose, and non-infringement.

## No liability

To the maximum extent permitted by law, **the author and GT Drones accept no
responsibility and no liability for any damage, loss or cost of any kind** arising
from the use of, or inability to use, this software, its documentation, the 3D
models, the companion firmware, or the hardware designs — including but not
limited to:

- damaged, bricked, corrupted or non-starting engine control units (DME/ECU);
- a desynchronised immobiliser (EWS), lost ISN/EWS pairing, or a vehicle that
  will not start;
- damaged EEPROM chips, circuit boards, probes, programmers or other hardware;
- lost, corrupted or incorrect data, tunes or backups;
- any damage to a vehicle, property, or injury to persons;
- any consequential, incidental or indirect loss.

**You use this project entirely at your own risk.** You are solely responsible for
everything you do with it, for verifying that any file, dump, checksum or
procedure is correct before acting on it, and for keeping your own verified
backups.

## Experimental and unverified features

Several parts of this project are explicitly experimental and have not been
verified on real hardware, including the OBD flash **write** path (enabled at
the owner's request for the MS43 full flash, the MS45 calibration and the M5.2
calibration — the MS43 full flash and the M5.2 calibration have each run once on
a single bench DME, with the engine not run on them yet, and the MS45 write is
unproven), the OBD flash **read** (backup) path, the K-line live-data and
fault-memory functions, the bootloader (BSL) recovery notes, the EEPROM
programmer firmware, the wireless live-display firmware and hardware, and some
map definitions. Treat anything marked experimental or unverified as a starting
point to be proven on a spare/bench unit — never on a vehicle you depend on.

## Your responsibility

- Only read or write an ECU, chip or vehicle that **you own** or are authorised to
  work on.
- Immobiliser (ISN/EWS) data must only ever be written back to the exact ECU and
  vehicle it was read from. Do not use this project to misappropriate, clone or
  defeat vehicle security.
- You are responsible for complying with all applicable laws and regulations,
  including those covering vehicle emissions, road-legality, tampering and
  warranty. Modifying engine calibration may make a vehicle illegal to use on
  public roads.

If you do not accept these terms, do not use this project.
