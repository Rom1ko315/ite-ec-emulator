// Probe of the 0x381..0x383 window on X415EA. A UEFI program, run from a USB stick.
// Does NOT write to EC memory or chips: only the page number (381) and offset (382) are written, 383 is read.
// The previous page and offset are restored at the end.
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;

typedef struct { u64 sign; u32 rev, size, crc, res; } Header;
typedef struct TextOut TextOut;
struct TextOut { void *reset; u64 (*print)(TextOut *, u16 *); };
typedef struct { u16 scan, ch; } Key;
typedef struct TextIn TextIn;
struct TextIn { void *reset; u64 (*read)(TextIn *, Key *); void *event; };
typedef struct { u32 version, width, height, format, mask[4], stride; } ModeInfo;
typedef struct { u32 max, mode; ModeInfo *info; u64 info_size, base, size; } Mode;
typedef struct { void *query, *set, *blt; Mode *mode; } Gop;
typedef struct {
    Header h;
    void *before_stall[28];              // from RaiseTPL to GetNextMonotonicCount
    u64 (*stall)(u64);
    u64 (*watchdog)(u64, u64, u64, u16 *);
    void *after[7];                      // ConnectController .. LocateHandleBuffer
    u64 (*locate)(void *, void *, void **);
} Boot;
typedef struct {
    Header h; u16 *vendor; u32 revision, pad;
    void *in_handle; TextIn *in; void *out_handle; TextOut *out;
    void *err_handle, *err, *runtime; Boot *boot;
} System;

_Static_assert(__builtin_offsetof(Boot, stall) == 248, "Stall");
_Static_assert(__builtin_offsetof(Boot, watchdog) == 256, "SetWatchdogTimer");
_Static_assert(__builtin_offsetof(Boot, locate) == 320, "LocateProtocol");
_Static_assert(__builtin_offsetof(System, out) == 64, "ConOut");
_Static_assert(__builtin_offsetof(System, boot) == 96, "BootServices");

static TextOut *out;
static u8 in8(u16 port) { u8 v; __asm__ volatile("inb %1,%0" : "=a"(v) : "Nd"(port)); return v; }
static void out8(u16 port, u8 v) { __asm__ volatile("outb %0,%1" : : "a"(v), "Nd"(port)); }
static u64 tsc(void) { u32 a, d; __asm__ volatile("lfence; rdtsc" : "=a"(a), "=d"(d)); return (u64)d << 32 | a; }

static void text(const char *s) {
    u16 b[2] = {0, 0};
    for (; *s; s++) {
        if (*s == '\n') { b[0] = '\r'; out->print(out, b); }
        b[0] = (u8)*s; out->print(out, b);
    }
}
static void hex(u32 v, int digits) {
    char b[9]; b[digits] = 0;
    for (int i = digits - 1; i >= 0; i--, v >>= 4) b[i] = "0123456789ABCDEF"[v & 15];
    text(b);
}
static void dec(u64 v) {
    char b[21]; int i = 20; b[20] = 0;
    do { b[--i] = '0' + v % 10; v /= 10; } while (v);
    text(b + i);
}
static u8 window(u8 page, u8 offset) { out8(0x381, page); out8(0x382, offset); return in8(0x383); }
static u32 word(u8 page, u8 offset) { return window(page, offset) | window(page, offset + 1) << 8; }

