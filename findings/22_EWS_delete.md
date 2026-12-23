# EWS delete (immobiliser delete) — what is worked out, and what still needs a real read

This is for an engine swap or a track car **you own**, so a DME runs without being
paired to that car's EWS module and key. It is the same byte-patch method as the
rest of the toolbox: version-locked, expected-original guarded, and applied only
to bytes that have been **derived and bench-tested on a real dump**. Nothing here
fabricates an offset.

> ⚠️ EWS delete is also how a stolen DME is made to run. Only do this on hardware
> you own or are authorised to work on. See [DISCLAIMER.md](../DISCLAIMER.md).

## What EWS delete actually is, and where it lives

A paired DME will not release fuel and spark until it has exchanged its stored
secret with the car's EWS/immobiliser module. There are two separate things in
the DME, and they must not be confused:

1. **The pairing data (ISN / secret / sync counter).** This lives in the DME's
   **boot/EWS region**, the one-time-programmable area the toolbox never writes
   over OBD. Changing it is "virginising", a boot-mode job this toolbox does not
   do. An EWS *delete* does **not** touch this area.
2. **The program-side check.** Code in the DME **program** region reads the EWS
   result and branches: paired → run, not paired → block (or limp/no-start). An
   EWS *delete* is a small edit to **this code** so it always takes the "run"
   branch. On the MS43 this is in the program region, which the toolbox *can*
   flash over OBD — so a verified MS43 EWS-delete patch would be an OBD job, not
   a bench job.

So the patch we are filling in is a **program-section** edit. It belongs in the
patchset as the `ews_bypass` template, alongside the checksum bypass.

## What the files we have actually show (evidence)

- **BMW's EWS diagnostic model is real and in the repo.**
  [`06_job_catalogues/EWS4_DME.txt`](06_job_catalogues/EWS4_DME.txt) (decoded from
  `EWS4_DME.prg`) carries the EWS3/EWS4 status jobs the modules expose:
  `STAT_EWS3_ACTIVE`, `STAT_EWS4_ACTIVE`, `STATUS_EWS`, `STATUS_EWS4_SK`,
  `STEUERN_EWS4_SK`, `UNLOCK_CLIENT_SK`, etc. This confirms the handshake states
  but is the **diagnostic** side (BEST/2 bytecode), not the DME firmware that does
  the gating. It gives no DME offset.

- **No seed/key protects flashing.** Confirmed in the authoritative programming
  SGBDs ([`08`](08_MS42_MS43_flash_authoritative.md)) and the seed/key work
  ([`02`](02_seed_key)): the MS42/MS43 "seed_key" job is engine-adaptation status,
  not crypto. So an EWS-delete patch can be flashed the normal way once it exists;
  there is no unlock to solve first.

- **Our 13 stock MS43 `430069` images do not expose a live pairing.** Diffed byte
  for byte (`scripts/ews_region_diff.py`):

  | Region | 0x00000–0x6FFFF (boot + program) | 0x70000–0x7FFFF (calibration) |
  |---|---|---|
  | Across the 13 bins | **byte-identical** | varies by engine/market |

  The boot/EWS region holds real C167 code and is **identical** across all 13.
  That means these are stock *software* reference images with a uniform EWS/ISN
  state, not 13 individually-paired car reads. We therefore cannot (a) read a real
  ISN, (b) watch an EWS handshake, or (c) derive the delete by diffing a
  paired image against a deleted one — the two reference points don't exist in
  this set.

- **No community EWS offset is hiding in the repo either.** No XDF in `xdf/` and
  no map JSON in `tools/` defines an EWS/immobiliser parameter (`ews_region_diff.py`
  greps for it). So there is nothing here to copy, verified or not.

## Why the patch is still a blank template

To fill `ews_bypass` with real bytes and set `verified: true`, we need **one** of:

- **A disassembly of the program region** that identifies the EWS-result branch,
  so we know the exact bytes and that flipping them always takes the run branch.
  The project's disassembler ([`01_tool/best2dis.py`](01_tool/best2dis.py)) decodes
  BMW's BEST/2 diagnostic bytecode, **not** C167/C166 firmware, so it can't do
  this today.
- **Two real reads to diff:** one EWS-active dump and one already EWS-deleted dump
  of the *same* software, so the delete shows up as the bytes that changed. We
  have neither in the reference set.
- **A bench/car test** of a candidate edit (does the DME start with no EWS, and
  still run cleanly?). Nothing in this repo has been run on a DME.

Any byte we wrote without one of these would be a guess, and a wrong EWS-delete
edit can leave a DME that won't start. The tool is built to refuse exactly this:
a template is rejected, and `verified: false` is rejected unless you pass
`--force-unverified` for bytes **you** derived and tested. We keep it that way.

## Per-ECU status

"Worked out" = we have evidence here. "Needs" = the concrete next step to fill the
patch. None of these have a verified EWS-delete byte yet.

| ECU | Flash path in this toolbox | Where the delete would live | Status / next step |
|---|---|---|---|
| **MS43** (M54) | **OBD** (program + cal) | program region (OBD-flashable) | Template ready, version-locked to `430069`. **Needs** a C167 disassembly of the program EWS branch, or an active-vs-deleted read pair, then a bench/car test. |
| **MS42** (M52TU) | bench now, OBD later | program region | Template added (`patches/ms42_patches.json`), locked to `0110C6`. Same flash routine as MS43. **Needs** the same derivation + test. |
| **MS41** (M52) | bench (boot mode) | program region | Immobiliser DME. No template yet. **Needs** derivation + test; delete, if found, would be written in boot mode here. |
| **MS45** (N42/N46) | OBD **calibration only** | program region (PowerPC) | The delete would sit in the **program**, which this toolbox does **not** flash on the MS45 (BDM/bench only). So even a verified byte couldn't be applied over OBD here. **Needs** program-side derivation **and** a bench flash path. |
| **M5.2 (M44)** | bench | program region | EWS generation not confirmed from our files. **Needs** derivation + test. |
| **MSS50 / MSS52 / MSS54** (S50/S52/S54) | bench only | program region | No OBD procedure worked out; MSS54 programming file not available to the project ([`20`](20_MSS5x.md)). **Needs** both a flash path and the derivation. |
| **BMS43 / BMS46** (M43) | bench only | program region | No OBD procedure worked out. **Needs** both. |
| **MS40 and older Motronic** | chip / EPROM | — | Pre-immobiliser or EWS1 on most; no program-side EWS gate to delete in the same sense. Out of scope. |

## If you are filling this in yourself

1. Read your own DME twice and keep an untouched backup (hash-compare the two).
2. Work out the EWS-result branch in the program region, or diff an active read
   against a known-deleted read of the **same** software number.
3. Put the exact `offset`, `original` (the stock bytes at that offset) and
   `patched` bytes into the patchset, set `verified: true` only after a bench/car
   test, and keep `touches_mon` honest (true if the offset is inside the program
   `_mon` summed set — the MS43 `_mon` addition at `0x6FDAE` is not recomputed
   here, see [`10`](10_MS43_checksums.md)).
4. Apply with the Python tool or the Patches tab; boot and program CRC16 are
   corrected automatically. For bytes you derived but have not yet set
   `verified: true`, `--force-unverified` is the explicit, deliberate override.

Scripts for the diffs above: [`22_EWS_delete_scripts/ews_region_diff.py`](22_EWS_delete_scripts/ews_region_diff.py).
