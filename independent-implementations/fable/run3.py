# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = Board(log_gpio=False); c = b.c
c.iolog = []
c.run(300000)
print('icount', c.icount, 'pc=%x' % c.pc, 'halted', c.halted)
seen=set()
for ic, pc, k, a, v in c.iolog:
    if 0xF01600 <= a < 0xF01700 or 0xF01200<=a<0xF01300: continue
    key=(pc,k,a,v)
    if key in seen: continue
    seen.add(key)
    print('@%-6d pc=%05x %s %06x %02x' % (ic, pc, k, a, v))
