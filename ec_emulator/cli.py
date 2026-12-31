"""Command line:  python -m ec_emulator COMMAND"""
import argparse
import concurrent.futures
import sys
import time
import zipfile

from . import __version__, firmware, keyboard_swap, measured, nds32, scenarios, versions, x409ja
from .firmware import FirmwareError
from .cpu import EmulatorStop

START_WORDS = '3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200'
EXPECTED_KEYS = {'X409JA': '56edb14eb3bac5f9', 'X515': 'a70c724dd56d6172'}
CHARGING_WORDS = '3F=0800 3C=124E 12=0108 14=0A00 15=20D0'
REGISTERS = {0x12: 'ChargeOption0', 0x14: 'ChargeCurrent', 0x15: 'ChargeVoltage', 0x37: 'ChargeOption3',
             0x39: 'DischargeCurrent', 0x3B: 'ChargeOption1', 0x3C: 'ProchotOption0', 0x3D: 'ProchotOption1',
             0x3F: 'InputCurrent'}


def words(pairs):
    return ' '.join(f'{register:02X}={word:04X}' for register, word in pairs)


def hexdump(data):
    return data.hex(' ').upper()


def show_image(image):
    print(f'Firmware: {firmware.title(image)}')
    print(f'SHA-256:  {firmware.sha256(image)}')
    note = firmware.advice(image)
    if note:
        print(f'WARNING: {note}')
    return versions.recognise(image)


# --- getting the firmware -------------------------------------------------------------

def cmd_fetch(args):
    print('The firmware belongs to ASUS and ITE. This downloads it from the ASUS website to your computer.')
    _extract_and_save(firmware.download(args.version), args.out or firmware.default_path(args.version))


def cmd_extract(args):
    with open(args.file, 'rb') as file:
        _extract_and_save(file.read(), args.out)


def _extract_and_save(data, out):
    image, where = firmware.extract(data)
    print(f'EC image found: {where}')
    show_image(image)
    new = firmware.save(image, out)
    print(f'Saved to {out}' if new else f'{out} already holds the same image')


def cmd_swap_keys(args):
    with open(args.x409ja, 'rb') as file:
        target = file.read()
    with open(args.x515, 'rb') as file:
        donor = file.read()
    if donor[:4] == b'PK\x03\x04':
        with zipfile.ZipFile(args.x515) as archive:
            donor = archive.read(max(archive.infolist(), key=lambda item: item.file_size))
    result, changed, offset = keyboard_swap.swap(target, donor)
    firmware.save(result, args.out)
    print(f'X515 key table placed at {offset:#x}: {changed} of 128 bytes changed, everything else is identical.')
    print(f'Saved to {args.out}   SHA-256 {firmware.sha256(result)}')
    print('Your files were not modified and nothing was flashed.')
    if len(result) != firmware.EC_SIZE:
        print('This is a full chip image. Writing it can brick a laptop: read docs/REPAIR_STORY.md first.')


# --- experiments -----------------------------------------------------------------------

def cmd_boot(args):
    image = firmware.load(args.firmware)
    show_image(image)
    r = scenarios.boot(image)
    if r['reached'] is None:
        print('It is not known where the main loop of this firmware is, so this shows only that the core runs it.')
    elif not r['reached']:
        print(f'The main loop was NOT reached: {r["executed"]:,} instructions, stopped at {r["address"]:#x}')
        return 1
    else:
        print(f'Main loop {r["laptop"].addresses.main_loop:#x} reached after {r["executed_before"]:,} instructions')
    print(f'After 3 seconds of model time: {r["executed"]:,} instructions, {r["blocks"]} code blocks, '
          f'{r["kinds"]} kinds of instructions, {r["interrupts"]} interrupts')
    print(f'Unknown instructions: 0    Accesses outside the memory map: {sum(r["stray"].values())}')


