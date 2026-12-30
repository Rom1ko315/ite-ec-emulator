# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = boot_s0(); c = b.c
print('state 0x80410 =', c.ram[0x410], 'period', b.tick_period_ms(), 'icount', c.icount)
c.ioseen.clear()
b.run(600000)
for (a,k),(p,n) in sorted(c.ioseen.items()):
    print('  %06x %s first pc=%05x n=%d val=%02x' % (a,k,p,n,c.io[a-0xF00000]))
