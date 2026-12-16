; FLASH053.PRG FLASH_LESEN @0x6f02 (119)
006f02: clear     S1
006f05: move      S1, str(b'\x00')
006f0b: push      #0x00000001
006f11: ergs      str(b'WRITE_STATUS\x00'), S1
006f23: pop       L0
006f26: clear     S1
006f29: move      S1, S2
006f2d: push      #0x00000001
006f33: clear     S1
006f36: move      S1, str(b'\x12\x04\r')
006f3e: push      #0x00000001
006f44: clear     S2
006f47: xsend     S2, str(b'\x12\x04\r')
006f4f: push      #0x00000001
006f55: pop       L1
006f58: pop       L0
006f5b: pop       L0
006f5e: push      L1
006f61: pop       L0
006f64: clear     S1
006f67: move      S1, str(b'JobResult\x00')
006f76: push      #0x00000001
006f7c: tabset    str(b'JobResult\x00')
006f8a: push      #0x00000001
006f90: pop       L1
006f93: pop       L0
006f96: push      L1
006f99: pop       L0
006f9c: clear     S1
006f9f: move      S1, str(b'SB\x00')
006fa7: push      #0x00000001
006fad: move      L0, #0x00000002
006fb4: push      L0
006fb7: atsp      L1, #0x00000004
006fbe: clear     S1
006fc1: move      S1, S2
006fc5: clear     L0
006fc8: move      B0, S1[L1]
006fcd: push      L0
006fd0: pop       L0
006fd3: pop       L1
006fd6: push      L0
006fd9: atsp      L2, #0x00000004
006fe0: move      L0, L2
006fe4: fix2hex   S1, B0
006fe8: tabseek   str(b'SB\x00'), S1
006ff0: jz        #0x0000000c
006ff6: push      #0x00000001
006ffc: jump      #0x00000006
007002: push      #0x00000000
007008: pop       L1
00700b: pop       L0
00700e: pop       L0
007011: push      L1
007014: pop       L0
007017: clear     S1
00701a: move      S1, S3
00701e: push      #0x00000001
007024: clear     S1
007027: move      S1, str(b'STATUS_TEXT\x00')
007038: push      #0x00000001
00703e: tabget    S3, str(b'STATUS_TEXT\x00')
00704f: push      #0x00000001
007055: pop       L1
007058: pop       L0
00705b: pop       L0
00705e: push      L1
007061: pop       L0
007064: clear     S1
007067: move      S1, S3
00706b: push      #0x00000001
007071: clear     S1
007074: move      S1, str(b'BUSY\x00')
00707e: push      #0x00000001
007084: move      L0, #0x00000001
00708b: strcmp    S3, str(b'BUSY\x00')
007095: jz        #0x00000007
00709b: move      L0, #0x00000000
0070a2: push      L0
0070a5: pop       L1
0070a8: pop       L0
0070ab: pop       L0
0070ae: push      L1
0070b1: move      L0, #0x00000000
0070b8: push      L0
0070bb: pop       L1
0070be: pop       L0
0070c1: comp      L0, L1
0070c5: jz        #0x0000000c
0070cb: push      #0x00000000
0070d1: jump      #0x00000006
0070d7: push      #0x00000001
0070dd: pop       L0
0070e0: jz        #0x00000006
0070e6: jump      #0xfffffe3a
0070ec: clear     S1
0070ef: move      S1, S3
0070f3: push      #0x00000001
0070f9: ergs      str(b'JOB_STATUS\x00'), S1
007109: pop       L0
00710c: clear     S1
00710f: move      S1, S3
007113: push      #0x00000001
007119: clear     S1
00711c: move      S1, str(b'OKAY\x00')
007126: push      #0x00000001
00712c: move      L0, #0x00000001
007133: strcmp    S3, str(b'OKAY\x00')
00713d: jz        #0x00000007
007143: move      L0, #0x00000000
00714a: push      L0
00714d: pop       L1
007150: pop       L0
007153: pop       L0
007156: push      L1
007159: pop       L0
00715c: jz        #0x00000004
007162: nop       
007164: eoj       