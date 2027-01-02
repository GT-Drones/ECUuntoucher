# Bosch M5.2 (M44): writing the calibration over the cable

**State: worked once on a real DME (0261203667, bench, 2027-01-02, 13.9 V) after one failed try at 12 V. The engine has not been run on it yet. Everything else here comes from the DME's own code in an emulator.**

Decoded from the DME's boot ROM, which is in the USA full read at file `0x2000-0x3FFF` (80C196-family code). The EU reads
don't contain that area, but the EU program calls the same ROM routines at the same addresses. The writer still checks it: it
reads CPU `0x2200-0x3FFF` from the connected DME and goes on only if the SHA-256 is the one of this ROM.

## Commands
Telegram `12 <len> <data> <xor>`, 9600 8E1. A positive reply has `A0` in byte 2.

| Request data | What it does | ROM |
|---|---|---|
| `90 42 4D 57 <nonce>` | login, step 1 ("BMW"). Reply = the id reply. Refused (`A2`) until a counter has run to 1000 after power-on, about 10 s in programming mode | `0x323F` |
| `90 <k0..k3>` | login, step 2. `k[i] = R[nonce+i] + R[18+i] + R[41+i]`, R = whole id reply. Same as the MS43. Three wrong keys lock it until power-off | `0x32E4` |
| `07 06 <sel hi lo> 00` | erase the block holding the address, reply when done | `0x3623` |
| `07 02 <sel hi lo> <n> <data>` | program n bytes, each word read back | `0x3728`, `0x243A` |
| `07 0F <sel hi lo> 00` | programming voltage off, then check program and calibration marks. Also needed before a second erase | `0x3734`, `0x3EED` |
| `0A` | the DME's own checksum test. First reply `A1` (busy), a repeat gives one byte, 0 = all correct | `0x37EE`, `0x382F` |

Replies to `07` are `12 0A A0 <sub> <sel hi lo> <n> <status> <xor>`. Status (table `0x3DF4`): `1` done, `2` refused or flash
error, `3` data did not take, `4` timeout or read-back, **`6` no programming voltage**, `7`/`8` program/calibration must be
rewritten first, `9` and up = the check after `0F`, `0F` = calibration incomplete.
All `07` commands are refused with `A2` while the engine turns (`0x1402` not 0).

## What an erase of `0x8000` does
1. Erases an 8 KB scratch area and copies `0xBD14-0xBFFD` (id, part numbers, coding) into it with a CRC.
2. Erases `0x8000-0xBFFF`.
3. Checks the CRC, puts `0xBD14-0xBFFD` back and writes a start record at `0xBC62-0xBC81`.

So the DME keeps its own id block. The program (`0x4000-0x7FFF`, `0xC000` up) is a separate block that this writer never touches.

## If a write is cut off
At power-on the program compares the version mark at `0x8004` with its own at `0x401C` and looks for the record at `0xBC42`
(EU `0xC010`, `0xC0FC`). If either is missing it jumps to the boot ROM (`0x2301`), which still answers id, read, login and `07`.
The writer therefore writes `0xBC42-0xBC81` and `0x8000-0x8033` last, after reading everything else back.

## Programming voltage
The ROM does not make the voltage itself: it switches it on with an output pin (`0x2617`, both `07` paths use the external
mode).

The test before every erase writes `A5 5A` into a blank word of the 8 KB spare page (selector `02`, last 1 KB) and reads it back with
`06 00 02 <hi lo> <n>`. Only a changed word counts as "voltage is present". The ROM uses that page to hold the id block during an
erase and clears it at the start of each one (`0x36B3`). No other use was found: the EU program never selects it. "Check
programming voltage" in the Flash tab runs only that test, with no file and no erase, and then sends `07 0F`.

The first version rewrote a word that was already `FF FF` and trusted the status. That can't tell: the ROM's own compare
(`0x2512`) passes whatever the flash did, so the answer rests on two status bits.

