"""The experiments. Each function runs the firmware and returns plain data; cli.py prints it."""
import hashlib
from typing import NamedTuple

from . import nds32, versions, x409ja
from .laptop import BATTERY, CHARGER, RATING_45W, Laptop, make_battery, start_running
from .keynames import key_name

ALL_POSITIONS = [(column, row) for column in range(16) for row in range(8)]
FINAL_OUTPUTS = ('A0', 'B4', 'B5', 'D1', 'D5', 'E0', 'E1', 'E2', 'E3', 'E4', 'E5',
                 'H3', 'H4', 'H5', 'H6', 'H7', 'J0', 'J6')


# --- start-up ---------------------------------------------------------------------

def boot(firmware, seconds=3.0):
    """Reset, run to the main loop, then keep going for a while.

    The only experiment that also works when nothing was found in an unknown image: then the
    analogue inputs stay at zero, and ``reached`` is None if the main loop itself is unknown.
    """
    found = versions.recognise(firmware).addresses.found
    laptop = Laptop(firmware, rating=RATING_45W if found['adc_channels'] and found['adc_masks'] else None)
    if found['main_loop'] is None:
        result = dict(reached=None, executed_before=0)
    elif not laptop.run(seconds=5, stop_at=found['main_loop']):
        return dict(reached=False, address=laptop.pc, executed=laptop.executed, laptop=laptop)
    else:
        result = dict(reached=True, executed_before=laptop.executed, time_before=laptop.time)
    laptop.run(seconds=seconds - laptop.time)
    names = set()
    for start, (_, count) in laptop.blocks.items():
        pc = start
        for _ in range(count):
            instruction = nds32.decode(laptop.mem.__getitem__, pc)
            names.add(instruction.text.split()[0])
            pc += instruction.size
    result.update(executed=laptop.executed, blocks=len(laptop.blocks), kinds=len(names),
                  interrupts=laptop.interrupts, stray=dict(laptop.stray_accesses),
                  address=laptop.pc, laptop=laptop)
    return result


class Step(NamedTuple):
    address: int
    code: bytes
    text: str
    changed: list       # (register number, new value)


def trace(firmware, start=None, after=2.0, count=20):
    """One instruction at a time: from the first pass of ``start``, or from wherever the core is ``after`` seconds of model time.

    Returns None if the core never came to ``start`` in that time.
    """
    found = versions.recognise(firmware).addresses.found
    laptop = Laptop(firmware, rating=RATING_45W if found['adc_channels'] and found['adc_masks'] else None)
    if start is not None:
        laptop.pc_hooks.setdefault(start, lambda: None)     # a block must begin there, or it would be passed unseen
    reached = laptop.run(seconds=after, stop_at=start)
    if start is not None and not reached:
        return None
    steps = []
    for _ in range(count):
        before, address = list(laptop.R), laptop.pc
        size, text = nds32.decode(laptop.mem.__getitem__, address)[:2]
        laptop.step()
        steps.append(Step(address, bytes(laptop.mem[address:address + size]), text,
                          [(n, value) for n, value in enumerate(laptop.R) if value != before[n]]))
    return steps


# --- keyboard -----------------------------------------------------------------------

class Key(NamedTuple):
    column: int         # KSO
    row: int            # KSI
    make: bytes         # sent to the PC when pressed
    release: bytes      # sent to the PC when released

    @property
    def name(self):
        return key_name(self.make, self.release)


def _ready_to_type(firmware):
    laptop = start_running(firmware)
    laptop.host_writes(0x60, is_command=True)       # keyboard controller settings:
    laptop.host_writes(0x47, is_command=False)      #   interrupts on, translate to scan code set 1
    laptop.host_writes(0xF4, is_command=False)      # keyboard: start sending
    laptop.run(seconds=0.1)
    return laptop


def _stroke(laptop, position, hold=0.15):
    codes = []
    for pressed in ({position}, set()):
        laptop.host_bytes.clear()
        laptop.pressed = pressed
        laptop.run(seconds=hold)
        codes.append(bytes(byte for _, _, byte in laptop.host_bytes))
    return Key(*position, *codes)


def press_keys(firmware, positions=ALL_POSITIONS, hold=0.15):
    """Press matrix positions one at a time in a running laptop.

    Positions without a key are pressed last. A keyboard has no contact there, so the
    firmware never expects it: after such a "press" it takes the next real key for a
    release and sends the wrong byte. The first version of this program fell for that.
    """
    laptop = _ready_to_type(firmware)

    def is_empty(position):
        column, row = position
        return firmware[laptop.addresses.key_table + 16 * row + column] == x409ja.NO_KEY

    keys = {}
    for position in sorted(positions, key=is_empty):
        keys[position] = _stroke(laptop, position, hold)
    return [keys[position] for position in positions]


def quiet_keys(firmware, watch=11):
    """The two keys held back until the PC reports that it is ready, before and after its report 93 00.

    Returns [(title, keys, changes of the "battery full" LED within ``watch`` seconds)].
    """
    laptop = _ready_to_type(firmware)
    result = []
    for title in ('before the PC reports', 'after the PC has sent 93 00'):
        if result:
            laptop.host_reports(0x93, 0x00)
        keys = [_stroke(laptop, position) for position in x409ja.QUIET_KEYS]
        since = laptop.time
        laptop.run(seconds=watch)
        led = [(time - since, level) for time, kind, *rest in laptop.events
               if kind == 'output' and time >= since and rest[0] == 'A2' for level in rest[1:]]
        result.append((title, keys, led))
    return result


