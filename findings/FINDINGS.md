# BMW DME reverse-engineering — findings

Scope: MS41, MS42, MS43 (M54), S54 (MSS54), M5.2 (Bosch Motronic), plus the
EWS4 and generic flash SGBDs. Work done by decompiling the EDIABAS SGBD (.prg)
bytecode and cross-checking against the MS4x flasher binary and open sources.

All conclusions below come from reading the actual job bytecode, not assumption.
Where something is NOT established, it says so.

---------------------------------------------------------------------------
## 1. The tool  (01_tool/best2dis.py)

A BEST/2 disassembler for EDIABAS SGBD (.prg) files. Usage:

    python3 best2dis.py <sgbd.prg> <JOBNAME>

- Bytecode is XOR 0xF7. Instruction = opcode byte + addressing byte
  (high nibble = operand-0 mode, low nibble = operand-1 mode) + operands.
- Opcode table and operand encoding taken from EDIABAS's own definitions
  (EdiabasLib). Validated: German result strings decode perfectly.
- Parses the job table (4-byte code offset preceding each job name) to find a
  job's code, then disassembles to the terminating `eoj`.

---------------------------------------------------------------------------
## 2. Seed / key  (02_seed_key/)

RESULT: none of MS41/MS42/MS43/S54/M5.2 use a cryptographic seed->key
challenge-response. Verified by decompiling the actual jobs.

- MS41            : no security job at all.
- MS42 / MS43     : "SEED_KEY" job = engine adaptation random-value init
                    (Zufallszahl / Startwert). Sends a fixed telegram, reads
                    status. No crypto. (MS43 fully traced: seed_key_ms43.asm)
- S54 (MSS54)     : has LOGIN_REQUEST / ABGLEICH_LOGIN_REQUEST / SEED_KEY.
                    * LOGIN_REQUEST = a FIXED command  12 04 FF  to the DME.
                    * SEED_KEY / ABGLEICH_LOGIN_REQUEST read the PC clock,
                      derive a byte via abs/mult/xor, send  12 08 90 "BMW" XX.
                    The arithmetic operates on CLOCK bytes, never on ECU data,
                    so it is NOT a challenge-response. (MSS54_*.asm)
- M5.2            : no security job at all.

The only genuine challenge-response on BMW of this era is EWS (immobiliser)
and the later Tricore ECUs (MSD8x / MEVD17, asymmetric). Even EWS4_DME's SGBD
only transports UDS DID 0xC000/0xC002; the AES runs inside the module.

The MS4x flasher's own "key" (activation.ms4x.net key file, the BCrypt/PBKDF2
in its binary) is TOOL LICENSING, not an ECU key. ISN / EWS "seed keys" live in
the bootloader area, reachable only in bootmode (ground the boot pin) - a
Siemens C167 BSL operation, not a DS2/KWP2000 diagnostic seed/key.

---------------------------------------------------------------------------
## 3. Flash procedures

Two protocol worlds - do NOT mix them:
  * MS43, MS42, MS41, S54, M5.2  -> DS2        (12 <len> <cmd> ... <xor cksum>)
  * MS45                          -> KWP2000    (83/82/89 FF F1 ...)

### DS2 flash  (03_flash_DS2/)  -- VERIFIED for M5.2 and MS41
Source: FLASH053.PRG / FLASH_L.PRG, whose ECU: string reads
"DME 5.2 M62 und MS41.x M52".  Command set (DME at DS2 address 0x12):
  Erase   FLASH_LOESCHEN   cmd 0x06   12 09 06 <addr4> 02
  Write   FLASH_SCHREIBEN  cmd 0x07   12 09 07 <addr...> (after K-line param
                                      set 06 00 80 25 12 ..)
  End     FLASH_SCHREIBEN_ENDE        cmd 0x07 02
  Read    FLASH_LESEN      cmd 0x0D   12 04 0D
Address is split to bytes via and/lsr and patched into the telegram.
No seed/key / no login in these DS2 flash jobs.

### KWP2000 flash  (04_flash_KWP2000/)  -- generic; MS45 uses this family
Source: 00FLASH.PRG (generic) and ms450ds0.prg (MS45, VERIFIED - the
open-source MS45 flasher drives this SGBD via EdiabasLib). Sequence:
  FLASH_BLOCKLAENGE_LESEN      83 FF F1 22 25 01   read max block length
  AUTHENTISIERUNG_ZUFALLSZAHL_LESEN  83 FF F1 22 25 06   read seed
  FLASH_PARAMETER_SETZEN       set auth / params
  FLASH_LOESCHEN               82 FF F1 11 01       erase
  FLASH_SCHREIBEN_ADRESSE      89 FF F1 31 02 <addr> 06 00 00 00  set address
  FLASH_SCHREIBEN              89 FF F1 34 ...      requestDownload + data
  FLASH_SCHREIBEN_ENDE         close download
  FLASH_SIGNATUR_PRUEFEN       signature verify
  STEUERGERAETE_RESET          reset
