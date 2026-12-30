# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = Board2(); c = b.c
N = int(sys.argv[1]) if len(sys.argv)>1 else 2000000
hist = collections.Counter()
try:
    b.run(N)
except Unknown as ex:
    print('UNKNOWN at pc=%x: %s' % (c.pc, ex))
print('icount', c.icount, 'pc=%x' % c.pc, 'halted', c.halted, 'ticks', b.ticks, 't_ms %.1f' % b.t_ms, 'PSW %x' % c.sr[0x80], 'period', b.tick_period_ms())
ev = [e for e in b.events if 'не выход' not in e[2]]
for e in ev[:120]: print('  @%d pc=%x %s' % e)
print('kbc', b.kbc_out[:20])
print('new io:')
for (a,k),(p,n) in sorted(c.ioseen.items()):
    if p not in (0xb784,0x12534,0x125ce,0x1256e,0x1258a,0x125a6,0x1252e,0x125ca,0x125da,0x125e0): print('  %06x %s pc=%05x n=%d' % (a,k,p,n))
