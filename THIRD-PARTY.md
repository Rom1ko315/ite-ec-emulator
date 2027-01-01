# Third-party material

The MIT license covers only what is in this repository: the emulators, the tests and the documents.
The repository contains no third-party source code and no firmware.

## Firmware: not included

The embedded controller firmware belongs to ASUS and ITE Tech. It is not in this repository, not in its
history and not in the release ZIP. `python -m ec_emulator fetch` downloads it to your computer from the
ASUS website (`--version` and `versions --fetch` take the other BIOS releases from the same place), and `extract` cuts it out of a file
you already have. The MIT license gives you no rights to it.

What the repository does contain about the firmware: sizes, offsets, SHA-256 fingerprints, and short fingerprints of code landmarks
by which `versions.py` finds addresses. The firmware cannot be restored from them.

This project is not affiliated with ASUS, ITE Tech, Andes Technology, Texas Instruments, Google, OpenAI or Anthropic.
Product names are used only to say what was studied.

## What was read as reference

Nothing below was copied into the repository. Facts were taken from it: instruction encodings, register numbers, bit meanings.

| Source | License of the source | Used for |
|---|---|---|
| GNU binutils: `include/opcode/nds32.h`, `opcodes/nds32-asm.c`, `opcodes/nds32-dis.c` | GPL-3.0-or-later | NDS32 instruction encodings |
| Linux 5.17: `arch/nds32/` | GPL-2.0 | byte order of instructions, loads and stores |
| ChromiumOS EC: `chip/it83xx/registers.h` and neighbours | BSD-3-Clause | register map of a *related* chip, a starting point only |
| Texas Instruments SLUSC27C, BQ24780S data sheet | TI, public document | meaning of the charger registers |

The projects listed under "Related work" in the README were only read. Nothing from them is used here.

## PROGAR

The game, its level and its pictures were made for this project. No code or data of id Software or of any other game is used.
`progar/src/server_tan.h` shows Server-tan from [zhelezo-os](https://github.com/Rom1ko315/zhelezo-os). She (her name, her look, her drawings) is a character of [Rom1ko315](https://github.com/Rom1ko315), the owner of this project, created with the help of AI (Claude); she is not covered by the MIT license and has her own, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Building from the sources needs Zig (the `ziglang` package), which is not included. The ready files contain only our own code.

## Dhrystone

The **Dhrystone 2.1** benchmark was written by **Reinhold P. Weicker** and is freely usable (public domain). `demo/src/dhry.h`, `dhry_1.c` and `dhry_2.c` are our own implementation that follows its published rules — two files kept apart, no inlining, `strcpy`/`strcmp` as ordinary functions — adapted so the same text compiles for the controller (NDS32), the Core i3 (x86-64 UEFI) and a PC. One deliberate change is documented in the header: the 50×50 array is trimmed because 10 KB do not fit in the chip, and the instruction count per loop is unchanged. The numbers and method are in [docs/DHRYSTONE.md](docs/DHRYSTONE.md).

---

# 🇷🇺 Сторонние материалы

Лицензия MIT действует только на то, что лежит в репозитории: эмуляторы, тесты, документы.
Чужого исходного кода и прошивки здесь нет.

**Прошивка** мультиконтроллера принадлежит ASUS и ITE Tech. Её нет ни в репозитории, ни в его истории, ни в архиве релиза.
Команда `fetch` скачивает её на ваш компьютер с сайта ASUS (другие выпуски BIOS берут оттуда же `--version` и `versions --fetch`), `extract` вырезает из вашего файла. Прав на неё лицензия MIT не даёт.

Что о прошивке в репозитории есть: размеры, смещения, отпечатки SHA-256 и короткие отпечатки примет кода, по которым `versions.py` находит адреса. Восстановить по ним прошивку нельзя.

Проект не связан с ASUS, ITE Tech, Andes Technology, Texas Instruments, Google, OpenAI и Anthropic.
Названия упомянуты только затем, чтобы сказать, что именно изучалось.

Источники из таблицы выше служили справочником. Из них взяты факты: кодировка команд, номера регистров, смысл битов. Текст оттуда не копировался.

Проекты из раздела «Похожие проекты» в README только читали. Здесь из них ничего не взято.

**PROGAR.** Игра, уровень и картинки сделаны для этого проекта. Кода и данных id Software или других игр в ней нет.
В `progar/src/server_tan.h` — Сервер-тян из [zhelezo-os](https://github.com/Rom1ko315/zhelezo-os). Она (имя, внешность, рисунки) — персонаж [Rom1ko315](https://github.com/Rom1ko315), владельца этого проекта, создана с помощью ИИ (Claude); лицензия MIT на неё не распространяется, у неё своя, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ru).
Для сборки из исходников нужен Zig (пакет `ziglang`), здесь его нет. В готовых файлах только наш код.

**Dhrystone.** Бенчмарк **Dhrystone 2.1** написал **Reinhold P. Weicker**, он свободно используется (public domain). `demo/src/dhry.h`, `dhry_1.c` и `dhry_2.c` — наша собственная реализация по его опубликованным правилам: два файла врозь, без инлайна, `strcpy`/`strcmp` как обычные функции, приспособленная так, чтобы один и тот же текст собирался для мультиконтроллера (NDS32), Core i3 (x86-64 UEFI) и ПК. Одно намеренное изменение описано в заголовке: массив 50×50 урезан, потому что 10 КБ в микросхему не влезают, а число команд на оборот не меняется. Числа и метод — в [docs/DHRYSTONE.md](docs/DHRYSTONE.md).
