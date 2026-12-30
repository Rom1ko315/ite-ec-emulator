"""NDS32 (Andes) instruction decoder.

One function, :func:`decode`, turns the bytes at an address into an
:class:`Instruction`: its size, a readable text, and the *Python source lines*
that perform it. ``cpu.py`` glues those lines into compiled basic blocks, which
is what makes a pure-Python emulator fast enough to run real firmware.

Byte order, as found in the firmware this was written for: instructions are
stored most significant byte first, data least significant byte first.
If the top bit of the first halfword is 1 the instruction is 16 bits long,
otherwise it is 32 bits long.

Names available to the generated code (see ``Cpu`` in cpu.py):
    R                      list of 32 general registers
    USR                    user special registers
    mem, U32               flat memory and a fast little-endian word reader
    rd8 rd16 rd32          slow reads, used for memory-mapped I/O
    wr8 wr16 wr32          writes (always through the memory map)
    div mfsr mtsr setgie setend brk    helpers for the rarer instructions
"""
from typing import NamedTuple, Optional

MASK = 0xFFFFFFFF
IO_BASE = 0xF00000          # everything below is plain memory and may be read directly
SP, LP, GP, FP, TA = 31, 30, 29, 28, 15

REGISTER_NAMES = ['r%d' % i for i in range(28)] + ['fp', 'gp', 'lp', 'sp']


class UnknownInstruction(Exception):
    """The decoder met an encoding it does not implement. Never skipped silently."""


class Instruction(NamedTuple):
    size: int               # 2 or 4 bytes
    text: str               # readable form
    code: list              # Python source lines
    end: Optional[tuple]    # how the basic block ends, or None if execution just goes on


# --- small helpers -----------------------------------------------------------

def sign_extend(value, bits):
    return value - (1 << bits) if value >> (bits - 1) & 1 else value


def signed(expr):
    """Source text: reinterpret an unsigned 32-bit expression as signed."""
    return f'(({expr})^0x80000000)-0x80000000'


def reg4(index):
    """The 4-bit register field reaches r0..r11 and r16..r19."""
    return index if index < 12 else index + 4


def address(reg, offset):
    return f'(R[{reg}]+{offset})&0xffffffff' if offset else f'R[{reg}]'


def load(rt, ea, kind, sign=False):
    """Source lines: a = address, then load a byte/halfword/word into R[rt]."""
    if kind == 'b':
        code = [f'a={ea}', 'v=mem[a] if a<0xF00000 else rd8(a)']
    elif kind == 'h':
        code = [f'a={ea}', 'v=mem[a]|mem[a+1]<<8 if a<0xF00000 else rd16(a)']
    else:
        code = [f'a={ea}', 'v=U32(mem,a)[0] if a<0xF00000 else rd32(a)']
    if sign:
        top = 0x80 if kind == 'b' else 0x8000
        code.append(f'v=((v^{top})-{top})&0xffffffff')
    code.append(f'R[{rt}]=v')
    return code


def store(rt, ea, kind):
    writer = {'b': 'wr8', 'h': 'wr16', 'w': 'wr32'}[kind]
    mask = {'b': '&255', 'h': '&65535', 'w': ''}[kind]
    return [f'a={ea}', f'{writer}(a,R[{rt}]{mask})']


def multiple(first, base, last, enable4, flags, write):
    """Load/store multiple words. flags = after<<2 | decrement<<1 | update_base."""
    regs = [] if first == last == SP else list(range(first, last + 1))
    regs += [reg for bit, reg in ((3, FP), (2, GP), (1, LP), (0, SP)) if enable4 >> bit & 1]
    count = len(regs)
    after, decrement, update = flags >> 2 & 1, flags >> 1 & 1, flags & 1
    if decrement:
        offset = -4 * count + (0 if after else 4)
    else:
        offset = 4 if after else 0
    code = [f'b=R[{base}]']
    for i, reg in enumerate(regs):
        ea = f'(b+{offset + 4 * i})&0xffffffff'
        code.append(f'wr32({ea},R[{reg}])' if write else f't{i}=rd32({ea})')
    if not write:
        code += [f'R[{reg}]=t{i}' for i, reg in enumerate(regs)]
    if update:
        code.append(f'R[{base}]=(b{"-" if decrement else "+"}{4 * count})&0xffffffff')
    return code, '{' + ','.join(REGISTER_NAMES[r] for r in regs) + '}'


