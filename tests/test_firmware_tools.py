"""Extraction, checks and messages on made-up files. No firmware needed."""
import io
import os
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from ec_emulator import cli, firmware, keyboard_swap, versions


def fake_image():
    image = bytearray(firmware.EC_SIZE)
    image[0x90:0xA0] = b'ITE8999-EC-V0.00'
    return bytes(image)


def container(size, offset):
    data = bytearray(size)
    data[offset:offset + firmware.EC_SIZE] = fake_image()
    return bytes(data)


def run_cli(*arguments):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(list(arguments))
    return code, out.getvalue(), err.getvalue()


class Extraction(unittest.TestCase):
    def test_every_kind_of_file(self):
        update = container(firmware.UPDATE_FILE_SIZE, firmware.UPDATE_FILE_OFFSET)
        packed = io.BytesIO()
        with zipfile.ZipFile(packed, 'w', zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('BIOS.300', update)
        cases = {'update': update, 'zip': packed.getvalue(), 'image': fake_image(),
                 'dump': container(firmware.CHIP_DUMP_SIZE, firmware.CHIP_DUMP_OFFSET),
                 'unusual offset': container(3_000_000, 0x12340)}
        for name, data in cases.items():
            with self.subTest(name):
                self.assertEqual(firmware.extract(data)[0], fake_image())

    def test_wrong_file(self):
        with self.assertRaises(firmware.FirmwareError):
            firmware.extract(b'not a BIOS' * 1000)

    def test_download_with_wrong_checksum_is_refused(self):
        reply = mock.MagicMock()
        reply.__enter__.return_value.read.return_value = b'something else'
        with mock.patch('urllib.request.urlopen', return_value=reply):
            with self.assertRaisesRegex(firmware.FirmwareError, 'Nothing was saved'):
                firmware.download(show=lambda text: None)


class UnknownVersion(unittest.TestCase):
    """An image that is not known must never be run with the addresses of a known one."""

    def test_nothing_is_assumed(self):
        found = versions.recognise(fake_image())
        self.assertIsNone(found.build)
        self.assertEqual(len(found.addresses.missing()), len(versions.TITLES))
        self.assertIn('not found in its code', firmware.advice(fake_image()))

    def test_commands_that_need_addresses_refuse(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'ec.bin')
            with open(path, 'wb') as file:
                file.write(fake_image())
            for command in ('keys', 'smbus', 'power', 'power-fail', 'quiet-keys', 'hardware-check', 'check'):
                with self.subTest(command):
                    code, out, err = run_cli(command, '--firmware', path)
                    self.assertEqual(code, 2)
                    self.assertIn('WARNING', out)
                    self.assertTrue('was not found' in err or 'no published results' in err, err)

    def test_releases_and_builds_belong_together(self):
        self.assertEqual({bios for build in versions.BUILDS for bios in build.bios}, set(versions.RELEASES))


class CommandLine(unittest.TestCase):
    def test_no_firmware(self):
        with tempfile.TemporaryDirectory() as folder:
            code, _, err = run_cli('boot', '--firmware', os.path.join(folder, 'ec.bin'))
        self.assertEqual(code, 2)
        self.assertIn('python -m ec_emulator fetch', err)
        self.assertNotIn('Traceback', err)

    def test_whole_dump_instead_of_an_image(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'dump.bin')
            with open(path, 'wb') as file:
                file.write(bytes(1000))
            code, _, err = run_cli('boot', '--firmware', path)
        self.assertEqual(code, 2)
        self.assertIn('extract', err)

    def test_extract_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            source, out = os.path.join(folder, 'in.bin'), os.path.join(folder, 'out.bin')
            for path, data in ((source, fake_image()), (out, b'precious')):
                with open(path, 'wb') as file:
                    file.write(data)
            code, _, err = run_cli('extract', source, '--out', out)
            self.assertEqual(code, 2)
            with open(out, 'rb') as file:
                self.assertEqual(file.read(), b'precious')


class KeyboardSwap(unittest.TestCase):
    def test_refuses_anything_but_the_factory_image(self):
        for target in (fake_image(), b'short'):
            with self.assertRaises(firmware.FirmwareError):
                keyboard_swap.swap(target, bytes(1000))


if __name__ == '__main__':
    unittest.main()
