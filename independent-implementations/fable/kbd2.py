# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = boot_s0(); c = b.c
for i in range(18): c.io[0x1D10 + i] = 0xFF
b.run(200000)
print('matrix table ptr [gp+4192]=%x [gp+4184]=%x' % (c.rd(0x80000+4192,4), c.rd(0x80000+4184,4)), 'RAM 80020: %08x' % c.rd(0x80020,4), '8014b', c.ram[0x14b], '800ff %02x' % c.ram[0xff], '80120', c.ram[0x120])
col, row = int(sys.argv[1]), int(sys.argv[2])
c.io[0x1D10 + col] &= ~(1 << row)
b.raise_irq(84)
calls = []
def tr(pc, e):
    t = e[2]
    if t.startswith('jal ') or t.startswith('jral') or t.startswith('ret') or t.startswith('pop25'):
        calls.append((pc, t))
orig_run = c.run
c.run = lambda n, trace=None, stop=None: orig_run(n, trace=tr, stop=stop)
b.run(12000)
depth = 0
for pc, t in calls[:400]:
    if t.startswith('jal') or t.startswith('jral'):
        print('%s%05x: %s' % ('  ' * depth, pc, t)); depth += 1
    else:
        depth = max(0, depth - 1)
print('kbc out:', [(a, '%02x' % v) for t, ic, a, v in b.kbc_out])
