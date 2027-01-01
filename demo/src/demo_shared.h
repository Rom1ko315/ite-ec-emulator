// Shared layout between the controller (demo.c) and the i3 program (demo_uefi.c).
// Include AFTER frame.h (needs u8/u16/u32 and the mode enum). The game State stays where PROGAR put it
// (0x80D2C, ~136 bytes). The Dhrystone/morse panel sits in the free tail of the state region, at a fixed
// address, so its window offsets do not depend on the game struct layout.
#pragma once

#define STATE_AT   0x80D2Cu          // the game State (and Control "PRGR" magic) begin here
#define PANEL_AT   0x80DB4u          // Dhrystone + morse panel: free tail, above sizeof(State)
#define DEMO_BUILD 7                 // Control.build of the merged demo (plain PROGAR uses 5)

// The i3 reads the controller through the window 0x381/0x382/0x383. Page 0xCD covers 0x80D00..0x80DFF.
#define STATE_PAGE 0xCD
#define W_MAGIC 0x2C                 // STATE_AT & 0xFF
#define W_BUILD 0x31                 // &Control.build : offset 5
#define W_MODE  0x42                 // &State.mode : offsetof(State,mode)=0x16, +0x2C
#define W_PANEL 0xB4                 // PANEL_AT & 0xFF

#define SHELL_AT   0x80DD0u          // command-line buffer: free tail, above the panel, 4-aligned
#define W_SHELL 0xD0                  // SHELL_AT & 0xFF

// Dhrystone test phase (Panel.test): 0 waiting, 1 short runs, 2 long runs, 3 plain additions, 4 finished.
enum { DH_IDLE, DH_SHORT, DH_LONG, DH_ADDS, DH_DONE };

// Shell output flag (Shell.flag): what the i3 should print under the prompt.
enum { SH_NONE, SH_MEM, SH_INFO, SH_HELP, SH_BAD = 255 };
typedef struct {
    volatile u32 down;               // which mapped keys were down last tick (edge detection); first, so it is 4-aligned
    volatile u8 len, flag;           // characters typed; last command's output kind
    volatile u8 buf[22];             // the typed line (not zero-terminated; len says how much)
} Shell;

typedef struct {
    volatile u8 begun, done;         // portion counters: differ while a portion runs; the stopwatch watches them
    volatile u8 test, wrong;         // phase; first wrong Dhrystone answer, 255 = not checked yet
    volatile u32 total;              // Dhrystone main-loop runs so far
    volatile u32 passes;             // how often the firmware called tick()
    volatile u16 left, held;         // portions left in this phase; P+G hold counter at the menu (unused here)
    volatile u32 sum;                // running sum of the plain-additions benchmark
    volatile u8 mi, mhalf, mon;      // morse: index in the pattern, half (on/off span), current level
    volatile u16 mtimer;             // ticks left in the current morse span
} Panel;
