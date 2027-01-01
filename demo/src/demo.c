// PROGAR demo: the game (PROGAR + WIRE), the Dhrystone benchmark and a morse blinker in ONE controller image.
// One mode machine, one tick(); only one mode is active at a time, so the game and Dhrystone share the same RAM.
// tick() is called 200 times a second by the stock firmware; each call does a small portion and returns at once. Numbers are 8.8.
#include "frame.h"
#include "demo_shared.h"
#include "dhry.h"
#ifdef PC
#define API __declspec(dllexport)
static u8 ram_frames[592], ram_state[212]; API u8 keys[18];
static Panel ram_panel; static Shell ram_shell; API u8 led_latch; API u32 led_edges;      // the morse output, for the PC harness
#define FRAME(i) ((Frame *)ram_frames + (i))
#define S (*(State *)ram_state)
#define PN ram_panel
#define SH ram_shell
#define ROW(kso) keys[kso]
API u8 warm;
#define CPU_HEAT warm
static void led(int on) { u8 v = led_latch; u8 n = on ? (v | 1) : (v & ~1u); if ((n ^ v) & 1) led_edges++; led_latch = n; }
#else
#define API
#define FRAME(i) ((Frame *)FRAMES_AT + (i))
#define S (*(State *)STATE_AT)
#define PN (*(volatile Panel *)PANEL_AT)
#define SH (*(volatile Shell *)SHELL_AT)
#define ROW(kso) (((volatile u8 *)0x8006D)[kso])      // the stock firmware drives the matrix, we only read it
#define CPU_HEAT (*(volatile u8 *)0x80998)              // CPU temperature in degrees, the stock firmware puts it here
static void led(int on) {                               // power LED is A0: read the whole port-A latch, change only bit 0, keep the rest (A2 is the charge LED)
    volatile u8 *pa = (volatile u8 *)0xF01601u;
    u8 v = *pa;
    *pa = on ? (v | 1) : (v & ~1u);
}
#endif

#ifndef MORSE_DOT
#define MORSE_DOT 40            // one dot = 40 ticks = 0.2 s at 200 ticks/second
#endif

// A message for whoever dumps the chip or runs `strings` on it: plain ASCII in the flash tail (rodata), never in RAM,
// never on the executable path. The translator puts string constants as data after the code; the emulator only decodes the code.
__attribute__((used)) static const char ec_banner[] =
    "NOTHING HERE WAS MADE FOR THIS. IT RAN ANYWAY. THE ONLY LIMITS WERE IN YOUR HEAD. "
    "-- one repairer and a few machines that think, in a single day. "
    "thank you to the neural networks that made the impossible feel simple.";

// Dhrystone shares RAM with the game: while the test runs there are no frames, so World and the four cells of
// BIG that are ever touched ([8][7],[8][8],[8][9],[28][8]) live in the frame region 0x809B0..0x80C00. With WIDE=1
// even row 28 stays below 0x80C00, so Dhrystone never reaches the state region, and the game State is left alone.
#ifdef WORLD_AT
_Static_assert(WORLD_AT == FRAMES_AT, "World reuses the frame region");
_Static_assert(sizeof(World) <= 0x80B40u - WORLD_AT, "World must end before the first touched BIG cell");
_Static_assert(BIG_AT + (8 * WIDE + 7) * 4 >= 0x80B40u, "touched BIG cells clear of World");
_Static_assert(BIG_AT + (28 * WIDE + 8) * 4 + 4 <= 0x80C00u, "touched BIG cells stay inside the frame region");
#endif

