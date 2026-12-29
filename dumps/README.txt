Built-in BMW DME sample dumps for the BMW ECU Tool.
Listed in index.json and loadable from the Dump inspector's "Sample dumps" picker.

Bosch Motronic M5.2 (BMW M44):
EU_m5.2_fullread.bin             128 KB  clean raw full read
USA_z3_1.9L_fullread.bin         128 KB  clean raw full read
EU_318ti_Compact_partial.bin      16 KB  clean raw partial (tune region)
Z3_roadster_1.9_hw40_partial.bin  16 KB  1996 Z3, manual CAT-prep; ident reads
                                          EU hw40 / 0261203667 despite the
                                          original filename

Siemens MS42 (BMW M52TU), 0110C6:
Siemens_MS42_0110C6_*.bin        512 KB  16 stock factory full reads, various
                                          chassis / engine / market variants

Siemens MS43 (BMW M54), 5WK90015:
Siemens_MS43_430056_stock.bin    512 KB  stock factory full read, software
                                          430056. All three CRC16 valid. The
                                          immobiliser ISN at 0x3ED4-0x3ED9 is
                                          blanked to FF (as a virginised ECU
                                          reads) so no real car's pairing secret
                                          is published; nothing else is changed.

EU_318ti_Compact_fullread_CORRUPTED.bin  (268 KB) is kept here for reference
only and is NOT listed as loadable: it was passed through a UTF-8 text
conversion, so every byte above 0x7F collapsed to the same placeholder and it
cannot be repaired. Re-read the ECU or re-download the raw original instead.
