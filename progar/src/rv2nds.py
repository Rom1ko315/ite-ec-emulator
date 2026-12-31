"""Translator: clang RV32EM assembly -> NDS32 machine code for the ITE embedded controller (EC).

There is no ready-made NDS32 compiler for Windows. clang emits code for RISC-V with 16 registers, and here each of its instructions
is replaced by one to three NDS32 instructions. Only instructions and registers present in the stock firmware are used.
Every emitted instruction is immediately decoded back by the emulator decoder; an unknown one is an error, not a guess.

Difference from RISC-V: division by zero stops the core. In the game code a divisor must never be zero.
"""
import re
import struct

# a0-a5 and s0,s1 mean the same as in the NDS32 convention: r0-r5 are clobbered by a call, r6,r7 are preserved
REGISTERS = dict(ra=30, sp=31, a0=0, a1=1, a2=2, a3=3, a4=4, a5=5, s0=6, fp=6, s1=7, t0=8, t1=9)          # clang does not touch t2 (x7): reserve_x7 in build.py
T, T2 = 15, 10                  # translator's scratch registers; fp is left alone, interrupts may need it
LP = 30


class Error(Exception):
    pass


def signed(value, bits):
    if not -(1 << bits - 1) <= value < 1 << bits - 1:
        raise Error(f'{value} does not fit in {bits} bits')
    return value & (1 << bits) - 1


def unsigned(value, bits):
    if not 0 <= value < 1 << bits:
        raise Error(f'{value} does not fit in {bits} unsigned bits')
    return value


# --- NDS32 instructions, all 32-bit ---------------------------------------------------------

def _imm(op, rt, ra, imm):
    return op << 25 | rt << 20 | ra << 15 | imm


def addi(rt, ra, v): return _imm(0x28, rt, ra, signed(v, 15))
def andi(rt, ra, v): return _imm(0x2A, rt, ra, unsigned(v, 15))
def xori(rt, ra, v): return _imm(0x2B, rt, ra, unsigned(v, 15))
def ori(rt, ra, v): return _imm(0x2C, rt, ra, unsigned(v, 15))
def subri(rt, ra, v): return _imm(0x29, rt, ra, signed(v, 15))
def slti(rt, ra, v): return _imm(0x2E, rt, ra, signed(v, 15))           # unsigned
def sltsi(rt, ra, v): return _imm(0x2F, rt, ra, signed(v, 15))          # signed
def movi(rt, v): return 0x22 << 25 | rt << 20 | signed(v, 20)
def sethi(rt, v): return 0x23 << 25 | rt << 20 | unsigned(v, 20)


def alu(sub, rt, ra, rb, rd=0): return 0x20 << 25 | rt << 20 | ra << 15 | rb << 10 | rd << 5 | sub


ALU = dict(add=0, sub=1, xor=3, slt=7, sltu=6, sll=12, srl=13, sra=14)
ALU['and'], ALU['or'] = 2, 4
SHIFT = dict(slli=8, srli=9, srai=10)
LOAD = dict(lbu=(0, 0), lhu=(1, 1), lw=(2, 2), lb=(16, 0), lh=(17, 1))
STORE = dict(sb=(8, 0), sh=(9, 1), sw=(10, 2))


def mul(rt, ra, rb): return 0x21 << 25 | rt << 20 | ra << 15 | rb << 10 | 0x24


def memory(op, scale, rt, ra, offset):
    if offset & (1 << scale) - 1:
        raise Error(f'offset {offset} is not a multiple of the size')
    return _imm(op, rt, ra, signed(offset >> scale, 15))


def constant(rt, value):
    """A number into a register: one instruction or two."""
    value &= 0xFFFFFFFF
    small = value - (1 << 32) if value >> 31 else value
    if -(1 << 19) <= small < 1 << 19:
        return [movi(rt, small)]
    return [sethi(rt, value >> 12)] + ([ori(rt, rt, value & 0xFFF)] if value & 0xFFF else [])


# --- parsing clang text ---------------------------------------------------------------------

LABEL = re.compile(r'^([\w.$]+):')
ALIAS = re.compile(r'^([\w.$]+)\s*=\s*([\w.$]+)\s*(?:\+\s*(\d+))?$')      # clang merges variables and gives them second names
SKIPPED = ('.attribute', '.file', '.text', '.globl', '.type', '.size', '.ident', '.addrsig', '.cfi', '.option', '.hidden',
           '.local', '.weak', '.addrsig_sym')
SPACES = {'.byte': 1, '.half': 2, '.short': 2, '.word': 4, '.4byte': 4, '.2byte': 2}


