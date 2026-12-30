"""Minimal peripheral model for this image. Register addresses in this file
are relative to 0xF00000. Only master requests, no bus electrical timing."""
from cpu import CPU
if not __debug__:
    raise RuntimeError("Run without -O so the consistency checks are active.")

LOOP=0x3036
SM=(0x1c00,0x1c11,0x1c29,0x1c35)
class Board(CPU):
    def __init__(self):
        super().__init__()
        self.io[0x1602]=1
        self.io[0x1d10:0x1d22]=b'\xff'*18
        self.tick=0
        self.out=[]
        self.edges=[]
        self.gpio=[]
        self.seen={}
        self.readpins=[]
        self.msg=[]
        self.answers={}
        self.blocks={(11,0x20):b'TEST',(11,0x21):b'DEMO',(11,0x22):b'LION'}
        self.pending={}
        self.latch=False
        for a in (0x1c0a,0x1c1b,0x1c31,0x1c3d): self.io[a]=3
    def iord(self,a):
        if a==0x130a:self.io[0x1304]&=~2
        return super().iord(a)
    def iowr(self,a,v):
        if 0x1c00<=a<0x1c40:
            if a in SM:
                clear=v
                v=self.io[a]&~clear
                if a in self.pending and clear&128:
                    q=self.pending[a]
                    if q:
                        self.io[a+6]=q.pop(0)
                        v=128
                    else:
                        del self.pending[a]
                        v=2
            # Record at START, before clearing the self-resetting bit.
            if a-1 in SM and v&64:
                base=a-1
                ch=SM.index(base)
                cmd,addr=self.io[a+1:a+3]
                if addr&1:
                    word=self.answers.get((addr>>1,cmd),0)
                    self.io[a+3:a+5]=word.to_bytes(2,'little')
                self.msg.append((self.tick,self.n,self.pc,ch,addr,cmd,v,*self.io[a+3:a+5],self.io[a+6]))
                self.io[base]=2
                if self.latch and addr==0x12:self.answers[9,cmd]=int.from_bytes(self.io[a+3:a+5],'little')
                if (v&28)==20 and addr&1:
                    q=list(self.blocks[addr>>1,cmd])
                    self.io[a+3]=len(q)
                    self.io[a+5]=q.pop(0)
                    self.pending[base]=q
                    self.io[base]=128
                v&=~64
        # Host consumes data immediately. No OBF backpressure.
        if a==0x1306:self.out.append((self.tick,self.n,self.pc,v))
        if 0x1601<=a<=0x160a and v!=self.io[a]:
            self.edges.append((self.tick,self.n,self.pc,a,self.io[a],v))
        if a in (0x1100,0x1101,0x1102,0x1103,*range(0x1114,0x115c,4),0x1d25):
            v=self.io[a]&~v
        super().iowr(a,v)
    def boot(self):
        if not self.run(200000,{LOOP}): raise TimeoutError(hex(self.pc))
        return self
    def iret(self):
        return self.retpc
    def irq(self,num):
        self.retpc=self.pc
        prev=self.r[:]
        # AIVCT selects the firmware vector. SMW/LMW in the image save/restore registers.
        self.io[0x1110]=num+16
        self.pc=0x28
        if not self.run(20000,{self.retpc}): raise TimeoutError(hex(self.pc))
        assert prev==self.r
    def idle(self,limit=300000):
        self.run(1)
        if not self.run(limit,{LOOP}): raise TimeoutError(hex(self.pc))
    def step_timer(self):
        self.tick+=1
        self.irq(157)
        self.idle()
    def host(self,v,command=True):
        self.io[0x1304]=(self.io[0x1304]&~10)|2|(8 if command else 0)
        self.io[0x130a]=v
        self.irq(24)
        self.idle()
    def scan(self,key):
        assert self.io[0x1d22]&0x80
        self.io[0x1d10:0x1d22]=b'\xff'*18
        if key:
            x,y=key
            self.io[0x1d10+x]^=1<<y
        self.io[0x1d25]|=1
        self.irq(84)
        self.idle()
