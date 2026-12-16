; 00FLASH.PRG  job FLASH_LOESCHEN  @0x17a63  (189 instr)
017a63: clear     S1
017a66: move      S1, str(b'\x82\xff\xf1\x11\x01')
017a70: clear     S2
017a73: move      S2, S1
017a77: clear     S1
017a7a: move      S1, S5
017a7e: push      #0x00000001
017a84: clear     S5
017a87: push      #0x00000001
017a8d: pop       L1
017a90: pop       L0
017a93: push      L1
017a96: pop       L0
017a99: clear     S1
017a9c: move      S1, S5
017aa0: push      #0x00000001
017aa6: shmget    S5, str(b'\x00')
017aac: push      #0x00000001
017ab2: pop       L1
017ab5: pop       L0
017ab8: push      L1
017abb: pop       L0
017abe: move      L0, #0x00000001
017ac5: push      L0
017ac8: move      L0, #0x000003ea
017acf: push      L0
017ad2: atsp      L1, #0x00000004
017ad9: clear     S1
017adc: move      S1, S5
017ae0: clear     L0
017ae3: move      B0, S1[L1]
017ae8: push      L0
017aeb: pop       L0
017aee: pop       L1
017af1: push      L0
017af4: pop       L0
017af7: pop       L1
017afa: push      L0
017afd: move      S2[L1], B0
017b02: pop       L0
017b05: move      L0, #0x000003e9
017b0c: push      L0
017b0f: atsp      L1, #0x00000004
017b16: clear     S1
017b19: move      S1, S5
017b1d: clear     L0
017b20: move      B0, S1[L1]
017b25: push      L0
017b28: pop       L0
017b2b: pop       L1
017b2e: push      L0
017b31: jump      #0x0000073b
017b37: clear     S1
017b3a: move      S1, S2
017b3e: push      #0x00000001
017b44: slen      I0, S2
017b48: comp      I0, #0x0000
017b4d: jz        #0x00000035
017b53: move      B0, S2[#0x0000]
017b59: and       B0, #0x3f
017b5d: comp      B0, #0x00
017b61: jz        #0x0000000f
017b67: clear     S1
017b6a: move      S1[#0x0000], B0
017b70: spaste    S2[#0x0003], S1
017b76: move      S2[#0x0000], #0xb8
017b7c: push      #0x00000001
017b82: jump      #0x00000006
017b88: push      #0x00000000
017b8e: pop       L1
017b91: pop       L0
017b94: push      L1
017b97: pop       L0
017b9a: etag      #0x0000000c, str(b'_TEL_AUFTRAG\x00')
017baf: push      #0x00000001
017bb5: jump      #0x00000006
017bbb: push      #0x00000000
017bc1: pop       L0
017bc4: jz        #0x00000024
017bca: nop       
017bcc: clear     S1
017bcf: move      S1, S2
017bd3: push      #0x00000001
017bd9: ergy      str(b'_TEL_AUFTRAG\x00'), S1
017beb: pop       L0
017bee: clear     S1
017bf1: move      S1, S3
017bf5: push      #0x00000001
017bfb: clear     S1
017bfe: move      S1, S2
017c02: push      #0x00000001
017c08: clear     S1
017c0b: move      S1, S4
017c0f: push      #0x00000001
017c15: clear     S1
017c18: move      S1, str(b'_TEL_ANTWORT\x00')
017c2a: push      #0x00000001
017c30: move      L0, #0x00000002
017c37: push      L0
017c3a: gettmr    R9a
017c3d: move      B13, #0x00
017c41: move      B12, #0x02
017c45: adds      I6, #0x0001
017c4a: clear     S3
017c4d: clear     S4
017c50: xsend     S3, S2
017c54: slen      I3, S2
017c58: slen      I4, S3
017c5c: comp      I4, #0x0000
017c61: jz        #0x0000020c
017c67: move      S1, str(b'_TEL_ANTWORT\x00')
017c79: scmp      S1, str(b'\x00')
017c7f: jz        #0x00000027
017c85: etag      #0x00000012, str(b'_TEL_ANTWORT\x00')
017c9a: ergy      str(b'_TEL_ANTWORT\x00'), S3
017cac: move      B2, #0x03
017cb0: move      I2, S3[B2]
017cb5: and       I2, #0x00ff
017cba: adds      B2, #0x01
017cbe: move      I5, #0x0001
017cc3: adds      B10, B2
017cc7: adds      I5, I2
017ccb: comp      I5, I4
017ccf: jz        #0x0000002f
017cd5: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_ECU_INCORRECT_LEN\x00')
017cfe: jump      #0x0000016f
017d04: move      S4, S3[B2 :I2]
017d0a: settmr    #0x00000400
017d10: tabset    str(b'JobResult\x00')
017d1e: jt        #0x000000f4, #0x0000000a
017d28: comp      S3[B2], #0x7f
017d2d: jnz       #0x0000007f
017d33: move      B0, B2
017d37: adds      B0, #0x02
017d3b: comp      I3, #0x0000
017d40: jz        #0x00000038
017d46: comp      S3[B0], #0x21
017d4b: jz        #0x00000011
017d51: comp      S3[B0], #0x23
017d56: jz        #0x00000006
017d5c: jump      #0x0000001c
017d62: comp      I6, #0x0001
017d67: jz        #0x00000006
017d6d: wait      #0x00000001
017d73: subb      I6, #0x0001
017d78: jnz       #0xfffffecc
017d7e: fix2hex   S1, S3[B0]
017d83: tabseek   str(b'SB\x00'), S1
017d8b: tabget    S1, str(b'STATUS_TEXT\x00')
017d9c: ergs      str(b'JOB_STATUS\x00'), S1
017dac: jump      #0x000000c1
017db2: comp      I3, #0x0000
017db7: jz        #0x00000053
017dbd: move      B3, #0x03
017dc1: adds      B3, #0x01
017dc5: move      B1, S2[B3]
017dca: adds      B1, #0x40
017dce: comp      S3[B2], B1
017dd3: jz        #0x00000037
017dd9: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_ECU_INCORRECT_RESPONSE_ID\x00')
017e0a: jump      #0x00000063
017e10: push      #0x00000001
017e16: jump      #0x0000005d
017e1c: push      #0x00000000
017e22: ergs      str(b'JOB_MESSAGE\x00'), str(b'Table JobResult not found\x00')
017e4e: ergs      str(b'JOB_STATUS\x00'), str(b'ERROR_TABLE\x00')
017e6b: clrt      
017e6d: jump      #0x00000006
017e73: push      #0x00000000
017e79: settmr    R9a
017e7c: pop       L1
017e7f: pop       L0
017e82: pop       L0
017e85: pop       L0
017e88: pop       L0
017e8b: pop       L0
017e8e: push      L1
017e91: push      #0x00000000
017e97: pop       L1
017e9a: pop       L0
017e9d: comp      L0, L1
017ea1: jz        #0x0000000c
017ea7: push      #0x00000000
017ead: jump      #0x00000006
017eb3: push      #0x00000001
017eb9: pop       L0
017ebc: jz        #0x00000004
017ec2: nop       
017ec4: eoj       