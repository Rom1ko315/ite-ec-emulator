"""Written for the comparison, not by the model: the same outside world for all three emulators."""
import json
import sys

import keys
from rig import Rig

BATTERY = {0x03: 0x6001, 0x08: 2982, 0x09: 7700, 0x0C: 1, 0x0D: 50, 0x0E: 50, 0x0F: 2000, 0x10: 4000, 0x11: 65535,
           0x14: 0x0A00, 0x15: 0x20D0, 0x16: 0xC0, 0x17: 20, 0x18: 4000, 0x19: 7700, 0x1B: 0x5000, 0x1C: 0x1234,
           0x3C: 3850, 0x3D: 3850}
ADC = 0x180


class SilentSecondChannel(Rig):
    """The original model acknowledges every address on the second bus. The firmware then sees
    a device that does not exist and forbids charging. Here nobody answers there."""

    def iowr(self, a, v):
        super().iowr(a, v)
        if a in (0x1C12, 0x1C2A, 0x1C36) and v & 64:
            self.io[a - 1] = 0x20


def charger_words():
    c = SilentSecondChannel()
    c.latch = True
    c.io[0x1942], c.io[0x1943] = ADC >> 8, ADC & 255
    for command, value in BATTERY.items():
        c.answers[11, command] = value
    c.blocks[11, 0x20], c.blocks[11, 0x21] = b'ASUSTeK0AA', b'X409-24'
    c.io[0x1603] &= ~0x40
    c.boot()
    c.timers(90)
    first = len(c.msg)
    c.io[0x1602] |= 1
    c.irq(106)
    try:
        c.idle()
        c.timers(60)
    except TimeoutError:            # without the adapter the firmware loops on B0 and never comes back
        pass
    pick = lambda log: [f'{cmd:02X}={low | high << 8:04X}' for _, _, _, _, address, cmd, _, low, high, _ in log
                        if address == 0x12]
    return pick(c.msg[:first]), pick(c.msg[first:])


def pressed(positions):
    base = keys.prepare(keys.fresh().start(), True)
    return [keys.stroke(base, tuple(position))[1].replace(' ', '').lower() for position in positions]


if __name__ == '__main__':
    start, unplugged = charger_words()
    print(json.dumps(dict(keys=pressed(json.loads(sys.argv[1])), start=start, unplugged=unplugged)))
