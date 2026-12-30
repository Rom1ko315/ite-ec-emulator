# -*- coding: utf-8 -*-
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *
b = kbd_ready(); c = b.c
print('после 0xAE: RAM 80020 = %02x' % c.ram[0x20], 'kbc', [(a, '%02x' % v) for t, ic, a, v in b.kbc_out])
if len(sys.argv) > 3:
    host_kbc(b, 0x60, True); b.run(60000); host_kbc(b, int(sys.argv[3], 16), False); b.run(60000)
    print('после 0x60/%s: RAM 80020 = %02x' % (sys.argv[3], c.ram[0x20]), 'kbc', [(a, '%02x' % v) for t, ic, a, v in b.kbc_out])
col, row = int(sys.argv[1]), int(sys.argv[2])
n0 = len(b.kbc_out)
key(b, col, row, True); b.run(200000)
print('нажатие :', ['%02x' % v for t, ic, a, v in b.kbc_out[n0:]]); n0 = len(b.kbc_out)
key(b, col, row, False); b.run(200000)
print('отпускание:', ['%02x' % v for t, ic, a, v in b.kbc_out[n0:]])
