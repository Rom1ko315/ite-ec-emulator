"""What a logic analyser recorded on a real ASUS X415EA, and the runs that must repeat it.

Recorded on 31 December 2026; the whole story, with the mistakes, is in docs/MEASUREMENT.md. Only words to and from
the charger, two sensor bytes and times are kept here. The name in the real battery is not: what matters to the
firmware is its seventh letter, "d", so the battery below has an invented name with the same letter in that place.

Notation: W3F=0800 the controller wrote, R12=0108 it read, S = temperature sensor.
"""
from typing import NamedTuple

from .laptop import BATTERY, CHARGER, Laptop, make_battery
from .scenarios import press_keys
from .smbus import Device
from .versions import recognise

SENSOR, ABSENT_SENSOR = (0, 0x48), (0, 0x3F)
RECORDED_WITH = 'X515EAU.204'       # not the firmware this board was made for: somebody had written it before

NINE_WORDS = 'W3F=0800 W12=0108 W14=0000 W15=0000 W3B=CE10 W37=9610 W3C=124E W3D=333F W39=0200'
SIX_TRANSFERS = 'R12=0108 W12=0108 R3D=333F W3D=333B R12=0108 W12=0109'

BEFORE = 'predicted before the recording'
CORRECTED = 'the first prediction was wrong in 2 words of 3; corrected, then predicted before the next recording'
ORDER = 'the words were predicted before the recording, their order was written down wrong'
NUMBERS = 'the order and the first three words were predicted; the numbers in 14 and 15 were known from the first recording'
X409JA_RULE = 'predicted before the recording from the X409JA firmware, one bit of 9E14 from the data sheet'
PARTLY = 'predicted before the recording, except W39=2200'
AFTER = 'repeated after the recording, not a prediction'


class Record(NamedTuple):
    title: str
    words: str          # from the wires
    honesty: str
    gaps: tuple = ()    # (index, index, seconds between them on the board)


RECORDS = {
    'start': Record('adapter plugged in: the first 15 transfers', f'{NINE_WORDS} {SIX_TRANSFERS}', BEFORE, ((8, 9, 0.628),)),
    'silent': Record('battery line active, but the battery is silent',
                     'W14=0100 W15=20D0 R12=0109 W12=0109 R12=0109 W12=0108', BEFORE),
    'answers': Record('the real battery answers and is charged',
                      'W39=2200 R3D=333B W3D=333B R12=0108 W12=0109 R12=0109 W12=0108 W14=0140 W15=2190 W14=0E00', AFTER,
                      ((4, 6, 1.993),)),
    'unplugged': Record('adapter pulled out of the running laptop', 'R3D=333B W3D=333F R12=0108 W12=0108 R12=0108 W12=0109',
                        CORRECTED),
    'plugged': Record('adapter back in', 'R12=0109 W12=0109 R3D=333F W3D=333B R12=0109 W12=0108 W14=0140 W15=2190 W14=0E00',
                      NUMBERS),
    'button': Record('power button, battery below 41 %', 'SFE=50 S0B=50 R12=0108 W12=0108', ORDER),
    'threshold': Record('the battery reaches 41 %', 'W37=9E14 W3C=324E', X409JA_RULE),
    'unplugged41': Record('adapter pulled out above 41 %', 'W37=9610 W3C=124E', AFTER),
    'plugged41': Record('adapter back in above 41 %', 'W37=9E14 W3C=324E', AFTER),
    'battery only': Record('start from the battery alone', f'{NINE_WORDS} R12=0108 W12=0109 W39=2200 R3D=333F W3D=333F', PARTLY),
    'thermistors': Record('the sensor missing on this board is called', '5 calls about 1 s apart, then silence', BEFORE),
    'keys': Record('14-inch keyboard: G H T W O print', 'R L 5 8 3', BEFORE),
}
KEYS = tuple(zip('GHTWO', ((6, 6), (8, 7), (6, 4), (10, 5), (4, 5))))
KEYS_WITH_OWN_FIRMWARE = 'G H T W O'
THRESHOLD_DELAY = 0.96              # s, from the first answer "41 %" to W37


# What the board does and the emulator does not. Found in the recordings, reason unknown.
NOT_REPEATED = ('about 0.3 s after the processor starts, at every power-on and after a reboot, the board writes 00E4 into cell 02 of '
                'the battery, although the cell already holds it. The emulator does not.')


class Result(NamedTuple):
    name: str
    got: str
    ok: bool
    expected_difference: bool = False
    times: tuple = ()               # (what, seconds on the board, seconds in the emulator)


