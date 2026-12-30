"""Stimulus on MMIO, no subroutine injection. No imports beyond the standard library and local modules."""
from lab import Board,LOOP
from cpu import Counter,rom
class Rig(Board):
    def __init__(self):
        super().__init__()
        self.io[0x1602]=0x0a
        self.io[0x1609]=0x12
        self.io[0x310f]=3
        self.io[0x3241]=17
        self.io[0x3202]=0x70
        self.io[0x3203]=0x20
        self.chipset=True
        self.pulsed=False
        self.waits=Counter()
        self.stim=[]
        self.delay=0
        self.changes=[]
        self.look=[]
        self.scans=[]
        self.snap=[]
        self.irqcount=Counter()
        self.timerconf=[]
        self.gpioctl=[]
        self.iosmb=[]
        self.fw_reads=[]
    def irq(self,num):
        ier=0x1104+num//8 if num<32 else 0x1115+4*(num//8-4)
        assert self.io[ier]&(1<<(num%8)),(num,self.tick,hex(self.io[ier]))
        assert self.sr[128]&1
        self.irqcount[num]+=1
        return super().irq(num)
    def stimulus(self,a,v,name):
        self.stim.append((self.tick,self.n,self.pc,a,self.io[a],v,name))
        self.io[a]=v
    def iord(self,a):
        if self.chipset and self.pulsed:
            # Inputs change only upon repeated polling. No changes to PC or to RAM.
            for addr,mask,pre,name in [(0x3202,2,self.io[0x1602]&32,'SLP_S4#'),(0x3202,1,self.io[0x1605]&4,'SLP_S3#'),(0x1609,4,self.io[0x1605]&1,'I2'),(0x1609,8,self.io[0x1609]&4,'I3'),(0x3203,2,self.io[0x1608]&64,'PLTRST#')]:
                if a==addr and pre and not self.io[a]&mask:
                    self.waits[name]+=1
                    if self.waits[name]==3:self.stimulus(a,self.io[a]|mask,name)
        if 0x1d10<=a<=0x1d21:
            self.scans.append((self.tick,self.n,self.pc,a,self.io[a]))
        return super().iord(a)
    def iowr(self,a,v):
        if 0x1f10<=a<=0x1f13 or a==0x1151:self.timerconf.append((self.tick,self.n,self.pc,a,v))
        if 0x1601<=a<=0x160a and v!=self.io[a]:
            for bit in range(8):
                if (v^self.io[a])&(1<<bit):
                    self.gpioctl.append((self.n,a,bit,self.io[0x1610+(a-0x1601)*8+bit]))
        if a==0x1602 and self.tick>0 and (v&32) and not (self.io[a]&32):self.pulsed=True
        if a==0x200b:self.delay+=1
        if 0x1601<=a<=0x160a and v!=self.io[a]:
            self.changes.append((self.tick,self.n,self.pc,self.r[30]-4,a,self.io[a],v,self.delay))
        if 0x1c00<=a<0x1c40:self.iosmb.append((self.tick,self.n,self.pc,'W',a,v))
        super().iowr(a,v)
    def wr(self,a,z,v):
        if a==0x80410:self.snap.append((self.tick,self.n,self.pc,v))
        super().wr(a,z,v)
    def rd(self,a,z=1,sign=0):
        v=super().rd(a,z,sign)
        if 0xf01c00<=a<0xf01c40:self.iosmb.append((self.tick,self.n,self.pc,'R',a&65535,v))
        if self.pc in (0x124fa,0xbdf0,0xbdfe,0xbe0a,0x360a,0x3616,0x58d8,0x8d30,0x541c):
            self.fw_reads.append((self.tick,self.n,self.pc,self.r[30],a,v))
        if self.pc==0x8d30:self.look.append((self.tick,self.n,a,v))
        return v
    def button(self,down):
        assert self.io[0x1105]&64
        self.stimulus(0x1602,(self.io[0x1602]&~8)|(0 if down else 8),'button')
        self.irq(14)
        self.idle()
    def timers(self,n):
        for i in range(n):
            assert self.io[0x1151]&32
            self.step_timer()
    def start(self):
        self.boot()
        self.timers(60)
        self.button(True)
        self.timers(3)
        self.button(False)
        self.timers(12)
        return self
def report(c):
    print(c.tick,c.n,hex(c.pc),c.snap,c.irqcount,c.stim)
    print('io',c.io[0x1600:0x160b].hex(),c.io[0x1d22:0x1d26].hex(),c.io[0x1100:0x1130].hex(' ',4),c.ram[0x20:0x28].hex(),hex(c.rd(0x81060,4)))
    for t,n,p,l,a,x,v,d in c.changes:
        if t>=60:print(t,n,f'{p:x}/{l:x} {a:x} {x:x}>{v:x}',d)
    print(c.look,c.out,len(c.scans))
if __name__=='__main__':
    from keys import fresh
    c=fresh().start()
    c.host(0xae)
    for key in [(2,0),None]:
        c.scan(key)
        c.timers(12)
    report(c)
