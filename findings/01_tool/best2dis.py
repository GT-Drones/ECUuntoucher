import struct, sys
KEY=0xF7
OPC={0x00:'move',0x01:'clear',0x02:'comp',0x03:'subb',0x04:'adds',0x05:'mult',0x06:'divs',0x07:'and',0x08:'or',0x09:'xor',0x0A:'not',
0x0B:'jump',0x0C:'jtsr',0x0D:'ret',0x0E:'jc',0x0F:'jae',0x10:'jz',0x11:'jnz',0x12:'jv',0x13:'jnv',0x14:'jmi',0x15:'jpl',0x16:'clrc',0x17:'setc',0x18:'asr',0x19:'lsl',0x1A:'lsr',0x1B:'asl',0x1C:'nop',0x1D:'eoj',0x1E:'push',0x1F:'pop',
0x20:'scmp',0x21:'scat',0x22:'scut',0x23:'slen',0x24:'spaste',0x25:'serase',0x26:'xconnect',0x27:'xhangup',0x28:'xsetpar',0x29:'xawlen',0x2A:'xsend',0x2B:'xsendf',0x2C:'xrequf',0x2D:'xstopf',0x2E:'xkeyb',0x2F:'xstate',
0x30:'xboot',0x31:'xreset',0x32:'xtype',0x33:'xvers',0x34:'ergb',0x35:'ergw',0x36:'ergd',0x37:'ergi',0x38:'ergr',0x39:'ergs',0x3A:'a2flt',0x3B:'fadd',0x3C:'fsub',0x3D:'fmul',0x3E:'fdiv',0x3F:'ergy',
0x40:'enewset',0x41:'etag',0x42:'xreps',0x43:'gettmr',0x44:'settmr',0x45:'sett',0x46:'clrt',0x47:'jt',0x48:'jnt',0x49:'addc',0x4A:'subc',0x4B:'break',0x4C:'clrv',0x4D:'eerr',0x4E:'popf',0x4F:'pushf',
0x50:'atsp',0x51:'swap',0x52:'setspc',0x53:'srevrs',0x54:'stoken',0x55:'parb',0x56:'parw',0x57:'parl',0x58:'pars',0x59:'fclose',
0x5A:'jg',0x5B:'jge',0x5C:'jl',0x5D:'jle',0x5E:'ja',0x5F:'jbe',
0x60:'fopen',0x61:'fread',0x62:'freadln',0x63:'fseek',0x64:'fseekln',0x65:'ftell',0x66:'ftellln',0x67:'a2fix',0x68:'fix2flt',0x69:'parr',0x6A:'test',0x6B:'wait',0x6C:'date',0x6D:'time',0x6E:'xbatt',0x6F:'tosp',
0x70:'xdownl',0x71:'xgetport',0x72:'xignit',0x73:'xloopt',0x74:'xprog',0x75:'xraw',0x76:'xsetport',0x77:'xsireset',0x78:'xstoptr',0x79:'fix2hex',0x7A:'fix2dez',0x7B:'tabset',0x7C:'tabseek',0x7D:'tabget',0x7E:'strcat',0x7F:'pary',
0x80:'parn',0x81:'ergc',0x82:'ergl',0x83:'tabline',0x84:'xsendr',0x85:'xrecv',0x86:'xinfo',0x87:'flt2a',0x88:'setflt',0x89:'cfgig',0x8A:'cfgsg',0x8B:'cfgis',0x8C:'a2y',0x8D:'xparraw',0x8E:'hex2y',0x8F:'strcmp',
0x90:'strlen',0x91:'y2bcd',0x92:'y2hex',0x93:'shmset',0x94:'shmget',0x95:'ergsysi',0x96:'flt2fix',0x97:'iupdate',0x98:'irange',0x99:'iincpos',0x9A:'tabseeku',0x9B:'flt2y4',0x9C:'flt2y8',0x9D:'y42flt',0x9E:'y82flt',0x9F:'plink',
0xA0:'pcall',0xA1:'fcomp',0xA2:'plinkv',0xA3:'ppush',0xA4:'ppop',0xA5:'ppushflt',0xA6:'ppopflt',0xA7:'ppushy',0xA8:'ppopy',0xA9:'pjtsr',0xAA:'tabsetex',0xAB:'ufix2dez',0xAC:'generr',0xAD:'ticks',0xAE:'waitex',
0xAF:'xopen',0xB0:'xclose',0xB1:'xcloseex',0xB2:'xswitch',0xB3:'xsendex',0xB4:'xrecvex',0xB5:'ssize',0xB6:'tabcols',0xB7:'tabrows'}
def reg(b):
    if b<=0x0F: return 'B%d'%b
    if b<=0x17: return 'I%d'%(b-0x10)
    if b<=0x1B: return 'L%d'%(b-0x18)
    if b<=0x23: return 'S%d'%(b-0x1C)
    if b<=0x33: return 'F%d'%(b-0x24)
    return 'R%02x'%b