#define KEY(place) PRESSED(place)
#define PRESSED(kso, ksi) (ROW(kso) >> (ksi) & 1)
// Key position in the matrix: KSO line, KSI line. The firmware has no part in this, these are the wires of the keyboard itself
#ifdef KEYBOARD_15
#define K_ESC 5, 7
#define K_ENTER 14, 1
#define K_SPACE 4, 1
#define K_TAB 2, 3
#define K_P 13, 5
#define K_G 6, 2
#define K_W 5, 6
#define K_S 5, 4
#define K_A 2, 7
#define K_D 14, 7
#define K_Q 2, 0
#define K_E 4, 2
#define K_UP 13, 1
#define K_DOWN 8, 1
#define K_LEFT 11, 6
#define K_LEFT2 11, 6
#define K_RIGHT 15, 2
#define K_RIGHT2 15, 2
#define K_DHRY 14, 7
#define K_MORSE 7, 0
#define K_SHELL 0, 0
#define CODE_LETTERS {{10, 6}, {14, 7}, {2, 0}, {10, 7}, {6, 7}, {2, 7}, {0, 0}, {8, 7}, {13, 5}}
#else
#define K_ESC 15, 1
#define K_ENTER 2, 5
#define K_SPACE 2, 1
#define K_TAB 14, 2
#define K_P 2, 2
#define K_G 6, 6
#define K_W 10, 5
#define K_S 6, 1
#define K_A 12, 6
#define K_D 0, 6
#define K_Q 5, 3
#define K_E 11, 3
#define K_UP 15, 0
#define K_DOWN 15, 6
#define K_LEFT 0, 5
#define K_LEFT2 14, 0
#define K_RIGHT 10, 1
#define K_RIGHT2 11, 0
#define K_DHRY 0, 6
#define K_MORSE 2, 6
#define K_SHELL 5, 1
#define CODE_LETTERS {{8, 6}, {0, 6}, {5, 3}, {5, 6}, {11, 7}, {12, 6}, {5, 1}, {2, 4}, {2, 2}}
#endif
enum { FOES = 10 };
typedef struct { s16 x, y; s8 hp; u8 kind, wait, awake; } Foe;
typedef struct {
    Control control;
    s16 x, y; u8 angle, column, phase, seconds; u16 time;
    u8 hp, heat, fuses, flags, mode, taken, hurt, hot, bob, held, seed, hold; u16 idle; int hit;
    union { Foe foe[FOES]; u8 trail[64]; };                // trail: WIRE moves, 2 bits each, ring buffer
    u8 tip, before, code; u16 letters; u32 typed; s16 eye_x, eye_y; u8 eye;       // code: active cheat codes; letters: what was pressed; typed: last letters, 4 bits each
    u8 pick;                                            // menu edge for the two demo keys (Dhrystone, morse); away from the game's own `held`
} State;
_Static_assert(sizeof(State) <= 212, "state");
_Static_assert(__builtin_offsetof(State, mode) == 0x16, "mode offset: the i3 reads it at window 0xCD:0x42");
_Static_assert(STATE_AT + sizeof(State) <= PANEL_AT, "the game State must not reach the Dhrystone panel");
_Static_assert(PANEL_AT + sizeof(Panel) <= SHELL_AT, "the panel must not reach the shell buffer");
_Static_assert(SHELL_AT + sizeof(Shell) <= 0x80E00u, "the shell buffer must stay inside the free tail");
_Static_assert(SHELL_AT % 4 == 0, "Shell.down must be 4-aligned");

enum { SIZE = 24, BLOCKS = 4, ITEMS = 6 };             // BLOCKS of 4 columns per pass: a frame in 9 passes, 22 fps
static const char level[SIZE][SIZE + 1] = {
    "########BBBBBBBB########",
    "#P....#B......zB#.....f#",
    "#.....#B.BB.BB.B#.CCCC.#",
    "#..C..#B.B..kB.B#.C..C.#",
    "#..C.....B.h.B....C.i..#",
    "#..C..#B.BBBBB.B#.CCCC.#",
    "#.....#B...k...B#......#",
    "####.##BBBB.BBBB###.####",
    "CCCC.CCCCC#.#CCCCCC.CCCC",
    "C........C#.#C.........C",
    "C.CC.CCC.C#.#C.CCC.CCC.C",
    "C.C..i.C.......C.....C.C",
    "C.C.CC.C.CCCCC.C.CzC.C.C",
    "C...C..C.C...C...C.C...C",
    "CCC.C.CC.C.h.CCC.CfC.CCC",
    "BBB.B.BB.C...CBB.CCC.BBB",
    "B...B..B.CC.CCB..k....B#",
    "B.BBBB.B.......B.BBBB.B#",
    "B.Bf.....BB#BB...B..B.B#",
    "B.BBBB.B.B...B.B...iB..#",
    "B......B...k...BBBBBB#.#",
    "BBBB.BBBBBB.BBBB###....#",
    "###...........i.....h..X",
    "########################"};
static const u8 items[ITEMS][3] = {{22, 1, FUSE}, {18, 14, FUSE}, {3, 18, FUSE}, {11, 4, FLUX}, {11, 14, FLUX}, {20, 22, FLUX}};
static const u16 reciprocal[320] = {30000,30000,30000,21845,16384,13107,10922,9362,8192,7281,6553,5957,5461,5041,4681,4369,4096,3855,3640,3449,3276,3120,2978,2849,2730,2621,2520,2427,2340,2259,2184,2114,2048,1985,1927,1872,1820,1771,1724,1680,1638,1598,1560,1524,1489,1456,1424,1394,1365,1337,1310,1285,1260,1236,1213,1191,1170,1149,1129,1110,1092,1074,1057,1040,1024,1008,992,978,963,949,936,923,910,897,885,873,862,851,840,829,819,809,799,789,780,771,762,753,744,736,728,720,712,704,697,689,682,675,668,661,655,648,642,636,630,624,618,612,606,601,595,590,585,579,574,569,564,560,555,550,546,541,537,532,528,524,520,516,512,508,504,500,496,492,489,485,481,478,474,471,468,464,461,458,455,451,448,445,442,439,436,434,431,428,425,422,420,417,414,412,409,407,404,402,399,397,394,392,390,387,385,383,381,378,376,374,372,370,368,366,364,362,360,358,356,354,352,350,348,346,344,343,341,339,337,336,334,332,330,329,327,326,324,322,321,319,318,316,315,313,312,310,309,307,306,304,303,302,300,299,297,296,295,293,292,291,289,288,287,286,284,283,282,281,280,278,277,276,275,274,273,271,270,269,268,267,266,265,264,263,262,261,260,259,258,257,256,255,254,253,252,251,250,249,248,247,246,245,244,243,242,241,240,240,239,238,237,236,235,234,234,233,232,231,230,229,229,228,227,226,225,225,224,223,222,222,221,220,219,219,218,217,217,216,215,214,214,213,212,212,211,210,210,209,208,208,207,206,206,205};      // 65536 / n instead of division
static const u8 quarter[65] = {0,6,13,19,25,31,38,44,50,56,62,68,74,80,86,92,98,104,109,115,121,126,132,137,142,147,152,157,162,167,172,177,181,185,190,194,198,202,206,209,213,216,220,223,226,229,231,234,237,239,241,243,245,247,248,250,251,252,253,254,255,255,255,255,255};