u64 EfiMain(void *handle, System *st) {
    static const u8 gop_id[16] = {0xDE,0xA9,0x42,0x90,0xDC,0x23,0x38,0x4A,0x96,0xFB,0x7A,0xDE,0xD0,0x80,0x51,0x6A};
    Gop *gop = 0;
    out = st->out;
    st->boot->watchdog(0, 0, 0, 0);
    u8 bank = in8(0x380), old_page = in8(0x381), old_offset = in8(0x382);

    text("PROGAR probe 1: read only, nothing is written to any chip\n\n");
    if (!st->boot->locate((void *)gop_id, 0, (void **)&gop) && gop) {
        ModeInfo *m = gop->mode->info;
        text("Screen "); dec(m->width); text("x"); dec(m->height); text(" stride "); dec(m->stride);
        text(" format "); dec(m->format); text("\n");
    } else text("Screen: no GOP\n");

    text("Ports 380-382: "); hex(bank, 2); text(" "); hex(old_page, 2); text(" "); hex(old_offset, 2); text("\n");
    out8(0x381, 0xC9); out8(0x382, 0x5A);
    int closed = in8(0x381) != 0xC9 || in8(0x382) != 0x5A;
    text("Page C9: power "); hex(window(0xC9, 0x90), 2);
    text(" battery "); hex(window(0xC9, 0x91), 2);
    text(" cpu "); dec(window(0xC9, 0x98)); text(" C, fan "); dec(word(0xC9, 0x9C));
    text(" rpm, "); dec(word(0xC9, 0xA0)); text(" mV, left "); dec(word(0xC9, 0xA2));
    text(" of "); dec(word(0xC9, 0xA4)); text(" mAh\n\n");

    // pages of the 6 KB RAM: first 8 bytes; all FF or all 00 means the window does not show them
    for (int page = 0xC0; page < 0xD8; page++) {
        hex(page, 2); text(": ");
        for (int i = 0; i < 8; i++) { hex(window(page, i), 2); text(" "); }
        text(page % 3 == 2 ? "\n" : "  ");
    }

    u64 a = tsc(); st->boot->stall(100000); u64 ticks_us = (tsc() - a) / 100000;
    u32 sum = 0;
    if (!ticks_us) ticks_us = 1;
    a = tsc();
    for (int i = 0; i < 10000; i++) { out8(0x382, i); sum += in8(0x383); }
    u64 ns = (tsc() - a) / 10 / ticks_us;
    text("\nOne byte takes "); dec(ns); text(" ns, 600 bytes "); dec(ns * 600 / 1000); text(" us (check ");
    hex(sum, 8); text(")\n");

    // RAM chunks the game will use: watch for 30 seconds whether the stock firmware writes there. Press keys, unplug the adapter
    static const struct { u32 from, size; } parts[2] = {{0x809B0, 592}, {0x80D2C, 212}};
    static u8 first[804], touched[804];
    int missed = 0;
    text("\nRAM for the game, 30 s: press keys, unplug and plug the adapter\n");
    for (int round = 0; round < 300; round++) {
        for (int p = 0, n = 0; p < 2; p++) for (u32 i = 0; i < parts[p].size; i++, n++) {
            u32 address = parts[p].from + i;
            u8 page = 0xC0 + (address >> 8 & 63), v = 0;
            int good = 0;
            for (int go = 0; go < 5 && !good; go++) { v = window(page, address); good = in8(0x382) == (u8)address && in8(0x381) == page; }
            if (!good) { missed++; continue; }                  // BIOS holds the window: byte not read, and we say so
            if (!round) first[n] = v; else if (v != first[n]) touched[n] = 1;
        }
        if (round % 10 == 0) text(".");
        st->boot->stall(80000);
    }
    int changed = 0, filled = 0, shown = 0;
    for (int n = 0; n < 804; n++) { changed += touched[n]; filled += first[n] != 0; }
    text("\nChanged bytes: "); dec(changed); text(", not zero: "); dec(filled); text(", not read: "); dec(missed); text("\n");
    text(closed || missed ? "STOP: the window does not work, do not flash\n" : changed || filled ? "STOP: this memory is used, do not flash\n" : "OK: the memory is free\n");
    for (int n = 0; n < 804 && shown < 12; n++) if (touched[n]) { hex(n < 592 ? 0x809B0 + n : 0x80D2C + n - 592, 5); text(" "); shown++; }
    while (!st->in->read(st->in, &(Key){0})) {}                 // discard keys pressed during the check

    out8(0x381, old_page); out8(0x382, old_offset);
    text("\nTake a photo. Any key = exit\n");
    Key key;
    while (st->in->read(st->in, &key)) st->boot->stall(20000);
    return 0;
}
