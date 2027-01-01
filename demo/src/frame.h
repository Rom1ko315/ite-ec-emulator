// Frame description: shared by the game in the EC and the screen program. Change it here - rebuild both.
// Demo build of PROGAR: two extra modes, DHRY and MORSE, appended so the old values keep their numbers.
#pragma once
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef short s16; typedef signed char s8;
enum { COLUMNS = 120, SPRITES = 11, UNIT = 4 };         // the 480x270 picture is scaled by a whole factor: a column is 4 pixels, a unit of height is 1 pixel
enum { OFF, TITLE, PLAY, DEAD, WIN, WIRE, SHORTED, COOL, DHRY, MORSE, SHELL };  // mode; DHRY - Dhrystone, MORSE - blink LED, SHELL - command line
enum { ACROSS = 30, DOWN = 16 };                        // WIRE field: 4 bits per cell in column; 1 wire, 2 plug, 3 solder
enum { DRIP = 1, SPARK, OXIDE, FUSE, FLUX, PUFF };      // kind: Drip, Spark, Oxide, fuse, flux, puff of smoke
enum { FIRE = 1, HURT = 2, HOT = 4, NEED = 8, GOD = 16, KFA = 32, CLIP = 64 };      // flags: hot-air gun blowing, got hit, overheat, not enough fuses, three cheat codes
typedef struct {
    u8 seq, mode, hp, heat, fuses, foes, flags, count;
    u16 time; u8 bob, rays;                             // seconds; hand sway; rays per pass
    u16 column[COLUMNS];                                // height 9 bits | side 1 | material 2 | texture position 4
    u32 sprite[SPRITES];                                // x+512: 11 bits | height 9 | kind 4 | animation frame 2 | hit 1
} Frame;
typedef struct { u8 magic[4], front, build, seq, beat; } Control;     // front: which of the two frames is ready; seq: its number; beat: +1 every 16 passes
_Static_assert(sizeof(Frame) == 296, "frame");
#define FRAMES_AT  0x809B0u             // 592 bytes: up to 0x80C00, stock firmware structures follow
#define STATE_AT   0x80D2Cu             // 212 bytes: up to 0x80E00
#define CONTROL_AT STATE_AT