class Dec:
    def __init__(s,raw): s.raw=raw
    def b(s,p):
        if p<0 or p>=len(s.raw): raise IndexError
        return s.raw[p]^KEY
    def readarg(s,mode,p):
        g=lambda n:[s.b(p+i) for i in range(n)]
        if mode==0: return '',p
        if mode in(1,2,3,4): return reg(s.b(p)),p+1
        if mode==5: return '#0x%02x'%s.b(p),p+1
        if mode==6: v=s.b(p)|(s.b(p+1)<<8); return '#0x%04x'%v,p+2
        if mode==7: v=s.b(p)|(s.b(p+1)<<8)|(s.b(p+2)<<16)|(s.b(p+3)<<24); return '#0x%08x'%v,p+4
        if mode==8:
            ln=s.b(p)|(s.b(p+1)<<8); p+=2; ln=min(ln,0x200);
            if p+ln>len(s.raw): ln=max(0,len(s.raw)-p)
            st=bytes(s.b(p+i) for i in range(ln)); return 'str(%r)'%st,p+ln
        if mode==9: return '%s[#0x%04x]'%(reg(s.b(p)),s.b(p+1)|(s.b(p+2)<<8)),p+3
        if mode==10: return '%s[%s]'%(reg(s.b(p)),reg(s.b(p+1))),p+2
        if mode==11: return '%s[%s+#0x%04x]'%(reg(s.b(p)),reg(s.b(p+1)),s.b(p+2)|(s.b(p+3)<<8)),p+4
        if mode==12: return '%s[#0x%04x :#0x%04x]'%(reg(s.b(p)),s.b(p+1)|(s.b(p+2)<<8),s.b(p+3)|(s.b(p+4)<<8)),p+5
        if mode==13: return '%s[#0x%04x :%s]'%(reg(s.b(p)),s.b(p+1)|(s.b(p+2)<<8),reg(s.b(p+3))),p+4
        if mode==14: return '%s[%s :#0x%04x]'%(reg(s.b(p)),reg(s.b(p+1)),s.b(p+2)|(s.b(p+3)<<8)),p+4
        if mode==15: return '%s[%s :%s]'%(reg(s.b(p)),reg(s.b(p+1)),reg(s.b(p+2))),p+3
        return '?mode%d'%mode,p
    def dis(s,start,maxins=400):
        p=start; out=[]
        for _ in range(maxins):
            if p+2>len(s.raw): break
            try:
                op=s.b(p); ab=s.b(p+1); q=p+2
                m0,m1=ab>>4,ab&0xF
                a0,q=s.readarg(m0,q); a1,q=s.readarg(m1,q)
            except IndexError:
                break
            mn=OPC.get(op,'?%02x'%op)
            args=', '.join(x for x in (a0,a1) if x)
            out.append('%06x: %-9s %s'%(p,mn,args))
            if op==0x1D: break
            if mn.startswith('?'): out.append('  (unknown opcode, stop)'); break
            p=q
        return out

# ---- job-table lookup + CLI (restored) ----
import struct as _struct, re as _re

def enum_jobs(raw, dec):
    """Return {JOBNAME: code_offset} by parsing the SGBD job table
    (4-byte little-endian code offset immediately precedes each job name)."""
    jobs={}
    for m in _re.finditer(rb'([A-Z][A-Z0-9_]{2,34})\x00', dec):
        o=_struct.unpack('<I', dec[m.start()-4:m.start()])[0]
        if 0x1000 < o < len(raw)-4 and dec[o] in OPC:
            jobs.setdefault(m.group(1).decode(), o)
    return jobs

def job_ends_clean(lines):
    return bool(lines) and ':' in lines[-1] and lines[-1].split(':',1)[1].strip()[:3]=='eoj'

def first_telegram(lines):
    for l in lines:
        if 'move' in l and "str(b'\\x" in l:
            s=l.split('str(',1)[1].rstrip(')')
            if not any(t in s for t in ('JobResult','STATUS','_TEL_',"SB\\x00")):
                return s
    return ''

if __name__=='__main__':
    import sys
    if len(sys.argv) < 2:
        print("usage: best2dis.py <file.prg> [JOBNAME]"); sys.exit(1)
    raw=open(sys.argv[1],'rb').read()
    if raw[:15] != b'@EDIABAS OBJECT':
        print("not an EDIABAS SGBD (missing @EDIABAS OBJECT magic)"); sys.exit(1)
    dec=bytes(b^0xF7 for b in raw)
    D=Dec(raw)
    jobs=enum_jobs(raw, dec)
    if len(sys.argv) >= 3:                       # disassemble one job
        want=sys.argv[2]
        off=None
        for n,o in jobs.items():
            if n.lower()==want.lower(): off=o; break
        if off is None:
            print("job not found:", want, "\navailable:", ", ".join(sorted(jobs))); sys.exit(2)
        print("; %s  %s  @0x%x"%(sys.argv[1], want, off))
        print('\n'.join(D.dis(off, maxins=4000)))
    else:                                         # authoritative job -> telegram map
        print("# %s : %d jobs"%(sys.argv[1], len(jobs)))
        for n in sorted(jobs):
            lines=D.dis(jobs[n], maxins=1500)
            tele=first_telegram(lines) if job_ends_clean(lines) else '(no clean decode / result-ref)'
            print("%-34s @0x%06x  %s"%(n, jobs[n], tele))
