03300d: clear     S1
033010: move      S1, str(b'\x06\x00\x80%\x12\x00\x00\x00\x00\x00\xd0\x07d\x002\x00')
033025: clear     S6
033028: move      S6, S1
03302c: clear     S1
03302f: move      S1, S6
033033: push      #0x00000001
033039: xsetpar   S6
03303c: push      #0x00000001
033042: pop       L1
033045: pop       L0
033048: push      L1
03304b: pop       L0
03304e: clear     S1
033051: move      S1, S5
033055: push      #0x00000001
03305b: time      S5
03305e: push      #0x00000001
033064: pop       L1
033067: pop       L0
03306a: push      L1
03306d: pop       L0
033070: move      L0, #0x00000002
033077: push      L0
03307a: atsp      L1, #0x00000004
033081: clear     S1
033084: move      S1, S5
033088: clear     L0
03308b: move      B0, S1[L1]
033090: jpl       #0x00000009
033096: move      I1, #0xffff
03309b: move      B1, #0xff
03309f: push      L0
0330a2: pop       L0
0330a5: pop       L1
0330a8: push      L0
0330ab: move      L0, #0x00000004
0330b2: push      L0
0330b5: atsp      L1, #0x00000008
0330bc: push      L1
0330bf: jpl       #0x00000011
0330c5: move      L0, #0x00000000
0330cc: subb      L0, L1
0330d0: pop       L1
0330d3: push      L0
0330d6: atsp      L1, #0x00000008
0330dd: push      L1
0330e0: jpl       #0x00000011
0330e6: move      L0, #0x00000000
0330ed: subb      L0, L1
0330f1: pop       L1
0330f4: push      L0
0330f7: pop       L1
0330fa: pop       L0
0330fd: mult      L0, L1
033101: push      L0
033104: atsp      L0, #0x00000008
03310b: atsp      L1, #0x0000000c
033112: xor       L0, L1
033116: jpl       #0x00000014
03311c: pop       L1
03311f: move      L0, #0x00000000
033126: subb      L0, L1
03312a: jump      #0x00000003
033130: pop       L0
033133: pop       L1
033136: pop       L1
033139: push      L0
03313c: atsp      L0, #0x00000004
033143: move      S0[#0x0000], B0
033149: pop       L0
03314c: clear     L0
03314f: move      B0, S0[#0x0000]
033155: push      L0
033158: move      L0, #0x0000002c
03315f: push      L0
033162: pop       L1
033165: pop       L0
033168: comp      L0, L1
03316c: ja        #0x0000000c
033172: push      #0x00000000
033178: jump      #0x00000006
03317e: push      #0x00000001
033184: pop       L0
033187: jz        #0x00000035
03318d: nop       
03318f: clear     L0
033192: move      B0, S0[#0x0000]
033198: push      L0
03319b: move      L0, #0x0000002d
0331a2: push      L0
0331a5: pop       L1
0331a8: pop       L0
0331ab: subb      L0, L1
0331af: push      L0
0331b2: atsp      L0, #0x00000004
0331b9: move      S0[#0x0000], B0
0331bf: pop       L0
0331c2: clear     L0
0331c5: move      B0, S0[#0x0000]
0331cb: push      L0
0331ce: atsp      L0, #0x00000004
0331d5: move      S0[#0x0001], B0
0331db: pop       L0
0331de: clear     L0
0331e1: move      B0, S0[#0x0001]
0331e7: push      L0
0331ea: move      L0, #0x0000002c
0331f1: push      L0
0331f4: pop       L1
0331f7: pop       L0
0331fa: comp      L0, L1
0331fe: ja        #0x0000000c
033204: push      #0x00000000
03320a: jump      #0x00000006
033210: push      #0x00000001
033216: pop       L0
033219: jz        #0x00000006
03321f: jump      #0xffffff27
033225: clear     S1
033228: move      S1, str(b'\x12\x08\x90BMW\x05')
033234: push      #0x00000001
03323a: clear     S4
03323d: move      S4, S1
033241: pop       L0
033244: move      L0, #0x00000006
03324b: push      L0
03324e: clear     L0
033251: move      B0, S0[#0x0001]
033257: push      L0
03325a: pop       L0
03325d: pop       L1
033260: push      L0
033263: move      S4[L1], B0
033268: pop       L0
03326b: clear     L0
03326e: move      B0, S0[#0x0001]
033274: push      L0
033277: atsp      L0, #0x00000004
03327e: ergi      str(b'Z_ZAHL\x00'), I0
03328a: pop       L0
03328d: clear     S1
033290: move      S1, S2
033294: push      #0x00000001
03329a: clear     S1
03329d: move      S1, S4
0332a1: push      #0x00000001
0332a7: clear     S2
0332aa: xsend     S2, S4
0332ae: push      #0x00000001
0332b4: pop       L1
0332b7: pop       L0
0332ba: pop       L0
0332bd: push      L1
0332c0: pop       L0
0332c3: clear     S1
0332c6: move      S1, str(b'JobResult\x00')
0332d5: push      #0x00000001
0332db: tabset    str(b'JobResult\x00')
0332e9: push      #0x00000001
0332ef: pop       L1
0332f2: pop       L0
0332f5: push      L1
0332f8: pop       L0
0332fb: clear     S1
0332fe: move      S1, str(b'SB\x00')
033306: push      #0x00000001
03330c: move      L0, #0x00000002
033313: push      L0
033316: atsp      L1, #0x00000004
03331d: clear     S1
033320: move      S1, S2
033324: clear     L0
033327: move      B0, S1[L1]
03332c: push      L0
03332f: pop       L0
033332: pop       L1
033335: push      L0
033338: atsp      L2, #0x00000004
03333f: move      L0, L2
033343: fix2hex   S1, B0
033347: tabseek   str(b'SB\x00'), S1
03334f: jz        #0x0000000c
033355: push      #0x00000001
03335b: jump      #0x00000006
033361: push      #0x00000000
033367: pop       L1
03336a: pop       L0
03336d: pop       L0
033370: push      L1
033373: pop       L0
033376: clear     S1
033379: move      S1, S3
03337d: push      #0x00000001
033383: clear     S1
033386: move      S1, str(b'STATUS_TEXT\x00')
033397: push      #0x00000001
03339d: tabget    S3, str(b'STATUS_TEXT\x00')
0333ae: push      #0x00000001
0333b4: pop       L1
0333b7: pop       L0
0333ba: pop       L0
0333bd: push      L1
0333c0: pop       L0
0333c3: clear     S1
0333c6: move      S1, S3
0333ca: push      #0x00000001
0333d0: clear     S1
0333d3: move      S1, str(b'BUSY\x00')
0333dd: push      #0x00000001
0333e3: move      L0, #0x00000001
0333ea: strcmp    S3, str(b'BUSY\x00')
0333f4: jz        #0x00000007
0333fa: move      L0, #0x00000000
033401: push      L0
033404: pop       L1
033407: pop       L0
03340a: pop       L0
03340d: push      L1
033410: move      L0, #0x00000000
033417: push      L0
03341a: pop       L1
03341d: pop       L0
033420: comp      L0, L1
033424: jz        #0x0000000c
03342a: push      #0x00000000
033430: jump      #0x00000006
033436: push      #0x00000001
03343c: pop       L0
03343f: jz        #0x00000006
033445: jump      #0xfffffe42
03344b: clear     S1
03344e: move      S1, S3
033452: push      #0x00000001
033458: ergs      str(b'JOB_STATUS\x00'), S1
033468: pop       L0
03346b: clear     S1
03346e: move      S1, S3
033472: push      #0x00000001
033478: clear     S1
03347b: move      S1, str(b'OKAY\x00')
033485: push      #0x00000001
03348b: move      L0, #0x00000001
033492: strcmp    S3, str(b'OKAY\x00')
03349c: jz        #0x00000007
0334a2: move      L0, #0x00000000
0334a9: push      L0
0334ac: pop       L1
0334af: pop       L0
0334b2: pop       L0
0334b5: push      L1
0334b8: pop       L0
0334bb: jz        #0x00000004
0334c1: nop       
0334c3: eoj       