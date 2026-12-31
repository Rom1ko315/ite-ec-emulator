"""The published results, checked on the real firmware.

Skipped when it is not there. Get it with:  python -m ec_emulator fetch
"""
import os
import unittest

from ec_emulator import cli, firmware, measured, scenarios, versions, x409ja

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'firmware')


STORED = firmware.stored(FOLDER)


def find_image(digest):
    if digest not in STORED:
        return None
    with open(STORED[digest], 'rb') as file:
        return file.read()


FACTORY = find_image(versions.FACTORY.sha256)
WITH_X515_KEYS = find_image(versions.X515_KEYS_SHA256)


@unittest.skipUnless(FACTORY, 'factory firmware not found: python -m ec_emulator fetch')
class Factory(unittest.TestCase):
    def test_start_up(self):
        result = scenarios.boot(FACTORY)
        self.assertEqual(result['executed_before'], 247340)
        self.assertEqual((result['blocks'], result['kinds'], result['stray']), (830, 101, {}))

    def test_keys_seen_on_the_real_laptop(self):
        for cap, _, expected, got in cli.hardware_check(FACTORY):
            with self.subTest(cap):
                self.assertEqual(got, expected)

    def test_key_table(self):
        keys = scenarios.press_keys(FACTORY)
        self.assertEqual(sum(bool(k.make or k.release) for k in keys), 95)
        self.assertEqual(scenarios.keys_digest(keys), cli.EXPECTED_KEYS['X409JA'])

    def test_charger_words(self):
        phases = [cli.words(phase.charger_writes) for phase in scenarios.bus_standby(FACTORY)]
        self.assertEqual(phases, [
            cli.START_WORDS, '12=0108 3D=333B 12=0109 39=2800 3D=333B', '3F=0800 3C=124E 12=0108 14=0A00 15=20D0',
            '12=0109', '12=0108 14=0C00 15=20D0', '3D=333F 12=8108 12=8109',
            '12=0109 3D=333B 12=0108 14=0C00 15=20D0 3F=0800', '12=0109'])

    def test_battery_blocks_are_read_once(self):
        blocks = [t for phase in scenarios.bus_standby(FACTORY)[:2] for t in phase.transfers if t.protocol == 'block']
        self.assertEqual([t.command for t in blocks], [0x20, 0x22, 0x21])

    def test_status_bit_changes_one_word(self):
        self.assertIn((0x37, 0x9E14), scenarios.bus_running(FACTORY)[0].charger_writes)
        self.assertIn((0x37, 0x9614), scenarios.bus_running(FACTORY, status_bit=False)[0].charger_writes)

    def test_power_button_order(self):
        laptop, pressed_at = scenarios.power_button(FACTORY)
        self.assertEqual(cli.button_order(laptop, pressed_at), versions.FACTORY.button)

    def test_quiet_keys_wake_up(self):
        before, after = (keys for _, keys, _ in scenarios.quiet_keys(FACTORY, watch=0.1))
        self.assertEqual([(k.name, k.make) for k in before], [('F9', b''), ('Left', b'')])
        self.assertEqual([k.make for k in after], [b'\x43', b'\xE0\x4B'])

    def test_a_changed_image_is_searched_not_guessed(self):
        """One changed letter of the version text: unknown image, same code, so the search must find the same addresses."""
        found = versions.recognise(FACTORY[:0x3440] + b'X' + FACTORY[0x3441:])
        self.assertIsNone(found.build)
        self.assertEqual(found.addresses, versions.FACTORY.addresses)

    def test_trace(self):
        start = versions.FACTORY.addresses.main_loop
        steps = scenarios.trace(FACTORY, start, count=30)
        self.assertEqual((len(steps), steps[0].address), (30, start))
        self.assertTrue(any(step.changed for step in steps))
        self.assertIsNone(scenarios.trace(FACTORY, 0x1FFFE, after=0.1))

    def test_waits_forever_for_a_missing_signal(self):
        for missing, stage in (('I1', 0x51), ('I2', 0x56), ('I3', 0x57), ('I4', 0x50), ('chipset', 0x54)):
            with self.subTest(missing):
                laptop, _, traffic = scenarios.power_failure(FACTORY, missing, seconds=10, battery=True)
                self.assertEqual((laptop.stage, traffic), (stage, 0))


class EveryVersion(unittest.TestCase):
    def test_search_agrees_with_the_table(self):
        images = {build.ec: find_image(build.sha256) for build in versions.BUILDS}
        if not any(images.values()):
            self.skipTest('no firmware: python -m ec_emulator versions --fetch')
        for build in versions.BUILDS:
            if images[build.ec]:
                with self.subTest(build.ec):
                    self.assertEqual(versions.search(images[build.ec]), build.addresses)

    def test_search_agrees_with_the_siblings(self):
        """The search may miss an address, but what it finds must be right."""
        images = [(sibling, find_image(sibling.sha256)) for sibling in versions.SIBLINGS]
        if not any(image for _, image in images):
            self.skipTest('no firmware of the X415EA or X515EA, see docs/MEASUREMENT.md')
        for sibling, image in images:
            if image:
                with self.subTest(sibling.ec):
                    known, found = sibling.addresses, versions.search(image)
                    missed = {name for name, address in found.found.items() if address is None}
                    self.assertEqual(missed, {'main_loop'} if sibling.ec == 'X515EAU.204' else set())
                    self.assertEqual(found.found, {**known.found, **dict.fromkeys(missed)})
                    self.assertEqual(found.stage_register, known.stage_register)


class RealBoard(unittest.TestCase):
    """The recording of 31 December 2026, repeated with every firmware of that family that is at hand."""

    def repeat(self, ec):
        sibling = next(s for s in versions.SIBLINGS if s.ec == ec)
        image = find_image(sibling.sha256)
        if image is None:
            self.skipTest(f'no {ec} firmware, see docs/MEASUREMENT.md')
        boot = scenarios.boot(image)
        self.assertEqual((boot['executed_before'], boot['stray']), (sibling.boot_instructions, {}))
        results = list(measured.replay(image))
        self.assertEqual({r.name for r in results}, set(measured.RECORDS))
        self.assertEqual([r.name for r in results if not r.ok], ['keys'] if sibling.board == 'X415EA' else [])
        self.assertTrue(all(r.ok or r.expected_difference for r in results))

    def test_x515eau_204(self):
        self.repeat('X515EAU.204')

    def test_x515ea_309(self):
        self.repeat('X515EA.309')

    def test_x515ea_307(self):
        self.repeat('X515EA.307')

    def test_x415ea_307(self):
        self.repeat('X415EA.307')

    def test_x415ea_308(self):
        self.repeat('X415EA.308')

    def test_x415ea_309(self):
        self.repeat('X415EA.309')


@unittest.skipUnless(WITH_X515_KEYS, 'image with the X515 table not found: python -m ec_emulator swap-keys')
class WithX515Keys(unittest.TestCase):
    def test_key_table(self):
        keys = scenarios.press_keys(WITH_X515_KEYS)
        self.assertEqual(sum(bool(k.make or k.release) for k in keys), 109)
        self.assertEqual(sum(bool(k.make) for k in keys), 107)
        self.assertEqual(scenarios.keys_digest(keys), cli.EXPECTED_KEYS['X515'])

    def test_every_key_prints_itself(self):
        rows = x409ja.HARDWARE_CHECK + x409ja.PREDICTED_ONLY
        keys = scenarios.press_keys(WITH_X515_KEYS, [position for _, position, _ in rows])
        self.assertEqual([key.name for key in keys], [cap for cap, _, _ in rows])


if __name__ == '__main__':
    unittest.main()
