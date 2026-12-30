# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = kbd_ready(); c = b.c
host_kbc(b, 0x60, True); b.run(60000); host_kbc(b, 0x47, False); b.run(60000)
snap = snapshot(b)
for col, row in ((8, 0), (0, 5), (10, 0)):
    for n in (40000, 300000):
        restore(b, snap); n0 = len(b.kbc_out)
        c.iolog = []
        key(b, col, row, True); b.run(n)
        mk = ['%02x@+%.0fмс' % (v, t - snap['t']) for t, ic, a, v in b.kbc_out[n0:]]; n0 = len(b.kbc_out)
        w = [(hex(pc), hex(a), hex(v)) for ic, pc, k, a, v in c.iolog if k == 'w' and 0xF01300 <= a < 0xF01310]
        key(b, col, row, False); b.run(60000)
        br = ['%02x' % v for t, ic, a, v in b.kbc_out[n0:]]
        print('KSO%d KSI%d удержание %d команд: нажатие %s отпускание %s; записи в KBC при нажатии: %s' % (col, row, n, mk, br, w[:6]))
