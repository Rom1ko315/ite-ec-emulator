"""ITE SMBus/I2C host controller (four channels) and simple slave devices.

Register offsets were taken from the tables inside the firmware itself: they
differ from the ones in ChromiumOS for the related IT83xx family.
"""

BYTE_TIME = 9e-5            # seconds per byte on the wire, i.e. about 100 kHz. An assumption.

# status register bits
FINISH, NACK, BYTE_DONE = 0x02, 0x20, 0x80      # NACK: nobody answered. A broken bus would be 0x08
START, LAST_BYTE = 0x40, 0x20       # control register bits
PROTOCOLS = ('quick', 'byte', 'byte', 'word', 'process-call', 'block', 'i2c-block', 'i2c')
DATA_BYTES = {0: 0, 1: 0, 2: 1, 3: 2, 4: 2, 5: 0}

#            status  control2  interrupt  line state register
CHANNELS = ((0x1C00, 0x1C10, 9, 0x1C0A),
            (0x1C11, 0x1C21, 10, 0x1C1B),
            (0x1C29, 0x1C32, 16, 0x1C31),
            (0x1C35, 0x1C3E, 4, 0x1C3D))


class Device:
    """A slave that is just a table: command -> 16-bit word or bytes for a block read."""

    def __init__(self, registers=None):
        self.registers = dict(registers or {})
        self._pointer = self._index = 0

    def value(self, command):
        value = self.registers.get(command, 0)
        return value if isinstance(value, (list, bytes)) else [value & 255, value >> 8 & 255]

    # SMBus commands
    def read(self, command, count):
        return (list(self.value(command)) + [255] * count)[:count]

    def read_block(self, command):
        value = self.registers.get(command, b'')
        return list(value) if isinstance(value, (list, bytes)) else self.value(command)

    def write(self, command, data):
        self.registers[command] = sum(byte << 8 * i for i, byte in enumerate(data))

    # raw I2C, byte by byte
    def start(self):
        self._index = 0

    def turn_around(self, written):
        self._pointer = written[0] if written else 0
        self._index = 0

    def next_byte(self):
        data = self.value(self._pointer)
        byte = data[self._index] if self._index < len(data) else 255
        self._index += 1
        return byte

    def stop(self, transfer):
        if len(transfer.written) > 1 and not transfer.read:
            self.write(transfer.written[0], transfer.written[1:])


class Transfer:
    """One bus transaction, as a logic analyser would list it."""

    def __init__(self, time, channel, address, protocol, is_read, command, answered):
        self.time, self.channel, self.address, self.protocol = time, channel, address, protocol
        self.is_read, self.command, self.answered = is_read, command, answered
        self.written, self.read = [], []

    @property
    def word(self):
        data = self.read if self.is_read else self.written
        return data[0] | data[1] << 8 if len(data) == 2 else None

    def __str__(self):
        """Bytes on the wire. The address byte already contains the read/write bit."""
        w = self.address << 1
        if not self.answered:
            wanted = '' if self.command is None else f', wanted command {self.command:02X}'
            return f'S {w | (self.is_read and self.command is None):02X} no answer P   (nobody at this address{wanted})'
        if self.protocol == 'i2c':
            parts = [f'{w:02X}'] + [f'{b:02X}' for b in self.written]
            if self.read:
                parts += ['Sr', f'{w | 1:02X}'] + [f'{b:02X}' for b in self.read]
        elif self.command is None:
            parts = [f'{w | self.is_read:02X}']
        else:
            parts = [f'{w:02X}', f'{self.command:02X}']
            if self.is_read:
                parts += ['Sr', f'{w | 1:02X}'] + [f'{b:02X}' for b in self.read]
            else:
                parts += [f'{b:02X}' for b in self.written]
        return 'S ' + ' '.join(parts) + ' P'


class _Channel:
    def __init__(self, number, base, control2, interrupt):
        self.number, self.base, self.control2, self.interrupt = number, base, control2, interrupt
        self.status = 0
        self.phase = None           # block-read, block-write, i2c-read, i2c-write, i2c-turn
        self.device = self.transfer = None
        self.queue = []
        self.remaining = 0
        self.last_byte = self.stop_after_this = False