def cmd_keys(args):
    image = firmware.load(args.firmware)
    show_image(image)
    positions = [tuple(int(x) for x in p.split(',')) for p in args.position] or scenarios.ALL_POSITIONS
    if any(len(p) != 2 or not 0 <= p[0] < 16 or not 0 <= p[1] < 8 for p in positions):
        raise FirmwareError('A position is KSO,KSI: a column 0-15 and a row 0-7, for example 6,6')
    keys = scenarios.press_keys(image, positions)
    print('KSO KSI  key              pressed             released')
    for key in keys:
        if key.make or key.release or args.position:
            print(f'{key.column:3} {key.row:3}  {key.name or "(silent)":15}  {hexdump(key.make) or "-":18}  {hexdump(key.release) or "-"}')
    if not args.position:
        print(f'{sum(bool(k.make or k.release) for k in keys)} positions send something, '
              f'{sum(bool(k.make) for k in keys)} of them when pressed. Fingerprint {scenarios.keys_digest(keys)}')


def hardware_check(image):
    rows = x409ja.HARDWARE_CHECK + x409ja.PREDICTED_ONLY
    keys = scenarios.press_keys(image, [position for _, position, _ in rows])
    return [(cap, position, expected, key.name) for (cap, position, expected), key in zip(rows, keys)]


def cmd_hardware_check(args):
    image = firmware.load(args.firmware)
    info = show_image(image)
    if info.keyboard == 'X515':
        print('This image already has the X515 table, so every key prints itself.\n'
              'The laptop was observed with the factory table: run this on the factory image.')
        return 1
    print('An X515 keyboard on an X409JA board. What each key prints:')
    print('key pressed   KSO,KSI   emulator   real laptop')
    same = 0
    for index, (cap, position, expected, got) in enumerate(hardware_check(image)):
        seen = expected if index < len(x409ja.HARDWARE_CHECK) else 'not pressed'
        same += index < len(x409ja.HARDWARE_CHECK) and got == expected
        print(f'{cap:12}  {position[0]:2},{position[1]}      {got or "(silent)":9}  {seen}')
    print(f'{same} of {len(x409ja.HARDWARE_CHECK)} keys pressed on the real laptop agree')
    return 0 if same == len(x409ja.HARDWARE_CHECK) else 1


def cmd_quiet_keys(args):
    image = firmware.load(args.firmware)
    show_image(image)
    print('Two places of the matrix are held back until the PC tells the EC that it is ready (command 93, data 00).')
    print('                               KSO,KSI   key              pressed      released')
    for title, keys, led in scenarios.quiet_keys(image):
        for key in keys:
            print(f'{title:29}  {key.column:2},{key.row}      {key.name or "(silent)":15}  '
                  f'{hexdump(key.make) or "-":11}  {hexdump(key.release) or "-"}')
        blinks = ' '.join(f'{when:.1f}s:{"off" if level else "on"}' for when, level in led)
        print(f'{"":29}  "battery full" LED (A2) during 11 s: {blinks or "no change"}')


def print_phases(phases, raw):
    for phase in phases:
        print(f'  {phase.title}')
        if raw:
            for t in phase.transfers:
                print(f'    {t.time * 1000:10.2f} ms  channel {t.channel}  {t}')
        else:
            print(f'      {words(phase.charger_writes) or "(nothing written to the charger)"}')


def cmd_smbus(args):
    image = firmware.load(args.firmware)
    show_image(image)
    if args.raw:
        print('Bytes on the wire, hexadecimal. S = start, Sr = repeated start, P = stop. Low byte first.')
    else:
        print('Words written to the charger (7-bit address 0x09), register=word:')
        print('  ' + ', '.join(f'{r:02X} {n}' for r, n in REGISTERS.items()))
    print('LAPTOP OFF, adapter and battery connected')
    print_phases(scenarios.bus_standby(image, status_bit=not args.plain_charger), args.raw)
    print('LAPTOP OFF, no battery')
    print_phases(scenarios.bus_standby(image, status_bit=not args.plain_charger, with_battery=False), args.raw)
    print('BATTERY PRESENT BUT SILENT')
    print_phases(scenarios.bus_silent_battery(image), args.raw)
    print('LAPTOP ON')
    print_phases(scenarios.bus_running(image, status_bit=not args.plain_charger), args.raw)
    if not args.raw:
        print('FIRST WORD BY POWER RATING OF THE BOARD (analogue input)')
        for code, watts, pairs in scenarios.power_ratings(image):
            print(f'  ADC {code:03X}  {watts:3} W   {words(pairs[:1])}   {words(pairs[4:5])}')
    if args.plain_charger:
        print('Note: with --plain-charger the word 37=9614 appears. A real board sent 9E14 (docs/MEASUREMENT.md).')


