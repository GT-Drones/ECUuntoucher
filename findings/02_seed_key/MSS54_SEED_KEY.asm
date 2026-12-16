032368: clear     S1
03236b: move      S1, str(b'\x06\x00\x80%\x12\x00\x00\x00\x00\x00\xd0\x07d\x002\x00')
032380: clear     S6
032383: move      S6, S1
032387: clear     S1
03238a: move      S1, S6
03238e: push      #0x00000001
032394: xsetpar   S6
032397: push      #0x00000001
03239d: pop       L1
0323a0: pop       L0
0323a3: push      L1
0323a6: pop       L0
0323a9: clear     S1
0323ac: move      S1, S5
0323b0: push      #0x00000001
0323b6: time      S5
0323b9: push      #0x00000001
0323bf: pop       L1
0323c2: pop       L0
0323c5: push      L1
0323c8: pop       L0
0323cb: move      L0, #0x00000002
0323d2: push      L0
0323d5: atsp      L1, #0x00000004
0323dc: clear     S1
0323df: move      S1, S5
0323e3: clear     L0
0323e6: move      B0, S1[L1]
0323eb: jpl       #0x00000009
0323f1: move      I1, #0xffff
0323f6: move      B1, #0xff
0323fa: push      L0
0323fd: pop       L0
032400: pop       L1
032403: push      L0
032406: move      L0, #0x00000004
03240d: push      L0
032410: atsp      L1, #0x00000008
032417: push      L1
03241a: jpl       #0x00000011
032420: move      L0, #0x00000000
032427: subb      L0, L1
03242b: pop       L1
03242e: push      L0
032431: atsp      L1, #0x00000008
032438: push      L1
03243b: jpl       #0x00000011
032441: move      L0, #0x00000000
032448: subb      L0, L1
03244c: pop       L1
03244f: push      L0
032452: pop       L1
032455: pop       L0
032458: mult      L0, L1
03245c: push      L0
03245f: atsp      L0, #0x00000008
032466: atsp      L1, #0x0000000c
03246d: xor       L0, L1
032471: jpl       #0x00000014
032477: pop       L1
03247a: move      L0, #0x00000000
032481: subb      L0, L1
032485: jump      #0x00000003
03248b: pop       L0
03248e: pop       L1
032491: pop       L1
032494: push      L0
032497: atsp      L0, #0x00000004
03249e: move      S0[#0x0000], B0
0324a4: pop       L0
0324a7: clear     L0
0324aa: move      B0, S0[#0x0000]
0324b0: push      L0
0324b3: move      L0, #0x0000002c
0324ba: push      L0
0324bd: pop       L1
0324c0: pop       L0
0324c3: comp      L0, L1
0324c7: ja        #0x0000000c
0324cd: push      #0x00000000
0324d3: jump      #0x00000006
0324d9: push      #0x00000001
0324df: pop       L0
0324e2: jz        #0x00000035
0324e8: nop       
0324ea: clear     L0
0324ed: move      B0, S0[#0x0000]
0324f3: push      L0
0324f6: move      L0, #0x0000002d
0324fd: push      L0
032500: pop       L1
032503: pop       L0
032506: subb      L0, L1
03250a: push      L0
03250d: atsp      L0, #0x00000004
032514: move      S0[#0x0000], B0
03251a: pop       L0
03251d: clear     L0
032520: move      B0, S0[#0x0000]
032526: push      L0
032529: atsp      L0, #0x00000004
032530: move      S0[#0x0001], B0
032536: pop       L0
032539: clear     L0
03253c: move      B0, S0[#0x0001]
032542: push      L0
032545: move      L0, #0x0000002c
03254c: push      L0
03254f: pop       L1
032552: pop       L0
032555: comp      L0, L1
032559: ja        #0x0000000c
03255f: push      #0x00000000
032565: jump      #0x00000006
03256b: push      #0x00000001
032571: pop       L0
032574: jz        #0x00000006
03257a: jump      #0xffffff27
032580: clear     S1
032583: move      S1, str(b'\x12\x08\x90BMW\x05')
03258f: push      #0x00000001
032595: clear     S4
032598: move      S4, S1
03259c: pop       L0
03259f: move      L0, #0x00000006
0325a6: push      L0
0325a9: clear     L0
0325ac: move      B0, S0[#0x0001]
0325b2: push      L0
0325b5: pop       L0
0325b8: pop       L1
0325bb: push      L0
0325be: move      S4[L1], B0
0325c3: pop       L0
0325c6: clear     L0
0325c9: move      B0, S0[#0x0001]
0325cf: push      L0
0325d2: atsp      L0, #0x00000004
0325d9: ergi      str(b'Z_ZAHL\x00'), I0
0325e5: pop       L0
0325e8: clear     S1
0325eb: move      S1, S2
0325ef: push      #0x00000001
0325f5: clear     S1
0325f8: move      S1, S4
0325fc: push      #0x00000001
032602: clear     S2
032605: xsend     S2, S4
032609: push      #0x00000001
03260f: pop       L1
032612: pop       L0
032615: pop       L0
032618: push      L1
03261b: pop       L0
03261e: clear     S1
032621: move      S1, str(b'JobResult\x00')
032630: push      #0x00000001
032636: tabset    str(b'JobResult\x00')
032644: push      #0x00000001
03264a: pop       L1
03264d: pop       L0
032650: push      L1
032653: pop       L0
032656: clear     S1
032659: move      S1, str(b'SB\x00')
032661: push      #0x00000001
032667: move      L0, #0x00000002
03266e: push      L0
032671: atsp      L1, #0x00000004
032678: clear     S1
03267b: move      S1, S2
03267f: clear     L0
032682: move      B0, S1[L1]
032687: push      L0
03268a: pop       L0
03268d: pop       L1
032690: push      L0
032693: atsp      L2, #0x00000004
03269a: move      L0, L2
03269e: fix2hex   S1, B0
0326a2: tabseek   str(b'SB\x00'), S1
0326aa: jz        #0x0000000c
0326b0: push      #0x00000001
0326b6: jump      #0x00000006
0326bc: push      #0x00000000
0326c2: pop       L1
0326c5: pop       L0
0326c8: pop       L0
0326cb: push      L1
0326ce: pop       L0
0326d1: clear     S1
0326d4: move      S1, S3
0326d8: push      #0x00000001
0326de: clear     S1
0326e1: move      S1, str(b'STATUS_TEXT\x00')
0326f2: push      #0x00000001
0326f8: tabget    S3, str(b'STATUS_TEXT\x00')
032709: push      #0x00000001
03270f: pop       L1
032712: pop       L0
032715: pop       L0
032718: push      L1
03271b: pop       L0
03271e: clear     S1
032721: move      S1, S3
032725: push      #0x00000001
03272b: clear     S1
03272e: move      S1, str(b'BUSY\x00')
032738: push      #0x00000001
03273e: move      L0, #0x00000001
032745: strcmp    S3, str(b'BUSY\x00')
03274f: jz        #0x00000007
032755: move      L0, #0x00000000
03275c: push      L0
03275f: pop       L1
032762: pop       L0
032765: pop       L0
032768: push      L1
03276b: move      L0, #0x00000000
032772: push      L0
032775: pop       L1
032778: pop       L0
03277b: comp      L0, L1
03277f: jz        #0x0000000c
032785: push      #0x00000000
03278b: jump      #0x00000006
032791: push      #0x00000001
032797: pop       L0
03279a: jz        #0x00000006
0327a0: jump      #0xfffffe42
0327a6: clear     S1
0327a9: move      S1, S3
0327ad: push      #0x00000001
0327b3: ergs      str(b'JOB_STATUS\x00'), S1
0327c3: pop       L0
0327c6: clear     S1
0327c9: move      S1, S3
0327cd: push      #0x00000001
0327d3: clear     S1
0327d6: move      S1, str(b'OKAY\x00')
0327e0: push      #0x00000001
0327e6: move      L0, #0x00000001
0327ed: strcmp    S3, str(b'OKAY\x00')
0327f7: jz        #0x00000007
0327fd: move      L0, #0x00000000
032804: push      L0
032807: pop       L1
03280a: pop       L0
03280d: pop       L0
032810: push      L1
032813: pop       L0
032816: jz        #0x00000004
03281c: nop       
03281e: eoj       