class Bench:
    """The invented laptop with the answers of the real battery and sensor put in."""

    def __init__(self, image, charge=None, adapter=True):
        self.battery = None if charge is None else recorded_battery(charge)
        self.laptop = Laptop(image, adapter=adapter, battery=self.battery)
        self.laptop.smbus.devices[SENSOR] = Device({0x00: 0x2A, 0x01: 0x2A, 0xFE: 0x50})
        self.mark = 0

    def run(self, seconds):
        self.laptop.run(seconds=seconds)

    def since(self):
        """Remember this moment: later questions are about what follows."""
        self.mark = len(self.laptop.smbus.log)

    def transfers(self, *who):
        return [t for t in self.laptop.smbus.log[self.mark:] if (t.channel, t.address) in who]

    def charger(self, registers=None, sensor=False):
        """[(time, word)] in the notation of the records. With ``registers``: only writes to these."""
        words = []
        for t in self.transfers(CHARGER, SENSOR):
            if t.address == CHARGER[1]:
                if registers is None or t.command in registers and not t.is_read:
                    words.append((t.time, f'{"R" if t.is_read else "W"}{t.command:02X}={t.word:04X}'))
            elif sensor and sensor_register(t) in (0xFE, 0x0B):
                words.append((t.time, f'S{sensor_register(t):02X}={(t.read or t.written)[-1]:02X}'))
        return words

    def pull_adapter(self, seconds):
        """The real battery asked for 320 mA from the second answer without the adapter on."""
        self.laptop.plug_adapter(False)
        self.run(1.5)
        self.battery.registers.update({0x14: 0x0140, 0x16: 0x01C0})
        self.run(seconds - 1.5)

    def return_adapter(self, seconds):
        """And for the full current again about three seconds after the adapter was back."""
        self.laptop.plug_adapter(True)
        self.run(2.7)
        self.ask_full_current()
        self.run(seconds - 2.7)

    def ask_full_current(self):
        self.battery.registers.update({0x14: 0x0E3D, 0x16: 0x0080})


def sensor_register(transfer):
    if transfer.command is not None:
        return transfer.command
    return transfer.written[0] if transfer.written else None


def recorded_battery(charge):
    """Two cells, 8.6 V limit, asks for 3645 mA. Cell 02 already holds what the firmware would write there."""
    battery = make_battery(charge=charge, current=0x0E3D, voltage=0x2198, status=0x0080, millivolts=8100,
                           name=b'X412-47', maker=b'ASUSTed3AA')
    battery.registers[0x02] = 0x00E4
    return battery


def _compare(name, pairs):
    record, got = RECORDS[name], ' '.join(word for _, word in pairs)
    times = tuple((f'{record.words.split()[a]} -> {record.words.split()[b]}', board, pairs[b][0] - pairs[a][0])
                  for a, b, board in record.gaps if b < len(pairs))
    return Result(name, got, got == record.words, times=times)


def replay(image):
    """Every recorded experiment once more, in the emulator. Yields a Result for each."""
    own_board = image_is_own(image)

    bench = Bench(image)
    bench.laptop.change_input('C6', 0)              # the line says "battery present", nobody answers
    bench.run(0.6)
    bench.laptop.press_power()                      # the real laptop starts by itself with the adapter
    bench.run(9)
    words = bench.charger()
    yield _compare('start', words[:15])
    yield _compare('silent', words[15:])
    calls = [t.time for t in bench.transfers(ABSENT_SENSOR)]
    steps = [b - a for a, b in zip(calls, calls[1:])]
    regular = bool(steps) and all(0.9 < step < 1.5 for step in steps)
    got = RECORDS['thermistors'].words if len(calls) == 5 and regular else f'{len(calls)} calls'
    yield Result('thermistors', got, got == RECORDS['thermistors'].words)

    bench.since()
    bench.battery = recorded_battery(14)
    bench.battery.registers.update({0x14: 0, 0x15: 0, 0x16: 0x00C0, 0x09: 7432})
    bench.laptop.smbus.devices[BATTERY] = bench.battery
    bench.run(1)
    bench.battery.registers.update({0x14: 0x0140, 0x15: 0x2198})
    bench.run(3)
    bench.ask_full_current()
    bench.run(3)
    yield _compare('answers', bench.charger())

    bench = Bench(image, charge=16)
    bench.run(1)
    bench.laptop.press_power()
    bench.run(8)
    bench.since()
    bench.pull_adapter(8.4)
    yield _compare('unplugged', bench.charger())
    bench.since()
    bench.return_adapter(7)
    yield _compare('plugged', bench.charger())

    bench = Bench(image, charge=32)
    bench.run(6)
    quiet = not bench.transfers(SENSOR)             # while the laptop is off the sensor has no power
    bench.since()
    bench.laptop.press_power()
    bench.run(4)
    result = _compare('button', bench.charger(sensor=True))
    yield result if quiet else result._replace(ok=False, got='the sensor was called while the laptop was off')

    helping = (0x37, 0x3C)
    bench = Bench(image, charge=40)
    bench.run(1)
    bench.laptop.press_power()
    bench.run(8)
    before = bench.charger(helping)
    bench.since()
    bench.battery.registers[0x0D] = 41
    bench.run(4)
    words = bench.charger(helping)
    result = _compare('threshold', words)
    seen = [t.time for t in bench.transfers(BATTERY) if t.command == 0x0D]
    if words and seen:
        result = result._replace(times=(('"41 %" -> W37=9E14', THRESHOLD_DELAY, words[0][0] - seen[0]),))
    yield result if [word for _, word in before] == ['W37=9610', 'W3C=124E'] else result._replace(
        ok=False, got='the words changed below 41 %')
    bench.since()
    bench.pull_adapter(5)
    yield _compare('unplugged41', bench.charger(helping))
    bench.since()
    bench.return_adapter(5)
    yield _compare('plugged41', bench.charger(helping))

    bench = Bench(image, charge=32, adapter=False)
    bench.run(3)
    yield _compare('battery only', bench.charger())

    pressed = press_keys(image, [position for _, position in KEYS])
    got = ' '.join(key.name or '-' for key in pressed)
    own = own_board and got == KEYS_WITH_OWN_FIRMWARE
    yield Result('keys', got, got == RECORDS['keys'].words, expected_difference=own)


def image_is_own(image):
    """Is this the firmware the X415EA was made for? Then its keyboard must print what is on the keys."""
    sibling = recognise(image).sibling
    return bool(sibling) and sibling.board == 'X415EA'
