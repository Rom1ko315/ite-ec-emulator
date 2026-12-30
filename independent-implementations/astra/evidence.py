"""Recreate reset, power, bus and key evidence from ec.bin. Python 3, no dependencies."""
from keys import fresh,prepare,stroke
from cpu import CPU,rom,Counter,dis,decode,length
import copy,csv,hashlib,sys
from pathlib import Path

def save(path,columns,rows):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(columns.split())
        writer.writerows(rows)

def hx(x):return f'{x:05X}'
def data(s):return ' '.join(f'{v:02X}' for v in s)

def tracebus(c,tag):
    save('mmio'+tag+'.csv','tick N PC RW MMIO value',
         ((t,n,hx(p),r,f'F0{a:04X}',f'{v:02X}') for t,n,p,r,a,v in c.iosmb))
    records=[]
    lines=[]
    for i,(t,n,p,ch,a,b,k,l,h,pec) in enumerate(c.msg):
        assert k in (0x4c,0x48,0x54)
        size=k&28
        seq=[l,h] if size==12 else [l]
        if size==20:
            block=c.blocks[a>>1,b]
            seq=[len(block),*block]
        wire=f'СТАРТ {a&254:02X} W {b:02X}'
        if a&1:wire+=f' ПОВТОРНЫЙ СТАРТ {a:02X} R'
        wire+=' '+data(seq)+' СТОП'
        gap=dn=''
        if i+1<len(c.msg):
            t2,n2=c.msg[i+1][:2]
            gap=t2-t
            dn=n2-n
        records.append([i+1,t,n,hx(p),'ABCD'[ch],f'{k:02X}',f'{a>>1:02X}',('R' if a&1 else 'W'),f'{b:02X}',data(seq),gap,dn])
        pause=f'до следующего запуска ΔT={gap}, ΔN={dn}' if gap!='' else 'конец наблюдения'
        lines.append(f'{i+1:03d} T={t:3d} N={n:7d} {"ABCD"[ch]} ({a>>1:02X})  {wire}  | {pause}')
    save('smbus'+tag+'.csv','id T N PC channel control address7 direction command bytes_next_on_wire deltaT deltaN',records)
    Path('smbus'+tag+'.txt').write_text(
        'Реконструкция по MMIO. На проводе показаны байты в hex, в скобках 7 бит. ACK/NACK опущены.\n'
        'R-данные задаёт модель. ΔT и ΔN между командами START контроллеру, физическая пауза после STOP неизвестна.\n'+'\n'.join(lines)+'\n',encoding='utf-8-sig')
    assert not c.pending
    print(tag or 'primary','requests',len(records),'channels',Counter((row[4],row[6],row[7]) for row in records))
    if not tag:
        for addr,cmd in [(0x17,3),(0x7f,3),(0x75,3),(0x91,0),(0x12,0x12)]:
            print(f'T at {addr:02X} cmd {cmd:02X}',[t for t,n,p,ch,a,b,*rest in c.msg if a==addr and b==cmd])
        print('block payload bytes read',c.hist[0x4c02])

def power(c):
    save('stimulus.csv','T N PC address before after input',
         ((t,n,hx(p),f'F0{a:04X}',f'{x:02X}',f'{y:02X}',name) for t,n,p,a,x,y,name in c.stim))
    save('timer.csv','T N PC address value',((t,n,hx(p),f'F0{a:04X}',f'{v:02X}') for t,n,p,a,v in c.timerconf))
    rows=[]
    t0,n0=c.stim[0][:2]
    ctl={(n,a,b):v for n,a,b,v in c.gpioctl}
    for t,n,p,caller,a,x,y,delay in c.changes:
        for bit in range(8):
            if (x^y)&(1<<bit):
                port=chr(65+a-0x1601)
                v=ctl[n,a,bit]
                rows.append([t,n,hx(p),hx(caller),f'F0{a:04X}',port,bit,(y>>bit)&1,f'{x:02X}',f'{y:02X}',f'{v:02X}',delay,n-n0])
                if n>n0:assert v&192==64
    save('gpio.csv','T N PC caller address port bit level before after GPCR WNCKR N_from_button',rows)
    save('reads.csv','T N PC LP addr value',((t,n,hx(p),hx(lp),f'{a:06X}',f'{v:X}') for t,n,p,lp,a,v in c.fw_reads if t<=90))
    print('state',[(t,n,hx(p),v)for t,n,p,v in c.snap])
    print('GPIO after button',[(r[0],r[5]+str(r[6]),r[7])for r in rows if r[-1]>0])

