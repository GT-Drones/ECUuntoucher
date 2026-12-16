; ex_ms45/MSS54DS0.prg  SPEICHER_SCHREIBEN  @0x2f00c
02f00c: clear     S1
02f00f: move      S1, str(b'\x12\t\x06\x00\x00\x00\x00\x00')
02f01c: push      #0x00000001
02f022: clear     S6
02f025: move      S6, S1
02f029: pop       L0
02f02c: clear     L0
02f02f: parw      I0, #0x0001
02f034: push      L0
02f037: atsp      L0, #0x00000004
02f03e: move      S0[#0x0000], B0
02f044: move      S0[#0x0001], B1
02f04a: move      S0[#0x0002], B2
02f050: move      S0[#0x0003], B3
02f056: pop       L0
02f059: move      L0, #0x00000003
02f060: push      L0
02f063: move      L0, S0[#0x0000]
02f069: push      L0
02f06c: pop       L0
02f06f: pop       L1
02f072: push      L0
02f075: move      S6[L1], B0
02f07a: pop       L0
02f07d: parl      L0, #0x00000002
02f084: push      L0
02f087: atsp      L0, #0x00000004
02f08e: move      S0[#0x0000], B0
02f094: move      S0[#0x0001], B1
02f09a: move      S0[#0x0002], B2
02f0a0: move      S0[#0x0003], B3
02f0a6: pop       L0
02f0a9: move      L0, #0x00000004
02f0b0: push      L0
02f0b3: move      L0, S0[#0x0000]
02f0b9: push      L0
02f0bc: move      L0, #0x00000010
02f0c3: push      L0
02f0c6: pop       L1
02f0c9: pop       L0
02f0cc: lsr       L0, L1
02f0d0: push      L0
02f0d3: pop       L0
02f0d6: pop       L1
02f0d9: push      L0
02f0dc: move      S6[L1], B0
02f0e1: pop       L0
02f0e4: move      L0, #0x00000005
02f0eb: push      L0
02f0ee: move      L0, S0[#0x0000]
02f0f4: push      L0
02f0f7: move      L0, #0x00000008
02f0fe: push      L0
02f101: pop       L1
02f104: pop       L0
02f107: lsr       L0, L1
02f10b: push      L0
02f10e: pop       L0
02f111: pop       L1
02f114: push      L0
02f117: move      S6[L1], B0
02f11c: pop       L0
02f11f: move      L0, #0x00000006
02f126: push      L0
02f129: move      L0, S0[#0x0000]
02f12f: push      L0
02f132: pop       L0
02f135: pop       L1
02f138: push      L0
02f13b: move      S6[L1], B0
02f140: pop       L0
02f143: clear     L0
02f146: parw      I0, #0x0003
02f14b: push      L0
02f14e: atsp      L0, #0x00000004
02f155: move      S0[#0x0000], B0
02f15b: move      S0[#0x0001], B1
02f161: move      S0[#0x0002], B2
02f167: move      S0[#0x0003], B3
02f16d: pop       L0
02f170: move      L0, #0x00000007
02f177: push      L0
02f17a: move      L0, S0[#0x0000]
02f180: push      L0
02f183: pop       L0
02f186: pop       L1
02f189: push      L0
02f18c: move      S6[L1], B0
02f191: pop       L0
02f194: clear     S1
02f197: move      S1, S2
02f19b: push      #0x00000001
02f1a1: clear     S1
02f1a4: move      S1, S6
02f1a8: push      #0x00000001
02f1ae: clear     S2
02f1b1: xsend     S2, S6
02f1b5: push      #0x00000001
02f1bb: pop       L1
02f1be: pop       L0
02f1c1: pop       L0
02f1c4: push      L1
02f1c7: pop       L0
02f1ca: clear     S1
02f1cd: move      S1, str(b'JobResult\x00')
02f1dc: push      #0x00000001
02f1e2: tabset    str(b'JobResult\x00')
02f1f0: push      #0x00000001
02f1f6: pop       L1
02f1f9: pop       L0
02f1fc: push      L1
02f1ff: pop       L0
02f202: clear     S1
02f205: move      S1, str(b'SB\x00')
02f20d: push      #0x00000001
02f213: move      L0, #0x00000002
02f21a: push      L0
02f21d: atsp      L1, #0x00000004
02f224: clear     S1
02f227: move      S1, S2
02f22b: clear     L0
02f22e: move      B0, S1[L1]
02f233: push      L0
02f236: pop       L0
02f239: pop       L1
02f23c: push      L0
02f23f: atsp      L2, #0x00000004
02f246: move      L0, L2
02f24a: fix2hex   S1, B0
02f24e: tabseek   str(b'SB\x00'), S1
02f256: jz        #0x0000000c
02f25c: push      #0x00000001
02f262: jump      #0x00000006
02f268: push      #0x00000000
02f26e: pop       L1
02f271: pop       L0
02f274: pop       L0
02f277: push      L1
02f27a: pop       L0
02f27d: clear     S1
02f280: move      S1, S3
02f284: push      #0x00000001
02f28a: clear     S1
02f28d: move      S1, str(b'STATUS_TEXT\x00')
02f29e: push      #0x00000001
02f2a4: tabget    S3, str(b'STATUS_TEXT\x00')
02f2b5: push      #0x00000001
02f2bb: pop       L1
02f2be: pop       L0
02f2c1: pop       L0
02f2c4: push      L1
02f2c7: pop       L0
02f2ca: clear     S1
02f2cd: move      S1, S3
02f2d1: push      #0x00000001
02f2d7: clear     S1
02f2da: move      S1, str(b'BUSY\x00')
02f2e4: push      #0x00000001
02f2ea: move      L0, #0x00000001
02f2f1: strcmp    S3, str(b'BUSY\x00')
02f2fb: jz        #0x00000007
02f301: move      L0, #0x00000000
02f308: push      L0
02f30b: pop       L1
02f30e: pop       L0
02f311: pop       L0
02f314: push      L1
02f317: move      L0, #0x00000000
02f31e: push      L0
02f321: pop       L1
02f324: pop       L0
02f327: comp      L0, L1
02f32b: jz        #0x0000000c
02f331: push      #0x00000000
02f337: jump      #0x00000006
02f33d: push      #0x00000001
02f343: pop       L0
02f346: jz        #0x00000006
02f34c: jump      #0xfffffe42
02f352: clear     S1
02f355: move      S1, S3
02f359: push      #0x00000001
02f35f: ergs      str(b'JOB_STATUS\x00'), S1
02f36f: pop       L0
02f372: clear     S1
02f375: move      S1, S3
02f379: push      #0x00000001
02f37f: clear     S1
02f382: move      S1, str(b'OKAY\x00')
02f38c: push      #0x00000001
02f392: move      L0, #0x00000001
02f399: strcmp    S3, str(b'OKAY\x00')
02f3a3: jz        #0x00000007
02f3a9: move      L0, #0x00000000
02f3b0: push      L0
02f3b3: pop       L1
02f3b6: pop       L0
02f3b9: pop       L0
02f3bc: push      L1
02f3bf: move      L0, #0x00000000
02f3c6: push      L0
02f3c9: pop       L1
02f3cc: pop       L0
02f3cf: comp      L0, L1
02f3d3: jnz       #0x0000000c
02f3d9: push      #0x00000000
02f3df: jump      #0x00000006
02f3e5: push      #0x00000001
02f3eb: pop       L0
02f3ee: jz        #0x00000004
02f3f4: nop       
02f3f6: eoj       