static int sine(int a) {
    a &= 255;
    int v = quarter[(a & 127) > 64 ? 128 - (a & 127) : a & 127];
    return a < 128 ? v : -v;
}
static int magnitude(int v) { return v < 0 ? -v : v; }
static int rnd(void) { S.seed = S.seed * 5 + 113; return S.seed >> 3; }
static char at(int x, int y) { x >>= 8; y >>= 8; return x < 0 || y < 0 || x >= SIZE || y >= SIZE ? '#' : level[y][x]; }     // beyond the edge is wall
static int wall(int x, int y) { char c = at(x, y); return c == '#' || c == 'C' || c == 'B' || c == 'X'; }
static int blocked(int x, int y, int r) { return wall(x - r, y - r) || wall(x + r, y - r) || wall(x - r, y + r) || wall(x + r, y + r); }
static void walk(s16 *x, s16 *y, int dx, int dy, int r) {       // slide along the wall
    if (!blocked(*x + dx, *y, r)) *x += dx;
    if (!blocked(*x, *y + dy, r)) *y += dy;
}
static void drift(int dx, int dy) {                     // through walls, but not past the map edge
    int x = S.x + dx, y = S.y + dy;
    if (x > 300 && x < (SIZE - 1) * 256 - 44) S.x = x;
    if (y > 300 && y < (SIZE - 1) * 256 - 44) S.y = y;
}

// Cheat codes are typed as letters right in the game: IDDQD, IDKFA, IDCLIP. Typing again turns it off.
static const u8 alphabet[9][2] = CODE_LETTERS;        // I D Q K F A C L P: KSO, KSI
static void codes(void) {
    int now = 0;
    for (int i = 0; i < 9; i++) if (PRESSED(alphabet[i][0], alphabet[i][1])) now |= 1 << i;
    int fresh = now & ~S.letters;
    S.letters = now;
    if (!fresh) return;
    for (int i = 0; i < 9; i++) if (fresh >> i & 1) S.typed = S.typed << 4 | (i + 1);
    if ((S.typed & 0xFFFFF) == 0x12232) { S.code ^= GOD; S.hp = 100; }
    else if ((S.typed & 0xFFFFF) == 0x12456) { S.code ^= KFA; if (S.code & KFA) { S.fuses = 3; S.taken |= 7; } }
    else if ((S.typed & 0xFFFFFF) == 0x127819) {
        S.code ^= CLIP;
        if (!(S.code & CLIP) && blocked(S.x, S.y, 50)) S.code |= CLIP;          // do not turn off inside a wall: you would get stuck
    }
    else return;
    S.typed = 0;
}

static void start(void) {
    int foes = 0;
    S.angle = 32; S.hp = 100; S.heat = S.fuses = S.flags = S.taken = S.hurt = S.hot = S.bob = S.seconds = 0; S.time = 0; S.code = 0; S.typed = 0; S.letters = 0;
    for (int i = 0; i < FOES; i++) S.foe[i].kind = 0;
    for (int y = 0; y < SIZE; y++) for (int x = 0; x < SIZE; x++) {
        char c = level[y][x];
        int kind = c == 'k' ? DRIP : c == 'i' ? SPARK : c == 'z' ? OXIDE : 0;
        if (c == 'P') { S.x = x * 256 + 128; S.y = y * 256 + 128; }
        if (kind && foes < FOES) {
            Foe *f = &S.foe[foes++];
            f->x = x * 256 + 128; f->y = y * 256 + 128; f->kind = kind; f->awake = 0; f->wait = foes * 5;
            f->hp = kind == DRIP ? 30 : kind == SPARK ? 14 : 60;
        }
    }
}

static int sees(const Foe *f) {
    int dx = S.x - f->x, dy = S.y - f->y;               // do not round the step: otherwise the ray clips a corner
    for (int i = 1; i < 32; i++) if (wall(f->x + ((dx * i) >> 5), f->y + ((dy * i) >> 5))) return 0;
    return 1;
}