- The bench pinout photo labels a pin "Progr. VPP".
- BMW's [1998 Z3 wiring manual](https://www.porterbility.co.uk/Files/PDF/e36z3_98.pdf) connects pin 18 of the round plug to DME
  pin 60. Its pin table calls pin 60 "Programming voltage", but that table is for the six-cylinder MS41. The M44's own table was not checked.
- For the MS41, [OpenMS41](https://sites.google.com/site/openms41/read-write-ms41/enable-write) bridges pin 14 (battery) to pin 18 to allow writing.

**On a real DME (tuned 0261203667, 2027-01-02):** the ROM hash matched, the login was accepted, and the test gave status `1` with 12 V on
pin 60. With pin 60 disconnected one try gave no valid reply and the next gave status `1` too, both with the first version of the test.
With the new test on the same DME: pin 60 off gave status `2` and the word stayed blank, pin 60 on and the word was written. So pin 60 is needed,
and the test sees the difference. It does not measure how much margin the voltage has.

**First real write, same DME, failed at the erase.** `07 06` ended with status `2` twice and nothing was written. Afterwards the spare page was blank
(the test words were gone) and held no copy of the id block. The emulator gives the same picture if the erase of the spare page works but the flash
reports an error at the end: the ROM then stops (`0x36BB`) before it touches `0x8000`. Status `2` on an erase is an error bit or no end after 30 s
(`0x23B1`, `0x241C`). The supply was set to 12.0 V. BimmerTuningTools' [M5.2 bench pinout](https://www.bimmertuningtools.com/pinouts/m5-2/) asks for 14 V, "not 12 V", on pins 26, 56 and 60,
so low voltage was the likely cause. The page now refuses to write if the DME's own supply reading is outside 13.5-15 V.
It also stops after such an answer, logs the time and raw reply, and compares the area with the backup.

**Second real write, same DME, worked.** Supply 13.9 V by the DME's own reading, nothing else known to have changed on the DME side. The erase took 4.3 s (status `1`), writing and
reading back 16 KB took 100 s, and the DME's own checksum test (`0A`) gave 0. The file changed 7 bytes: rev limits, gearbox setting and checksum.

Not known: whether an M44 car has pin 18 wired, and the flash's own voltage limits.

## Three traps
- **Commands sent too soon get no answer.** On the real DME 2 of 5 voltage tests lost their first command, and the word was not written. In the
  emulator the same code ignores a command that starts less than 30-36 ms after the last reply (25 ms idle check at `0x30A3`, run by the 10 ms loop).
  How fast the USB cable is decides whether that happens. The page now waits 60 ms before every M5.2 command.
- In programming mode a long reply can be cut off. It goes out in pieces of 36 bytes, and a flag left over from the first piece
  makes the 10 ms service loop stop the last piece if that takes longer. Reads therefore use sizes that leave 8 bytes or fewer in the last piece.
  The 46-byte id reply is on the limit. If it comes short, the DME also loses the next bytes it receives, so the writer sends
  filler bytes until nothing more comes back.
- The boot loop restarts the DME after 8 counts of `0x1F9A`, which the program uses as its crank signal. Don't turn the engine during a write.

## Test
`node findings/26_M52_flash_scripts/verify_m52_write.js` (needs playwright) runs the page's writer against `m52_ecu_sim.js`, which
executes the real ROM and program code. Cases: normal write, 2 % of telegrams corrupted, voltage lost halfway,
power cut at 10 points followed by a second write, lost commands and lost replies for erase, write and final check, refusals (no voltage, wrong checksum, other program, other ROM), and the voltage check on its own.
`cut:N` cuts the power at flash operation N; about 60 more points were run that way.

What the emulator assumes, because it is hardware and not code: the meaning of the flash controller status bits, the serial
timing, the 1 us timer (a 458 x 65.5 ms limit in the ROM comes out at 30.0 s), and that `0x0C18` bit 1 changes what is read at `0x4000`.
It does not run the engine program, only its start-up checks and command handlers.
