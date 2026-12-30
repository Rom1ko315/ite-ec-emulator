"""Written for the comparison, not by the model: the same outside world for all three emulators."""
import json
import sys

from smb import *

BATTERY = {0x03: 0x6001, 0x08: 2982, 0x09: 7700, 0x0A: 0, 0x0B: 0, 0x0C: 1, 0x0D: 50, 0x0E: 50, 0x0F: 2000, 0x10: 4000,
           0x11: 65535, 0x14: 0x0A00, 0x15: 0x20D0, 0x16: 0xC0, 0x17: 20, 0x18: 4000, 0x19: 7700, 0x1A: 0x31,
           0x1B: 0x5000, 0x1C: 0x1234, 0x3C: 3850, 0x3D: 3850}
BLOCKS = {0x20: b'ASUSTeK0AA', 0x21: b'X409-24', 0x22: b'LION'}
ADC = 0x180


def battery_device(kind, command, data):
    if kind == 'r':
        return BATTERY.get(command, 0)
    if kind == 'rblock':
        return BLOCKS.get(command, b'\0\0')
    return True


def charger_words():
    b = Board2()
    c = b.c
    c.io[0x310F], c.io[0x3241] = 3, 0x11
    b.set_in('B0', 0)
    b.set_in('C6', 0)
    c.rhook[0xF01942] = lambda a: ADC >> 8
    c.rhook[0xF01943] = lambda a: ADC & 255
    bus = Smb(b, {0x09: charger(), 0x0B: battery_device})
    b.run(400000)
    first = len(bus.log)
    change(b, 'B0', 1)
    b.run(300000)
    pick = lambda log: ['%02X=%04X' % (x[7], x[8]) for x in log if x[4] == 9 and x[5] == 'W']
    return pick(bus.log[:first]), pick(bus.log[first:])


def pressed(positions):
    b = kbd_ready()
    host_kbc(b, 0x60, True)
    b.run(60000)
    host_kbc(b, 0x47, False)
    b.run(60000)
    state, codes = snapshot(b), []
    for position in positions:
        restore(b, state)
        before = len(b.kbc_out)
        key(b, *position, True)
        b.run(40000)
        codes.append(bytes(v for _, _, _, v in b.kbc_out[before:]).hex())
    return codes


if __name__ == '__main__':
    start, unplugged = charger_words()
    print(json.dumps(dict(keys=pressed(json.loads(sys.argv[1])), start=start, unplugged=unplugged)))