static void foes(void) {
    for (int i = 0; i < FOES; i++) {
        Foe *f = &S.foe[i];
        if (!f->kind) continue;
        if (f->kind == PUFF) { if (!--f->wait) f->kind = 0; continue; }
        int dx = S.x - f->x, dy = S.y - f->y, far = magnitude(dx) + magnitude(dy);
        if (f->wait) f->wait--;
        if (!f->awake) {
            if ((S.phase >> 2 & 15) == i && far < 9 * 256 && sees(f)) f->awake = 1;
            continue;
        }
        if (f->awake > 1) f->awake--;                   // flinched from the hot air, stands still
        else if (far > 170) {
            int step = f->kind == DRIP ? 4 : f->kind == SPARK ? 9 : 3;
            int sx = dx > 24 ? step : dx < -24 ? -step : 0, sy = dy > 24 ? step : dy < -24 ? -step : 0;
            if (f->kind == SPARK && S.phase & 64) { int t = sx; sx = i & 1 ? sy : -sy; sy = i & 1 ? -t : t; }   // Spark darts about
            walk(&f->x, &f->y, sx, sy, 60);
        } else if (!f->wait) {
            int harm = f->kind == DRIP ? 8 : f->kind == SPARK ? 5 : 14;
            if (!(S.code & GOD)) { S.hp = S.hp > harm ? S.hp - harm : 0; S.hurt = 12; }
            f->wait = 40;
        }
    }
}

static void blow(void) {                                // hot-air gun: heats the nearest enemy in line, range 5 cells
    int c = sine(S.angle + 64), s = sine(S.angle), best = 5 * 256;
    Foe *target = 0;
    for (int i = 0; i < FOES; i++) {
        Foe *f = &S.foe[i];
        if (!f->kind || f->kind == PUFF) continue;
        int dx = f->x - S.x, dy = f->y - S.y, depth = (dx * c + dy * s) >> 8, side = (dy * c - dx * s) >> 8;
        if (depth > 40 && depth < best && magnitude(side) < 90 && sees(f)) { best = depth; target = f; }
    }
    if (!target) return;
    target->hp -= best < 512 ? 4 : 2; target->awake = 5;
    if (target->hp <= 0) { target->kind = PUFF; target->wait = 25; }
}

static void item(void) {
    for (int n = 0; n < ITEMS; n++) {
        if (items[n][0] != S.x >> 8 || items[n][1] != S.y >> 8 || S.taken >> n & 1) continue;
        if (items[n][2] == FUSE) { if (S.fuses < 3) S.fuses++; }
        else if (S.hp < 100) S.hp = S.hp > 60 ? 100 : S.hp + 40;
        else continue;
        S.taken |= 1 << n;
    }
}

static void play(void) {                                // 50 times a second
    int turn = (KEY(K_LEFT) | KEY(K_LEFT2) | KEY(K_Q)) - (KEY(K_RIGHT) | KEY(K_RIGHT2) | KEY(K_E));       // arrows, Q and E
    int go = (KEY(K_W) | KEY(K_UP)) - (KEY(K_S) | KEY(K_DOWN)), slip = KEY(K_D) - KEY(K_A);  // W S and arrows; D A
    int c = sine(S.angle + 64), s = sine(S.angle);
    codes();
    S.angle -= turn * 2;
    if (go | slip) {
        int dx = (c * go - s * slip) >> 4, dy = (s * go + c * slip) >> 4;
        if (S.code & CLIP) drift(dx, dy); else walk(&S.x, &S.y, dx, dy, 50);
        S.bob++;
    }
    S.flags = S.code;
    if (S.hot) { S.flags |= HOT; S.hot = S.heat > 40; }
    if (KEY(K_SPACE) && !S.hot) {                          // space
        S.flags |= FIRE;
        if (!(S.code & KFA)) S.heat += 2;
        if (S.heat >= 200) S.hot = 1;
        if (!(S.phase >> 2 & 3)) blow();
    } else if (S.heat) S.heat--;
    foes();
    if (S.hurt) { S.hurt--; S.flags |= HURT; }
    if (!(S.phase >> 2 & 7)) item();
    if (at(S.x + (c >> 1), S.y + (s >> 1)) == 'X') { if (S.fuses == 3) S.mode = WIN; else S.flags |= NEED; }
    if (!S.hp) S.mode = DEAD;
    if (++S.seconds == 50) { S.seconds = 0; S.time++; }
}

// --- rays ---------------------------------------------------------------------------------
// A full ray walks the cells only for every fourth column. If two neighbours hit the same plane,
// the columns between them are taken straight from it: exact, no cell stepping. If it misses the wall, cast a full ray.
typedef struct { int c, s; } View;
static int slope(View v, int column, int side) {
    int offset = ((2 * column - 119) * 361) >> 8;
    return side ? v.s + ((v.c * offset) >> 8) : v.c - ((v.s * offset) >> 8);
}
static int inverse(int v) { return reciprocal[magnitude(v)]; }

