// Draws a ready frame description into a 480x270 picture. Shared by the UEFI program and the PC preview.
// No game logic or state here: whatever comes from the EC gets drawn. All graphics are original, drawn right here.
#pragma once
#include "frame.h"
#include "server_tan.h"
enum { WIDTH = 480, HEIGHT = 270 };
static u32 screen[WIDTH * HEIGHT];

static const char *const art[7][16] = {{0},
{   // Drip: a solder drop come to life
"................",".......W........","......WSS.......","......SSS.......",".....WSSSS......","....WSSSSSS.....","....SSSSSSS.....","...WSSSSSSSS....",
"...SSRRSSRRS....","...SSRYSSRYS....","...SSSSSSSSSD...","...SSKKKKKSSD...","...SSSKRKSSDD...","....SSSSSSDD....","..DSSDDDSSSDD...",".DDDD..DD.DDDD.."},
{   // Spark
"................",".....Y....Y.....",".Y...YY..Y....Y.","..YY..YYYY..YY..","...YYYWWWWYYY...","....YWWWWWWY....","..YYWKWWWKWWYY..","YYYWWKKWKKWWWYYY",
"..YYWWWWWWWWYY..","....YWKKKKWY....","...YYWWKKWWYY...","..YY.YYWWYY.YY..",".Y...Y.YY.Y...Y.","....Y..Y...Y....","......Y.........","................"},
{   // Oxide: a bug made of green corrosion
"..G..........G..","...G........G...","....GGGGGGGG....","...GTTGTTGTTG...","G.GTTTTGGTTTTG.G",".GTTRRTTTTRRTTG.","..TTRYTTTTYRTT..","G.TTTTTTTTTTTT.G",
".GGTTKKKKKKTTGG.","..TTKWKWWKWKTT..","G.GTTKKKKKKTTG.G",".GGGTTGTTGTTGGG.","..G.GGTTTTGG.G..",".G...GGGGGG...G.","G....G....G....G","....G......G...."},
{   // Fuse
"................","................","................","................","................","..SSS......SSS..",".SWSSBBBBBBSWSS.",".SWSSB.YY.BSWSS.",
".SWSSY.YY.YSWSS.",".SWSSB.YY.BSWSS.",".SWSSBBBBBBSWSS.","..DDD......DDD..","................","................","................","................"},
{   // Flux jar: heals
"................","................","................",".....DDDDDD.....",".....DSSSSD.....","....OOOOOOOO....","...OAAAAAAAAO...","...OAWWWWWWAO...",
"...OAWWGGWWAO...","...OAWGGGGWAO...","...OAWWGGWWAO...","...OAWWWWWWAO...","...OAAAAAAAAO...","...OAAAAAAAAO...","....OOOOOOOO....","................"},
{   // Puff of smoke
"................","......DD........","....DDSSD..DD...","...DSSSSSDDSSD..","..DSSWWSSSSSSD..","..DSSWWWSSSWSSD.","...DSSWSSSWWSSD.","..DDSSSSSWWSSD..",
".DSSSSDSSSSSSD..",".DSWSSSDSSSSD...","..DSSSSSSSDD....","...DDSSSSD......",".....DDDD.......","................","................","................"}};

static u32 paint(char c) {
    switch (c) {
    case 'W': return 0xF4F6FF; case 'S': return 0xAEB6C4; case 'D': return 0x5E6675; case 'K': return 0x14100E;
    case 'R': return 0xE02A18; case 'Y': return 0xFFD23A; case 'G': return 0x1F6B4E; case 'T': return 0x46C79A;
    case 'B': return 0x7FC4E8; case 'O': return 0x9A4B12; case 'A': return 0xE58A24; }
    return 0;
}
static u32 shade(u32 color, int part) {                         // part out of 256
    if (part > 256) part = 256;
    return ((color >> 16 & 255) * part >> 8) << 16 | ((color >> 8 & 255) * part >> 8) << 8 | ((color & 255) * part >> 8);
}
static void box(int x, int y, int w, int h, u32 color) {
    for (int j = y < 0 ? 0 : y; j < y + h && j < HEIGHT; j++) for (int i = x < 0 ? 0 : x; i < x + w && i < WIDTH; i++) screen[j * WIDTH + i] = color;
}
static int grain(int x, int y) { u32 v = (u32)x * 374761393u + (u32)y * 668265263u; v = (v ^ v >> 13) * 1274126177u; return (v ^ v >> 16) & 255; }

