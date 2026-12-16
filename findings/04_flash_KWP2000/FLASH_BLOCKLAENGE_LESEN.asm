; FLASH_BLOCKLAENGE_LESEN @0x10f86 (189)
010f86: clear     S1
010f89: move      S1, str(b'\x83\xff\xf1"%\x01')
010f94: clear     S2
010f97: move      S2, S1
010f9b: clear     S1
010f9e: move      S1, S5
010fa2: push      #0x00000001
010fa8: clear     S5
010fab: push      #0x00000001
010fb1: pop       L1
010fb4: pop       L0
010fb7: push      L1
010fba: pop       L0
010fbd: clear     S1
010fc0: move      S1, S5
010fc4: push      #0x00000001
010fca: shmget    S5, str(b'\x00')
010fd0: push      #0x00000001
010fd6: pop       L1
010fd9: pop       L0
010fdc: push      L1
010fdf: pop       L0
010fe2: move      L0, #0x00000001
010fe9: push      L0
010fec: move      L0, #0x000003ea
010ff3: push      L0
010ff6: atsp      L1, #0x00000004
010ffd: clear     S1
011000: move      S1, S5
011004: clear     L0
011007: move      B0, S1[L1]
01100c: push      L0
01100f: pop       L0
011012: pop       L1
011015: push      L0
011018: pop       L0
01101b: pop       L1
01101e: push      L0
011021: move      S2[L1], B0
011026: pop       L0
011029: move      L0, #0x000003e9
011030: push      L0
011033: atsp      L1, #0x00000004
01103a: clear     S1
01103d: move      S1, S5
011041: clear     L0
011044: move      B0, S1[L1]
011049: push      L0
01104c: pop       L0
01104f: pop       L1
011052: push      L0
011055: jump      #0x0000073b
01105b: clear     S1
01105e: move      S1, S2
011062: push      #0x00000001
011068: slen      I0, S2
01106c: comp      I0, #0x0000
011071: jz        #0x00000035
011077: move      B0, S2[#0x0000]
01107d: and       B0, #0x3f
011081: comp      B0, #0x00
011085: jz        #0x0000000f
01108b: clear     S1
01108e: move      S1[#0x0000], B0
011094: spaste    S2[#0x0003], S1
01109a: move      S2[#0x0000], #0xb8
0110a0: push      #0x00000001
0110a6: jump      #0x00000006
0110ac: push      #0x00000000
0110b2: pop       L1
0110b5: pop       L0
0110b8: push      L1
0110bb: pop       L0
0110be: etag      #0x0000000c, str(b'_TEL_AUFTRAG\x00')
0110d3: push      #0x00000001
0110d9: jump      #0x00000006
0110df: push      #0x00000000
0110e5: pop       L0
0110e8: jz        #0x00000024
0110ee: nop       
0110f0: clear     S1
0110f3: move      S1, S2
0110f7: push      #0x00000001
0110fd: ergy      str(b'_TEL_AUFTRAG\x00'), S1
01110f: pop       L0
011112: clear     S1
011115: move      S1, S3
011119: push      #0x00000001
01111f: clear     S1
011122: move      S1, S2
011126: push      #0x00000001
01112c: clear     S1
01112f: move      S1, S4
011133: push      #0x00000001
011139: clear     S1
01113c: move      S1, str(b'_TEL_ANTWORT\x00')
01114e: push      #0x00000001
011154: move      L0, #0x00000002
01115b: push      L0
01115e: gettmr    R9a
011161: move      B13, #0x00
011165: move      B12, #0x02
011169: adds      I6, #0x0001
01116e: clear     S3
011171: clear     S4
011174: xsend     S3, S2
011178: slen      I3, S2
01117c: slen      I4, S3
011180: comp      I4, #0x0000
011185: jz        #0x0000020c
01118b: move      S1, str(b'_TEL_ANTWORT\x00')
01119d: scmp      S1, str(b'\x00')
0111a3: jz        #0x00000027
0111a9: etag      #0x00000012, str(b'_TEL_ANTWORT\x00')
0111be: ergy      str(b'_TEL_ANTWORT\x00'), S3
0111d0: move      B2, #0x03
0111d4: move      I2, S3[B2]
0111d9: and       I2, #0x00ff
0111de: adds      B2, #0x01
0111e2: move      I5, #0x0001
0111e7: adds      B10, B2
0111eb: adds      I5, I2
0111ef: comp      I5, I4
0111f3: jz        #0x0000002f
0111f9: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_ECU_INCORRECT_LEN\x00')
011222: jump      #0x0000016f
011228: move      S4, S3[B2 :I2]
01122e: settmr    #0x00000400
011234: tabset    str(b'JobResult\x00')
011242: jt        #0x000000f4, #0x0000000a
01124c: comp      S3[B2], #0x7f
011251: jnz       #0x0000007f
011257: move      B0, B2
01125b: adds      B0, #0x02
01125f: comp      I3, #0x0000
011264: jz        #0x00000038
01126a: comp      S3[B0], #0x21
01126f: jz        #0x00000011
011275: comp      S3[B0], #0x23
01127a: jz        #0x00000006
011280: jump      #0x0000001c
011286: comp      I6, #0x0001
01128b: jz        #0x00000006
011291: wait      #0x00000001
011297: subb      I6, #0x0001
01129c: jnz       #0xfffffecc
0112a2: fix2hex   S1, S3[B0]
0112a7: tabseek   str(b'SB\x00'), S1
0112af: tabget    S1, str(b'STATUS_TEXT\x00')
0112c0: ergs      str(b'JOB_STATUS\x00'), S1
0112d0: jump      #0x000000c1
0112d6: comp      I3, #0x0000
0112db: jz        #0x00000053
0112e1: move      B3, #0x03
0112e5: adds      B3, #0x01
0112e9: move      B1, S2[B3]
0112ee: adds      B1, #0x40
0112f2: comp      S3[B2], B1
0112f7: jz        #0x00000037
0112fd: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_ECU_INCORRECT_RESPONSE_ID\x00')
01132e: jump      #0x00000063
011334: push      #0x00000001
01133a: jump      #0x0000005d
011340: push      #0x00000000
011346: ergs      str(b'JOB_MESSAGE\x00'), str(b'Table JobResult not found\x00')
011372: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_TABLE\x00')
01138f: clrt      
011391: jump      #0x00000006
011397: push      #0x00000000
01139d: settmr    R9a
0113a0: pop       L1
0113a3: pop       L0
0113a6: pop       L0
0113a9: pop       L0
0113ac: pop       L0
0113af: pop       L0
0113b2: push      L1
0113b5: push      #0x00000000
0113bb: pop       L1
0113be: pop       L0
0113c1: comp      L0, L1
0113c5: jz        #0x0000000c
0113cb: push      #0x00000000
0113d1: jump      #0x00000006
0113d7: push      #0x00000001
0113dd: pop       L0
0113e0: jz        #0x00000004
0113e6: nop       
0113e8: eoj       