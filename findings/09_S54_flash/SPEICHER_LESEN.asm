; ex_ms45/MSS54DS0.prg  SPEICHER_LESEN  @0x2ee22
02ee22: clear     S1
02ee25: move      S1, S2
02ee29: push      #0x00000001
02ee2f: clear     S1
02ee32: move      S1, str(b'\x12\x04\x9e')
02ee3a: push      #0x00000001
02ee40: clear     S2
02ee43: xsend     S2, str(b'\x12\x04\x9e')
02ee4b: push      #0x00000001
02ee51: pop       L1
02ee54: pop       L0
02ee57: pop       L0
02ee5a: push      L1
02ee5d: pop       L0
02ee60: clear     S1
02ee63: move      S1, str(b'JobResult\x00')
02ee72: push      #0x00000001
02ee78: tabset    str(b'JobResult\x00')
02ee86: push      #0x00000001
02ee8c: pop       L1
02ee8f: pop       L0
02ee92: push      L1
02ee95: pop       L0
02ee98: clear     S1
02ee9b: move      S1, str(b'SB\x00')
02eea3: push      #0x00000001
02eea9: move      L0, #0x00000002
02eeb0: push      L0
02eeb3: atsp      L1, #0x00000004
02eeba: clear     S1
02eebd: move      S1, S2
02eec1: clear     L0
02eec4: move      B0, S1[L1]
02eec9: push      L0
02eecc: pop       L0
02eecf: pop       L1
02eed2: push      L0
02eed5: atsp      L2, #0x00000004
02eedc: move      L0, L2
02eee0: fix2hex   S1, B0
02eee4: tabseek   str(b'SB\x00'), S1
02eeec: jz        #0x0000000c
02eef2: push      #0x00000001
02eef8: jump      #0x00000006
02eefe: push      #0x00000000
02ef04: pop       L1
02ef07: pop       L0
02ef0a: pop       L0
02ef0d: push      L1
02ef10: pop       L0
02ef13: clear     S1
02ef16: move      S1, S3
02ef1a: push      #0x00000001
02ef20: clear     S1
02ef23: move      S1, str(b'STATUS_TEXT\x00')
02ef34: push      #0x00000001
02ef3a: tabget    S3, str(b'STATUS_TEXT\x00')
02ef4b: push      #0x00000001
02ef51: pop       L1
02ef54: pop       L0
02ef57: pop       L0
02ef5a: push      L1
02ef5d: pop       L0
02ef60: clear     S1
02ef63: move      S1, S3
02ef67: push      #0x00000001
02ef6d: clear     S1
02ef70: move      S1, str(b'BUSY\x00')
02ef7a: push      #0x00000001
02ef80: move      L0, #0x00000001
02ef87: strcmp    S3, str(b'BUSY\x00')
02ef91: jz        #0x00000007
02ef97: move      L0, #0x00000000
02ef9e: push      L0
02efa1: pop       L1
02efa4: pop       L0
02efa7: pop       L0
02efaa: push      L1
02efad: move      L0, #0x00000000
02efb4: push      L0
02efb7: pop       L1
02efba: pop       L0
02efbd: comp      L0, L1
02efc1: jz        #0x0000000c
02efc7: push      #0x00000000
02efcd: jump      #0x00000006
02efd3: push      #0x00000001
02efd9: pop       L0
02efdc: jz        #0x00000006
02efe2: jump      #0xfffffe3a
02efe8: clear     S1
02efeb: move      S1, S3
02efef: push      #0x00000001
02eff5: ergs      str(b'JOB_STATUS\x00'), S1
02f005: pop       L0
02f008: eoj       