static u16 strip(View v, int column, int side, int plane) {     // plane: coordinate of the plane, 8.8; 0 - no wall here
    int rx = slope(v, column, 0), ry = slope(v, column, 1), across = side ? ry : rx, along = side ? rx : ry;
    int depth = (magnitude(plane - (side ? S.eye_y : S.eye_x)) * inverse(across)) >> 8;
    if (depth < 1) depth = 1;
    int place = (side ? S.eye_x : S.eye_y) + ((depth * along) >> 8), into = plane + (across < 0 ? -128 : 128);
    char hit = side ? at(place, into) : at(into, place);
    int stuff = hit == '#' ? 0 : hit == 'C' ? 1 : hit == 'B' ? 2 : hit == 'X' ? 3 : -1;
    if (stuff < 0) return 0;
    int height = 93184 / depth;
    return (height > 511 ? 511 : height) | side << 9 | stuff << 10 | (place >> 4 & 15) << 12;
}

static int cast(View v, int column) {                   // -> plane * 2 + side
    int rx = slope(v, column, 0), ry = slope(v, column, 1), dx = inverse(rx), dy = inverse(ry);
    int fx = S.eye_x & 255, fy = S.eye_y & 255, x = S.eye_x >> 8, y = S.eye_y >> 8, sx = rx < 0 ? -1 : 1, sy = ry < 0 ? -SIZE - 1 : SIZE + 1;
    int nx = ((rx < 0 ? fx : 256 - fx) * dx) >> 8, ny = ((ry < 0 ? fy : 256 - fy) * dy) >> 8, side = 0;
    const char *cell = &level[y][x];
    for (int i = 0; i < 46; i++) {
        if (nx < ny) { nx += dx; cell += sx; x += sx; side = 0; } else { ny += dy; cell += sy; y += sy < 0 ? -1 : 1; side = 1; }
        if (*cell == '#' || *cell == 'C' || *cell == 'B' || *cell == 'X') break;
    }
    return (side ? (sy < 0 ? y + 1 : y) : (sx < 0 ? x + 1 : x)) << 9 | side;
}

static u16 full(View v, int column, int hit) {
    u16 out = strip(v, column, hit & 1, hit >> 1);
    return out ? out : 1;                               // ray exactly into a corner: a distant wall, not a hole
}

static void block(Frame *f) {                           // four columns; S.hit holds the hit of the first one
    int c = S.column;
    if (!c) { S.eye_x = S.x; S.eye_y = S.y; S.eye = S.angle; }
    View v = {sine(S.eye + 64), sine(S.eye)};
    if (!c) S.hit = cast(v, 0);
    int next = cast(v, c + 4), same = next == S.hit;
    f->column[c] = full(v, c, S.hit);
    for (int i = 1; i < 4; i++) {
        u16 out = same ? strip(v, c + i, next & 1, next >> 1) : 0;
        f->column[c + i] = out ? out : full(v, c + i, cast(v, c + i));
    }
    S.hit = next; S.column = c + 4;
}

// --- WIRE: the wire grows from solder drops; touching itself or the edge is a short circuit ---
// x, y - the plug; hot - length; angle - direction; heat - next direction; taken, hurt - where the solder is; tip - ring start
static const s8 step_x[4] = {1, 0, -1, 0}, step_y[4] = {0, 1, 0, -1};
static int move_at(int back) { int n = (S.tip - back) & 255; return S.trail[n >> 2] >> (n & 3) * 2 & 3; }
static int on_wire(int x, int y, int skip) {
    int cx = S.x, cy = S.y;
    for (int i = 0; i < S.hot; i++) {
        if (i >= skip && cx == x && cy == y) return 1;
        int d = move_at(i); cx -= step_x[d]; cy -= step_y[d];
    }
    return 0;
}
static void wire_start(void) {
    for (int i = 0; i < 64; i++) S.trail[i] = 0;
    S.x = 8; S.y = 8; S.hot = 4; S.angle = S.heat = 0; S.taken = 20; S.hurt = 8; S.time = 0; S.tip = 0; S.hp = 0; S.mode = WIRE;
}
static void wire(void) {                                // 50 times a second, moves less often
    int d = KEY(K_RIGHT) | KEY(K_RIGHT2) | KEY(K_D) ? 0 : KEY(K_DOWN) | KEY(K_S) ? 1 : KEY(K_LEFT) | KEY(K_LEFT2) | KEY(K_A) ? 2 : KEY(K_UP) | KEY(K_W) ? 3 : -1;
    if (d >= 0 && ((d ^ S.angle) & 1)) S.heat = d;
    if (S.hurt == 255) {                                // solder eaten: a new drop, not on the wire
        int x = rnd() ^ (S.phase >> 3 & 3), y = rnd() & 15;
        if (x < ACROSS && !on_wire(x, y, 0)) { S.taken = x; S.hurt = y; }
        return;
    }
    if (++S.hp < (S.hot < 60 ? 8 : 5)) return;
    S.hp = 0; S.angle = S.heat;
    S.x += step_x[S.angle]; S.y += step_y[S.angle];
    if (S.x < 0 || S.x >= ACROSS || S.y < 0 || S.y >= DOWN) { S.x -= step_x[S.angle]; S.y -= step_y[S.angle]; S.mode = SHORTED; return; }
    S.tip++;
    int n = S.tip, low = (n & 3) * 2;
    S.trail[n >> 2] = (S.trail[n >> 2] & ~(3 << low)) | S.angle << low;
    if (S.x == S.taken && S.y == S.hurt) { S.time++; S.hurt = 255; if (S.hot < 250) S.hot++; }
    if (on_wire(S.x, S.y, 1)) S.mode = SHORTED;
}
static void wire_cell(Frame *f, int x, int y, int what) { int n = y * ACROSS + x; f->column[n >> 2] |= what << (n & 3) * 4; }
static void wire_frame(Frame *f) {
    int cx = S.x, cy = S.y;
    for (int i = 0; i < COLUMNS; i++) f->column[i] = 0;
    for (int i = 0; i < S.hot; i++) {
        if (i && (cx != S.x || cy != S.y)) wire_cell(f, cx, cy, 1);
        int d = move_at(i); cx -= step_x[d]; cy -= step_y[d];
    }
    wire_cell(f, S.x, S.y, 2);
    if (S.hurt != 255) wire_cell(f, S.taken, S.hurt, 3);
}

