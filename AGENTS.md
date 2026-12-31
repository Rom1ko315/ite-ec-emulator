# Instructions for an AI agent working on this repository

Read this before changing anything. The user may write in Russian: answer in their language.

## What this is

An emulator of an ITE embedded controller (Andes NDS32 core) in plain Python 3.10+, no packages. It runs the firmware of
one laptop, ASUS X409JA, in all five EC versions published by ASUS (30A, 30B, 30C, 30E, 30F), and six images of its siblings X415EA and X515EA. `docs/HOW_IT_WORKS.md` explains the design and lists everything that is made up.

| File | Job |
|---|---|
| `ec_emulator/nds32.py` | one instruction in, readable text and Python source lines out |
| `ec_emulator/cpu.py` | memory map, basic-block compiler, events, interrupts |
| `ec_emulator/board.py` | interrupt controller, timers, pins, keyboard scanner, port to the PC |
| `ec_emulator/smbus.py` | four bus channels, slave devices, transfer log |
| `ec_emulator/laptop.py` | **invented** chipset, rails, battery, charger |
| `ec_emulator/versions.py` | the known versions: fingerprints, addresses, download links; the search for addresses in unknown images |
| `ec_emulator/x409ja.py` | facts about this laptop that do not depend on the version |
| `ec_emulator/measured.py` | what was recorded on a real X415EA, and the runs that must repeat it |
| `ec_emulator/scenarios.py` | the experiments, return data |
| `ec_emulator/cli.py` | prints them; `check` compares with the published results |
| `ec_emulator/firmware.py` | download, extraction, known fingerprints |
| `ec_emulator/keyboard_swap.py` | builds the image with the X515 key table |

`progar/` is a separate thing: two games that run inside the real controller, the scripts that add them to a dump, and the UEFI program that shows them.
The game does not run on the main processor, never write that it does. It is our own game, not Doom. `progar/README.md` says what was proven on hardware and what only here.

## Check your work

```
python -m unittest                                       # without firmware 21 tests are skipped
python -m ec_emulator fetch                              # only if the user agrees to a 5 MB download from ASUS
python -m ec_emulator check                              # must end with 7 of 7
python -m ec_emulator versions --fetch                   # 27 MB from ASUS, ask first; must end with 45 of 45
python -m ec_emulator measured                           # needs an X415EA or X515EA image, see docs/MEASUREMENT.md; 12 of 12
python independent-implementations/compare.py --all      # must say "all three agree" three times
```

If a published number changes, find out why before touching the expected value. Two bugs were found exactly that way,
see section 4 of `docs/EXPERIMENT.md`.

## Rules

1. **Never commit firmware**: no images, dumps, BIOS files, long disassembly listings, no tables of bytes copied from them. It belongs to
   ASUS and ITE. `firmware/` and `*.bin` are ignored; do not weaken `.gitignore`. Offsets, sizes and SHA-256 are fine.
2. **No private data**: serial numbers, paths of your user's computer, names. No part numbers or drawings from confidential schematics.
3. **Never pass a guess off as a result.** Mark every claim: obtained by running, read in the code, or a guess. "Confirmed on hardware" is
   only what was measured on a real laptop. Today that is five keys
   of the X409JA and, for the X415EA with the firmware X515EAU.204, the words listed in `docs/MEASUREMENT.md`. Keep "predicted before" and
   "repeated afterwards" apart: `measured.py` has a field for it.
4. **Never edit the recorded words in `measured.py`** to make a run agree, and **do not correct the tables in `docs/PREDICTION.md` after a measurement.** Write the result into its last section.
5. An unknown instruction or register must stop the run or be reported. Never skip it to get further.
6. Nothing here writes to a chip, and it should stay so. `progar/make_bios.py` builds files only. Do not make it accept unknown firmware, one read instead of two, or an existing output file. If the user wants to flash something, show them the warnings in `docs/REPAIR_STORY.md`.
7. No packages. No code copied from binutils, Linux or ChromiumOS: their licenses differ. Use them as reference.
8. **Never run an image with the addresses of another one.** Take them from `Laptop.addresses` or `versions.recognise()`. An unknown address
   raises `FirmwareError`; do not replace that with a default. This mistake was made once and gave believable wrong words, see `docs/VERSIONS.md`.
9. The code in `independent-implementations/` is evidence. Do not correct it; write what you find into the README there.
10. README is one file, English first, Russian below, with explicit anchors. Change both languages together.

## Moving to another laptop

1. `python -m ec_emulator extract DUMP --out firmware/new.bin`. It looks for the text `ITE8…-EC-V` at offset 0x90 of the image.
   Nothing found: the firmware may be inside the controller itself, or the controller is not ITE.
2. Check the core: `python -m ec_emulator disasm 0 40 --firmware firmware/new.bin`. Reasonable jumps mean NDS32. Older ITE chips use an 8051 core; this
   emulator cannot run them.
3. `boot`. The message `STOPPED` shows the first unknown thing. An endless loop before the main loop usually means a register that never answers:
   disassemble around the reported address and see which register and bit it waits for. `trace ADDRESS` executes one instruction at a time
   and shows what each one changes.
4. Find the addresses. `versions.py` searches for them by itself and names what it did not find. For the rest, disassemble and look.
   Then add a `Build` (X409JA) or a `Sibling` (another board) with the fingerprint of the image and the addresses. Other pins or another keyboard: make a copy of `x409ja.py`. Good landmarks:
   - the main loop ends with a `standby` instruction;
   - the key table is 128 bytes, with `BF` in the places without keys. In four related builds it is followed by the eight bytes described by
     `AFTER_TABLE` in `keyboard_swap.py`;
   - the pin functions read a table of port, mask and flags;
   - the bus tables hold addresses from `0xF01C00` up.
5. `check` refuses an unknown image. After you have added a `Build` it compares with the X409JA, so differences for another board are normal.
   Compare with that board, not with these numbers.
6. Look for a check against real hardware early. Wrong letters from a foreign keyboard, the order of voltages after the button, the first words on the
   bus: one real observation is worth more than three emulators that agree.

## Ideas

- Find out why a real X415EA writes 00E4 into cell 02 of the battery after every power-on and the emulator does not (`NOT_REPEATED` in `measured.py`).
- Measure the bus of a real X409JA and fill in `docs/PREDICTION.md`.
- Model the sensors on the second bus, sleep, the fan.
