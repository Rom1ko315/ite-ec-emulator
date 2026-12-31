"""Put PROGAR into a copy of YOUR OWN BIOS chip dump. Python 3.10+, no packages, nothing leaves this computer.

    python make_bios.py check  READ1.bin [READ2.bin]              what is inside, can the game be added
    python make_bios.py build  READ1.bin READ2.bin NEW.bin        make a new file (the reads are never changed)
    python make_bios.py verify NEW.bin READBACK.bin               after flashing: is the chip exactly what was built

READ1 and READ2 are two separate reads of the same chip. They must be identical: this is the check of the clip.
The keyboard is chosen with --keyboard 14 (default) or --keyboard 15: they are wired differently.
The script writes files only. Flashing is done by you, with a programmer, and it can brick a laptop: read README.md first.
"""
import argparse
import base64
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHIP, EC_AT, EC_SIZE = 0x1000000, 0x600000, 0x20000
SIGN, SIGN_SIZE, SUM = 0x80, 0x10, 0x8A
NOP = bytes.fromhex('40000009')

# SHA-256 of the untouched controller firmware: (name, address of the empty instruction in its main loop, run on a real board)
FIRMWARE = {
    '5018a6dc401fe6c50aab1af7e316746f4eb225ca09a13acdd29c50c51f6cf519': ('X515EAU.204', 0x1846, True),
    '27d0a8692e2845876183075730343ef613b65a39b57a27a9fed41cb57dcee866': ('X415EA.307', 0x3046, False),
    'c7fc003b5aa0c78f0925eec68ac18f8b25ab5ad1d37dcced9dc029abf03018e9': ('X415EA.308', 0x3046, False),
    'bc39c3a95ed1c969b75c9dc857ff6c5f5ad42a328229426752ff8788afd12e98': ('X415EA.309', 0x3046, False),
    'c3bf5c905614931a9fdb0dd091d4279727ed3a6412a47866de769923ef53893c': ('X515EA.307', 0x3046, False),
    '008fd2c8a1397dd9ea62e7f511dd402ab535475d790a13d4a398cdd326ca20c4': ('X515EA.309', 0x3046, False),
}
# The controller image that ran on the real laptop on 31 December 2026
RAN_ON_HARDWARE = '08b7f07a8c07ffe1bf2303889654724dcb0b1bc3383b4ddf40d61097c87a08df'