static u32 wall_pixel(int stuff, int u, int v) {                // 16 x 16
    int g = grain(u + stuff * 40, v);
    if (stuff == 1) {                                           // copper: plates with rivets
        if (!(v & 7) || !u) return 0x4A2410;
        if ((u == 2 || u == 13) && (v & 7) == 2) return 0xFFC890;
        return shade(0xC8743A, 200 + g / 5);
    }
    if (stuff == 2) {                                           // burnt spot: char and smouldering cracks
        if ((u * 3 + v * 5 + (g >> 6)) % 23 < 2) return v & 1 ? 0xFF7A1E : 0xC23A0C;
        return shade(0x3A2C28, 120 + g / 2);
    }
    if (stuff == 3) {                                           // connector: the exit
        if (v < 2 || v > 13) return 0x20242C;
        return u & 2 ? 0xF2C84B : 0x2C3340;
    }
    if (v == 4 && u < 11 || u == 10 && v > 3 && v < 12 || v == 11 && u > 9) return 0xC9A24A;        // trace
    if ((u == 3 && v == 8) || (u == 13 && v == 6) || (u == 5 && v == 14)) return 0xE8E2C8;          // contact
    return shade(0x1E7A46, 175 + g / 4);
}

// --- 5x7 letters ---
static const u8 letters[26][7] = {      // A..Z
{14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},{30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},{14,17,16,23,17,17,15},
{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},{7,2,2,2,2,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},{17,27,21,21,17,17,17},{17,25,21,19,17,17,17},
{14,17,17,17,17,17,14},{30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},{15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
{17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},{17,17,10,4,4,4,4},{31,1,2,4,8,16,31}};
static const u8 digits[10][7] = {{14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},{31,2,4,2,1,17,14},{2,6,10,18,31,2,2},{31,16,30,1,1,17,14},{6,8,16,30,17,17,14},{31,1,2,4,8,8,8},{14,17,17,14,17,17,14},{14,17,17,15,1,2,12}};
static const u8 lower[26][7] = {        // a..z, 5x7 (for the winning-screen tribute)
{0,0,14,1,15,17,15},{16,16,30,17,17,17,30},{0,0,14,17,16,17,14},{1,1,15,17,17,17,15},{0,0,14,17,31,16,14},{6,9,8,28,8,8,8},{0,15,17,17,15,1,14},{16,16,30,17,17,17,17},
{4,0,12,4,4,4,14},{2,0,6,2,2,18,12},{16,16,18,20,24,20,18},{12,4,4,4,4,4,14},{0,0,26,21,21,21,21},{0,0,30,17,17,17,17},{0,0,14,17,17,17,14},{0,30,17,17,30,16,16},
{0,15,17,17,15,1,1},{0,0,22,25,16,16,16},{0,0,15,16,14,1,30},{8,8,28,8,8,9,6},{0,0,17,17,17,19,13},{0,0,17,17,17,10,4},{0,0,17,17,21,21,10},{0,0,17,10,4,10,17},
{0,17,17,17,15,1,14},{0,0,31,2,4,8,31}};

static const u8 *glyph(const char **text) {
    static const u8 empty[7] = {0}, dash[7] = {0,0,0,14,0,0,0}, colon[7] = {0,4,0,0,0,4,0}, comma[7] = {0,0,0,0,0,4,8}, dot[7] = {0,0,0,0,0,0,4};
    static const u8 gt[7] = {8,4,2,1,2,4,8}, slash[7] = {1,2,2,4,8,8,16}, quest[7] = {14,17,1,2,4,0,4}, tilde[7] = {0,0,9,22,0,0,0};
    char a = *(*text)++;
    return a >= '0' && a <= '9' ? digits[a - '0'] : a >= 'A' && a <= 'Z' ? letters[a - 'A'] : a >= 'a' && a <= 'z' ? lower[a - 'a']
         : a == '-' ? dash : a == ':' ? colon : a == ',' ? comma : a == '.' ? dot : a == '>' ? gt : a == '/' ? slash : a == '?' ? quest : a == '~' ? tilde : empty;
}
static int width_of(const char *text) { int n = 0; while (*text) { glyph(&text); n++; } return n * 6 - 1; }
static void say(int x, int y, int size, u32 color, const char *text) {
    if (x < 0) x = (WIDTH - width_of(text) * size) / 2;
    for (; *text; x += 6 * size) {
        const u8 *g = glyph(&text);
        for (int j = 0; j < 7; j++) for (int i = 0; i < 5; i++) if (g[j] >> (4 - i) & 1) box(x + i * size, y + j * size, size, size, color);
    }
}
static void number(int x, int y, int size, u32 color, unsigned value) {
    char text[12]; int i = 11; text[11] = 0;            // room for up to 10 digits (the Core i3 does tens of millions of Dhrystones)
    do { text[--i] = '0' + value % 10; value /= 10; } while (value);
    say(x, y, size, color, text + i);
}

static void logo(int top, int tick) {                           // letters burn out from the bottom up, the edge smoulders
    const char *text = "PROGAR"; int size = 11, x = (WIDTH - (6 * 6 - 1) * size) / 2;
    for (; *text; x += 6 * size) {
        const u8 *g = glyph(&text);
        for (int j = 0; j < 7 * size; j++) for (int i = 0; i < 5 * size; i++) {
            if (!(g[j / size] >> (4 - i / size) & 1)) continue;
            int px = x + i, burn = 52 + (grain(px / 3, 7) >> 4) + (grain(px / 9, tick >> 3) >> 6) - j;      // distance to the edge of the fire
            u32 color = burn > 14 ? shade(0x2FA765, 170 + grain(px, j) / 4) : burn > 6 ? 0xC9A24A : burn > 2 ? 0xFFD23A : burn > -3 ? 0xFF6A14 : shade(0x3A2C28, 110 + grain(px, j) / 2);
            if (burn < -3 && grain(px / 2, j / 2) < 40) continue;                                           // holes in the char
            screen[(top + j) * WIDTH + px] = color;
        }
    }
}

static void gun(const Frame *f) {                               // soldering hot-air gun, bottom centre
    int sway = f->mode == PLAY ? f->bob >> 2 & 15 : 0, x = 222 + (sway > 7 ? 15 - sway : sway), y = 196 + (sway & 7) / 2;
    if (f->flags & FIRE) {
        for (int j = 0; j < 34; j++) {
            int w = 3 + j / 3 + (grain(j, f->seq) >> 6);
            box(x + 18 - w / 2, y - j, w, 1, shade(j < 12 ? 0xFFF0B0 : j < 22 ? 0xFFA030 : 0xD04010, 256 - j * 4));
        }
    }
    u32 tip = f->heat > 150 ? 0xFF5A1A : f->heat > 80 ? 0xB86A50 : 0x9AA2B0;
    box(x + 12, y, 12, 6, tip); box(x + 10, y + 6, 16, 20, 0xAEB6C4); box(x + 10, y + 6, 4, 20, 0xDDE3EE); box(x + 10, y + 14, 16, 2, 0x5E6675);
    box(x + 4, y + 26, 28, 48, 0x2456A8); box(x + 4, y + 26, 5, 48, 0x4C86E0); box(x + 13, y + 34, 10, 6, f->flags & HOT ? 0xFF2A10 : 0x30E070);
}

static void view(const Frame *f) {
    for (int y = 0; y < HEIGHT; y++) {
        int away = y < HEIGHT / 2 ? HEIGHT / 2 - y : y - HEIGHT / 2;
        u32 color = shade(y < HEIGHT / 2 ? 0x26303C : 0x2C4A36, 40 + away * 3 / 2);
        for (int x = 0; x < WIDTH; x++) screen[y * WIDTH + x] = color;
    }
    for (int c = 0; c < COLUMNS; c++) {
        int h = f->column[c] & 511, side = f->column[c] >> 9 & 1, stuff = f->column[c] >> 10 & 3, u = f->column[c] >> 12;
        if (!h) continue;
        int top = HEIGHT / 2 - h / 2, light = 70 + h * 2;
        if (light > 256) light = 256;
        if (side) light = light * 3 / 4;
        for (int y = top < 0 ? 0 : top; y < top + h && y < HEIGHT; y++) {
            u32 color = shade(wall_pixel(stuff, u, (y - top) * 16 / h), light);
            for (int i = 0; i < 4; i++) screen[y * WIDTH + c * 4 + i] = color;
        }
    }
    for (int n = 0; n < f->count && n < SPRITES; n++) {
        u32 s = f->sprite[n];
        int x = (int)(s & 2047) - 512, wall = s >> 11 & 511, kind = s >> 20 & 15, anim = s >> 24 & 3, hit = s >> 26 & 1;
        if (kind < DRIP || kind > PUFF || !wall) continue;
        int size = kind == FUSE || kind == FLUX ? wall / 2 : wall * 3 / 4, foot = HEIGHT / 2 + wall / 2, light = 90 + wall * 2;
        if (kind == SPARK) { foot -= wall / 6 + (anim & 1) * wall / 24; light = 256; }
        if (kind == DRIP) foot += (anim & 1) * wall / 40;
        if (!size) continue;
        for (int i = 0; i < size; i++) {
            int px = x - size / 2 + i, u = i * 16 / size;
            if (px < 0 || px >= WIDTH || (f->column[px / 4] & 511) > wall) continue;        // behind a wall
            if (anim & 2 && kind <= OXIDE) u = 15 - u;
            for (int j = 0; j < size; j++) {
                int y = foot - size + j;
                char c = art[kind][j * 16 / size][u];
                if (y < 0 || y >= HEIGHT || c == '.') continue;
                screen[y * WIDTH + px] = hit ? 0xFFF0C0 : shade(paint(c), light);
            }
        }
    }
    gun(f);
    if (f->flags & HURT) for (int i = 0; i < WIDTH * HEIGHT; i++) if ((i ^ i / WIDTH) & 1) screen[i] = 0xB01808;
}

static void panel(const Frame *f) {
    box(0, 246, WIDTH, 24, 0x10161C); box(0, 246, WIDTH, 1, 0xC9A24A);
    say(8, 254, 1, 0x9AA2B0, "BOARD"); box(42, 253, 102, 9, 0x2C3340); box(43, 254, f->hp, 7, f->hp > 35 ? 0x30C060 : 0xE02A18);
    say(166, 254, 1, 0x9AA2B0, "HEAT"); box(196, 253, 102, 9, 0x2C3340); box(197, 254, f->heat > 200 ? 100 : f->heat / 2, 7, f->flags & HOT ? 0xFF2A10 : 0xE58A24);
    say(362, 254, 1, 0x9AA2B0, "FUSES");
    for (int i = 0; i < 3; i++) box(398 + i * 14, 253, 11, 9, i < f->fuses ? 0xFFD23A : 0x2C3340);
    number(450, 254, 1, 0xF4F6FF, f->time);
}

static void visitor(int tick, int talks) {                      // Server-tan in the bottom right corner
    int left = WIDTH - TAN - 4, top = 245 - TAN, blink = tick % 70 < 3;
    for (int y = 0; y < TAN; y++) for (int x = 0; x < TAN; x++) {
        char c = tan_art[blink][y][x];
        if (c != '.') screen[(top + y) * WIDTH + left + x] = tan_paint[c - 'a'];
    }
    if (!talks) return;
    box(left - 158, top + 4, 154, 36, 0x2B2140); box(left - 157, top + 5, 152, 34, 0xFFE3EF); box(left - 5, top + 22, 5, 3, 0xFFE3EF);
    say(left - 152, top + 9, 1, 0x2B2140, "SERVER-TAN GOT LOST AND");
    say(left - 152, top + 19, 1, 0x2B2140, "WANDERED IN FROM THE");
    say(left - 152, top + 29, 1, 0x2B2140, "REPO NEXT DOOR");
}

static void render(const Frame *f, int tick) {
    if (f->mode == PLAY) {
        view(f); panel(f);
        if (f->flags & NEED) say(-1, 60, 2, 0xFFD23A, "YOU NEED 3 FUSES");
        else if (f->flags & HOT) say(-1, 60, 2, 0xFF5A1A, "OVERHEAT");
        if (f->flags & GOD) say(8, 18, 1, 0xFFD23A, "NO DAMAGE");
        if (f->flags & KFA) say(8, 28, 1, 0xFFD23A, "ALL FUSES - COLD GUN");
        if (f->flags & CLIP) say(8, 38, 1, 0xFFD23A, "NO WALLS");
        visitor(tick, f->time % 60 < 7);
        return;
    }
    if (f->mode == WIRE || f->mode == SHORTED) {
        box(0, 0, WIDTH, HEIGHT, 0x0A0E12); box(14, 6, 452, 244, 0xC9A24A); box(15, 7, 450, 242, 0x12402A);
        for (int y = 0; y < DOWN; y++) for (int x = 0; x < ACROSS; x++) {
            int n = y * ACROSS + x, what = f->column[n >> 2] >> (n & 3) * 4 & 15, px = 15 + x * 15, py = 8 + y * 15;
            if (!what) box(px + 7, py + 7, 1, 1, 0x2C6A48);
            if (what == 1) { box(px + 1, py + 1, 13, 13, 0xC23A0C); box(px + 3, py + 3, 9, 4, 0xFF8A50); }
            if (what == 2) { box(px, py, 15, 15, 0xF2C84B); box(px + 3, py + 4, 3, 7, 0x20242C); box(px + 9, py + 4, 3, 7, 0x20242C); }
            if (what == 3) { box(px + 3, py + 4, 9, 9, 0xAEB6C4); box(px + 5, py + 2, 5, 3, 0xDDE3EE); box(px + 5, py + 5, 3, 3, 0xF4F6FF); }
        }
        say(15, 256, 1, 0x9AA2B0, "WIRE"); say(380, 256, 1, 0x9AA2B0, "SOLDER:"); number(426, 256, 1, 0xF4F6FF, f->time);
        if (f->mode == SHORTED) { box(70, 92, 340, 98, 0x0A0E12); say(-1, 104, 3, 0xE02A18, "SHORT CIRCUIT"); if (tick >> 4 & 1) say(-1, 142, 2, 0xFFD23A, "ENTER - AGAIN"); say(-1, 176, 1, 0x9AA2B0, "TAB - BACK TO MENU"); }
        return;
    }
    if (f->mode == COOL) {
        box(0, 0, WIDTH, HEIGHT, 0x0A0E12); say(-1, 100, 3, 0xFF5A1A, "CPU IS TOO HOT"); say(-1, 140, 2, 0xF4F6FF, "PAUSED - COOLING DOWN");
        return;
    }
    if (f->mode == TITLE) {
        view(f);
        for (int i = 0; i < WIDTH * HEIGHT; i++) screen[i] = shade(screen[i], 70);
        logo(36, tick);
        say(-1, 128, 1, 0xC9A24A, "MICRO CLAUDE OS - CHOOSE AN APP");
        say(-1, 150, 1, 0xF4F6FF, "ENTER - PROGAR    TAB - WIRE    C - SHELL");
        say(-1, 164, 1, 0xF4F6FF, "D - BENCH (DHRYSTONE)    M - MORSE");
        say(-1, 186, 1, 0x9AA2B0, "ARROWS MOVE   SPACE HOT AIR   ESC QUIT");
        if (tick >> 4 & 1) say(-1, 208, 2, 0xFFD23A, "ENTER - PROGAR");
        say(-1, 240, 1, 0x5E6675, "IT ALL RUNS IN THE KEYBOARD CONTROLLER");
        visitor(tick, tick % 200 > 60);
        return;
    }
    if (f->mode == DEAD || f->mode == WIN) {
        view(f);
        for (int i = 0; i < WIDTH * HEIGHT; i++) screen[i] = shade(screen[i], 60);
        say(-1, 80, 4, f->mode == WIN ? 0x30E070 : 0xE02A18, f->mode == WIN ? "BOARD REVIVED" : "BOARD BURNT");
        say(-1, 130, 2, 0xF4F6FF, "SECONDS:"); number(300, 130, 2, 0xF4F6FF, f->time);
        if (tick >> 4 & 1) say(-1, 180, 2, 0xFFD23A, "ENTER - AGAIN");
        return;
    }
    box(0, 0, WIDTH, HEIGHT, 0x0A0E12);
    logo(70, tick);
    say(-1, 180, 2, 0xF4F6FF, "HOLD P AND G FOR A SECOND");
}
