"""The scripts of progar/. No firmware is needed: a made-up image takes its place."""
import contextlib
import hashlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'progar'))
import make_bios            # noqa: E402

HOOK = 0x3046


def controller():
    """An invented 128 KB image: a mark, an empty instruction, an empty tail."""
    ec = bytearray(b'\x11' * 0x18000 + b'\xff' * 0x8000)
    ec[HOOK:HOOK + 4] = make_bios.NOP
    ec[0x80:0x90] = bytes.fromhex('a5a5a5a5a5a5a69485120000aa7f5555')
    ec[0x8A:0x8C] = make_bios.signature(bytes(ec))
    return bytes(ec)


def chip(ec):
    data = bytearray(b'\x22' * make_bios.CHIP)
    data[0x10:0x14] = b'\x5a\xa5\xf0\x0f'
    data[0x600000:0x620000] = ec
    return bytes(data)


class Progar(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = lambda name: os.path.join(folder.name, name)
        self.ec = controller()
        known = mock.patch.dict(make_bios.FIRMWARE, {hashlib.sha256(self.ec).hexdigest(): ('INVENTED.001', HOOK, False)})
        known.start()
        self.addCleanup(known.stop)
        self.save('a', chip(self.ec))
        self.save('b', chip(self.ec))

    def save(self, name, data):
        with open(self.path(name), 'wb') as file:
            file.write(data)

    def load(self, name):
        with open(self.path(name), 'rb') as file:
            return file.read()

    def run_it(self, function, *names, **more):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            function(*map(self.path, names), **more)
        return out.getvalue()

    def refuses(self, words, function, *names, **more):
        with self.assertRaisesRegex(make_bios.Stop, words):
            self.run_it(function, *names, **more)

    def test_the_sum_is_the_known_one(self):
        self.assertEqual(make_bios.crc16(b'123456789'), 0xAEE7)         # the published check value of this CRC-16

    def test_only_three_places_change(self):
        for keyboard in (14, 15):
            name = f'new{keyboard}'
            self.run_it(make_bios.build, 'a', 'b', name, keyboard=keyboard)
            old, new = self.load('a'), self.load(name)
            game = make_bios.games()[f'kb{keyboard}']
            places = ((0x60008A, 2), (0x600000 + HOOK, 4), (0x600000 + game['base'], game['size']))
            self.assertEqual(len(new), len(old))
            self.assertFalse([i for i in range(0x600000, 0x620000) if old[i] != new[i] and not any(a <= i < a + n for a, n in places)])
            self.assertEqual((old[:0x600000], old[0x620000:]), (new[:0x600000], new[0x620000:]))
            ec = new[0x600000:0x620000]
            self.assertEqual(make_bios.signature(ec), ec[0x8A:0x8C])
            self.assertEqual(self.load('a'), chip(self.ec))             # the read itself is untouched

    def test_it_refuses(self):
        self.refuses('same file twice', make_bios.build, 'a', 'a', 'x', keyboard=14)
        bad = bytearray(chip(self.ec))
        bad[0x700000] ^= 1
        self.save('bad', bad)
        self.refuses('differ in 1', make_bios.build, 'a', 'bad', 'x', keyboard=14)
        foreign = bytearray(chip(self.ec))
        foreign[0x610000] ^= 1
        self.save('foreign', foreign)
        self.refuses('not one of the six', make_bios.check, 'foreign', second=None, keyboard=14)
        self.save('empty', b'\xff' * make_bios.CHIP)
        self.refuses('empty', make_bios.check, 'empty', second=None, keyboard=14)
        self.save('half', chip(self.ec)[:make_bios.CHIP // 2])
        self.refuses('exactly 16 MB', make_bios.check, 'half', second=None, keyboard=14)
        self.refuses('already exists', make_bios.build, 'a', 'b', 'half', keyboard=14)
        self.assertFalse(os.path.exists(self.path('x')))

    def test_verify(self):
        self.run_it(make_bios.build, 'a', 'b', 'new', keyboard=14)
        self.assertIn('exactly', self.run_it(make_bios.verify, 'new', 'new'))
        self.refuses('DO NOT power', make_bios.verify, 'new', 'a')
        self.refuses('already in this file', make_bios.check, 'new', second=None, keyboard=14)


if __name__ == '__main__':
    unittest.main()