def measured_image(path):
    """The image to compare: the one asked for, or the best one in the folder "firmware"."""
    if path:
        return firmware.load(path)
    stored = firmware.stored()
    for sibling in sorted(versions.SIBLINGS, key=lambda s: s.ec != measured.RECORDED_WITH):
        if sibling.sha256 in stored:
            return firmware.load(stored[sibling.sha256])
    raise FirmwareError(
        'This needs the firmware of the X415EA or the X515EA, not of the X409JA. The easiest public file is the BIOS 316 for the\n'
        'X515EA from asus.com (X515EAAS316.zip, 8.4 MB). Download it in a browser, then:\n'
        '  python -m ec_emulator extract X515EAAS316.zip --out firmware/x515ea309.bin\n'
        '  python -m ec_emulator measured')


def cmd_measured(args):
    started = time.time()
    image = measured_image(args.firmware)
    sibling = versions.recognise(image).sibling
    print(f'Firmware: {firmware.title(image)}')
    print(f'Recorded on a real ASUS X415EA on 31 December 2026, with EC {measured.RECORDED_WITH} in it. See docs/MEASUREMENT.md.')
    if sibling is None:
        print('WARNING: this firmware was never in that board, so differences are to be expected.')
    print('W = the controller wrote to the charger, R = it read, S = temperature sensor. Register=word.\n')
    good = expected = total = 0
    for result in measured.replay(image):
        record = measured.RECORDS[result.name]
        total += 1
        good += result.ok
        expected += result.expected_difference
        print(f'[{"OK" if result.ok else "EXPECTED" if result.expected_difference else "DIFFERENT"}] {record.title}  ({record.honesty})')
        print(f'     board     {record.words}')
        if not result.ok:
            print(f'     emulator  {result.got}')
        if result.expected_difference:
            print('     With its own firmware this board must print what is on the keys. The board had a foreign one that day.')
        for what, board, emulator in result.times:
            print(f'     time {what}: board {board:.2f} s, emulator {emulator:.2f} s')
    print(f'RESULT: {good} of {total} recordings repeated' + (f', {expected} expected difference' if expected else '')
          + f' ({time.time() - started:.0f} s)')
    print(f'NOT repeated: {measured.NOT_REPEATED}')
    print('Only words and their order are compared. The laptop around the firmware is invented, so are most of the pauses.')
    return 0 if good + expected == total else 1


def print_events(laptop, since, kinds=('input', 'output', 'chipset', 'never arrives')):
    for when, kind, *details in laptop.events:
        if when >= since and kind in kinds:
            name = details[0]
            text = f'{name}={details[1]}' if len(details) > 1 else name
            print(f'  {(when - since) * 1000:8.1f} ms  {kind:13}  {text:10}  {x409ja.PINS.get(name, "") if len(details) > 1 else ""}'.rstrip())


def cmd_power(args):
    image = firmware.load(args.firmware)
    show_image(image)
    laptop, pressed_at = scenarios.power_button(image)
    print('Power button pressed at 0 ms. "output" = done by the firmware, the rest is the model around it.')
    print_events(laptop, pressed_at)
    print(f'State: {"running (S0)" if laptop.power_state == 0 else f"code {laptop.power_state}"}')
    print('Pin meanings are guesses from behaviour; they were not checked on the board.')


