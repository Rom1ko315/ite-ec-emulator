"""Build Micro Claude OS from the sources: the blob for the controller and the UEFI program for the Core i3.

    python -m pip install ziglang==0.17.1        the only thing to install: a C compiler, about 100 MB
    python build_demo.py                         build everything, check it against the pinned fingerprint

It reuses the PROGAR toolchain next door (../progar/src): the compiler wrapper, the RISC-V -> NDS32 translator and the
list of allowed instructions. demo.c + dhry_1.c + dhry_2.c are compiled for RISC-V, translated to NDS32, linked at the
empty tail of the controller image, and every instruction is checked against ALLOWED. The UEFI program is a normal
x86-64 EFI. The number of instructions per Dhrystone loop is measured in the emulator, not typed in by hand.
Nothing here writes to a chip; to put the blob into your own dump use make_bios.py.
"""
import base64
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
REPO = os.path.dirname(HERE)
sys.path[:0] = [SRC, os.path.join(REPO, 'progar', 'src'), REPO]
import build          # from ../progar/src: compiler(), RISCV, UEFI, ALLOWED
import rv2nds         # from ../progar/src: the RISC-V -> NDS32 translator
from ec_emulator import nds32

BASE = 0x18040
# SHA-256 of the controller blob that is flashed (payload/micro_claude_os.json, and what ran on a real laptop).
PINNED = '92cff88c85dfb0a791ced36e259bc34d28d0cd68b23031e95da1f2c402704143'
# The World and the four touched array cells live in the frame region 0x809B0..0x80C00 (no frames while the test runs);
# WIDE=1 keeps the trimmed Dhrystone array below 0x80C00 so the game state is never touched. See the asserts in demo.c.
FIELD = dict(WORLD_AT='0x809B0', WIDE='1', BIG_AT='0x80B04', SHORT='8', LONG='40', SHORTS='800', LONGS='300', ADDS='160')


def make_ec(folder, keyboard=14, extra=(), **change):
    """Compile and translate the controller blob. -> (code, symbols)."""
    os.makedirs(folder, exist_ok=True)
    kb = () if keyboard == 14 else ('-DKEYBOARD_15',)
    options = {**FIELD, **change}
    program = rv2nds.Program()
    # push25 {r6-r10,fp,gp,lp}; jal tick; pop25 and return
    program.code += [('label', 'entry'), ('raw', bytes.fromhex('fc40')), ('call', 'tick'), ('raw', bytes.fromhex('fcc0'))]
    for n, source in enumerate(('demo.c', 'dhry_1.c', 'dhry_2.c')):     # the two Dhrystone files apart, as the benchmark asks
        listing = os.path.join(folder, f'kb{keyboard}_{n}.s')
        build.compiler([*build.RISCV, *(f'-D{k}={v}' for k, v in options.items()), *kb, *extra, '-o', listing, os.path.join(SRC, source)])
        with open(listing, encoding='utf-8') as file:
            program.assemble(file.read().replace('.L', f'.L{n}_'))
    code, symbols, _ = program.link(BASE, 0x80D00, 0)          # 0: the compiler puts no variables in RAM by itself
    end = BASE + 8 + sum(4 * i[1] for i in program.code if i[0] == 'code')
    rv2nds.verify(code, BASE, end, nds32.decode, build.ALLOWED)
    return code, symbols


def bench(folder, runs=100):
    """Run the Dhrystone of the blob in the NDS32 emulator: checks the answers and counts instructions per loop."""
    from ec_emulator.cpu import Cpu
    code, sym = make_ec(folder)
    if hashlib.sha256(code).hexdigest() != PINNED:
        raise SystemExit('the built blob does not match the pinned fingerprint (payload/micro_claude_os.json)')
    image = bytearray(b'\xff' * 0x20000)
    image[BASE:BASE + len(code)] = code
    cpu = Cpu(bytes(image))

    def call(where, *args):
        for i, a in enumerate(args):
            cpu.R[i] = a
        cpu.R[31], cpu.R[30], cpu.pc = 0x817F0, 0x1000, sym[where]
        before = cpu.executed
        cpu.run(stop_at=0x1000)
        return cpu.executed - before, cpu.R[0]
    call('dhry_setup')
    first, _ = call('dhry_runs', runs)
    second, _ = call('dhry_runs', runs)
    wrong = call('dhry_wrong', 2 * runs)[1]
    adds_n = int(FIELD['ADDS'])
    adds_cmds, adds_val = call('additions', 0, 1, adds_n)
    assert first == second and wrong == 0 and adds_val == 64 * adds_n, 'the Dhrystone check in the emulator failed'
    return dict(code=code, per_run=first / runs, adds_cmds=adds_cmds)


def write_payload(code):
    b64 = base64.b64encode(code).decode('ascii')
    data = {'micro_claude_os': {
        'note': 'Our own code only: menu, PROGAR, WIRE, Dhrystone, morse, shell. Base 0x18040 in the controller image. '
                'Built by build.py; SHA-256 checked on load.',
        'base': BASE, 'size': len(code), 'sha256': hashlib.sha256(code).hexdigest(),
        'code': [b64[i:i + 120] for i in range(0, len(b64), 120)]}}
    with open(os.path.join(HERE, 'payload', 'micro_claude_os.json'), 'w', encoding='utf-8', newline='\n') as file:
        json.dump(data, file, ensure_ascii=False, indent=1)
        file.write('\n')


def make_uefi(folder, i3_runs=30_000_000):
    """The one EFI program the Core i3 runs: it draws the game and shows the Dhrystone result."""
    os.makedirs(folder, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        r = bench(scratch)
    commands = round(r['per_run'] * 100)          # instructions per 100 loops (as the on-screen stopwatch expects)
    target = os.path.join(folder, 'BOOTX64.EFI')
    build.compiler([*build.UEFI, '-I', SRC,
                    f'-DSHORT={FIELD["SHORT"]}', f'-DLONG={FIELD["LONG"]}',
                    f'-DEC_COMMANDS={commands}ull', f'-DEC_ADDS={r["adds_cmds"]}', f'-DI3_RUNS={i3_runs}',
                    '-fwrapv', '-o', target,
                    *(os.path.join(SRC, x) for x in ('demo_uefi.c', 'dhry_1.c', 'dhry_2.c'))])
    return target, commands, r['adds_cmds']


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    with tempfile.TemporaryDirectory() as scratch:
        code, symbols = make_ec(scratch)
    got = hashlib.sha256(code).hexdigest()
    print(f'controller blob: {len(code)} bytes, base {hex(BASE)}, sha256 {got}')
    print('  matches the flashed blob' if got == PINNED else '  WARNING: does not match the pinned fingerprint')
    write_payload(code)
    print('  payload/micro_claude_os.json written')
    target, commands, adds = make_uefi(os.path.join(HERE, 'usb', 'demo'))
    print(f'UEFI program: {target} ({os.path.getsize(target)} bytes); {commands} instructions per 100 Dhrystone loops')


if __name__ == '__main__':
    main()