def singlekey(base):
    disabled,_,_=stroke(base,(2,0))
    assert disabled.look and not disabled.out
    print('KBC disabled',disabled.look,disabled.out)
    c=prepare(copy.deepcopy(base),True)
    empty,m,b=stroke(c,None)
    assert not empty.out
    k,m,b=stroke(c,(2,0),True)
    rows=[]
    for t,n,p,a,v in k.scans:rows.append((n,t,hx(p),'R',f'F0{a:04X}',f'{v:02X}'))
    for t,n,a,v in k.look:rows.append((n,t,'08D30','R',f'{a:06X}',f'{v:02X}'))
    for t,n,p,v in k.out:rows.append((n,t,hx(p),'W','F01306',f'{v:02X}'))
    save('key_trace.csv','N T PC RW address byte',sorted(rows))
    print('KSO2/KSI0',c.n,k.n,m,b,k.look,k.out,'no key',empty.out)
    print('key PCs',[(hx(p),k.hist[p]) for p in (0x4294,0x843c,0x8488,0x84fc,0x85de,0x8d30,0x55be,0x541c)])

def main():
    print('ec.bin SHA256',hashlib.sha256(rom).hexdigest())
    c=fresh()
    first={}
    def milestone(u):
        if u.pc in (0,0x3800,0x389e,0x38ea,0x390e,0xbf94,0x663c,0x3000,0x302a,0x4af2,0x12c3a,0x12b28):
            first.setdefault(u.pc,u.n)
    if not c.run(200000,{0x3036},milestone):raise TimeoutError(hex(c.pc))
    print('first PC, N',[(hx(p),n) for p,n in first.items()])
    print('enter',hx(c.pc),c.n,'distinct',len(c.hist),'SP',hx(c.r[31]),'GP',hx(c.r[29]),'sync',c.sync)
    print('stores/loops',[(hx(p),c.hist[p]) for p in (0x38a2,0x38ea,0x390e,0x88c6)])
    idle=copy.deepcopy(c)
    idle.hist.clear()
    idle.run(10300)
    print('idle branch',idle.n,hx(idle.pc),len(idle.hist),idle.hist[0x3070],idle.sync,'PCs',[(hx(p),v)for p,v in idle.hist.items() if 0x3000<=p<=0x3070])
    assert idle.pc==0x3036 and idle.hist[0x3070]==100
    c.timers(60)
    print('button at',c.n,'WNCKR',c.delay)
    c.button(True)
    c.timers(3)
    c.button(False)
    c.timers(12)
    print('snapshot',c.n,hx(c.pc),c.ram[0x410],hex(c.rd(0x81060,4)))
    singlekey(c)
    c.timers(825)
    print('primary T N PC',c.tick,c.n,hx(c.pc),'distinct',len(c.hist),'irq',c.irqcount,'sync',c.sync)
    print('main',[(hx(p),c.hist[p]) for p in (0x3036,0x303e,0x305a,0x3070,0x448,0x48a,0x45c6)])
    assert sum(c.hist.values())==c.n and c.hist[0x48a]==sum(c.irqcount.values())
    assert all('NotImplemented' not in decode(p) for p in c.hist)
    save('coverage.csv','PC count bytes effect',((hx(p),v,rom[p:p+length(p)].hex(),decode(p)) for p,v in sorted(c.hist.items())))
    tracebus(c,'')
    power(c)

def controls():
    empty=CPU()
    empty.run(130000)
    print('bare zero inputs',empty.n,hx(empty.pc),empty.hist[0x12a6e],list(empty.bus)[-1])
    class BigROM(type(fresh())):
        def rd(self,x,z=1,sign=0):
            if 0<=x<0x20000 and z>1:
                return int.from_bytes(rom[x:x+z],'big',signed=bool(sign))&0xffffffff
            return super().rd(x,z,sign)
    be=BigROM()
    try:be.run(180000,{0x3036})
    except (ValueError,NotImplementedError) as err:print('BE ROM exception',repr(err))
    print('BE ROM',be.n,hx(be.pc),dis(be.pc) if 0<=be.pc<len(rom) else '')
    base=fresh().boot()
    base.timers(60)
    for mode in ('idle','IRQ only','input only','chipset silent','normal'):
        c=copy.deepcopy(base)
        c.chipset=mode!='chipset silent'
        if mode=='IRQ only':c.irq(14);c.idle()
        if mode=='input only':c.io[0x1602]&=~8
        if mode in ('normal','chipset silent'):c.button(True)
        try:c.timers(4)
        except TimeoutError:
            if mode!='chipset silent':raise
            print('polling',c.hist[0x12da6],c.hist[0x12db2], c.hist[0xbdf0])
        print(mode,c.n,c.tick,hx(c.pc),'state',c.ram[0x410],[(t,hex(a),hex(v))for t,n,p,l,a,x,v,d in c.changes if t>=60])
    print('GPOT A-J',data(base.io[0x1671:0x167b]))
    for release in (63,64,70,80,100):
        c=copy.deepcopy(base)
        c.button(True)
        c.timers(release-60)
        c.button(False)
        c.timers(12)
        print('release',release,'B5',[(t,(y>>5)&1) for t,n,p,l,a,x,y,d in c.changes if t>60 and a==0x1602])
    c=fresh()
    c.answers[11,22]=0
    c.start()
    c.timers(25)
    tracebus(c,'_zero')
    print('battery zero status',c.n,c.tick,Counter(hex(b)for t,n,p,ch,a,b,*rest in c.msg if a>>1==11))

if __name__=='__main__':
    if sys.argv[1:]==['controls']:controls()
    else:main()
