import glob, struct
bins = sorted(glob.glob("/mnt/user-data/uploads/*Siemens_MS43_MS430069*.bin"))
data = [open(b,"rb").read() for b in bins]
TAB=[0]*256
for i in range(256):
    c=i
    for _ in range(8): c=(c>>1)^0xA001 if c&1 else c>>1
    TAB[i]=c
def crc(d, ranges, seed):
    c=seed
    for s,e in ranges:
        s&=0x7FFFF; e&=0x7FFFF
        for i in range(s,e+1): c=((c>>8)^TAB[(c^d[i])&0xFF])&0xFFFF
    return c
def table(d,at):
    cnt=struct.unpack_from("<H",d,at+2)[0]
    rng=[list(struct.unpack_from("<II",d,at+4+8*i)) for i in range(cnt)]
    return struct.unpack_from("<H",d,at)[0], rng
def find_seed(d, at):
    stored,rng=table(d,at)
    C0=crc(d,rng,0)
    cols=[crc(d,rng,1<<i)^C0 for i in range(16)]   # linear columns
    for seed in range(0x10000):
        v=C0
        s=seed; i=0
        while s: 
            if s&1: v^=cols[i]
            s>>=1; i+=1
        if v==stored: return seed,stored,rng
    return None,stored,rng
for name,at in [("Boot",0x3C24),("Program",0x6FDE0),("Calibration",0x73FE0)]:
    seed,stored,rng=find_seed(data[0],at)
    print(f"{name:12} @ {at:#x}: seed={seed if seed is None else hex(seed)}  (stored {hex(stored)}, {len(rng)} ranges)")
    if seed is not None:
        ok=all(crc(d,table(d,at)[1],seed)==table(d,at)[0] for d in data)
        print(f"             -> seed {hex(seed)} verifies on all {len(data)} bins: {ok}")