# --- entry point -------------------------------------------------------------

def decode(read_byte, pc, ex9_table=None):
    """Decode the instruction at ``pc``. ``read_byte(address)`` supplies the bytes."""
    half = read_byte(pc) << 8 | read_byte(pc + 1)
    if half & 0x8000:
        return _decode16(half, pc, read_byte, ex9_table)
    return _decode32(half << 16 | read_byte(pc + 2) << 8 | read_byte(pc + 3), pc, 4)


# --- 16-bit instructions -----------------------------------------------------

def _decode16(h, pc, read_byte, ex9_table):
    N = REGISTER_NAMES
    after = pc + 2
    op9 = h >> 9
    imm5 = h & 31
    r4, r5 = reg4(h >> 5 & 15), h >> 5 & 31
    t3, a3, b3 = h >> 6 & 7, h >> 3 & 7, h & 7
    r8 = h >> 8 & 7
    target8 = (pc + 2 * sign_extend(h & 255, 8)) & MASK
    unknown = UnknownInstruction(f'{pc:#x}: {h:04x}')

    def ins(text, code, end=None):
        return Instruction(2, text, code, end)

    def branch(condition, text):
        return ins(f'{text} 0x{target8:x}', [f'c={condition}'], ('branch', target8, after))

    if h == 0x83FF:
        return ins('ifret16', ['c=ifcon'], ('ifret', after))
    if h >> 10 == 0x20:
        return ins(f'mov55 {N[r5]},{N[imm5]}', [f'R[{r5}]=R[{imm5}]'] if r5 != imm5 else [])
    if h >> 10 == 0x21:
        value = sign_extend(imm5, 5)
        return ins(f'movi55 {N[r5]},{value}', [f'R[{r5}]={value & MASK}'])

    if 0x44 <= op9 <= 0x49:
        if h == 0x9200:
            return ins('nop16', [])
        reg = f'R[{r4}]'
        name, expr = [
            ('add45', f'({reg}+R[{imm5}])&0xffffffff'),
            ('sub45', f'({reg}-R[{imm5}])&0xffffffff'),
            ('addi45', f'({reg}+{imm5})&0xffffffff'),
            ('subi45', f'({reg}-{imm5})&0xffffffff'),
            ('srai45', f'(({signed(reg)})>>{imm5})&0xffffffff'),
            ('srli45', f'{reg}>>{imm5}')][op9 - 0x44]
        operand = N[imm5] if op9 < 0x46 else str(imm5)
        return ins(f'{name} {N[r4]},{operand}', [f'{reg}={expr}'])

    if op9 == 0x4A:
        return ins(f'slli333 r{t3},r{a3},{b3}', [f'R[{t3}]=(R[{a3}]<<{b3})&0xffffffff'])
    if op9 == 0x4B:
        name, expr = [
            ('zeb33', f'R[{a3}]&255'),
            ('zeh33', f'R[{a3}]&65535'),
            ('seb33', f'((R[{a3}]&255^128)-128)&0xffffffff'),
            ('seh33', f'((R[{a3}]&65535^32768)-32768)&0xffffffff'),
            ('xlsb33', f'R[{a3}]&1'),
            ('x11b33', f'R[{a3}]&0x7ff'),
            ('bmski33', f'R[{t3}]&{1 << a3}'),
            ('fexti33', f'R[{t3}]&{(1 << (a3 + 1)) - 1}')][b3]
        return ins(f'{name} r{t3},' + (f'r{a3}' if b3 < 6 else str(a3)), [f'R[{t3}]={expr}'])
    if 0x4C <= op9 <= 0x4F:
        name = ('add333', 'sub333', 'addi333', 'subi333')[op9 - 0x4C]
        sign = '+-'[op9 & 1]
        immediate = op9 >= 0x4E
        return ins(f'{name} r{t3},r{a3},' + (str(b3) if immediate else f'r{b3}'),
                   [f'R[{t3}]=(R[{a3}]{sign}' + (str(b3) if immediate else f'R[{b3}]') + ')&0xffffffff'])

    if 0x50 <= op9 <= 0x57:                                     # load/store 333
        kind, scale, post = [('w', 2, 0), ('w', 2, 1), ('h', 1, 0), ('b', 0, 0)][(op9 - 0x50) & 3]
        write = op9 >= 0x54
        offset = b3 << scale
        code = (store if write else load)(t3, address(a3, 0 if post else offset), kind)
        if post:
            code.append(f'R[{a3}]=(a+{offset})&0xffffffff')
        return ins(f'{"ls"[write]}{kind}i333{".bi" if post else ""} r{t3},[r{a3}+{offset}]', code)

    if op9 == 0x58:
        offset = (h & 63) * 4
        return ins(f'addri36.sp r{t3},{offset}', [f'R[{t3}]=(R[31]+{offset})&0xffffffff'])
    if op9 == 0x59:
        offset = imm5 * 4 - 128
        return ins(f'lwi45.fe {N[r4]},{offset}', load(r4, address(8, offset), 'w'))
    if op9 == 0x5A:
        return ins(f'lwi450 {N[r4]},[{N[imm5]}]', load(r4, address(imm5, 0), 'w'))
    if op9 == 0x5B:
        return ins(f'swi450 {N[r4]},[{N[imm5]}]', store(r4, address(imm5, 0), 'w'))

    if h >> 11 in (0x17, 0x1E):                                 # fp- and sp-relative words
        base = FP if h >> 11 == 0x17 else SP
        offset = (h & 127) * 4
        write = h >> 7 & 1
        return ins(f'{"sw" if write else "lw"}i37 r{r8},[{N[base]}+{offset}]',
                   (store if write else load)(r8, address(base, offset), 'w'))

    if h >> 11 == 0x18:
        return branch(f'R[{r8}]==0', f'beqz38 r{r8},')
    if h >> 11 == 0x19:
        return branch(f'R[{r8}]!=0', f'bnez38 r{r8},')
    if h >> 8 == 0xD5:
        return ins(f'j8 0x{target8:x}', [], ('jump', target8))
    if h >> 11 == 0x1A:
        return branch(f'R[{r8}]==R[5]', f'beqs38 r{r8},')

    if h >> 8 == 0xDD:
        sub = h >> 5 & 7
        if sub in (0, 4):
            return ins(f'{"jr5" if sub == 0 else "ret5"} {N[imm5]}', [], ('jump_reg', imm5))
        if sub == 1:
            return ins(f'jral5 {N[imm5]}', [], ('call_reg', imm5, LP, after))
        if sub == 5:
            return ins(f'add5.pc {N[imm5]}', [f'R[{imm5}]=(R[{imm5}]+{pc})&0xffffffff'])
        if sub == 2:
            return _ex9(imm5, pc, read_byte, ex9_table)
        raise unknown
    if h >> 11 == 0x1B:
        return branch(f'R[{r8}]!=R[5]', f'bnes38 r{r8},')

    if 0x70 <= op9 <= 0x73:                                     # compare, result in r15
        left = f'R[{r4}]'
        right, shown = (f'R[{imm5}]', N[imm5]) if op9 < 0x72 else (str(imm5), str(imm5))
        test = f'{left}<{right}' if op9 & 1 else f'({left}^0x80000000)<({right}^0x80000000)'
        name = ('slts45', 'slt45', 'sltsi45', 'slti45')[op9 - 0x70]
        return ins(f'{name} {N[r4]},{shown}', [f'R[15]=1 if {test} else 0'])
    if h >> 8 == 0xE8:
        return branch('R[15]==0', 'beqzs8')
    if h >> 8 == 0xE9:
        return branch('R[15]!=0', 'bnezs8')

    if op9 == 0x75:
        if (h & 0x1FF) >= 32:
            return _ex9(h & 0x1FF, pc, read_byte, ex9_table)
        return ins(f'break16 {imm5}', [f'brk({pc},{imm5})'])
    if h >> 10 == 0x3B:
        value = sign_extend(h & 1023, 10)
        return ins(f'addi10.sp {value}', [f'R[31]=(R[31]+{value})&0xffffffff'])
    if op9 == 0x7C:
        target = (pc + 2 * (h & 511)) & MASK
        return ins(f'ifcall9 0x{target:x}', [], ('ifcall', target, after))
    if op9 == 0x7D:
        return ins(f'movpi45 {N[r4]},{imm5 + 16}', [f'R[{r4}]={imm5 + 16}'])
    if h >> 8 == 0xFD:
        source, dest = (h & 15) * 2, (h >> 4 & 15) * 2
        return ins(f'movd44 {N[dest]},{N[source]}',
                   [f'R[{dest}],R[{dest + 1}]=R[{source}],R[{source + 1}]'])
    if h >> 8 == 0xFC:                                          # function prologue / epilogue
        last = (6, 8, 10, 14)[h >> 5 & 3]
        extra = imm5 * 8
        if h & 0x80:
            code, regs = multiple(6, SP, last, 0b1110, 0b001, write=0)
            return ins(f'pop25 {regs},{extra}',
                       [f'R[31]=(R[31]+{extra})&0xffffffff'] + code, ('jump_reg', LP))
        code, regs = multiple(6, SP, last, 0b1110, 0b111, write=1)
        code = code + [f'R[31]=(R[31]-{extra})&0xffffffff']
        if last >= 8:
            code.append(f'R[8]={pc & ~3}')
        return ins(f'push25 {regs},{extra}', code)
    if op9 == 0x7F and b3 >= 2:
        name, expr = [
            ('neg33', f'-R[{a3}]&0xffffffff'),
            ('not33', f'R[{a3}]^0xffffffff'),
            ('mul33', f'R[{t3}]*R[{a3}]&0xffffffff'),
            ('xor33', f'R[{t3}]^R[{a3}]'),
            ('and33', f'R[{t3}]&R[{a3}]'),
            ('or33', f'R[{t3}]|R[{a3}]')][b3 - 2]
        return ins(f'{name} r{t3},r{a3}', [f'R[{t3}]={expr}'])
    raise unknown


