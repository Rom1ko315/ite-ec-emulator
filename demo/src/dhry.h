// Dhrystone 2.1 (Reinhold P. Weicker), the measured loop. The same text is compiled for the controller, for the Core i3 and for a PC.
// Rules of the benchmark kept: nothing is inlined, strcpy and strcmp are ordinary functions, the work of the loop is unchanged.
// One change for the controller: of the 50 x 50 array only four cells are ever touched, and 10 KB do not fit there.
// WIDE is its row length; the cells then fall into free memory, and the number of instructions is the same (checked).
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
#ifndef WIDE
#define WIDE 50
#endif
#define FAR __attribute__((noinline))
typedef enum { Ident_1, Ident_2, Ident_3, Ident_4, Ident_5 } Enumeration;
typedef int One_Thirty, One_Fifty, Boolean; typedef char Capital_Letter; typedef char Str_30[31];
typedef int Arr_1_Dim[50]; typedef int Arr_2_Dim[50][WIDE];
typedef struct record {
    struct record *Ptr_Comp; Enumeration Discr;
    union { struct { Enumeration Enum_Comp; int Int_Comp; char Str_Comp[31]; } var_1;
            struct { Enumeration E_Comp_2; char Str_2_Comp[31]; } var_2; struct { char Ch_1_Comp, Ch_2_Comp; } var_3; } variant;
} Rec_Type, *Rec_Pointer;
typedef struct {
    Rec_Pointer Ptr_Glob, Next_Ptr_Glob; int Int_Glob; Boolean Bool_Glob; char Ch_1_Glob, Ch_2_Glob;
    Rec_Type rec[2]; Str_30 Str_1_Loc, Str_2_Loc; Arr_1_Dim Arr_1_Glob;
    int Int_1_Loc, Int_2_Loc, Int_3_Loc; Enumeration Enum_Loc;           // the last values of main, for the check at the end
} World;
#ifdef WORLD_AT                 // the controller: everything has its place in the reserved memory
#define W (*(World *)WORLD_AT)
#define BIG ((int (*)[WIDE])BIG_AT)
#else
extern World world; extern Arr_2_Dim big;
#define W world
#define BIG big
#endif
FAR void Proc_6(Enumeration, Enumeration *); FAR void Proc_7(One_Fifty, One_Fifty, One_Fifty *);
FAR void Proc_8(Arr_1_Dim, Arr_2_Dim, int, int); FAR Enumeration Func_1(Capital_Letter, Capital_Letter);
FAR Boolean Func_2(Str_30, Str_30); FAR Boolean Func_3(Enumeration); FAR int compare_strings(const char *a, const char *b);
FAR void dhry_setup(void); FAR void dhry_runs(int); FAR int dhry_wrong(u32);
