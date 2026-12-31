"""The rest of the laptop around the EC, reduced to what the firmware talks to.

EVERYTHING HERE IS INVENTED: the delays, the chipset, the battery contents. The
firmware is real, its surroundings are not. docs/HOW_IT_WORKS.md lists it all.
"""
from . import versions, x409ja
from .board import Board, INT_ADAPTER, INT_POWER_BUTTON, pin_index
from .smbus import Device

CHARGER, BATTERY = (0, 0x09), (0, 0x0B)         # (SMBus channel, 7-bit address)
RAIL_DELAY = 0.002
ESPI_READY, ESPI_SUS_WARN, ESPI_SUS_ACK = 0x310F, 0x3241, 0x3240
ESPI_SLEEP_SIGNALS, ESPI_RESET_SIGNALS = 0x3202, 0x3203

RATING_45W = 0x180          # raw ADC code on the "adapter rating" input


class Charger(Device):
    """Charger as memory: returns what was written, with one read-only bit on top.

    That is bit 11 of register 0x37, "adapter present" (BQ24780S data sheet). The recording of 31 December 2026
    shows it: the firmware writes back 9E14 with the adapter and 9610 without it (docs/MEASUREMENT.md).
    ``status_bit=False`` switches the bit off, as in version 1.0.0 of this program.
    """

    def __init__(self, status_bit=True, adapter=True):
        super().__init__({0xFE: 0x40, 0xFF: 0x30})
        self.status_bit = status_bit
        self.adapter = adapter

    def value(self, command):
        data = super().value(command)
        if self.status_bit and command == 0x37:
            data = [data[0], data[1] & ~0x08 | (0x08 if self.adapter else 0)]
        return data


