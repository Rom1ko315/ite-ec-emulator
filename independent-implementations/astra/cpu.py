"""NDS32 subset. Each instruction is translated to a small Python expression.
Only integer operands from the binary are interpolated into fixed templates."""
from collections import Counter,deque
from functools import cache
import os,sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import find_ec
rom=find_ec.read()
M=0xffffffff
def sx(x,b=32):
    h=1<<(b-1)
    return ((x&(2*h-1))^h)-h
def rot(x,n):
    return (x>>n)|(x<<(32-n))
def divide(x,y):
    if not y: raise ZeroDivisionError()
    q=int(x/y)
    return q&M,(x-q*y)&M
def length(p):
    return 2 if rom[p]&128 else 4

@cache
def decode(p):
    n=length(p)
    w=int.from_bytes(rom[p:p+n],'big')
    def put(t,expr):
        return f'r[{t}]=({expr})&M'
    def j(target,link=None):
        return f'return {target}' if link==None else f'v={target};r[{link}]={p+n};return v'
    def br(cond,bits=8):
        return f'if {cond}: return {p+2*sx(w,bits):#x}'
    def mem(t,a,off,size,store=0,sign=0,post=0):
        addr=f'r[{a}]' if post else f'r[{a}]+({off})'
        s=f'c.wr({addr},{size},r[{t}])' if store else f'r[{t}]=c.rd({addr},{size},{int(bool(sign))})'
        return s+(';' +put(a,f'r[{a}]+({off})') if post else '')
    if n==2:
        h=w>>8
        m=w>>9
        d=w>>5&31
        e=d&15
        if e>=12:e+=4
        i=w&31
        t,a,b=w>>6&7,w>>3&7,w&7
        u=h&7
        T,A,B,E,I=f'r[{t}]',f'r[{a}]',f'r[{b}]',f'r[{e}]',f'r[{i}]'
        if h<0x84:return f'r[{d}]={I}'
        if h<0x88:return f'r[{d}]={sx(w,5)&M:#x}'
        if h<0x94:return put(e,[E+'+'+I,E+'-'+I,f'{E}+{i}',f'{E}-{i}',f'sx({E})>>{i}',f'{E}>>{i}'][m-68])
        if h<0x96:return put(t,f'{A}<<{b}')
        if h<0x98:
            return put(t,[A+'&255',A+'&65535',f'sx({A},8)',f'sx({A},16)',A+'&1',f'({A}>>11)&1',f'{T}&{1<<a}',f'{T}&{(2<<a)-1}'][b])
        if h<0xa0:return put(t,[A+'+'+B,A+'-'+B,f'{A}+{b}',f'{A}-{b}'][m-76])
        if h<0xb0:
            z=[4,4,2,1][m&3]
            return mem(t,a,z*b,z,h&8,0,m&3==1)
        if h<0xb2:return put(t,f'r[31]+{4*(w&63)}')
        if h<0xb4:return mem(e,8,i*4-128,4)
        if h<0xb8:return mem(e,i,0,4,h&2)
        if h<0xc0 or 0xf0<=h<0xf8:return mem(u,28 if h<192 else 31,(w&127)*4,4,w&128)
        if h==0xd5:return j(hex(p+2*sx(w,8)))
        if h==0xdd:
            if w&224 in (0,32,128):return j(I,30 if w&32 else None)
            if w&224==160:return put(i,f'{I}+{p}')
        elif h<0xe0:return br(f'r[{u}]'+('!=' if h&8 else '==')+('r[5]' if h&16 else '0'))
        if 0xe0<=h<0xe8:
            v=str(i) if h&4 else I
            return put(15,E+'<'+v if h&2 else f'sx({E})<sx({v})')
        if h in (232,233):return br('r[15]'+('!=' if h&1 else '==')+'0')
        if 236<=h<=239:return put(31,f'r[31]+({sx(w,10)})')
        if h in (250,251):return put(e,str(16+i))
        if h==252:
            last=[6,8,10,14][d&3]
            regs=tuple(range(6,last+1))+(28,29,30)
            return f'c.stack({regs},{i*8},{bool(w&128)})'+(';return r[30]' if w&128 else '')
        if h==253:
            x,y=w>>4&15,w&15
            return f'r[{2*x}:{2*x+2}]=r[{2*y}:{2*y+2}]'
        if h>=254 and b>=2:return put(t,['-'+A,'~'+A,T+'*'+A,T+'^'+A,T+'&'+A,T+'|'+A][b-2])
    else:
        o,t,a,b,d,l=w>>25,w>>20&31,w>>15&31,w>>10&31,w>>5&31,w&31
        T,A,B=f'r[{t}]',f'r[{a}]',f'r[{b}]'
        ui=w&32767
        i=sx(w,15)
        if o<23 or o==28:
            k=w&255 if o==28 else o
            if k<22 and k&3!=3:
                size=1<<(k&3)
                off=f'{B}<<{w>>8&3}' if o==28 else i*size
                return mem(t,a,off,size,k&8,k&16,k&4)
        if o==23:return mem(t,29,sx(w,19),1,0,w&0x80000)
        if o==29 and not w&3:
            regs=tuple(range(t,min(b+1,28)))+tuple(x for x in range(28,32) if w&(1<<(37-x)))
            return f'c.multi({a},{regs},{w>>2&15})'
        if o==30:
            k=w>>17&7
            if k<6:return mem(t,29,2*sx(w,18),2,k&4,k&2)
            return mem(t,29,4*sx(w,17),4,k&1)
        if o==31:
            if w&0x80000:return put(t,f'r[29]+({sx(w,19)})')
            return mem(t,29,sx(w,19),1,1)
        if o==32:
            if l<=4:return put(t,A+'+-&^|'[l]+f'({B}<<{d})')
            if l==5:return put(t,f'~({A}|{B})')
            if l==6:return put(t,A+'<'+B)
            if l==7:return put(t,f'sx({A})<sx({B})')
            if 8<=l<16:
                v=str(b) if l<12 else f'({B}&31)'
                return put(t,[A+'<<'+v,A+'>>'+v,f'sx({A})>>{v}',f'rot({A},{v})'][l%4])
            if 16<=l<=20:return put(t,[f'sx({A},8)',f'sx({A},16)',A+'.bit_count()',A+'&65535',f'(({A}&0xff00ff)<<8)|(({A}>>8)&0xff00ff)'][l-16])
            if l==21:return put(t,f'{A}|({B}>>{d})')
            if l in (22,23):return f'r[{t}],r[{d}]=divide('+ (f'sx({A}),sx({B}))' if l==22 else A+','+B+')')
            if l in (26,27):return f'if {B}'+('!=' if l==27 else '==')+f'0: {T}={A}'
            if l>=28:return put(t,A+'+-&^'[l-28]+f'({B}>>{d})')
        if o==33:
            k=w&1023
            if k in (0,1):return put(t,('max','min')[k]+f'(sx({A}),sx({B}))')
            if k==3:return put(t,f'abs(sx({A}))')
            if k==7:return put(t,f'32-{A}.bit_length()')
            if 8<=k<=11:return put(t,[f'{A}|{1<<b:#x}',f'{A}&~{1<<b:#x}',f'{A}^{1<<b:#x}',f'({A}>>{b})&1'][k-8])
            if k==0x73:return put(t,T+'+'+A+'*'+B)
            if k==0x75:return put(t,T+'-'+A+'*'+B)
            if k==36:return put(t,A+'*'+B)
            if k==32:return f'{T}=c.usr[{a+b*32}]'
            if k==33:return f'c.usr[{a+b*32}]={T}'
        if o==34:return put(t,str(sx(w,20)))
        if o==35:return put(t,hex((w&0xfffff)<<12))
        if o==36:return j(hex(p+sx(w,24)*2),30 if w&0x1000000 else None)
        if o==37 and l<=3:
            return (f'if {B}: ' if l&2 else '')+j(B,t if l&1 else None)
        if o==38:return br(T+('!=' if w&16384 else '==')+A,14)
        if o==39:
            k=w>>16&15
            if 2<=k<=7:return br(f'sx({T})'+['==','!=','>=','<','>','<='][k-2]+'0',16)
        if 40<=o<=44:return put(t,[f'{A}+({i})',f'{i}-{A}',f'{A}&{ui:#x}',f'{A}^{ui:#x}',f'{A}|{ui:#x}'][o-40])
        if o==45:return br(T+('!=' if w&0x80000 else '==')+hex(sx(w>>8,11)&M))
        if o==46:return put(t,f'{A}<{i&M}')
        if o==47:return put(t,f'sx({A})<{i}')
        if o==50:
            idx=w>>10&1023
            if l==2:return f'{T}=c.sr[{idx}]'
            if l==3 and w&64:return f'c.sr[{idx}]=(c.sr[{idx}]&~1)|{t&1}'
            if l==3:return f'c.sr[{idx}]={T}'
            if l in (0,8,9,12,13):return f'c.sync[{l}]+=1'
            if l==4:return 'return c.iret()'
        if o==51:return put(t,f'{A}&~{ui:#x}')
    return 'raise NotImplementedError()'