class SmbusController:
    def __init__(self, board):
        self.board = board
        self.devices = {}           # (channel, 7-bit address) -> Device
        self.log = []               # every Transfer, in order
        self.channels = []
        for number, (base, control2, interrupt, lines) in enumerate(CHANNELS):
            channel = _Channel(number, base, control2, interrupt)
            self.channels.append(channel)
            board.read_hooks[base] = lambda _, c=channel: c.status
            board.write_hooks[base] = lambda _, value, c=channel: self._write_status(c, value)
            board.write_hooks[base + 1] = lambda _, value, c=channel: self._write_control(c, value)
            board.write_hooks[control2] = lambda _, value, c=channel: self._write_control2(c, value)
            board.read_hooks[lines] = lambda _: 7       # both lines idle high

    # --- helpers

    def _done(self, c, bits):
        c.status = c.status & ~1 | bits
        self.board.raise_interrupt(c.interrupt)

    def _later(self, bytes_, action):
        self.board.after(bytes_ * BYTE_TIME, action)

    def _reg(self, c, index):
        return self.board.io[c.base + index]

    # --- register writes

    def _write_control(self, c, value):
        # START is a command, not a setting: the chip clears it, so it must read back as 0.
        # The original version of this emulator kept it. The firmware sets LAST_BYTE with a
        # read-modify-write in the middle of a block read, and each of those writes started
        # the same block again: three copies on the bus and a damaged last character.
        self.board.io[c.base + 1] = value & ~START
        if value & LAST_BYTE:
            c.last_byte = True
        if not value & START:
            return
        c.last_byte = bool(value & LAST_BYTE)
        c.status |= 1
        command, address_byte = self._reg(c, 2), self._reg(c, 3)
        address, is_read = address_byte >> 1, address_byte & 1
        protocol = value >> 2 & 7
        device = c.device = self.devices.get((c.number, address))
        transfer = c.transfer = Transfer(self.board.time, c.number, address, PROTOCOLS[protocol],
                                         is_read, None if protocol in (0, 7) else command, device is not None)
        self.log.append(transfer)

        if protocol == 7:
            if device is None:
                c.phase = None
                self._later(1, lambda: self._done(c, NACK))
                return
            device.start()
            if is_read:
                c.phase = 'i2c-read'
                self._later(2, lambda: self._i2c_byte(c))
            else:
                c.phase = 'i2c-write'
                transfer.written.append(self._reg(c, 6))
                self._later(2, lambda: self._done(c, BYTE_DONE))
            return

        count = DATA_BYTES.get(protocol, 0)
        if device is None:
            if not is_read:
                transfer.written = [self._reg(c, 4), self._reg(c, 5)][:count]
            self._later(1, lambda: self._done(c, NACK))
            return
        if protocol == 5:
            if is_read:
                data = device.read_block(command)
                transfer.read = [len(data)] + data
                self.board.io[c.base + 4] = len(data)
                c.queue, c.phase = list(data), 'block-read'
                self._later(5, lambda: self._block_byte(c))
            else:
                transfer.written = [self._reg(c, 4), self._reg(c, 6)]
                c.remaining, c.phase = self._reg(c, 4) - 1, 'block-write'
                self._later(4, lambda: self._done(c, BYTE_DONE))
            return
        if is_read:
            data = transfer.read = device.read(command, count)
            self.board.io[c.base + 4] = data[0] if data else 0
            self.board.io[c.base + 5] = data[1] if count > 1 else 0
        else:
            transfer.written = [self._reg(c, 4), self._reg(c, 5)][:count]
            device.write(command, transfer.written)
        self._later(3 + count + is_read, lambda: self._done(c, FINISH))

    def _write_status(self, c, value):
        """Status bits are cleared by writing 1. Clearing BYTE_DONE continues a long transfer."""
        old = c.status
        c.status &= ~(value & 0xFE)
        if old & value & BYTE_DONE:
            if c.phase == 'block-read':
                self._later(1, lambda: self._block_byte(c))
            elif c.phase == 'block-write':
                if c.remaining > 0:
                    c.remaining -= 1
                    c.transfer.written.append(self._reg(c, 6))
                    self._later(1, lambda: self._done(c, BYTE_DONE))
                else:
                    c.device.write(c.transfer.command, c.transfer.written)
                    c.phase = None
                    self._later(1, lambda: self._done(c, FINISH))
            elif c.phase == 'i2c-write':
                mode = self.board.io[c.control2]
                if not mode & 2:
                    c.device.stop(c.transfer)
                    c.phase = None
                    self._later(1, lambda: self._done(c, FINISH))
                elif mode & 0x0C:
                    c.phase = 'i2c-turn'
                else:
                    c.transfer.written.append(self._reg(c, 6))
                    self._later(1, lambda: self._done(c, BYTE_DONE))
            elif c.phase == 'i2c-read':
                if c.stop_after_this:
                    c.phase = None
                    c.device.stop(c.transfer)
                    self._later(1, lambda: self._done(c, FINISH))
                else:
                    self._later(1, lambda: self._i2c_byte(c))
        self._turn(c)

    def _write_control2(self, c, value):
        self.board.io[c.control2] = value
        self._turn(c)

    # --- continuing transfers

    def _turn(self, c):
        if c.phase == 'i2c-turn' and not self.board.io[c.control2] & 4:
            c.phase = 'i2c-read'
            c.device.turn_around(c.transfer.written)
            self._later(2, lambda: self._i2c_byte(c))

    def _block_byte(self, c):
        if c.queue:
            self.board.io[c.base + 6] = c.queue.pop(0)
            self._done(c, BYTE_DONE)
        else:
            c.phase = None
            self._done(c, FINISH)

    def _i2c_byte(self, c):
        byte = c.device.next_byte()
        c.transfer.read.append(byte)
        self.board.io[c.base + 6] = byte
        c.stop_after_this = c.last_byte
        self._done(c, BYTE_DONE)
