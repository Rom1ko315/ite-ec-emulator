"""Run all three emulators on the same firmware with the same surroundings and compare them.

    python independent-implementations/compare.py            13 keys, about 10 seconds
    python independent-implementations/compare.py --all      all 128 key positions, about 20 seconds
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import find_ec                                                      # noqa: E402
from ec_emulator import scenarios, versions, x409ja                 # noqa: E402
from ec_emulator.keynames import key_name                           # noqa: E402
from ec_emulator.laptop import Laptop, make_battery                 # noqa: E402


def main_emulator(image, positions):
    laptop = Laptop(image, battery=make_battery())
    laptop.run(seconds=3)
    first = len(laptop.smbus.log)
    laptop.plug_adapter(False)
    laptop.run(seconds=2)
    pick = lambda log: [f'{t.command:02X}={t.word:04X}' for t in log if t.address == 9 and not t.is_read]
    return dict(keys=[k.make.hex() for k in scenarios.press_keys(image, positions)],
                start=pick(laptop.smbus.log[:first]), unplugged=pick(laptop.smbus.log[first:]))


def other(folder, positions):
    environment = dict(os.environ, EC_FIRMWARE=os.path.abspath(find_ec.path()), PYTHONUTF8='1')
    done = subprocess.run([sys.executable, 'same_conditions.py', json.dumps(positions)], cwd=os.path.join(HERE, folder),
                          env=environment, capture_output=True, text=True, encoding='utf-8')
    if done.returncode:
        sys.exit(f'{folder} failed:\n{done.stderr}')
    return json.loads(done.stdout.splitlines()[-1])


def main():
    image = find_ec.read()
    if versions.recognise(image).build is not versions.FACTORY:
        # Their scenarios contain fixed addresses of EC 30A. On a newer version one of them stops, and
        # another could print believable wrong results, so neither is started. See docs/VERSIONS.md.
        sys.exit('The other two implementations know only EC 30A (BIOS 300): python -m ec_emulator fetch\n'
                 'For the other versions run:  python -m ec_emulator versions')
    named = x409ja.HARDWARE_CHECK + x409ja.PREDICTED_ONLY
    positions = scenarios.ALL_POSITIONS if '--all' in sys.argv else [position for _, position, _ in named]
    results = {'main (Opus)': main_emulator(image, positions), 'fable': other('fable', positions),
               'astra': other('astra', positions)}
    same = True
    for part, title in (('start', 'Charger: start with adapter and battery'), ('unplugged', 'Charger: adapter unplugged'),
                        ('keys', f'Codes of {len(positions)} pressed keys')):
        print(title)
        for name, result in results.items():
            shown = result[part]
            if part == 'keys':
                shown = [key_name(bytes.fromhex(code)) or '-' for code in shown[:13]] + ['...'] * (len(shown) > 13)
            print(f'  {name:12} {" ".join(shown)}')
        agree = len({json.dumps(result[part]) for result in results.values()}) == 1
        same &= agree
        print('  -> ' + ('all three agree' if agree else 'DIFFERENT'))
    return 0 if same else 1


if __name__ == '__main__':
    sys.exit(main())
