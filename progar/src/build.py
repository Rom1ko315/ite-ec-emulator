"""Build everything from the sources: the game for the controller and the two UEFI programs.

    python -m pip install ziglang==0.17.1            the only thing to install: a C compiler, about 100 MB
    python progar/src/build.py OUT_FOLDER            build into a new folder and compare with what is published
    python progar/src/build.py OUT_FOLDER --publish  also replace payload/games.json and usb/*/BOOTX64.EFI

clang has no code generator for the NDS32 core, so it compiles for RISC-V and rv2nds.py translates the assembly text.
Every instruction that comes out is decoded back by the emulator of this repository and must be in ALLOWED.
"""
import base64
import hashlib
import json
import os
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
PROGAR = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.dirname(PROGAR)]
import rv2nds                               # noqa: E402
from ec_emulator import nds32               # noqa: E402

RISCV = ['-target', 'riscv32-freestanding-none', '-mcpu=generic_rv32+e+m-c-a-f-d-i+reserve_x7', '-mabi=ilp32e', '-ffreestanding', '-fno-builtin',
         '-fno-sanitize=all', '-fno-jump-tables', '-fno-pic', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables', '-fwrapv', '-g0', '-Wall',
         '-Wno-parentheses', '-O2', '-S']
UEFI = ['-target', 'x86_64-uefi', '-nostdlib', '-ffreestanding', '-fno-builtin', '-mno-red-zone', '-fno-stack-protector', '-fno-sanitize=all',
        '-Wall', '-Wno-parentheses', '-O2', '-Wl,--subsystem,efi_application']
# Instructions the factory firmware was seen executing, plus slts, a basic NDS32 instruction
ALLOWED = set('jal movi55 sethi sbi lbi addi push25 movi mov55 pop25 andi lhi ori shi lwi swi slti sltsi slli srli srai sll srl sra add sub and or '
              'xor xori mul divr divsr slt j jr jral beq bne beqz bnez bgez bltz blez bgtz lbsi lhsi subri nop slts'.split())
GAMES = {'board': (0x16940, [], 'exactly what ran on the real laptop, 14-inch keyboard'),
         'kb14': (0x18040, [], '14-inch keyboard, other firmware versions'),
         'kb15': (0x18040, ['-DKEYBOARD_15'], '15-inch keyboard')}


def compiler(arguments):
    done = subprocess.run([sys.executable, '-m', 'ziglang', 'cc', *arguments], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if done.returncode:
        sys.exit(done.stderr or 'the compiler did not start: python -m pip install ziglang==0.17.1')


def game(folder, name):
    base, extra, _ = GAMES[name]
    listing = os.path.join(folder, name + '.s')
    compiler([*RISCV, *extra, '-o', listing, os.path.join(HERE, 'progar.c')])
    program = rv2nds.Program()
    # push25 {r6-r10,fp,gp,lp}; jal tick; pop25 and return
    program.code += [('label', 'entry'), ('raw', bytes.fromhex('fc40')), ('call', 'tick'), ('raw', bytes.fromhex('fcc0'))]
    with open(listing, encoding='utf-8') as file:
        program.assemble(file.read())
    code, _, _ = program.link(base, 0x80D00, 0)             # 0: the compiler may not place variables in RAM by itself
    end = base + 8 + sum(4 * item[1] for item in program.code if item[0] == 'code')
    rv2nds.verify(code, base, end, nds32.decode, ALLOWED)
    return code


def code_of(data):
    """The sections of a UEFI program without the debug names, which depend on the name of the output file."""
    at = int.from_bytes(data[0x3C:0x40], 'little')
    count, optional = int.from_bytes(data[at + 6:at + 8], 'little'), int.from_bytes(data[at + 20:at + 22], 'little')
    out = []
    for i in range(count):
        head = data[at + 24 + optional + 40 * i:][:40]
        size, start = int.from_bytes(head[16:20], 'little'), int.from_bytes(head[20:24], 'little')
        if head[:5] == b'.text':
            out.append(data[start:start + size])
    return out


def main():
    arguments = [a for a in sys.argv[1:] if a != '--publish']
    if len(arguments) != 1:
        sys.exit(__doc__)
    folder, publish = arguments[0], '--publish' in sys.argv
    os.makedirs(folder, exist_ok=True)
    table = {}
    for name, (base, _, note) in GAMES.items():
        code = game(folder, name)
        table[name] = dict(note=note, base=base, size=len(code), sha256=hashlib.sha256(code).hexdigest(),
                           code=textwrap.wrap(base64.b64encode(code).decode(), 120))
    text = json.dumps(table, indent=1) + '\n'
    published = os.path.join(PROGAR, 'payload', 'games.json')
    with open(published, encoding='utf-8') as file:
        old = json.load(file)
    for name in GAMES:
        print(f"{name}: {table[name]['size']} bytes,", 'the same as published' if table[name]['sha256'] == old[name]['sha256'] else 'DIFFERS from the published one')
    for kind, source in (('probe', 'probe_uefi.c'), ('game', 'screen_uefi.c')):
        target = os.path.join(folder, kind + '.efi')
        compiler([*UEFI, '-I', HERE, '-o', target, os.path.join(HERE, source)])
        with open(target, 'rb') as new, open(os.path.join(PROGAR, 'usb', kind, 'BOOTX64.EFI'), 'rb') as file:
            fresh = new.read()
            print(f'{kind}.efi: {len(fresh)} bytes,', 'the same code as published' if code_of(fresh) == code_of(file.read()) else 'DIFFERS from the published one')
        if publish:
            with open(os.path.join(PROGAR, 'usb', kind, 'BOOTX64.EFI'), 'wb') as file:
                file.write(fresh)
    if publish:
        with open(published, 'w', encoding='utf-8', newline='\n') as file:
            file.write(text)
        print('published files replaced')


if __name__ == '__main__':
    main()
