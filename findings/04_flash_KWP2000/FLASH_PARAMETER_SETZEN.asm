; FLASH_PARAMETER_SETZEN @0x112b (128)
00112b: nop       
00112d: nop       
00112f: clear     S1
001132: move      S1, S2
001136: push      #0x00000001
00113c: clear     S2
00113f: push      #0x00000001
001145: pop       L1
001148: pop       L0
00114b: push      L1
00114e: pop       L0
001151: clear     S1
001154: move      S1, S2
001158: push      #0x00000001
00115e: shmget    S2, str(b'\x00')
001164: push      #0x00000001
00116a: pop       L1
00116d: pop       L0
001170: push      L1
001173: pop       L0
001176: move      L0, #0x000003ea
00117d: push      L0
001180: atsp      L1, #0x00000004
001187: clear     S1
00118a: move      S1, S2
00118e: clear     L0
001191: move      B0, S1[L1]
001196: push      L0
001199: pop       L0
00119c: pop       L1
00119f: push      L0
0011a2: atsp      L0, #0x00000004
0011a9: ergi      str(b'SG_ADRESSE\x00'), I0
0011b9: pop       L0
0011bc: move      L0, #0x000003ec
0011c3: push      L0
0011c6: atsp      L1, #0x00000004
0011cd: clear     S1
0011d0: move      S1, S2
0011d4: clear     L0
0011d7: move      B0, S1[L1]
0011dc: push      L0
0011df: pop       L0
0011e2: pop       L1
0011e5: push      L0
0011e8: atsp      L0, #0x00000004
0011ef: ergi      str(b'SG_MAXANZAHL_AIF\x00'), I0
001205: pop       L0
001208: move      L0, #0x000003eb
00120f: push      L0
001212: atsp      L1, #0x00000004
001219: clear     S1
00121c: move      S1, S2
001220: clear     L0
001223: move      B0, S1[L1]
001228: push      L0
00122b: pop       L0
00122e: pop       L1
001231: push      L0
001234: atsp      L0, #0x00000004
00123b: ergi      str(b'SG_GROESSE_AIF\x00'), I0
00124f: pop       L0
001252: move      L0, #0x000003ed
001259: push      L0
00125c: atsp      L1, #0x00000004
001263: clear     S1
001266: move      S1, S2
00126a: clear     L0
00126d: move      B0, S1[L1]
001272: push      L0
001275: pop       L0
001278: pop       L1
00127b: push      L0
00127e: atsp      L0, #0x00000004
001285: ergi      str(b'SG_ENDEKENNUNG_AIF\x00'), I0
00129d: pop       L0
0012a0: clear     S1
0012a3: move      S1, str(b'Authentisierung\x00')
0012b8: push      #0x00000001
0012be: tabset    str(b'Authentisierung\x00')
0012d2: push      #0x00000001
0012d8: pop       L1
0012db: pop       L0
0012de: push      L1
0012e1: pop       L0
0012e4: clear     S1
0012e7: move      S1, str(b'AUTH_NR\x00')
0012f4: push      #0x00000001
0012fa: move      L0, #0x000003ee
001301: push      L0
001304: atsp      L1, #0x00000004
00130b: clear     S1
00130e: move      S1, S2
001312: clear     L0
001315: move      B0, S1[L1]
00131a: push      L0
00131d: pop       L0
001320: pop       L1
001323: push      L0
001326: atsp      L2, #0x00000004
00132d: move      L0, L2
001331: fix2hex   S1, B0
001335: tabseek   str(b'AUTH_NR\x00'), S1
001342: jz        #0x0000000c
001348: push      #0x00000001
00134e: jump      #0x00000006
001354: push      #0x00000000
00135a: pop       L1
00135d: pop       L0
001360: pop       L0
001363: push      L1
001366: push      #0x00000000
00136c: pop       L1
00136f: pop       L0
001372: comp      L0, L1
001376: jz        #0x0000000c
00137c: push      #0x00000000
001382: jump      #0x00000006
001388: push      #0x00000001
00138e: pop       L0
001391: jz        #0x0000003e
001397: nop       
001399: clear     S1
00139c: move      S1, str(b'ERROR_SG_AUTHENTISIERUNG\x00')
0013ba: push      #0x00000001
0013c0: ergs      str(b'JOB_STATUS\x00'), S1
0013d0: pop       L0
0013d3: eoj       