<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Dhrystone: how fast is a laptop's keyboard controller?

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← back to the demo](../demo/README.md) · [← repository](../README.md)

In the [PROGAR](../progar/README.md) video the owner calls the ITE controller "about a 486". That was an impression, so we measured it — with the classic **Dhrystone 2.1** benchmark, the same one people used on 386s and 486s — on the real chip and on the same laptop's Core i3. We also ran the Core i3 so the two could be compared with one yardstick.

**The short answer: the controller is not a 486. By Dhrystone it lands near a 386.** And the Core i3 beside it is about four thousand times faster.

<a id="numbers-en"></a>

## Measured on hardware

Two separate measurements were made, on 31 December 2026 and 1 January 2027. DMIPS here is Dhrystone loops per second divided by 1757 (the VAX 11/780 = 1 DMIPS convention).

| Processor | Dhrystone loops/s | DMIPS | When, and how |
|---|---|---|---|
| **Core i3-1115G4**, one core | 31 346 226 | **≈17 840** | 1 Jan 2027, inside the demo; ~3942 MHz; answers correct |
| **ITE IT5125E-128** | 7 434 | **≈4.2** | 1 Jan 2027, inside the demo; the controller counts, the i3 times; ~5.0 M instructions/s; answers correct |
| Core i3-1115G4, one core | 31 409 961 | ≈17 877 | 31 Dec 2026, a standalone test; best of three runs |
| ITE IT5125E-128 | 5 827 | ≈3.3 | 31 Dec 2026, standalone inside the EC; ~3.9 M instructions/s |

The two controller figures (4.2 and 3.3 DMIPS) come from different measuring conditions — how the loop is cut into portions, where the array sits in RAM, the length of the test. They are the same class. The numbers above the line, from the demo, are the ones the repeat-kit reproduces, so we lead with them: **the i3 is about 4 200 times the controller** (the demo shows the exact ratio on screen; ~4 200 in prose).

<a id="place-en"></a>

## Where that puts it: 386, not 486

| Processor | DMIPS | Source |
|---|---|---|
| Core i3-1115G4, one core | ≈17 840 | measured here |
| 486DX-50 | ≈23–24 | Netlib table, Dhrystone 2.1 |
| **486DX-40** | **≈20** | *interpolated* from its neighbours by clock; not in the table itself |
| 386DX-40, with optimisation | ≈10–13.7 | Netlib; Roy Longbottom |
| **ITE IT5125E-128** | **≈4.2** | **measured here** |
| 386DX-40, without optimisation | ≈4.5 | Roy Longbottom |

So a 486DX-40 is several times faster than the ITE, and an unoptimised 386DX-40 is right beside it. Calling the controller "386-class" is fair; "486" overstates it. Our own code went through a RISC-V → NDS32 translator (about 674 instructions per loop in the demo), which a native NDS32 compiler would beat, so the figure for the controller is, if anything, a little pessimistic — the real core sits somewhere between "386 without optimisation" and "386 with it", and does not reach a 486.

<a id="method-en"></a>

## How it was measured

- **Dhrystone 2.1, by the rules.** Two source files kept apart, `strcpy`/`strcmp` as ordinary functions, nothing inlined, the work of the loop unchanged. The answers the benchmark prescribes are correct on a PC, in the controller emulator and on the real chip.
- **One change for the controller.** Of the 50×50 array only four cells are ever touched, and 10 KB do not fit in the chip, so the array is trimmed; the instruction count per loop is the same (checked in the emulator).
- **The controller counts, the Core i3 times.** The controller runs the loops and keeps the count; the i3 reads it through the same port window the BIOS uses for the battery (`0x381/0x382/0x383`). The work is cut into portions of 8 and 40 loops, and the difference cancels the overhead of starting and stopping the stopwatch. The stopwatch was verified at fixed clocks: in a standalone test it returned the right rate to within 0.1 %, and in the demo the on-screen timing agreed with the emulator to within a few percent.
- **Why the controller cannot be timed from a flash-only stick.** The port window reaches the controller's *data* memory, but it appears to fetch instructions from a separate memory — an inference from the firmware's behaviour, not proven, as there is no public data sheet for the chip. So measuring the core needs our own code running inside it. From a stick without flashing, only the i3 can be timed — the program says so itself.

<a id="caveats-en"></a>

## What we do and do not know

- **DMIPS is a real measurement**, taken on the real chip. The **clock of the controller's core is still unknown to us** — the emulator counts instructions, not cycles, so it cannot give the clock.
- The emulator predicted about 2 million instructions per second from the bus; in the short, tight test loop the real chip managed about 3.9–5.0 million (a cache and a short loop help).
- Only the X415EA with firmware `X415EA.307` and a 14-inch keyboard was measured. Other firmware and the 15-inch keyboard were tried in the emulator only.

