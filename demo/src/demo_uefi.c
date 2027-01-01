// ONE program for the Core i3, started from a USB stick. It follows the controller's mode through the window 0x381-0x383:
//  - a game mode  -> draws the ready frame of PROGAR / WIRE (graphics);
//  - DHRY         -> measures its own Dhrystone, times the controller's Dhrystone, shows both;
//  - MORSE / OFF  -> a short notice.
// Writes nothing to any chip or to controller memory: only the page (0x381) and the offset (0x382) go out; data comes from 0x383.
#include "draw.h"              // brings frame.h: screen[], render(), say(), number(), box()
#include "demo_shared.h"
#include "dhry.h"              // dhry_setup / dhry_runs / dhry_wrong for the i3's own run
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

// The same message as the winning screen, as plain ASCII so a simple `strings` over this .EFI finds it. Kept, never executed.
__attribute__((used)) static const char BANNER[] =
    "NOTHING HERE WAS MADE FOR THIS. IT RAN ANYWAY. THE ONLY LIMITS WERE IN YOUR HEAD. "
    "-- one repairer and a few machines that think, in a single day. "
    "thank you to the neural networks that made the impossible feel simple.";

static u8 in8(u16 port) { u8 v; __asm__ volatile("inb %1,%0" : "=a"(v) : "Nd"(port)); return v; }
static void out8(u16 port, u8 v) { __asm__ volatile("outb %0,%1" : : "a"(v), "Nd"(port)); }
static u64 tsc(void) { u32 a, d; __asm__ volatile("lfence; rdtsc" : "=a"(a), "=d"(d)); return (u64)d << 32 | a; }

static System *st;
static u64 per_us;
static u8 old_page, old_offset;

// --- the window (page 0xC0 = 0x80000); every access checks the BIOS has not moved it, then puts it back ---
#define WPAGE(addr) (0xC0 + ((addr) >> 8 & 63))
static u8 sure(u8 page, u8 off) { for (;;) { out8(0x381, page); out8(0x382, off); u8 v = in8(0x383); if (in8(0x381) == page && in8(0x382) == off) return v; } }
static void restore(void) { out8(0x381, old_page); out8(0x382, old_offset); }
static u8 rd(u32 addr) { return sure(WPAGE(addr), addr & 0xFF); }
static u32 rd32(u32 addr) { return rd(addr) | rd(addr+1) << 8 | rd(addr+2) << 16 | (u32)rd(addr+3) << 24; }
static void fetch(u32 addr, u8 *to, int n) { for (int i = 0; i < n; i++) to[i] = rd(addr + i); }

#define PANEL_FIELD(f) (PANEL_AT + (u32)__builtin_offsetof(Panel, f))

// --- text helpers that draw onto screen[] with draw.h's font ---
static void tenth_at(int x, int y, int size, u32 col, u64 v) {     // v is tenths: draws v/10 "." v%10
    u64 whole = v / 10; int d = 1; for (u64 t = whole; t >= 10; t /= 10) d++;
    number(x, y, size, col, whole);
    say(x + 6 * size * d, y, size, col, ".");
    number(x + 6 * size * (d + 1), y, size, col, v % 10);
}

// --- the i3's own Dhrystone (same loop as the controller runs) ---
static u64 i3_rate, i3_mhz; static int i3_wrong;
FAR static u64 adds(u64 n) { u64 a = 0, one = 1; do __asm__ volatile(".rept 64\n add %1, %0\n .endr" : "+r"(a) : "r"(one)); while (--n); return a; }
static void measure_i3(void) {
    u32 runs = I3_RUNS; u64 best = 0;
    for (int go = 0; go < 3; go++) {
        dhry_setup(); u64 a = tsc(); dhry_runs(runs); u64 t = tsc() - a;
        i3_wrong |= dhry_wrong(runs);
        if (!best || t < best) best = t;
    }
    i3_rate = (u64)runs * 1000000 / (best / per_us ? best / per_us : 1);
    u64 a = tsc(); u64 total = adds(I3_RUNS / 2); u64 t = (tsc() - a) / per_us;
    i3_mhz = total / (t ? t : 1);
}

