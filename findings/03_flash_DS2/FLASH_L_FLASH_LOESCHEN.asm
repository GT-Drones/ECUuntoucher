; FLASH_L.PRG FLASH_LOESCHEN @0xa21b
00a21b: parl      L0, #0x00000001
00a222: push      L0
00a225: atsp      L0, #0x00000004
00a22c: move      S0[#0x0000], B0
00a232: move      S0[#0x0001], B1
00a238: move      S0[#0x0002], B2
00a23e: move      S0[#0x0003], B3
00a244: pop       L0
00a247: clear     L0
00a24a: parw      I0, #0x0002
00a24f: push      L0
00a252: atsp      L0, #0x00000004
00a259: move      S0[#0x0004], B0
00a25f: move      S0[#0x0005], B1
00a265: pop       L0
00a268: clear     S1
00a26b: move      S1, str(b'\x13\t\x06\x00\x00\x00\x00\x02')
00a278: push      #0x00000001
00a27e: clear     S2
00a281: move      S2, S1
00a285: pop       L0
00a288: move      L0, #0x00000004
00a28f: push      L0
00a292: move      L0, S0[#0x0000]
00a298: push      L0
00a29b: move      L0, #0x00ff0000
00a2a2: push      L0
00a2a5: pop       L1
00a2a8: pop       L0
00a2ab: and       L0, L1
00a2af: push      L0
00a2b2: move      L0, #0x00000010
00a2b9: push      L0
00a2bc: pop       L1
00a2bf: pop       L0
00a2c2: lsr       L0, L1
00a2c6: push      L0
00a2c9: pop       L0
00a2cc: pop       L1
00a2cf: push      L0
00a2d2: move      S2[L1], B0
00a2d7: pop       L0
00a2da: move      L0, #0x00000005
00a2e1: push      L0
00a2e4: move      L0, S0[#0x0000]
00a2ea: push      L0
00a2ed: move      L0, #0x0000ff00
00a2f4: push      L0
00a2f7: pop       L1
00a2fa: pop       L0
00a2fd: and       L0, L1
00a301: push      L0
00a304: move      L0, #0x00000008
00a30b: push      L0
00a30e: pop       L1
00a311: pop       L0
00a314: lsr       L0, L1
00a318: push      L0
00a31b: pop       L0
00a31e: pop       L1
00a321: push      L0
00a324: move      S2[L1], B0
00a329: pop       L0
00a32c: move      L0, #0x00000006
00a333: push      L0
00a336: move      L0, S0[#0x0000]
00a33c: push      L0
00a33f: move      L0, #0x000000ff
00a346: push      L0
00a349: pop       L1
00a34c: pop       L0
00a34f: and       L0, L1
00a353: push      L0
00a356: pop       L0
00a359: pop       L1
00a35c: push      L0
00a35f: move      S2[L1], B0
00a364: pop       L0
00a367: move      L0, #0x00000007
00a36e: push      L0
00a371: clear     L0
00a374: move      I0, S0[#0x0004]
00a37a: jpl       #0x00000005
00a380: move      I1, #0xffff
00a385: push      L0
00a388: pop       L0
00a38b: pop       L1
00a38e: push      L0
00a391: move      S2[L1], B0
00a396: pop       L0
00a399: clear     S1
00a39c: move      S1, S5
00a3a0: push      #0x00000001
00a3a6: clear     S1
00a3a9: move      S1, S2
00a3ad: push      #0x00000001
00a3b3: clear     S5
00a3b6: xsend     S5, S2
00a3ba: push      #0x00000001
00a3c0: pop       L1
00a3c3: pop       L0
00a3c6: pop       L0
00a3c9: push      L1
00a3cc: pop       L0
00a3cf: clear     S1
00a3d2: move      S1, str(b'JobResult\x00')
00a3e1: push      #0x00000001
00a3e7: tabset    str(b'JobResult\x00')
00a3f5: push      #0x00000001
00a3fb: pop       L1
00a3fe: pop       L0
00a401: push      L1
00a404: pop       L0
00a407: clear     S1
00a40a: move      S1, str(b'SB\x00')
00a412: push      #0x00000001
00a418: move      L0, #0x00000002
00a41f: push      L0
00a422: atsp      L1, #0x00000004
00a429: clear     S1
00a42c: move      S1, S5
00a430: clear     L0
00a433: move      B0, S1[L1]
00a438: push      L0
00a43b: pop       L0
00a43e: pop       L1
00a441: push      L0
00a444: atsp      L2, #0x00000004
00a44b: move      L0, L2
00a44f: fix2hex   S1, B0
00a453: tabseek   str(b'SB\x00'), S1
00a45b: jz        #0x0000000c
00a461: push      #0x00000001
00a467: jump      #0x00000006
00a46d: push      #0x00000000
00a473: pop       L1
00a476: pop       L0
00a479: pop       L0
00a47c: push      L1
00a47f: pop       L0
00a482: clear     S1
00a485: move      S1, S3
00a489: push      #0x00000001
00a48f: clear     S1
00a492: move      S1, str(b'STATUS_TEXT\x00')
00a4a3: push      #0x00000001
00a4a9: tabget    S3, str(b'STATUS_TEXT\x00')
00a4ba: push      #0x00000001
00a4c0: pop       L1
00a4c3: pop       L0
00a4c6: pop       L0
00a4c9: push      L1
00a4cc: pop       L0
00a4cf: clear     S1
00a4d2: move      S1, S3
00a4d6: push      #0x00000001
00a4dc: clear     S1
00a4df: move      S1, str(b'BUSY\x00')
00a4e9: push      #0x00000001
00a4ef: move      L0, #0x00000001
00a4f6: strcmp    S3, str(b'BUSY\x00')
00a500: jz        #0x00000007
00a506: move      L0, #0x00000000
00a50d: push      L0
00a510: pop       L1
00a513: pop       L0
00a516: pop       L0
00a519: push      L1
00a51c: move      L0, #0x00000000
00a523: push      L0
00a526: pop       L1
00a529: pop       L0
00a52c: comp      L0, L1
00a530: jz        #0x0000000c
00a536: push      #0x00000000
00a53c: jump      #0x00000006
00a542: push      #0x00000001
00a548: pop       L0
00a54b: jz        #0x00000006
00a551: jump      #0xfffffe42
00a557: clear     S1
00a55a: move      S1, S3
00a55e: push      #0x00000001
00a564: ergs      str(b'JOB_STATUS\x00'), S1
00a574: pop       L0
00a577: clear     S1
00a57a: move      S1, S3
00a57e: push      #0x00000001
00a584: clear     S1
00a587: move      S1, str(b'OKAY\x00')
00a591: push      #0x00000001
00a597: move      L0, #0x00000001
00a59e: strcmp    S3, str(b'OKAY\x00')
00a5a8: jz        #0x00000007
00a5ae: move      L0, #0x00000000
00a5b5: push      L0
00a5b8: pop       L1
00a5bb: pop       L0
00a5be: pop       L0
00a5c1: push      L1
00a5c4: pop       L0
00a5c7: jz        #0x00000004
00a5cd: nop       
00a5cf: eoj       