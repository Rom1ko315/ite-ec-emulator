# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = boot(); c = b.c
b.pch = '--nopch' not in sys.argv
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000000
for a in sys.argv[2:]:
    if '=' in a:
        n,v=a.split('='); b.set_in(n,int(v))
tlog = []
orig_w = b._gpdr_w
def gp_w(a, v):
    n0 = len(b.events); orig_w(a, v)
    for e in b.events[n0:]:
        if 'не выход' not in e[2]: tlog.append((b.t_ms, b.ticks, c.icount, e[1], e[2]))
for off in range(1, 14): c.whook[0xF01600 + off] = gp_w
def h_wait(c):
    tlog.append((b.t_ms, b.ticks, c.icount, c.R[30], 'wait_gpio id=%d %s%d level=%d code=0x%x' % (c.R[0], *pin(c.R[0]), c.R[1], c.R[2])))
c.pchook[0x12a62] = h_wait
gets = collections.OrderedDict()
def h_get(c):
    k = (c.R[0], c.R[30])
    if k not in gets: gets[k] = [c.icount, 0]
    gets[k][1] += 1
c.pchook[0x124e4] = h_get
t0 = b.t_ms; tk0 = b.ticks
print('кнопка питания (B3) нажата: t0=%.0f мс' % t0)
change(b, 'B3', 0)
pcs = []
try:
    for i in range(N // 20000):
        b.run(20000); pcs.append(hex(c.pc))
        if i == 10 and '--hold' not in sys.argv: change(b, 'B3', 1); tlog.append((b.t_ms, b.ticks, c.icount, 0, 'кнопка отпущена'))
except Unknown as ex:
    print('UNKNOWN at pc=%x: %s' % (c.pc, ex))
for t, tk, ic, pc, txt in tlog[:150]:
    print('  t=+%8.1f мс тик+%d ic=%d pc=%x %s' % (t - t0, tk - tk0, ic, pc, txt))
print('итог: icount', c.icount, 'pc=%x' % c.pc, 'ticks+%d' % (b.ticks - tk0), 'период тика', b.tick_period_ms(), 'PSW %x' % c.sr[0x80])
print('PC hist:', collections.Counter(pcs[-60:]).most_common(8))
for k, (ic, n) in gets.items():
    print('  get id=%d %s%d lp=%x first@%d n=%d' % (k[0], *pin(k[0]), k[1], ic, n))
print('kbc', b.kbc_out[:10])
sp = c.R[31]
print('stack:', ' '.join('%x' % c.rd(sp + i*4, 4) for i in range(30)))
