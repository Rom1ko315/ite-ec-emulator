# -*- coding: utf-8 -*-
# Перебор входов: какой из них запускает включение (кнопка питания).
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = boot(); c = b.c
s = snapshot(b)
print('boot: icount', c.icount, 't_ms %.0f' % b.t_ms, 'outmask', ['%02x' % x for x in b.outmask[1:11]])
base_ev = len(b.events)
for o in range(1, 11):
    for bit in range(8):
        if b.outmask[o] >> bit & 1: continue
        restore(b, s)
        b.ext[o] ^= 1 << bit
        try:
            b.run(250000)
        except Unknown as ex:
            print(PORTS[o], bit, 'UNKNOWN', ex, hex(c.pc)); c.cache.clear(); continue
        ev = [e[2] for e in b.events[s['nev']:] if 'не выход' not in e[2]]
        if ev or b.kbc_out:
            print('%s%d -> %d: %d событий:' % (PORTS[o], bit, b.ext[o] >> bit & 1, len(ev)), ', '.join(ev[:14]), b.kbc_out[:3])