def strings(text):
    """Bytes of an assembler string: \\n, \\t, octal \\ooo."""
    out, i, simple = bytearray(), 0, {'n': 10, 't': 9, 'r': 13, 'b': 8, 'f': 12, '"': 34, '\\': 92}
    while i < len(text):
        if text[i] != '\\':
            out.append(ord(text[i])); i += 1
        elif text[i + 1] in simple:
            out.append(simple[text[i + 1]]); i += 2
        else:
            octal = re.match(r'[0-7]{1,3}', text[i + 1:]).group()
            out.append(int(octal, 8) & 255); i += 1 + len(octal)
    return bytes(out)


class Program:
    """items: ('label', name) | ('align', n) | ('code', bytes, function(address, symbols) -> words) | ('data', bytes or function)."""

    def __init__(self):
        self.code, self.data, self.bss = [], [], []
        self.aliases = []                                   # (name, source name, offset)

    def assemble(self, text):
        where, aligned = self.code, 1
        for raw in text.splitlines():
            line = re.sub(r'\s+#.*$', '', raw).strip() if '"' not in raw else raw.strip()
            if not line or line.startswith('#'):
                continue
            label = LABEL.match(line)
            if label:
                where.append(('label', label.group(1)))
                continue
            alias = ALIAS.match(re.sub(r'^\.set\s+([\w.$]+)\s*,', r'\1 =', line))
            if alias:
                self.aliases.append((alias.group(1), alias.group(2), int(alias.group(3) or 0)))
                continue
            name, _, rest = line.partition('\t') if '\t' in line else line.partition(' ')
            rest = rest.strip()
            if name == '.text':
                where = self.code
            elif name == '.section':
                section = rest.split(',')[0].strip('"')
                if section.startswith('.text'):
                    where = self.code
                elif section.startswith(('.rodata', '.srodata')):
                    where = self.data
                elif section.startswith(('.bss', '.sbss')):
                    where = self.bss
                elif section.startswith(('.note', '.comment', '.debug', '.llvm', '.riscv')):
                    where = []
                else:
                    raise Error(f'section {section}: there must be no mutable data with an initial value')
            elif name in ('.bss',):
                where = self.bss
            elif name in ('.data', '.sdata'):
                raise Error('mutable data with an initial value: nothing would put it into RAM')
            elif name in ('.p2align', '.balign'):
                n = int(rest.split(',')[0], 0)
                aligned = 1 << n if name == '.p2align' else n
                where.append(('align', aligned))
            elif name in ('.comm', '.lcomm'):
                symbol, size, *more = [x.strip() for x in rest.split(',')]
                self.bss += [('align', int(more[0], 0) if more else 4), ('label', symbol), ('data', bytes(int(size, 0)))]
            elif name in SPACES:
                for value in rest.split(','):
                    where.append(self._number(value.strip(), SPACES[name]))
            elif name in ('.zero', '.space'):
                size, _, fill = rest.partition(',')
                where.append(('data', bytes([int(fill or '0', 0) & 255]) * int(size, 0)))
            elif name in ('.ascii', '.asciz', '.string'):
                body = strings(rest[rest.index('"') + 1:rest.rindex('"')])
                where.append(('data', body + (b'' if name == '.ascii' else b'\0')))
            elif name.startswith(SKIPPED):
                continue
            elif name.startswith('.'):
                raise Error(f'unknown directive {line}')
            else:
                try:
                    where.append(self._instruction(name, [x.strip() for x in rest.split(',')] if rest else []))
                except (Error, KeyError, ValueError) as error:
                    raise Error(f'{line}: {error!r}') from None

    @staticmethod
    def _number(text, size):
        try:
            return 'data', (int(text, 0) & (1 << 8 * size) - 1).to_bytes(size, 'little')
        except ValueError:
            if size != 4:
                raise Error(f'address {text} is not in a word') from None
            symbol, _, plus = text.partition('+')
            return 'late', 4, lambda symbols: struct.pack('<I', symbols[symbol] + int(plus or '0', 0))

    # --- one RISC-V instruction ---

    @staticmethod
    def _value(text):
        """A number or %hi/%lo of a symbol -> function(symbols)."""
        found = re.match(r'%(hi|lo)\(([\w.$]+)([+-]\d+)?\)$', text)
        if not found:
            number = int(text, 0)
            return lambda s: number
        part, symbol, plus = found.group(1), found.group(2), int(found.group(3) or 0)
        if part == 'hi':
            return lambda s: (s[symbol] + plus + 0x800 >> 12) & 0xFFFFF
        return lambda s: ((s[symbol] + plus & 0xFFF) ^ 0x800) - 0x800

    def _instruction(self, op, a):
        R, fixed = REGISTERS, lambda words: ('code', len(words), lambda pc, s: words)
        zero = 'zero'

        def reg(text, spare=T):
            """Register to read; zero is first put into a scratch register."""
            return ([movi(spare, 0)], spare) if text == zero else ([], R[text])

        if op in ('nop',) or a and a[0] == zero and op not in ('sb', 'sh', 'sw', 'bltu', 'blt', 'bge', 'bgeu', 'beq', 'bne', 'bgt', 'ble', 'bgtu', 'bleu'):
            return fixed([])
        if op == 'li':
            return fixed(constant(R[a[0]], int(a[1], 0)))
        if op == 'lui':
            value = self._value(a[1])
            return 'code', 1, lambda pc, s: [sethi(R[a[0]], value(s) & 0xFFFFF)]
        if op == 'mv':
            return fixed([addi(R[a[0]], R[a[1]], 0)])
        if op == 'neg':
            return fixed([subri(R[a[0]], R[a[1]], 0)])
        if op == 'not':
            return fixed([movi(T, -1), alu(ALU['xor'], R[a[0]], R[a[1]], T)])
        if op == 'seqz':
            return fixed([slti(R[a[0]], R[a[1]], 1)])
        if op == 'snez':
            return fixed([slti(R[a[0]], R[a[1]], 1), xori(R[a[0]], R[a[0]], 1)])
        if op in ('sltz', 'sgtz'):
            if op == 'sltz':
                return fixed([alu(SHIFT['srli'], R[a[0]], R[a[1]], 31)])
            return fixed([movi(T, 0), alu(ALU['slt'], R[a[0]], T, R[a[1]])])
        if op == 'zext.b':
            return fixed([andi(R[a[0]], R[a[1]], 255)])
        if op == 'addi':
            before, source = reg(a[1])
            value = self._value(a[2])
            return 'code', len(before) + 1, lambda pc, s: before + [addi(R[a[0]], source, value(s))]
        if op in ('andi', 'ori', 'xori'):
            before, source = reg(a[1], T2)
            value = int(a[2], 0)
            if value >= 0:
                return fixed(before + [dict(andi=andi, ori=ori, xori=xori)[op](R[a[0]], source, value)])
            return fixed(before + [movi(T, value), alu(ALU[op[:-1]], R[a[0]], source, T)])
        if op in ('slti', 'sltiu'):
            before, source = reg(a[1])
            return fixed(before + [(sltsi if op == 'slti' else slti)(R[a[0]], source, int(a[2], 0))])
        if op in SHIFT:
            before, source = reg(a[1])
            return fixed(before + [alu(SHIFT[op], R[a[0]], source, unsigned(int(a[2], 0), 5))])
        if op in ALU or op in ('mul', 'div', 'divu', 'rem', 'remu', 'sgt', 'sgtu'):
            if op in ('sgt', 'sgtu'):
                op, a = {'sgt': 'slt', 'sgtu': 'sltu'}[op], [a[0], a[2], a[1]]
            b1, x = reg(a[1], T)
            b2, y = reg(a[2], T2)
            if op in ALU:
                word = [alu(ALU[op], R[a[0]], x, y)]
            elif op == 'mul':
                word = [mul(R[a[0]], x, y)]
            else:                                   # divsr/divr: quotient in rt, remainder in rd
                sub = 22 if op in ('div', 'rem') else 23
                word = [alu(sub, R[a[0]], x, y, T)] if op.startswith('div') else [alu(sub, T, x, y, R[a[0]])]
            return fixed(b1 + b2 + word)
        if op in LOAD or op in STORE:
            offset, base = re.match(r'(.*)\((\w+)\)$', a[1]).groups()
            value = self._value(offset or '0')
            b1, x = reg(a[0], T) if op in STORE else ([], R[a[0]])
            b2, y = reg(base, T2)
            code, scale = (STORE if op in STORE else LOAD)[op]
            if not (offset or '0').startswith('%') and int(offset or '0', 0) & (1 << scale) - 1:
                # the summed address is aligned, but NDS32 stores the offset in units of the size: add first
                return fixed(b1 + b2 + [addi(T2, y, int(offset, 0)), memory(code, scale, x, T2, 0)])
            return 'code', len(b1 + b2) + 1, lambda pc, s: b1 + b2 + [memory(code, scale, x, y, value(s))]
        return self._jump(op, a, reg)

    @staticmethod
    def _jump(op, a, reg):
        R = REGISTERS

        def near(pc, target, bits):
            return signed(target - pc >> 1, bits)
        if op in ('call', 'jal', 'tail', 'j'):
            link, target = op in ('call', 'jal'), a[-1]
            return 'code', 1, lambda pc, s: [0x24 << 25 | link << 24 | near(pc, s[target], 24)]
        if op == 'ret':
            return 'code', 1, lambda pc, s: [0x25 << 25 | LP << 10]
        if op == 'jr':
            return 'code', 1, lambda pc, s: [0x25 << 25 | R[a[0]] << 10]
        if op == 'jalr' and len(a) == 1:
            return 'code', 1, lambda pc, s: [0x25 << 25 | LP << 20 | R[a[0]] << 10 | 1]
        single = dict(beqz=2, bnez=3, bgez=4, bltz=5, bgtz=6, blez=7)
        if op in single:
            return 'code', 1, lambda pc, s: [0x27 << 25 | R[a[0]] << 20 | single[op] << 16 | near(pc, s[a[1]], 16)]
        if op in ('beq', 'bne'):
            b1, x = reg(a[0], T)
            b2, y = reg(a[1], T2)
            before = b1 + b2
            return 'code', len(before) + 1, lambda pc, s: before + [
                0x26 << 25 | x << 20 | y << 15 | (op == 'bne') << 14 | near(pc + 4 * len(before), s[a[2]], 14)]
        swap = dict(bgt='blt', ble='bge', bgtu='bltu', bleu='bgeu')
        if op in swap:
            op, a = swap[op], [a[1], a[0], a[2]]
        if op in ('blt', 'bge', 'bltu', 'bgeu'):
            b1, x = reg(a[0], T)
            b2, y = reg(a[1], T2)
            before = b1 + b2 + [alu(ALU['sltu' if op.endswith('u') else 'slt'], T, x, y)]
            test = 3 if op.startswith('blt') else 2
            return 'code', len(before) + 1, lambda pc, s: before + [
                0x27 << 25 | T << 20 | test << 16 | near(pc + 4 * len(before), s[a[2]], 16)]
        raise Error('the translator does not know this instruction')

    # --- address layout ---

    @staticmethod
    def _place(items, at, symbols):
        for item in items:
            if item[0] == 'label':
                if item[1] in symbols:
                    raise Error(f'label {item[1]} occurs twice')
                symbols[item[1]] = at
            elif item[0] == 'align':
                at += -at % item[1]
            elif item[0] == 'code':
                at += 4 * item[1]
            elif item[0] == 'call':
                at += 4
            else:
                at += item[1] if item[0] == 'late' else len(item[1])
        return at

    def link(self, base, ram, ram_size, symbols=()):
        """-> (bytes for address base, symbols, how much RAM is used)."""
        symbols = dict(symbols)
        middle = self._place(self.code, base, symbols)
        middle += -middle % 4
        self._place(self.data, middle, symbols)
        used = self._place(self.bss, ram, symbols) - ram
        if used > ram_size:
            raise Error(f'RAM needed: {used} bytes, available: {ram_size}')
        for name, source, plus in self.aliases:
            symbols[name] = symbols[source] + plus
        out = bytearray()
        for items, start in ((self.code, base), (self.data, middle)):
            out += b'\0' * (start - base - len(out))
            for item in items:
                at = base + len(out)
                if item[0] == 'align':
                    out += b'\0' * (-at % item[1])
                elif item[0] == 'code':
                    words = item[2](at, symbols)
                    if len(words) != item[1]:
                        raise Error('instruction length changed during linking')
                    out += b''.join(struct.pack('>I', w) for w in words)
                elif item[0] == 'late':
                    out += item[2](symbols)
                elif item[0] == 'call':
                    out += struct.pack('>I', 0x24 << 25 | 1 << 24 | signed(symbols[item[1]] - at >> 1, 24))
                elif item[0] in ('data', 'raw'):
                    out += item[1]
        return bytes(out), symbols, used


def verify(code, base, end, decode, allowed):
    """Decode the emitted code with the emulator decoder. ``allowed``: instructions of the stock firmware."""
    foreign, at = {}, base
    while at < end:
        ins = decode(lambda a: code[a - base], at)
        name = ins.text.split()[0]
        if name not in allowed:
            foreign[name] = foreign.get(name, 0) + 1
        at += ins.size
    if foreign:
        raise Error(f'instructions missing from the stock firmware: {foreign}')
