# MS43 OBD flash — resolved field encoding (full flash bench-proven 2026-12-30)

This note resolves the one thing that was still missing before an MS43 flash
could be bench-tested: the **exact telegram field-encoding and the flash↔file
address mapping**. It is written so the writer can be proven on a spare DME and,
only then, un-gated.

> **Update 2026-12-30 — full flash bench-proven.** An MS43 **full flash over DS2**
> ran end to end on a real MS43 ECU (software **430056**) at **38400 baud** and
> recovered it after an earlier failed write had left it non-running. Sequence:
> full backup → security unlock → erase/prepare/write program (393200 B) →
> erase/prepare/write cal (65519 B) → finalize/commit → post-finalize integrity
> check → reset. Both block-valid markers were set (program `90 48 24 42` @ flash
> `0x0EFFF0`, cal `42 24 48 90` @ `0x07FFF0`) and the application answered: ECU id
> reads `7519308`, general values and fault memory respond. **Scope of the proof:
> one ECU, bench only (engine not run).** MS43 cal-only as a standalone run, and
> MS45, remain unproven. The earlier failed attempt had committed only the cal
> block, not the program block; the fix was to erase/prepare/commit **both** (the
> second `0x90000` erase after the program write commits the program block, by
> analogy with the proven cal commit). The "shipped inert / simulator-only" notes
> below are historical.

**The writer is still shipped inert** (`procedure.verified = false`). Nothing
here unlocks it. Resolving the encoding and proving it against a *simulated* ECU
is the step before the bench test, not a substitute for it.

## Why the previous encoding was not enough

The earlier decode read the command set out of the WinKFP programming SGBD
`11MDS43.prg` (`findings/08`): erase `0x06`, write `0x07`, read `0x0A`, "no
seed/key". That named the right SGBD but left three things unproven, and two of
them turn out to have been wrong:

1. The **telegrams the SGBD emits** (the `0x07`-family routine, not a bare
   `0x06`/`0x07` opcode).
2. The **flash↔file address mapping** — the program section is *not* at its file
   offset.
3. Whether a **security unlock** is really skipped (it is not).

## Two independent references, cross-checked

Both are public, both implement a working MS42/MS43 K-line flash, and they agree
with each other telegram-for-telegram:

- **nfsx / `emdzej/ms42-wiki`** — `docs/communication/flashing.md` + the nfsx
  *directmode* TypeScript. MS42 steps are marked `[V]` "verified against a real
  MS42"; MS43 shares the same code path.
- **`grantUser/ms4x-flasher`** — a from-scratch reimplementation decompiled from
  the real **MS4x Flasher** desktop app (`src/Ecu/EcuFlasherBase.cs`,
  `Ms43Flasher.cs`, `Protocol/SecurityAccess.cs`). Its README states the flash
  write path is reproduced from the real class but **not yet bench-proven** —
  the same honest state we keep.

Where the two agree, that is what is written below. Where they differ, the point
is flagged as a bench item.

## Transport

DS2, ECU address `0x12`, K-line 9600 8E1. Frame as the page already builds it:
`12 <len> <data…> <xor>`, `len = data.length + 3`. (IDENT `12 04 00`; the page's
`ds2Frame(0x12, data)` already produces exactly this.) An optional baud switch
(`91 …`) is used by the real tools for speed only and is not required to flash.

## Security access — it IS needed (correction)

The previous note said MS43 needs no seed/key. For **reading** that is true. For
**erase/write it is not**: both references unlock first, and the erase routine
returns status `0xA2` ("security access required") if you do not. The algorithm
is weak and fully public — it is not a secret BMW key — but the handshake is
mandatory to put the ECU in a programming state:

```
seed request:  90 42 4D 57 <nonce>          nonce = 1..23  ("BMW")
seed reply:    12 2E A0 <43 bytes> <xor>     len 0x2E (46); len 0x05 ⇒ already unlocked
key[i] = ( f[(nonce+i) mod f[1]] + f[18+i] + f[41+i] ) & 0xFF   for i = 0..3
key frame:     90 k0 k1 k2 k3
```

`f` is the whole received seed frame (`f[0]=0x12`, `f[1]=0x2E`). One algorithm
serves MS42, MS43 and GS20. (`grantUser/ms4x-flasher/src/Protocol/SecurityAccess.cs`;
ms42-wiki *Security access*.)

## Flash routine (the real `0x07` family)

The SGBD's "erase 06 / write 07" is really one routine `0x07` with a
sub-function byte, plus a separate memory read `0x06`:

