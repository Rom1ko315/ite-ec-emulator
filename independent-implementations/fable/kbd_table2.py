# -*- coding: utf-8 -*-
# Уровень 2: таблица «KSO, KSI -> байты, записанные прошивкой в KBHIKDOR (0xF01306)», всё ЗАПУСКОМ.
import sys, os, collections, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = kbd_ready(); c = b.c
host_kbc(b, 0x60, True); b.run(60000); host_kbc(b, 0x47, False); b.run(60000)
print('командный байт KBC (RAM 0x80020) = %02x' % c.ram[0x20])
TAB = c.rd(0x80000 + 4192, 4)
print('указатель таблицы матрицы [gp+4192] = 0x%x' % TAB)
res = {}
snap = snapshot(b)
for col in range(16):
    for row in range(8):
        restore(b, snap); n0 = len(b.kbc_out)
        key(b, col, row, True); b.run(40000)
        mk = [v for t, ic, a, v in b.kbc_out[n0:]]; n0 = len(b.kbc_out)
        key(b, col, row, False); b.run(40000)
        br = [v for t, ic, a, v in b.kbc_out[n0:]]
        res[(col, row)] = (mk, br, ROM[TAB + row * 16 + col])
print('KSO KSI | таблица | нажатие -> хосту | отпускание -> хосту')
for (col, row), (mk, br, tb) in sorted(res.items()):
    if mk or br:
        print('%3d %3d |   %02x    | %s | %s' % (col, row, tb, ' '.join('%02x' % x for x in mk), ' '.join('%02x' % x for x in br)))
print('клавиш с выходом:', sum(1 for v in res.values() if v[0] or v[1]), 'из 128; без выхода:', sorted('%d/%d:%02x' % (k[0], k[1], v[2]) for k, v in res.items() if not (v[0] or v[1])))
json.dump({'%d,%d' % k: v for k, v in res.items()}, open('kbd_table2.json', 'w'))
