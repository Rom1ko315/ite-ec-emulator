# -*- coding: utf-8 -*-
# Уровень 4: кнопка нажата, а сигнал готовности питания не пришёл. Аргументы: ножка=уровень ... [--nopch] [n=...]
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
from smb import Smb, charger, battery
_smb = {}
def _extra(bb):
    if '--smb' in sys.argv: _smb['s'] = Smb(bb, {0x09: charger()})
b = boot(extra=_extra); c = b.c
b.pch = '--nopch' not in sys.argv
N = 6000000
for a in sys.argv[1:]:
    if a.startswith('n='): N = int(a[2:])
    elif '=' in a:
        n, v = a.split('='); b.set_in(n, int(v))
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
codes = []
def h_code(c):
    if not codes or codes[-1][1] != c.R[0]: codes.append((b.t_ms, c.R[0], c.R[30]))
c.pchook[0xe1de] = h_code
wd = collections.Counter()
def wdw(a, v):
    c.io[a - 0xF00000] = v; wd[(a, v, c.pc)] += 1
for a in range(0xF01F00, 0xF01F10): c.whook[a] = wdw
def pwmw(a, v):
    if c.io[a - 0xF00000] != v: tlog.append((b.t_ms, b.ticks, c.icount, c.pc, 'PWM %06x: %02x -> %02x' % (a, c.io[a - 0xF00000], v)))
    c.io[a - 0xF00000] = v
for a in range(0xF01800, 0xF01860): c.whook[a] = pwmw
t0 = b.t_ms; tk0 = b.ticks
change(b, 'B3', 0)
pcs = collections.Counter()
try:
    for i in range(N // 20000):
        b.run(20000); pcs[c.pc & ~0x3f] += 1
        if i == 10: change(b, 'B3', 1); tlog.append((b.t_ms, b.ticks, c.icount, 0, 'кнопка отпущена'))
        if '--hold2' in sys.argv and i == N // 40000: change(b, 'B3', 0); tlog.append((b.t_ms, b.ticks, c.icount, 0, 'кнопка нажата снова и удерживается'))
        if '--acoff2' in sys.argv and i == N // 40000: change(b, 'B0', 1); tlog.append((b.t_ms, b.ticks, c.icount, 0, 'блок питания отключён'))
except Unknown as ex:
    print('UNKNOWN at pc=%x: %s' % (c.pc, ex))
for t, tk, ic, pc, txt in tlog[:120]:
    print('  t=+%9.1f мс ic=%d pc=%x %s' % (t - t0, ic, pc, txt))
if len(tlog) > 120: print('  ... всего событий', len(tlog))
print('коды этапов (0xe1de):', [('+%.0f мс' % (t - t0), hex(v), hex(lp)) for t, v, lp in codes[:30]])
print('итог: +%.0f мс, icount %d, pc=%x, состояние 0x80410=%d, период тика %s, PSW %x' % (b.t_ms - t0, c.icount, c.pc, c.ram[0x410], b.tick_period_ms(), c.sr[0x80]))
print('где крутится:', [(hex(k), v) for k, v in pcs.most_common(6)])
print('записи сторожевого таймера 0xF01F0x:', [('%06x=%02x pc=%x' % k, n) for k, n in wd.items()])
print('выходы в конце:', ' '.join('%s%d=%d' % (PORTS[o], bit, b.lat[o] >> bit & 1) for o in range(1, 11) for bit in range(8) if b.outmask[o] >> bit & 1))
sp = c.R[31]
print('stack:', ' '.join('%x' % c.rd(sp + i*4, 4) for i in range(24)))