// --- the controller's Dhrystone, timed by the i3 ---
typedef struct { u64 sum, count, least; } Time;
static Time times[5];
static u64 portion(u64 limit, int *test) {           // time one portion, from the change of begun until done matches
    u8 before = rd(PANEL_FIELD(test)), was = rd(PANEL_FIELD(begun)), now;
    out8(0x381, WPAGE(PANEL_FIELD(begun))); out8(0x382, PANEL_FIELD(begun) & 0xFF);
    u64 stop = tsc() + limit;
    do if (tsc() > stop) return 0; while ((now = in8(0x383)) == was);
    u64 from = tsc();
    if (in8(0x381) != WPAGE(PANEL_FIELD(begun)) || in8(0x382) != (u8)(PANEL_FIELD(begun) & 0xFF)) return 0;
    out8(0x382, PANEL_FIELD(done) & 0xFF);
    do if (tsc() > stop) return 0; while (in8(0x383) != now);
    u64 to = tsc();
    if (in8(0x381) != WPAGE(PANEL_FIELD(done)) || in8(0x382) != (u8)(PANEL_FIELD(done) & 0xFF) || (u8)(was + 1) != now) return 0;
    *test = rd(PANEL_FIELD(test));
    return (*test == before && before >= DH_SHORT && before <= DH_ADDS) ? to - from : 0;
}

// --- screens -------------------------------------------------------------------------------
static void banner(const char *a, const char *b) {
    for (int i = 0; i < WIDTH*HEIGHT; i++) screen[i] = 0x0A0E12;
    say(-1, 90, 3, 0xC9A24A, a); if (b) say(-1, 140, 1, 0x9AA2B0, b);
}
static int digs(u64 v) { int d = 1; while (v >= 10) { v /= 10; d++; } return d; }   // decimal digit count, so a label can follow a number without overlap
static void dhry_screen(int test, u64 ite_rate, u64 ite_instr, u8 ite_wrong) {
    for (int i = 0; i < WIDTH*HEIGHT; i++) screen[i] = 0x0A0E12;
    say(16, 14, 2, 0xC9A24A, "DHRYSTONE 2.1");
    say(16, 48, 1, 0x9AA2B0, "CORE I3:"); number(72, 48, 1, 0xF4F6FF, i3_rate);
    say(72 + digs(i3_rate) * 6 + 6, 48, 1, 0x5E6675, "DHRY/S");
    say(300, 48, 1, 0x9AA2B0, "DMIPS"); tenth_at(340, 48, 1, 0xF4F6FF, i3_rate * 10 / 1757);
    say(16, 62, 1, 0x5E6675, "CLOCK ABOUT"); number(100, 62, 1, 0x9AA2B0, i3_mhz); say(100 + digs(i3_mhz) * 6 + 6, 62, 1, 0x5E6675, "MHZ");
    if (i3_wrong) say(16, 76, 1, 0xE02A18, "I3 WRONG ANSWERS");
    say(16, 110, 1, 0x9AA2B0, "ITE:");
    if (test < DH_DONE) { say(16, 130, 2, 0xFFD23A, "MEASURING..."); say(16, 160, 1, 0x5E6675, "HOLD P AND G, THEN PRESS D ON THE LAPTOP"); }
    else {
        number(72, 110, 1, 0xF4F6FF, ite_rate); say(72 + digs(ite_rate) * 6 + 6, 110, 1, 0x5E6675, "DHRY/S");
        say(300, 110, 1, 0x9AA2B0, "DMIPS"); tenth_at(340, 110, 1, 0xF4F6FF, ite_rate * 10 / 1757);
        say(16, 128, 1, 0x5E6675, "ABOUT"); tenth_at(70, 128, 1, 0x30C060, ite_instr);
        say(70 + (digs(ite_instr / 10) + 2) * 6 + 6, 128, 1, 0x5E6675, "MLN INSTR/S IN THE TEST");
        if (ite_wrong) say(16, 146, 1, 0xE02A18, "ITE WRONG ANSWERS"); else say(16, 146, 1, 0x30C060, "ANSWERS ALL RIGHT");
        if (ite_rate) { u64 f = i3_rate / ite_rate; say(16, 170, 1, 0x9AA2B0, "THE CORE I3 IS"); number(118, 170, 1, 0xFFD23A, f); say(118 + digs(f) * 6 + 6, 170, 1, 0x9AA2B0, "TIMES FASTER"); }
    }
    say(16, 250, 1, 0x5E6675, "ESC - EXIT");
}

