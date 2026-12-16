; FLASH053.PRG FLASH_SCHREIBEN_ENDE @0xa58f (364)
00a58f: clear     S1
00a592: move      S1, S2
00a596: push      #0x00000001
00a59c: clear     S2
00a59f: push      #0x00000001
00a5a5: pop       L1
00a5a8: pop       L0
00a5ab: push      L1
00a5ae: pop       L0
00a5b1: clear     S1
00a5b4: move      S1, S5
00a5b8: push      #0x00000001
00a5be: clear     S5
00a5c1: push      #0x00000001
00a5c7: pop       L1
00a5ca: pop       L0
00a5cd: push      L1
00a5d0: pop       L0
00a5d3: clear     S1
00a5d6: move      S1, S6
00a5da: push      #0x00000001
00a5e0: clear     S6
00a5e3: push      #0x00000001
00a5e9: pop       L1
00a5ec: pop       L0
00a5ef: push      L1
00a5f2: pop       L0
00a5f5: clear     S1
00a5f8: pary      S1
00a5fb: jz        #0x0000000c
00a601: push      #0x00000001
00a607: jump      #0x00000006
00a60d: push      #0x00000000
00a613: clear     S5
00a616: move      S5, S1
00a61a: pop       L0
00a61d: clear     S1
00a620: move      S1, S5
00a624: push      #0x00000001
00a62a: slen      L0, S5
00a62e: push      L0
00a631: pop       L1
00a634: pop       L0
00a637: push      L1
00a63a: atsp      L0, #0x00000004
00a641: move      S0[#0x0002], B0
00a647: move      S0[#0x0003], B1
00a64d: pop       L0
00a650: clear     S1
00a653: move      S1, S6
00a657: push      #0x00000001
00a65d: clear     S1
00a660: move      S1, S5
00a664: push      #0x00000001
00a66a: move      L0, #0x00000003
00a671: push      L0
00a674: clear     L0
00a677: move      I0, S0[#0x0002]
00a67d: jpl       #0x00000005
00a683: move      I1, #0xffff
00a688: push      L0
00a68b: move      L0, #0x00000003
00a692: push      L0
00a695: pop       L1
00a698: pop       L0
00a69b: subb      L0, L1
00a69f: push      L0
00a6a2: atsp      L2, #0x00000004
00a6a9: move      S1, S5
00a6ad: move      L0, #0x00000003
00a6b4: move      L1, L2
00a6b8: move      S6, S1[L0 :L1]
00a6be: slen      L0, S6
00a6c2: push      L0
00a6c5: pop       L1
00a6c8: pop       L0
00a6cb: pop       L0
00a6ce: pop       L0
00a6d1: pop       L0
00a6d4: push      L1
00a6d7: pop       L0
00a6da: clear     S1
00a6dd: move      S1, str(b'\x12\t\x07\x02\x00\x00\x00\x00')
00a6ea: push      #0x00000001
00a6f0: clear     S4
00a6f3: move      S4, S1
00a6f7: pop       L0
00a6fa: clear     S1
00a6fd: move      S1, S6
00a701: push      #0x00000001
00a707: slen      L0, S6
00a70b: push      L0
00a70e: pop       L1
00a711: pop       L0
00a714: push      L1
00a717: atsp      L0, #0x00000004
00a71e: move      S0[#0x0000], B0
00a724: move      S0[#0x0001], B1
00a72a: pop       L0
00a72d: move      L0, #0x00000000
00a734: push      L0
00a737: move      L0, #0x00000000
00a73e: push      L0
00a741: atsp      L1, #0x00000004
00a748: clear     S1
00a74b: move      S1, S4
00a74f: clear     L0
00a752: move      B0, S1[L1]
00a757: push      L0
00a75a: pop       L0
00a75d: pop       L1
00a760: push      L0
00a763: pop       L0
00a766: pop       L1
00a769: push      L0
00a76c: move      S2[L1], B0
00a771: pop       L0
00a774: move      L0, #0x00000001
00a77b: push      L0
00a77e: clear     L0
00a781: move      I0, S0[#0x0000]
00a787: jpl       #0x00000005
00a78d: move      I1, #0xffff
00a792: push      L0
00a795: move      L0, #0x00000009
00a79c: push      L0
00a79f: pop       L1
00a7a2: pop       L0
00a7a5: adds      L0, L1
00a7a9: push      L0
00a7ac: pop       L0
00a7af: pop       L1
00a7b2: push      L0
00a7b5: move      S2[L1], B0
00a7ba: pop       L0
00a7bd: move      L0, #0x00000002
00a7c4: push      L0
00a7c7: move      L0, #0x00000002
00a7ce: push      L0
00a7d1: atsp      L1, #0x00000004
00a7d8: clear     S1
00a7db: move      S1, S4
00a7df: clear     L0
00a7e2: move      B0, S1[L1]
00a7e7: push      L0
00a7ea: pop       L0
00a7ed: pop       L1
00a7f0: push      L0
00a7f3: pop       L0
00a7f6: pop       L1
00a7f9: push      L0
00a7fc: move      S2[L1], B0
00a801: pop       L0
00a804: move      L0, #0x00000003
00a80b: push      L0
00a80e: move      L0, #0x00000003
00a815: push      L0
00a818: atsp      L1, #0x00000004
00a81f: clear     S1
00a822: move      S1, S4
00a826: clear     L0
00a829: move      B0, S1[L1]
00a82e: push      L0
00a831: pop       L0
00a834: pop       L1
00a837: push      L0
00a83a: pop       L0
00a83d: pop       L1
00a840: push      L0
00a843: move      S2[L1], B0
00a848: pop       L0
00a84b: move      L0, #0x00000004
00a852: push      L0
00a855: move      L0, #0x00000000
00a85c: push      L0
00a85f: atsp      L1, #0x00000004
00a866: clear     S1
00a869: move      S1, S5
00a86d: clear     L0
00a870: move      B0, S1[L1]
00a875: push      L0
00a878: pop       L0
00a87b: pop       L1
00a87e: push      L0
00a881: pop       L0
00a884: pop       L1
00a887: push      L0
00a88a: move      S2[L1], B0
00a88f: pop       L0
00a892: move      L0, #0x00000005
00a899: push      L0
00a89c: move      L0, #0x00000001
00a8a3: push      L0
00a8a6: atsp      L1, #0x00000004
00a8ad: clear     S1
00a8b0: move      S1, S5
00a8b4: clear     L0
00a8b7: move      B0, S1[L1]
00a8bc: push      L0
00a8bf: pop       L0
00a8c2: pop       L1
00a8c5: push      L0
00a8c8: pop       L0
00a8cb: pop       L1
00a8ce: push      L0
00a8d1: move      S2[L1], B0
00a8d6: pop       L0
00a8d9: move      L0, #0x00000006
00a8e0: push      L0
00a8e3: move      L0, #0x00000002
00a8ea: push      L0
00a8ed: atsp      L1, #0x00000004
00a8f4: clear     S1
00a8f7: move      S1, S5
00a8fb: clear     L0
00a8fe: move      B0, S1[L1]
00a903: push      L0
00a906: pop       L0
00a909: pop       L1
00a90c: push      L0
00a90f: pop       L0
00a912: pop       L1
00a915: push      L0
00a918: move      S2[L1], B0
00a91d: pop       L0
00a920: move      L0, #0x00000007
00a927: push      L0
00a92a: clear     L0
00a92d: move      I0, S0[#0x0000]
00a933: jpl       #0x00000005
00a939: move      I1, #0xffff
00a93e: push      L0
00a941: pop       L0
00a944: pop       L1
00a947: push      L0
00a94a: move      S2[L1], B0
00a94f: pop       L0
00a952: clear     S1
00a955: move      S1, S2
00a959: push      #0x00000001
00a95f: clear     S1
00a962: move      S1, S6
00a966: push      #0x00000001
00a96c: scat      S2, S6
00a970: push      #0x00000001
00a976: pop       L1
00a979: pop       L0
00a97c: pop       L0
00a97f: push      L1
00a982: pop       L0
00a985: clear     S1
00a988: move      S1, S4
00a98c: push      #0x00000001
00a992: clear     S1
00a995: move      S1, S2
00a999: push      #0x00000001
00a99f: clear     S4
00a9a2: xsend     S4, S2
00a9a6: push      #0x00000001
00a9ac: pop       L1
00a9af: pop       L0
00a9b2: pop       L0
00a9b5: push      L1
00a9b8: pop       L0
00a9bb: clear     S1
00a9be: move      S1, str(b'JobResult\x00')
00a9cd: push      #0x00000001
00a9d3: tabset    str(b'JobResult\x00')
00a9e1: push      #0x00000001
00a9e7: pop       L1
00a9ea: pop       L0
00a9ed: push      L1
00a9f0: pop       L0
00a9f3: clear     S1
00a9f6: move      S1, str(b'SB\x00')
00a9fe: push      #0x00000001
00aa04: move      L0, #0x00000002
00aa0b: push      L0
00aa0e: atsp      L1, #0x00000004
00aa15: clear     S1
00aa18: move      S1, S4
00aa1c: clear     L0
00aa1f: move      B0, S1[L1]
00aa24: push      L0
00aa27: pop       L0
00aa2a: pop       L1
00aa2d: push      L0
00aa30: atsp      L2, #0x00000004
00aa37: move      L0, L2
00aa3b: fix2hex   S1, B0
00aa3f: tabseek   str(b'SB\x00'), S1
00aa47: jz        #0x0000000c
00aa4d: push      #0x00000001
00aa53: jump      #0x00000006
00aa59: push      #0x00000000
00aa5f: pop       L1
00aa62: pop       L0
00aa65: pop       L0
00aa68: push      L1
00aa6b: pop       L0
00aa6e: clear     S1
00aa71: move      S1, S3
00aa75: push      #0x00000001
00aa7b: clear     S1
00aa7e: move      S1, str(b'STATUS_TEXT\x00')
00aa8f: push      #0x00000001
00aa95: tabget    S3, str(b'STATUS_TEXT\x00')
00aaa6: push      #0x00000001
00aaac: pop       L1
00aaaf: pop       L0
00aab2: pop       L0
00aab5: push      L1
00aab8: pop       L0
00aabb: clear     S1
00aabe: move      S1, S3
00aac2: push      #0x00000001
00aac8: clear     S1
00aacb: move      S1, str(b'BUSY\x00')
00aad5: push      #0x00000001
00aadb: move      L0, #0x00000001
00aae2: strcmp    S3, str(b'BUSY\x00')
00aaec: jz        #0x00000007
00aaf2: move      L0, #0x00000000
00aaf9: push      L0
00aafc: pop       L1
00aaff: pop       L0
00ab02: pop       L0
00ab05: push      L1
00ab08: move      L0, #0x00000000
00ab0f: push      L0
00ab12: pop       L1
00ab15: pop       L0
00ab18: comp      L0, L1
00ab1c: jz        #0x0000000c
00ab22: push      #0x00000000
00ab28: jump      #0x00000006
00ab2e: push      #0x00000001
00ab34: pop       L0
00ab37: jz        #0x00000006
00ab3d: jump      #0xfffffe42
00ab43: clear     S1
00ab46: move      S1, S3
00ab4a: push      #0x00000001
00ab50: ergs      str(b'JOB_STATUS\x00'), S1
00ab60: pop       L0
00ab63: clear     S1
00ab66: move      S1, S3
00ab6a: push      #0x00000001
00ab70: clear     S1
00ab73: move      S1, str(b'OKAY\x00')
00ab7d: push      #0x00000001
00ab83: move      L0, #0x00000001
00ab8a: strcmp    S3, str(b'OKAY\x00')
00ab94: jz        #0x00000007
00ab9a: move      L0, #0x00000000
00aba1: push      L0
00aba4: pop       L1
00aba7: pop       L0
00abaa: pop       L0
00abad: push      L1
00abb0: pop       L0
00abb3: jz        #0x00000004
00abb9: nop       
00abbb: eoj       