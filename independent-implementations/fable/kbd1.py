# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = boot_s0(); c = b.c
for i in range(18): c.io[0x1D10 + i] = 0xFF
b.run(200000)
print('S0: state', c.ram[0x410], 'IER10 %02x' % c.io[0x112D], 'SDC1R..SDSR', bytes(c.io[0x1D22:0x1D26]).hex())
c.ioseen.clear()
c.iolog = []
col, row = int(sys.argv[1]), int(sys.argv[2])
c.io[0x1D10 + col] &= ~(1 << row)
b.raise_irq(84)
b.run(300000)
c.io[0x1D10 + col] |= (1 << row)
b.raise_irq(84)
b.run(300000)
print('kbc out:', [(a, '%02x' % v) for t, ic, a, v in b.kbc_out])
seen = set()
for ic, pc, k, a, v in c.iolog:
    if 0xF01D00 <= a < 0xF01D40 or 0xF01300 <= a < 0xF01310 or a in (0xF0112C, 0xF0112D):
        key = (pc, k, a, v)
        if key in seen: continue
        seen.add(key)
        print('  ic=%d pc=%05x %s %06x %02x' % (ic, pc, k, a, v))
