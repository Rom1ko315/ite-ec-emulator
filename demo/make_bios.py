"""Put "Micro Claude OS" into a copy of YOUR OWN BIOS chip dump. Python 3.10+, no packages, nothing leaves this computer.

    python make_bios.py check  READ1.bin [READ2.bin]              what is inside, can the demo be added
    python make_bios.py build  READ1.bin READ2.bin NEW.bin        make a new file (the reads are never changed)
    python make_bios.py verify NEW.bin READBACK.bin               after flashing: is the chip exactly what was built

READ1 and READ2 are two separate reads of the same chip. They must be identical: this is the check of the clip.
Replace READ1.bin / READ2.bin with the path to your own reads, for example  python make_bios.py build <your-bios-dump.bin> <your-second-read.bin> new.bin
The script writes files only. Flashing is done by you, with a programmer, and it can brick a laptop: read README.md first.

This reuses the proven helpers of ../progar/make_bios.py (reading, the clip check, the CRC-16 signature, write-once, verify).
Unlike PROGAR, the combined demo was built and run on one firmware only, X415EA.307, so only that one is accepted here.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'progar'))
import make_bios as mb     # read, pair, signature, call, verify, sha256, Stop, CHIP, EC_AT, EC_SIZE, SUM, NOP

import base64
import json

# The combined demo ran on a real X415EA with this controller firmware only. No other version is guessed here.
EC307_SHA = '27d0a8692e2845876183075730343ef613b65a39b57a27a9fed41cb57dcee866'
EC307_NAME, EC307_HOOK = 'X415EA.307', 0x3046
# SHA-256 of the controller region after the demo is inserted. It depends only on (EC 307 + our blob), so it is fixed.
DEMO_EC_ON_HARDWARE = 'a9ac674d024b6dbb7762011b532cdb788d61521bb8ecab1dc471361b50b7ac2b'


def payload():
    with open(os.path.join(HERE, 'payload', 'micro_claude_os.json'), encoding='utf-8') as file:
        blob = json.load(file)['micro_claude_os']
    code = base64.b64decode(''.join(blob['code']))
    if mb.sha256(code) != blob['sha256'] or len(code) != blob['size']:
        raise mb.Stop('payload/micro_claude_os.json is damaged: download the release again')
    return code, blob['base']


def look(data):
    """-> controller image (128 KB) of firmware X415EA.307, checked."""
    if len(set(data)) == 1:
        raise mb.Stop('the file is empty: every byte is the same. The chip was not read.')
    if data[0x10:0x14] != b'\x5a\xa5\xf0\x0f':
        raise mb.Stop('no Intel flash descriptor at 0x10: this is not a whole dump, or it was read with errors')
    ec = data[mb.EC_AT:mb.EC_AT + mb.EC_SIZE]
    code, base = payload()
    if ec[EC307_HOOK:EC307_HOOK + 4] == mb.call(EC307_HOOK, base):
        # PROGAR alone uses the same hook and base on 307, so its call bytes are identical: either way, something is already here.
        raise mb.Stop('a game or the demo is already inserted in this file (the main loop already calls into the empty tail). Start from the reads made before it.')
    if mb.sha256(ec) != EC307_SHA:
        raise mb.Stop('the controller firmware in this dump is not X415EA.307, the only one the combined demo was built and run on.\n'
                      'PROGAR alone (../progar) supports six versions; the combined demo supports this one. README.md tells how to add another.')
    if mb.signature(ec) != ec[mb.SUM:mb.SUM + 2]:
        raise mb.Stop('the signature of the controller firmware does not match its contents')
    return ec


def patched(ec):
    code, base = payload()
    if ec[EC307_HOOK:EC307_HOOK + 4] != mb.NOP or set(ec[base - 4:]) != {0xFF}:
        raise mb.Stop('the place for the demo is not empty')
    out = bytearray(ec)
    out[base:base + len(code)] = code
    out[EC307_HOOK:EC307_HOOK + 4] = mb.call(EC307_HOOK, base)
    out[mb.SUM:mb.SUM + 2] = mb.signature(bytes(out))
    plan = [(mb.EC_AT + mb.SUM, 2, 'signature'),
            (mb.EC_AT + EC307_HOOK, 4, 'one empty instruction becomes a call'),
            (mb.EC_AT + base, len(code), 'Micro Claude OS (our own code)')]
    return bytes(out), plan


def check(first, second):
    data = mb.pair(first, second) if second else mb.read(first)
    look(data)
    print(f'  controller firmware {EC307_NAME}, signature is right')
    print('  this is the version the combined demo ran on, 1 January 2027')
    print('  the two reads are identical' if second else '  only one read was given: make a second one before building')
    return data


def build(first, second, target):
    data = check(first, second)
    ec = look(data)
    new, plan = patched(ec)
    whole = data[:mb.EC_AT] + new + data[mb.EC_AT + mb.EC_SIZE:]
    spoiled = [i for i in range(mb.CHIP) if whole[i] != data[i] and not any(a <= i < a + n for a, n, _ in plan)] if whole != data else []
    if len(whole) != mb.CHIP or spoiled:
        raise mb.Stop('internal error: something outside the plan has changed, nothing was written')
    try:
        with open(target, 'xb') as file:
            file.write(whole)
    except FileExistsError:
        raise mb.Stop(f'{target} already exists. Choose another name: files are never overwritten here.') from None
    except OSError as error:
        raise mb.Stop(f'cannot write {target}: {error.strerror}') from None
    print(f'\nNew file: {target}\n  SHA-256 {mb.sha256(whole)}\n  What differs from your read:')
    for at, size, what in plan:
        print(f'    0x{at:06X}  {size:6} bytes  {what}')
    if mb.sha256(new) == DEMO_EC_ON_HARDWARE:
        print('  The controller part is byte for byte the one that ran on the real laptop.')
    print(f'\nKeep {first} safe: writing it back is the way home.\n'
          'After flashing, read the chip and run "verify" BEFORE powering the laptop.')


def main():
    import argparse
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('check', 'build', 'verify'))
    parser.add_argument('files', nargs='+')
    o = parser.parse_args()
    counts = dict(check=(1, 2), build=(3,), verify=(2,))[o.command]
    if len(o.files) not in counts:
        parser.error(f'{o.command} needs {" or ".join(map(str, counts))} file name(s)')
    try:
        if o.command == 'check':
            check(o.files[0], o.files[1] if len(o.files) > 1 else None)
        elif o.command == 'build':
            build(*o.files)
        else:
            mb.verify(*o.files)
    except mb.Stop as stop:
        sys.exit(f'STOP: {stop}')


if __name__ == '__main__':
    main()