def cmd_power_fail(args):
    image = firmware.load(args.firmware)
    show_image(image)
    laptop, pressed_at, traffic = scenarios.power_failure(image, args.missing, args.seconds, battery=True)
    print(f'{args.missing} never answers. Power button pressed at 0 ms.')
    print_events(laptop, pressed_at)
    stage = laptop.stage
    print(f'{args.seconds:g} seconds later: stage code {stage:02X}, {x409ja.STAGES.get(stage, "unknown stage")}')
    levels = scenarios.outputs(laptop)
    print('Outputs high: ' + ' '.join(n for n, v in levels.items() if v))
    print('Outputs low:  ' + ' '.join(n for n, v in levels.items() if not v))
    print(f'Transfers on the charger and battery bus after the first 0.5 s: {traffic}')


def button_order(laptop, pressed_at):
    return ' '.join(f'{e[2]}={e[3]}' for e in laptop.events if e[1] == 'output' and e[0] >= pressed_at)


def checks(image, everything=False):
    """Run the experiments. Yields (name, agrees with the published result, details, short form for a table)."""
    build, _, keyboard, sibling = versions.recognise(image)
    if sibling:
        raise FirmwareError(f'"check" compares with the X409JA, and this is EC {sibling.ec}. For this one run:\n'
                            '  python -m ec_emulator measured --firmware FILE')
    if build is None:
        raise FirmwareError('There are no published results for this firmware, so there is nothing to compare with.\n'
                            'The other commands (boot, keys, smbus, power) show what it does.')
    r = scenarios.boot(image)
    count = r['executed_before'] if r['reached'] else 0
    yield ('start-up', bool(r['reached']) and count == build.boot_instructions and not r['stray'],
           f'main loop after {count:,} instructions', f'{count:,}')
    keys = scenarios.press_keys(image)
    sent = sum(bool(k.make or k.release) for k in keys)
    yield ('keyboard table', scenarios.keys_digest(keys) == EXPECTED_KEYS[keyboard], f'{sent} positions send a code', str(sent))
    if keyboard == 'X409JA':
        rows = hardware_check(image)[:5]
        yield ('real laptop', all(want == got for _, _, want, got in rows),
               'keys ' + ' '.join(cap for cap, *_ in rows) + ' print ' + ' '.join(got or '-' for *_, got in rows),
               ' '.join(got or '-' for *_, got in rows))
    phases = scenarios.bus_standby(image)
    for name, phase, expected in (('charger, first nine words', phases[0], START_WORDS),
                                  ('charger, start of charging', phases[2], CHARGING_WORDS)):
        got = words(phase.charger_writes)
        yield name, got == expected, got, 'as in 300' if got == expected else got.split(' ')[0] + '...'
    laptop, pressed_at = scenarios.power_button(image)
    order = button_order(laptop, pressed_at)
    yield ('power button', order == build.button and laptop.power_state == 0, order,
           {versions.J6_EARLY: 'J6 early', versions.J6_LATE: 'J6 late', versions.J6_LATE_LED: 'J6 late, LED'}.get(order, 'other'))
    for missing, stage in (('I2', 0x56), ('I3', 0x57))[:2 if everything else 1]:
        laptop, _, traffic = scenarios.power_failure(image, missing, battery=True)
        yield (f'missing signal {missing}' if everything else 'missing power-good signal', laptop.stage == stage and traffic == 0,
               f'still waiting after 25 s of model time, stage {laptop.stage:02X}, bus transfers {traffic}',
               f'waits, {laptop.stage:02X}')
    if everything:
        before, after = ([key.make.hex(' ').upper() for key in keys] for _, keys, _ in scenarios.quiet_keys(image, watch=0.1))
        wake = before == ['', ''] and after == ['43', 'E0 4B']
        yield 'two quiet keys after 93 00', wake, f'{before} {after}', 'wake up' if wake else 'other'


