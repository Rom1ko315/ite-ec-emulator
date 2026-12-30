"""On-chip peripherals: interrupt controller, timers, GPIO, keyboard scanner, PS/2 host port."""
from .cpu import Cpu
from .smbus import SmbusController

PORTS = 'ABCDEFGHIJKLM'
INT_KEYBOARD_BUFFER_EMPTY, INT_POWER_BUTTON, INT_HOST_BYTE, INT_HOST_REPORT = 2, 14, 24, 67
INT_DELAY_TIMER, INT_KEY_SCAN, INT_ADAPTER, INT_TICK_TIMER = 58, 84, 106, 157

INTC = 0x1100
STATUS_REGS = [0, 1, 2, 3, 0x14] + [0x18 + 4 * i for i in range(16)]
ENABLE_REGS = [4, 5, 6, 7, 0x15] + [0x19 + 4 * i for i in range(16)]
GPIO_DATA, GPIO_CONTROL = 0x1601, 0x1610
KEY_COLUMNS = 0x1D10
HOST_STATUS, KEYBOARD_OUT, AUX_OUT, HOST_IN = 0x1304, 0x1306, 0x1308, 0x130A
REPORT_STATUS, REPORT_IN = 0x1520, 0x1522        # another port from the PC, used for messages to the EC
TIMER_CLOCKS = (32768, 1024, 32)        # Hz, from the ChromiumOS map of a related chip


def pin_index(name):
    return PORTS.index(name[0]), int(name[1])