def dis(p):
    return f'{p:05x} {rom[p:p+length(p)].hex():8} {decode(p)}'
def dump(p,end):
    while p<end:
        print(dis(p))
        p+=length(p)


code={}
def translate(p):
    if p&1 or p<0 or p>=len(rom):raise ValueError(f'bad pc {p:x}')
    ns={}
    exec(f'def step(c,r):\n {decode(p)}\n return {p+length(p)}',globals(),ns)
    code[p]=ns['step']
    return code[p]
class CPU:
    def __init__(self):
        self.pc=self.n=0
        self.r=[0]*32
        self.sr=Counter()
        self.usr=Counter()
        self.sync=Counter()
        self.ram=bytearray(65536)
        self.io=bytearray(65536)
        self.hist=Counter()
        self.last=deque(maxlen=50)
        self.bus=deque(maxlen=2000)
        self.calls=deque(maxlen=200)
        self.trace=True
        self.watch=None
    def iord(self,a):
        return self.io[a]
    def iowr(self,a,v):
        self.io[a]=v
    def rd(self,x,z=1,sign=0):
        x&=M
        if x<0x20000:
            v=rom[x] if z==1 else int.from_bytes(rom[x:x+z],'little')
        elif 0x80000<=x<0x90000:
            i=x&65535
            v=self.ram[i] if z==1 else int.from_bytes(self.ram[i:i+z],'little')
        elif 0xf00000<=x<0xf10000:
            i=x&65535
            v=self.iord(i) if z==1 else sum(self.iord(i+j)<<(8*j) for j in range(z))
            self.bus.append((self.n,self.pc,'R',i,v))
        else:raise ValueError(f'read {x:x}')
        if self.watch:self.watch(self,'R',x,v,z)
        return sx(v,8*z)&M if sign else v
    def wr(self,x,z,v):
        x&=M
        v&=(1<<(8*z))-1
        if self.watch:self.watch(self,'W',x,v,z)
        i=x&65535
        if 0x80000<=x<0x90000:
            if z==1:self.ram[i]=v
            else:self.ram[i:i+z]=v.to_bytes(z,'little')
        elif 0xf00000<=x<0xf10000:
            self.bus.append((self.n,self.pc,'W',i,v))
            if z==1:self.iowr(i,v)
            else:
                for j in range(z):self.iowr(i+j,v>>(8*j)&255)
        else:raise ValueError(f'write {x:x}={v:x}')
    def stack(self,regs,adj,pop):
        r=self.r
        size=4*len(regs)
        base=r[31]+(adj if pop else -size)
        if pop:
            for j,t in enumerate(regs):r[t]=self.rd(base+j*4,4)
            r[31]=base+size
        else:
            for j,t in enumerate(regs):self.wr(base+j*4,4,r[t])
            r[31]=base-adj
    def multi(self,a,regs,k):
        r=self.r
        direction=-4 if k&2 else 4
        x=r[a]
        base=x+(direction if k&4 else 0)
        if direction<0:base-=4*(len(regs)-1)
        for j,t in enumerate(regs):
            if k&8:self.wr(base+j*4,4,r[t])
            else:r[t]=self.rd(base+j*4,4)
        if k&1:r[a]=(x+direction*len(regs))&M
    def run(self,limit=100000,stop=(),hook=None):
        r=self.r
        for _ in range(limit):
            p=self.pc
            if p in stop:return True
            if hook:hook(self)
            if self.trace:
                self.hist[p]+=1
                self.last.append(p)
            f=code.get(p) or translate(p)
            self.pc=f(self,r)
            self.n+=1
            if self.trace and (rom[p]==0x49 or rom[p] in (0x4b,0xdd) and r[30]==p+length(p)):
                self.calls.append((self.n,p,self.pc))
        return False
    def info(self):
        print('n',self.n,'pc',hex(self.pc),'regs',*[hex(x) for x in self.r])
        print('hot',[(hex(k),v) for k,v in self.hist.most_common(16)],'distinct',len(self.hist),'sync',self.sync)
        print('calls',' '.join(f'{p:x}>{t:x}' for n,p,t in list(self.calls)[-30:]))
        for n,p,r,i,v in list(self.bus)[-16:]:print(n,f'{p:x} {r}{i:04x} {v:x}')
        for p in list(self.last)[-19:]:print(dis(p))
if __name__=='__main__':
    args=sys.argv[1:]
    if args and args[0]=='d':
        for s in args[1:]:
            p,q=s.split('-')
            dump(int(p,16),int(q,16))
    else:
        cpu=CPU()
        try:cpu.run(int(args[0]) if args else 100000)
        finally:cpu.info()
