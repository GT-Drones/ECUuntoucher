; FLASH053.PRG FLASH_SCHREIBEN @0x9e01 (348)
009e01: clear     S1
009e04: move      S1, S2
009e08: push      #0x00000001
009e0e: clear     S2
009e11: push      #0x00000001
009e17: pop       L1
009e1a: pop       L0
009e1d: push      L1
009e20: pop       L0
009e23: clear     S1
009e26: move      S1, S5
009e2a: push      #0x00000001
009e30: clear     S5
009e33: push      #0x00000001
009e39: pop       L1
009e3c: pop       L0
009e3f: push      L1
009e42: pop       L0
009e45: clear     S1
009e48: move      S1, S6
009e4c: push      #0x00000001
009e52: clear     S6
009e55: push      #0x00000001
009e5b: pop       L1
009e5e: pop       L0
009e61: push      L1
009e64: pop       L0
009e67: clear     S1
009e6a: move      S1, str(b'\x06\x00\x80%\x12\x00\x00\x00\x00\x00\x00\x00d\x00<\x00\x01\x00')
009e81: push      #0x00000001
009e87: xsetpar   str(b'\x06\x00\x80%\x12\x00\x00\x00\x00\x00\x00\x00d\x00<\x00\x01\x00')
009e9d: push      #0x00000001
009ea3: pop       L1
009ea6: pop       L0
009ea9: push      L1
009eac: pop       L0
009eaf: clear     S1
009eb2: pary      S1
009eb5: jz        #0x0000000c
009ebb: push      #0x00000001
009ec1: jump      #0x00000006
009ec7: push      #0x00000000
009ecd: clear     S5
009ed0: move      S5, S1
009ed4: pop       L0
009ed7: clear     S1
009eda: move      S1, S5
009ede: push      #0x00000001
009ee4: slen      L0, S5
009ee8: push      L0
009eeb: pop       L1
009eee: pop       L0
009ef1: push      L1
009ef4: atsp      L0, #0x00000004
009efb: move      S0[#0x0002], B0
009f01: move      S0[#0x0003], B1
009f07: pop       L0
009f0a: clear     S1
009f0d: move      S1, S6
009f11: push      #0x00000001
009f17: clear     S1
009f1a: move      S1, S5
009f1e: push      #0x00000001
009f24: move      L0, #0x00000003
009f2b: push      L0
009f2e: clear     L0
009f31: move      I0, S0[#0x0002]
009f37: jpl       #0x00000005
009f3d: move      I1, #0xffff
009f42: push      L0
009f45: move      L0, #0x00000003
009f4c: push      L0
009f4f: pop       L1
009f52: pop       L0
009f55: subb      L0, L1
009f59: push      L0
009f5c: atsp      L2, #0x00000004
009f63: move      S1, S5
009f67: move      L0, #0x00000003
009f6e: move      L1, L2
009f72: move      S6, S1[L0 :L1]
009f78: slen      L0, S6
009f7c: push      L0
009f7f: pop       L1
009f82: pop       L0
009f85: pop       L0
009f88: pop       L0
009f8b: pop       L0
009f8e: push      L1
009f91: pop       L0
009f94: clear     S1
009f97: move      S1, str(b'\x12\t\x07\x06\x00\x00\x00\x00')
009fa4: push      #0x00000001
009faa: clear     S4
009fad: move      S4, S1
009fb1: pop       L0
009fb4: clear     S1
009fb7: move      S1, S6
009fbb: push      #0x00000001
009fc1: slen      L0, S6
009fc5: push      L0
009fc8: pop       L1
009fcb: pop       L0
009fce: push      L1
009fd1: atsp      L0, #0x00000004
009fd8: move      S0[#0x0000], B0
009fde: move      S0[#0x0001], B1
009fe4: pop       L0
009fe7: move      L0, #0x00000000
009fee: push      L0
009ff1: move      L0, #0x00000000
009ff8: push      L0
009ffb: atsp      L1, #0x00000004
00a002: clear     S1
00a005: move      S1, S4
00a009: clear     L0
00a00c: move      B0, S1[L1]
00a011: push      L0
00a014: pop       L0
00a017: pop       L1
00a01a: push      L0
00a01d: pop       L0
00a020: pop       L1
00a023: push      L0
00a026: move      S2[L1], B0
00a02b: pop       L0
00a02e: move      L0, #0x00000001
00a035: push      L0
00a038: move      L0, #0x00000009
00a03f: push      L0
00a042: pop       L0
00a045: pop       L1
00a048: push      L0
00a04b: move      S2[L1], B0
00a050: pop       L0
00a053: move      L0, #0x00000002
00a05a: push      L0
00a05d: move      L0, #0x00000002
00a064: push      L0
00a067: atsp      L1, #0x00000004
00a06e: clear     S1
00a071: move      S1, S4
00a075: clear     L0
00a078: move      B0, S1[L1]
00a07d: push      L0
00a080: pop       L0
00a083: pop       L1
00a086: push      L0
00a089: pop       L0
00a08c: pop       L1
00a08f: push      L0
00a092: move      S2[L1], B0
00a097: pop       L0
00a09a: move      L0, #0x00000003
00a0a1: push      L0
00a0a4: move      L0, #0x00000003
00a0ab: push      L0
00a0ae: atsp      L1, #0x00000004
00a0b5: clear     S1
00a0b8: move      S1, S4
00a0bc: clear     L0
00a0bf: move      B0, S1[L1]
00a0c4: push      L0
00a0c7: pop       L0
00a0ca: pop       L1
00a0cd: push      L0
00a0d0: pop       L0
00a0d3: pop       L1
00a0d6: push      L0
00a0d9: move      S2[L1], B0
00a0de: pop       L0
00a0e1: move      L0, #0x00000004
00a0e8: push      L0
00a0eb: move      L0, #0x00000000
00a0f2: push      L0
00a0f5: atsp      L1, #0x00000004
00a0fc: clear     S1
00a0ff: move      S1, S5
00a103: clear     L0
00a106: move      B0, S1[L1]
00a10b: push      L0
00a10e: pop       L0
00a111: pop       L1
00a114: push      L0
00a117: pop       L0
00a11a: pop       L1
00a11d: push      L0
00a120: move      S2[L1], B0
00a125: pop       L0
00a128: move      L0, #0x00000005
00a12f: push      L0
00a132: move      L0, #0x00000001
00a139: push      L0
00a13c: atsp      L1, #0x00000004
00a143: clear     S1
00a146: move      S1, S5
00a14a: clear     L0
00a14d: move      B0, S1[L1]
00a152: push      L0
00a155: pop       L0
00a158: pop       L1
00a15b: push      L0
00a15e: pop       L0
00a161: pop       L1
00a164: push      L0
00a167: move      S2[L1], B0
00a16c: pop       L0
00a16f: move      L0, #0x00000006
00a176: push      L0
00a179: move      L0, #0x00000002
00a180: push      L0
00a183: atsp      L1, #0x00000004
00a18a: clear     S1
00a18d: move      S1, S5
00a191: clear     L0
00a194: move      B0, S1[L1]
00a199: push      L0
00a19c: pop       L0
00a19f: pop       L1
00a1a2: push      L0
00a1a5: pop       L0
00a1a8: pop       L1
00a1ab: push      L0
00a1ae: move      S2[L1], B0
00a1b3: pop       L0
00a1b6: move      L0, #0x00000007
00a1bd: push      L0
00a1c0: move      L0, #0x00000000
00a1c7: push      L0
00a1ca: pop       L0
00a1cd: pop       L1
00a1d0: push      L0
00a1d3: move      S2[L1], B0
00a1d8: pop       L0
00a1db: clear     S1
00a1de: move      S1, S4
00a1e2: push      #0x00000001
00a1e8: clear     S1
00a1eb: move      S1, S2
00a1ef: push      #0x00000001
00a1f5: clear     S4
00a1f8: xsend     S4, S2
00a1fc: push      #0x00000001
00a202: pop       L1
00a205: pop       L0
00a208: pop       L0
00a20b: push      L1
00a20e: pop       L0
00a211: clear     S1
00a214: move      S1, str(b'JobResult\x00')
00a223: push      #0x00000001
00a229: tabset    str(b'JobResult\x00')
00a237: push      #0x00000001
00a23d: pop       L1
00a240: pop       L0
00a243: push      L1
00a246: pop       L0
00a249: clear     S1
00a24c: move      S1, str(b'SB\x00')
00a254: push      #0x00000001
00a25a: move      L0, #0x00000002
00a261: push      L0
00a264: atsp      L1, #0x00000004
00a26b: clear     S1
00a26e: move      S1, S4
00a272: clear     L0
00a275: move      B0, S1[L1]
00a27a: push      L0
00a27d: pop       L0
00a280: pop       L1
00a283: push      L0
00a286: atsp      L2, #0x00000004
00a28d: move      L0, L2
00a291: fix2hex   S1, B0
00a295: tabseek   str(b'SB\x00'), S1
00a29d: jz        #0x0000000c
00a2a3: push      #0x00000001
00a2a9: jump      #0x00000006
00a2af: push      #0x00000000
00a2b5: pop       L1
00a2b8: pop       L0
00a2bb: pop       L0
00a2be: push      L1
00a2c1: pop       L0
00a2c4: clear     S1
00a2c7: move      S1, S3
00a2cb: push      #0x00000001
00a2d1: clear     S1
00a2d4: move      S1, str(b'STATUS_TEXT\x00')
00a2e5: push      #0x00000001
00a2eb: tabget    S3, str(b'STATUS_TEXT\x00')
00a2fc: push      #0x00000001
00a302: pop       L1
00a305: pop       L0
00a308: pop       L0
00a30b: push      L1
00a30e: pop       L0
00a311: clear     S1
00a314: move      S1, S3
00a318: push      #0x00000001
00a31e: clear     S1
00a321: move      S1, str(b'BUSY\x00')
00a32b: push      #0x00000001
00a331: move      L0, #0x00000001
00a338: strcmp    S3, str(b'BUSY\x00')
00a342: jz        #0x00000007
00a348: move      L0, #0x00000000
00a34f: push      L0
00a352: pop       L1
00a355: pop       L0
00a358: pop       L0
00a35b: push      L1
00a35e: move      L0, #0x00000000
00a365: push      L0
00a368: pop       L1
00a36b: pop       L0
00a36e: comp      L0, L1
00a372: jz        #0x0000000c
00a378: push      #0x00000000
00a37e: jump      #0x00000006
00a384: push      #0x00000001
00a38a: pop       L0
00a38d: jz        #0x00000006
00a393: jump      #0xfffffe42
00a399: clear     S1
00a39c: move      S1, S3
00a3a0: push      #0x00000001
00a3a6: ergs      str(b'JOB_STATUS\x00'), S1
00a3b6: pop       L0
00a3b9: clear     S1
00a3bc: move      S1, S3
00a3c0: push      #0x00000001
00a3c6: clear     S1
00a3c9: move      S1, str(b'OKAY\x00')
00a3d3: push      #0x00000001
00a3d9: move      L0, #0x00000001
00a3e0: strcmp    S3, str(b'OKAY\x00')
00a3ea: jz        #0x00000007
00a3f0: move      L0, #0x00000000
00a3f7: push      L0
00a3fa: pop       L1
00a3fd: pop       L0
00a400: pop       L0
00a403: push      L1
00a406: pop       L0
00a409: jz        #0x00000004
00a40f: nop       
00a411: eoj       