// The winning screen: i3 draws the tribute (wording fixed, English, centered) over the won board. part = fade-in, 0..256.
static void victory(int part) {
    for (int i = 0; i < WIDTH*HEIGHT; i++) screen[i] = 0x06080B;
    u32 hi = shade(0xFFD23A, part), gr = shade(0x30E070, part), wh = shade(0xF4F6FF, part), dim = shade(0x9AA2B0, part);
    say(-1, 26, 2, hi, "NOTHING HERE WAS MADE FOR THIS.");
    say(-1, 50, 2, hi, "IT RAN ANYWAY.");
    say(-1, 92, 2, gr, "THE ONLY LIMITS WERE IN YOUR HEAD.");
    box((WIDTH - 300) / 2, 128, 300, 1, shade(0xC9A24A, part));
    say(-1, 146, 1, wh, "one repairer and a few machines that think,");
    say(-1, 160, 1, wh, "in a single day.");
    say(-1, 186, 1, dim, "thank you - to the neural networks that");
    say(-1, 200, 1, dim, "made the impossible feel simple.");
    visitor(part, 0);
}

#define SH_OFF(f) (SHELL_AT + (u32)__builtin_offsetof(Shell, f))
static void hexbyte(int x, int y, u32 col, u8 v) {
    char s[3] = {"0123456789ABCDEF"[v >> 4], "0123456789ABCDEF"[v & 15], 0};
    say(x, y, 1, col, s);
}
// The shell: i3 draws the prompt, the typed line and the last command's output, all read live from the controller.
static void shell_screen(int tick) {
    u8 len = rd(SH_OFF(len)), flag = rd(SH_OFF(flag));
    u8 buf[23]; fetch(SH_OFF(buf), buf, 22); restore();
    if (len > 22) len = 22;
    for (int i = 0; i < len; i++) if (buf[i] < 32 || buf[i] > 126) buf[i] = '?';
    buf[len] = 0;
    for (int i = 0; i < WIDTH*HEIGHT; i++) screen[i] = 0x06080B;
    say(16, 14, 2, 0x30E070, "MICRO CLAUDE OS  -  SHELL");
    say(16, 48, 1, 0xC9A24A, "claude>");
    say(16 + 8 * 6, 48, 1, 0xF4F6FF, (const char *)buf);
    if (tick & 1) box(16 + (8 + len) * 6, 48, 5, 7, 0xF4F6FF);       // blinking cursor
    if (flag == SH_HELP) {
        say(16, 80, 1, 0x9AA2B0, "COMMANDS:");
        say(16, 96, 1, 0xF4F6FF, "play   wire   bench   morse");
        say(16, 110, 1, 0xF4F6FF, "mem    info   help    clear   menu");
    } else if (flag == SH_INFO) {
        say(16, 80, 1, 0x9AA2B0, "EC:  ITE IT5125E-128   CORE NDS32");
        say(16, 94, 1, 0x9AA2B0, "FIRMWARE:  X415EA 305 / EC 307");
        say(16, 108, 1, 0x9AA2B0, "DEMO LIVES IN THE EMPTY TAIL OF THE EC");
        say(16, 126, 1, 0x5E6675, "I3 DHRYSTONE"); number(120, 126, 1, 0xFFD23A, i3_rate); say(120 + 6 * 7, 126, 1, 0x5E6675, "PER SEC");
        say(16, 140, 1, 0x30E070, "THIS LINE IS DRAWN BY THE CORE I3");
    } else if (flag == SH_MEM) {
        u8 m[16]; fetch(STATE_AT, m, 16); restore();        // read live EC RAM through the window
        say(16, 80, 1, 0x9AA2B0, "EC 0x80D2C:");
        for (int i = 0; i < 16; i++) hexbyte(16 + i * 18, 96, 0xF4F6FF, m[i]);
        say(16, 114, 1, 0x5E6675, "FIRST 4 BYTES ARE THE MAGIC PRGR");
    } else if (flag == SH_BAD) {
        say(16, 80, 1, 0xE02A18, "UNKNOWN COMMAND - TYPE help");
    }
    say(16, 250, 1, 0x5E6675, "TYPE A COMMAND, ENTER TO RUN   ESC - QUIT");
}

