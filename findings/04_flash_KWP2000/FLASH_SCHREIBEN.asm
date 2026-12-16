; 00FLASH.PRG  job FLASH_SCHREIBEN  @0x1a047  (51 instr)
01a047: clear     S1
01a04a: move      S1, str(b'\x89\xff\xf14\x00\x00\x00\x06\x00\x00\x00\x00')
01a05b: clear     S2
01a05e: move      S2, S1
01a062: clear     S1
01a065: pary      S1
01a068: jz        #0x0000000c
01a06e: push      #0x00000001
01a074: jump      #0x00000006
01a07a: push      #0x00000000
01a080: pop       L0
01a083: jz        #0x0000015d
01a089: nop       
01a08b: clear     S1
01a08e: pary      S1
01a091: jz        #0x0000000c
01a097: push      #0x00000001
01a09d: jump      #0x00000006
01a0a3: push      #0x00000000
01a0a9: clear     S6
01a0ac: move      S6, S1
01a0b0: pop       L0
01a0b3: move      L0, #0x00000000
01a0ba: push      L0
01a0bd: atsp      L1, #0x00000004
01a0c4: clear     S1
01a0c7: move      S1, S6
01a0cb: clear     L0
01a0ce: move      B0, S1[L1]
01a0d3: push      L0
01a0d6: pop       L0
01a0d9: pop       L1
01a0dc: push      L0
01a0df: move      L0, #0x00000001
01a0e6: push      L0
01a0e9: pop       L1
01a0ec: pop       L0
01a0ef: comp      L0, L1
01a0f3: jnz       #0x0000000c
01a0f9: push      #0x00000000
01a0ff: jump      #0x00000006
01a105: push      #0x00000001
01a10b: pop       L0
01a10e: jz        #0x00000035
01a114: nop       
01a116: clear     S1
01a119: move      S1, str(b'ERROR_DATA_TYPE\x00')
01a12e: push      #0x00000001
01a134: ergs      str(b'JOB_STATUS\x00'), S1
01a144: pop       L0
01a147: eoj       