def keys_digest(keys):
    """Short fingerprint of a whole key table, to compare two runs."""
    lines = [f'{k.column},{k.row}:{k.make.hex()}:{k.release.hex()}' for k in keys if k.make or k.release]
    return hashlib.sha256('\n'.join(sorted(lines)).encode()).hexdigest()[:16]


# --- charger and battery bus ------------------------------------------------------------

class Phase(NamedTuple):
    title: str
    transfers: list

    @property
    def charger_writes(self):
        return [(t.command, t.word) for t in self.transfers
                if (t.channel, t.address) == CHARGER and not t.is_read]


class _Recorder:
    def __init__(self, laptop):
        self.laptop, self.phases, self._seen = laptop, [], 0

    def phase(self, title, seconds):
        self.laptop.run(seconds=seconds)
        self.phases.append(Phase(title, self.laptop.smbus.log[self._seen:]))
        self._seen = len(self.laptop.smbus.log)


def bus_standby(firmware, rating=0x180, status_bit=True, with_battery=True, maker=b'ASUSTeK0AA'):
    """Laptop off, adapter connected: start, charging, full, adapter out and in, battery out."""
    battery = make_battery(maker=maker) if with_battery else None
    laptop = Laptop(firmware, battery=battery, rating=rating, status_bit=status_bit)
    record = _Recorder(laptop)
    record.phase('EC starts: nine words in a row', 0.3)
    if not battery:
        record.phase('adapter noticed', 1.7)
        laptop.plug_adapter(False)
        record.phase('adapter unplugged, no battery', 5)
        return record.phases
    record.phase('adapter noticed, battery recognised', 0.9)
    record.phase('charging starts', 6.8)
    battery.registers.update({0x0D: 100, 0x16: 0x00E0, 0x14: 0})
    record.phase('battery reports: full', 8)
    battery.registers.update({0x0D: 80, 0x16: 0x00C0, 0x14: 0x0C00})
    record.phase('battery reports: 80 %, wants 0C00', 8)
    laptop.plug_adapter(False)
    record.phase('adapter unplugged', 5)
    laptop.plug_adapter(True)
    record.phase('adapter plugged in again', 5)
    laptop.remove_battery()
    record.phase('battery removed', 3)
    return record.phases


def bus_running(firmware, rating=0x180, status_bit=True):
    """The same bus after the power button."""
    battery = make_battery()
    laptop = Laptop(firmware, battery=battery, rating=rating, status_bit=status_bit)
    laptop.start_key_scanner()
    laptop.run(seconds=3)
    record = _Recorder(laptop)
    record._seen = len(laptop.smbus.log)
    laptop.press_power()
    record.phase('power button, 45 W board, battery 50 %', 3)
    laptop.charger.registers[0x37] |= 2
    record.phase('charger reports: battery is helping the adapter', 2)
    laptop.charger.registers[0x37] &= ~2
    battery.registers[0x0D] = 25
    record.phase('battery down to 25 %', 2)
    return record.phases


def bus_silent_battery(firmware):
    """A battery that is present but never answers."""
    laptop = Laptop(firmware, speed=1_000_000)
    laptop.set_input('C6', 0)
    record = _Recorder(laptop)
    record.phase('start and trial charge', 5)
    record.phase('gives up', 35)
    return record.phases


def power_ratings(firmware):
    """First word to the charger for every step of the "adapter rating" input."""
    rows = []
    for code in (0x020, 0x100, 0x180, 0x200, 0x280, 0x300, 0x3FF):
        laptop = Laptop(firmware, rating=code)
        laptop.run(seconds=0.05)
        words = [(t.command, t.word) for t in laptop.smbus.log if (t.channel, t.address) == CHARGER]
        watts = laptop.mem[laptop.addresses.adapter_watts]
        rows.append((code, watts, words))
    return rows


# --- power button ---------------------------------------------------------------------------

def power_button(firmware, seconds=2.0):
    """Adapter connected for two seconds, then the button. Returns (laptop, time of the press)."""
    laptop = Laptop(firmware)
    laptop.run(seconds=2.0)
    pressed_at = laptop.time
    laptop.press_power()
    laptop.run(seconds=seconds)
    return laptop, pressed_at


def power_failure(firmware, missing, seconds=25, battery=False):
    """The same, but one power-good signal never arrives."""
    before_button = missing in ('I1', 'I4')
    laptop = Laptop(firmware, speed=500_000, missing={missing} if before_button else (),
                    battery=make_battery() if battery else None,
                    chipset_silent=missing == 'chipset')
    laptop.start_key_scanner()
    laptop.run(seconds=2.0)
    laptop.missing.add(missing)
    pressed_at = laptop.time
    laptop.press_power()
    laptop.run(seconds=0.5)
    transfers_before = len(laptop.smbus.log)
    laptop.run(seconds=seconds - 0.5)
    main_bus = [t for t in laptop.smbus.log[transfers_before:] if t.channel == BATTERY[0]]
    return laptop, pressed_at, len(main_bus)


def outputs(laptop):
    return {name: laptop.output(name) for name in FINAL_OUTPUTS}
