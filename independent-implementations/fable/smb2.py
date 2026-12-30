# -*- coding: utf-8 -*-
# Уровень 3: сценарии SMBus. Аргументы: bat=0/1  s0=0/1  [acoff] [acon] [batin]
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smb import *
arg = dict(a.split('=') for a in sys.argv[1:] if '=' in a)
flags = [a for a in sys.argv[1:] if '=' not in a]
bat = arg.get('bat', '0') == '1'
b = Board2(); c = b.c
c.io[0x310F] = 3; c.io[0x3241] = 0x11
b.set_in('B0', 0 if arg.get('ac', '1') == '1' else 1)
b.set_in('C6', 0 if bat else 1)
chg = charger(); devs = {0x09: chg}
batd = battery()
if bat: devs[0x0B] = batd
s = Smb(b, devs)
def phase(name, n):
    n0 = len(s.log); t0 = b.t_ms
    b.run(n)
    print('=== %s: %.0f мс модельного времени, транзакций %d, состояние питания (0x80410) = %d' % (name, b.t_ms - t0, len(s.log) - n0, c.ram[0x410]))
    for l in summary(s, n0, t0): print('  ' + l)
    return n0, t0
phase('старт (сброс EC)', int(arg.get('n0', 600000)))
if arg.get('s0', '0') == '1':
    b.pch = True; n0 = len(s.log); t0 = b.t_ms
    change(b, 'B3', 0)
    for i in range(int(arg.get('n1', 2500000)) // 20000):
        b.run(20000)
        if i == 10: change(b, 'B3', 1)
    print('=== кнопка питания -> S0: %.0f мс, транзакций %d, состояние = %d' % (b.t_ms - t0, len(s.log) - n0, c.ram[0x410]))
    for l in summary(s, n0, t0): print('  ' + l)
for f in flags:
    if f == 'acoff': change(b, 'B0', 1)
    if f == 'acon': change(b, 'B0', 0)
    if f == 'batin': devs[0x0B] = batd; change(b, 'C6', 0)
    if f == 'batout': devs.pop(0x0B, None); change(b, 'C6', 1)
    phase('событие ' + f, int(arg.get('n2', 600000)))
print('регистры зарядника в конце:', {('0x%02X' % k): ('0x%04X' % v) for k, v in sorted(chg.regs.items())})
open('smb_raw_%s.txt' % '_'.join(sys.argv[1:]).replace('=', ''), 'w', encoding='utf-8').write('\n'.join(s.fmt(limit=3000)))