| step | telegram (data bytes) | notes |
|------|----------------------|-------|
| read | `06 00 <A2 A1 A0> <n>` | n ≤ 123; reply `… A0 <n bytes> xor`, reply `len = n+4` |
| erase sector | `07 0F <A2 A1 A0> 00` | reply status `resp[2]`: `A1`=busy→poll, `A0`=done, `A2`=unlock needed, `B0`=neg |
| prepare sector | `07 06 <A2 A1 A0> 00` | require `resp[8]==1` |
| write | `07 02 <A2 A1 A0> <n> <data…>` | n ≤ 118; skip `FF FF` pairs; require `resp[8]==1` |
| reset | `11 00` | hard reset after a verified write |

`resp[8]` routine sub-status: `1` ok, `2` fail, `9` sector protected, `0A` erase
error, `0B` program error, `0C` verify error, `0D` address error, `0E` length
error, `0F` sequence error. (`EcuFlasherBase.cs`.)

Addresses in the telegram are **24-bit ECU flash addresses, big-endian** — this
is the second correction (below).

## Flash ↔ file address map (correction)

MS43 does **not** address its flash 1:1 with the file (MS42 does; MS43 does
not). From the real `Ms43Flasher` read/write map:

| section | file offset | ECU flash address | length (read / write) | over OBD |
|---|---|---|---|---|
| boot + EWS + low | `0x00000–0x0FFFF` | `0x00000` (1:1; `0xE000–0xFFFF` not readable, see below) | — | never written |
| **program** | `0x10000–0x6FFFF` | **`0x90000`** (file `+0x80000`) | 393216 / 393200 | written |
| **calibration** | `0x70000–0x7FFFF` | `0x70000` (1:1) | 65536 / 65519 | written |

So the program section lives **high in flash (`0x90000+`) but low in the file
(`0x10000+`)**. The toolbox's old driver used the file offset directly as the
ECU address, which would have erased/written — and read-backed — the wrong flash
for the whole program section. The firmware/software-version strings the ECU
reports are read at `file 0x6FFBA/0x6FFCC + 0x80000`, confirming the `+0x80000`
program offset.

## `0xE000-0xFFFF` is live memory over the cable, not flash

The first full read of a real MS43 (software `430056`, December 2026) came back
with all three CRC16 correct, but its two passes did not match. In that read,
file `0xE000-0xFFFF` holds the ECU's running RAM and registers instead of flash:

- It contains the toolbox's own read request, `12 09 06 00 00 F2 A3 7B 37` at
  `0xF2CD` and `12 09 06 00 00 F6 7B 7B EB` at `0xF6CD`. That is the ECU's K-line
  receive buffer, caught while it answered.
- All 13 stock `430069` files are `FF` through that whole range.

It changes while the ECU runs, so two passes can't be expected to match there. The
page no longer reads it on MS43 and leaves it `FF` in the file. Everything else is
still read twice and compared, which matters most for `0x308E-0xDFFF`: no checksum
covers it. If two passes still differ, the log lists where.

Not settled: the second pass was not kept, so nothing shows whether it also
differed elsewhere. What the flash chip holds behind this window can't be seen
over the cable; `FF` is taken from the stock files. The writer never touches it.

## The block-valid markers at the top of each region (do NOT data-write them; the finalize sets them)

