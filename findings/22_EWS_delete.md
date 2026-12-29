# EWS delete (immobiliser delete) — what is worked out, and what still needs a bench test

This is for an engine swap or a track car **you own**, so a DME runs without being
paired to that car's EWS module and key. It is the same byte-patch method as the
rest of the toolbox: version-locked, expected-original guarded, and applied only
to bytes that have been **derived and checked**. The bytes below come from public
open-source patchers and were then **cross-checked against our own stock reads**;
none are fabricated, and none are bench-tested in this project.

> ⚠️ EWS delete is also how a stolen DME is made to run. Only do this on hardware
> you own or are authorised to work on. See [DISCLAIMER.md](../DISCLAIMER.md).

## What EWS delete actually is, and where it lives

A paired DME will not release fuel and spark until it has exchanged its stored
secret with the car's EWS/immobiliser module. Two separate things in the DME must
not be confused:

1. **The pairing data (ISN / secret).** This lives in the DME's **boot/EWS
   region**, the one-time-programmable area the toolbox never writes over OBD.
   Changing it is "virginising", a boot-mode job this toolbox does not do. An EWS
   *delete* does **not** touch this area.

   On the MS43 this secret sits at file **`0x3ED4–0x3ED9`** (inside the boot
   region, below the `0x4000–0x7FFF` adaptation block). A **full OBD read does
   capture it** — it is readable flash, not behind the live-memory window — so
   you can check pairing read-only without boot mode: a **paired** DME shows
   real, non-`FF` bytes there; a **virginised** one (or a stripped library-grade
   dump) reads `0xFF`. The `0x4000–0x7FFF` adaptation block reads `0xFF` on every
   stock library read we hold, so `FF` there is normal, **not** a missed read —
   the ISN is not stored in that block. Rewriting `0x3ED4–0x3ED9` still needs
   boot mode (RomRaider [t=14219](https://www.romraider.com/forum/viewtopic.php?t=14219),
   [p=131569](https://mailserver.romraider.com/forum/viewtopic.php?p=131569));
   the toolbox never writes it.
2. **The program-side check.** Code in the DME **program** region reads the EWS
   result and branches: paired → run, not paired → block. An EWS *delete* is a
   small edit to **this code** so it always takes the "run" branch. On the MS42
   and MS43 this is in the program region, so a verified MS43 delete would be an
   **OBD** job (the MS42 is bench-only here for other reasons).

## The bytes, and how they were checked

Public, open-source immobiliser patchers carry per-version offsets and bytes:

- **MS43:** [`ayyo42069/MS43EWSPATCHER`](https://github.com/ayyo42069/MS43EWSPATCHER)
  — software `430037`, `430056` (`5WK90015`/`5WK90017`), `430066`, `430069`.
- **MS42:** [`ayyo42069/MS42EWSPATCHER`](https://github.com/ayyo42069/MS42EWSPATCHER)
  — software `0110AD`, `0110C6`, `0110C7`, `0110CA`.
- **MS41/MS42/MS43 ISN/VIN + IMMO:** [`sprytnyk/mscoder`](https://github.com/sprytnyk/mscoder)
  (states IMMO bypass for MS42 `0110C6` and MS43 `430069`).

We did not take those on trust. For every version we hold a stock read of, the
patch's **`original` bytes were confirmed to be present at the stated offset** in
every one of our reference reads (`scripts/ews_region_diff.py --verify`):

| ECU / software | Offset(s) | `original` matches our reads? |
|---|---|---|
| **MS43 430069** | `0x600D8` (Jump), `0x53BF8` (Code), `0x70A6E` (DTC) | **yes — all 13 stock `430069` reads** |
| **MS43 430056** | `0x57D76` (Jump), `0x53BB2` (Code), `0x70A14` (DTC) | **yes — the three delete offsets hold their stock `original` bytes.** But see the note below: the only `430056` read checked is a **tuned** `5WK90015` file, not a stock reference |
| **MS42 0110C6** | `0x283BA` (EWS) | **yes — all 16 stock `0110C6` reads** |
| MS43 430037 / 430066 | see patchset | no stock read here — unconfirmed by us |
| MS42 0110AD / 0110C7 / 0110CA | `0x26A0C` / `0x283BA` | no stock read here — unconfirmed by us |

> ⚠️ **The `430056` row's reference is not a stock dump.** The only `5WK90015`
> read checked is a **tuned** file: it has altered calibration maps and a
> ROM-checksum defeat in the program (the conditional branch that reacts to a
> checksum mismatch is NOP'd in both the boot and program CRC routines). Its
> EWS-delete offsets happen to sit at their stock `original` bytes, so the
> offset check is valid; but this file **must not be treated as a stock
> `430056` reference**. The project holds **no** stock `430056` read. (Its
> immobiliser routine also has an edited entry whose effect is unresolved — it
> may be part of the checksum defeat or a pairing bypass; EWS status there is
> **unsettled**, not confirmed deleted.)

The expected-original guard means an unconfirmed entry is still **safe**: applied
to the wrong file it is rejected, not written.

### How the MS43 delete works (decoded)

The MS43 is a C167. Program file offset `F` maps to CPU address `F + 0x80000`
(findings/19). The delete is a trampoline:

- **Jump** at `0x600D8`: the stock bytes `DA 0A 6C DD` are `CALLS 0x0A, 0xDD6C`
  (call the EWS-check routine at CPU `0xADD6C` = file `0x2DD6C`). Patched to
  `DA 0D F8 3B` = `CALLS 0x0D, 0x3BF8`, i.e. the call is redirected to the stub at
  CPU `0xD3BF8` = file `0x53BF8`.
- **Code** at `0x53BF8`: free space (`00 00 FF…`) is filled with a short stub
  (`DA 0A E4 FC 0E 1A DB 00`) that calls into the routine past the immobiliser
  gate and returns (`DB 00` = `RETS`), so the DME always continues as "authorised".

Both edits are in program **code**, not in the pointer-referenced `_mon`
parameter set (findings/10), and the field patcher recomputes no `_mon` sum — so
`touches_mon` is `false`. The MS42 edit is the same idea done **in place** at
`0x283BA`.

### Verified end to end (in the tool, not on a car)

Applying `ews_bypass` to a real `430069` read (`--force-unverified`) writes the 12
bytes, the tool recomputes the program CRC16 (`0x727E → 0x2C1F`), and `inspect`
reports all three CRC16 OK on the result. The page's patch engine and `ecutool.py`
produce a **byte-identical** output. The MS42 `0110C6` path is the same (program
CRC16 `0xF347 → 0x483E`, result valid). So the file the toolbox makes is
well-formed and checksum-correct — what remains is a real start-and-run test.

## Why these stay `verified: false`

`verified: true` in this project means **bench-tested on a DME**. No one here has
started a car on these bytes. A well-formed, checksum-correct patch can still fail
on the car (a subtlety in the stub, a second check, a stored fault). So the tool
keeps refusing them unless you pass `--force-unverified` (CLI) or tick the
unverified box (page) — the deliberate "my own bytes, my own car" override. Flip a
patch to `verified: true` only after it starts and runs cleanly on **your** ECU.

## Per-ECU status

| ECU | Flash path here | EWS delete | What's left |
|---|---|---|---|
| **MS43** (M54) | **OBD** (program + cal) | **Filled.** `430069` offsets+originals confirmed on 13 stock reads; `430056` (`5WK90015`) offsets confirmed against a **tuned** `5WK90015` read (not a stock reference — see note above); `430037`/`430066` filled from source, unconfirmed here. | Bench/car test, then `verified: true`. |
| **MS42** (M52TU) | bench now, OBD later | **Filled.** `0110C6` confirmed on 16 reads; `0110AD`/`0110C7`/`0110CA` filled from source, unconfirmed here. | Bench/car test; and the MS42 OBD write path. |
| **MS41** (M52) | bench (boot mode) | **Method known, not shipped.** The community delete is a coding bit, not a code patch: set bit 7 (`+0x80`) of the EWS coding byte ("byte 8") — e.g. stock `0x07` → `0x87`, `0x14` → `0x94`. The byte's other bits are per-car (auto/manual, SAP, O2), so the stock value differs between ROMs; it is not a fixed original→patched patch. | A real MS41 read to pin the byte's file offset and confirm its stock value, then bench. |
| **MS45** (N42/N46) | OBD **cal only** | **Not filled.** Paid services exist; no public offsets found. The delete sits in the PowerPC **program**, which this toolbox does **not** flash. | Program-side derivation **and** a bench/BDM flash path. |
| **M5.2 (M44)** | bench | **Not filled.** Sold as a file service; no public byte-level offset found. We hold two M5.2 full reads, so a located offset could be checked here. | The offset (from a disassembly or an active-vs-deleted read pair), then bench. |
| **MSS50 / MSS52 / MSS54** | bench only | **Not filled.** File services exist; the community XDFs ([saildot4k/MSS54-XDFs](https://github.com/saildot4k/MSS54-XDFs)) document only **DTC suppression**, not the EWS check itself; no OBD path worked out (findings/20). | A flash path **and** derivation. |
| **BMS43 / BMS46** (M43) | bench only | **Not filled.** No public offsets found. | A flash path **and** derivation. |
| **MS40 / older Motronic** | chip / EPROM | **n/a.** Pre-immobiliser or EWS1; no program-side EWS gate to delete. | — |

## Wider search for the not-filled ECUs

What turned up when looking past ready-made files (forums, patcher repos, XDF notes):

- **MS41 — a documented method, not bytes.** RomRaider threads describe the delete
  as a single coding bit: bit 7 (`+0x80`) of the EWS coding byte, called "byte 8"
  in the RomRaider "Control Bits". Reported stock values vary by car (`0x07`,
  `0x14`, auto `0x94`, manual `0x96`), which is why it is a per-car bit-set, not a
  fixed patch, and why we can't ship it as one without an MS41 read to pin the
  offset and confirm the stock value. Sources:
  [romraider t=11675](https://www.romraider.com/forum/viewtopic.php?f=42&t=11675),
  [t=15523](https://www.romraider.com/forum/viewtopic.php?f=58&t=15523),
  [t=17164](https://www.romraider.com/forum/viewtopic.php?f=42&t=17164).
- **MSS54 — XDFs cover DTC suppression, not the EWS check.** The community XDF repo
  and its wiki ([saildot4k/MSS54-XDFs](https://github.com/saildot4k/MSS54-XDFs),
  "DTC Deletion Strategies") only change how a stored fault is reported; the one
  EWS mention is a DTC group suffix (`0x34` = "enabled/EWS, immobilizer"). No EWS
  gate offset, and we hold no S5x firmware read (only the diagnostic `MSS54DS0.prg`).
- **MS45, M5.2, BMS43/BMS46 — file services only.** EWS delete is offered as a paid
  file service for all of them, but no public byte-level offset was found. The MS45
  delete would be in the PowerPC program, which this toolbox does not flash.

So nothing here could be cross-checked against a real read and turned into a patch;
the MS41 method is recorded above for whoever has a read to finish it.

## If you are finishing one of these yourself

1. Read your own DME twice and keep an untouched backup (hash-compare the two).
2. Load it, load the matching patchset (or the built-in template), and apply with
   the unverified override. Boot and program CRC16 are corrected automatically;
   a calibration edit (e.g. the DTC byte) also corrects the calibration CRC16.
3. Start and run the car. Only then set `verified: true` for that software.
4. For a software we have **not** confirmed here, double-check the `original`
   bytes the tool reports against your own read before trusting the offset.

Scripts: [`22_EWS_delete_scripts/ews_region_diff.py`](22_EWS_delete_scripts/ews_region_diff.py)
(`--verify` checks the offsets above against a directory of stock reads).