static u64 blit(Gop *gop, u32 *big, int wide, int high, int zoom) {
    int w = WIDTH * zoom, h = HEIGHT * zoom;
    for (int y = 0; y < HEIGHT; y++) {
        u32 *line = big + (u64)y * zoom * w;
        for (int x = 0, i = 0; x < WIDTH; x++) for (int k = 0; k < zoom; k++) line[i++] = screen[y * WIDTH + x];
        for (int k = 1; k < zoom; k++) memcpy(line + (u64)k * w, line, w * 4);
    }
    return gop->blt(gop, big, 2, 0, 0, (wide - w) / 2, (high - h) / 2, w, h, 0);
}

static void text(const char *s) { u16 b[2] = {0, 0}; for (; *s; s++) { b[0] = (u8)*s; st->out->print(st->out, b); } }
static void decnum(u64 v) { char b[21]; int i = 20; b[20] = 0; do b[--i] = '0' + v % 10; while (v /= 10); text(b + i); }
static void report(u64 ite_rate, u8 ite_wrong) {       // one text line when the test finishes: a log / the unicorn check can read it
    text("I3 "); decnum(i3_rate); text(" ITE "); decnum(ite_rate); text(ite_wrong ? " WRONG\r\n" : " OK\r\n");
}
static u64 fail(const char *why) {
    u16 two[2] = {0, 0}; Key key;
    for (; *why; why++) { two[0] = *why; st->out->print(st->out, two); }
    while (st->in->read(st->in, &key)) st->boot->stall(20000);
    return 0;
}

