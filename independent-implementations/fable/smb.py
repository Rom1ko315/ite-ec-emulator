# -*- coding: utf-8 -*-
"""Модель хост-контроллера SMBus ITE (раскладка регистров как в ChromiumOS it83xx) + журнал шины."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board import *

# смещения от 0xF01C00: HOSTA, HOCTL, HOCMD, TRASLA, D0, D1, HOBDB
CH = {'A': (0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06),
      'B': (0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17),
      'C': (0x29, 0x2A, 0x2B, 0x2C, 0x2D, 0x2E, 0x2F),
      'D': (0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B)}
PROTO = {0: 'quick', 1: 'byte', 2: 'byte-data', 3: 'word-data', 4: 'proc-call', 5: 'block'}

class Smb:
    def __init__(self, b, devices):
        self.b = b; self.dev = devices; self.log = []   # (t_ms, icount, pc, канал, addr7, rw, proto, cmd, data, ok)
        c = b.c
        self.blk = {}
        # линии шины в покое = 1: регистры состояния ножек (каналы A..D), иначе прошивка считает шину занятой (проверка 0x4872)
        for a in (0xF01C0A, 0xF01C1B, 0xF01C31, 0xF01C3D):
            c.rhook[a] = (lambda a: lambda _a: c.io[a - 0xF00000] | 0x03)(a)
        for ch, (sta, ctl, cmd, sla, d0, d1, bdb) in CH.items():
            c.whook[0xF01C00 + ctl] = (lambda ch: lambda a, v: self.ctl_w(ch, a, v))(ch)
            c.whook[0xF01C00 + sta] = (lambda ch: lambda a, v: self.sta_w(ch, a, v))(ch)

    def callers(self):
        # адреса возврата из стека: слова, перед которыми в ПЗУ стоит jal/jral (цепочка вызовов)
        c = self.b.c; sp = c.R[31]; out = []
        for i in range(0, 200, 4):
            if sp + i >= 0x81800: break
            w = c.rd(sp + i, 4)
            if 0x3600 <= w < 0x16000 and not w & 1 and (c.rom[w - 4] == 0x49 or (c.rom[w - 2] == 0xdd and (c.rom[w - 1] & 0xe0) == 0x20) or c.rom[w-4] == 0x4b):
                if not out or out[-1] != w: out.append(w)
            if len(out) >= 5: break
        return out

    def sta_w(self, ch, a, v):
        c = self.b.c; io = c.io
        sta, ctl, cmd, sla, d0, d1, bdb = CH[ch]
        cur = io[0x1C00 + sta]
        if ch in self.blk and (v & 0x80) and (cur & 0x80):
            q = self.blk[ch]
            if q:
                io[0x1C00 + bdb] = q.pop(0); io[0x1C00 + sta] = 0x80
            else:
                del self.blk[ch]; io[0x1C00 + sta] = 0x02
            return
        io[0x1C00 + sta] = cur & ~v & 0xFF      # запись 1 сбрасывает бит

    def ctl_w(self, ch, a, v):
        c = self.b.c; io = c.io
        sta, ctl, cmd, sla, d0, d1, bdb = CH[ch]
        io[a - 0xF00000] = v
        if not v & 0x40: return
        if ch in self.blk: return      # повторная запись HOCTL посреди блочного чтения — не новый СТАРТ (упрощение модели)
        proto = (v >> 2) & 7
        addr = io[0x1C00 + sla]; a7 = addr >> 1; rd = addr & 1
        cm = io[0x1C00 + cmd]
        dev = self.dev.get(a7)
        if proto == 5 and rd and self.log and self.log[-1][3:8] == (ch, a7, 'R', 5, cm) and c.icount - self.log[-1][1] < 8000:
            io[0x1C00 + sta] = 0x02; return   # то же блочное чтение, HOCTL переписан в конце блока
        ok = dev is not None
        data = None
        if ok:
            if rd:
                if proto == 5:
                    blk = dev('rblock', cm, None) or b''
                    data = bytes(blk)
                    io[0x1C00 + d0] = len(blk)
                    q = list(blk)
                    if q:
                        io[0x1C00 + bdb] = q.pop(0); self.blk[ch] = q; io[0x1C00 + sta] = 0x80
                    else:
                        io[0x1C00 + sta] = 0x02
                    self.log.append((self.b.t_ms, c.icount, self.callers(), ch, a7, 'R', proto, cm, data, ok)); return
                val = dev('r', cm, None)
                if val is None: ok = False
                else:
                    io[0x1C00 + d0] = val & 0xFF; io[0x1C00 + d1] = (val >> 8) & 0xFF
                    data = val & (0xFFFF if proto == 3 else 0xFF)
            else:
                data = io[0x1C00 + d0] | (io[0x1C00 + d1] << 8) if proto == 3 else io[0x1C00 + d0]
                if proto == 5: data = ('block', io[0x1C00 + d0], io[0x1C00 + bdb])
                if dev('w', cm, data) is False: ok = False
        else:
            if not rd:
                data = io[0x1C00 + d0] | (io[0x1C00 + d1] << 8) if proto == 3 else io[0x1C00 + d0]
        io[0x1C00 + sta] = 0x02 if ok else 0x04      # FINTR либо DEV_ERR (нет ответа)
        self.log.append((self.b.t_ms, c.icount, self.callers(), ch, a7, 'R' if rd else 'W', proto, cm, data, ok))

    def fmt(self, start=0, t0=0.0, limit=400):
        out = []; prev = None
        for t, ic, pc, ch, a7, rw, proto, cm, data, ok in self.log[start:start + limit]:
            gap = '' if prev is None else ' (пауза %.0f мс)' % (t - prev)
            prev = t
            if isinstance(data, int): ds = ('0x%04X' % data) if proto == 3 else ('0x%02X' % data)
            else: ds = repr(data)
            if rw == 'W':
                if proto == 3: bus = 'S %02X(W) A | %02X A | %02X A | %02X A | P' % (a7 << 1, cm, data & 0xFF, data >> 8)
                else: bus = 'S %02X(W) A | %02X A | данные %s | P' % (a7 << 1, cm, ds)
            else:
                bus = 'S %02X(W) A | %02X A | Sr %02X(R) A | %s | P' % (a7 << 1, cm, (a7 << 1) | 1, ds)
            if not ok: bus = 'S %02X(%s) NACK | P  [команда %02X, данные %s]' % ((a7 << 1) | (rw == 'R'), rw, cm, ds)
            out.append('t=+%8.1f мс канал %s адрес 0x%02X %s %-9s cmd=0x%02X data=%s %s вызов=%s | %s%s' % (t - t0, ch, a7, rw, PROTO.get(proto, proto), cm, ds, 'ACK' if ok else 'NACK', '<'.join('%x' % x for x in pc), bus, gap))
        return out

def battery(values=None):
    v = {0x08: 2981, 0x09: 11400, 0x0A: 0, 0x0B: 0, 0x0D: 50, 0x0E: 50, 0x0F: 2000, 0x10: 4000, 0x12: 0xFFFF, 0x13: 0xFFFF,
         0x14: 2800, 0x15: 13050, 0x16: 0x00C0, 0x17: 10, 0x18: 4200, 0x19: 11400, 0x1B: 0x5000, 0x1C: 0x1234, 0x03: 0x6001}
    if values: v.update(values)
    wr = []
    def dev(kind, cmd, data):
        if kind == 'r': return v.get(cmd, 0)
        if kind == 'rblock': return {0x20: b'ASUSTeK', 0x21: b'X409', 0x22: b'LION'}.get(cmd, b'\x00')
        wr.append((cmd, data)); return True
    dev.wr = wr; dev.v = v
    return dev

def charger():
    regs = {}
    def dev(kind, cmd, data):
        if kind == 'r': return regs.get(cmd, {0xFE: 0x0040, 0xFF: 0x0030}.get(cmd, 0))   # 0xFE/0xFF как у BQ24780S (допущение модели)
        if kind == 'rblock': return b''
        regs[cmd] = data; return True
    dev.regs = regs
    return dev


def summary(s, start=0, t0=0.0):
    """Сжатый список: каждая разная транзакция в порядке первого появления, число повторов и период."""
    import collections
    first = collections.OrderedDict()
    for t, ic, pc, ch, a7, rw, proto, cm, data, ok in s.log[start:]:
        d = data if not isinstance(data, bytes) else data.decode('latin1')
        k = (ch, a7, rw, proto, cm, d, ok, pc[1] if len(pc) > 1 else (pc[0] if pc else 0))
        if k not in first: first[k] = [t, 0, t, tuple(pc)]
        first[k][1] += 1; first[k][2] = t
    out = []
    for k, (t, n, tl, pc) in first.items():
        ch, a7, rw, proto, cm, d, ok, _ = k
        ds = ('0x%04X' % d) if isinstance(d, int) and proto == 3 else (('0x%02X' % d) if isinstance(d, int) else repr(d))
        per = (' каждые %.0f мс' % ((tl - t) / (n - 1))) if n > 1 else ''
        out.append('t=+%9.1f мс  %s 0x%02X %s %-9s cmd=0x%02X %s %s  x%d%s  вызов: %s' % (t - t0, ch, a7, rw, PROTO.get(proto, proto), cm, ds, 'ACK' if ok else 'NACK', n, per, '<'.join('%x' % x for x in pc[:4])))
    return out