> **Correction 2 — 2026-12-30 (real MS43, definitive).** The top 16 bytes of each
> region hold a 4-byte block-valid marker (`90 48 24 42` program / `42 24 48 90`
> cal). The history here went:
>
> 1. First we SKIPPED them ("the boot writes them"). A cal write then left
>    `0x7FFF0` = `FF FF FF FF` and the application returned `0xff` on every
>    service — because nothing had set the marker. (That byte-diff is real.)
> 2. We over-corrected to DATA-WRITE them (removed `writeEnd`). On the real car a
>    full flash with no truncation got **write status `0xB0`** (negative response /
>    refusal) at flash `0x0EFFB0`, the last block of the program region: **the ECU
>    refuses a `07 02` write into the top-16-byte marker area.**
> 3. Correct answer, confirmed against the decompiled `Ms43Flasher`: the writes
>    **stop short** of the marker (program 393200 bytes → file `0x6FFEF`; cal
>    65519 → `0x7FFEE`), and the marker is set by the **trailing `07 0F` finalize**
>    (`EraseFlash(…, verify=true)`, `resp[8]==1`), which commits the sector. So:
>    truncate the data writes (`writeEnd`) **and** finalize. Skipping the finalize
>    is what left the marker `FF` in step 1.
>
> Net: the first two attempts were each half-right — the marker must end up
> present (step 1 was right that its absence = `0xff`), but it is written by the
> finalize, not by a data write (step 2's `0xB0` proves the ECU forbids that).

The write lengths in the reference (program 393200, calibration 65519) stop short
of the end of each region. The top 16 bytes of each region hold a 4-byte marker,
the same in every one of 13 stock `430069` reads:

| file offset | bytes | region | written by |
|---|---|---|---|
| `0x6FFF0` | `90 48 24 42` | program | `07 0F` finalize (not a data write) |
| `0x7FFF0` | `42 24 48 90` | calibration | `07 0F` finalize (not a data write) |

They are byte-mirrors of each other, constant across cars (so not a per-car
checksum), and each appears exactly once in the 512 KB image. nfsx/ms42-wiki
describes the same pair on MS42. They are **block-valid markers, not checksums**.
The data image still carries them (so a full READ matches a stock dump), but the
writer must NOT send them in a `07 02` telegram — the ECU answers `0xB0`. The real
CRC16 sit lower, inside the written range (`findings/10`). After a flash, read the
region back: the markers must read `90 48 24 42` / `42 24 48 90` (set by the
finalize) and all three CRC16 verify.

The calibration is 1:1. A **calibration-only** flash (file `0x70000–0x7FFFF`, or
a 64 KB cal dump at src 0) is the low-risk path and the one to prove first.

## Write sequence (real `Ms43Flasher.WriteFull`)

```
unlock
erase 0x90000 → prepare 0x90000 → write program (file 0x10000, flash 0x90000, 393200 → 0x6FFEF)
erase 0x90000 → prepare 0x70000 → write cal     (file 0x70000, flash 0x70000, 65519  → 0x7FFEE)
verify-erase 0x70000 (07 0F verify, resp[8]==1 — this commits the block and sets the marker)
reset 11 00
```

Cal-only (`WritePartial`) is the same with one step and `erase 0x70000` (not
`0x90000`) before the cal prepare:

```
unlock
erase 0x70000 → prepare 0x70000 → write cal (65519 → 0x7FFEE)
verify-erase 0x70000 ; reset 11 00
```

**Resolved (was a bench item):** the decompiled `WriteFull` issues `erase 0x90000`
again immediately before the *calibration* prepare (`EraseAndPrepare` comment:
"erase 0x90000 / prepare 0x70000"), while cal-only uses `erase 0x70000`. Earlier
we "cleaned this up" to erase-at-region-start for both; that is **not** what the
reference does. After the `0xB0`/marker lesson we now **replicate the reference
verbatim** (full-mode cal step erases `0x90000`, prepares `0x70000`) rather than
second-guess it — the real tool produces working ECUs, so its exact telegram
order is the thing to copy. `0x90000` here behaves as an erase/arm token, not a
re-erase of the just-written program (the program is not lost). `status` values:
`0xA0` ok, `0xA1` busy (poll), `0xA2` security required, **`0xB0` negative
response / refusal** (seen on a direct marker write), and the `07 0F`/`07 06`
routine sub-status is `resp[8]` (`1` = ok).

## Checksums

The page cannot recompute the MS43 program/calibration CRC16 start-less (it only
verifies/corrects on a loaded file via the checksum engine, `findings/10`), and
it never recomputes the two 32-bit `_mon` additions. An image flashed over OBD
must already carry correct checksums from the tool that built it. Boot is never
written.

## What is proven here vs. on the bench

- **Proven here (simulated):** the telegram field-encoding and the flash↔file
  map round-trip. `sim_ms43_flash.py` models a DS2 MS43 target (46-byte seed,
  the `0x07` routine, the `0x90000`/`0x70000` sectors) and runs the resolved
  encode → ECU → read-back path; the ECU's flash ends byte-identical to the
  image's mapped program and calibration regions, and the boot/EWS region is
  untouched. This proves the encoding is self-consistent and the addressing is
  right; it does **not** prove it against real silicon.
- **Now proven on the bench (2026-12-30):** a full flash ran on a real MS43
  (software 430056) at 38400 baud — real timing, the live erase sub-status, the
  prepare/erase sequence, the finalize/commit and both block-valid markers all
  behaved as decoded, and the ECU booted and answered afterwards. See the dated
  update at the top and `BENCH_TEST_MS43.md`.
- **Still open:** MS43 cal-only as a standalone run (the full flash exercises the
  cal write and finalize, but not the cal-only sequence that starts by erasing
  `0x70000`), the engine actually running on the recovered ECU, and any ECU other
  than this one.

Sources: `grantUser/ms4x-flasher` (decompiled MS4x Flasher), `emdzej/ms42-wiki`
(nfsx DS2 spec), and this repo's `findings/08` and `findings/10`. The two
external repos are public reverse-engineering references; treat their
bench-`[V]` tags as their authors' claims to confirm on our own hardware.

## Transfer speed (2026-12-30)

Kurt reported the live flash and read are slow. Three levers, worked up as a
separate PR (speed only — no change to the proven telegram sequence, addresses,
markers, prepare timeout, finalize or security re-assert):

1. **Per-telegram settle timeout (the big one; always on now).** `ds2Transact`
   used to sit out a ~300 ms timeout on *every* transaction before deciding the
   reply was complete. A flash/read is thousands of telegrams (full flash ≈
   7,600: ~3,900 writes + ~3,700 read-back), so that was ~30–40 min of pure
   idle waiting. A DS2 reply is `[addr, len, data…, xor]` with `len` = whole
   frame length and XOR of all `len` bytes = 0, so `dsReplyComplete()` detects a
   complete, checksum-valid reply and returns the *identical* bytes immediately.
   If the length/checksum never validates it falls back to the old timeout, so
   it can only shorten the wait, never change what is returned. Verified against
   a simulated chunked stream (byte-identical out; ~115 ms vs ~300 ms+ per call;
   a genuinely partial reply still falls back to the timeout).

2. **Programming baud (opt-in; 38400 now bench-proven).** The MS4x bootloader
   supports a faster K-line baud. From the decompiled flasher (`Baudrate.cs`) the
   switch telegram is `91 <b2 b1 b0> 00` — 24-bit bps big-endian after `0x91`,
   wrapped as an ordinary DS2 telegram to `0x12` (e.g. 38400 → `12 08 91 00 96 00
   00 <xor>`; 0x009600 = 38400). MS43 is K-line "set B": 9600 / 19200 / 38400 /
   50000 / 107000 / 125000. Implemented as `ds2SetBaud()` + `portReopen()`: it
   sends the switch, re-opens the Web Serial port at the new rate (8E1), and
   proves the link with a 1-byte read. It runs **before the backup** (nothing
   written yet) and **falls back to 9600** on any failure, and the port is
   restored to 9600 in `finally`. Default stays 9600; rates above 38400 depend
   on the USB-serial adapter. **38400 is now bench-proven:** it drove the full
   recovery flash on 2026-12-30, and the backup read at 38400 was byte-for-byte
   identical (same SHA-256) to one read at 9600, so the faster link returns the
   same bytes. 9600 stays the default because adapters vary; bench a rate above
   38400 on a spare before trusting it for a real flash.

**Measured on the bench (2026-12-30).** The whole 38400 run — full backup, write
of both blocks, and read-back of both — finished in **under 17 minutes**
(upper bound from the bench log timestamps, not an instrumented measurement).
That is the full flash; a calibration-only write is roughly 8× less data.

3. **Fast verify (opt-in; default off).** The real flasher does not read back —
   it relies on the per-block write acks (`resp[8]==1`, already enforced in
   `ds2Routine`) plus the finalize. `Fast verify` skips the full read-back,
   roughly halving write time; the finalize still runs. Full read-back stays the
   default/safe path.

Plus a UI nudge: a tune edit only touches the **calibration**, so Scope =
Calibration only (~64 KB) is the normal, ~8× cheaper choice; Full is only for
program/boot-marker changes (like tonight's marker recovery).

## The two 0x90000 erases in full-mode WriteFull, and why it is not a re-erase

`Ms43Flasher.WriteFull` issues `EraseFlash(0x90000, false)` **twice** — once before
the program write (line 65) and again before the calibration prepare (line 68) —
and `EraseFlash(0x70000, true)` once at the end (line 71). Key points, from the
source:

- **`verify` is not a different telegram.** `EraseFlash(addr, verify)` always sends
  `07 0F <addr> 00`; `verify` only decides whether the client checks the routine
  sub-status `resp[8]==1` (see `EcuFlasherBase.EraseFlash`). So the "erase" and the
  "finalize" are the *same ECU command* — the ECU acts on it according to the
  sector's state. The second `0x90000` call (line 68) is `verify=false`, i.e. the
  same form as the first, **not** a verify-finalize.
- **It cannot be destroying the program.** Nothing after line 68 rewrites the
  program, yet the real tool produces running ECUs across many cars. If that
  second `07 0F 09 00 00` wiped the just-written program, the tool could never
  work. So on this ECU a `07 0F` on a freshly-programmed bank commits/arms rather
  than bulk-erases it. The exact flash-controller semantics are **not derivable**
  from the decompile — this is inference from the tool's real-world success, not
  proof.
- The live code sends byte-identical telegrams: program/cal step erase
  `07 0F 09 00 00 00` (full) / `07 0F 07 00 00 00` (cal-only), prepare
  `07 06 <sector> 00`, finalize `07 0F 07 00 00 00` with `resp[8]==1`.

Because that inference is load-bearing and the per-step read-back for the program
runs *before* the second `0x90000` call, the writer now does a **post-finalize
integrity check**: after the finalize it reads each block-valid marker (0x6FFF0 /
0x7FFF0) and samples start/mid/end of each written body, and only reports success
if all match. On failure it does **not** reset — it keeps the session so the
commit can be retried without re-writing 512 KB. This turns the open marker
question into a few-second verdict instead of a full diagnostic cycle.
