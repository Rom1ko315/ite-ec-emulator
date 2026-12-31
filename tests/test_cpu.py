"""The NDS32 core on tiny hand-made programs. No firmware needed.

The encodings are assembled here by hand from the instruction formats, so the
decoder is checked against something other than itself.
"""
import unittest

from ec_emulator import nds32
from ec_emulator.cpu import Cpu, EmulatorStop, SR_INT_MASK, SR_PSW

RAM = 0x80000


# --- a very small assembler: 32-bit formats -------------------------------------
def word(value):
    return value.to_bytes(4, 'big')


def half(value):
    return value.to_bytes(2, 'big')


def imm(op, rt, ra, value):             # opcode | rt | ra | 15-bit immediate
    return word(op << 25 | rt << 20 | ra << 15 | value & 0x7FFF)


def alu1(sub, rt, ra, rb, shift=0):
    return word(0x20 << 25 | rt << 20 | ra << 15 | rb << 10 | shift << 5 | sub)


def movi(rt, value):
    return word(0x22 << 25 | rt << 20 | value & 0xFFFFF)


def sethi(rt, value):                   # loads value << 12
    return word(0x23 << 25 | rt << 20 | value)


def jump(distance, link=False):
    return word(0x24 << 25 | link << 24 | distance // 2 & 0xFFFFFF)


def branch_zero(which, rt, distance):   # 2 = beqz, 3 = bnez, 4 = bgez, 5 = bltz
    return word(0x27 << 25 | rt << 20 | which << 16 | distance // 2 & 0xFFFF)


RET = word(0x25 << 25 | 30 << 10 | 1 << 5)      # ret lp
STANDBY = word(0x32 << 25)
IRET = word(0x32 << 25 | 4)


def run(*code, setup=None, **registers):
    """Run a program to its end. A jump-to-itself is put after it as the finish line."""
    program = b''.join(code)
    cpu = Cpu(program + jump(0) + bytes(60), speed=1000)
    for name, value in registers.items():
        cpu.R[int(name[1:])] = value
    if setup:
        setup(cpu)
    if not cpu.run(seconds=1, stop_at=len(program)):
        raise AssertionError('the program did not reach its end')
    return cpu


class Arithmetic(unittest.TestCase):
    def test_constants(self):
        cpu = run(movi(0, -2), sethi(1, 0x12345), imm(0x2C, 1, 1, 0x678))
        self.assertEqual(cpu.R[0], 0xFFFFFFFE)
        self.assertEqual(cpu.R[1], 0x12345678)

    def test_addition_wraps_at_32_bits(self):
        self.assertEqual(run(alu1(0, 2, 0, 1), r0=0xFFFFFFFF, r1=2).R[2], 1)

    def test_subtraction_goes_negative(self):
        self.assertEqual(run(alu1(1, 2, 0, 1), r0=1, r1=2).R[2], 0xFFFFFFFF)

    def test_add_with_shift(self):
        self.assertEqual(run(alu1(0, 2, 0, 1, shift=4), r0=1, r1=2).R[2], 0x21)

    def test_signed_and_unsigned_compare(self):
        self.assertEqual(run(alu1(6, 2, 0, 1), r0=0xFFFFFFFF, r1=1).R[2], 0)    # slt, unsigned
        self.assertEqual(run(alu1(7, 2, 0, 1), r0=0xFFFFFFFF, r1=1).R[2], 1)    # slts, signed: -1 < 1

    def test_shifts(self):
        self.assertEqual(run(alu1(10, 2, 0, 4), r0=0x80000000).R[2], 0xF8000000)    # arithmetic
        self.assertEqual(run(alu1(9, 2, 0, 4), r0=0x80000000).R[2], 0x08000000)     # logical
        self.assertEqual(run(alu1(11, 2, 0, 8), r0=0x12345678).R[2], 0x78123456)    # rotate

    def test_sign_extension(self):
        self.assertEqual(run(alu1(16, 2, 0, 0), r0=0x1234_5680).R[2], 0xFFFFFF80)
        self.assertEqual(run(alu1(17, 2, 0, 0), r0=0x1234_8000).R[2], 0xFFFF8000)

    def test_signed_division(self):
        cpu = run(alu1(22, 2, 0, 1, shift=3), r0=-7 & 0xFFFFFFFF, r1=2)     # quotient r2, remainder r3
        self.assertEqual((cpu.R[2], cpu.R[3]), (-3 & 0xFFFFFFFF, -1 & 0xFFFFFFFF))

    def test_division_by_zero_stops(self):
        with self.assertRaises(EmulatorStop):
            run(alu1(22, 2, 0, 1), r0=1, r1=0)


class ShortInstructions(unittest.TestCase):
    def test_movi55_and_mov55(self):
        cpu = run(half(0x8400 | 3 << 5 | 0x1F), half(0x8000 | 4 << 5 | 3))      # movi55 r3,-1; mov55 r4,r3
        self.assertEqual((cpu.R[3], cpu.R[4]), (0xFFFFFFFF, 0xFFFFFFFF))

    def test_add333(self):
        self.assertEqual(run(half(0x9800 | 2 << 6 | 0 << 3 | 1), r0=5, r1=6).R[2], 11)

    def test_four_bit_register_field(self):
        self.assertEqual(run(half(0x8C00 | 12 << 5 | 7), r16=1).R[16], 8)       # addi45: field 12 is r16

    def test_mixed_lengths(self):
        cpu = run(half(0x8400 | 0 << 5 | 1), movi(1, 2), half(0x8400 | 2 << 5 | 3))
        self.assertEqual(cpu.R[:3], [1, 2, 3])
        self.assertEqual(cpu.pc, 8)

    def test_push_and_pop(self):
        push, pop = half(0xFC00 | 1), half(0xFC80 | 1)          # push25 / pop25 {r6,fp,gp,lp}, 8 bytes extra
        cpu = run(push, movi(6, 0), r6=77, r31=RAM + 0x100)
        self.assertEqual(cpu.R[31], RAM + 0x100 - 16 - 8)
        self.assertEqual(int.from_bytes(cpu.mem[RAM + 0x100 - 16:RAM + 0x100 - 12], 'little'), 77)
        cpu = run(push, movi(6, 0), pop, r6=77, r30=8, r31=RAM + 0x100)      # pop25 returns to lp = the end
        self.assertEqual((cpu.R[6], cpu.R[31], cpu.pc), (77, RAM + 0x100, 8))


class Memory(unittest.TestCase):
    def test_data_is_little_endian(self):
        cpu = run(imm(0x0A, 0, 1, 1), imm(0x00, 2, 1, 4), r0=0x11223344, r1=RAM)    # swi [r1+4]; lbi [r1+4]
        self.assertEqual(bytes(cpu.mem[RAM + 4:RAM + 8]), b'\x44\x33\x22\x11')
        self.assertEqual(cpu.R[2], 0x44)

    def test_signed_load(self):
        cpu = run(imm(0x10, 2, 1, 0), r1=RAM, setup=lambda c: c.mem.__setitem__(RAM, 0x80))
        self.assertEqual(cpu.R[2], 0xFFFFFF80)

    def test_post_increment(self):
        cpu = run(imm(0x06, 2, 1, 1), r1=RAM, setup=lambda c: c.mem.__setitem__(RAM, 9))    # lwi.bi
        self.assertEqual((cpu.R[2], cpu.R[1]), (9, RAM + 4))

    def test_firmware_is_read_only(self):
        cpu = run(imm(0x08, 0, 1, 0), r0=0x55, r1=0x20)
        self.assertEqual(cpu.mem[0x20], 0)
        self.assertEqual(sum(cpu.stray_accesses.values()), 1)

    def test_io_hooks(self):
        seen = []

        def setup(cpu):
            cpu.write_hooks[0x1234] = lambda offset, value: seen.append((offset, value))
            cpu.read_hooks[0x1235] = lambda offset: 0xAB
        cpu = run(imm(0x08, 0, 1, 0), imm(0x00, 2, 1, 1), r0=0x55, r1=0xF01234, setup=setup)
        self.assertEqual(seen, [(0x1234, 0x55)])
        self.assertEqual(cpu.R[2], 0xAB)


class Flow(unittest.TestCase):
    def test_loop(self):
        # r0 = 0; r1 = 5;  loop: r0 += r1; r1 -= 1; if r1 != 0 goto loop
        cpu = run(movi(0, 0), movi(1, 5), alu1(0, 0, 0, 1), imm(0x28, 1, 1, -1), branch_zero(3, 1, -8))
        self.assertEqual(cpu.R[0], 15)
        self.assertEqual(cpu.executed, 2 + 3 * 5)

    def test_call_and_return(self):
        #         0: jal 12              4: r1 = 7   8: j 20    12: r0 = 9     16: ret
        cpu = run(jump(12, link=True), movi(1, 7), jump(12), movi(0, 9), RET)
        self.assertEqual((cpu.R[0], cpu.R[1], cpu.R[30]), (9, 7, 4))

    def test_unknown_instruction_is_never_skipped(self):
        with self.assertRaises(nds32.UnknownInstruction):
            run(word(0x3F << 25))

    def test_sleep_and_interrupt(self):
        """STANDBY stops the clock-hungry loop; an interrupt runs its handler and returns."""
        program = bytearray(0x100)
        program[0:12] = STANDBY + movi(5, 1) + jump(0)
        program[0x28:0x30] = movi(6, 42) + IRET
        cpu = Cpu(bytes(program), speed=1000)
        cpu.SR[SR_PSW] |= 1
        cpu.SR[SR_INT_MASK] = 2
        line = []
        cpu.interrupt_pending = lambda: bool(line) and cpu.R[6] == 0
        cpu.at(0.5, lambda: line.append(1))
        cpu.run(seconds=1, stop_at=8)
        self.assertEqual((cpu.R[6], cpu.R[5], cpu.interrupts), (42, 1, 1))
        self.assertGreaterEqual(cpu.time, 0.5)
        self.assertLess(cpu.executed, 10)

    def test_one_step_is_one_instruction(self):
        code = [movi(0, 0), movi(1, 5), alu1(0, 0, 0, 1), imm(0x28, 1, 1, -1), branch_zero(3, 1, -8)]
        whole, cpu = run(*code), Cpu(b''.join(code) + jump(0) + bytes(60), speed=1000)
        seen = []
        while cpu.pc != 20:
            seen.append(cpu.pc)
            cpu.step()
            self.assertEqual(cpu.executed, len(seen))
        self.assertEqual(seen, [0, 4] + [8, 12, 16] * 5)
        self.assertEqual((cpu.R, cpu.clock), (whole.R, whole.clock))
        self.assertEqual(cpu.blocks, {})                    # the short blocks do not get into the normal run
        cpu.run(instructions=1)
        self.assertEqual(cpu.block_limit, 64)

    def test_a_step_waits_while_the_core_sleeps(self):
        cpu = Cpu(STANDBY + movi(5, 1) + jump(0) + bytes(60), speed=1000)
        line = []
        cpu.interrupt_pending = lambda: bool(line)
        cpu.at(0.5, lambda: line.append(1))
        cpu.step(2)
        self.assertEqual((cpu.R[5], cpu.executed), (1, 2))
        self.assertGreaterEqual(cpu.time, 0.5)

    def test_sleep_with_nothing_to_wake_it_is_reported(self):
        with self.assertRaises(EmulatorStop):
            Cpu(STANDBY + bytes(60)).run()       # no events, no interrupts


class EveryEncoding(unittest.TestCase):
    def test_generated_code_is_valid_python(self):
        """Every 16-bit encoding either decodes to code that compiles or is refused."""
        decoded = 0
        for value in range(0x8000, 0x10000):
            try:
                instruction = nds32.decode(half(value).ljust(4, b'\0').__getitem__, 0)
            except nds32.UnknownInstruction:
                continue
            compile('\n'.join(instruction.code), 'test', 'exec')
            decoded += 1
        self.assertGreater(decoded, 30000)


if __name__ == '__main__':
    unittest.main()
