# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = Board2(); c = b.c
c.io[0x3241] = 0x11  # VW 0x41: SUS_WARN# = 1, valid
c.io[0x310F] = 3   # eSPI: канал VW включён и готов (так ответил бы PCH)
N = int(sys.argv[1]) if len(sys.argv)>1 else 2000000
for a in sys.argv[2:]:
    n,v=a.split('='); b.set_in(n,int(v))
gets = collections.OrderedDict()
def h_wait(c):
    print('@%d t=%.0fms wait_gpio id=%d %s%d level=%d tmo=%d lp=%x' % (c.icount, b.t_ms, c.R[0], *pin(c.R[0]), c.R[1], c.R[2], c.R[30]))
def h_get(c):
    k = (c.R[0], c.R[30])
    if k not in gets: gets[k] = [c.icount, 0]
    gets[k][1] += 1
def h_set(c):
    k = ('set', c.R[0], c.R[1], c.R[30])
    if k not in gets: gets[k] = [c.icount, 0]
    gets[k][1] += 1
c.pchook[0x12a62] = h_wait
c.pchook[0x124e4] = h_get
c.pchook[0x12508] = h_set
pcs=[]
try:
    for _ in range(N//20000):
        b.run(20000); pcs.append(hex(c.pc))
except Unknown as ex:
    print('UNKNOWN at pc=%x: %s' % (c.pc, ex))
print('icount', c.icount, 'pc=%x' % c.pc, 'halted', c.halted, 'ticks', b.ticks, 't_ms %.1f' % b.t_ms, 'PSW %x' % c.sr[0x80], 'period', b.tick_period_ms())
for k,(ic,n) in gets.items():
    if k[0]=='set': print('  set id=%d %s%d =%d lp=%x first@%d n=%d' % (k[1], *pin(k[1]), k[2], k[3], ic, n))
    else: print('  get id=%d %s%d lp=%x first@%d n=%d' % (k[0], *pin(k[0]), k[1], ic, n))
ev=[e for e in b.events if 'не выход' not in e[2]]
for e in ev[13:80]: print('  @%d pc=%x %s' % e)
print('kbc',b.kbc_out[:10])
print('PC hist:', collections.Counter(pcs).most_common(12))
sp = c.R[31]
print('stack:', ' '.join('%x' % c.rd(sp + i*4, 4) for i in range(40)))
print('IO с большим числом обращений:')
for (a,k),(p,n) in sorted(c.ioseen.items()):
    if n >= 50: print('  %06x %s first pc=%05x n=%d' % (a,k,p,n))
print('RAM state: 80580..', bytes(c.ram[0x580:0x590]).hex(), ' 80400..', bytes(c.ram[0x400:0x420]).hex())
