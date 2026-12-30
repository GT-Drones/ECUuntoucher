# MS43 OBD flash — bench-test procedure

> **Result 2026-12-30 — full flash passed on the bench.** An MS43 **full flash**
> ran end to end on a real MS43 (software **430056**) at 38400 baud and recovered
> a DME an earlier failed write had left non-running: both block-valid markers
> were set (program `90 48 24 42`, cal `42 24 48 90`), and afterwards the ECU id
> reads `7519308` and general values and fault memory answer. Scope: one ECU,
> bench only (engine not run). `procedure.benchProven.full` is now `true` in the
> `ms43` driver. Still open: cal-only as a standalone run, the engine running,
> and any other ECU. The procedure below stands for anyone repeating it on their
> own spare.

The purpose of this run is to **prove the MS43 flash on a spare DME.** The
writer is **enabled** (`procedure.verified` is `true` in the `ms43` driver in
`index.html`, at the owner's request). The full flash has now passed on one real
ECU (see the result note above), but a bad or interrupted write can still brick
the DME, and nothing here is proven on *your* ECU. This document is the procedure
to validate it safely and build confidence before trusting it on anything you
care about. Run it on a spare.

> **One rule above all:** do this on a **spare** MS43, never your running car's
> DME, and keep a full, verified backup before any erase. A bad or interrupted
> write bricks the ECU. The field-encoding is resolved and simulator-proven
> (`findings/19`), and the full flash has passed once on real silicon (2026-12-30),
> but that is one ECU on a bench — this test is how you prove it on your own.

## 0. What you need

- A **spare** MS43 (`430069`) DME. The bench unit in this project has corrosion
  under the Terminal-30 pin (see the diagnostics thread) — run the ident step
  first; if it will not talk, fix the power path before anything else.
- A bench power supply, 12–13.8 V, with enough current headroom (a healthy MS43
  idles around 150–200 mA with the relay latched).
- A **K+DCAN cable with a switch, genuine FTDI FT232RL**, switch set to the
  **K-line** position. (DS2 is single-wire K-line, 9600 8E1.)
- Bench wiring, cable OBD socket → ECU connector (X60001):
  - OBD **pin 7 (K-line)** → ECU **pin 3 (K-line)**
  - OBD **pin 16** → **+12 V**; ECU **pin 1 (T15)**, **pin 7 (T30)**, **pin 8 (T87)** → **+12 V**
  - OBD **pins 4/5** and ECU **pins 4/5/6** → common **ground**
- Chrome or Edge (the page talks to the cable over Web Serial).

## 1. Ident (no writing)

Non-destructive, ~30 s, and it clears the single biggest unknown — does the ECU
boot and talk.

1. Open the page, pick **MS43** at the top, go to the **K-line** tab, **Connect**.
2. Press **Ident**. You want an ident string + software version back.
   - **Reply:** the C167 booted and the K-line path is good. Continue.
   - **Silence:** stop. Fix power / the T30 corrosion first (diagnostics thread).

## 2. Full backup read (twice, hash-compared)

Still non-destructive. This proves the **read addressing and the file↔flash map**
(`findings/19`) on your actual ECU, and gives you the restore image.

1. Flash tab → **Backup (read-only)** → scope **Full image** → **Read ECU → backup**.
   - Try scope **Calibration region** first: about 4 minutes per pass, against
     about half an hour per pass for the full image (estimates). Keep the
     laptop awake.
   - The page asks for at most 123 bytes at a time, the ECU's limit
     (`findings/19`). Versions before 23 December 2026 asked for 224, so reload
     the page if a read stops at the first address.
2. The page reads the whole image **twice** and compares SHA-256. It only offers
   the file if both passes match. Save it. Keep it safe.
   - File `0xE000-0xFFFF` is not read and stays `FF`: the ECU shows its live
     memory there, which never holds still (`findings/19`). Versions before
     29 December 2026 did read it, so a good read came out `UNVERIFIED`.
   - If the passes differ, the log lists the places. Read again.
3. **Sanity-check the backup** before trusting it:
   - Load it on the **Inspect** tab: it must detect **MS43 / 430069** and show
     **all three CRC16 OK**. A backup that does not inspect clean is not a valid
     restore image — do not proceed.
   - If you have a known-good bench read of the same ECU (e.g. a chip/BDM read),
     compare them. They must match.
4. Only with a clean, verified full backup in hand do you go on.

## 3. Prove the write on the spare (calibration-only first)

The writer is already enabled, so you can run this directly. Do a
**calibration-only** write first (the lowest-risk path) of an image you can
verify, and confirm the read-back.

> **Note on the write ranges (resolved).** The writer stops at file `0x7FFEE`
> for the calibration and `0x6FFEF` for the program, the same ranges both
> reference flashers use (`findings/19`: 65519 / 393200 bytes). The 16 bytes at
> the top of each region (`0x7FFF0`, `0x6FFF0`) hold a 4-byte block-valid marker
> (`42 24 48 90` / `90 48 24 42`), not a checksum — the ECU's boot software
> writes it itself, so the flasher must not. The real CRC16 sit lower, inside
> the written range (`findings/10`). On the bench, after a write, read the
> region back: the marker should be set by the ECU, and all three CRC16 should
> verify (step 4 below).

1. Build the image: take the backup from step 2, make one tiny, reversible
   calibration change on the **Tuning** tab, **Save** (the page re-fixes the MS43
   CRC16), and keep both the original and the edited file.
2. The writer is already enabled, so no code change is needed to run it.
3. Flash tab → scope **Calibration only** → tick the *I have a full backup,
   stable 12 V, and this is a spare / bench DME* box → **Write to ECU**.
   - The page unlocks (DS2 security access), erases the cal sector `0x70000`,
     writes `file 0x70000–0x7FFEE`, then reads it back and byte-compares.
   - It must report **verified OK** and reset the ECU.
4. Power-cycle, Ident again, and read the cal back (step 2, scope Calibration):
   it must equal your edited file.
5. Confirm the ECU still **starts and runs** with the edited cal, then (optional)
   flash the original cal back and confirm again.

### Things to watch / confirm on the bench

- **Security unlock** — the seed reply length (expect 46) and that the computed
  key is accepted. If erase returns `0xA2`, the unlock did not take.
- **Cal-erase address discrepancy** (`findings/19`): the decompiled reference
  erases `0x90000` again before the *cal* prepare, where nfsx and the AM29F400
  sector map say the cal erase is at `0x70000`. We implement `0x70000`. Watch the
  erase sub-status; if the cal erase misbehaves, this is the first thing to
  revisit.
- **Timing** — erase can take seconds; the page polls the `0xA1` busy status.
- **Baud** — leave it at 9600 for the test; the high-rate switch is a speed
  optimisation, not needed to prove correctness.

## 4. Full (program + calibration) — only after cal passes

Repeat step 3 with scope **Full: program + calibration**. This erases/writes the
program section (`file 0x10000 → flash 0x90000`, ~384 KB) as well as the cal.
Boot and EWS are never touched. Verify read-back and that the ECU runs.

## 5. Record that it is bench-proven

The writer is already enabled, so there is no flag to flip. Record each result
in `procedure.benchProven` in the `ms43` driver in `index.html`, together with a
one-line note of the ECU, date and software version it was proven on, so the
page stops calling that path untested.

**Done for the full flash (2026-12-30):** `procedure.benchProven.full` is `true`
— full flash proven on a real MS43 (software 430056) at 38400 baud, both markers
set, ECU running and answering on the bench. **Still `false`:** `cal` (a
calibration-only write as a standalone run has not been separately proven).

If anything fails mid-write: **do not power-cycle.** Keep 12 V on, reconnect, and
re-flash the same range, or restore the backup with a bench/BDM tool.
