; FLASH_SCHREIBEN_ENDE @0x1af0e (47)
01af0e: clear     S1
01af11: pary      S1
01af14: jz        #0x0000000c
01af1a: push      #0x00000001
01af20: jump      #0x00000006
01af26: push      #0x00000000
01af2c: pop       L0
01af2f: jz        #0x00000266
01af35: nop       
01af37: clear     S1
01af3a: pary      S1
01af3d: jz        #0x0000000c
01af43: push      #0x00000001
01af49: jump      #0x00000006
01af4f: push      #0x00000000
01af55: clear     S6
01af58: move      S6, S1
01af5c: pop       L0
01af5f: move      L0, #0x00000000
01af66: push      L0
01af69: atsp      L1, #0x00000004
01af70: clear     S1
01af73: move      S1, S6
01af77: clear     L0
01af7a: move      B0, S1[L1]
01af7f: push      L0
01af82: pop       L0
01af85: pop       L1
01af88: push      L0
01af8b: move      L0, #0x00000001
01af92: push      L0
01af95: pop       L1
01af98: pop       L0
01af9b: comp      L0, L1
01af9f: jnz       #0x0000000c
01afa5: push      #0x00000000
01afab: jump      #0x00000006
01afb1: push      #0x00000001
01afb7: pop       L0
01afba: jz        #0x00000035
01afc0: nop       
01afc2: clear     S1
01afc5: move      S1, str(b'ERROR_DATA_TYPE\x00')
01afda: push      #0x00000001
01afe0: ergs      str(b'JOB_STATUS\x00'), S1
01aff0: pop       L0
01aff3: eoj       