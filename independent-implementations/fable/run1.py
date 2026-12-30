# -*- coding: utf-8 -*-
import sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import find_ec
from nds import CPU, Unknown
rom = find_ec.read()
c = CPU(rom)
N = int(sys.argv[1]) if len(sys.argv)>1 else 200000
hist = collections.Counter()
last = collections.deque(maxlen=40)
def tr(pc, e):
    last.append(pc)
try:
    done = 0
    while done < N:
        k = c.run(min(50000, N-done), trace=tr)
        done += k
        hist[c.pc & ~0xF] += 1
        if c.halted: print('halted (standby) at %x' % c.pc); break
except Unknown as ex:
    print('UNKNOWN at pc=%x: %s' % (c.pc, ex))
print('icount', c.icount, 'pc=%x' % c.pc, 'sp=%x lp=%x' % (c.R[31], c.R[30]))
print('last pcs:', ' '.join('%x'%p for p in last))
print('unmapped:', [( '%x'%a, k, '%x'%p, n) for (a,k,p),n in list(c.unmapped.items())[:20]])
print('io accesses (addr, kind, first pc, count):')
for (a,k),(p,n) in sorted(c.ioseen.items()):
    print('  %06x %s pc=%05x n=%d' % (a,k,p,n))
print('SR:', {('%03x'%k):('%x'%v) for k,v in c.sr.items()})