def make_battery(charge=50, current=0x0A00, voltage=0x20D0, status=0x00C0, millivolts=7700,
                 name=b'X409-24', maker=b'ASUSTeK0AA'):
    """A two-cell smart battery. The seventh and eighth letters of the maker matter to this firmware."""
    return Device({
        0x00: 0, 0x03: 0x6001, 0x08: 2982, 0x09: millivolts, 0x0A: 0, 0x0B: 0, 0x0C: 1, 0x0D: charge, 0x0E: charge,
        0x0F: 4000 * charge // 100, 0x10: 4000, 0x11: 65535, 0x14: current, 0x15: voltage, 0x16: status, 0x17: 20,
        0x18: 4000, 0x19: 7700, 0x1A: 0x31, 0x1B: 0x5000, 0x1C: 0x1234, 0x20: maker, 0x21: name, 0x22: b'LION',
        0x23: b'\0\0', 0x3C: millivolts // 2, 0x3D: millivolts // 2, 0x3E: 0, 0x3F: 0})


class Laptop(Board):
    """``missing``: power-good inputs that never arrive, e.g. {'I2'}. ``rating=None``: leave the analogue inputs at zero."""

    def __init__(self, firmware, adapter=True, battery=None, rating=RATING_45W, missing=(),
                 speed=4_000_000, status_bit=True, chipset_silent=False):
        super().__init__(firmware, speed)
        self.firmware = bytes(firmware)
        self.addresses = versions.recognise(self.firmware).addresses
        self.missing = set(missing)
        self.chipset_silent = chipset_silent
        self.waits = []                         # (time, pin number, level, stage code)
        wait_for_pin = self.addresses.found['wait_for_pin']
        if wait_for_pin is not None:            # only a note for debugging, so it may be unknown
            # In the X415EA and X515 builds the third argument is a function and the stage code is the fourth
            stage = 3 if versions.recognise(self.firmware).sibling else 2
            self.pc_hooks[wait_for_pin] = lambda: self.waits.append((self.time, self.R[0], self.R[1], self.R[stage]))
        self._s3 = self._s4 = 0
        self.set_input('B0', 0 if adapter else 1)
        for name, level in (('B1', 1), ('B3', 1), ('I0', 1), ('I1', 0), ('I2', 0), ('I3', 0),
                            ('I4', 0 if 'I4' in self.missing else 1)):
            self.set_input(name, level)
        self.charger = Charger(status_bit, adapter)
        self.smbus.devices[CHARGER] = self.charger
        self.write_hooks[ESPI_SUS_ACK] = self._suspend_acknowledge
        if rating is not None:
            self.set_adc(rating)
        if battery:
            self.insert_battery(battery)

    # --- things a person can do ----------------------------------------------------

    def set_adc(self, value):
        high, low = x409ja.adc_registers(self.firmware, self.addresses, x409ja.POWER_RATING_INPUT)
        self.read_hooks[high] = lambda _: value >> 8
        self.read_hooks[low] = lambda _: value & 255

    def insert_battery(self, battery):
        self.smbus.devices[BATTERY] = battery
        self.change_input('C6', 0)

    def remove_battery(self):
        self.change_input('C6', 1)

    def plug_adapter(self, present):
        self.charger.adapter = present
        self.change_input('B0', 0 if present else 1, INT_ADAPTER)

    def press_power(self, seconds=0.2):
        self.change_input('B3', 0, INT_POWER_BUTTON)
        self.after(seconds, lambda: self.change_input('B3', 1, INT_POWER_BUTTON))

    # --- state ------------------------------------------------------------------------

    @property
    def power_state(self):
        return self.mem[self.addresses.power_state]

    @property
    def stage(self):
        return self.mem[self.addresses.stage_code]

    # --- rails and chipset --------------------------------------------------------------

    def _rail(self, delay, name, level):
        if level and name in self.missing:
            self.note('never arrives', name)
            return

        def arrive():
            if self.inputs.get(pin_index(name)) != level:
                self.change_input(name, level)
        self.after(delay, arrive)

    def output_changed(self, name, level):
        if name == 'E4':
            self._rail(RAIL_DELAY, 'I1', level)
        elif name == 'H3':
            if level:
                self.after(0.02, self._espi_up)
            else:
                self.io[ESPI_READY] = self.io[ESPI_SUS_WARN] = 0
                self._chipset_signals(0, 0, 0)
        elif name == 'B5' and not level and self.io[ESPI_SUS_WARN] & 1 and not self._s4:
            self.after(0.02, self._chipset_button)
        elif name == 'E0':
            self._rail(RAIL_DELAY, 'I2', level)
            self._rail(RAIL_DELAY * 2, 'I3', level)
        elif name == 'H6' and level and self._s3:
            self.after(0.01, lambda: self._chipset_signals(1, 1, 1))

    def _espi_up(self):
        self.io[ESPI_READY] = 3
        self.note('chipset', 'eSPI ready')

        def warn():
            self.io[ESPI_SUS_WARN] = 0x11
            self.note('chipset', 'SUS_WARN#=1')
        self.after(0.005, warn)

    def _suspend_acknowledge(self, offset, value):
        if self.io[offset] != value:
            self.note('to chipset', f'SUS_ACK# register={value:#04x}')
        self.io[offset] = value

    def _chipset_signals(self, s3, s4, reset):
        self._s3, self._s4 = s3, s4
        self.io[ESPI_SLEEP_SIGNALS] = 0x70 | s3 | s4 << 1 | s4 << 2
        self.io[ESPI_RESET_SIGNALS] = 0x70 | reset << 1 | 1
        self.note('chipset', f'SLP_S4#={s4} SLP_S3#={s3} PLTRST#={reset}')

    def _chipset_button(self):
        if self.chipset_silent:
            self.note('chipset', 'saw the button and did not answer')
            return
        self.note('chipset', 'saw the button')
        self._chipset_signals(0, 1, 0)
        self.after(0.03, lambda: self._chipset_signals(1, 1, 0))

    def shut_down(self):
        """The operating system has shut down: the chipset lowers its sleep signals."""
        self._chipset_signals(0, 0, 0)


def start_running(firmware, **options):
    """A laptop brought to S0: adapter, one second of standby, button, 1.6 seconds."""
    laptop = Laptop(firmware, **options)
    laptop.start_key_scanner()
    laptop.run(seconds=1.0)
    laptop.press_power()
    laptop.run(seconds=1.6)
    return laptop
