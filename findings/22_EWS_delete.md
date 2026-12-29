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
| **MS43 430056** | Method A `0x57D76` (Jump), `0x53BB2` (Code); Method B `0x32040` (entry); `0x70A14` (DTC) | **yes — confirmed against a genuine stock `430056` (`5WK90015`) reference read now held in the project.** Both methods' `original` bytes match the stock reference and both recompute to valid boot/program/cal CRC16 |
| **MS42 0110C6** | `0x283BA` (EWS) | **yes — all 16 stock `0110C6` reads** |
| MS43 430037 / 430066 | see patchset | no stock read here — unconfirmed by us |
| MS42 0110AD / 0110C7 / 0110CA | `0x26A0C` / `0x283BA` | no stock read here — unconfirmed by us |

> ✅ **The `430056` offsets are now confirmed against a genuine stock read.**
> The project now holds a genuine **stock `430056` (`5WK90015`) reference** (all
> three CRC16 valid, delete offsets unpatched). Both EWS-delete methods below
> hold their stock `original` bytes at the stated offsets in it, and applying
> either one to the stock reference recomputes to valid boot/program/cal CRC16.
>
> This also **resolves** the earlier open question. A **tuned** `5WK90015` read
> we also hold had an edited immobiliser-routine **entry** at `0x32040` whose
> effect was unsettled. Diffing that read against the stock reference now shows
> the entry's stock bytes `88 70 88 60 8A 19 02 90` overwritten with
> `DA 0B B8 3F 9E 19 DB 00` — i.e. the same authorise-and-return stub Method A
> writes to free space, but written **in place** at the routine entry. It is an
> **entry-patch EWS delete** (**Method B** below), not a checksum artefact.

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

### Two ways to do it on 430056: Method A (trampoline) and Method B (entry patch)

For `430056` the toolbox offers **two** EWS-delete options. They land the DME in
exactly the same "always authorised" state; they differ only in *where* the stub
goes. Both recompute the boot/program/cal CRC16 — neither disables a checksum
check — and both leave the ISN and bootloader untouched.

- **Method A — standard public EWS delete (`ews_bypass_430056`, recommended).**
  The trampoline above, adapted to `430056`: **Jump** at `0x57D76`
  (`DA 0B 40 20` → `DA 0D B2 3B`) redirects the EWS-check call to a **stub written
  in free space** at `0x53BB2` (`00 00 FF…` → `DA 0B B8 3F 9E 19 DB 00`). This is
  the method from `ayyo42069/MS43EWSPATCHER`.
- **Method B — entry-patch EWS delete (`ews_entry_patch_430056`).** Instead of a
  trampoline, the **immobiliser routine's own 8-byte entry** at `0x32040` is
  overwritten in place with the *same* stub bytes `DA 0B B8 3F 9E 19 DB 00`
  (stock there is `88 70 88 60 8A 19 02 90`). `DA 0B B8 3F` = `CALLS 0x0B, 0x3FB8`
  calls the helper at CPU `0xB3FB8` = file `0x33FB8` (left **stock**), and
  `DB 00` = `RETS` returns authorised. **Only those 8 bytes change** — the routine
  body from `0x32048` on, and the `0x33FB8` helper, stay stock. This is the exact
  variant observed in a captured running `430056` tune (see the resolved note
  above). It is the same idea as the MS42 in-place edit at `0x283BA`.

Method B's `touches_mon` is `false` (the 8 bytes are program code, covered by the
program CRC16). Use **Method A** by default; Method B exists to match the captured
tune and for anyone who prefers an in-place edit with no free-space write.

### Verified end to end (in the tool, not on a car)

Applying `ews_bypass` to a real `430069` read (`--force-unverified`) writes the 12
bytes, the tool recomputes the program CRC16 (`0x727E → 0x2C1F`), and `inspect`
reports all three CRC16 OK on the result. The page's patch engine and `ecutool.py`
produce a **byte-identical** output. The MS42 `0110C6` path is the same (program
CRC16 `0xF347 → 0x483E`, result valid). So the file the toolbox makes is
well-formed and checksum-correct — what remains is a real start-and-run test.

For `430056` both methods were checked against the genuine stock reference read.
**Method A** (`ews_bypass_430056`) writes its 12 bytes and recomputes the program
CRC16 `0x2165 → 0x4C17`, all three CRC16 OK. **Method B** (`ews_entry_patch_430056`)
writes its 8 bytes at `0x32040` and recomputes the program CRC16 `0x2165 → 0x1F9D`,
all three CRC16 OK; the only bytes that change are the 8 entry bytes plus the
recomputed program CRC16 word (the `0x33FB8` helper is left untouched). Applying
Method B to the stock reference reproduces, byte for byte, the `0x32040` entry seen
in the captured running `430056` tune — strong field evidence that the method is
real and works, though this project has still not itself started a car on its own
application of it.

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
| **MS43** (M54) | **OBD** (program + cal) | **Filled.** `430069` offsets+originals confirmed on 13 stock reads; `430056` (`5WK90015`) confirmed against a **genuine stock `430056` reference** read, with **two** options — Method A (trampoline, recommended) and Method B (entry patch, as seen in a captured tune); `430037`/`430066` filled from source, unconfirmed here. | Bench/car test, then `verified: true`. |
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
