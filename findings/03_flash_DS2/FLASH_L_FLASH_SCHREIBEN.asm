; FLASH_L.PRG FLASH_SCHREIBEN @0xa67e
00a67e: clear     S1
00a681: move      S1, S2
00a685: push      #0x00000001
00a68b: clear     S2
00a68e: push      #0x00000001
00a694: pop       L1
00a697: pop       L0
00a69a: push      L1
00a69d: pop       L0
00a6a0: clear     S1
00a6a3: move      S1, S5
00a6a7: push      #0x00000001
00a6ad: clear     S5
00a6b0: push      #0x00000001
00a6b6: pop       L1
00a6b9: pop       L0
00a6bc: push      L1
00a6bf: pop       L0
00a6c2: clear     S1
00a6c5: move      S1, S6
00a6c9: push      #0x00000001
00a6cf: clear     S6
00a6d2: push      #0x00000001
00a6d8: pop       L1
00a6db: pop       L0
00a6de: push      L1
00a6e1: pop       L0
00a6e4: clear     S1
00a6e7: move      S1, str(b'\x06\x00\x80%\x13\x00\x00\x00\x00\x00\x00\x00\x19\x00\x14\x00')
00a6fc: push      #0x00000001
00a702: xsetpar   str(b'\x06\x00\x80%\x13\x00\x00\x00\x00\x00\x00\x00\x19\x00\x14\x00')
00a716: push      #0x00000001
00a71c: pop       L1
00a71f: pop       L0
00a722: push      L1
00a725: pop       L0
00a728: clear     S1
00a72b: pary      S1
00a72e: jz        #0x0000000c
00a734: push      #0x00000001
00a73a: jump      #0x00000006
00a740: push      #0x00000000
00a746: clear     S5
00a749: move      S5, S1
00a74d: pop       L0
00a750: clear     S1
00a753: move      S1, S5
00a757: push      #0x00000001
00a75d: slen      L0, S5
00a761: push      L0
00a764: pop       L1
00a767: pop       L0
00a76a: push      L1
00a76d: atsp      L0, #0x00000004
00a774: move      S0[#0x0002], B0
00a77a: move      S0[#0x0003], B1
00a780: pop       L0
00a783: clear     S1
00a786: move      S1, S6
00a78a: push      #0x00000001
00a790: clear     S1
00a793: move      S1, S5
00a797: push      #0x00000001
00a79d: move      L0, #0x00000003
00a7a4: push      L0
00a7a7: clear     L0
00a7aa: move      I0, S0[#0x0002]
00a7b0: jpl       #0x00000005
00a7b6: move      I1, #0xffff
00a7bb: push      L0
00a7be: move      L0, #0x00000003
00a7c5: push      L0
00a7c8: pop       L1
00a7cb: pop       L0
00a7ce: subb      L0, L1
00a7d2: push      L0
00a7d5: atsp      L2, #0x00000004
00a7dc: move      S1, S5
00a7e0: move      L0, #0x00000003
00a7e7: move      L1, L2
00a7eb: move      S6, S1[L0 :L1]
00a7f1: slen      L0, S6
00a7f5: push      L0
00a7f8: pop       L1
00a7fb: pop       L0
00a7fe: pop       L0
00a801: pop       L0
00a804: pop       L0
00a807: push      L1
00a80a: pop       L0
00a80d: clear     S1
00a810: move      S1, str(b'\x13\t\x07\x06\x00\x00\x00\x00')
00a81d: push      #0x00000001
00a823: clear     S4
00a826: move      S4, S1
00a82a: pop       L0
00a82d: clear     S1
00a830: move      S1, S6
00a834: push      #0x00000001
00a83a: slen      L0, S6
00a83e: push      L0
00a841: pop       L1
00a844: pop       L0
00a847: push      L1
00a84a: atsp      L0, #0x00000004
00a851: move      S0[#0x0000], B0
00a857: move      S0[#0x0001], B1
00a85d: pop       L0
00a860: move      L0, #0x00000000
00a867: push      L0
00a86a: move      L0, #0x00000000
00a871: push      L0
00a874: atsp      L1, #0x00000004
00a87b: clear     S1
00a87e: move      S1, S4
00a882: clear     L0
00a885: move      B0, S1[L1]
00a88a: push      L0
00a88d: pop       L0
00a890: pop       L1
00a893: push      L0
00a896: pop       L0
00a899: pop       L1
00a89c: push      L0
00a89f: move      S2[L1], B0
00a8a4: pop       L0
00a8a7: move      L0, #0x00000001
00a8ae: push      L0
00a8b1: move      L0, #0x00000009
00a8b8: push      L0
00a8bb: pop       L0
00a8be: pop       L1
00a8c1: push      L0
00a8c4: move      S2[L1], B0
00a8c9: pop       L0
00a8cc: move      L0, #0x00000002
00a8d3: push      L0
00a8d6: move      L0, #0x00000002
00a8dd: push      L0
00a8e0: atsp      L1, #0x00000004
00a8e7: clear     S1
00a8ea: move      S1, S4
00a8ee: clear     L0
00a8f1: move      B0, S1[L1]
00a8f6: push      L0
00a8f9: pop       L0
00a8fc: pop       L1
00a8ff: push      L0
00a902: pop       L0
00a905: pop       L1
00a908: push      L0
00a90b: move      S2[L1], B0
00a910: pop       L0
00a913: move      L0, #0x00000003
00a91a: push      L0
00a91d: move      L0, #0x00000003
00a924: push      L0
00a927: atsp      L1, #0x00000004
00a92e: clear     S1
00a931: move      S1, S4
00a935: clear     L0
00a938: move      B0, S1[L1]
00a93d: push      L0
00a940: pop       L0
00a943: pop       L1
00a946: push      L0
00a949: pop       L0
00a94c: pop       L1
00a94f: push      L0
00a952: move      S2[L1], B0
00a957: pop       L0
00a95a: move      L0, #0x00000004
00a961: push      L0
00a964: move      L0, #0x00000000
00a96b: push      L0
00a96e: atsp      L1, #0x00000004
00a975: clear     S1
00a978: move      S1, S5
00a97c: clear     L0
00a97f: move      B0, S1[L1]
00a984: push      L0
00a987: pop       L0
00a98a: pop       L1
00a98d: push      L0
00a990: pop       L0
00a993: pop       L1
00a996: push      L0
00a999: move      S2[L1], B0
00a99e: pop       L0
00a9a1: move      L0, #0x00000005
00a9a8: push      L0
00a9ab: move      L0, #0x00000001
00a9b2: push      L0
00a9b5: atsp      L1, #0x00000004
00a9bc: clear     S1
00a9bf: move      S1, S5
00a9c3: clear     L0
00a9c6: move      B0, S1[L1]
00a9cb: push      L0
00a9ce: pop       L0
00a9d1: pop       L1
00a9d4: push      L0
00a9d7: pop       L0
00a9da: pop       L1
00a9dd: push      L0
00a9e0: move      S2[L1], B0
00a9e5: pop       L0
00a9e8: move      L0, #0x00000006
00a9ef: push      L0
00a9f2: move      L0, #0x00000002
00a9f9: push      L0
00a9fc: atsp      L1, #0x00000004
00aa03: clear     S1
00aa06: move      S1, S5
00aa0a: clear     L0
00aa0d: move      B0, S1[L1]
00aa12: push      L0
00aa15: pop       L0
00aa18: pop       L1
00aa1b: push      L0
00aa1e: pop       L0
00aa21: pop       L1
00aa24: push      L0
00aa27: move      S2[L1], B0
00aa2c: pop       L0
00aa2f: move      L0, #0x00000007
00aa36: push      L0
00aa39: move      L0, #0x00000000
00aa40: push      L0
00aa43: pop       L0
00aa46: pop       L1
00aa49: push      L0
00aa4c: move      S2[L1], B0
00aa51: pop       L0
00aa54: clear     S1
00aa57: move      S1, S4
00aa5b: push      #0x00000001
00aa61: clear     S1
00aa64: move      S1, S2
00aa68: push      #0x00000001
00aa6e: clear     S4
00aa71: xsend     S4, S2
00aa75: push      #0x00000001
00aa7b: pop       L1
00aa7e: pop       L0
00aa81: pop       L0
00aa84: push      L1
00aa87: pop       L0
00aa8a: clear     S1
00aa8d: move      S1, str(b'JobResult\x00')
00aa9c: push      #0x00000001
00aaa2: tabset    str(b'JobResult\x00')
00aab0: push      #0x00000001
00aab6: pop       L1
00aab9: pop       L0
00aabc: push      L1
00aabf: pop       L0
00aac2: clear     S1
00aac5: move      S1, str(b'SB\x00')
00aacd: push      #0x00000001
00aad3: move      L0, #0x00000002
00aada: push      L0
00aadd: atsp      L1, #0x00000004
00aae4: clear     S1
00aae7: move      S1, S4
00aaeb: clear     L0
00aaee: move      B0, S1[L1]
00aaf3: push      L0
00aaf6: pop       L0
00aaf9: pop       L1
00aafc: push      L0
00aaff: atsp      L2, #0x00000004
00ab06: move      L0, L2
00ab0a: fix2hex   S1, B0
00ab0e: tabseek   str(b'SB\x00'), S1
00ab16: jz        #0x0000000c
00ab1c: push      #0x00000001
00ab22: jump      #0x00000006
00ab28: push      #0x00000000
00ab2e: pop       L1
00ab31: pop       L0
00ab34: pop       L0
00ab37: push      L1
00ab3a: pop       L0
00ab3d: clear     S1
00ab40: move      S1, S3
00ab44: push      #0x00000001
00ab4a: clear     S1
00ab4d: move      S1, str(b'STATUS_TEXT\x00')
00ab5e: push      #0x00000001
00ab64: tabget    S3, str(b'STATUS_TEXT\x00')
00ab75: push      #0x00000001
00ab7b: pop       L1
00ab7e: pop       L0
00ab81: pop       L0
00ab84: push      L1
00ab87: pop       L0
00ab8a: clear     S1
00ab8d: move      S1, S3
00ab91: push      #0x00000001
00ab97: clear     S1
00ab9a: move      S1, str(b'BUSY\x00')
00aba4: push      #0x00000001
00abaa: move      L0, #0x00000001
00abb1: strcmp    S3, str(b'BUSY\x00')
00abbb: jz        #0x00000007
00abc1: move      L0, #0x00000000
00abc8: push      L0
00abcb: pop       L1
00abce: pop       L0
00abd1: pop       L0
00abd4: push      L1
00abd7: move      L0, #0x00000000
00abde: push      L0
00abe1: pop       L1
00abe4: pop       L0
00abe7: comp      L0, L1
00abeb: jz        #0x0000000c
00abf1: push      #0x00000000
00abf7: jump      #0x00000006
00abfd: push      #0x00000001
00ac03: pop       L0
00ac06: jz        #0x00000006
00ac0c: jump      #0xfffffe42
00ac12: clear     S1
00ac15: move      S1, S3
00ac19: push      #0x00000001
00ac1f: ergs      str(b'JOB_STATUS\x00'), S1
00ac2f: pop       L0
00ac32: clear     S1
00ac35: move      S1, S3
00ac39: push      #0x00000001
00ac3f: clear     S1
00ac42: move      S1, str(b'OKAY\x00')
00ac4c: push      #0x00000001
00ac52: move      L0, #0x00000001
00ac59: strcmp    S3, str(b'OKAY\x00')
00ac63: jz        #0x00000007
00ac69: move      L0, #0x00000000
00ac70: push      L0
00ac73: pop       L1
00ac76: pop       L0
00ac79: pop       L0
00ac7c: push      L1
00ac7f: pop       L0
00ac82: jz        #0x00000004
00ac88: nop       
00ac8a: eoj       