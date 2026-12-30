# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = kbd_ready(); c = b.c
host_kbc(b, 0x60, True); b.run(60000); host_kbc(b, 0x47, False); b.run(60000)
cnt = collections.Counter()
for a in (0x55e4, 0x55f8, 0x5604, 0x561a, 0x5622, 0x5626, 0x562c, 0x53c8, 0x55ac, 0x7fba, 0x7f58, 0x8ca6, 0x8bea, 0x8942, 0x8de4):
    c.pchook[a] = (lambda a: (lambda c: cnt.update([a]) or (a in (0x5626, 0x7fba, 0x53c8, 0x8ca6) and print('  pc=%x r0=%x r1=%x lp=%x' % (a, c.R[0], c.R[1], c.R[30])))))(a)
c.iolog = []
key(b, 3, 2, True); b.run(100000)
print({hex(k): v for k, v in cnt.items()})
for ic, pc, k, a, v in c.iolog:
    if 0xF01300 <= a < 0xF01310 and (k == 'w'): print('  ic=%d pc=%05x %s %06x %02x' % (ic, pc, k, a, v))
print('buf state: RAM 80020..', bytes(c.ram[0x20:0x30]).hex(), '8014b', c.ram[0x14b])