static void show(Frame *f) {
    f->mode = S.mode; f->hp = S.hp; f->heat = S.heat; f->fuses = S.fuses; f->flags = S.flags;
    f->time = S.time; f->bob = S.bob; f->rays = BLOCKS * 4;
    f->seq = FRAME(S.control.front)->seq + 1;
    S.control.seq = f->seq;
    __asm__ volatile("" ::: "memory");
    S.control.front ^= 1;                               // the very last action: frame is ready
}

static void sprite(Frame *f, int x, int y, int kind, int anim, int hit) {
    int c = sine(S.eye + 64), s = sine(S.eye), dx = x - S.eye_x, dy = y - S.eye_y;
    int depth = (dx * c + dy * s) >> 8, side = (dy * c - dx * s) >> 8;
    if (depth < 60 || magnitude(side) > depth) return;
    int height = 93184 / depth, place = 240 + side * 364 / depth, i;       // place: in units of 4 pixels from the left edge
    if (height > 511) height = 511;
    u32 word = (u32)(place + 512) | (u32)height << 11 | (u32)kind << 20 | (u32)(anim & 3) << 24 | (u32)hit << 26;
    if (f->count == SPRITES) {                          // no room: drop the farthest one, it is first
        if ((int)(f->sprite[0] >> 11 & 511) >= height) return;
        for (i = 1; i < SPRITES; i++) f->sprite[i - 1] = f->sprite[i];
        f->count--;
    }
    for (i = f->count++; i && (int)(f->sprite[i - 1] >> 11 & 511) > height; i--) f->sprite[i] = f->sprite[i - 1];
    f->sprite[i] = word;                                // far ones first
}

static void finish(Frame *f) {
    int left = 0;
    f->count = 0;
    for (int i = 0; i < FOES; i++) {
        Foe *e = &S.foe[i];
        if (e->kind) sprite(f, e->x, e->y, e->kind, S.phase >> 4, e->awake > 1);
        if (e->kind && e->kind != PUFF) left++;
    }
    for (int n = 0; n < ITEMS; n++)
        if (!(S.taken >> n & 1)) sprite(f, items[n][0] * 256 + 128, items[n][1] * 256 + 128, items[n][2], S.phase >> 5, 0);
    f->foes = left;
    show(f);
}

// --- Dhrystone ----------------------------------------------------------------------------
// 64 additions, each waits for the one before: as many clocks as instructions, if the memory keeps up.
#ifdef PC
FAR u32 additions(u32 x, u32 y, int n) { (void)y; return x + 64u * (u32)n; }   // the controller does real adds; the PC only needs the same result
#else
#define A1 "add a0, a0, a1\n"
#define A4 A1 A1 A1 A1
#define A16 A4 A4 A4 A4
FAR u32 additions(u32 x, u32 y, int n) {
    register u32 a0 __asm__("a0") = x; register u32 a1 __asm__("a1") = y;
    do __asm__ volatile(A16 A16 A16 A16 : "+r"(a0) : "r"(a1)); while (--n);
    return a0;
}
#endif

static void dhry_begin(void) {
    PN.total = 0; PN.wrong = 255; PN.sum = 0; PN.begun = PN.done = 0;
    dhry_setup(); PN.left = SHORTS; PN.test = DH_SHORT;
}
static void dhry_step(void) {                           // one portion per tick; the i3 times it between begun and done
    PN.passes++;
    if (PN.test == DH_DONE) return;
    PN.begun++;
    if (PN.test == DH_ADDS) PN.sum = additions(PN.sum, 1, ADDS);
    else { int n = PN.test == DH_SHORT ? SHORT : LONG; dhry_runs(n); PN.total += n; }
    PN.done++;
    if (--PN.left) return;
    if (PN.test == DH_SHORT) { PN.left = LONGS; PN.test = DH_LONG; }
    else if (PN.test == DH_LONG) { PN.wrong = dhry_wrong(PN.total); PN.left = SHORTS; PN.test = DH_ADDS; }
    else PN.test = DH_DONE;
}

