# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smb import *
# сценарий: без устройств на шине — только посмотреть, кого и чем прошивка опрашивает
bat = '--bat' in sys.argv
b = Board2(); c = b.c
c.io[0x310F] = 3; c.io[0x3241] = 0x11
b.set_in('B0', 0)
if bat: b.set_in('C6', 0)
devs = {}
if '--chg' in sys.argv: devs[0x09] = charger()
if bat: devs[0x0B] = battery()
s = Smb(b, devs)
b.run(600000)
print('--- конец старта: t=%.0f мс, транзакций %d' % (b.t_ms, len(s.log)))
if '--s0' in sys.argv:
    b.pch = True
    t_btn = b.t_ms
    change(b, 'B3', 0)
    for i in range(int(sys.argv[1]) // 20000):
        b.run(20000)
        if i == 10: change(b, 'B3', 1)
    print('--- кнопка питания нажата при t=%.0f мс; состояние 0x80410 = %d' % (t_btn, c.ram[0x410]))
else:
    b.run(int(sys.argv[1]))
print('\n'.join(s.fmt(limit=int(sys.argv[2]))))
print('всего транзакций', len(s.log), 't_ms %.0f' % b.t_ms, 'ticks', b.ticks)
cnt = collections.Counter((ch, a7, rw, cm, ok) for t, ic, pc, ch, a7, rw, proto, cm, data, ok in s.log)
for k, n in sorted(cnt.items(), key=lambda x: str(x)): print('  ', k[0], '0x%02X' % k[1], k[2], 'cmd=0x%02X' % k[3], 'ACK' if k[4] else 'NACK', n)
