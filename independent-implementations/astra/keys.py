"""Run one matrix cell at a time from the same emulated, booted controller."""
import csv,sys,copy,time
from collections import Counter
from rig import Rig
from cpu import rom

def fresh():
    c=Rig()
    c.latch=True
    c.answers[11,0x16]=0x80
    return c

def output(c,start=0):
    return ' '.join(f'{v:02X}' for t,n,p,v in c.out[start:])

def stroke(base,key,trace=False):
    c=copy.copy(base)
    # Copy all mutable state, excluding old logs.
    for name,value in vars(base).items():
        if isinstance(value,(bytearray,dict,list)) or hasattr(value,'maxlen'):
            setattr(c,name,value.copy())
    c.trace=trace
    c.bus.clear()
    c.last.clear()
    c.hist.clear()
    c.scans.clear()
    c.fw_reads.clear()
    c.iosmb.clear()
    assert not c.out and not c.look and not c.pending
    c.scan(key)
    c.timers(12)
    make=output(c)
    num=len(c.out)
    c.scan(None)
    c.timers(12)
    release=output(c,num)
    assert c.r[31]==base.r[31] and c.pc==base.pc
    return c,make,release

def prepare(c,translation):
    if not translation:
        c.host(0x60)
        c.host(0x20,False)
    c.host(0xae)
    assert c.ram[0x20]==(0x60 if translation else 0x20)
    assert c.io[0x1d22]&0x80 and c.ram[0x181]==0
    return c

def run(lo,hi):
    start=time.monotonic()
    c=fresh().start()
    d=prepare(copy.deepcopy(c),False)
    c=prepare(c,True)
    base=c.rd(0x81060,4)
    print('snapshot',c.n,d.n,'matrix',hex(base))
    with open(f'keys_{lo:02}_{hi:02}.csv','w',encoding='utf-8',newline='') as f:
        out=csv.writer(f)
        out.writerow('KSO KSI ROM raw make60 break60 make20 break20 instructions60 instructions20 writes60 writes20'.split())
        for col in range(lo,hi):
            for row in range(8):
                ret=[col,row]
                results=[]
                for b in (c,d):
                    k=(col,row)
                    a,make,release=stroke(b,k)
                    assert any(x==0x1d10+col and v==255^(1<<row) for t,n,p,x,v in a.scans)
                    assert a.look and all(x==base+row*16+col and rom[x]==v for t,n,x,v in a.look)
                    assert all(p==0x541c for t,n,p,v in a.out)
                    results.append((make,release,a.n-b.n,' '.join(f'{n}:{v:02X}' for t,n,p,v in a.out)))
                x=a.look[0][2]
                out.writerow(ret+[f'{x:05X}',f'{rom[x]:02X}',*results[0][:2],*results[1][:2],results[0][2],results[1][2],results[0][3],results[1][3]])
            print(col,round(time.monotonic()-start,2),flush=True)
if __name__=='__main__':run(*map(int,sys.argv[1:]))
