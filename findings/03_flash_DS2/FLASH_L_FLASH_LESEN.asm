; FLASH_L.PRG FLASH_LESEN @0x72ce
0072ce: clear     S1
0072d1: move      S1, S2
0072d5: push      #0x00000001
0072db: clear     S1
0072de: move      S1, str(b'\x13\x04\r')
0072e6: push      #0x00000001
0072ec: clear     S2
0072ef: xsend     S2, str(b'\x13\x04\r')
0072f7: push      #0x00000001
0072fd: pop       L1
007300: pop       L0
007303: pop       L0
007306: push      L1
007309: pop       L0
00730c: clear     S1
00730f: move      S1, str(b'JobResult\x00')
00731e: push      #0x00000001
007324: tabset    str(b'JobResult\x00')
007332: push      #0x00000001
007338: pop       L1
00733b: pop       L0
00733e: push      L1
007341: pop       L0
007344: clear     S1
007347: move      S1, str(b'SB\x00')
00734f: push      #0x00000001
007355: move      L0, #0x00000002
00735c: push      L0
00735f: atsp      L1, #0x00000004
007366: clear     S1
007369: move      S1, S2
00736d: clear     L0
007370: move      B0, S1[L1]
007375: push      L0
007378: pop       L0
00737b: pop       L1
00737e: push      L0
007381: atsp      L2, #0x00000004
007388: move      L0, L2
00738c: fix2hex   S1, B0
007390: tabseek   str(b'SB\x00'), S1
007398: jz        #0x0000000c
00739e: push      #0x00000001
0073a4: jump      #0x00000006
0073aa: push      #0x00000000
0073b0: pop       L1
0073b3: pop       L0
0073b6: pop       L0
0073b9: push      L1
0073bc: pop       L0
0073bf: clear     S1
0073c2: move      S1, S3
0073c6: push      #0x00000001
0073cc: clear     S1
0073cf: move      S1, str(b'STATUS_TEXT\x00')
0073e0: push      #0x00000001
0073e6: tabget    S3, str(b'STATUS_TEXT\x00')
0073f7: push      #0x00000001
0073fd: pop       L1
007400: pop       L0
007403: pop       L0
007406: push      L1
007409: pop       L0
00740c: clear     S1
00740f: move      S1, S3
007413: push      #0x00000001
007419: clear     S1
00741c: move      S1, str(b'BUSY\x00')
007426: push      #0x00000001
00742c: move      L0, #0x00000001
007433: strcmp    S3, str(b'BUSY\x00')
00743d: jz        #0x00000007
007443: move      L0, #0x00000000
00744a: push      L0
00744d: pop       L1
007450: pop       L0
007453: pop       L0
007456: push      L1
007459: move      L0, #0x00000000
007460: push      L0
007463: pop       L1
007466: pop       L0
007469: comp      L0, L1
00746d: jz        #0x0000000c
007473: push      #0x00000000
007479: jump      #0x00000006
00747f: push      #0x00000001
007485: pop       L0
007488: jz        #0x00000006
00748e: jump      #0xfffffe3a
007494: clear     S1
007497: move      S1, S3
00749b: push      #0x00000001
0074a1: ergs      str(b'JOB_STATUS\x00'), S1
0074b1: pop       L0
0074b4: clear     S1
0074b7: move      S1, S3
0074bb: push      #0x00000001
0074c1: clear     S1
0074c4: move      S1, str(b'OKAY\x00')
0074ce: push      #0x00000001
0074d4: move      L0, #0x00000001
0074db: strcmp    S3, str(b'OKAY\x00')
0074e5: jz        #0x00000007
0074eb: move      L0, #0x00000000
0074f2: push      L0
0074f5: pop       L1
0074f8: pop       L0
0074fb: pop       L0
0074fe: push      L1
007501: pop       L0
007504: jz        #0x00000004
00750a: nop       
00750c: eoj       