def cmd_check(args):
    """Run everything and compare with the published results."""
    started = time.time()
    image = firmware.load(args.firmware)
    show_image(image)
    results = []
    for name, ok, detail, _ in checks(image):
        results.append(ok)
        print(f'[{"OK" if ok else "DIFFERENT"}] {name}: {detail}', flush=True)
    print(f'RESULT: {sum(results)} of {len(results)} checks agree with the published results '
          f'({time.time() - started:.0f} s)')
    return 0 if all(results) else 1


TABLE_NAMES = {'start-up': 'instructions to the main loop', 'keyboard table': 'keys that send a code',
               'real laptop': 'X515 keys R 5 4 8 9 print'}


def _survey(path):
    """All checks for one image; runs in a process of its own."""
    with open(path, 'rb') as file:
        return [(name, ok, short) for name, ok, _, short in checks(file.read(), everything=True)]


def cmd_versions(args):
    """The same test on every known version of the firmware."""
    started = time.time()
    stored = firmware.stored()
    for build in versions.BUILDS:
        if args.fetch and build.sha256 not in stored:
            bios = '300' if '300' in build.bios else build.bios[0]
            image, _ = firmware.extract(firmware.download(bios))
            path = firmware.default_path(bios)
            firmware.save(image, path)
            stored[firmware.sha256(image)] = path
    builds = [build for build in versions.BUILDS if build.sha256 in stored]
    for build in versions.BUILDS:
        if build not in builds:
            print(f'EC {build.ec} is not in the folder "firmware": python -m ec_emulator fetch --version {build.bios[0]}')
    if not builds:
        raise FirmwareError('No firmware to test. This downloads all five versions from ASUS, 27 MB:\n'
                            '  python -m ec_emulator versions --fetch')
    print(f'Running every check on {len(builds)} versions, each in its own process. This takes about half a minute.', flush=True)
    with concurrent.futures.ProcessPoolExecutor() as pool:
        surveys = list(pool.map(_survey, [stored[build.sha256] for build in builds]))
    table = [['EC version'] + [build.ec for build in builds],
             ['BIOS on asus.com'] + [', '.join(build.bios) for build in builds],
             ['address of the key table'] + [f'{build.addresses.key_table:05X}' for build in builds]]
    for row in zip(*surveys):
        table.append([TABLE_NAMES.get(row[0][0], row[0][0])] + [short + ('' if ok else ' DIFFERENT') for _, ok, short in row])
    widths = [max(len(line[column]) for line in table) for column in range(len(table[0]))]
    for line in table:
        print('  '.join(cell.ljust(width) for cell, width in zip(line, widths)).rstrip())
    results = [ok for survey in surveys for _, ok, _ in survey]
    print(f'RESULT: {sum(results)} of {len(results)} checks agree with the published results ({time.time() - started:.0f} s)')
    return 0 if all(results) else 1


def hexadecimal(text):
    return int(text, 16)


def cmd_disasm(args):
    image = firmware.load(args.firmware)
    pc, end = args.start, args.end
    while pc < min(end, len(image) - 4):
        try:
            size, text = nds32.decode(image.__getitem__, pc)[:2]
        except nds32.UnknownInstruction:
            size, text = (2 if image[pc] & 0x80 else 4), '??? (probably data)'
        print(f'{pc:05x}: {image[pc:pc + size].hex():8}  {text}')
        pc += size


def cmd_trace(args):
    image = firmware.load(args.firmware)
    show_image(image)
    if args.count < 1 or args.after <= 0:
        raise FirmwareError('--count and --after must be greater than zero')
    steps = scenarios.trace(image, args.start, args.after, args.count)
    if steps is None:
        print(f'The core did not come to {args.start:#x} in {args.after:g} s of model time.')
        return 1
    print('One instruction per line. On the right: the registers it changed.')
    for step in steps:
        changed = ' '.join(f'r{number}={value:X}' for number, value in step.changed)
        print(f'{step.address:05x}: {step.code.hex():8}  {step.text:32}  {changed}'.rstrip())