**Sources:** [Netlib Dhrystone table](https://netlib.org/performance/html/dhrystone.data.col0.html) · [Roy Longbottom's Dhrystone results](http://www.roylongbottom.org.uk/dhrystone%20results.htm).

<a id="owner-en"></a>

## In the owner's words

> In the video I said the controller was about a 486. On hardware it is closer to a 386.

---

<a id="ru"></a>

# Dhrystone: насколько быстр контроллер клавиатуры ноутбука?

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← назад к демо](../demo/README.md#ru) · [← репозиторий](../README.md#ru)

В видео про [PROGAR](../progar/README.md#ru) владелец называет мультиконтроллер ITE «примерно 486-м». Это было впечатление, и мы его проверили — классическим бенчмарком **Dhrystone 2.1**, тем самым, которым мерили 386-е и 486-е, — на настоящей микросхеме и на Core i3 этого же ноутбука. Core i3 прогнали тоже, чтобы сравнить одной меркой.

**Коротко: мультиконтроллер — не 486. По Dhrystone он рядом с 386-м.** А Core i3 рядом с ним примерно в четыре тысячи раз быстрее.

<a id="numbers-ru"></a>

## Замерено на железе

Замеров два, 31 декабря 2026 и 1 января 2027. DMIPS здесь — обороты Dhrystone в секунду, делённые на 1757 (соглашение VAX 11/780 = 1 DMIPS).

| Процессор | Оборотов Dhrystone/с | DMIPS | Когда и как |
|---|---|---|---|
| **Core i3-1115G4**, одно ядро | 31 346 226 | **≈17 840** | 1 янв 2027, в демо; ~3942 МГц; ответы верны |
| **ITE IT5125E-128** | 7 434 | **≈4,2** | 1 янв 2027, в демо; считает мультиконтроллер, время держит i3; ~5,0 млн команд/с; ответы верны |
| Core i3-1115G4, одно ядро | 31 409 961 | ≈17 877 | 31 дек 2026, отдельный тест; лучший из трёх прогонов |
| ITE IT5125E-128 | 5 827 | ≈3,3 | 31 дек 2026, standalone внутри EC; ~3,9 млн команд/с |

Две цифры мультиконтроллера (4,2 и 3,3 DMIPS) — из разных условий замера: как цикл нарезан на порции, где в ОЗУ лежит массив, какова длина теста. Это один класс. Числа над чертой, из демо, повторит повтор-кит, поэтому ведём по ним: **i3 примерно в 4 200 раз быстрее мультиконтроллера** (точное отношение демо показывает на экране; в тексте ~4 200).

<a id="place-ru"></a>

## Куда это ставит его: 386, а не 486

| Процессор | DMIPS | Источник |
|---|---|---|
| Core i3-1115G4, одно ядро | ≈17 840 | замер здесь |
| 486DX-50 | ≈23–24 | таблица Netlib, Dhrystone 2.1 |
| **486DX-40** | **≈20** | *пересчёт* по частоте от соседей; в самой таблице его нет |
| 386DX-40, с оптимизацией | ≈10–13,7 | Netlib; Рой Лонгботтом |
| **ITE IT5125E-128** | **≈4,2** | **замер здесь** |
| 386DX-40, без оптимизации | ≈4,5 | Рой Лонгботтом |

То есть 486DX-40 в несколько раз быстрее ITE, а 386DX-40 без оптимизации — рядом с ним. Назвать мультиконтроллер «уровня 386» честно; «486» — преувеличение. Наш код шёл через переводчик RISC-V → NDS32 (около 674 команд на оборот в демо), родной компилятор NDS32 дал бы лучше, так что цифра для мультиконтроллера скорее чуть пессимистичная — настоящее ядро где-то между «386 без оптимизации» и «386 с ней» и до 486-го не дотягивает.

<a id="method-ru"></a>

## Как мерили

- **Dhrystone 2.1, по правилам.** Два исходных файла врозь, `strcpy`/`strcmp` — обычные функции, ничего не заинлайнено, работа цикла не изменена. Ответы, которые предписывает бенчмарк, верны на ПК, в эмуляторе мультиконтроллера и на настоящей микросхеме.
- **Одно изменение для мультиконтроллера.** Из массива 50×50 трогаются только четыре ячейки, а 10 КБ в микросхему не влезают, поэтому массив урезан; число команд на оборот то же (проверено в эмуляторе).
- **Считает мультиконтроллер, время держит Core i3.** Мультиконтроллер гоняет обороты и ведёт счёт; i3 читает его через то же окно портов, которым BIOS читает батарею (`0x381/0x382/0x383`). Работа нарезана на порции по 8 и 40 оборотов, и по разнице уходит накладной расход на пуск и останов секундомера. Секундомер проверен на заданных частотах: в отдельном тесте он вернул верную скорость с ошибкой до 0,1 %, а в демо показания на экране сошлись с эмулятором с точностью до нескольких процентов.
- **Почему мультиконтроллер нельзя измерить с одной флешки.** Окно портов достаёт до *данных* мультиконтроллера, а команды он, судя по всему, берёт из отдельной памяти — это вывод из поведения прошивки, а не доказанный факт, открытого даташита на микросхему нет. Поэтому измерить ядро можно только своим кодом внутри неё. С флешки без прошивки меряется только i3 — программа сама это говорит.

<a id="caveats-ru"></a>

## Что мы знаем, а что нет

- **DMIPS — настоящий замер**, снятый на настоящей микросхеме. **Частота ядра мультиконтроллера нам до сих пор неизвестна** — эмулятор считает команды, а не такты, и частоту дать не может.
- Эмулятор предсказывал около 2 млн команд в секунду по шине; в коротком плотном цикле теста настоящая микросхема выдала около 3,9–5,0 млн (кеш и короткий цикл помогают).
- Меряли только X415EA с прошивкой `X415EA.307` и 14-дюймовой клавиатурой. Другие прошивки и 15-дюймовую клавиатуру пробовали только в эмуляторе.

**Источники:** [таблица Dhrystone на Netlib](https://netlib.org/performance/html/dhrystone.data.col0.html) · [результаты Dhrystone у Роя Лонгботтома](http://www.roylongbottom.org.uk/dhrystone%20results.htm).

<a id="owner-ru"></a>

## Словами владельца

> На видео я сказал, что мультиконтроллер примерно 486-й. На железе он ближе к 386-му.
