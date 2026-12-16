; 00FLASH.PRG  job FLASH_SCHREIBEN_ADRESSE  @0x182bf  (59 instr)
0182bf: clear     S1
0182c2: move      S1, str(b'\x89\xff\xf11\x02\x00\x00\x00\x06\x00\x00\x00')
0182d3: clear     S2
0182d6: move      S2, S1
0182da: move      L0, #0x00000002
0182e1: push      L0
0182e4: atsp      L0, #0x00000004
0182eb: move      S0[#0x0004], B0
0182f1: move      S0[#0x0005], B1
0182f7: move      S0[#0x0006], B2
0182fd: move      S0[#0x0007], B3
018303: pop       L0
018306: clear     S1
018309: pary      S1
01830c: jz        #0x0000000c
018312: push      #0x00000001
018318: jump      #0x00000006
01831e: push      #0x00000000
018324: pop       L0
018327: jz        #0x0000015d
01832d: nop       
01832f: clear     S1
018332: pary      S1
018335: jz        #0x0000000c
01833b: push      #0x00000001
018341: jump      #0x00000006
018347: push      #0x00000000
01834d: clear     S6
018350: move      S6, S1
018354: pop       L0
018357: move      L0, #0x00000000
01835e: push      L0
018361: atsp      L1, #0x00000004
018368: clear     S1
01836b: move      S1, S6
01836f: clear     L0
018372: move      B0, S1[L1]
018377: push      L0
01837a: pop       L0
01837d: pop       L1
018380: push      L0
018383: move      L0, #0x00000001
01838a: push      L0
01838d: pop       L1
018390: pop       L0
018393: comp      L0, L1
018397: jnz       #0x0000000c
01839d: push      #0x00000000
0183a3: jump      #0x00000006
0183a9: push      #0x00000001
0183af: pop       L0
0183b2: jz        #0x00000035
0183b8: nop       
0183ba: clear     S1
0183bd: move      S1, str(b'ERROR_DATA_TYPE\x00')
0183d2: push      #0x00000001
0183d8: ergs      str(b'JOB_STATUS\x00'), S1
0183e8: pop       L0
0183eb: eoj       