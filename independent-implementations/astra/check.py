"""Cross-check exported results using only the captured MMIO and the ROM."""
import csv,struct,hashlib,os,sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import find_ec
from pathlib import Path
from collections import Counter
if not __debug__:raise RuntimeError('use Python without -O')
rom=find_ec.read()

def rows(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f))

def checkbus(tag=''):
    # Independently infer offsets from the ROM pointer table. No emulator import.
    mm=rows('mmio'+tag+'.csv')[1:]
    out=rows('smbus'+tag+'.csv')[1:]
    regs=[struct.unpack_from('<11I',rom,0x4f5c+i*44) for i in range(4)]
    io=[(int(n),r,int(a,16),int(v,16)) for t,n,p,r,a,v in mm]
    starts=[(j,n,a,v) for j,(n,r,a,v) in enumerate(io) if r=='W' and a in [g[0] for g in regs] and v&64]
    assert len(starts)==len(out)
    bychannel={}
    for i,(j,n,a,v) in enumerate(starts):
        idx,t,num,pc,ch,ctl,adr,direction,cmd,payload,dt,dn=out[i]
        ctrl,addr,command,status,low,high,block,*_=regs[ord(ch)-65]
        assert a==ctrl and v==int(ctl,16) and int(num)==n
        x=starts[i-1][0]+1 if i else 0
        y=starts[i+1][0] if i+1<len(starts) else len(io)
        writes={a:v for _,r,a,v in io[x:j] if r=='W'}
        reads=[(a,v)for _,r,a,v in io[j+1:y] if r=='R']
        assert writes[addr]==2*int(adr,16)+(direction=='R') and writes[command]==int(cmd,16)
        assert (status,2) in reads
        if ctl=='54':
            count=[v for a,v in reads if a==low][0]
            data=[v for a,v in reads if a==block]
            assert len(data)==count
            data=[count]+data
        else:
            ports=[low,high] if ctl=='4C' else [low]
            data=[writes[port] for port in ports] if direction=='W' else [v for a,v in reads if a in ports]
        assert bytes(data)==bytes.fromhex(payload),(i,payload,data)
        finished=next(num for num,r,a,v in io[j+1:y] if a==status and r=='R' and v==2)
        wire=f'СТАРТ {writes[addr]&254:02X}+W {cmd}'
        if direction=='R':wire+=f' ПОВТОРНЫЙ СТАРТ {writes[addr]:02X}+R'
        wire+=' '+payload+' СТОП'
        bychannel.setdefault(ch,[]).append((idx,int(t),n,finished,wire))
        if i+1<len(starts):
            assert int(dn)==starts[i+1][1]-n and int(dt)==int(out[i+1][1])-int(t)
    if not tag:
        for ch,frames in bychannel.items():
            lines=['Декодирование по MMIO. Адрес на проводе в hex уже содержит бит направления.',
                   'Ответы R смоделированы. Пауза дана от чтения статуса 02 до следующего START на том же канале.',
                   'Единицы — команды эмулятора и число IRQ157. Физический интервал неизвестен.']
            for i,(idx,t,n,fin,wire) in enumerate(frames):
                pause='конец записи'
                if i+1<len(frames):
                    _,t2,n2,_,_=frames[i+1]
                    pause=f'пауза ΔN={n2-fin}, ΔT={t2-t}'
                lines.append(f'#{idx:>3} T={t:3} N={n:7} {wire} | {pause}')
            Path(f'channel_{ch}.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
    print(tag or 'primary',len(starts),'requests independently matched to',len(io),'MMIO operations')

def keys():
    batches=[rows(f'keys_{i:02}_{i+4:02}.csv') for i in range(0,16,4)]
    raw=[r for s in batches for r in s[1:]]
    assert len(raw)==128 and len(set((x,y) for x,y,*_ in raw))==128
    for i,(x,y,addr,val,m,b,m2,b2,n,n2,w,w2) in enumerate(raw):
        assert (int(x),int(y))==divmod(i,8)
        assert int(addr,16)==0x16b58+int(y)*16+int(x)
        assert rom[int(addr,16)]==int(val,16)
        for codes,trace in ((m+' '+b,w),(m2+' '+b2,w2)):
            assert codes.split()==[item.split(':')[1] for item in trace.split()]
    with open('matrix.csv','w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerows([batches[0][0],*raw])
    print('key strokes',len(raw)*2,'make60',sum(bool(r[4])for r in raw),'distinct',len({r[4] for r in raw if r[4]}),'nonzero make20',sum(r[6] not in ('','00')for r in raw))
    print('instructions from snapshots',sum(int(r[8])+int(r[9])for r in raw))
    print('empty',[(x,y,val,b) for x,y,_,val,m,b,*z in raw if not m])
    print('extended',[(x,y,m,b)for x,y,_,val,m,b,*z in raw if len(m)>5])
    return raw

def main():
    checkbus()
    checkbus('_zero')
    raw=keys()
    primary=rows('coverage.csv')[1:]
    assert sum(int(count) for p,count,code,op in primary)==1204230
    assert all(rom[int(p,16):int(p,16)+len(code)//2].hex()==code for p,count,code,op in primary)
    print('coverage checked',len(primary))
    changes=rows('gpio.csv')[1:]
    for t,n,p,l,a,port,bit,level,old,new,control,delay,delta in changes:
        if int(delta)<0:continue
        assert int(a,16)==0xf01601+ord(port)-65
        assert (int(old,16)^int(new,16))==1<<int(bit)
        assert (int(new,16)>>int(bit))&1==int(level)
        assert int(control,16)&192==64
    print('GPIO outputs checked',sum(int(r[-1])>=0 for r in changes))
if __name__=='__main__':main()