def _ex9(index, pc, read_byte, table):
    """EX9.IT: execute instruction number ``index`` from a table of 32-bit instructions."""
    if table is None:
        raise UnknownInstruction(f'{pc:#x}: ex9.it {index}, but no instruction table is set')
    entry = (table & ~3) + 4 * index
    word = int.from_bytes(bytes(read_byte(entry + i) for i in range(4)), 'big')
    if word >> 31:
        raise UnknownInstruction(f'{pc:#x}: ex9.it {index} -> {word:08x}')
    inner = _decode32(word, pc, 2)
    return Instruction(2, f'ex9.it {index} = {inner.text}', inner.code, inner.end)


# --- 32-bit instructions -----------------------------------------------------

def _decode32(w, pc, size):
    N = REGISTER_NAMES
    after = pc + size
    op = w >> 25 & 63
    rt, ra, rb, rd = w >> 20 & 31, w >> 15 & 31, w >> 10 & 31, w >> 5 & 31
    sub = w & 31
    imm15, uimm15 = sign_extend(w & 0x7FFF, 15), w & 0x7FFF
    T, A, B = f'R[{rt}]', f'R[{ra}]', f'R[{rb}]'
    unknown = UnknownInstruction(f'{pc:#x}: {w:08x}')

    def ins(text, code, end=None):
        return Instruction(size, text, code, end)

    # loads and stores with a 15-bit offset
    if op in (0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14, 16, 17, 20, 21):
        kind, scale, post = 'bhw'[op & 3], op & 3, op >> 2 & 1
        write = op >> 3 & 1 if op < 16 else 0
        sign = op >= 16
        offset = imm15 << scale
        ea = address(ra, 0 if post else offset)
        code = store(rt, ea, kind) if write else load(rt, ea, kind, sign)
        if post:
            code.append(f'{A}=(a+{offset})&0xffffffff')
        return ins(f'{"s" if write else "l"}{kind}{"s" if sign else ""}i{".bi" if post else ""} '
                   f'{N[rt]},[{N[ra]}+{offset:#x}]', code)
    if op == 0x13:
        return ins('dprefi', [])

    # gp-relative access and address
    if op == 0x17:
        offset, sign = sign_extend(w & 0x7FFFF, 19), w >> 19 & 1
        return ins(f'lb{"s" if sign else ""}i.gp {N[rt]},[+{offset:#x}]',
                   load(rt, address(GP, offset), 'b', bool(sign)))
    if op == 0x1F:
        offset = sign_extend(w & 0x7FFFF, 19)
        if w >> 19 & 1:
            return ins(f'addi.gp {N[rt]},{offset:#x}', [f'{T}={address(GP, offset)}'])
        return ins(f'sbi.gp {N[rt]},[+{offset:#x}]', store(rt, address(GP, offset), 'b'))
    if op == 0x1E:
        which = w >> 17 & 7
        if which < 6:
            offset = sign_extend(w & 0x3FFFF, 18) * 2
        else:
            offset = sign_extend(w & 0x1FFFF, 17) * 4
        ea = address(GP, offset)
        if which < 4:
            return ins(f'lh{"s" if which > 1 else ""}i.gp {N[rt]},[+{offset:#x}]', load(rt, ea, 'h', which > 1))
        if which < 6:
            return ins(f'shi.gp {N[rt]},[+{offset:#x}]', store(rt, ea, 'h'))
        return ins(f'{"lw" if which == 6 else "sw"}i.gp {N[rt]},[+{offset:#x}]',
                   (load if which == 6 else store)(rt, ea, 'w'))

    if op == 0x1C:                                              # register-offset loads and stores
        which, shift = w & 63, w >> 8 & 3
        if which not in (0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14, 16, 17, 20, 21):
            raise unknown
        kind, post, write, sign = 'bhw'[which & 3], which >> 2 & 1, which >> 3 & 1, which >= 16
        offset = f'({B}<<{shift})' if shift else B
        code = [f'x={offset}'] if post else []
        ea = address(ra, 0) if post else f'({A}+{offset})&0xffffffff'
        code += store(rt, ea, kind) if write else load(rt, ea, kind, sign)
        if post:
            code.append(f'{A}=(a+x)&0xffffffff')
        return ins(f'{"s" if write else "l"}{kind}{"s" if sign else ""}{".bi" if post else ""} '
                   f'{N[rt]},[{N[ra]}+({N[rb]}<<{shift})]', code)
    if op == 0x1D:                                              # load/store multiple
        if w & 3:
            raise unknown
        write, mode = w >> 5 & 1, w >> 2 & 7
        code, regs = multiple(rt, ra, rb, w >> 6 & 15, mode, write)
        suffix = ('bi', 'bim', 'bd', 'bdm', 'ai', 'aim', 'ad', 'adm')[mode]
        return ins(f'{"s" if write else "l"}mw.{suffix} [{N[ra]}],{regs}', code)

    if op == 0x20:
        return _alu1(w, ins, unknown)
    if op == 0x21:
        return _alu2(w, pc, after, ins, unknown)

    if op == 0x22:
        value = sign_extend(w & 0xFFFFF, 20)
        return ins(f'movi {N[rt]},{value:#x}', [f'{T}={value & MASK}'])
    if op == 0x23:
        value = (w & 0xFFFFF) << 12
        return ins(f'sethi {N[rt]},{value:#x}', [f'{T}={value}'])

    # jumps and branches
    if op == 0x24:
        target = (pc + 2 * sign_extend(w & 0xFFFFFF, 24)) & MASK
        if w >> 24 & 1:
            return ins(f'jal 0x{target:x}', [], ('call', target, after))
        return ins(f'j 0x{target:x}', [], ('jump', target))
    if op == 0x25:
        if w & 0x7F == 0x60:
            return ins('ifret', ['c=ifcon'], ('ifret', after))
        if sub == 0:
            return ins(f'{"ret" if w & 32 else "jr"} {N[rb]}', [], ('jump_reg', rb))
        if sub == 1:
            return ins(f'jral {N[rt]},{N[rb]}', [], ('call_reg', rb, rt, after))
        if sub == 2:
            return ins(f'jrnez {N[rb]}', [f'c={B}!=0'], ('branch_reg', rb, after))
        if sub == 3:
            return ins(f'jralnez {N[rt]},{N[rb]}', [f'c={B}!=0'], ('branch_call_reg', rb, rt, after))
        raise unknown
    if op == 0x26:
        target = (pc + 2 * sign_extend(w & 0x3FFF, 14)) & MASK
        differ = w >> 14 & 1
        return ins(f'{("beq", "bne")[differ]} {N[rt]},{N[ra]},0x{target:x}',
                   [f'c={T}{("==", "!=")[differ]}{A}'], ('branch', target, after))
    if op == 0x27:
        which = w >> 16 & 15
        target = (pc + 2 * sign_extend(w & 0xFFFF, 16)) & MASK
        if which == 0:
            return ins(f'ifcall 0x{target:x}', [], ('ifcall', target, after))
        tests = {2: ('beqz', f'{T}==0'), 3: ('bnez', f'{T}!=0'),
                 4: ('bgez', f'{T}<0x80000000'), 5: ('bltz', f'{T}>=0x80000000'),
                 6: ('bgtz', f'0<{T}<0x80000000'), 7: ('blez', f'not 0<{T}<0x80000000'),
                 12: ('bgezal', f'{T}<0x80000000'), 13: ('bltzal', f'{T}>=0x80000000')}
        if which not in tests:
            raise unknown
        name, test = tests[which]
        return ins(f'{name} {N[rt]},0x{target:x}', [f'c={test}'],
                   ('branch_call' if which >= 12 else 'branch', target, after))
    if op == 0x2D:
        value = sign_extend(w >> 8 & 0x7FF, 11)
        target = (pc + 2 * sign_extend(w & 255, 8)) & MASK
        differ = w >> 19 & 1
        return ins(f'{("beqc", "bnec")[differ]} {N[rt]},{value:#x},0x{target:x}',
                   [f'c={T}{("==", "!=")[differ]}{value & MASK}'], ('branch', target, after))

    # arithmetic with a 15-bit immediate
    immediate = {
        0x28: ('addi', imm15, f'({A}+{imm15})&0xffffffff'),
        0x29: ('subri', imm15, f'({imm15}-{A})&0xffffffff'),
        0x2A: ('andi', uimm15, f'{A}&{uimm15}'),
        0x2B: ('xori', uimm15, f'{A}^{uimm15}'),
        0x2C: ('ori', uimm15, f'{A}|{uimm15}'),
        0x2E: ('slti', imm15, f'1 if {A}<{imm15 & MASK} else 0'),
        0x2F: ('sltsi', imm15, f'1 if ({A}^0x80000000)<{(imm15 & MASK) ^ 0x80000000} else 0'),
        0x33: ('bitci', uimm15, f'{A}&{~uimm15 & MASK}')}
    if op in immediate:
        name, shown, expr = immediate[op]
        return ins(f'{name} {N[rt]},{N[ra]},{shown:#x}', [f'{T}={expr}'])

    if op == 0x32:                                              # system instructions
        sr = w >> 10 & 1023
        sr_name = f'sr{sr >> 7}.{sr >> 3 & 15}.{sr & 7}'
        if sub == 0:
            return ins(f'standby {rd & 3}', [], ('standby', after))
        if sub == 1:
            return ins('cctl', [])
        if sub == 2:
            return ins(f'mfsr {N[rt]},{sr_name}', [f'{T}=mfsr({sr})'])
        if sub == 3:
            if rd == 2:
                return ins(f'setgie.{"de"[rt & 1]}', [f'setgie({rt & 1})'], ('sync', after))
            if rd == 1:
                return ins(f'setend.{"lb"[rt & 1]}', [f'setend({rt & 1})'])
            return ins(f'mtsr {N[rt]},{sr_name}', [f'mtsr({sr},{T})'], ('sync', after))
        if sub == 4:
            return ins('iret', [], ('iret',))
        if sub in (8, 9, 12, 13):
            return ins({8: 'dsb', 9: 'isb', 12: 'msync', 13: 'isync'}[sub], [])
        if sub in (5, 10, 11):
            number = w >> 5 & 0x7FFF
            return ins(f'{ {10: "break", 11: "syscall", 5: "trap"}[sub]} {number}', [f'brk({pc},{number})'])
    raise unknown


