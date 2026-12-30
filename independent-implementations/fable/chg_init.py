# -*- coding: utf-8 -*-
# Что прошивка пытается записать в зарядник при старте (вызовы 0x1215E reg,word) и доходит ли это до шины.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smb import *
bat = 'bat=1' in sys.argv
b = Board2(); c = b.c
c.io[0x310F] = 3; c.io[0x3241] = 0x11
b.set_in('B0', 0); b.set_in('C6', 0 if bat else 1)
chg = charger(); devs = {0x09: chg}
if bat: devs[0x0B] = battery()
s = Smb(b, devs)
calls = []
c.pchook[0x1215e] = lambda c: calls.append((c.icount, 'W', c.R[0], c.R[1] & 0xFFFF, c.R[30], len(s.log)))
c.pchook[0x12192] = lambda c: calls.append((c.icount, 'R', c.R[0], 0, c.R[30], len(s.log)))
rets = []
c.pchook[0x12170] = lambda c: rets.append((c.icount, 'ret 129a4 ->', c.R[0]))
c.pchook[0x121f2] = lambda c: calls.append((c.icount, 'INIT 0x121f2', 0, 0, c.R[30], len(s.log)))
ent = []
for a in (0x129a4, 0x4a1c):
    c.pchook[a] = (lambda a: lambda c: ent.append((c.icount, hex(a), [hex(x) for x in c.R[:4]])) if len(ent) < 6 else None)(a)
b.run(200000)
for ic, k, reg, w, lp, nlog in calls[:40]:
    print('ic=%d %s reg=0x%02X word=0x%04X lp=%x (транзакций на шине к этому моменту: %d)' % (ic, k, reg, w, lp, nlog))
print(rets[:12]); print(ent)
print('шина:', len(s.log), 'адаптер Вт (0x8056E)=', c.rd(0x8056E, 2), 'байты 0x805FB/FC (счётчики ошибок):', c.ram[0x5fb], c.ram[0x5fc])
