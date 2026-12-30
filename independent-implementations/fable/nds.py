# -*- coding: utf-8 -*-
"""Маленький эмулятор Andes NDS32 (V3m, big-endian) для прошивки ITE EC.
Декодирование — по include/opcode/nds32.h и opcodes/nds32-asm.c из binutils."""
import struct, collections

M32 = 0xFFFFFFFF
R45 = list(range(12)) + [16, 17, 18, 19]
RN = ['r%d' % i for i in range(28)] + ['fp', 'gp', 'lp', 'sp']
RN[15] = 'ta'


def sx(v, b):
    v &= (1 << b) - 1
    return v - (1 << b) if v >> (b - 1) else v


def s32(v):
    v &= M32
    return v - (1 << 32) if v >> 31 else v


class Unknown(Exception):
    pass


class CPU:
    def __init__(self, rom, ram_base=0x80000, ram_size=0x10000):
        self.rom = bytearray(rom)
        self.ram_base = ram_base
        self.ram = bytearray(ram_size)
        self.ram_size = ram_size
        self.io = bytearray(0x10000)        # 0xF00000..0xF0FFFF
        self.R = [0] * 32
        self.pc = 0
        self.sr = collections.defaultdict(int)
        self.sr[0x80] = 0x0000000A  # PSW: BE, INTL=1? (GIE=0)
        self.usr = collections.defaultdict(int)
        self.cache = {}
        self.icount = 0
        self.rhook = {}   # addr -> f(addr) -> byte
        self.whook = {}   # addr -> f(addr, val)
        self.iolog = None  # list of (icount, pc, 'r'/'w', addr, val)
        self.ioseen = {}
        self.other = {}
        self.unmapped = collections.Counter()
        self.pchook = {}
        self.halted = False
        self.wwatch = None

    # ---------------- память ----------------
    def r8(self, a):
        a &= M32
        if a < 0x80000:
            return self.rom[a] if a < len(self.rom) else 0xFF
        o = a - self.ram_base
        if 0 <= o < self.ram_size:
            return self.ram[o]
        if 0xF00000 <= a < 0xF10000:
            h = self.rhook.get(a)
            v = h(a) if h else self.io[a - 0xF00000]
            k = (a, 'r')
            if k not in self.ioseen:
                self.ioseen[k] = [self.pc, 0]
            self.ioseen[k][1] += 1
            if self.iolog is not None:
                self.iolog.append((self.icount, self.pc, 'r', a, v))
            return v & 0xFF
        self.unmapped[(a & ~0xFF, 'r', self.pc)] += 1
        return self.other.get(a, 0)

    def w8(self, a, v):
        a &= M32
        v &= 0xFF
        o = a - self.ram_base
        if 0 <= o < self.ram_size:
            self.ram[o] = v
            if self.wwatch and a in self.wwatch:
                self.wwatch[a](a, v)
            return
        if 0xF00000 <= a < 0xF10000:
            k = (a, 'w')
            if k not in self.ioseen:
                self.ioseen[k] = [self.pc, 0]
            self.ioseen[k][1] += 1
            if self.iolog is not None:
                self.iolog.append((self.icount, self.pc, 'w', a, v))
            h = self.whook.get(a)
            if h:
                h(a, v)
            else:
                self.io[a - 0xF00000] = v
            return
        self.unmapped[(a & ~0xFF, 'w', self.pc)] += 1
        self.other[a] = v

    def rd(self, a, n):
        v = 0
        for i in range(n):
            v |= self.r8(a + i) << (8 * i)
        return v

    def wr(self, a, n, v):
        for i in range(n):
            self.w8(a + i, v >> (8 * i))

    # ---------------- декодер ----------------
    def fetch(self, pc):
        w = (self.r8(pc) << 8) | self.r8(pc + 1)
        if w & 0x8000:
            return w, 2
        return (w << 16) | (self.r8(pc + 2) << 8) | self.r8(pc + 3), 4

    def decode(self, pc):
        insn, ln = self.fetch(pc)
        if ln == 2:
            f, t = self.dec16(pc, insn)
        else:
            f, t = self.dec32(pc, insn)
        return f, ln, t

    def lsmw(self, rb, ra, re, en4, load, aft, dec, mod, zb=False):
        R = self.R
        regs = []
        if not (rb == 31 and re == 31):
            regs = list(range(rb, re + 1))
        if en4 & 8: regs.append(28)
        if en4 & 4: regs.append(29)
        if en4 & 2: regs.append(30)
        if en4 & 1: regs.append(31)
        n = len(regs)
        base = R[ra]
        if dec:
            start = base - 4 * n if aft else base - 4 * n + 4
            nb = base - 4 * n
        else:
            start = base + 4 if aft else base
            nb = base + 4 * n
        a = start & M32
        vals = [R[r] for r in regs]
        for i, r in enumerate(regs):
            if load:
                R[r] = self.rd(a, 4)
            else:
                self.wr(a, 4, vals[i])
            a += 4
        if mod and not (load and ra in regs):
            R[ra] = nb & M32
        elif mod:
            R[ra] = nb & M32 if ra not in regs else R[ra]

    def dec32(self, pc, insn):
        R = self.R
        op = (insn >> 25) & 0x3F
        rt = (insn >> 20) & 31
        ra = (insn >> 15) & 31
        rb = (insn >> 10) & 31
        rd5 = (insn >> 5) & 31
        sub5 = insn & 31
        i15s = sx(insn, 15)
        i15u = insn & 0x7FFF
        rd, wr = self.rd, self.wr
        T, A, B = RN[rt], RN[ra], RN[rb]
        if op < 0x18 and op not in (3, 7, 11, 15, 0x12, 0x13, 0x16, 0x17):
            size = 1 << (op & 3)
            imm = i15s * size
            bi = bool(op & 4)
            store = (op & 0x18) == 8
            signed = (op & 0x10) != 0
            nm = ('s' if store else 'l') + 'bhw'[op & 3] + ('s' if signed else '') + 'i' + ('.bi' if bi else '')
            txt = '%s %s,[%s%+d]' % (nm, T, A, imm)
            if store:
                if bi:
                    def f():
                        wr(R[ra], size, R[rt]); R[ra] = (R[ra] + imm) & M32
                else:
                    def f():
                        wr((R[ra] + imm) & M32, size, R[rt])
            else:
                bits = size * 8
                if bi:
                    def f():
                        v = rd(R[ra], size); R[ra] = (R[ra] + imm) & M32
                        R[rt] = (sx(v, bits) & M32) if signed else v
                else:
                    def f():
                        v = rd((R[ra] + imm) & M32, size)
                        R[rt] = (sx(v, bits) & M32) if signed else v
            return f, txt
        if op == 0x17:  # LBGP
            imm = sx(insn, 19)
            signed = (insn >> 19) & 1
            def f():
                v = rd((R[29] + imm) & M32, 1)
                R[rt] = (sx(v, 8) & M32) if signed else v
            return f, 'lb%si.gp %s,[gp%+d]' % ('s' if signed else '', T, imm)
        if op == 0x1F:  # SBGP
            imm = sx(insn, 19)
            if (insn >> 19) & 1:
                def f():
                    R[rt] = (R[29] + imm) & M32
                return f, 'addi.gp %s,%d' % (T, imm)
            def f():
                wr((R[29] + imm) & M32, 1, R[rt])
            return f, 'sbi.gp %s,[gp%+d]' % (T, imm)
        if op == 0x1E:  # HWGP
            s = (insn >> 17) & 7
            if s < 6:
                imm = sx(insn, 18) * 2
                if s < 2:
                    def f(): R[rt] = rd((R[29] + imm) & M32, 2)
                    return f, 'lhi.gp %s,[gp%+d]' % (T, imm)
                if s < 4:
                    def f(): R[rt] = sx(rd((R[29] + imm) & M32, 2), 16) & M32
                    return f, 'lhsi.gp %s,[gp%+d]' % (T, imm)
                def f(): wr((R[29] + imm) & M32, 2, R[rt])
                return f, 'shi.gp %s,[gp%+d]' % (T, imm)
            imm = sx(insn, 17) * 4
            if s == 6:
                def f(): R[rt] = rd((R[29] + imm) & M32, 4)
                return f, 'lwi.gp %s,[gp%+d]' % (T, imm)
            def f(): wr((R[29] + imm) & M32, 4, R[rt])
            return f, 'swi.gp %s,[gp%+d]' % (T, imm)
        if op == 0x1C:  # MEM
            s = insn & 0xFF
            sv = (insn >> 8) & 3
            names = {0: 'lb', 1: 'lh', 2: 'lw', 4: 'lb.bi', 5: 'lh.bi', 6: 'lw.bi', 8: 'sb', 9: 'sh', 10: 'sw',
                     12: 'sb.bi', 13: 'sh.bi', 14: 'sw.bi', 0x10: 'lbs', 0x11: 'lhs', 0x14: 'lbs.bi', 0x15: 'lhs.bi'}
            if s not in names:
                raise Unknown('MEM sub %x' % s)
            size = 1 << (s & 3)
            bi = bool(s & 4)
            store = bool(s & 8)
            signed = bool(s & 0x10)
            bits = size * 8
            txt = '%s %s,[%s+(%s<<%d)]' % (names[s], T, A, B, sv)
            if store:
                if bi:
                    def f():
                        wr(R[ra], size, R[rt]); R[ra] = (R[ra] + (R[rb] << sv)) & M32
                else:
                    def f():
                        wr((R[ra] + (R[rb] << sv)) & M32, size, R[rt])
            else:
                if bi:
                    def f():
                        v = rd(R[ra], size); R[ra] = (R[ra] + (R[rb] << sv)) & M32
                        R[rt] = (sx(v, bits) & M32) if signed else v
                else:
                    def f():
                        v = rd((R[ra] + (R[rb] << sv)) & M32, size)
                        R[rt] = (sx(v, bits) & M32) if signed else v
            return f, txt
        if op == 0x1D:  # LSMW
            en4 = (insn >> 6) & 15
            store = (insn >> 5) & 1
            aft = (insn >> 4) & 1
            dec = (insn >> 3) & 1
            mod = (insn >> 2) & 1
            kind = insn & 3
            if kind not in (0,):
                raise Unknown('LSMW kind %d' % kind)
            def f():
                self.lsmw(rt, ra, rb, en4, not store, aft, dec, mod)
            return f, '%s.%s%s%s %s,[%s],%s,#%x' % ('smw' if store else 'lmw', 'ba'[aft], 'id'[dec], 'm' if mod else '', T, A, B, en4)
        if op == 0x20:  # ALU1
            sh = rd5
            s = sub5
            if s <= 4 or s in (0x15, 0x1C, 0x1D, 0x1E, 0x1F):
                right = s >= 0x15
                o = {0: '+', 1: '-', 2: '&', 3: '^', 4: '|', 0x15: '|', 0x1C: '+', 0x1D: '-', 0x1E: '&', 0x1F: '^'}[s]
                nm = {'+': 'add', '-': 'sub', '&': 'and', '^': 'xor', '|': 'or'}[o]
                if right:
                    g = lambda: R[rb] >> sh
                else:
                    g = lambda: (R[rb] << sh) & M32
                if o == '+':
                    def f(): R[rt] = (R[ra] + g()) & M32
                elif o == '-':
                    def f(): R[rt] = (R[ra] - g()) & M32
                elif o == '&':
                    def f(): R[rt] = R[ra] & g()
                elif o == '^':
                    def f(): R[rt] = R[ra] ^ g()
                else:
                    def f(): R[rt] = R[ra] | g()
                if sh:
                    return f, '%s_%s %s,%s,%s,#%d' % (nm, 'srli' if right else 'slli', T, A, B, sh)
                return f, '%s %s,%s,%s' % (nm, T, A, B)
            if s == 5:
                def f(): R[rt] = ~(R[ra] | R[rb]) & M32
                return f, 'nor %s,%s,%s' % (T, A, B)
            if s == 6:
                def f(): R[rt] = 1 if R[ra] < R[rb] else 0
                return f, 'slt %s,%s,%s' % (T, A, B)
            if s == 7:
                def f(): R[rt] = 1 if s32(R[ra]) < s32(R[rb]) else 0
                return f, 'slts %s,%s,%s' % (T, A, B)
            if s == 8:
                def f(): R[rt] = (R[ra] << rb) & M32
                return f, ('slli %s,%s,#%d' % (T, A, rb)) if insn != 0x40000008 else 'nop'
            if s == 9:
                def f(): R[rt] = R[ra] >> rb
                return f, 'srli %s,%s,#%d' % (T, A, rb)
            if s == 10:
                def f(): R[rt] = (s32(R[ra]) >> rb) & M32
                return f, 'srai %s,%s,#%d' % (T, A, rb)
            if s == 11:
                def f(): R[rt] = ((R[ra] >> rb) | (R[ra] << (32 - rb))) & M32
                return f, 'rotri %s,%s,#%d' % (T, A, rb)
            if s == 12:
                def f(): R[rt] = (R[ra] << (R[rb] & 31)) & M32
                return f, 'sll %s,%s,%s' % (T, A, B)
            if s == 13:
                def f(): R[rt] = R[ra] >> (R[rb] & 31)
                return f, 'srl %s,%s,%s' % (T, A, B)
            if s == 14:
                def f(): R[rt] = (s32(R[ra]) >> (R[rb] & 31)) & M32
                return f, 'sra %s,%s,%s' % (T, A, B)
            if s == 15:
                def f():
                    n = R[rb] & 31
                    R[rt] = ((R[ra] >> n) | (R[ra] << (32 - n))) & M32
                return f, 'rotr %s,%s,%s' % (T, A, B)
            if s == 16:
                def f(): R[rt] = sx(R[ra], 8) & M32
                return f, 'seb %s,%s' % (T, A)
            if s == 17:
                def f(): R[rt] = sx(R[ra], 16) & M32
                return f, 'seh %s,%s' % (T, A)
            if s == 18:
                def f(): R[rt] = R[ra] & ~R[rb] & M32
                return f, 'bitc %s,%s,%s' % (T, A, B)
            if s == 19:
                def f(): R[rt] = R[ra] & 0xFFFF
                return f, 'zeh %s,%s' % (T, A)
            if s == 20:
                def f():
                    v = R[ra]
                    R[rt] = ((v & 0xFF00FF00) >> 8) | ((v & 0x00FF00FF) << 8)
                return f, 'wsbh %s,%s' % (T, A)
            if s in (22, 23):
                signed = s == 22
                def f():
                    a, b = R[ra], R[rb]
                    if b == 0:
                        raise Unknown('div by zero at %x' % pc)
                    if signed:
                        a, b = s32(a), s32(b)
                        q = abs(a) // abs(b)
                        if (a < 0) != (b < 0): q = -q
                        r = a - q * b
                    else:
                        q, r = a // b, a % b
                    R[rt] = q & M32
                    if rd5 != rt:
                        R[rd5] = r & M32
                return f, '%s %s,%s,%s,%s' % ('divsr' if signed else 'divr', T, RN[rd5], A, B)
            if s == 26:
                def f():
                    if R[rb] == 0: R[rt] = R[ra]
                return f, 'cmovz %s,%s,%s' % (T, A, B)
            if s == 27:
                def f():
                    if R[rb] != 0: R[rt] = R[ra]
                return f, 'cmovn %s,%s,%s' % (T, A, B)
            raise Unknown('ALU1 sub %x' % s)
        if op == 0x21:  # ALU2
            s = insn & 0x3F
            grp = (insn >> 6) & 15
            usr = self.usr
            if grp == 0:
                if s == 0:
                    def f(): R[rt] = max(s32(R[ra]), s32(R[rb])) & M32
                    return f, 'max %s,%s,%s' % (T, A, B)
                if s == 1:
                    def f(): R[rt] = min(s32(R[ra]), s32(R[rb])) & M32
                    return f, 'min %s,%s,%s' % (T, A, B)
                if s == 2:
                    def f(): R[rt] = ((s32(R[ra]) + s32(R[rb]) + 1) >> 1) & M32
                    return f, 'ave %s,%s,%s' % (T, A, B)
                if s == 3:
                    def f(): R[rt] = abs(s32(R[ra])) & M32
                    return f, 'abs %s,%s' % (T, A)
                if s == 6:
                    def f():
                        v = R[ra]; n = 0
                        while n < 32 and (v >> (31 - n)) & 1: n += 1
                        R[rt] = n
                    return f, 'clo %s,%s' % (T, A)
                if s == 7:
                    def f(): R[rt] = 32 - R[ra].bit_length()
                    return f, 'clz %s,%s' % (T, A)
                if s == 8:
                    def f(): R[rt] = R[ra] | (1 << rb)
                    return f, 'bset %s,%s,#%d' % (T, A, rb)
                if s == 9:
                    def f(): R[rt] = R[ra] & ~(1 << rb) & M32
                    return f, 'bclr %s,%s,#%d' % (T, A, rb)
                if s == 10:
                    def f(): R[rt] = R[ra] ^ (1 << rb)
                    return f, 'btgl %s,%s,#%d' % (T, A, rb)
                if s == 11:
                    def f(): R[rt] = (R[ra] >> rb) & 1
                    return f, 'btst %s,%s,#%d' % (T, A, rb)
                if s == 0x24:
                    def f(): R[rt] = (R[ra] * R[rb]) & M32
                    return f, 'mul %s,%s,%s' % (T, A, B)
                dt = (insn >> 21) & 1
                if s in (0x28, 0x29, 0x31):
                    signed = s == 0x28
                    def f():
                        a, b = R[ra], R[rb]
                        if signed: a, b = s32(a), s32(b)
                        p = (a * b) & 0xFFFFFFFFFFFFFFFF
                        usr[('lo', dt)] = p & M32
                        if s != 0x31:
                            usr[('hi', dt)] = p >> 32
                    return f, '%s d%d,%s,%s' % ({0x28: 'mults64', 0x29: 'mult64', 0x31: 'mult32'}[s], dt, A, B)
                if s in (0x2E, 0x2F):
                    signed = s == 0x2E
                    def f():
                        a, b = R[ra], R[rb]
                        if b == 0:
                            raise Unknown('div by zero at %x' % pc)
                        if signed:
                            a, b = s32(a), s32(b)
                            q = abs(a) // abs(b)
                            if (a < 0) != (b < 0): q = -q
                            r = a - q * b
                        else:
                            q, r = a // b, a % b
                        usr[('lo', dt)] = q & M32
                        usr[('hi', dt)] = r & M32
                    return f, '%s d%d,%s,%s' % ('divs' if signed else 'div', dt, A, B)
                if s in (0x20, 0x21):
                    idx = (insn >> 10) & 0x3FF
                    u, g = (insn >> 15) & 31, (insn >> 10) & 31
                    if g == 0 and u < 4:
                        key = ('lo' if (u & 1) == 0 else 'hi', u >> 1)
                    else:
                        key = ('usr', u, g)
                    if s == 0x20:
                        if g == 0 and u == 31:
                            def f(): R[rt] = pc
                        else:
                            def f(): R[rt] = usr[key]
                        return f, 'mfusr %s,%s' % (T, key)
                    def f(): usr[key] = R[rt]
                    return f, 'mtusr %s,%s' % (T, key)
            if grp == 1:
                if s == 0x33:
                    def f(): R[rt] = (R[rt] + R[ra] * R[rb]) & M32
                    return f, 'maddr32 %s,%s,%s' % (T, A, B)
                if s == 0x35:
                    def f(): R[rt] = (R[rt] - R[ra] * R[rb]) & M32
                    return f, 'msubr32 %s,%s,%s' % (T, A, B)
                if s in (0x28, 0x29):
                    signed = s == 0x28
                    def f():
                        a, b = R[ra], R[rb]
                        if signed: a, b = s32(a), s32(b)
                        p = (a * b) & 0xFFFFFFFFFFFFFFFF
                        # little-endian: rt = младшее слово, rt+1 = старшее
                        R[rt & ~1] = p & M32
                        R[rt | 1] = p >> 32
                    return f, '%s %s,%s,%s' % ('mulsr64' if signed else 'mulr64', T, A, B)
            raise Unknown('ALU2 grp %d sub %x' % (grp, s))
        if op == 0x22:
            imm = sx(insn, 20) & M32
            def f(): R[rt] = imm
            return f, 'movi %s,#0x%x' % (T, imm)
        if op == 0x23:
            imm = (insn & 0xFFFFF) << 12
            def f(): R[rt] = imm
            return f, 'sethi %s,#0x%x' % (T, imm >> 12)
        if op == 0x24:
            tgt = (pc + sx(insn, 24) * 2) & M32
            if (insn >> 24) & 1:
                def f():
                    R[30] = pc + 4
                    return tgt
                return f, 'jal 0x%x' % tgt
            return (lambda: tgt), 'j 0x%x' % tgt
        if op == 0x25:
            s = insn & 31
            if s == 0:
                return (lambda: R[rb] & ~1), ('ret %s' if (insn >> 5) & 1 else 'jr %s') % B
            if s == 1:
                def f():
                    t = R[rb] & ~1
                    R[rt] = pc + 4
                    return t
                return f, 'jral %s,%s' % (T, B)
            if s == 2:
                def f():
                    if R[rb]: return R[rb] & ~1
                return f, 'jrnez %s' % B
            if s == 3:
                def f():
                    if R[rb]:
                        t = R[rb] & ~1
                        R[rt] = pc + 4
                        return t
                return f, 'jralnez %s,%s' % (T, B)
            raise Unknown('JREG %x' % s)
        if op == 0x26:
            tgt = (pc + sx(insn, 14) * 2) & M32
            if (insn >> 14) & 1:
                def f():
                    if R[rt] != R[ra]: return tgt
                return f, 'bne %s,%s,0x%x' % (T, A, tgt)
            def f():
                if R[rt] == R[ra]: return tgt
            return f, 'beq %s,%s,0x%x' % (T, A, tgt)
        if op == 0x27:
            s = (insn >> 16) & 15
            tgt = (pc + sx(insn, 16) * 2) & M32
            conds = {2: ('beqz', lambda v: v == 0), 3: ('bnez', lambda v: v != 0), 4: ('bgez', lambda v: v >= 0),
                     5: ('bltz', lambda v: v < 0), 6: ('bgtz', lambda v: v > 0), 7: ('blez', lambda v: v <= 0),
                     0xC: ('bgezal', lambda v: v >= 0), 0xD: ('bltzal', lambda v: v < 0)}
            if s not in conds:
                raise Unknown('BR2 %x' % s)
            nm, c = conds[s]
            if s >= 0xC:
                def f():
                    v = s32(R[rt])
                    R[30] = pc + 4
                    if c(v): return tgt
            else:
                def f():
                    if c(s32(R[rt])): return tgt
            return f, '%s %s,0x%x' % (nm, T, tgt)
        if op == 0x2D:
            tgt = (pc + sx(insn, 8) * 2) & M32
            c = sx(insn >> 8, 11) & M32
            if (insn >> 19) & 1:
                def f():
                    if R[rt] != c: return tgt
                return f, 'bnec %s,#%d,0x%x' % (T, s32(c), tgt)
            def f():
                if R[rt] == c: return tgt
            return f, 'beqc %s,#%d,0x%x' % (T, s32(c), tgt)
        if op == 0x28:
            def f(): R[rt] = (R[ra] + i15s) & M32
            return f, 'addi %s,%s,#%d' % (T, A, i15s)
        if op == 0x29:
            def f(): R[rt] = (i15s - R[ra]) & M32
            return f, 'subri %s,%s,#%d' % (T, A, i15s)
        if op == 0x2A:
            def f(): R[rt] = R[ra] & i15u
            return f, 'andi %s,%s,#0x%x' % (T, A, i15u)
        if op == 0x2B:
            def f(): R[rt] = R[ra] ^ i15u
            return f, 'xori %s,%s,#0x%x' % (T, A, i15u)
        if op == 0x2C:
            def f(): R[rt] = R[ra] | i15u
            return f, 'ori %s,%s,#0x%x' % (T, A, i15u)
        if op == 0x33:
            def f(): R[rt] = R[ra] & ~i15u & M32
            return f, 'bitci %s,%s,#0x%x' % (T, A, i15u)
        if op == 0x2E:
            c = i15s & M32
            def f(): R[rt] = 1 if R[ra] < c else 0
            return f, 'slti %s,%s,#%d' % (T, A, i15s)
        if op == 0x2F:
            def f(): R[rt] = 1 if s32(R[ra]) < i15s else 0
            return f, 'sltsi %s,%s,#%d' % (T, A, i15s)
        if op == 0x32:  # MISC
            s = insn & 31
            sr = self.sr
            idx = (insn >> 10) & 0x3FF
            if s == 2:
                def f(): R[rt] = sr[idx]
                return f, 'mfsr %s,sr%03x' % (T, idx)
            if s == 3:
                if idx == 0x80 and (insn & 0x60):
                    if insn & 0x40:
                        en = (insn >> 20) & 1
                        def f(): sr[0x80] = (sr[0x80] & ~1) | en
                        return f, 'setgie.%s' % ('e' if en else 'd')
                    return (lambda: None), 'setend'
                def f(): sr[idx] = R[rt]
                return f, 'mtsr %s,sr%03x' % (T, idx)
            if s == 4:
                def f():
                    sr[0x80] = sr[0x81]
                    return sr[0xA9]
                return f, 'iret'
            if s in (8, 9, 12, 13):
                return (lambda: None), ['dsb', 'isb', '', '', 'msync', 'isync'][s - 8]
            if s == 0:
                def f(): self.halted = True
                return f, 'standby'
            if s == 1:
                return (lambda: None), 'cctl'
            raise Unknown('MISC %x' % s)
        raise Unknown('op6 %x insn %08x' % (op, insn))

    def dec16(self, pc, w):
        R = self.R
        rd, wr = self.rd, self.wr
        top = (w >> 9) & 0x3F
        rt4 = R45[(w >> 5) & 15]
        rt5 = (w >> 5) & 31
        ra5 = w & 31
        rt3 = (w >> 6) & 7
        ra3 = (w >> 3) & 7
        rb3 = w & 7
        i3 = w & 7
        i5 = w & 31
        rt38 = (w >> 8) & 7
        if top < 2:
            if w == 0x83FF:
                raise Unknown('ifret16')
            def f(): R[rt5] = R[ra5]
            return f, 'mov55 %s,%s' % (RN[rt5], RN[ra5])
        if top < 4:
            imm = sx(w, 5) & M32
            def f(): R[rt5] = imm
            return f, 'movi55 %s,#%d' % (RN[rt5], sx(w, 5))
        if top == 4:
            def f(): R[rt4] = (R[rt4] + R[ra5]) & M32
            return f, 'add45 %s,%s' % (RN[rt4], RN[ra5])
        if top == 5:
            def f(): R[rt4] = (R[rt4] - R[ra5]) & M32
            return f, 'sub45 %s,%s' % (RN[rt4], RN[ra5])
        if top == 6:
            def f(): R[rt4] = (R[rt4] + i5) & M32
            return f, 'addi45 %s,#%d' % (RN[rt4], i5)
        if top == 7:
            def f(): R[rt4] = (R[rt4] - i5) & M32
            return f, 'subi45 %s,#%d' % (RN[rt4], i5)
        if top == 8:
            def f(): R[rt4] = (s32(R[rt4]) >> i5) & M32
            return f, 'srai45 %s,#%d' % (RN[rt4], i5)
        if top == 9:
            def f(): R[rt4] = R[rt4] >> i5
            return f, ('srli45 %s,#%d' % (RN[rt4], i5)) if w != 0x9200 else 'nop16'
        if top == 0xA:
            def f(): R[rt3] = (R[ra3] << i3) & M32
            return f, 'slli333 %s,%s,#%d' % (RN[rt3], RN[ra3], i3)
        if top == 0xB:
            s = w & 7
            if s == 0:
                def f(): R[rt3] = R[ra3] & 0xFF
            elif s == 1:
                def f(): R[rt3] = R[ra3] & 0xFFFF
            elif s == 2:
                def f(): R[rt3] = sx(R[ra3], 8) & M32
            elif s == 3:
                def f(): R[rt3] = sx(R[ra3], 16) & M32
            elif s == 4:
                def f(): R[rt3] = R[ra3] & 1
            elif s == 5:
                def f(): R[rt3] = R[ra3] & 0x7FF
            elif s == 6:
                def f(): R[rt3] = R[rt3] & (1 << ra3)
                return f, 'bmski33 %s,#%d' % (RN[rt3], ra3)
            else:
                m = (1 << (ra3 + 1)) - 1
                def f(): R[rt3] = R[rt3] & m
                return f, 'fexti33 %s,#%d' % (RN[rt3], ra3)
            return f, '%s %s,%s' % (['zeb33', 'zeh33', 'seb33', 'seh33', 'xlsb33', 'x11b33'][s], RN[rt3], RN[ra3])
        if top == 0xC:
            def f(): R[rt3] = (R[ra3] + R[rb3]) & M32
            return f, 'add333 %s,%s,%s' % (RN[rt3], RN[ra3], RN[rb3])
        if top == 0xD:
            def f(): R[rt3] = (R[ra3] - R[rb3]) & M32
            return f, 'sub333 %s,%s,%s' % (RN[rt3], RN[ra3], RN[rb3])
        if top == 0xE:
            def f(): R[rt3] = (R[ra3] + i3) & M32
            return f, 'addi333 %s,%s,#%d' % (RN[rt3], RN[ra3], i3)
        if top == 0xF:
            def f(): R[rt3] = (R[ra3] - i3) & M32
            return f, 'subi333 %s,%s,#%d' % (RN[rt3], RN[ra3], i3)
        if top == 0x10:
            o = i3 * 4
            def f(): R[rt3] = rd((R[ra3] + o) & M32, 4)
            return f, 'lwi333 %s,[%s+%d]' % (RN[rt3], RN[ra3], o)
        if top == 0x11:
            o = i3 * 4
            def f():
                v = rd(R[ra3], 4); R[ra3] = (R[ra3] + o) & M32; R[rt3] = v
            return f, 'lwi333.bi %s,[%s],%d' % (RN[rt3], RN[ra3], o)
        if top == 0x12:
            o = i3 * 2
            def f(): R[rt3] = rd((R[ra3] + o) & M32, 2)
            return f, 'lhi333 %s,[%s+%d]' % (RN[rt3], RN[ra3], o)
        if top == 0x13:
            def f(): R[rt3] = rd((R[ra3] + i3) & M32, 1)
            return f, 'lbi333 %s,[%s+%d]' % (RN[rt3], RN[ra3], i3)
        if top == 0x14:
            o = i3 * 4
            def f(): wr((R[ra3] + o) & M32, 4, R[rt3])
            return f, 'swi333 %s,[%s+%d]' % (RN[rt3], RN[ra3], o)
        if top == 0x15:
            o = i3 * 4
            def f():
                wr(R[ra3], 4, R[rt3]); R[ra3] = (R[ra3] + o) & M32
            return f, 'swi333.bi %s,[%s],%d' % (RN[rt3], RN[ra3], o)
        if top == 0x16:
            o = i3 * 2
            def f(): wr((R[ra3] + o) & M32, 2, R[rt3])
            return f, 'shi333 %s,[%s+%d]' % (RN[rt3], RN[ra3], o)
        if top == 0x17:
            def f(): wr((R[ra3] + i3) & M32, 1, R[rt3])
            return f, 'sbi333 %s,[%s+%d]' % (RN[rt3], RN[ra3], i3)
        if top == 0x18:
            o = (w & 0x3F) * 4
            def f(): R[rt3] = (R[31] + o) & M32
            return f, 'addri36.sp %s,#%d' % (RN[rt3], o)
        if top == 0x19:
            o = (i5 - 32) * 4
            def f(): R[rt4] = rd((R[8] + o) & M32, 4)
            return f, 'lwi45.fe %s,[r8%+d]' % (RN[rt4], o)
        if top == 0x1A:
            def f(): R[rt4] = rd(R[ra5], 4)
            return f, 'lwi450 %s,[%s]' % (RN[rt4], RN[ra5])
        if top == 0x1B:
            def f(): wr(R[ra5], 4, R[rt4])
            return f, 'swi450 %s,[%s]' % (RN[rt4], RN[ra5])
        if 0x1C <= top <= 0x1F:
            o = (w & 0x7F) * 4
            if w & 0x80:
                def f(): wr((R[28] + o) & M32, 4, R[rt38])
                return f, 'swi37 %s,[fp+%d]' % (RN[rt38], o)
            def f(): R[rt38] = rd((R[28] + o) & M32, 4)
            return f, 'lwi37 %s,[fp+%d]' % (RN[rt38], o)
        if 0x20 <= top < 0x30:
            tgt = (pc + sx(w, 8) * 2) & M32
            k = (w >> 11) & 3
            if k == 0:
                def f():
                    if R[rt38] == 0: return tgt
                return f, 'beqz38 %s,0x%x' % (RN[rt38], tgt)
            if k == 1:
                def f():
                    if R[rt38] != 0: return tgt
                return f, 'bnez38 %s,0x%x' % (RN[rt38], tgt)
            if k == 2:
                if rt38 == 5:
                    return (lambda: tgt), 'j8 0x%x' % tgt
                def f():
                    if R[rt38] == R[5]: return tgt
                return f, 'beqs38 %s,0x%x' % (RN[rt38], tgt)
            if rt38 == 5:
                s = (w >> 5) & 7
                if s == 0:
                    return (lambda: R[ra5] & ~1), 'jr5 %s' % RN[ra5]
                if s == 1:
                    def f():
                        t = R[ra5] & ~1
                        R[30] = pc + 2
                        return t
                    return f, 'jral5 %s' % RN[ra5]
                if s == 4:
                    return (lambda: R[ra5] & ~1), 'ret5 %s' % RN[ra5]
                if s == 5:
                    def f(): R[ra5] = (R[ra5] + pc) & M32
                    return f, 'add5.pc %s' % RN[ra5]
                raise Unknown('16-bit 0xdd sub %d (ex9.it?) %04x' % (s, w))
            def f():
                if R[rt38] != R[5]: return tgt
            return f, 'bnes38 %s,0x%x' % (RN[rt38], tgt)
        if top == 0x30:
            def f(): R[15] = 1 if s32(R[rt4]) < s32(R[ra5]) else 0
            return f, 'slts45 %s,%s' % (RN[rt4], RN[ra5])
        if top == 0x31:
            def f(): R[15] = 1 if R[rt4] < R[ra5] else 0
            return f, 'slt45 %s,%s' % (RN[rt4], RN[ra5])
        if top == 0x32:
            def f(): R[15] = 1 if s32(R[rt4]) < i5 else 0
            return f, 'sltsi45 %s,#%d' % (RN[rt4], i5)
        if top == 0x33:
            def f(): R[15] = 1 if R[rt4] < i5 else 0
            return f, 'slti45 %s,#%d' % (RN[rt4], i5)
        if top == 0x34:
            tgt = (pc + sx(w, 8) * 2) & M32
            if w & 0x100:
                def f():
                    if R[15] != 0: return tgt
                return f, 'bnezs8 0x%x' % tgt
            def f():
                if R[15] == 0: return tgt
            return f, 'beqzs8 0x%x' % tgt
        if top in (0x36, 0x37):
            imm = sx(w, 10)
            def f(): R[31] = (R[31] + imm) & M32
            return f, 'addi10.sp #%d' % imm
        if 0x38 <= top < 0x3C:
            o = (w & 0x7F) * 4
            if w & 0x80:
                def f(): wr((R[31] + o) & M32, 4, R[rt38])
                return f, 'swi37.sp %s,[sp+%d]' % (RN[rt38], o)
            def f(): R[rt38] = rd((R[31] + o) & M32, 4)
            return f, 'lwi37.sp %s,[sp+%d]' % (RN[rt38], o)
        if top == 0x3D:
            imm = i5 + 16
            def f(): R[rt4] = imm
            return f, 'movpi45 %s,#%d' % (RN[rt4], imm)
        if top == 0x3E:
            if w & 0x100:
                a, b = ((w >> 4) & 15) * 2, (w & 15) * 2
                def f():
                    x, y = R[b], R[b + 1]
                    R[a], R[a + 1] = x, y
                return f, 'movd44 %s,%s' % (RN[a], RN[b])
            re = [6, 8, 10, 14][(w >> 5) & 3]
            imm = i5 * 8
            if w & 0x80:
                def f():
                    R[31] = (R[31] + imm) & M32
                    self.lsmw(6, 31, re, 0xE, True, 0, 0, 1)
                    return R[30] & ~1
                return f, 'pop25 %s,#%d' % (RN[re], imm)
            def f():
                self.lsmw(6, 31, re, 0xE, False, 1, 1, 1)
                R[31] = (R[31] - imm) & M32
                if re >= 8:
                    R[8] = pc & ~3
            return f, 'push25 %s,#%d' % (RN[re], imm)
        if top == 0x3F:
            s = w & 7
            if s == 2:
                def f(): R[rt3] = (-R[ra3]) & M32
            elif s == 3:
                def f(): R[rt3] = ~R[ra3] & M32
            elif s == 4:
                def f(): R[rt3] = (R[rt3] * R[ra3]) & M32
            elif s == 5:
                def f(): R[rt3] = R[rt3] ^ R[ra3]
            elif s == 6:
                def f(): R[rt3] = R[rt3] & R[ra3]
            elif s == 7:
                def f(): R[rt3] = R[rt3] | R[ra3]
            else:
                raise Unknown('misc33 %d' % s)
            return f, '%s %s,%s' % (['', '', 'neg33', 'not33', 'mul33', 'xor33', 'and33', 'or33'][s], RN[rt3], RN[ra3])
        raise Unknown('16-bit %04x' % w)

    # ---------------- запуск ----------------
    def irq(self, vec):
        """vec — номер входа в таблице векторов (9 + HWn)."""
        sr = self.sr
        sr[0x81] = sr[0x80]
        sr[0xA9] = self.pc
        sr[0x80] &= ~1
        self.halted = False
        self.pc = vec * 4

    def run(self, n, trace=None, stop=None):
        cache = self.cache
        pc = self.pc
        pch = self.pchook
        i = 0
        try:
            while i < n:
                e = cache.get(pc)
                if e is None:
                    self.pc = pc
                    e = self.decode(pc)
                    if pc < 0x80000:
                        cache[pc] = e
                if pch and pc in pch:
                    self.pc = pc
                    r = pch[pc](self)
                    if r == 'stop':
                        break
                    if self.pc != pc:
                        pc = self.pc
                        continue
                self.pc = pc
                if trace is not None:
                    trace(pc, e)
                npc = e[0]()
                i += 1
                self.icount += 1
                pc = npc if npc is not None else pc + e[1]
                if self.halted or (stop and pc in stop):
                    break
        finally:
            pass
        self.pc = pc
        return i

    def dis(self, a, n=20):
        out = []
        for _ in range(n):
            try:
                f, ln, t = self.decode(a)
            except Unknown as ex:
                insn, ln = self.fetch(a)
                t = '?? ' + str(ex)
            raw = self.fetch(a)[0]
            out.append('%06x: %0*x  %s' % (a, ln * 2, raw, t))
            a += ln
        return out


if __name__ == '__main__':
    import sys
    rom = open(sys.argv[1], 'rb').read()
    c = CPU(rom)
    a = int(sys.argv[2], 16)
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    print('\n'.join(c.dis(a, n)))