class Stop(Exception):
    """A message for the person at the keyboard."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def crc16(data, value=0xFFFF):
    """CRC-16, polynomial 0x8005, not reflected. The controller keeps it, high byte first, inside its 16-byte signature."""
    for byte in data:
        value ^= byte << 8
        for _ in range(8):
            value = (value << 1 ^ (0x8005 if value & 0x8000 else 0)) & 0xFFFF
    return value


def signature(ec):
    return crc16(ec[:SIGN] + ec[SIGN + SIGN_SIZE:]).to_bytes(2, 'big')


def games():
    with open(os.path.join(HERE, 'payload', 'games.json'), encoding='utf-8') as file:
        table = json.load(file)
    for game in table.values():
        game['code'] = base64.b64decode(''.join(game['code']))
        if sha256(game['code']) != game['sha256'] or len(game['code']) != game['size']:
            raise Stop('payload/games.json is damaged: download the release again')
    return table


def read(path):
    try:
        with open(path, 'rb') as file:
            data = file.read(CHIP * 4 + 1)
    except OSError as error:
        raise Stop(f'cannot read {path}: {error.strerror}') from None
    if len(data) != CHIP and CHIP < len(data) <= CHIP + 0x1000:     # some programmers add their own notes after the end
        print(f'  {os.path.basename(path)}: {len(data) - CHIP} bytes after 16 MB were added by the programmer, ignored')
        data = data[:CHIP]
    if len(data) != CHIP:
        if b'ITE8226-EC' in data and 0x1000000 < len(data) < 0x1800000:
            raise Stop(f'{path} looks like a BIOS update from the ASUS website, not a dump of a chip.\n'
                       'It has no settings, no serial number and no Intel ME region of your laptop. Read your own chip.')
        raise Stop(f'{path}: {len(data)} bytes. A dump of this chip is exactly 16 MB (16777216).')
    return data


def look(data):
    """-> (controller image, name, hook, tested on hardware)"""
    if len(set(data)) == 1:
        raise Stop('the file is empty: every byte is the same. The chip was not read.')
    if data[0x10:0x14] != b'\x5a\xa5\xf0\x0f':
        raise Stop('no Intel flash descriptor at 0x10: this is not a whole dump, or it was read with errors')
    ec = data[EC_AT:EC_AT + EC_SIZE]
    known = FIRMWARE.get(sha256(ec))
    if not known:
        if any(ec[hook:hook + 4] == call(hook, g['base']) for _, hook, _ in FIRMWARE.values() for g in games().values()):
            raise Stop('PROGAR is already in this file. Start from the reads made before it.')
        raise Stop('the controller firmware in this dump is not one of the six that were checked:\n  '
                   + ', '.join(name for name, _, _ in FIRMWARE.values())
                   + '\nAnother version keeps its data elsewhere, so nothing is guessed here. README.md tells how to check a new one.')
    if signature(ec) != ec[SUM:SUM + 2]:
        raise Stop('the signature of the controller firmware does not match its contents')
    return (ec, *known)


def call(hook, base):
    return (0x24 << 25 | 1 << 24 | (base - hook >> 1)).to_bytes(4, 'big')       # NDS32: jal base


def patched(ec, name, hook, keyboard):
    game = games()['board' if name == 'X515EAU.204' and keyboard == 14 else f'kb{keyboard}']
    base, code = game['base'], game['code']
    if ec[hook:hook + 4] != NOP or set(ec[base - 4:]) != {0xFF}:
        raise Stop('the place for the game is not empty')
    out = bytearray(ec)
    out[base:base + len(code)] = code
    out[hook:hook + 4] = call(hook, base)
    out[SUM:SUM + 2] = signature(bytes(out))
    return bytes(out), [(EC_AT + SUM, 2, 'signature'), (EC_AT + hook, 4, 'one empty instruction becomes a call'), (EC_AT + base, len(code), 'the two games')]


def pair(first, second):
    a, b = read(first), read(second)
    if os.path.samefile(first, second):
        raise Stop('this is the same file twice. Take the clip off, put it on again and read the chip once more.')
    if a != b:
        n = sum(x != y for x, y in zip(a, b))
        raise Stop(f'the two reads differ in {n} bytes: bad contact. Do not flash anything, read again.')
    return a


def check(first, second, keyboard):
    data = pair(first, second) if second else read(first)
    _, name, _, tested = look(data)
    print(f'  controller firmware {name}, signature is right')
    print('  this version ran on a real X415EA' if tested else '  this version was checked in the emulator only, never on a real laptop')
    print('  the two reads are identical' if second else '  only one read was given: make a second one before building')
    return data


def build(first, second, target, keyboard):
    data = check(first, second, keyboard)
    ec, name, hook, _ = look(data)
    new, plan = patched(ec, name, hook, keyboard)
    whole = data[:EC_AT] + new + data[EC_AT + EC_SIZE:]
    spoiled = [i for i in range(CHIP) if whole[i] != data[i] and not any(a <= i < a + n for a, n, _ in plan)] if whole != data else []
    if len(whole) != CHIP or spoiled:
        raise Stop('internal error: something outside the plan has changed, nothing was written')
    try:
        with open(target, 'xb') as file:
            file.write(whole)
    except FileExistsError:
        raise Stop(f'{target} already exists. Choose another name: files are never overwritten here.') from None
    except OSError as error:
        raise Stop(f'cannot write {target}: {error.strerror}') from None
    print(f'\nNew file: {target}\n  SHA-256 {sha256(whole)}\n  What differs from your read:')
    for at, size, what in plan:
        print(f'    0x{at:06X}  {size:6} bytes  {what}')
    if sha256(new) == RAN_ON_HARDWARE:
        print('  The controller part is byte for byte the one that ran on the real laptop.')
    print(f'\nKeep {first} safe: writing it back is the way home.\n'
          'After flashing, read the chip and run "verify" BEFORE powering the laptop.')


def verify(built, readback):
    a, b = read(built), read(readback)
    wrong = sum(x != y for x, y in zip(a, b))
    if wrong:
        raise Stop(f'{wrong} bytes differ. DO NOT power the laptop: write the chip again.')
    print('  The chip holds exactly the file that was built.')


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('check', 'build', 'verify'))
    parser.add_argument('files', nargs='+')
    parser.add_argument('--keyboard', type=int, choices=(14, 15), default=14)
    o = parser.parse_args()
    counts = dict(check=(1, 2), build=(3,), verify=(2,))[o.command]
    if len(o.files) not in counts:
        parser.error(f'{o.command} needs {" or ".join(map(str, counts))} file name(s)')
    try:
        if o.command == 'check':
            check(o.files[0], o.files[1] if len(o.files) > 1 else None, o.keyboard)
        elif o.command == 'build':
            build(*o.files, o.keyboard)
        else:
            verify(*o.files)
    except Stop as stop:
        sys.exit(f'STOP: {stop}')


if __name__ == '__main__':
    main()