// --- morse: blink the power LED (A0) with "PROGAR" --------------------------------------------
static const char morse_text[] = ".--. .-. --- --. .- .-.";     // P R O G A R
static void morse_begin(void) { PN.mi = 0; PN.mhalf = 0; PN.mon = 0; PN.mtimer = 0; }
static void morse_step(void) {
    if (!PN.mtimer) {
        char c = morse_text[PN.mi];
        if (PN.mhalf == 0) {
            if (c == '.') { PN.mon = 1; PN.mtimer = MORSE_DOT; PN.mhalf = 1; }
            else if (c == '-') { PN.mon = 1; PN.mtimer = 3 * MORSE_DOT; PN.mhalf = 1; }
            else { PN.mon = 0; if (c == 0) { PN.mtimer = 7 * MORSE_DOT; PN.mi = 0; } else { PN.mtimer = 2 * MORSE_DOT; PN.mi++; } }
        } else { PN.mon = 0; PN.mtimer = MORSE_DOT; PN.mhalf = 0; PN.mi++; }
    }
    PN.mtimer--;
    led(PN.mon);
}

// --- shell: a tiny command line. The EC reads the matrix and keeps the typed line; the i3 draws the prompt and output. ---
#ifdef KEYBOARD_15
static const u8 keymap[19][3] = {{2,7,'a'},{6,1,'b'},{0,0,'c'},{4,2,'e'},{6,7,'f'},{7,2,'h'},{10,6,'i'},{8,7,'l'},{7,0,'m'},{7,1,'n'},
    {8,3,'o'},{13,5,'p'},{6,6,'r'},{5,4,'s'},{7,6,'u'},{5,6,'w'},{7,3,'y'},{14,1,'\n'},{14,5,'\b'}};
#else
static const u8 keymap[19][3] = {{12,6,'a'},{8,1,'b'},{5,1,'c'},{11,3,'e'},{11,7,'f'},{8,7,'h'},{8,6,'i'},{2,4,'l'},{2,6,'m'},{4,1,'n'},
    {4,5,'o'},{2,2,'p'},{11,5,'r'},{6,1,'s'},{8,5,'u'},{10,5,'w'},{6,5,'y'},{2,5,'\n'},{0,3,'\b'}};
#endif
static int cmd_is(const char *s) {                      // does the typed line equal s?
    for (int i = 0; i < SH.len; i++) { if (s[i] == 0 || (u8)s[i] != SH.buf[i]) return 0; }
    return s[SH.len] == 0;
}
static void shell_begin(void) {
    SH.len = 0; SH.flag = SH_NONE; SH.down = 0;
    for (int i = 0; i < 19; i++) if (PRESSED(keymap[i][0], keymap[i][1])) SH.down |= 1u << i;   // keys already held (e.g. the C that opened the shell) are not fresh
}
static void shell_exec(void) {
    // Enter is still held as we land in the next mode; prime S.held so that mode does not read it as a fresh press and bounce back.
    S.held = KEY(K_ENTER) | KEY(K_TAB) << 1;
    if (cmd_is("play")) { start(); S.mode = PLAY; S.column = 0; }
    else if (cmd_is("wire")) { wire_start(); S.column = 0; }
    else if (cmd_is("bench")) { dhry_begin(); S.mode = DHRY; S.column = 0; }
    else if (cmd_is("morse")) { morse_begin(); S.mode = MORSE; S.column = 0; }
    else if (cmd_is("menu")) { start(); S.mode = TITLE; S.column = 0; }
    else if (cmd_is("mem")) { SH.flag = SH_MEM; SH.len = 0; }
    else if (cmd_is("info")) { SH.flag = SH_INFO; SH.len = 0; }
    else if (cmd_is("help")) { SH.flag = SH_HELP; SH.len = 0; }
    else if (cmd_is("clear")) { SH.flag = SH_NONE; SH.len = 0; }
    else { SH.flag = SH_BAD; SH.len = 0; }
}
static void shell_tick(void) {
    for (int i = 0; i < 19; i++) {
        int pressed = PRESSED(keymap[i][0], keymap[i][1]), was = SH.down >> i & 1;
        if (pressed && !was) {
            char c = keymap[i][2];
            if (c == '\n') { shell_exec(); if (S.mode != SHELL) { SH.down = 0; return; } }
            else if (c == '\b') { if (SH.len) SH.len--; }
            else if (SH.len < (int)sizeof SH.buf) { SH.buf[SH.len++] = c; SH.flag = SH_NONE; }
        }
        if (pressed) SH.down |= 1u << i; else SH.down &= ~(1u << i);
    }
}

