# -*- coding: utf-8 -*-
"""Окружение платы для эмулятора: GPIO, журнал вызовов."""
import sys, os, struct, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import find_ec
from nds import CPU, Unknown, RN

ROM = find_ec.read()
GPIO_TAB = 0x160e8
PORTS = '?ABCDEFGHIJKLM'

def pin(i):
    p, m, f = struct.unpack_from('<III', ROM, GPIO_TAB + i * 12)
    return PORTS[p + 1], m.bit_length() - 1

class Board:
    def __init__(self, log_gpio=True):
        c = self.c = CPU(ROM)
        self.ext = [0xFF] * 16          # внешние уровни на ножках, по портам (индекс = смещение GPDR)
        self.lat = [0] * 16
        self.outmask = [0] * 16
        self.events = []                # (icount, текст)
        self.gpio_out = {}              # (порт, бит) -> уровень, последний записанный
        for off in range(1, 14):
            c.rhook[0xF01600 + off] = self._gpdr_r
            c.whook[0xF01600 + off] = self._gpdr_w
        for a in range(0xF01610, 0xF01680):
            c.whook[a] = self._gpcr_w
        self.log_gpio = log_gpio

    def _gpdr_r(self, a):
        o = a - 0xF01600
        return (self.lat[o] & self.outmask[o]) | (self.ext[o] & ~self.outmask[o] & 0xFF)

    def _gpdr_w(self, a, v):
        o = a - 0xF01600
        ch = (self.lat[o] ^ v) & 0xFF
        self.lat[o] = v
        if self.pch and o == 2 and (ch & 0x20) and (v & 0x20) and (self.lat[1] & 1):
            self.c.io[0x3202] = 0x77   # VW idx2: SLP_S3#, SLP_S4#, SLP_S5# = 1, valid
            self.c.io[0x3203] = 0x33   # VW idx3: биты 0,1 (PLTRST#) = 1; бит 2 (OOB_RST_WARN) = 0
            self.events.append((self.c.icount, self.c.pc, 'PCH(модель): SLP_S5#/S4#/S3#=1 по импульсу PWRBTN#'))
        if self.log_gpio:
            for b in range(8):
                if ch >> b & 1:
                    self.events.append((self.c.icount, self.c.pc, 'GPIO %s%d=%d%s' % (PORTS[o], b, v >> b & 1, '' if self.outmask[o] >> b & 1 else ' (не выход)')))

    def _gpcr_w(self, a, v):
        self.c.io[a - 0xF00000] = v
        o = (a - 0xF01610) // 8 + 1
        b = (a - 0xF01610) % 8
        if v & 0x40 and not v & 0x80:
            self.outmask[o] |= 1 << b
        else:
            self.outmask[o] &= ~(1 << b)

    def set_in(self, name, level):
        o = PORTS.index(name[0]); b = int(name[1])
        if level: self.ext[o] |= 1 << b
        else: self.ext[o] &= ~(1 << b)

def isr_addr(g):
    if g < 4: return 0xF01100 + g, 0xF01104 + g
    if g < 23: return 0xF01114 + 4 * (g - 4), 0xF01115 + 4 * (g - 4)
    return 0xF01190 + 4 * (g - 23), 0xF01191 + 4 * (g - 23)

