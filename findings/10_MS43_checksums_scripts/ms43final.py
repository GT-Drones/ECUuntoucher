import glob, struct
bins=sorted(glob.glob("/mnt/user-data/uploads/*Siemens_MS43_MS430069*.bin"))
D=[open(b,"rb").read() for b in bins]; M=0xFFFFFFFF
TAB=[0]*256
for i in range(256):
    c=i
    for _ in range(8): c=(c>>1)^0xA001 if c&1 else c>>1
    TAB[i]=c
def crc(d,ranges,seed):
    c=seed
    for s,e in ranges:
        s&=0x7FFFF; e&=0x7FFFF
        for i in range(s,e+1): c=((c>>8)^TAB[(c^d[i])&0xFF])&0xFFFF
    return c
def table(d,at):
    cnt=struct.unpack_from("<H",d,at+2)[0]
    return struct.unpack_from("<H",d,at)[0],[tuple(struct.unpack_from("<II",d,at+4+8*i)) for i in range(cnt)]
SEEDS={0x3C24:0x2D2D,0x6FDE0:0x3030,0x73FE0:0x3936}
print("=== CRC16 verification across all 13 bins ===")
for at,seed in SEEDS.items():
    allok=True
    for d in D:
        stored,rng=table(d,at)
        if crc(d,rng,seed)!=stored: allok=False
    print(f"  @{at:#07x} seed={seed:#06x} ({bytes([seed>>8,seed&0xFF]).decode('latin1')!r}): all13={allok}")
# Does the cal addition region (whatever it is) overlap the map/tuning area? 
# Check: do the addition stored values stay constant if only map cells change?
# Cal CRC range1 [0x70000,0x72FFF] holds cal maps AND the _mon params + cal CRC-add.
# Report which of the two cal CRC subranges the add@0x72FFC lives in, and prog add@0x6FDAE vs prog CRC.
pc=table(D[0],0x6FDE0)[1]; cc=table(D[0],0x73FE0)[1]
def inside(a,ranges): return any((s&0x7FFFF)<=a<=(e&0x7FFFF) for s,e in ranges)
print("\n=== Addition-checksum containment ===")
print(f"  prog add @0x6FDAE inside program CRC ranges: {inside(0x6FDAE,pc)}")
print(f"  cal  add @0x72FFC inside calibration CRC ranges: {inside(0x72FFC,cc)}")
print(f"  program CRC ranges (file): {[(hex(s&0x7FFFF),hex(e&0x7FFFF)) for s,e in pc]}")
print(f"  cal CRC ranges (file):     {[(hex(s&0x7FFFF),hex(e&0x7FFFF)) for s,e in cc]}")
# confirm program section identical across bins (so prog add + prog CRC never change for cal tuning)
prog_ident = all(D[k][0x10000:0x6F000]==D[0][0x10000:0x6F000] for k in range(len(D)))
print(f"\n  program section [0x10000..0x6F000) identical across all 13 bins: {prog_ident}")