# --- entry point --------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m ec_emulator',
                                     description='Runs the embedded controller firmware of an ASUS X409JA laptop and its siblings X415EA and X515EA.')
    parser.add_argument('--version', action='version', version=__version__)
    commands = parser.add_subparsers(dest='command', required=True, metavar='COMMAND')

    def add(name, function, text, needs_firmware=True):
        command = commands.add_parser(name, help=text, description=text)
        command.set_defaults(function=function)
        if needs_firmware:
            command.add_argument('--firmware', metavar='FILE', help='EC image (default: firmware/ec.bin)')
        return command

    c = add('fetch', cmd_fetch, 'download the firmware from the ASUS website (5 MB) and cut the EC image out', False)
    c.add_argument('--version', choices=versions.RELEASES, default='300', help='BIOS release (default: 300, the published numbers)')
    c.add_argument('--out', help='default: firmware/ec.bin for 300, firmware/ecNNN.bin for the others')
    c = add('extract', cmd_extract, 'cut the EC image out of your own file: BIOS ZIP, BIOS file or chip dump', False)
    c.add_argument('file')
    c.add_argument('--out', default=firmware.DEFAULT_PATH)
    add('check', cmd_check, 'run everything and compare with the published results')
    add('measured', cmd_measured, 'repeat what was recorded on a real X415EA with a logic analyser and compare')
    c = add('versions', cmd_versions, 'run the same test on all five known versions and print a table', False)
    c.add_argument('--fetch', action='store_true', help='first download the missing versions from ASUS (5 MB each)')
    add('boot', cmd_boot, 'run from reset to the main loop')
    add('hardware-check', cmd_hardware_check, 'press the keys that were pressed on the real laptop')
    c = add('keys', cmd_keys, 'press every key of the matrix and list the codes sent to the PC')
    c.add_argument('--position', action='append', default=[], metavar='KSO,KSI', help='only this key; may be repeated')
    add('quiet-keys', cmd_quiet_keys, 'the two keys that stay silent until the PC reports that it is ready')
    c = add('smbus', cmd_smbus, 'what is sent to the charger, event by event')
    c.add_argument('--raw', action='store_true', help='every transfer, as a logic analyser shows it')
    c.add_argument('--plain-charger', action='store_true', help='charger without its read-only "adapter present" bit, as in 1.0.0')
    c.add_argument('--status-bit', action='store_true', help=argparse.SUPPRESS)     # 1.0.0: now always on
    add('power', cmd_power, 'press the power button and list the pins')
    c = add('power-fail', cmd_power_fail, 'press the power button while one signal never arrives')
    c.add_argument('--missing', choices=('I1', 'I2', 'I3', 'I4', 'chipset'), default='I2')
    c.add_argument('--seconds', type=float, default=25)
    c = add('swap-keys', cmd_swap_keys, 'put the X515 keyboard table into an X409JA image (writes a new file)', False)
    c.add_argument('x409ja', help='X409JA: EC image (128 KB) or full chip dump (16 MB)')
    c.add_argument('x515', help='X515EA: BIOS update file or ZIP from ASUS, or a dump')
    c.add_argument('--out', default='firmware/ec_x515.bin')
    c = add('trace', cmd_trace, 'execute one instruction at a time and show what each one changes')
    c.add_argument('start', type=hexadecimal, nargs='?', help='hexadecimal address to begin at (default: wherever the core is)')
    c.add_argument('--after', type=float, default=2.0, metavar='SECONDS',
                   help='model time to run first, or to wait for the address (default: 2)')
    c.add_argument('--count', type=int, default=20, help='instructions to show (default: 20)')
    c = add('disasm', cmd_disasm, 'disassemble a range of your own image')
    c.add_argument('start', type=hexadecimal, help='hexadecimal address')
    c.add_argument('end', type=hexadecimal, help='hexadecimal address')

    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='replace')
    try:
        return args.function(args) or 0
    except (FirmwareError, OSError, zipfile.BadZipFile) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 2
    except (EmulatorStop, nds32.UnknownInstruction) as error:
        print(f'STOPPED: {error}\nThe emulator never guesses: it stops at the first thing it does not know.', file=sys.stderr)
        return 3
