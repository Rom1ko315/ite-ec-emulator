// first file of the benchmark: main and Proc_1 .. Proc_5
#include "dhry.h"
#ifndef WORLD_AT
World world; Arr_2_Dim big;
#endif
FAR void copy_string(char *to, const char *from) { while ((*to++ = *from++)) {} }
FAR int compare_strings(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return *(const u8 *)a - *(const u8 *)b; }

FAR void Proc_3(Rec_Pointer *Ptr_Ref_Par) {
    if (W.Ptr_Glob) *Ptr_Ref_Par = W.Ptr_Glob->Ptr_Comp;
    Proc_7(10, W.Int_Glob, &W.Ptr_Glob->variant.var_1.Int_Comp);
}
FAR void Proc_1(Rec_Pointer Ptr_Val_Par) {
    Rec_Pointer Next_Record = Ptr_Val_Par->Ptr_Comp;
    __builtin_memcpy_inline(Ptr_Val_Par->Ptr_Comp, W.Ptr_Glob, sizeof(Rec_Type));
    Ptr_Val_Par->variant.var_1.Int_Comp = 5;
    Next_Record->variant.var_1.Int_Comp = Ptr_Val_Par->variant.var_1.Int_Comp;
    Next_Record->Ptr_Comp = Ptr_Val_Par->Ptr_Comp;
    Proc_3(&Next_Record->Ptr_Comp);
    if (Next_Record->Discr == Ident_1) {
        Next_Record->variant.var_1.Int_Comp = 6;
        Proc_6(Ptr_Val_Par->variant.var_1.Enum_Comp, &Next_Record->variant.var_1.Enum_Comp);
        Next_Record->Ptr_Comp = W.Ptr_Glob->Ptr_Comp;
        Proc_7(Next_Record->variant.var_1.Int_Comp, 10, &Next_Record->variant.var_1.Int_Comp);
    } else __builtin_memcpy_inline(Ptr_Val_Par, Ptr_Val_Par->Ptr_Comp, sizeof(Rec_Type));
}
FAR void Proc_2(One_Fifty *Int_Par_Ref) {
    One_Fifty Int_Loc = *Int_Par_Ref + 10; Enumeration Enum_Loc = Ident_2;
    do if (W.Ch_1_Glob == 'A') { Int_Loc -= 1; *Int_Par_Ref = Int_Loc - W.Int_Glob; Enum_Loc = Ident_1; } while (Enum_Loc != Ident_1);
}
FAR void Proc_4(void) { Boolean Bool_Loc = W.Ch_1_Glob == 'A'; W.Bool_Glob = Bool_Loc | W.Bool_Glob; W.Ch_2_Glob = 'B'; }
FAR void Proc_5(void) { W.Ch_1_Glob = 'A'; W.Bool_Glob = 0; }

FAR void dhry_setup(void) {
    W.Next_Ptr_Glob = &W.rec[0]; W.Ptr_Glob = &W.rec[1];
    W.Ptr_Glob->Ptr_Comp = W.Next_Ptr_Glob; W.Ptr_Glob->Discr = Ident_1;
    W.Ptr_Glob->variant.var_1.Enum_Comp = Ident_3; W.Ptr_Glob->variant.var_1.Int_Comp = 40;
    copy_string(W.Ptr_Glob->variant.var_1.Str_Comp, "DHRYSTONE PROGRAM, SOME STRING");
    copy_string(W.Str_1_Loc, "DHRYSTONE PROGRAM, 1'ST STRING");
    BIG[8][7] = 10;
}
// Number_Of_Runs times the loop of main. The strings of main live in memory anyway; here in the reserved one, not on the small stack
FAR void dhry_runs(int Number_Of_Runs) {
    One_Fifty Int_1_Loc, Int_2_Loc = 0, Int_3_Loc; char Ch_Index; Enumeration Enum_Loc;
    for (int Run_Index = 1; Run_Index <= Number_Of_Runs; ++Run_Index) {
        Proc_5(); Proc_4();
        Int_1_Loc = 2; Int_2_Loc = 3;
        copy_string(W.Str_2_Loc, "DHRYSTONE PROGRAM, 2'ND STRING");
        Enum_Loc = Ident_2;
        W.Bool_Glob = !Func_2(W.Str_1_Loc, W.Str_2_Loc);
        while (Int_1_Loc < Int_2_Loc) {
            Int_3_Loc = 5 * Int_1_Loc - Int_2_Loc;
            Proc_7(Int_1_Loc, Int_2_Loc, &Int_3_Loc);
            Int_1_Loc += 1;
        }
        Proc_8(W.Arr_1_Glob, BIG, Int_1_Loc, Int_3_Loc);
        Proc_1(W.Ptr_Glob);
        for (Ch_Index = 'A'; Ch_Index <= W.Ch_2_Glob; ++Ch_Index)
            if (Enum_Loc == Func_1(Ch_Index, 'C')) {
                Proc_6(Ident_1, &Enum_Loc);
                copy_string(W.Str_2_Loc, "DHRYSTONE PROGRAM, 3'RD STRING");
                Int_2_Loc = Run_Index; W.Int_Glob = Run_Index;
            }
        Int_2_Loc = Int_2_Loc * Int_1_Loc;
        Int_1_Loc = Int_2_Loc / Int_3_Loc;
        Int_2_Loc = 7 * (Int_2_Loc - Int_3_Loc) - Int_1_Loc;
        Proc_2(&Int_1_Loc);
        W.Int_1_Loc = Int_1_Loc; W.Int_2_Loc = Int_2_Loc; W.Int_3_Loc = Int_3_Loc; W.Enum_Loc = Enum_Loc;
    }
}
// The values the benchmark prescribes. Returns 0 or the number of the first wrong one. BIG[8][7] is the total of runs + 10
FAR int dhry_wrong(u32 total) {
    if (W.Int_Glob != 5) return 1;
    if (W.Bool_Glob != 1) return 2;
    if (W.Ch_1_Glob != 'A' || W.Ch_2_Glob != 'B') return 3;
    if (W.Arr_1_Glob[8] != 7) return 4;
    if (BIG[8][7] != (int)(total + 10)) return 5;
    if (W.Ptr_Glob->Discr != 0 || W.Ptr_Glob->variant.var_1.Enum_Comp != 2 || W.Ptr_Glob->variant.var_1.Int_Comp != 17) return 6;
    if (W.Next_Ptr_Glob->Discr != 0 || W.Next_Ptr_Glob->variant.var_1.Enum_Comp != 1 || W.Next_Ptr_Glob->variant.var_1.Int_Comp != 18) return 7;
    if (compare_strings(W.Next_Ptr_Glob->variant.var_1.Str_Comp, "DHRYSTONE PROGRAM, SOME STRING")) return 8;
    if (W.Int_1_Loc != 5 || W.Int_2_Loc != 13 || W.Int_3_Loc != 7 || W.Enum_Loc != 1) return 9;
    if (compare_strings(W.Str_2_Loc, "DHRYSTONE PROGRAM, 2'ND STRING")) return 10;
    return 0;
}
