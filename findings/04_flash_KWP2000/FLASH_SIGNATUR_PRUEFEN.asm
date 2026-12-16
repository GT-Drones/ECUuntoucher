; 00FLASH.PRG  job FLASH_SIGNATUR_PRUEFEN  @0x15484  (190 instr)
015484: clear     S1
015487: move      S1, str(b'\x82\xff\xf11\n')
015491: clear     S2
015494: move      S2, S1
015498: nop       
01549a: clear     S1
01549d: move      S1, S5
0154a1: push      #0x00000001
0154a7: clear     S5
0154aa: push      #0x00000001
0154b0: pop       L1
0154b3: pop       L0
0154b6: push      L1
0154b9: pop       L0
0154bc: clear     S1
0154bf: move      S1, S5
0154c3: push      #0x00000001
0154c9: shmget    S5, str(b'\x00')
0154cf: push      #0x00000001
0154d5: pop       L1
0154d8: pop       L0
0154db: push      L1
0154de: pop       L0
0154e1: move      L0, #0x00000001
0154e8: push      L0
0154eb: move      L0, #0x000003ea
0154f2: push      L0
0154f5: atsp      L1, #0x00000004
0154fc: clear     S1
0154ff: move      S1, S5
015503: clear     L0
015506: move      B0, S1[L1]
01550b: push      L0
01550e: pop       L0
015511: pop       L1
015514: push      L0
015517: pop       L0
01551a: pop       L1
01551d: push      L0
015520: move      S2[L1], B0
015525: pop       L0
015528: move      L0, #0x000003e9
01552f: push      L0
015532: atsp      L1, #0x00000004
015539: clear     S1
01553c: move      S1, S5
015540: clear     L0
015543: move      B0, S1[L1]
015548: push      L0
01554b: pop       L0
01554e: pop       L1
015551: push      L0
015554: jump      #0x0000073b
01555a: clear     S1
01555d: move      S1, S2
015561: push      #0x00000001
015567: slen      I0, S2
01556b: comp      I0, #0x0000
015570: jz        #0x00000035
015576: move      B0, S2[#0x0000]
01557c: and       B0, #0x3f
015580: comp      B0, #0x00
015584: jz        #0x0000000f
01558a: clear     S1
01558d: move      S1[#0x0000], B0
015593: spaste    S2[#0x0003], S1
015599: move      S2[#0x0000], #0xb8
01559f: push      #0x00000001
0155a5: jump      #0x00000006
0155ab: push      #0x00000000
0155b1: pop       L1
0155b4: pop       L0
0155b7: push      L1
0155ba: pop       L0
0155bd: etag      #0x0000000c, str(b'_TEL_AUFTRAG\x00')
0155d2: push      #0x00000001
0155d8: jump      #0x00000006
0155de: push      #0x00000000
0155e4: pop       L0
0155e7: jz        #0x00000024
0155ed: nop       
0155ef: clear     S1
0155f2: move      S1, S2
0155f6: push      #0x00000001
0155fc: ergy      str(b'_TEL_AUFTRAG\x00'), S1
01560e: pop       L0
015611: clear     S1
015614: move      S1, S3
015618: push      #0x00000001
01561e: clear     S1
015621: move      S1, S2
015625: push      #0x00000001
01562b: clear     S1
01562e: move      S1, S4
015632: push      #0x00000001
015638: clear     S1
01563b: move      S1, str(b'_TEL_ANTWORT\x00')
01564d: push      #0x00000001
015653: move      L0, #0x00000002
01565a: push      L0
01565d: gettmr    R9a
015660: move      B13, #0x00
015664: move      B12, #0x02
015668: adds      I6, #0x0001
01566d: clear     S3
015670: clear     S4
015673: xsend     S3, S2
015677: slen      I3, S2
01567b: slen      I4, S3
01567f: comp      I4, #0x0000
015684: jz        #0x0000020c
01568a: move      S1, str(b'_TEL_ANTWORT\x00')
01569c: scmp      S1, str(b'\x00')
0156a2: jz        #0x00000027
0156a8: etag      #0x00000012, str(b'_TEL_ANTWORT\x00')
0156bd: ergy      str(b'_TEL_ANTWORT\x00'), S3
0156cf: move      B2, #0x03
0156d3: move      I2, S3[B2]
0156d8: and       I2, #0x00ff
0156dd: adds      B2, #0x01
0156e1: move      I5, #0x0001
0156e6: adds      B10, B2
0156ea: adds      I5, I2
0156ee: comp      I5, I4
0156f2: jz        #0x0000002f
0156f8: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_ECU_INCORRECT_LEN\x00')
015721: jump      #0x0000016f
015727: move      S4, S3[B2 :I2]
01572d: settmr    #0x00000400
015733: tabset    str(b'JobResult\x00')
015741: jt        #0x000000f4, #0x0000000a
01574b: comp      S3[B2], #0x7f
015750: jnz       #0x0000007f
015756: move      B0, B2
01575a: adds      B0, #0x02
01575e: comp      I3, #0x0000
015763: jz        #0x00000038
015769: comp      S3[B0], #0x21
01576e: jz        #0x00000011
015774: comp      S3[B0], #0x23
015779: jz        #0x00000006
01577f: jump      #0x0000001c
015785: comp      I6, #0x0001
01578a: jz        #0x00000006
015790: wait      #0x00000001
015796: subb      I6, #0x0001
01579b: jnz       #0xfffffecc
0157a1: fix2hex   S1, S3[B0]
0157a6: tabseek   str(b'SB\x00'), S1
0157ae: tabget    S1, str(b'STATUS_TEXT\x00')
0157bf: ergs      str(b'JOB_STATUS\x00'), S1
0157cf: jump      #0x000000c1
0157d5: comp      I3, #0x0000
0157da: jz        #0x00000053
0157e0: move      B3, #0x03
0157e4: adds      B3, #0x01
0157e8: move      B1, S2[B3]
0157ed: adds      B1, #0x40
0157f1: comp      S3[B2], B1
0157f6: jz        #0x00000037
0157fc: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_ECU_INCORRECT_RESPONSE_ID\x00')
01582d: jump      #0x00000063
015833: push      #0x00000001
015839: jump      #0x0000005d
01583f: push      #0x00000000
015845: ergs      str(b'JOB_MESSAGE\x00'), str(b'Table JobResult not found\x00')
015871: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_TABLE\x00')
01588e: clrt      
015890: jump      #0x00000006
015896: push      #0x00000000
01589c: settmr    R9a
01589f: pop       L1
0158a2: pop       L0
0158a5: pop       L0
0158a8: pop       L0
0158ab: pop       L0
0158ae: pop       L0
0158b1: push      L1
0158b4: push      #0x00000000
0158ba: pop       L1
0158bd: pop       L0
0158c0: comp      L0, L1
0158c4: jz        #0x0000000c
0158ca: push      #0x00000000
0158d0: jump      #0x00000006
0158d6: push      #0x00000001
0158dc: pop       L0
0158df: jz        #0x00000004
0158e5: nop       
0158e7: eoj       