u64 EfiMain(void *handle, System *system) {
    static const u8 gop_id[16] = {0xDE,0xA9,0x42,0x90,0xDC,0x23,0x38,0x4A,0x96,0xFB,0x7A,0xDE,0xD0,0x80,0x51,0x6A};
    static Frame frame;
    st = system;
    Boot *b = st->boot; Gop *gop = 0; u32 *big = 0;
    b->watchdog(0, 0, 0, 0);
    if (b->locate((void *)gop_id, 0, (void **)&gop) || !gop) return fail("no graphics output");
    int wide = gop->mode->info->width, high = gop->mode->info->height, zoom = wide / WIDTH < high / HEIGHT ? wide / WIDTH : high / HEIGHT;
    if (zoom < 1) return fail("screen too small");
    if (b->allocate(2, (u64)WIDTH * zoom * HEIGHT * zoom * 4, (void **)&big)) return fail("no memory");
    u32 black = 0; gop->blt(gop, &black, 0, 0, 0, 0, 0, wide, high, 0);
    old_page = in8(0x381); old_offset = in8(0x382);
    u64 a = tsc(); b->stall(500000); per_us = (tsc() - a) / 500000; if (!per_us) per_us = 1;
    u64 second = per_us * 1000000;

    // boot splash while the i3 measures its own Dhrystone (about a second)
    for (int i = 0; i < WIDTH*HEIGHT; i++) screen[i] = 0x06080B;
    say(-1, 90, 4, 0xC9A24A, "MICRO CLAUDE OS");
    say(-1, 150, 1, 0x9AA2B0, "BOOTING - MEASURING THE CORE I3");
    blit(gop, big, wide, high, zoom);
    measure_i3();

    for (int i = 0; i < 5; i++) times[i] = (Time){0,0,0};
    int tick = 0, seen = -1; u64 ite_rate = 0, ite_instr = 0; u8 ite_wrong = 0; int finished = 0, reported = 0, win_age = 0;
    int fps = 0, newframes = 0, ctrl_hz = 0; u8 beat_was = 0; u64 mark = tsc();   // DRAW fps and CONTROL rate for the PLAY HUD
    u64 beat = tsc();
    Key key;
    for (;;) {
        u8 head[8]; fetch(STATE_AT, head, 8);          // magic[4], front, build, seq, beat
        int demo = head[0]=='P' && head[1]=='R' && head[2]=='G' && head[3]=='R' && head[5] == DEMO_BUILD;
        int mode = demo ? rd(STATE_AT + 0x16) : -1;
        restore();
        if (tsc() - beat > second / 20) { beat = tsc(); tick++; }       // animations advance about 20 times a second, not every poll
        if (tsc() - mark > second) {                                    // once a second: frames we drew, and the controller's tick rate (beat ticks 16x slower)
            mark = tsc(); fps = newframes; newframes = 0;
            ctrl_hz = (u8)(head[7] - beat_was) * 16; beat_was = head[7];
        }
        if (!demo) banner("NO DEMO IN THE CONTROLLER", "THE BIOS CHIP WAS NOT CHANGED");
        else if (mode == DHRY && !finished) {
            // tight measurement loop, like the standalone stopwatch: time portions back to back (the controller runs on its own).
            int lost = 0, shown = 0, left_test = 0;
            for (;;) {
                if (rd(STATE_AT + 0x16) != DHRY) { restore(); left_test = 1; break; }   // user pressed Enter/Tab/Esc: the controller left DHRY, stop waiting
                if (rd(PANEL_FIELD(test)) == DH_DONE) { restore(); break; }
                restore();
                Key k; if (!st->in->read(st->in, &k) && k.scan == 0x17) { restore(); goto leaving; }   // our own Esc, checked every pass including timeouts
                int which = 0; u64 took = portion(second / 5, &which); restore();
                if (!took) { if (++lost > 30) break; continue; }       // ~6 s of only-spoiled portions: give up rather than spin
                lost = 0;
                if (which >= DH_SHORT && which <= DH_ADDS) { Time *t = &times[which]; t->sum += took; t->count++; if (!t->least || took < t->least) t->least = took; }
                if (++shown % 8 == 0) { dhry_screen(1, 0, 0, 0); blit(gop, big, wide, high, zoom); }   // blt writes no port, so it does not disturb the timing
            }
            if (left_test) { finished = 0; dhry_screen(1, 0, 0, 0); goto drawn; }   // back to the menu on the controller; show nothing measured
            finished = 1;
            if (times[DH_SHORT].count && times[DH_LONG].count) {
                u64 n1 = times[DH_SHORT].sum * 1000 / times[DH_SHORT].count, n2 = times[DH_LONG].sum * 1000 / times[DH_LONG].count;
                u64 each = (n2 > n1) ? (n2 - n1) / (LONG - SHORT) : 0;
                ite_rate = each ? second * 1000 / each : 0;
                ite_instr = ite_rate * EC_COMMANDS / 10000000;            // *10 for one decimal: tenths of a million
            }
            ite_wrong = rd(PANEL_FIELD(wrong)); restore();
            if (!reported) { report(ite_rate, ite_wrong); reported = 1; }
            dhry_screen(DH_DONE, ite_rate, ite_instr, ite_wrong);
        } else if (mode == DHRY) dhry_screen(DH_DONE, ite_rate, ite_instr, ite_wrong);
        else if (mode == MORSE) { win_age = 0; banner("MORSE ON THE POWER LED", "WATCH THE POWER LAMP: IT BLINKS PROGAR"); }
        else if (mode == SHELL) { win_age = 0; shell_screen(tick); }
        else if (mode == OFF) {                                       // the launcher is asleep: the Micro Claude OS splash
            win_age = 0;
            for (int i = 0; i < WIDTH*HEIGHT; i++) screen[i] = 0x06080B;
            say(-1, 96, 4, 0xC9A24A, "MICRO CLAUDE OS");
            say(-1, 150, 1, 0x9AA2B0, "A TINY OS INSIDE THE KEYBOARD CONTROLLER");
            if (tick >> 4 & 1) say(-1, 182, 2, 0xFFD23A, "HOLD P AND G ON THE LAPTOP");
        }
        else {                                                        // a game mode: draw the ready frame, with screen_uefi's torn-frame guard
            finished = 0; for (int i = 0; i < 5; i++) times[i] = (Time){0,0,0}; ite_rate = 0;
            u8 control[8]; fetch(STATE_AT, control, 8);
            u8 cseq = control[6];
            if ((u8)cseq != (u8)seen || frame.mode == OFF || !(tick & 7)) {   // read a new frame only when its number changed
                static Frame fresh;
                fetch(FRAMES_AT + (control[4] & 1) * (u32)sizeof(Frame), (u8 *)&fresh, sizeof fresh);
                u8 again[8]; fetch(STATE_AT, again, 8);                        // re-read control: take the frame only if it did not change under us and is not OFF
                if (again[6] == cseq && fresh.mode != OFF && fresh.seq == cseq && fresh.seq != (u8)seen) { frame = fresh; seen = fresh.seq; newframes++; }
            }
            restore();
            if (frame.mode == WIN) { win_age = win_age < 256 ? win_age + 12 : 256; victory(win_age); }   // the tribute, drawn by i3
            else if (frame.mode != OFF) {
                win_age = 0; render(&frame, tick);
                if (frame.mode == PLAY) {               // HUD: frames drawn, and the EC's tick/key-scan rate (not real frames -> the ~ marker)
                    int x = 8; say(x, 6, 1, 0x5E6675, "DRAW"); x += 30; number(x, 6, 1, 0x9AA2B0, fps); x += digs(fps) * 6 + 4; say(x, 6, 1, 0x5E6675, "FPS"); x += 30;
                    say(x, 6, 1, 0x5E6675, "CONTROL"); x += 48; say(x, 6, 1, 0x30E070, "~"); x += 8; number(x, 6, 1, 0x30E070, ctrl_hz); x += digs(ctrl_hz) * 6 + 4; say(x, 6, 1, 0x5E6675, "FPS");
                }
            }
            else banner("MICRO CLAUDE OS", "ON THE LAPTOP HOLD P AND G FOR A SECOND");
        }
drawn:
        blit(gop, big, wide, high, zoom);
        if (!st->in->read(st->in, &key) && key.scan == 0x17) break;   // Esc
        b->stall(1000);                                                // poll the controller often, so the start of the Dhrystone test is not missed
    }
leaving:
    restore();
    for (int n = 0; n < 64 && !st->in->read(st->in, &key); n++) {}   // drain pending keystrokes (bounded: never spin on a held/stuck key) so shell typing does not leak into the BIOS menu
    u32 black2 = 0; gop->blt(gop, &black2, 0, 0, 0, 0, 0, wide, high, 0);
    return 0;
}
