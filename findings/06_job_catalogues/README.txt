Decoded BMW EDIABAS SGBD (.prg) files
=====================================

Source: ECU_1.zip  (EDIABAS \Ecu folder).  These are the DME/EWS SGBDs you
listed: MS41, MS42, MS43, MS43 SP2, MS45 and EWS4_DME.

WHAT A .prg IS
  An EDIABAS SGBD: the compiled description (jobs, results, parameters and
  BEST/2 bytecode) that INPA / Tool32 / ISTA load to talk to one ECU family.
  The header is plaintext "@EDIABAS OBJECT"; everything else - job names,
  result names, comments, tables - is XOR-obfuscated.

HOW IT WAS DECODED
  The text segments are XOR-encoded. This SGBD family uses TWO keys for
  different segments: 0xF7 and 0xD7. Decoding with both and extracting the
  readable tokens recovers the full job/result/parameter name list.
  (The BEST/2 bytecode itself - the actual arithmetic inside a job, e.g. the
  seed->key math - is NOT disassembled here; that needs a BEST/2 decompiler.
  This decode gives you the job catalogue and all text, which is what locates
  the right job.)

PER FILE  <name>.txt
  - Header: SGBD file, source name, size, name count
  - SECURITY / FLASH / EWS / PROG JOBS : the jobs that matter for flashing and
    authentication, pulled out first
  - ALL JOB / RESULT / PARAM NAMES : the complete decoded name list
  - OTHER TEXT : comments, units, table labels

_summary.csv  one row per file with its security/flash/EWS jobs.

KEY FINDINGS FOR YOUR TARGETS
  ms430ds0 (MS43) : job SEED_KEY and result STAT_SEED_KEY (security access),
                    ID_EWS_SS, STATUS_PROG_STAT_EWS, PROGRAMMIEREN (flash).
  EWS4_DME        : AUTHENTISIERUNG, STEUERN_EWS4_SK, UNLOCK_CLIENT_SK,
                    STAT_EWS4_CLIENT_SK / _SERVER_SK (the EWS4 ISN/secret-key
                    exchange), plus full UDS download/transfer error set.
  MS41/42/45      : each lists its own PROG/flash and security jobs - see the
                    SECURITY section of each file.

USING A JOB
  In Tool32, load the .prg and run a job by name (e.g. SEED_KEY) to see its
  arguments and results against a live ECU. That is the quickest way to see
  the real seed/key bytes without disassembling the bytecode.
