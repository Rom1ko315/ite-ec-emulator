<a id="en"></a>

# Five versions of the firmware

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md#versions-en)

The owner of this project came up with this test: *"we can test it on different firmware for this Asus from the official site, because if it works, it should fit there."* Here is what was done, what broke, and what ASUS changed in the controller's firmware over two years.

**On this page:** [the releases](#releases-en) · [before the corrections](#before-en) · [after them](#after-en) · [addresses](#addresses-en) · [how the program finds them](#search-en) · [what ASUS changed](#changes-en) · [the silent keys](#quiet-en) · [the cores, instruction by instruction](#cores-en) · [limits](#limits-en)

<a id="releases-en"></a>

## 1. The releases

Eight BIOS releases for the X409JA were found on the ASUS website on 30 December 2026. They contain five different versions of the EC firmware.

| BIOS | Date on the site | EC version | ZIP, bytes | SHA-256 of the ZIP |
|---|---|---|---|---|
| 203 | 10 January 2020 | 30A | 5,234,994 | `db2441ac8eea3e60e15b782881a1231a63a2f84c394f8af0608b5166200d1be6` ¹ |
| 300 | 20 March 2020 | 30A | 5,244,481 | `aac4543621cb69ec4ab4999c163d58dc28712398fcf401447356b2939dbfa9d6` |
| 301 | 24 April 2020 | 30B | 5,292,237 | `4f464776f0a5bfbf4f2fa14af244cbefd8d064f5a392ea322482155a20004f74` |
| 303 | 27 July 2020 | 30B | 5,293,397 | `2ea72138fad9e09ab7d89a0f6f1a78ea5b8c6ee56f940f3abe94e080b7d5dbd1` |
| 305 | 8 January 2021 | 30C | 5,299,416 | `36a00c1d76cf5cf1c7eb88ad06db9e2095fdcd839fee44951e98001e859ec68a` |
| 306 | 4 May 2021 | 30C | 5,354,157 | `b92e271181e6615173c2ff628780807c881c32b7a89d1d3c4ce7c8eb4a910e9c` |
| 308 | 13 July 2021 | 30E | 5,354,448 | `f3427ad4ae526f8fa3246500797d399241b7fa54ce1b51a4d6de1f1f9356e96d` |
| 310 | 11 November 2021 | 30F | 5,379,503 | `c469e519ad68e4c2c45faa689a5edc9add4f3f228690c25dfc0247aa2ead8ec3` |

¹ The site gives no checksum for 203. This one is ours, from the file we downloaded.

In every ZIP the unpacked file is 16,779,264 bytes long, and the EC image is `0x20000` bytes from offset `0x800`.

| EC version | SHA-256 of the image | Bytes that differ from 30A |
|---|---|---|
| 30A | `70c4522b67ca5341685df5362e6f179e7becef31167617668014892e94d9c024` | — |
| 30B | `654822fb74cebbee9cca0d796ab58aab12b115845f0ec05713ed9f83d77255c3` | 149 |
| 30C | `7240dd490a1c400469bed4b62e370c7bb3610111880f9de4e27493a59831bcbc` | 46,770 |
| 30E | `87a024e005318c4158fe7b0e4a58c471ed47d3ccd14a74ecc80f9985a1c56ffd` | 46,767 |
| 30F | `ab55f5fcd7f7881521f5b01b4dec41b9a931802f4fa62de6a405a4eee61884d7` | 51,472 |

The large numbers are misleading. A few instructions were inserted, everything after them moved by 8 to 48 bytes, and the addresses inside other instructions were recalculated. Real changes between 30A and 30C take up about a hundred lines out of 23,400. In 30F whole parts of the program were put in a different order; no change in its work was found.

<a id="before-en"></a>

## 2. Before the corrections

All three emulators were given the five images without changing a single line. O is Opus, F is Fable, A is Astra.

| Check | 30A | 30B | 30C | 30E | 30F |
|---|---|---|---|---|---|
| Main loop at `0x3036` reached | O F A | O F A | O F A | O F A | F A; O's scenario stopped earlier |
| Unknown instructions, accesses outside the memory map | 0 | 0 | 0 | 0 | 0 |
| Keys | O F A | O F A | O F; **A stops** | O F; **A stops** | O F; **A stops** |
| Words to the charger | O F A | O F A | F right, **O wrong**, A none | the same as 30C | F right, **O stops**, A none |
| Power button | O F A | O F A | O F A | O F A | O A; **F stops** |
| Signal I2 or I3 missing | O F | O F | O F | O F | F; **O stops** |

**Every failure was in a scenario, not in an emulator.** A scenario is the script that presses keys and answers for the laptop around the chip. Fixed addresses were written into it.

- **Opus, 30C and 30E: the dangerous kind.** The made-up "power rating" voltage was put at the old address and missed. The firmware read zero and sent `3F=0E00` and `3B=DE10` instead of `3F=0800` and `3B=CE10`. Nothing stopped. It looked as if ASUS had changed the charger settings.
- **Astra, 30C and later.** A check inside the scenario waited for the key table to be read by the instruction at `0x8D30`; that instruction is now at `0x8D44`. The codes themselves were right.
- **Opus and Fable, 30F.** The same kind of old addresses, but these runs stopped with an error. That is a much better way to fail.

The wrong voltage left one more trace. With it, Opus needed 247,325 instructions to the main loop of 30C. With the right address the number is 247,343.

<a id="after-en"></a>

## 3. After the corrections

New addresses were found by a script that compared the code of the versions. The cores and the models of the chip were not touched. All three got the same surroundings.

| Check | 30A | 30B | 30C | 30E | 30F |
|---|---|---|---|---|---|
| Keys that send a code when pressed / at all | 93 / 95 | 93 / 95 | 93 / 95 | 93 / 95 | 93 / 95 |
| All 128 places are the same in O, F, A and in 30A | yes | yes | yes | yes | yes |
| Words to the charger, 12 events | O=F=A | as 30A | as 30A | as 30A | as 30A |
| Order of the pins after the button | O=F=A | **changed** | as 30B | as 30B | as 30B |
| I2 missing | waits, `56` | waits, `56` | waits, `56` | waits, `56` | waits, `56` |
| I3 missing | waits, `57` | waits, `57` | waits, `57` | waits, `57` | waits, `57` |

Two small differences between the emulators do not depend on the version. When the battery drops to 25 %, Astra sends the same words in another order, because it asks at another moment. A second short pulse on B5 is not seen in Opus, because it holds the button for a shorter time.

**What you can repeat from this repository:** the main emulator on all five versions, with `python -m ec_emulator versions --fetch`. The other two are kept here almost as they were submitted, with the addresses of 30A inside. Their part of this table was obtained in a working folder with the addresses from the next section.

<a id="addresses-en"></a>

## 4. Addresses

| What | 30A, 30B | 30C | 30E | 30F | Used in |
|---|---|---|---|---|---|
| main loop | `3036` | `3036` | `3036` | `3036` | everywhere |
| key table | `16B58` | `16B60` | `16B88` | `167DC` | main emulator |
| table of analogue channels | `13720` | `13728` | `13750` | `13750` | main emulator |
| table of analogue inputs | `15FBC` | `15FC4` | `15FEC` | `15C40` | main emulator |
| "wait for a pin" | `12A62` | `12A6A` | `12A92` | `10C9C` | main emulator, Fable |
| table of pins | `160E8` | `160F0` | `16118` | `15D6C` | Fable, `board.py` |
| instruction that reads the key table | `8D30` | `8D44` | `8D44` | `8D44` | Astra, `rig.py` |
| variable that points to the key table | `81060` | `81060` | `81060` | `81064` | Fable, Astra |

<a id="search-en"></a>

## 5. How the program finds them now

1. **By fingerprint.** The SHA-256 of the image is compared with the five known ones (and with 30A carrying the X515 key table). The addresses then come from a table that was checked by running.
2. **By the code itself.** For any other image the program looks for seven landmarks: short stretches of code that are the same in all five versions once the numbers are blanked out. Each must occur exactly once. The address is then read from the instruction itself. The repository holds only a fingerprint of each landmark, no bytes of the firmware.
3. **Or not at all.** What was not found stays unknown. Every command that needs it stops with a message. `check` compares only the known versions: for the others there is nothing to compare with.

On the five known versions the search finds the same addresses as the table; this is one of the tests in `tests/`. On firmware from another laptop it was never tried.

<a id="changes-en"></a>

## 6. What ASUS changed

Everything here was seen in the emulators or read in the code. **None of it was checked on a board.** What the pins do is a guess.

**30B, BIOS 301.** Another order after the power button: J6 goes low not right after E1 but after both "power is good" signals, and J0 rises about 0.1 s earlier.

**30C, BIOS 305.** The LED on pin A2 blinks after the laptop is switched on, one second out of five, until the computer reports that it is ready (command `93 00`). The code for it existed earlier too but never ran because of a mistake. *A guess that may help at the bench:* with 30C or newer such blinking would mean "the controller has switched on all supplies, but the BIOS has not got as far as reporting".

**30E, BIOS 308.** A gentler reaction to an overloaded battery, when running without the adapter:

| Current from the battery | 30A–30C | 30E, 30F |
|---|---|---|
| above the limit | E7 goes low after about 5 s | G0 goes high after about 4 s, E7 low after about 7 s |
| above the limit by more than 1 A | E7 goes low after about 4 s | G0 goes high after about 3 s, E7 low after about 6 s |

E7 looks like a request to the processor to slow down, G0 like a milder step before it. G0 is used only if J1 is low. The seconds come from the model's timer. The controller also stopped asking the device at address `0x3A` of the second bus, and three bytes of one temperature profile changed. The site promises "improved charging" for this BIOS; the charging part of the EC did not change.

**30F, BIOS 310.** Works the same as 30E.

**In all versions the name of the battery's maker sets its limits:** the seventh character the discharge current, the eighth, a digit, the temperature. With the digit 0 the limit is zero, and on battery power the firmware holds E7 low all the time. That could be one reason why a laptop with a non-original battery is slow without the adapter. This too is a guess.

<a id="quiet-en"></a>

## 7. The silent keys

In the first reports two keys sent nothing when pressed, only when released: "." and "Num ." of the X515 keyboard. The reason was found during this test, and all three emulators agree on it.

- The firmware does not care about the letters. It watches two *places* of the grid: KSO8/KSI0 and KSO0/KSI5. On the factory keyboard these are F9 and the left arrow. On the X515 keyboard "." and "Num ." happen to be there.
- At power-on the firmware sets a mark in its memory (bit 7 at `0x800F3`). While it is set, a press of these two keys is held back.
- The computer sends the EC the command `93` with the data `00`. The mark is cleared, and both keys work.

```
python -m ec_emulator quiet-keys
```

```
                               KSO,KSI   key              pressed      released
before the PC reports           8,0      F9               -            C3
before the PC reports           0,5      Left             -            E0 CB
                               "battery full" LED (A2) during 11 s: no change
after the PC has sent 93 00     8,0      F9               43           C3
after the PC has sent 93 00     0,5      Left             E0 4B        E0 CB
                               "battery full" LED (A2) during 11 s: no change
```

With the X515 key table the same two lines show "." with the code `34` and "Num ." with `53`. With BIOS 305 or newer the LED line shows the blinking from section 6 before the command and "no change" after it.

Who sends the command on a real laptop, the BIOS or Windows, is not known. Before it arrives, for example in the BIOS setup, the two keys may be silent. Nobody has tried.

<a id="cores-en"></a>

## 8. The cores, instruction by instruction

All 23,383 instructions of the code of each version were executed one at a time on all three cores, with the same random registers, nine tries each.

- **Opus and Fable** agree on every one.
- **Astra has a real mistake.** The division instructions `divr` and `divsr` give a quotient and a remainder. When both go into the same register, the quotient must stay; Astra's core leaves the remainder. There are 16 such places in 30A. None of them was reached in the runs on BIOS 300, 305 and 308, and with the mistake corrected those runs give the same result byte for byte. So the published results stand. The code is left as it was submitted; see [the note](../independent-implementations/README.md).

Two cores that agree may still share a mistake. A comparison with a reference NDS32 emulator was not made.

<a id="limits-en"></a>

## 9. What this proves and what it does not

- **It proves** that the emulator carries over between versions of one program for one board.
- **It does not prove** anything about other laptops or other controllers.
- Only about a quarter of the code is executed in these runs.
- Nothing in this document was compared with a live board. The five confirmed keys belong to the 30A firmware.
- Sleep, the fan, heating and a reset by holding the button were not tried.

---

<a id="ru"></a>

# 🇷🇺 Пять версий прошивки

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#versions-ru)

Этот тест придумал владелец проекта: «можно потестить на разных прошивках для этого асуса с офсайта, так как если он работает — он должен туда подходить». Здесь записано, что сделали, что сломалось и что ASUS поменяла в прошивке мультиконтроллера за два года.

**На этой странице:** [выпуски](#releases-ru) · [до правок](#before-ru) · [после правок](#after-ru) · [адреса](#addresses-ru) · [как программа их находит](#search-ru) · [что поменяла ASUS](#changes-ru) · [молчащие клавиши](#quiet-ru) · [ядра, команда за командой](#cores-ru) · [пределы](#limits-ru)

<a id="releases-ru"></a>

## 1. Выпуски

30 декабря 2026 года на сайте ASUS нашлось восемь выпусков BIOS для X409JA. В них пять разных версий прошивки EC.

| BIOS | Дата на сайте | Версия EC | ZIP, байт | SHA-256 архива |
|---|---|---|---|---|
| 203 | 10 января 2020 | 30A | 5 234 994 | `db2441ac8eea3e60e15b782881a1231a63a2f84c394f8af0608b5166200d1be6` ¹ |
| 300 | 20 марта 2020 | 30A | 5 244 481 | `aac4543621cb69ec4ab4999c163d58dc28712398fcf401447356b2939dbfa9d6` |
| 301 | 24 апреля 2020 | 30B | 5 292 237 | `4f464776f0a5bfbf4f2fa14af244cbefd8d064f5a392ea322482155a20004f74` |
| 303 | 27 июля 2020 | 30B | 5 293 397 | `2ea72138fad9e09ab7d89a0f6f1a78ea5b8c6ee56f940f3abe94e080b7d5dbd1` |
| 305 | 8 января 2021 | 30C | 5 299 416 | `36a00c1d76cf5cf1c7eb88ad06db9e2095fdcd839fee44951e98001e859ec68a` |
| 306 | 4 мая 2021 | 30C | 5 354 157 | `b92e271181e6615173c2ff628780807c881c32b7a89d1d3c4ce7c8eb4a910e9c` |
| 308 | 13 июля 2021 | 30E | 5 354 448 | `f3427ad4ae526f8fa3246500797d399241b7fa54ce1b51a4d6de1f1f9356e96d` |
| 310 | 11 ноября 2021 | 30F | 5 379 503 | `c469e519ad68e4c2c45faa689a5edc9add4f3f228690c25dfc0247aa2ead8ec3` |

¹ Для 203 сайт контрольной суммы не даёт. Эта сумма наша, со скачанного файла.

В каждом архиве распакованный файл занимает 16 779 264 байта, а образ EC — это `0x20000` байт со смещения `0x800`.

| Версия EC | SHA-256 образа | Сколько байт отличается от 30A |
|---|---|---|
| 30A | `70c4522b67ca5341685df5362e6f179e7becef31167617668014892e94d9c024` | — |
| 30B | `654822fb74cebbee9cca0d796ab58aab12b115845f0ec05713ed9f83d77255c3` | 149 |
| 30C | `7240dd490a1c400469bed4b62e370c7bb3610111880f9de4e27493a59831bcbc` | 46 770 |
| 30E | `87a024e005318c4158fe7b0e4a58c471ed47d3ccd14a74ecc80f9985a1c56ffd` | 46 767 |
| 30F | `ab55f5fcd7f7881521f5b01b4dec41b9a931802f4fa62de6a405a4eee61884d7` | 51 472 |

Большие числа обманчивы. Вставили несколько команд, всё после них съехало на 8–48 байт, и адреса внутри других команд пересчитались. По-настоящему между 30A и 30C изменено около сотни строк из 23 400. В 30F целые куски программы переставлены местами; изменений в работе не нашли.

<a id="before-ru"></a>

## 2. До правок

Всем трём эмуляторам дали пять образов, не меняя ни строчки. O — Opus, F — Fable, A — Astra.

| Проверка | 30A | 30B | 30C | 30E | 30F |
|---|---|---|---|---|---|
| Дошёл до главного цикла `0x3036` | O F A | O F A | O F A | O F A | F A; сценарий O встал раньше |
| Неизвестных команд, обращений мимо карты памяти | 0 | 0 | 0 | 0 | 0 |
| Клавиши | O F A | O F A | O F; **A встал** | O F; **A встал** | O F; **A встал** |
| Слова в зарядник | O F A | O F A | F верно, **O неверно**, A нет | как 30C | F верно, **O встал**, A нет |
| Кнопка включения | O F A | O F A | O F A | O F A | O A; **F встал** |
| Нет сигнала I2 или I3 | O F | O F | O F | O F | F; **O встал** |

**Все сбои были в сценариях, а не в эмуляторах.** Сценарий — это программа, которая нажимает клавиши и отвечает за ноутбук вокруг микросхемы. В неё были вписаны постоянные адреса.

- **Opus, 30C и 30E: самый опасный вид.** Придуманное напряжение «мощность блока» подставлялось по старому адресу и попадало мимо. Прошивка читала ноль и слала `3F=0E00` и `3B=DE10` вместо `3F=0800` и `3B=CE10`. Ничего не остановилось. Выглядело так, будто ASUS поменяла настройки зарядника.
- **Astra, 30C и новее.** Проверка внутри сценария ждала, что таблицу клавиш прочитает команда по адресу `0x8D30`, а она теперь на `0x8D44`. Сами коды были верные.
- **Opus и Fable, 30F.** Такие же старые адреса, но эти прогоны остановились с ошибкой. Сломаться так гораздо лучше.

Неверное напряжение оставило ещё один след. С ним Opus шёл до главного цикла 30C 247 325 команд. С правильным адресом выходит 247 343.

<a id="after-ru"></a>

## 3. После правок

Новые адреса нашёл скрипт, который сопоставил код версий. Ядра и модели микросхемы не трогали. Всем трём дали одинаковое окружение.

| Проверка | 30A | 30B | 30C | 30E | 30F |
|---|---|---|---|---|---|
| Клавиш с кодом при нажатии / с любым кодом | 93 / 95 | 93 / 95 | 93 / 95 | 93 / 95 | 93 / 95 |
| Все 128 мест одинаковы у O, F, A и в 30A | да | да | да | да | да |
| Слова в зарядник, 12 событий | O=F=A | как 30A | как 30A | как 30A | как 30A |
| Порядок ножек после кнопки | O=F=A | **изменён** | как 30B | как 30B | как 30B |
| Нет I2 | ждёт, `56` | ждёт, `56` | ждёт, `56` | ждёт, `56` | ждёт, `56` |
| Нет I3 | ждёт, `57` | ждёт, `57` | ждёт, `57` | ждёт, `57` | ждёт, `57` |

Два мелких расхождения между эмуляторами от версии не зависят. Когда заряд падает до 25 %, Astra шлёт те же слова в другом порядке: она опрашивает в другой момент. Второй короткий импульс на B5 у Opus не виден: кнопку он держит меньше.

**Что можно повторить из этого репозитория:** основной эмулятор на всех пяти версиях, командой `python -m ec_emulator versions --fetch`. Два других лежат здесь почти как были сданы, с адресами 30A внутри. Их часть таблицы получена в рабочей папке с адресами из следующего раздела.

<a id="addresses-ru"></a>

## 4. Адреса

| Что | 30A, 30B | 30C | 30E | 30F | Где используется |
|---|---|---|---|---|---|
| главный цикл | `3036` | `3036` | `3036` | `3036` | везде |
| таблица клавиш | `16B58` | `16B60` | `16B88` | `167DC` | основной эмулятор |
| таблица аналоговых каналов | `13720` | `13728` | `13750` | `13750` | основной эмулятор |
| таблица аналоговых входов | `15FBC` | `15FC4` | `15FEC` | `15C40` | основной эмулятор |
| «ждать ножку» | `12A62` | `12A6A` | `12A92` | `10C9C` | основной эмулятор, Fable |
| таблица ножек | `160E8` | `160F0` | `16118` | `15D6C` | Fable, `board.py` |
| команда, которая читает таблицу клавиш | `8D30` | `8D44` | `8D44` | `8D44` | Astra, `rig.py` |
| переменная с адресом таблицы клавиш | `81060` | `81060` | `81060` | `81064` | Fable, Astra |

<a id="search-ru"></a>

## 5. Как программа находит их теперь

1. **По отпечатку.** SHA-256 образа сравнивается с пятью известными (и ещё с 30A, в которую вставлена таблица клавиш X515). Тогда адреса берутся из таблицы, проверенной запуском.
2. **По самому коду.** В любом другом образе программа ищет семь примет: короткие куски кода, одинаковые во всех пяти версиях, если вымарать из них числа. Каждая примета должна встретиться ровно один раз. Адрес затем читается из самой команды. В репозитории лежит только отпечаток каждой приметы, байтов прошивки нет.
3. **Или никак.** Что не нашлось, остаётся неизвестным. Каждая команда программы, которой это нужно, останавливается и говорит об этом. `check` сравнивает только известные версии: для остальных сравнивать не с чем.

На пяти известных версиях поиск находит те же адреса, что в таблице, это один из тестов в `tests/`. На прошивке другого ноутбука его не пробовали.

<a id="changes-ru"></a>

## 6. Что поменяла ASUS

Всё это увидено в эмуляторах или прочитано в коде. **На плате не проверено ничего.** Назначение ножек — догадка.

**30B, BIOS 301.** Другой порядок после кнопки включения: J6 опускается не сразу после E1, а после обоих сигналов «питание в порядке», а J0 поднимается примерно на 0,1 с раньше.

**30C, BIOS 305.** Индикатор на ножке A2 после включения мигает, одну секунду из каждых пяти, пока компьютер не сообщит, что готов (команда `93 00`). Код для этого был и раньше, но из-за ошибки не запускался. *Догадка, которая может пригодиться у стола:* с 30C и новее такое мигание значило бы «мультиконтроллер включил все питания, а BIOS до сообщения не дошёл».

**30E, BIOS 308.** Мягче реакция на перегрузку батареи при работе без блока питания:

| Ток от батареи | 30A–30C | 30E, 30F |
|---|---|---|
| выше предела | E7 падает примерно через 5 с | G0 поднимается примерно через 4 с, E7 падает примерно через 7 с |
| выше предела больше чем на 1 А | E7 падает примерно через 4 с | G0 поднимается примерно через 3 с, E7 падает примерно через 6 с |

E7 похожа на просьбу процессору притормозить, G0 — на более мягкую ступень перед ней. G0 используется, только если на J1 низкий уровень. Секунды взяты по таймеру модели. Ещё мультиконтроллер перестал опрашивать устройство по адресу `0x3A` на второй шине, и изменились три байта одного из температурных профилей. На сайте для этого BIOS обещано «улучшение заряда»; та часть EC, что управляет зарядом, не изменилась.

**30F, BIOS 310.** Работает так же, как 30E.

**Во всех версиях имя изготовителя батареи задаёт её пределы:** седьмой знак — ток разряда, восьмой, цифра, — температуру. С цифрой 0 предел нулевой, и при работе от батареи прошивка держит E7 внизу постоянно. Возможно, это одна из причин, почему ноутбук с неродной батареей тормозит без блока питания. Это тоже догадка.

<a id="quiet-ru"></a>

## 7. Молчащие клавиши

В первых отчётах две клавиши при нажатии не слали ничего, только при отпускании: «.» и «Num .» клавиатуры X515. Причина нашлась во время этого теста, и все три эмулятора в ней согласны.

- До букв прошивке дела нет. Она следит за двумя *местами* сетки: KSO8/KSI0 и KSO0/KSI5. На родной клавиатуре там F9 и стрелка влево. На клавиатуре X515 туда попали «.» и «Num .».
- При включении прошивка ставит отметку в своей памяти (бит 7 по адресу `0x800F3`). Пока она стоит, нажатие этих двух клавиш придерживается.
- Компьютер шлёт мультиконтроллеру команду `93` с данными `00`. Отметка снимается, и обе клавиши работают.

```
python -m ec_emulator quiet-keys
```

```
                               KSO,KSI   key              pressed      released
before the PC reports           8,0      F9               -            C3
before the PC reports           0,5      Left             -            E0 CB
                               "battery full" LED (A2) during 11 s: no change
after the PC has sent 93 00     8,0      F9               43           C3
after the PC has sent 93 00     0,5      Left             E0 4B        E0 CB
                               "battery full" LED (A2) during 11 s: no change
```

Верхние две строки — до сообщения компьютера, нижние — после. Последние столбцы: код при нажатии и при отпускании. С таблицей клавиш X515 в тех же строках будет «.» с кодом `34` и «Num .» с кодом `53`. С BIOS 305 и новее строка про индикатор (LED) покажет до команды мигание из раздела 6, а после неё «no change», без изменений.

Кто шлёт эту команду на настоящем ноутбуке, BIOS или Windows, неизвестно. Пока она не пришла, например в настройках BIOS, эти две клавиши могут молчать. Никто не пробовал.

<a id="cores-ru"></a>

## 8. Ядра, команда за командой

Все 23 383 команды кода каждой версии выполнили по одной на всех трёх ядрах, с одинаковыми случайными регистрами, по девять проб.

- **Opus и Fable** согласны на каждой.
- **У Astra есть настоящая ошибка.** Команды деления `divr` и `divsr` дают частное и остаток. Если оба идут в один и тот же регистр, остаться должно частное, а ядро Astra оставляет остаток. В 30A таких мест 16. В прогонах на BIOS 300, 305 и 308 ни до одного дело не дошло, а с исправленной ошибкой эти прогоны дают байт в байт тот же результат. Значит, опубликованные результаты верны. Код оставлен таким, каким его сдали, см. [заметку](../independent-implementations/README.md#ru).

Два согласных ядра всё равно могли ошибиться одинаково. С эталонным эмулятором NDS32 их не сличали.

<a id="limits-ru"></a>

## 9. Что это доказывает, а что нет

- **Доказывает,** что эмулятор переносится между версиями одной программы для одной платы.
- **Не доказывает** ничего о других ноутбуках и других мультиконтроллерах.
- В этих прогонах выполняется лишь около четверти кода.
- С живой платой здесь не сверено ничего. Пять подтверждённых клавиш относятся к прошивке 30A.
- Сон, вентилятор, нагрев и сброс долгим удержанием кнопки не пробовали.
