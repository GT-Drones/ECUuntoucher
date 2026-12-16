# S54 (MSS54) memory / flash primitives — from MSS54DS0.prg (diagnostic SGBD)

Decoded with best2dis.py. DS2, DME at address 0x12. Re-confirms: NO seed/key crypto.

## DS2 memory primitives   (telegram = 12 <len> <cmd> ... <xor checksum>)
  Read          SPEICHER_LESEN             12 04 9E
  Write         SPEICHER_SCHREIBEN         12 09 06 <addr4> ..    (cmd 06; address = parl arg)
  Binary write  SPEICHER_SCHREIBEN_BINAER  12 09 90 "MSS52" ..    (cmd 90; "MSS52" magic gate + data)

NB: S54 READ = 0x9E, vs MS42/MS43 = 0x0A, vs M5.2/MS41 = 0x0D. Every DS2 DME has
its own command variant — do not assume cross-ECU.

## Security  (re-confirmed, matches 02_seed_key/)
  LOGIN_REQUEST  12 04 FF             fixed command, no challenge
  SEED_KEY       12 08 90 "BMW" XX    XX derived from the PC clock, not an ECU seed
No cryptographic seed/key.

## Honest limit
This is the DIAGNOSTIC SGBD. It yields the memory read/write primitives and the
"MSS52"-gated binary write (the likely bulk flash-write path), but not a named
erase+program FLASH sequence. A separate erase/block procedure, if one exists,
would live in an MSS54 PROGRAMMING SGBD (MDS-style) — not present in this file.
The cmd-0x90 binary write may itself be how MSS54 bulk-writes flash.