class Board2(Board):
    """+ контроллер прерываний ITE (IVECT 0xF01110), таймер тика, клавиатурная матрица, KBC."""
    def __init__(self, **kw):
        super().__init__(**kw)
        c = self.c
        self.pending = set()
        self.ivect = 0x10
        self.ticks = 0
        self.t_ms = 0.0                 # модельное время, мс (по регистрам таймера)
        self.keys = set()               # нажатые клавиши: (столбец KSO, строка KSI)
        self.kbc_out = []               # (t_ms, icount, байт) — что ушло хосту через KBHIKDOR
        self.tick_irq = 157
        self.busy_tick = 30000          # тик каждые N команд, если прошивка не спит (допущение)
        self.since = 0
        self.isrmap = {}
        for g in range(29):
            ia, ea = isr_addr(g)
            self.isrmap[ia] = g
            c.whook[ia] = self._isr_w
        c.rhook[0xF01110] = lambda a: self.ivect
        c.rhook[0xF01D04] = self._ksi_r
        c.whook[0xF01306] = self._kbd_w
        c.whook[0xF01308] = self._kbd_w
        c.whook[0xF0200B] = self._wnckr
        self.pch = False

    def _isr_w(self, a, v):
        g = self.isrmap[a]
        cur = self.c.io[a - 0xF00000] & ~v & 0xFF
        self.c.io[a - 0xF00000] = cur
        for b in range(8):
            if v >> b & 1:
                self.pending.discard(g * 8 + b)

    def _wnckr(self, a, v):
        # ITE: запись в WNCKR (0xF0200B) = задержка 15,26 мкс (так написано в ChromiumOS EC, udelay для it83xx)
        self.t_ms += 0.01526

    def raise_irq(self, n):
        ia, ea = isr_addr(n // 8)
        self.c.io[ia - 0xF00000] |= 1 << (n % 8)
        self.pending.add(n)

    def _ksi_r(self, a):
        io = self.c.io
        kso = io[0x1D00] | (io[0x1D01] << 8) | (io[0x1D03] << 16)
        v = 0xFF
        for col, row in self.keys:
            if not (kso >> col) & 1:
                v &= ~(1 << row)
        return v

    def _kbd_w(self, a, v):
        self.c.io[a - 0xF00000] = v
        self.kbc_out.append((self.t_ms, self.c.icount, a & 0xFF, v))

    def tick_period_ms(self):
        io = self.c.io
        cnt = (io[0x1F13] << 16) | (io[0x1F11] << 8) | io[0x1F12]
        psr = io[0x1F10] & 3
        f = [32768.0, 1024.0, 32.0, 0][psr]
        if not f or not cnt: return None
        return cnt * 1000.0 / f

    def deliver(self):
        c = self.c
        if not (c.sr[0x80] & 1): return False
        for n in sorted(self.pending):
            ia, ea = isr_addr(n // 8)
            if c.io[ea - 0xF00000] >> (n % 8) & 1:
                self.ivect = n + 0x10
                c.irq(10)
                return True
        return False

    def tick(self):
        self.ticks += 1
        p = self.tick_period_ms()
        self.t_ms += p if p else 0
        self.raise_irq(self.tick_irq)

    def run(self, n, chunk=None):
        """Выполнить n команд; тик таймера — когда прошивка спит (standby) или каждые busy_tick команд."""
        c = self.c
        done = 0
        while done < n:
            if c.halted:
                self.tick(); self.since = 0
                if not self.deliver():
                    c.halted = True
                    # прерывания запрещены и спим — будим всё равно (standby просыпается и с GIE=0)
                    c.halted = False
            step = min(n - done, self.busy_tick - self.since)
            k = c.run(step)
            done += k; self.since += k
            if not c.halted and self.since >= self.busy_tick:
                self.tick(); self.since = 0
            if not c.halted:
                self.deliver()
            if k == 0 and not c.halted:
                break
        return done

def snapshot(b):
    c = b.c
    return dict(R=c.R[:], pc=c.pc, ram=bytes(c.ram), io=bytes(c.io), sr=dict(c.sr), usr=dict(c.usr), halted=c.halted,
                icount=c.icount, ext=b.ext[:], lat=b.lat[:], om=b.outmask[:], pending=set(b.pending), ivect=b.ivect,
                ticks=b.ticks, t=b.t_ms, since=b.since, nev=len(b.events), nk=len(b.kbc_out), keys=set(b.keys))

def restore(b, s):
    c = b.c
    c.R[:] = s['R']; c.pc = s['pc']; c.ram[:] = s['ram']; c.io[:] = s['io']
    c.sr.clear(); c.sr.update(s['sr']); c.usr.clear(); c.usr.update(s['usr']); c.halted = s['halted']
    c.icount = s['icount']; b.ext[:] = s['ext']; b.lat[:] = s['lat']; b.outmask[:] = s['om']
    b.pending = set(s['pending']); b.ivect = s['ivect']; b.ticks = s['ticks']; b.t_ms = s['t']; b.since = s['since']
    del b.events[s['nev']:]; del b.kbc_out[s['nk']:]; b.keys = set(s['keys'])

def boot(extra=None, n=600000):
    """Старт до спокойного состояния: блок питания подключён (B0=0), батареи нет (C6=1), eSPI отвечает."""
    b = Board2(); c = b.c
    c.io[0x310F] = 3      # eSPI: канал VW включён и готов (ответ PCH)
    c.io[0x3241] = 0x11   # VW 0x41: SUS_WARN#=1, valid
    b.set_in('B0', 0)
    if extra: extra(b)
    b.run(n)
    return b

WAKE_IRQ = {'B3': 14, 'B0': 106, 'B1': 107}   # прочитано в коде обработчиков 0x3e42, 0x4362, 0x4392

def change(b, name, level):
    """Сменить уровень на входе и, если это ножка с пробуждением, поднять её прерывание."""
    b.set_in(name, level)
    if name in WAKE_IRQ:
        b.raise_irq(WAKE_IRQ[name])

def fmt_events(b, start=0, t0=0.0):
    out = []
    for ic, pc, txt in b.events[start:]:
        if 'не выход' in txt: continue
        out.append('  ic=%d pc=%x %s' % (ic, pc, txt))
    return out

def boot_s0(n_after=2500000, hold_chunks=10):
    """Старт + нажатие кнопки питания + модель PCH -> рабочее состояние S0."""
    b = boot(); b.pch = True
    change(b, 'B3', 0)
    for i in range(n_after // 20000):
        b.run(20000)
        if i == hold_chunks: change(b, 'B3', 1)
    return b

def host_kbc(b, val, cmd):
    """Хост пишет в порт 0x64 (cmd=True) или 0x60: IBF в KBHISR, байт в KBHIDIR, прерывание KBC_IN (IRQ 24)."""
    c = b.c
    c.io[0x1304] = (c.io[0x1304] & ~0x08) | 0x02 | (0x08 if cmd else 0)
    c.io[0x130A] = val
    def rd(a):
        c.io[0x1304] &= ~0x02
        return c.io[0x130A]
    c.rhook[0xF0130A] = rd
    b.raise_irq(24)

def kbd_ready(extra_host=True):
    b = boot_s0(); c = b.c
    for i in range(18): c.io[0x1D10 + i] = 0xFF
    b.run(200000)
    if extra_host:
        host_kbc(b, 0xAE, True); b.run(60000)      # включить клавиатуру
    return b

def key(b, col, row, down):
    c = b.c
    if down: c.io[0x1D10 + col] &= ~(1 << row)
    else: c.io[0x1D10 + col] |= (1 << row)
    b.raise_irq(84)
