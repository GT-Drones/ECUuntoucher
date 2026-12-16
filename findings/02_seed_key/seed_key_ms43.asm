081de4: clear     S1
081de7: move      S1, str(b'\x12\x04m')
081def: clear     S2
081df2: move      S2, S1
081df6: move      L0, #0x00000002
081dfd: push      L0
081e00: move      L0, #0x00000002
081e07: wait      I0
081e0a: push      #0x00000001
081e10: pop       L1
081e13: pop       L0
081e16: push      L1
081e19: pop       L0
081e1c: clear     S1
081e1f: move      S1, S3
081e23: push      #0x00000001
081e29: clear     S1
081e2c: move      S1, S2
081e30: push      #0x00000001
081e36: clear     S3
081e39: xsend     S3, S2
081e3d: push      #0x00000001
081e43: pop       L1
081e46: pop       L0
081e49: pop       L0
081e4c: push      L1
081e4f: pop       L0
081e52: clear     S1
081e55: move      S1, str(b'JobResult\x00')
081e64: push      #0x00000001
081e6a: tabset    str(b'JobResult\x00')
081e78: push      #0x00000001
081e7e: pop       L1
081e81: pop       L0
081e84: push      L1
081e87: pop       L0
081e8a: clear     S1
081e8d: move      S1, str(b'SB\x00')
081e95: push      #0x00000001
081e9b: move      L0, #0x00000002
081ea2: push      L0
081ea5: atsp      L1, #0x00000004
081eac: clear     S1
081eaf: move      S1, S3
081eb3: clear     L0
081eb6: move      B0, S1[L1]
081ebb: push      L0
081ebe: pop       L0
081ec1: pop       L1
081ec4: push      L0
081ec7: atsp      L2, #0x00000004
081ece: move      L0, L2
081ed2: fix2hex   S1, B0
081ed6: tabseek   str(b'SB\x00'), S1
081ede: jz        #0x0000000c
081ee4: push      #0x00000001
081eea: jump      #0x00000006
081ef0: push      #0x00000000
081ef6: pop       L1
081ef9: pop       L0
081efc: pop       L0
081eff: push      L1
081f02: pop       L0
081f05: clear     S1
081f08: move      S1, S4
081f0c: push      #0x00000001
081f12: clear     S1
081f15: move      S1, str(b'STATUS_TEXT\x00')
081f26: push      #0x00000001
081f2c: tabget    S4, str(b'STATUS_TEXT\x00')
081f3d: push      #0x00000001
081f43: pop       L1
081f46: pop       L0
081f49: pop       L0
081f4c: push      L1
081f4f: pop       L0
081f52: clear     S1
081f55: move      S1, S4
081f59: push      #0x00000001
081f5f: ergs      str(b'JOB_STATUS\x00'), S1
081f6f: pop       L0
081f72: clear     S1
081f75: move      S1, S4
081f79: push      #0x00000001
081f7f: clear     S1
081f82: move      S1, str(b'BUSY\x00')
081f8c: push      #0x00000001
081f92: move      L0, #0x00000001
081f99: strcmp    S4, str(b'BUSY\x00')
081fa3: jz        #0x00000007
081fa9: move      L0, #0x00000000
081fb0: push      L0
081fb3: pop       L1
081fb6: pop       L0
081fb9: pop       L0
081fbc: push      L1
081fbf: move      L0, #0x00000000
081fc6: push      L0
081fc9: pop       L1
081fcc: pop       L0
081fcf: comp      L0, L1
081fd3: jz        #0x0000000c
081fd9: push      #0x00000000
081fdf: jump      #0x00000006
081fe5: push      #0x00000001
081feb: pop       L0
081fee: jz        #0x00000006
081ff4: jump      #0xfffffdfc
081ffa: move      L0, #0x00000002
082001: push      L0
082004: atsp      L1, #0x00000004
08200b: clear     S1
08200e: move      S1, S3
082012: clear     L0
082015: move      B0, S1[L1]
08201a: push      L0
08201d: pop       L0
082020: pop       L1
082023: push      L0
082026: move      L0, #0x000000a2
08202d: push      L0
082030: pop       L1
082033: pop       L0
082036: comp      L0, L1
08203a: jz        #0x0000000c
082040: push      #0x00000000
082046: jump      #0x00000006
08204c: push      #0x00000001
082052: pop       L0
082055: jz        #0x000000cd
08205b: nop       
08205d: move      L0, #0x000000ff
082064: push      L0
082067: atsp      L0, #0x00000004
08206e: ergi      str(b'STATUS_SYNC_MODE_STATUS\x00'), I0
08208b: pop       L0
08208e: clear     S1
082091: move      S1, str(b'Keine Startwert-Initialisierung im aktuellen Fahrzyklus durchgefuehrt\x00')
0820dc: push      #0x00000001
0820e2: ergs      str(b'STATUS_SYNC_MODE_TEXT\x00'), S1
0820fd: pop       L0
082100: clear     S1
082103: move      S1, str(b'OKAY\x00')
08210d: push      #0x00000001
082113: ergs      str(b'JOB_STATUS\x00'), S1
082123: pop       L0
082126: eoj       