class Board(Cpu):
    """``events`` collects (time, kind, details...) for everything visible from outside."""

    def __init__(self, firmware, speed=4_000_000):
        super().__init__(firmware, speed)
        self.events = []
        self.io[0x2000:0x2003] = b'\x83\x20\x0a'        # chip identification registers
        self._pending = bytearray(32)
        for i, offset in enumerate(STATUS_REGS):
            self.read_hooks[INTC + offset] = lambda _, i=i: self._pending[i]
            self.write_hooks[INTC + offset] = lambda _, value, i=i: self._clear_pending(i, value)
        for offset in ENABLE_REGS:
            self.write_hooks[INTC + offset] = self._write_enable
        self.read_hooks[INTC + 0x10] = lambda _: self._vector()

        self._timer_generation = {}
        self.write_hooks[0x1F0C] = lambda o, v: self._write_timer(o, v, INT_DELAY_TIMER)
        self.write_hooks[0x1F12] = lambda o, v: self._write_timer(o, v, INT_TICK_TIMER)
        self.write_hooks[0x1F05] = self._timer_control
        self.write_hooks[0x200B] = self._wait_next_clock

        self.inputs = {}                                # (port, bit) -> level driven from outside
        self.latches = bytearray(16)
        for port in range(13):
            self.read_hooks[GPIO_DATA + port] = lambda o: self._read_port(o - GPIO_DATA)
            self.write_hooks[GPIO_DATA + port] = lambda o, v: self._write_port(o - GPIO_DATA, v)
        for offset in range(GPIO_CONTROL, GPIO_CONTROL + 13 * 8):
            self.write_hooks[offset] = self._write_pin_mode

        self.smbus = SmbusController(self)

        self.pressed = set()                            # {(KSO column, KSI row)}
        for column in range(18):
            self.read_hooks[KEY_COLUMNS + column] = lambda o: self._read_column(o - KEY_COLUMNS)
        self.read_hooks[0x1D04] = lambda _: self._read_rows()

        self.host_bytes = []                            # (time, register, byte) sent to the PC
        self._host_status = 0
        self.read_hooks[HOST_STATUS] = lambda _: self._host_status
        self.write_hooks[KEYBOARD_OUT] = self.write_hooks[AUX_OUT] = self._byte_to_host

    def note(self, kind, *details):
        self.events.append((self.time, kind, *details))

    # --- interrupts -------------------------------------------------------------

    def raise_interrupt(self, number):
        self._pending[number >> 3] |= 1 << (number & 7)
        self.recheck()

    def _clear_pending(self, i, value):
        self._pending[i] &= ~value & 255
        self.recheck()

    def _write_enable(self, offset, value):
        self.io[offset] = value
        self.recheck()

    def _vector(self):
        for i in range(20, -1, -1):
            active = self._pending[i] & self.io[INTC + ENABLE_REGS[i]]
            if active:
                return 0x10 + 8 * i + active.bit_length() - 1
        return 0x0F

    def interrupt_pending(self):
        return self._vector() != 0x0F

    # --- time -----------------------------------------------------------------------

    def _wait_next_clock(self, offset, value):
        """A write here stalls the core until the next edge of the 65,536 Hz clock."""
        period = self.speed / 65536
        self.clock = int((int(self.clock / period) + 1) * period) + 1

    def _write_timer(self, offset, value, interrupt):
        self.io[offset] = value
        self._start_timer(interrupt)

    def _timer_control(self, offset, value):
        self.io[offset] = value & ~4
        if value & 4:
            self._start_timer(INT_DELAY_TIMER)

    def _start_timer(self, interrupt):
        divider, top, high, low = ((0x1F0A, 0x1F0E, 0x1F0B, 0x1F0C) if interrupt == INT_DELAY_TIMER
                                   else (0x1F10, 0x1F13, 0x1F11, 0x1F12))
        generation = self._timer_generation[interrupt] = self._timer_generation.get(interrupt, 0) + 1
        count = self.io[top] << 16 | self.io[high] << 8 | self.io[low]
        if count == 0:
            return
        period = (count + 1) / TIMER_CLOCKS[min(self.io[divider] & 3, 2)]
        started = self.time

        def fire(n=1):
            if self._timer_generation[interrupt] != generation:
                return                                  # reprogrammed meanwhile
            if interrupt == INT_DELAY_TIMER:
                self.io[0x1F05] |= 8
            self.raise_interrupt(interrupt)
            self.at(started + period * (n + 1), lambda: fire(n + 1))

        self.at(started + period, fire)

    # --- GPIO -------------------------------------------------------------------------

    def _is_output(self, port, bit):
        return self.io[GPIO_CONTROL + 8 * port + bit] & 0xC0 == 0x40

    def _read_port(self, port):
        value = 0
        for bit in range(8):
            level = self.latches[port] >> bit & 1 if self._is_output(port, bit) else self.inputs.get((port, bit), 1)
            value |= level << bit
        return value

    def _write_port(self, port, value):
        changed = self.latches[port] ^ value
        self.latches[port] = value
        for bit in range(8):
            if changed >> bit & 1 and self._is_output(port, bit):
                name, level = f'{PORTS[port]}{bit}', value >> bit & 1
                self.note('output', name, level)
                self.output_changed(name, level)

    def _write_pin_mode(self, offset, value):
        old, self.io[offset] = self.io[offset], value
        port, bit = divmod(offset - GPIO_CONTROL, 8)
        if value & 0xC0 == 0x40 != old & 0xC0:          # the pin has just become an output
            self.output_changed(f'{PORTS[port]}{bit}', self.latches[port] >> bit & 1)

    def output_changed(self, name, level):
        """Overridden by the model of the rest of the laptop."""

    def output(self, name):
        port, bit = pin_index(name)
        return self.latches[port] >> bit & 1

    def set_input(self, name, level):
        self.inputs[pin_index(name)] = level

    def change_input(self, name, level, interrupt=None):
        """Drive an input pin, write it down, and optionally raise its wake-up interrupt."""
        self.set_input(name, level)
        self.note('input', name, level)
        if interrupt is not None:
            self.raise_interrupt(interrupt)

    # --- keyboard matrix and PS/2 port ----------------------------------------------------

    def _read_column(self, column):
        return 255 & ~sum(1 << row for c, row in self.pressed if c == column)

    def _read_rows(self):
        driven = self.io[0x1D00] | self.io[0x1D01] << 8 | self.io[0x1D03] << 16
        return 255 & ~sum(1 << row for c, row in self.pressed if not driven >> c & 1)

    def start_key_scanner(self, period=0.005):
        """The chip scans the matrix by itself and interrupts when done. The period is assumed."""
        def scan():
            if self.io[0x1D25] & 1:
                self.raise_interrupt(INT_KEY_SCAN)
            self.after(period, scan)
        self.after(period, scan)

    def _byte_to_host(self, offset, value):
        self.note('to host', value)
        self.host_bytes.append((self.time, offset, value))
        self._host_status |= 1

        def taken():
            self._host_status &= ~1
            self.raise_interrupt(INT_KEYBOARD_BUFFER_EMPTY)
        self.after(0.0003, taken)

    def host_writes(self, value, is_command):
        """The PC writes a byte to port 64h (command) or 60h (data)."""
        self.io[HOST_IN] = value
        self._host_status = self._host_status & ~8 | 2 | (8 if is_command else 0)

        def read(_):
            self._host_status &= ~2
            return value
        self.read_hooks[HOST_IN] = read
        self.raise_interrupt(INT_HOST_BYTE)
        self.run(seconds=0.02)

    def host_reports(self, command, data):
        """The PC sends a command with one byte of data to the EC over its third message port."""
        for value, flags in ((command, 2 | 8), (data, 2)):
            self.io[REPORT_STATUS] = flags

            def read(_, value=value):
                self.io[REPORT_STATUS] &= ~2
                return value
            self.read_hooks[REPORT_IN] = read
            self.raise_interrupt(INT_HOST_REPORT)
            self.run(seconds=0.02)
