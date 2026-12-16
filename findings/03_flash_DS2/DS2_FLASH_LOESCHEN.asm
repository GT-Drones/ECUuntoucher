; FLASH053.PRG FLASH_LOESCHEN @0x999e (204)
00999e: parl      L0, #0x00000001
0099a5: push      L0
0099a8: atsp      L0, #0x00000004
0099af: move      S0[#0x0000], B0
0099b5: move      S0[#0x0001], B1
0099bb: move      S0[#0x0002], B2
0099c1: move      S0[#0x0003], B3
0099c7: pop       L0
0099ca: clear     L0
0099cd: parw      I0, #0x0002
0099d2: push      L0
0099d5: atsp      L0, #0x00000004
0099dc: move      S0[#0x0004], B0
0099e2: move      S0[#0x0005], B1
0099e8: pop       L0
0099eb: clear     S1
0099ee: move      S1, str(b'\x12\t\x06\x00\x00\x00\x00\x02')
0099fb: push      #0x00000001
009a01: clear     S2
009a04: move      S2, S1
009a08: pop       L0
009a0b: move      L0, #0x00000004
009a12: push      L0
009a15: move      L0, S0[#0x0000]
009a1b: push      L0
009a1e: move      L0, #0x00ff0000
009a25: push      L0
009a28: pop       L1
009a2b: pop       L0
009a2e: and       L0, L1
009a32: push      L0
009a35: move      L0, #0x00000010
009a3c: push      L0
009a3f: pop       L1
009a42: pop       L0
009a45: lsr       L0, L1
009a49: push      L0
009a4c: pop       L0
009a4f: pop       L1
009a52: push      L0
009a55: move      S2[L1], B0
009a5a: pop       L0
009a5d: move      L0, #0x00000005
009a64: push      L0
009a67: move      L0, S0[#0x0000]
009a6d: push      L0
009a70: move      L0, #0x0000ff00
009a77: push      L0
009a7a: pop       L1
009a7d: pop       L0
009a80: and       L0, L1
009a84: push      L0
009a87: move      L0, #0x00000008
009a8e: push      L0
009a91: pop       L1
009a94: pop       L0
009a97: lsr       L0, L1
009a9b: push      L0
009a9e: pop       L0
009aa1: pop       L1
009aa4: push      L0
009aa7: move      S2[L1], B0
009aac: pop       L0
009aaf: move      L0, #0x00000006
009ab6: push      L0
009ab9: move      L0, S0[#0x0000]
009abf: push      L0
009ac2: move      L0, #0x000000ff
009ac9: push      L0
009acc: pop       L1
009acf: pop       L0
009ad2: and       L0, L1
009ad6: push      L0
009ad9: pop       L0
009adc: pop       L1
009adf: push      L0
009ae2: move      S2[L1], B0
009ae7: pop       L0
009aea: move      L0, #0x00000007
009af1: push      L0
009af4: clear     L0
009af7: move      I0, S0[#0x0004]
009afd: jpl       #0x00000005
009b03: move      I1, #0xffff
009b08: push      L0
009b0b: pop       L0
009b0e: pop       L1
009b11: push      L0
009b14: move      S2[L1], B0
009b19: pop       L0
009b1c: clear     S1
009b1f: move      S1, S5
009b23: push      #0x00000001
009b29: clear     S1
009b2c: move      S1, S2
009b30: push      #0x00000001
009b36: clear     S5
009b39: xsend     S5, S2
009b3d: push      #0x00000001
009b43: pop       L1
009b46: pop       L0
009b49: pop       L0
009b4c: push      L1
009b4f: pop       L0
009b52: clear     S1
009b55: move      S1, str(b'JobResult\x00')
009b64: push      #0x00000001
009b6a: tabset    str(b'JobResult\x00')
009b78: push      #0x00000001
009b7e: pop       L1
009b81: pop       L0
009b84: push      L1
009b87: pop       L0
009b8a: clear     S1
009b8d: move      S1, str(b'SB\x00')
009b95: push      #0x00000001
009b9b: move      L0, #0x00000002
009ba2: push      L0
009ba5: atsp      L1, #0x00000004
009bac: clear     S1
009baf: move      S1, S5
009bb3: clear     L0
009bb6: move      B0, S1[L1]
009bbb: push      L0
009bbe: pop       L0
009bc1: pop       L1
009bc4: push      L0
009bc7: atsp      L2, #0x00000004
009bce: move      L0, L2
009bd2: fix2hex   S1, B0
009bd6: tabseek   str(b'SB\x00'), S1
009bde: jz        #0x0000000c
009be4: push      #0x00000001
009bea: jump      #0x00000006
009bf0: push      #0x00000000
009bf6: pop       L1
009bf9: pop       L0
009bfc: pop       L0
009bff: push      L1
009c02: pop       L0
009c05: clear     S1
009c08: move      S1, S3
009c0c: push      #0x00000001
009c12: clear     S1
009c15: move      S1, str(b'STATUS_TEXT\x00')
009c26: push      #0x00000001
009c2c: tabget    S3, str(b'STATUS_TEXT\x00')
009c3d: push      #0x00000001
009c43: pop       L1
009c46: pop       L0
009c49: pop       L0
009c4c: push      L1
009c4f: pop       L0
009c52: clear     S1
009c55: move      S1, S3
009c59: push      #0x00000001
009c5f: clear     S1
009c62: move      S1, str(b'BUSY\x00')
009c6c: push      #0x00000001
009c72: move      L0, #0x00000001
009c79: strcmp    S3, str(b'BUSY\x00')
009c83: jz        #0x00000007
009c89: move      L0, #0x00000000
009c90: push      L0
009c93: pop       L1
009c96: pop       L0
009c99: pop       L0
009c9c: push      L1
009c9f: move      L0, #0x00000000
009ca6: push      L0
009ca9: pop       L1
009cac: pop       L0
009caf: comp      L0, L1
009cb3: jz        #0x0000000c
009cb9: push      #0x00000000
009cbf: jump      #0x00000006
009cc5: push      #0x00000001
009ccb: pop       L0
009cce: jz        #0x00000006
009cd4: jump      #0xfffffe42
009cda: clear     S1
009cdd: move      S1, S3
009ce1: push      #0x00000001
009ce7: ergs      str(b'JOB_STATUS\x00'), S1
009cf7: pop       L0
009cfa: clear     S1
009cfd: move      S1, S3
009d01: push      #0x00000001
009d07: clear     S1
009d0a: move      S1, str(b'OKAY\x00')
009d14: push      #0x00000001
009d1a: move      L0, #0x00000001
009d21: strcmp    S3, str(b'OKAY\x00')
009d2b: jz        #0x00000007
009d31: move      L0, #0x00000000
009d38: push      L0
009d3b: pop       L1
009d3e: pop       L0
009d41: pop       L0
009d44: push      L1
009d47: pop       L0
009d4a: jz        #0x00000004
009d50: nop       
009d52: eoj       