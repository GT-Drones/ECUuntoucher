03216b: clear     S1
03216e: move      S1, str(b'\x12\x04\xff')
032176: push      #0x00000001
03217c: clear     S4
03217f: move      S4, S1
032183: pop       L0
032186: clear     S1
032189: move      S1, S2
03218d: push      #0x00000001
032193: clear     S1
032196: move      S1, S4
03219a: push      #0x00000001
0321a0: clear     S2
0321a3: xsend     S2, S4
0321a7: push      #0x00000001
0321ad: pop       L1
0321b0: pop       L0
0321b3: pop       L0
0321b6: push      L1
0321b9: pop       L0
0321bc: clear     S1
0321bf: move      S1, str(b'JobResult\x00')
0321ce: push      #0x00000001
0321d4: tabset    str(b'JobResult\x00')
0321e2: push      #0x00000001
0321e8: pop       L1
0321eb: pop       L0
0321ee: push      L1
0321f1: pop       L0
0321f4: clear     S1
0321f7: move      S1, str(b'SB\x00')
0321ff: push      #0x00000001
032205: move      L0, #0x00000002
03220c: push      L0
03220f: atsp      L1, #0x00000004
032216: clear     S1
032219: move      S1, S2
03221d: clear     L0
032220: move      B0, S1[L1]
032225: push      L0
032228: pop       L0
03222b: pop       L1
03222e: push      L0
032231: atsp      L2, #0x00000004
032238: move      L0, L2
03223c: fix2hex   S1, B0
032240: tabseek   str(b'SB\x00'), S1
032248: jz        #0x0000000c
03224e: push      #0x00000001
032254: jump      #0x00000006
03225a: push      #0x00000000
032260: pop       L1
032263: pop       L0
032266: pop       L0
032269: push      L1
03226c: pop       L0
03226f: clear     S1
032272: move      S1, S3
032276: push      #0x00000001
03227c: clear     S1
03227f: move      S1, str(b'STATUS_TEXT\x00')
032290: push      #0x00000001
032296: tabget    S3, str(b'STATUS_TEXT\x00')
0322a7: push      #0x00000001
0322ad: pop       L1
0322b0: pop       L0
0322b3: pop       L0
0322b6: push      L1
0322b9: pop       L0
0322bc: clear     S1
0322bf: move      S1, S3
0322c3: push      #0x00000001
0322c9: clear     S1
0322cc: move      S1, str(b'BUSY\x00')
0322d6: push      #0x00000001
0322dc: move      L0, #0x00000001
0322e3: strcmp    S3, str(b'BUSY\x00')
0322ed: jz        #0x00000007
0322f3: move      L0, #0x00000000
0322fa: push      L0
0322fd: pop       L1
032300: pop       L0
032303: pop       L0
032306: push      L1
032309: move      L0, #0x00000000
032310: push      L0
032313: pop       L1
032316: pop       L0
032319: comp      L0, L1
03231d: jz        #0x0000000c
032323: push      #0x00000000
032329: jump      #0x00000006
03232f: push      #0x00000001
032335: pop       L0
032338: jz        #0x00000006
03233e: jump      #0xfffffe42
032344: clear     S1
032347: move      S1, S3
03234b: push      #0x00000001
032351: ergs      str(b'JOB_STATUS\x00'), S1
032361: pop       L0
032364: eoj       