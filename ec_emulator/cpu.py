"""NDS32 core: memory map, basic-block compiler, event queue, interrupts.

The firmware is never patched. Everything outside it is modelled as reads and
writes of memory-mapped registers (0xF00000..0xF0FFFF) plus one interrupt line.
"""
import collections
import heapq
import struct

from . import nds32

ROM_BASE, RAM_BASE, RAM_END, IO_BASE = 0x00000, 0x80000, 0x90000, 0xF00000
IO_SIZE = 0x10000
U32 = struct.Struct('<I').unpack_from
PUT32 = struct.Struct('<I').pack_into

# System register numbers as they appear in MFSR/MTSR: major<<7 | minor<<3 | extension
SR_PSW, SR_IPSW, SR_P_IPSW = 0x80, 0x81, 0x82       # processor status and its saved copies
SR_IVB = 0x89                                       # interrupt vector base
SR_IPC, SR_P_IPC = 0xA9, 0xAA                       # saved program counters
SR_INT_MASK = 0xC0
FOREVER = 1 << 62


class EmulatorStop(Exception):
    """The run cannot continue honestly (division by zero, BREAK, unsupported feature...)."""


class Cpu:
    """``speed`` is the assumed number of instructions per second of model time.

    It is a convenience, not a measurement: only times derived from the chip's
    own timers are meaningful, see docs/HOW_IT_WORKS.md.
    """

    def __init__(self, firmware, speed=4_000_000):
        if len(firmware) > RAM_BASE:
            raise ValueError('firmware image is too large')
        self.speed = speed
        self.mem = bytearray(IO_BASE + 4)
        self.mem[:len(firmware)] = firmware
        self.io = bytearray(IO_SIZE)
        self.R = [0] * 32
        self.USR = [0] * 1024
        self.SR = [0] * 1024
        self.SR[SR_PSW] = 0x10
        self.pc = 0
        self.clock = 0                  # model time, in instructions; also advances while asleep
        self.executed = 0               # instructions really executed
        self.interrupts = 0
        self.sleeping = False
        self.blocks = {}                # address -> (function, instruction count)
        self.block_limit = 64           # instructions in one block
        self._single = {}               # the same as blocks, one instruction each: for step()
        self.read_hooks = {}            # I/O offset -> function(offset) -> byte
        self.write_hooks = {}           # I/O offset -> function(offset, value)
        self.pc_hooks = {}              # address -> function(), called before the instruction
        self.stray_accesses = collections.Counter()     # accesses outside the memory map
        self.trace = None               # optional function(address) called for every block
        self._events = []
        self._event_number = 0
        self._next_check = 0
        self._names = dict(
            R=self.R, USR=self.USR, mem=self.mem, U32=U32,
            rd8=self.read8, rd16=lambda a: self.read8(a) | self.read8(a + 1) << 8, rd32=self.read32,
            wr8=self.write8, wr16=self.write16, wr32=self.write32,
            div=self._divide, mfsr=self._mfsr, mtsr=self._mtsr, setgie=self._setgie,
            setend=self._setend, brk=self._break, iret=self._iret, standby=self._standby)

    # --- memory -------------------------------------------------------------

    def read8(self, a):
        if a < IO_BASE:
            return self.mem[a]
        if a < IO_BASE + IO_SIZE:
            offset = a & 0xFFFF
            hook = self.read_hooks.get(offset)
            return hook(offset) & 255 if hook else self.io[offset]
        self.stray_accesses['read', a, self.pc] += 1
        return 0

    def read32(self, a):
        if a < IO_BASE:
            return U32(self.mem, a)[0]
        return self.read8(a) | self.read8(a + 1) << 8 | self.read8(a + 2) << 16 | self.read8(a + 3) << 24

    def write8(self, a, value):
        if RAM_BASE <= a < RAM_END:
            self.mem[a] = value
        elif IO_BASE <= a < IO_BASE + IO_SIZE:
            offset = a & 0xFFFF
            hook = self.write_hooks.get(offset)
            if hook:
                hook(offset, value)
            else:
                self.io[offset] = value
        else:                           # includes writes to the firmware image itself
            self.stray_accesses['write', a, self.pc] += 1

    def write16(self, a, value):
        if RAM_BASE <= a < RAM_END:
            self.mem[a] = value & 255
            self.mem[a + 1] = value >> 8
        else:
            self.write8(a, value & 255)
            self.write8(a + 1, value >> 8)

    def write32(self, a, value):
        if RAM_BASE <= a < RAM_END:
            PUT32(self.mem, a, value)
        else:
            for i in range(4):
                self.write8(a + i, value >> 8 * i & 255)

    # --- helpers called by the generated code ---------------------------------

    @staticmethod
    def _divide(a, b, is_signed):
        if is_signed:
            a = (a ^ 0x80000000) - 0x80000000
            b = (b ^ 0x80000000) - 0x80000000
        if b == 0:
            raise EmulatorStop('division by zero')
        q = abs(a) // abs(b)
        if (a < 0) != (b < 0):
            q = -q
        return q & 0xFFFFFFFF, (a - q * b) & 0xFFFFFFFF

    def _mfsr(self, number):
        return self.SR[number]

    def _mtsr(self, number, value):
        self.SR[number] = value
        self._next_check = 0

    def _setgie(self, enable):
        self.SR[SR_PSW] = self.SR[SR_PSW] & ~1 | enable
        self._next_check = 0

    def _setend(self, big):
        raise EmulatorStop('SETEND (changing the data byte order) is not supported')

    def _break(self, pc, code):
        raise EmulatorStop(f'BREAK/SYSCALL/TRAP {code} at {pc:#x}')

    def _iret(self):
        SR = self.SR
        pc = SR[SR_IPC]
        SR[SR_PSW], SR[SR_IPSW] = SR[SR_IPSW], SR[SR_P_IPSW]
        SR[SR_IPC] = SR[SR_P_IPC]
        self._next_check = 0
        return pc

    def _standby(self):
        self.sleeping = True
        self._next_check = 0

    # --- compiler -------------------------------------------------------------

    def _compile(self, start):
        lines, pc, count, end = [], start, 0, None
        while count < self.block_limit:
            ins = nds32.decode(self.mem.__getitem__, pc)
            lines += ins.code
            count += 1
            pc += ins.size
            end = ins.end
            if end or pc in self.pc_hooks:
                break
        kind = end[0] if end else None
        if kind is None or kind == 'sync':
            lines.append(f'return {pc}')
        elif kind == 'branch':
            lines.append(f'return {end[1]} if c else {end[2]}')
        elif kind == 'branch_call':
            lines += [f'R[30]={end[2]}', f'return {end[1]} if c else {end[2]}']
        elif kind == 'jump':
            lines.append(f'return {end[1]}')
        elif kind == 'call':
            lines += [f'R[30]={end[2]}', f'return {end[1]}']
        elif kind == 'jump_reg':
            lines.append(f'return R[{end[1]}]&0xfffffffe')
        elif kind == 'call_reg':
            lines += [f'x=R[{end[1]}]&0xfffffffe', f'R[{end[2]}]={end[3]}', 'return x']
        elif kind == 'branch_reg':
            lines.append(f'return R[{end[1]}]&0xfffffffe if c else {end[2]}')
        elif kind == 'iret':
            lines.append('return iret()')
        elif kind == 'standby':
            lines += ['standby()', f'return {end[1]}']
        else:
            raise EmulatorStop(f'{kind} at {start:#x} is decoded but not implemented')
        local = {}
        exec(compile('def block():\n ' + '\n '.join(lines), f'block_{start:x}', 'exec'), self._names, local)
        block = self.blocks[start] = (local['block'], count)
        return block

    # --- time -------------------------------------------------------------------

    @property
    def time(self):
        """Model time in seconds since reset."""
        return self.clock / self.speed

    def at(self, when, action):
        """Call ``action()`` at model time ``when`` (seconds)."""
        self._event_number += 1
        heapq.heappush(self._events, (int(when * self.speed), self._event_number, action))
        self._next_check = 0

    def after(self, delay, action):
        self.at(self.clock / self.speed + delay, action)

    def recheck(self):
        """Look at events and interrupts before the next block."""
        self._next_check = 0

    def interrupt_pending(self):
        return False

    def step(self, count=1):
        """Execute exactly ``count`` instructions; if the core sleeps, first wait for whatever wakes it.

        Interrupts are looked at before every instruction here, and only between blocks in run(). So an
        interrupt may come a few instructions earlier than in a normal run.
        """
        normal = self.blocks, self.block_limit
        self.blocks, self.block_limit = self._single, 1
        try:
            for _ in range(count):
                self.run(instructions=1)
        finally:
            self.blocks, self.block_limit = normal

    # --- main loop ----------------------------------------------------------------

    def run(self, seconds=None, instructions=None, stop_at=None):
        """Run for a time or an instruction count. Returns True if ``stop_at`` was reached."""
        end_count = self.executed + instructions if instructions else FOREVER
        end_clock = self.clock + int(seconds * self.speed) if seconds else FOREVER
        self._next_check = 0
        blocks, events, SR, hooks, trace = self.blocks, self._events, self.SR, self.pc_hooks, self.trace
        pc = self.pc
        while True:
            if self.clock >= self._next_check:
                while events and events[0][0] <= self.clock:
                    heapq.heappop(events)[2]()
                if self.interrupt_pending():
                    self.sleeping = False       # an interrupt wakes the core even if it is masked
                    psw = SR[SR_PSW]
                    if psw & 1 and not psw & 4 and SR[SR_INT_MASK] & 2:
                        SR[SR_P_IPSW], SR[SR_P_IPC] = SR[SR_IPSW], SR[SR_IPC]
                        SR[SR_IPSW], SR[SR_IPC] = psw, pc
                        level = min((psw >> 1 & 3) + 1, 3)
                        SR[SR_PSW] = psw & ~7 | level << 1
                        pc = 0x28 + (SR[SR_IVB] & 0xFFFF0000)       # hardware interrupt 1
                        self.interrupts += 1
                if self.sleeping:
                    if not events and not seconds:
                        self.pc = pc
                        raise EmulatorStop('the core sleeps and nothing will ever wake it')
                    self.clock = min(events[0][0] if events else end_clock, end_clock)
                self._next_check = min(events[0][0] if events else end_clock, end_clock)
                if self.clock >= end_clock or self.executed >= end_count:
                    self.pc = pc
                    return False
                if self.sleeping:
                    continue
                if end_count != FOREVER:
                    self._next_check = min(self._next_check, self.clock + max(1, end_count - self.executed))
            if pc in hooks:
                self.pc = pc
                hooks[pc]()
            block = blocks.get(pc)
            if block is None:
                self.pc = pc
                block = self._compile(pc)
            if trace is not None:
                trace(pc)
            self.pc = pc
            pc = block[0]()
            self.clock += block[1]
            self.executed += block[1]
            if pc == stop_at:
                self.pc = pc
                return True
