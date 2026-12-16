; 00FLASH.PRG  job AUTHENTISIERUNG_ZUFALLSZAHL_LESEN  @0x11e43  (189 instr)
011e43: clear     S1
011e46: move      S1, str(b'\x83\xff\xf1"%\x06')
011e51: clear     S2
011e54: move      S2, S1
011e58: clear     S1
011e5b: move      S1, S5
011e5f: push      #0x00000001
011e65: clear     S5
011e68: push      #0x00000001
011e6e: pop       L1
011e71: pop       L0
011e74: push      L1
011e77: pop       L0
011e7a: clear     S1
011e7d: move      S1, S5
011e81: push      #0x00000001
011e87: shmget    S5, str(b'\x00')
011e8d: push      #0x00000001
011e93: pop       L1
011e96: pop       L0
011e99: push      L1
011e9c: pop       L0
011e9f: move      L0, #0x00000001
011ea6: push      L0
011ea9: move      L0, #0x000003ea
011eb0: push      L0
011eb3: atsp      L1, #0x00000004
011eba: clear     S1
011ebd: move      S1, S5
011ec1: clear     L0
011ec4: move      B0, S1[L1]
011ec9: push      L0
011ecc: pop       L0
011ecf: pop       L1
011ed2: push      L0
011ed5: pop       L0
011ed8: pop       L1
011edb: push      L0
011ede: move      S2[L1], B0
011ee3: pop       L0
011ee6: move      L0, #0x000003e9
011eed: push      L0
011ef0: atsp      L1, #0x00000004
011ef7: clear     S1
011efa: move      S1, S5
011efe: clear     L0
011f01: move      B0, S1[L1]
011f06: push      L0
011f09: pop       L0
011f0c: pop       L1
011f0f: push      L0
011f12: jump      #0x0000073b
011f18: clear     S1
011f1b: move      S1, S2
011f1f: push      #0x00000001
011f25: slen      I0, S2
011f29: comp      I0, #0x0000
011f2e: jz        #0x00000035
011f34: move      B0, S2[#0x0000]
011f3a: and       B0, #0x3f
011f3e: comp      B0, #0x00
011f42: jz        #0x0000000f
011f48: clear     S1
011f4b: move      S1[#0x0000], B0
011f51: spaste    S2[#0x0003], S1
011f57: move      S2[#0x0000], #0xb8
011f5d: push      #0x00000001
011f63: jump      #0x00000006
011f69: push      #0x00000000
011f6f: pop       L1
011f72: pop       L0
011f75: push      L1
011f78: pop       L0
011f7b: etag      #0x0000000c, str(b'_TEL_AUFTRAG\x00')
011f90: push      #0x00000001
011f96: jump      #0x00000006
011f9c: push      #0x00000000
011fa2: pop       L0
011fa5: jz        #0x00000024
011fab: nop       
011fad: clear     S1
011fb0: move      S1, S2
011fb4: push      #0x00000001
011fba: ergy      str(b'_TEL_AUFTRAG\x00'), S1
011fcc: pop       L0
011fcf: clear     S1
011fd2: move      S1, S3
011fd6: push      #0x00000001
011fdc: clear     S1
011fdf: move      S1, S2
011fe3: push      #0x00000001
011fe9: clear     S1
011fec: move      S1, S4
011ff0: push      #0x00000001
011ff6: clear     S1
011ff9: move      S1, str(b'_TEL_ANTWORT\x00')
01200b: push      #0x00000001
012011: move      L0, #0x00000002
012018: push      L0
01201b: gettmr    R9a
01201e: move      B13, #0x00
012022: move      B12, #0x02
012026: adds      I6, #0x0001
01202b: clear     S3
01202e: clear     S4
012031: xsend     S3, S2
012035: slen      I3, S2
012039: slen      I4, S3
01203d: comp      I4, #0x0000
012042: jz        #0x0000020c
012048: move      S1, str(b'_TEL_ANTWORT\x00')
01205a: scmp      S1, str(b'\x00')
012060: jz        #0x00000027
012066: etag      #0x00000012, str(b'_TEL_ANTWORT\x00')
01207b: ergy      str(b'_TEL_ANTWORT\x00'), S3
01208d: move      B2, #0x03
012091: move      I2, S3[B2]
012096: and       I2, #0x00ff
01209b: adds      B2, #0x01
01209f: move      I5, #0x0001
0120a4: adds      B10, B2
0120a8: adds      I5, I2
0120ac: comp      I5, I4
0120b0: jz        #0x0000002f
0120b6: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_ECU_INCORRECT_LEN\x00')
0120df: jump      #0x0000016f
0120e5: move      S4, S3[B2 :I2]
0120eb: settmr    #0x00000400
0120f1: tabset    str(b'JobResult\x00')
0120ff: jt        #0x000000f4, #0x0000000a
012109: comp      S3[B2], #0x7f
01210e: jnz       #0x0000007f
012114: move      B0, B2
012118: adds      B0, #0x02
01211c: comp      I3, #0x0000
012121: jz        #0x00000038
012127: comp      S3[B0], #0x21
01212c: jz        #0x00000011
012132: comp      S3[B0], #0x23
012137: jz        #0x00000006
01213d: jump      #0x0000001c
012143: comp      I6, #0x0001
012148: jz        #0x00000006
01214e: wait      #0x00000001
012154: subb      I6, #0x0001
012159: jnz       #0xfffffecc
01215f: fix2hex   S1, S3[B0]
012164: tabseek   str(b'SB\x00'), S1
01216c: tabget    S1, str(b'STATUS_TEXT\x00')
01217d: ergs      str(b'JOB_STATUS\x00'), S1
01218d: jump      #0x000000c1
012193: comp      I3, #0x0000
012198: jz        #0x00000053
01219e: move      B3, #0x03
0121a2: adds      B3, #0x01
0121a6: move      B1, S2[B3]
0121ab: adds      B1, #0x40
0121af: comp      S3[B2], B1
0121b4: jz        #0x00000037
0121ba: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_ECU_INCORRECT_RESPONSE_ID\x00')
0121eb: jump      #0x00000063
0121f1: push      #0x00000001
0121f7: jump      #0x0000005d
0121fd: push      #0x00000000
012203: ergs      str(b'JOB_MESSAGE\x00'), str(b'Table JobResult not found\x00')
01222f: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_TABLE\x00')
01224c: clrt      
01224e: jump      #0x00000006
012254: push      #0x00000000
01225a: settmr    R9a
01225d: pop       L1
012260: pop       L0
012263: pop       L0
012266: pop       L0
012269: pop       L0
01226c: pop       L0
01226f: push      L1
012272: push      #0x00000000
012278: pop       L1
01227b: pop       L0
01227e: comp      L0, L1
012282: jz        #0x0000000c
012288: push      #0x00000000
01228e: jump      #0x00000006
012294: push      #0x00000001
01229a: pop       L0
01229d: jz        #0x00000004
0122a3: nop       
0122a5: eoj       