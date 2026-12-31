// Display shim: takes the ready frame description from the EC and shows it on screen. Does not compute the game, sends no keys to the EC.
// Writes nothing to chips or EC memory: only the page number (381) and offset (382) go to the ports, data is read from 383.
#include "draw.h"
typedef unsigned long long u64;
typedef struct { u64 sign; u32 rev, size, crc, res; } Header;
typedef struct { u16 scan, ch; } Key;
typedef struct TextIn TextIn;
struct TextIn { void *reset; u64 (*read)(TextIn *, Key *); void *event; };
typedef struct TextOut TextOut;
struct TextOut { void *reset; u64 (*print)(TextOut *, u16 *); };
typedef struct { u32 version, width, height, format, mask[4], stride; } ModeInfo;
typedef struct { u32 max, mode; ModeInfo *info; u64 info_size, base, size; } Mode;
typedef struct Gop Gop;
struct Gop { void *query, *set; u64 (*blt)(Gop *, u32 *, int, u64, u64, u64, u64, u64, u64, u64); Mode *mode; };
typedef struct {
    Header h; void *before_allocate[5]; u64 (*allocate)(int, u64, void **); void *before_stall[22];
    u64 (*stall)(u64); u64 (*watchdog)(u64, u64, u64, u16 *); void *after[7]; u64 (*locate)(void *, void *, void **);
} Boot;
typedef struct { Header h; u16 *vendor; u32 revision, pad; void *in_handle; TextIn *in; void *out_handle; TextOut *out; void *err_handle, *err, *runtime; Boot *boot; } System;
_Static_assert(__builtin_offsetof(Boot, allocate) == 64 && __builtin_offsetof(Boot, stall) == 248 && __builtin_offsetof(Boot, locate) == 320, "Boot");

void *memset(void *to, int value, u64 n) { u8 *p = to; while (n--) *p++ = value; return to; }
void *memcpy(void *to, const void *from, u64 n) { u8 *p = to; const u8 *q = from; while (n--) *p++ = *q++; return to; }

static u8 in8(u16 port) { u8 v; __asm__ volatile("inb %1,%0" : "=a"(v) : "Nd"(port)); return v; }
static void out8(u16 port, u8 v) { __asm__ volatile("outb %0,%1" : : "a"(v), "Nd"(port)); }
static u64 tsc(void) { u32 a, d; __asm__ volatile("lfence; rdtsc" : "=a"(a), "=d"(d)); return (u64)d << 32 | a; }

static u32 spoiled;                                             // how many times the BIOS cut into the window
static u8 old_page, old_offset;
static void fetch(u32 address, u8 *to, int n) {                 // page C0 = 0x80000
    while (n > 0) {
        int page = 0xC0 + (address >> 8 & 63), part = 256 - (address & 255), good = 0;
        if (part > n) part = n;
        for (int go = 0; go < 4 && !good; go++) {               // SMM reads through the same window: if it moved the address, read the chunk again
            good = 1;
            out8(0x381, page);
            for (int i = 0; i < part && good; i++) { out8(0x382, address + i); to[i] = in8(0x383); good = in8(0x382) == (u8)(address + i); }
            good &= in8(0x381) == page;
            spoiled += !good;
        }
        address += part; to += part; n -= part;
    }
    out8(0x381, old_page); out8(0x382, old_offset);             // the window is not ours: restore it at once
}
static int same(const u8 *a) { return a[0] == 'P' && a[1] == 'R' && a[2] == 'G' && a[3] == 'R'; }

static u64 fail(System *st, const char *why) {                  // show the reason instead of silently returning to the menu
    u16 two[2] = {0, 0}; Key key;
    for (; *why; why++) { two[0] = *why; st->out->print(st->out, two); }
    while (st->in->read(st->in, &key)) st->boot->stall(20000);
    return 0;
}

