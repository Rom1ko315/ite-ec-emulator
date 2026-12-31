"""Chip peripherals driven register by register, the way firmware drives them. No firmware needed."""
import unittest

from ec_emulator.board import Board, INT_TICK_TIMER
from ec_emulator.laptop import Charger
from ec_emulator.smbus import BYTE_DONE, FINISH, LAST_BYTE, NACK, START, Device

BASE = 0xF01C00
STATUS, CONTROL, COMMAND, ADDRESS, DATA0, DATA1, BLOCK = range(BASE, BASE + 7)
WORD, BLOCK_PROTOCOL, RAW = 3 << 2, 5 << 2, 7 << 2


class Smbus(unittest.TestCase):
    def setUp(self):
        self.board = Board(b'\0' * 64, speed=1_000_000)
        self.bus = self.board.smbus
        self.bus.devices[0, 0x0B] = Device({0x20: b'MAKER', 0x16: 0x1234})

    def let_time_pass(self):
        """Run the events only: no code is involved."""
        self.board.sleeping = True
        self.board.run(seconds=0.002)

    def start(self, address, command, protocol):
        self.board.write8(ADDRESS, address)
        self.board.write8(COMMAND, command)
        self.board.write8(CONTROL, START | protocol)
        self.let_time_pass()

    def test_word_read(self):
        self.start(0x17, 0x16, WORD)
        self.assertEqual(self.board.read8(STATUS), FINISH)
        self.assertEqual((self.board.read8(DATA0), self.board.read8(DATA1)), (0x34, 0x12))
        self.assertEqual(str(self.bus.log[0]), 'S 16 16 Sr 17 34 12 P')

    def test_word_write(self):
        self.board.write8(DATA0, 0xCD)
        self.board.write8(DATA1, 0xAB)
        self.start(0x16, 0x14, WORD)
        self.assertEqual(self.bus.devices[0, 0x0B].registers[0x14], 0xABCD)
        self.assertEqual(str(self.bus.log[0]), 'S 16 14 CD AB P')

    def test_nobody_answers(self):
        self.start(0x12, 0x3F, WORD)
        self.assertEqual(self.board.read8(STATUS), NACK)
        self.assertFalse(self.bus.log[0].answered)

    def test_nobody_answers_a_raw_transfer(self):
        """Bit 20 again. Up to version 1.2.0 this was bit 08, which means a broken bus."""
        self.start(0x12, 0, RAW)
        self.assertEqual(self.board.read8(STATUS) & 0x28, 0x20)
        self.assertFalse(self.bus.log[0].answered)

    def test_start_bit_reads_back_as_zero(self):
        self.start(0x17, 0x16, WORD)
        self.assertEqual(self.board.read8(CONTROL), WORD)

    def test_block_read_is_not_repeated(self):
        """The bug of the first version. Setting LAST_BYTE by read-modify-write restarted the block."""
        self.start(0x17, 0x20, BLOCK_PROTOCOL)
        received = []
        while self.board.read8(STATUS) & BYTE_DONE:
            left = self.board.read8(DATA0) - len(received)
            received.append(self.board.read8(BLOCK))
            if left <= 2:
                self.board.write8(CONTROL, self.board.read8(CONTROL) | LAST_BYTE)
            self.board.write8(STATUS, 0xFC)
            self.let_time_pass()
        self.assertEqual(bytes(received), b'MAKER')
        self.assertEqual(self.board.read8(STATUS), FINISH)
        self.assertEqual(len(self.bus.log), 1)


class ChargerChip(unittest.TestCase):
    def test_adapter_bit_follows_the_adapter(self):
        """Recorded on a real board: 9E14 comes back with the adapter, 9610 is written without it."""
        charger = Charger()
        charger.write(0x37, [0x10, 0x96])
        self.assertEqual(charger.read(0x37, 2), [0x10, 0x9E])
        charger.adapter = False
        self.assertEqual(charger.read(0x37, 2), [0x10, 0x96])


class Pins(unittest.TestCase):
    def setUp(self):
        self.board = Board(b'\0' * 64)

    def test_output_and_input(self):
        board = self.board
        board.write8(0xF01610, 0x40)            # A0 becomes an output, A1 stays an input
        board.write8(0xF01601, 0x01)
        self.assertEqual(board.output('A0'), 1)
        self.assertEqual([e[1:] for e in board.events], [('output', 'A0', 1)])
        board.set_input('A1', 0)
        self.assertEqual(board.read8(0xF01601) & 3, 0b01)

    def test_keyboard_column(self):
        self.board.pressed = {(6, 4)}
        self.assertEqual(self.board.read8(0xF01D16), 0xEF)
        self.assertEqual(self.board.read8(0xF01D15), 0xFF)


class Timer(unittest.TestCase):
    def test_tick_period(self):
        """The two reload values used by the X409JA firmware: about 33 ms and 5 ms."""
        for reload, milliseconds in ((0x0441, 33.3), (0x00A3, 5.0)):
            board, fired = Board(b'\0' * 64, speed=1_000_000), []
            board.raise_interrupt = lambda number: fired.append((number, board.time * 1000))
            board.write8(0xF01F11, reload >> 8)
            board.write8(0xF01F12, reload & 255)
            board.sleeping = True
            board.run(seconds=0.1)
            self.assertEqual(fired[0][0], INT_TICK_TIMER)
            self.assertAlmostEqual(fired[1][1] - fired[0][1], milliseconds, delta=0.1)


if __name__ == '__main__':
    unittest.main()