def _alu1(w, ins, unknown):
    N = REGISTER_NAMES
    rt, ra, rb, rd, sub = w >> 20 & 31, w >> 15 & 31, w >> 10 & 31, w >> 5 & 31, w & 31
    A, B, old = f'R[{ra}]', f'R[{rb}]', f'R[{rt}]'
    if sub <= 4:
        name, op = ('add', 'sub', 'and', 'xor', 'or')[sub], '+-&^|'[sub]
        if rd:
            expr = f'({A}{op}({B}<<{rd}))&0xffffffff'
        else:
            expr = f'({A}{op}{B})&0xffffffff' if sub < 2 else f'{A}{op}{B}'
        return ins(f'{name}{"_slli" if rd else ""} {N[rt]},{N[ra]},{N[rb]}' + (f',{rd}' if rd else ''),
                   [f'{old}={expr}'])
    if sub in (0x15, 0x1C, 0x1D, 0x1E, 0x1F):
        name, op = {0x15: ('or', '|'), 0x1C: ('add', '+'), 0x1D: ('sub', '-'),
                    0x1E: ('and', '&'), 0x1F: ('xor', '^')}[sub]
        return ins(f'{name}_srli {N[rt]},{N[ra]},{N[rb]},{rd}', [f'{old}=({A}{op}({B}>>{rd}))&0xffffffff'])
    if sub == 9 and rt == ra == rb == 0:
        return ins('nop', [])
    SA, SB = signed(A), signed(B)
    by_reg = f'({B}&31)'
    table = {
        5: ('nor', f'({A}|{B})^0xffffffff'),
        6: ('slt', f'1 if {A}<{B} else 0'),
        7: ('slts', f'1 if ({A}^0x80000000)<({B}^0x80000000) else 0'),
        8: ('slli', f'({A}<<{rb})&0xffffffff'),
        9: ('srli', f'{A}>>{rb}'),
        10: ('srai', f'(({SA})>>{rb})&0xffffffff'),
        11: ('rotri', f'({A}>>{rb}|{A}<<{32 - rb})&0xffffffff'),
        12: ('sll', f'({A}<<{by_reg})&0xffffffff'),
        13: ('srl', f'{A}>>{by_reg}'),
        14: ('sra', f'(({SA})>>{by_reg})&0xffffffff'),
        15: ('rotr', f'({A}>>{by_reg}|{A}<<(32-{by_reg}))&0xffffffff'),
        16: ('seb', f'(({A}&255^128)-128)&0xffffffff'),
        17: ('seh', f'(({A}&65535^32768)-32768)&0xffffffff'),
        18: ('bitc', f'{A}&~{B}'),
        19: ('zeh', f'{A}&65535'),
        20: ('wsbh', f'({A}&0xff00ff)<<8|({A}>>8&0xff00ff)'),
        24: ('sva', f'0 if -0x80000000<=({SA})+({SB})<=0x7fffffff else 1'),
        25: ('svs', f'0 if -0x80000000<=({SA})-(({SB}))<=0x7fffffff else 1'),
        26: ('cmovz', f'{A} if {B}==0 else {old}'),
        27: ('cmovn', f'{A} if {B}!=0 else {old}')}
    if sub in table:
        name, expr = table[sub]
        operand = str(rb) if 8 <= sub <= 11 else N[rb]
        return ins(f'{name} {N[rt]},{N[ra]},{operand}', [f'{old}={expr}'])
    if sub in (22, 23):
        code = [f'q,m=div({A},{B},{int(sub == 22)})']
        if rd != rt:
            code.append(f'R[{rd}]=m')
        code.append(f'{old}=q')
        return ins(f'{("divsr", "divr")[sub - 22]} {N[rt]},{N[rd]},{N[ra]},{N[rb]}', code)
    raise unknown


