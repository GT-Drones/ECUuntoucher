; ex_ms45/MSS54DS0.prg  SPEICHER_SCHREIBEN_BINAER  @0x38202
038202: clear     S1
038205: move      S1, S2
038209: push      #0x00000001
03820f: clear     S1
038212: move      S1, str(b'\x12\t\x90MSS52')
03821f: push      #0x00000001
038225: clear     S2
038228: xsend     S2, str(b'\x12\t\x90MSS52')
038235: push      #0x00000001
03823b: pop       L1
03823e: pop       L0
038241: pop       L0
038244: push      L1
038247: pop       L0
03824a: clear     S1
03824d: move      S1, str(b'JobResult\x00')
03825c: push      #0x00000001
038262: tabset    str(b'JobResult\x00')
038270: push      #0x00000001
038276: pop       L1
038279: pop       L0
03827c: push      L1
03827f: pop       L0
038282: clear     S1
038285: move      S1, str(b'SB\x00')
03828d: push      #0x00000001
038293: move      L0, #0x00000002
03829a: push      L0
03829d: atsp      L1, #0x00000004
0382a4: clear     S1
0382a7: move      S1, S2
0382ab: clear     L0
0382ae: move      B0, S1[L1]
0382b3: push      L0
0382b6: pop       L0
0382b9: pop       L1
0382bc: push      L0
0382bf: atsp      L2, #0x00000004
0382c6: move      L0, L2
0382ca: fix2hex   S1, B0
0382ce: tabseek   str(b'SB\x00'), S1
0382d6: jz        #0x0000000c
0382dc: push      #0x00000001
0382e2: jump      #0x00000006
0382e8: push      #0x00000000
0382ee: pop       L1
0382f1: pop       L0
0382f4: pop       L0
0382f7: push      L1
0382fa: pop       L0
0382fd: clear     S1
038300: move      S1, S4
038304: push      #0x00000001
03830a: clear     S1
03830d: move      S1, str(b'STATUS_TEXT\x00')
03831e: push      #0x00000001
038324: tabget    S4, str(b'STATUS_TEXT\x00')
038335: push      #0x00000001
03833b: pop       L1
03833e: pop       L0
038341: pop       L0
038344: push      L1
038347: pop       L0
03834a: clear     S1
03834d: move      S1, S4
038351: push      #0x00000001
038357: clear     S1
03835a: move      S1, str(b'OKAY\x00')
038364: push      #0x00000001
03836a: move      L0, #0x00000001
038371: strcmp    S4, str(b'OKAY\x00')
03837b: jz        #0x00000007
038381: move      L0, #0x00000000
038388: push      L0
03838b: pop       L1
03838e: pop       L0
038391: pop       L0
038394: push      L1
038397: move      L0, #0x00000000
03839e: push      L0
0383a1: pop       L1
0383a4: pop       L0
0383a7: comp      L0, L1
0383ab: jnz       #0x0000000c
0383b1: push      #0x00000000
0383b7: jump      #0x00000006
0383bd: push      #0x00000001
0383c3: pop       L0
0383c6: jz        #0x00000024
0383cc: nop       
0383ce: clear     S1
0383d1: move      S1, S4
0383d5: push      #0x00000001
0383db: ergs      str(b'JOB_STATUS\x00'), S1
0383eb: pop       L0
0383ee: eoj       
