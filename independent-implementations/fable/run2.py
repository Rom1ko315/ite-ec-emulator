# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = Board(); c = b.c
N = int(sys.argv[1]) if len(sys.argv)>1 else 300000
def h_wait(c):
    print('@%d wait_gpio id=%d %s%d level=%d tmo=%d lp=%x' % (c.icount, c.R[0], *pin(c.R[0]), c.R[1], c.R[2], c.R[30]))
c.pchook[0x12a62] = h_wait
try:
    c.run(N)
except Unknown as ex:
    print('UNKNOWN at pc=%x: %s' % (c.pc, ex))
print('icount', c.icount, 'pc=%x' % c.pc, 'sp=%x lp=%x' % (c.R[31], c.R[30]))
for e in b.events[:200]: print('  @%d pc=%x %s' % e)
# стек
sp = c.R[31]
print('stack:', ' '.join('%x' % c.rd(sp + i*4, 4) for i in range(24)))
