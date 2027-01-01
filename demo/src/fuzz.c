// Millions of passes with random keys and cheat codes; build with -fsanitize=undefined: out-of-bounds access and overflows crash.
// Demo build: exercises the two extra modes (Dhrystone, morse) too.
#include "demo.c"
#include <stdio.h>
#include <stdlib.h>
static u32 r = 1;
static u32 any(u32 n) { r ^= r << 13; r ^= r >> 17; r ^= r << 5; return r % n; }
static void press_at(int kso, int ksi) { keys[kso] |= 1 << ksi; }
#define press(place) press_at(place)         // K_... from demo.c, so both keyboards are tested
static void clear(void) { for (int i = 0; i < 18; i++) keys[i] = 0; }
static long passes, modes[11], clips;
static void go(int n) {
    for (; n--; passes++) {
        tick();
        if (S.mode > SHELL || S.column > COLUMNS || S.control.front > 1) { printf("BAD: mode %d column %d frame %d\n", S.mode, S.column, S.control.front); exit(1); }
        modes[S.mode]++;
        if (S.mode == PLAY) {
            if (S.x < 256 || S.y < 256 || S.x >= 23 * 256 || S.y >= 23 * 256) { printf("BAD: player off the map %d %d\n", S.x, S.y); exit(1); }
            if (S.code & CLIP) clips++;
            else if (blocked(S.x, S.y, 49)) { printf("BAD: player inside a wall %d %d\n", S.x, S.y); exit(1); }
            for (int i = 0; i < FOES; i++) if (S.foe[i].kind && wall(S.foe[i].x, S.foe[i].y)) { printf("BAD: enemy %d inside a wall\n", i); exit(1); }
            if (S.hp > 100 || S.fuses > 3 || S.heat > 201) { printf("BAD: health %d fuses %d heat %d\n", S.hp, S.fuses, S.heat); exit(1); }
            Frame *f = FRAME(S.control.front);
            if (f->count > SPRITES) { printf("BAD: %d sprites\n", f->count); exit(1); }
            if (f->mode == PLAY) for (int i = 0; i < f->count; i++) { int k = f->sprite[i] >> 20 & 15, p = f->sprite[i] & 2047; if (k < DRIP || k > PUFF || p > 1500) { printf("BAD: sprite %d %d\n", k, p); exit(1); } }
        }
        if (S.mode == WIRE && (S.x < 0 || S.x >= ACROSS || S.y < 0 || S.y >= DOWN || S.hot > 250)) { printf("BAD: wire %d %d\n", S.x, S.y); exit(1); }
    }
}
static void word(const u8 *w, int n) { for (int i = 0; i < n; i++) { clear(); press_at(alphabet[w[i]][0], alphabet[w[i]][1]); go(12); clear(); go(8); } }
int main(int argc, char **argv) {
    static const u8 use[14][2] = {{K_W},{K_S},{K_A},{K_D},{K_Q},{K_E},{K_SPACE},{K_ENTER},{K_UP},{K_DOWN},{K_LEFT},{K_RIGHT},{K_TAB},{K_LEFT2}};
    static const u8 god[5] = {0,1,1,2,1}, kfa[5] = {0,1,3,4,5}, clip[6] = {0,1,6,7,0,8};
    r = atoi(argv[1]) * 7919 + 1; long total = atol(argv[2]);
    for (int i = 0; i < 592; i++) ram_frames[i] = any(256);         // after power-on the RAM may hold anything
    for (int i = 0; i < 212; i++) ram_state[i] = any(256);
    for (unsigned i = 0; i < sizeof ram_panel; i++) ((u8 *)&ram_panel)[i] = any(256);
    extern u8 *shell(void);
    for (unsigned i = 0; i < 28; i++) shell()[i] = any(256);
    while (passes < total) {
        clear();
        if (S.mode == OFF) {
            press(K_P); press(K_G); go(230); clear(); go(20);
            int pick = any(5);
            if (pick == 0) press(K_ENTER); else if (pick == 1) press(K_TAB); else if (pick == 2) press(K_DHRY); else if (pick == 3) press(K_MORSE); else press(K_SHELL);
            go(12); continue;
        }
        if (S.mode == SHELL) {                          // type random keys into the shell (letters overlap use[] and the cheat alphabet)
            if (!any(40)) { press(K_ESC); go(5); continue; }   // sometimes leave the shell so the game keeps getting passes
            if (!any(20)) press(K_ENTER);
            else if (any(2)) { int k = any(14); press_at(use[k][0], use[k][1]); }
            else { int k = any(9); press_at(alphabet[k][0], alphabet[k][1]); }
            go(5 + any(30)); continue;
        }
        if (S.mode == DHRY || S.mode == MORSE) {
            if (!any(40)) press(K_ENTER);               // sometimes go back to the menu
            go(5 + any(60)); continue;
        }
        warm = any(60) ? 50 : 85 + any(40);
        if (!any(90)) { word(any(2) ? god : clip, any(2) ? 5 : 6); continue; }
        if (!any(200)) { word(kfa, 5); continue; }
        if (!any(400)) { press(K_ESC); go(5); continue; }
        for (int i = any(4); i >= 0; i--) { int k = any(14); press_at(use[k][0], use[k][1]); }
        go(5 + any(120));
    }
    printf("seed %s: %ld passes clean; play %ld, win %ld, death %ld, wire %ld, short %ld, pause %ld, dhry %ld, morse %ld, shell %ld, through walls %ld\n",
           argv[1], passes, modes[PLAY], modes[WIN], modes[DEAD], modes[WIRE], modes[SHORTED], modes[COOL], modes[DHRY], modes[MORSE], modes[SHELL], clips);
    return 0;
}