u64 EfiMain(void *handle, System *st) {
    static const u8 gop_id[16] = {0xDE,0xA9,0x42,0x90,0xDC,0x23,0x38,0x4A,0x96,0xFB,0x7A,0xDE,0xD0,0x80,0x51,0x6A};
    static Frame frame, fresh;
    static Control control, again;
    Boot *b = st->boot; Gop *gop = 0; u32 *big = 0;
    b->watchdog(0, 0, 0, 0);
    if (b->locate((void *)gop_id, 0, (void **)&gop) || !gop) return fail(st, "PROGAR: no graphics output. Press any key");
    int wide = gop->mode->info->width, high = gop->mode->info->height, zoom = wide / WIDTH < high / HEIGHT ? wide / WIDTH : high / HEIGHT;
    if (zoom < 1) return fail(st, "PROGAR: the screen is too small. Press any key");
    int w = WIDTH * zoom, h = HEIGHT * zoom, seen = -1, shown = 0, fps = 0, tick = 0;
    if (b->allocate(2, (u64)w * h * 4, (void **)&big)) return fail(st, "PROGAR: no memory. Press any key");             // 2 = EfiLoaderData
    u32 black = 0;
    gop->blt(gop, &black, 0, 0, 0, 0, 0, wide, high, 0);
    old_page = in8(0x381); old_offset = in8(0x382);
    u64 a = tsc(); b->stall(50000); u64 second = (tsc() - a) * 20, mark = tsc(), beat = mark;
    int played = 0, off = 0, leaving = 0, speed = 0, beat_was = -1;
    Key key;
    for (;;) {
        fetch(CONTROL_AT, (u8 *)&control, 8);
        int ready = same(control.magic), draw = 0;
        if (ready) {
            if (control.seq != seen || frame.mode == OFF || !(tick & 7)) {     // no new frame - leave the window alone
                fetch(FRAMES_AT + (control.front & 1) * sizeof(Frame), (u8 *)&fresh, sizeof fresh);
                fetch(CONTROL_AT, (u8 *)&again, 8);
                if (again.seq == control.seq && fresh.mode != OFF && fresh.seq == control.seq && fresh.seq != seen) { frame = fresh; seen = fresh.seq; draw = 1; shown++; }
                off = fresh.mode == OFF ? off + 1 : 0;
            }
        } else frame.mode = OFF;
        if (off > 2) { frame.mode = OFF; if (played) break; }   // three times in a row: one corrupted byte will not kick you out of the game
        if (frame.mode != OFF) played = 1;
        u64 now = tsc();
        if (now - beat > second / 20) { beat = now; tick++; if (frame.mode != PLAY) draw = 1; }
        if (now - mark > second) { mark = now; fps = shown; shown = 0; speed = beat_was < 0 ? 0 : (u8)(control.beat - beat_was) * 16; beat_was = control.beat; if (leaving && ++leaving > 3) break; }
        if (draw) {
            render(&frame, tick);
            if (!ready) { box(0, 176, WIDTH, 24, 0x0A0E12); say(-1, 180, 2, 0xE02A18, "NO GAME IN THE CONTROLLER"); say(-1, 204, 1, 0x9AA2B0, "PRESS ANY KEY TO EXIT"); }
            if (frame.mode == PLAY) { number(8, 6, 1, 0x9AA2B0, fps); say(26, 6, 1, 0x5E6675, "FPS"); number(56, 6, 1, 0x9AA2B0, speed); say(86, 6, 1, 0x5E6675, "PASSES"); }
            for (int y = 0; y < HEIGHT; y++) {
                u32 *line = big + (u64)y * zoom * w;
                for (int x = 0, i = 0; x < WIDTH; x++) for (int k = 0; k < zoom; k++) line[i++] = screen[y * WIDTH + x];
                for (int k = 1; k < zoom; k++) memcpy(line + (u64)k * w, line, w * 4);
            }
            gop->blt(gop, big, 2, 0, 0, (wide - w) / 2, (high - h) / 2, w, h, 0);
        }
        if (!st->in->read(st->in, &key)) {                      // keys arrive here too: discard them. The EC usually catches Esc, but if it has not within 2-3 s, we exit ourselves
            if (!ready || (!played && key.scan == 0x17)) break;
            if (key.scan == 0x17 && !leaving) leaving = 1;
        }
        b->stall(1000);
    }
    while (!st->in->read(st->in, &key)) {}                      // do not leave key presses for the BIOS menu
    gop->blt(gop, &black, 0, 0, 0, 0, 0, wide, high, 0);
    return 0;
}