The seed is only READ + framed here; SG_AUTHENTISIERUNG is a stub, so the key
(if required) is computed by the caller (WinKFP / flash .ipo), not the SGBD.

---------------------------------------------------------------------------
## 4. MS43 flash  -- NOT fully decoded (honest state)

- MS43 (MS430DS0) is a DS2 DME at address 0x12, grouped in D_0012.grp with 21
  other DME variants (MS41/42/45, MSS52/54, M5.2, BMS4x, ...).
- NO flash SGBD in the ECU folder declares MS43/M54. FLASH053/FLASH_L are
  explicitly M5.2/MS41. The generic flash SGBDs are KWP2000 (wrong protocol).
- So BMW shipped no MS43 DS2 flash SGBD here. MS43 is flashed by the MS4x
  flasher's OWN DS2 routines (its "DS2 command sender", 64KB/512KB r/w).
- That code is in the MS4x flasher binary, which is NativeAOT with method
  names stripped -> not statically extractable (same wall as the seed/key).

MS43's exact flash erase/write command bytes are therefore NOT in any readable
source available. They are the same DS2 FAMILY as M5.2/MS41 (03_flash_DS2) but
MS43 is a later DME and the codes are not guaranteed identical.

DEFINITIVE way to get them: sniff the K-line while the MS4x flasher does an
MS43 read/write. The open DS2 library (github.com/handmade0octopus/ds2) ships a
USBSniffer example that logs DS2 traffic. That capture contains MS43's real
flash sequence.

---------------------------------------------------------------------------
## 5. DS2 protocol reference (cross-confirmed vs github.com/handmade0octopus/ds2)

Telegram:  [addr] [len] [cmd] [payload...] [XOR checksum]
  addr   0x12 = DME (default)
  resp 3rd byte (ack):  A0 = positive, B0 = negative, else/FF = error
Diagnostic commands (MS41/42/43):
  ECU id        12 04 00
  Values/status 12 05 0B ..
  Memory read   12 06 43 <addr_hi> <addr_lo> <count>   (SPEICHER_LIN_LESEN)
  Adjustment rd 12 05 40 ..     Adjustment wr 12 05 42 ..   CO prog 12 06 41 ..
Wake-up: 81 12 F1 81 05  (8N1 @ 10400 baud; DS2 data itself is 8E1)

---------------------------------------------------------------------------
## 6. Corrections (post-review)

* best2dis.py now includes the restored job-table lookup + CLI (`enum_jobs`,
  `__main__`). Earlier packaged copy was the class only and printed nothing.
    - `python3 best2dis.py <file.prg>`          -> job -> first-telegram map
    - `python3 best2dis.py <file.prg> <JOB>`    -> full job disassembly
  CAVEAT: the bulk enumerator over-counts. The 4-byte-offset-before-name
  heuristic also matches RESULT/param names (false positives show round
  offsets like 0x100000). Trust the per-job (named) lookup; treat the full
  dump as a candidate list, not a verified job table.

* ms450ds0.prg carries NO memory map. FLASH_SCHREIBEN_ADRESSE ($31 $02) and
  FLASH_SCHREIBEN ($34) take the address as an ARGUMENT - the telegrams are
  00-filled placeholders. The SGBD is address-agnostic: no program / cal /
  boot region boundaries. The region map lives in WinKFP flashdata or an MS45
  bin, NOT in the SGBD.

* Therefore the SGBD confirms the procedure SHAPE only. It does NOT justify
  procedure.verified=true on an MS45 driver: arming erase/write needs (a) a
  confirmed job->telegram mapping AND (b) an address/region map. (b) is absent
  here. Firing without it is the brick path. verified stays FALSE.

* Authoritative MS45 (KWP2000) flash-job telegrams (from the fixed tool):
    FLASH_BLOCKLAENGE_LESEN            83 FF F1 22 25 01
    AUTHENTISIERUNG_ZUFALLSZAHL_LESEN  83 FF F1 22 25 06
    FLASH_LOESCHEN                     82 FF F1 11 01
    FLASH_SCHREIBEN_ADRESSE            89 FF F1 31 02 <addr> 06 00 00 00
    FLASH_SCHREIBEN                    89 FF F1 34 <addr/len 00-filled>
    FLASH_SIGNATUR_PRUEFEN             82 FF F1 31 0A
    STEUERGERAETE_RESET                83 FF F1 31 09 02
