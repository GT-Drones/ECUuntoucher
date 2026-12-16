# MS42 / MS43 flash procedure — AUTHORITATIVE (programming SGBDs)

CORRECTION to section 4 of FINDINGS.md: earlier I concluded "no flash SGBD
declares MS43" because I only searched *FLASH*-named files. The WinKFP
PROGRAMMING SGBDs use the MDSxx naming and were present all along:
  10MDS42.prg  (ECU: MDS42)  = MS42 programming SGBD
  11MDS43.prg  (ECU: MDS43)  = MS43 programming SGBD
  10MDS45.prg                = MS45
  00MDS410 / 10MDS411 / 10MDS412 = MS41 variants
(paired with PABD .IPO flash procedures in WinKFP, e.g. 10MDS42.IPO - not in
this ECU folder.)

## MS42 / MS43 DS2 flash procedure (decoded from 10MDS42.prg / 11MDS43.prg)
Telegram = 12 <len> <cmd> ... <xor checksum>  (DME at DS2 address 0x12)

  Set prog baud   BAUDRATEN_LESEN            12 08 91 00 25 80 03
  ERASE           FLASH_LOESCHEN             12 09 06 <addr4> 02      (cmd 06)
  Area erase      DATENBEREICH_LOESCHEN_0E   12 04 0D
  Set read addr   FLASH_LESEN_ADRESSE / _ANZAHL_BYTE   (arguments)
  READ            FLASH_LESEN                12 04 0A                 (cmd 0A)
  WRITE           FLASH_SCHREIBEN            built from loaded BIN buffer (cmd 07)
                  (ERROR_NO_BIN_BUFFER if the binary isn't loaded first)
  Write end       FLASH_SCHREIBEN_ENDE
  Error memory    FS_LESEN                   12 06 43 FF FF

Note: MS42/MS43 READ = cmd 0x0A, whereas M5.2/MS41 (FLASH053) READ = cmd 0x0D.
Same DS2 family, not identical command set - do not assume cross-ECU.

## Security
NO seed/key, NO login - confirmed in the authoritative programming SGBD.
SPEICHER_SECURITY_KEYS_LESEN (12 04 6D) is the engine ADAPTATION start-value
("Startwert verstanden und akzeptiert"), not cryptographic security - same
as the misnamed "seed_key" job in the diagnostic SGBD.

## Status
MS42 and MS43 flash procedures now decoded from the CORRECT (programming) SGBD.
Address comes as an argument (not in the SGBD); the BIN buffer + addresses
come from WinKFP flash data (.C0x/.P0x), still the region-map source.