def _alu2(w, pc, after, ins, unknown):
    N = REGISTER_NAMES
    rt, ra, rb = w >> 20 & 31, w >> 15 & 31, w >> 10 & 31
    which, group = w & 63, w >> 6 & 15
    A, B, old = f'R[{ra}]', f'R[{rb}]', f'R[{rt}]'
    SA, SB = f'({signed(A)})', f'({signed(B)})'
    if group == 0:
        table = {
            0: ('max', f'max({SA},{SB})&0xffffffff'),
            1: ('min', f'min({SA},{SB})&0xffffffff'),
            2: ('ave', f'(({SA}+{SB}+1)>>1)&0xffffffff'),
            3: ('abs', f'abs({SA})&0xffffffff'),
            4: ('clips', f'min(max({SA},{-(1 << rb)}),{(1 << rb) - 1})&0xffffffff'),
            5: ('clip', f'min(max({SA},0),{(1 << rb) - 1})'),
            6: ('clo', f'32-({A}^0xffffffff).bit_length()'),
            7: ('clz', f'32-{A}.bit_length()'),
            8: ('bset', f'{A}|{1 << rb}'),
            9: ('bclr', f'{A}&{~(1 << rb) & MASK}'),
            10: ('btgl', f'{A}^{1 << rb}'),
            11: ('btst', f'{A}>>{rb}&1'),
            0x24: ('mul', f'({A}*{B})&0xffffffff')}
        if which in table:
            name, expr = table[which]
            operand = str(rb) if which in (4, 5, 8, 9, 10, 11) else N[rb]
            return ins(f'{name} {N[rt]},{N[ra]},{operand}', [f'{old}={expr}'])
        if which in (0x20, 0x21):
            usr = rb << 5 | ra
            if which == 0x20:                                   # usr31 is the program counter
                return ins(f'mfusr {N[rt]},usr{usr}', [f'{old}={pc}' if usr == 31 else f'{old}=USR[{usr}]'])
            return ins(f'mtusr {N[rt]},usr{usr}', [f'USR[{usr}]={old}'], ('sync', after) if usr == 28 else None)
        pair = (w >> 21 & 1) * 2                                # 64-bit accumulator d0 or d1
        lo, hi, number = f'USR[{pair}]', f'USR[{pair + 1}]', pair // 2
        put = [f'{lo}=v&0xffffffff', f'{hi}=v>>32&0xffffffff']
        if 0x28 <= which <= 0x2D:
            product = f'{A}*{B}' if which & 1 else f'{SA}*{SB}'
            expr = product if which < 0x2A else f'({lo}|{hi}<<32)' + '+-'[which >= 0x2C] + product
            return ins(f'mul/mac64 op{which:x} d{number},{N[ra]},{N[rb]}', [f'v={expr}'] + put)
        if which in (0x2E, 0x2F):
            return ins(f'div{"s" if which == 0x2E else ""} d{number},{N[ra]},{N[rb]}',
                       [f'q,m=div({A},{B},{int(which == 0x2E)})', f'{lo}=q', f'{hi}=m'])
        if which in (0x31, 0x33, 0x35):
            start = {0x31: '', 0x33: lo + '+', 0x35: lo + '-'}[which]
            return ins(f'm32 op{which:x} d{number},{N[ra]},{N[rb]}', [f'{lo}=({start}{A}*{B})&0xffffffff'])
    if group == 1:
        if which in (0x28, 0x29):
            even = rt & ~1
            product = f'{SA}*{SB}' if which == 0x28 else f'{A}*{B}'
            return ins(f'mul{"s" if which == 0x28 else ""}r64 {N[even]},{N[ra]},{N[rb]}',
                       [f'v={product}', f'R[{even}]=v&0xffffffff', f'R[{even + 1}]=v>>32&0xffffffff'])
        if which in (0x33, 0x35):
            sign = '+' if which == 0x33 else '-'
            return ins(f'{"maddr32" if which == 0x33 else "msubr32"} {N[rt]},{N[ra]},{N[rb]}',
                       [f'{old}=({old}{sign}{A}*{B})&0xffffffff'])
    raise unknown