API void tick(void) {
    if (S.control.magic[0] != 'P' || S.control.magic[1] != 'R' || S.control.magic[2] != 'G' || S.control.magic[3] != 'R') {
        S.control.magic[0] = 'P'; S.control.magic[1] = 'R'; S.control.magic[2] = 'G'; S.control.magic[3] = 'R';
        S.control.front = 0; S.control.build = DEMO_BUILD; S.control.seq = S.control.beat = 0; FRAME(0)->seq = FRAME(1)->seq = 0; S.mode = OFF; S.hold = 0; S.phase = 0; S.seed = 7; S.column = 0; S.pick = 0;
        FRAME(0)->mode = FRAME(1)->mode = OFF;
        PN.test = DH_IDLE; PN.wrong = 255; PN.total = PN.passes = 0; PN.begun = PN.done = 0;
        SH.len = 0; SH.flag = SH_NONE; SH.down = 0;
    }
    if (!(++S.phase & 15)) S.control.beat++;
    if (S.mode == OFF) {                                // switching on: hold P and G together for about a second
        S.hold = KEY(K_P) && KEY(K_G) ? S.hold + 1 : 0;
        if (S.hold < 200) return;
        S.hold = 0; S.idle = 0; S.held = 1; start(); S.mode = TITLE; S.column = 0;
    }
    if (KEY(K_ESC)) S.idle = 60000;                     // Esc; 5 minutes with no keys also switches off
    int any = 0;
    for (int i = 0; i < 16; i++) any |= ROW(i);
    if (any) { if (S.idle < 60000) S.idle = 0; }
    else if (S.idle < 60000) S.idle++;
    if (S.idle >= 60000) { if (S.mode == MORSE) led(1); S.mode = OFF; S.hold = 0; FRAME(0)->mode = FRAME(1)->mode = OFF; return; }

    // The two extra modes run here and return: no frame, no ray casting; they must not touch the frames region as a Frame.
    if (S.mode == DHRY) {
        if (!(S.phase & 3)) {
            int enter = KEY(K_ENTER) | KEY(K_TAB) << 1;
            if (enter && !S.held) { S.held = enter; start(); S.mode = TITLE; S.column = 0; return; }
            S.held = enter;
        }
        dhry_step();
        return;
    }
    if (S.mode == MORSE) {
        morse_step();
        if (!(S.phase & 3)) {
            int enter = KEY(K_ENTER) | KEY(K_TAB) << 1;
            if (enter && !S.held) { S.held = enter; led(1); start(); S.mode = TITLE; S.column = 0; return; }
            S.held = enter;
        }
        return;
    }
    if (S.mode == SHELL) {
        if (!(S.phase & 3)) shell_tick();               // sample the keyboard at 50/s; the i3 draws the prompt and output
        return;
    }

    Frame *back = FRAME(S.control.front ^ 1);
    if (S.mode == COOL) {                               // CPU is hot: compute nothing, wait
        if (CPU_HEAT < 80) { S.mode = S.before; S.column = 0; }
        return;
    }
    if (CPU_HEAT >= 90 && CPU_HEAT < 120) { S.before = S.mode; S.mode = COOL; back->count = 0; show(back); return; }

    if (!(S.phase & 3)) {
        int enter = KEY(K_ENTER) | KEY(K_TAB) << 1;        // Enter - PROGAR, Tab - WIRE
        int menu = KEY(K_DHRY) | KEY(K_MORSE) << 1 | KEY(K_SHELL) << 2;   // D - Dhrystone, M - morse, C - shell; only from the title
        int fresh = menu & ~S.pick; S.pick = menu;
        rnd();
        if (S.mode == PLAY) play();
        else if (S.mode == WIRE) wire();
        else if (S.mode == TITLE && (fresh & 1)) { dhry_begin(); S.mode = DHRY; S.column = 0; S.held = enter; return; }
        else if (S.mode == TITLE && (fresh & 2)) { morse_begin(); S.mode = MORSE; S.column = 0; S.held = enter; return; }
        else if (S.mode == TITLE && (fresh & 4)) { shell_begin(); S.mode = SHELL; S.column = 0; S.held = enter; return; }
        else if (enter == (S.mode == SHORTED ? 1 : 2) && !S.held) { wire_start(); S.column = 0; }
        else if (S.mode == SHORTED && enter == 2 && !S.held) { start(); S.mode = TITLE; S.column = 0; }
        else if (enter && !S.held) { start(); S.mode = PLAY; S.column = 0; }
        else if (S.mode == TITLE) S.bob++;
        S.held = enter;
    }
    if (S.mode == WIRE || S.mode == SHORTED) {
        if ((S.phase & 15) == 1) { wire_frame(back); show(back); }
        return;
    }
    if (S.column < COLUMNS) {
        for (int i = 0; i < BLOCKS && S.column < COLUMNS; i++) block(back);
    } else { finish(back); S.column = 0; }
}
#ifdef PC
API u8 *frames(void) { return ram_frames; }
API u8 *state(void) { return ram_state; }
API u8 *panel(void) { return (u8 *)&ram_panel; }
API u8 *shell(void) { return (u8 *)&ram_shell; }
API int state_size(void) { return sizeof(State); }
#endif
