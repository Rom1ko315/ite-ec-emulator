<a id="en"></a>

# How it works, and what is made up

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

## The idea

The firmware is 128 KB of machine code. It is loaded unchanged and executed from address 0, as the chip does after power-on. The firmware can touch the outside world in one way only: it reads and writes *registers*, special addresses from `0xF00000` up. A write to one address changes the voltage on a pin, a read from another tells whether a key is pressed. So it is enough to answer those reads and to watch those writes.

```
        real                          made up
 ┌───────────────────┐      ┌───────────────────────────┐
 │ firmware, 128 KB  │      │ chip peripherals:         │      ┌──────────────────┐
 │        ↓          │ regs │ interrupts, timers, pins, │      │ laptop:          │
 │ NDS32 core  ──────┼──────┤ keyboard scanner, bus     ├──────┤ chipset, rails,  │
 │ (cpu.py, nds32.py)│      │ (board.py, smbus.py)      │      │ battery, charger │
 └───────────────────┘      └───────────────────────────┘      │ (laptop.py)      │
                                                               └──────────────────┘
```

## The core

- Andes NDS32, 32 registers, instructions of 16 and 32 bits mixed. Instructions are stored high byte first, data low byte first.
- `nds32.py` translates each instruction into a line of Python. `cpu.py` joins the lines up to the next jump into a function and keeps it. The second time the same place is reached, the ready function runs. This gives millions of instructions per second without any libraries.
- An unknown instruction stops the run. It is never skipped.
- An attempt to write into the firmware itself or outside the memory map is counted. In the published runs the count is zero.
- Interrupts: the firmware uses one hardware line; the number of the event is read from register `0xF01110`.

Not implemented, because this firmware never uses them: conditional calls (`ifcall`), the table of short instructions (`ex9`, decoded but switched off), saturating arithmetic, coprocessors, caches.

## The chip around the core

The register map of a *related* family, IT83xx, is public in ChromiumOS EC. It served as a starting point, and every part was checked against what this firmware does. Interrupts, pins, the keyboard scanner and eSPI are at the same places. The bus controllers are not: their addresses were taken from tables inside the firmware.

| Part | What is modelled |
|---|---|
| Interrupt controller | 21 groups, status and enable registers, highest number first |
| Timers | the 33 ms / 5 ms tick and the delay timer |
| Pins | direction, output latch, input level for ports A to M |
| Keyboard | ready column registers and the "scan finished" interrupt. The chip scans by itself; the firmware only reads the result |
| Port to the PC | bytes for port 60h, commands from the PC, and a message port over which the PC reports that it is ready (`93 00`) |
| Bus | four channels; word, byte and block transfers; "no answer" |
| eSPI | a few registers with the chipset's sleep and reset signals |

## Addresses of the firmware

The program needs a few addresses inside the firmware: the main loop, the key table, the tables of analogue inputs, two variables. They move from version to version. An old address in a new version does not crash, it gives believable wrong results. So `versions.py` first recognises the image by its fingerprint. If it is unknown, the addresses are searched for in the code. What is not found stays unknown, and the commands that need it refuse: [VERSIONS.md](VERSIONS.md#search-en).

## What is made up

This is the most important list in the project. If something here is wrong, the result can be wrong although the firmware was executed correctly.

| Invented | Value | What depends on it |
|---|---|---|
| Speed of the core | 4 million instructions per second, less in long runs | small time differences only |
| Delay from "rail on" to "power good" | 2 ms (4 ms for I3) | times after the button |
| Which rail causes which signal | E4 → I1, E0 → I2 and I3 | the sequence in the model. *That the firmware waits for these pins is a fact from its code; what drives them is not* |
| Chipset answers | 20 ms to the button, 30 ms between its two signals, 10 ms to the release of reset | times |
| Battery | two cells, 50 %, asks for 2,560 mA and 8,400 mV, maker `ASUSTeK0AA` | registers 14 and 15 carry what the battery asks for (the X415EA and X515 firmware drops the low bits, and these round numbers do not show it); register 39 depends on the seventh character of the maker's name |
| Power rating input | code `0x180`, 45 W | the first word, 3F, and the fifth, 3B |
| Charger | memory that gives back what was written, plus one read-only bit, "adapter present" | the word 37 when running. The bit was [seen on a real board](MEASUREMENT.md#changes-en); without it: `smbus --plain-charger` |
| Second bus | nobody answers | charging is allowed |
| Time of a byte on the bus | 90 µs, about 100 kHz. On the X415EA the clock ran at 95 kHz | spacing of transfers |
| Period of the keyboard scan | 5 ms | nothing visible |

## Time

Believe the times that come from the chip's timers more than the others, but none of them was measured.

- The tick: the firmware loads 1089 into the timer when the laptop is off and 163 when it is on. With a clock of 32,768 Hz that is 33.3 ms and 5.0 ms. The firmware itself divides these ticks by 30 and by 200 to get one second, which fits.
- Delays in the firmware: writes to register `0xF0200B`, each waiting for the next edge of a 65,536 Hz clock.
- Both frequencies come from the description of the related chip.

## How to check that the emulator does not deceive

1. **Without firmware:** `python -m unittest` runs tiny programs assembled by hand from the instruction formats, and drives the peripherals register by register.
2. **Against two other implementations:** `compare.py`, see [REPRODUCE.md](REPRODUCE.md).
3. **Against other versions of the firmware:** `versions`, five of them, see [VERSIONS.md](VERSIONS.md).
4. **Against the laptop:** `hardware-check`, five keys.
5. **Against a logic analyser:** `measured`, twelve recordings from a real X415EA, see [MEASUREMENT.md](MEASUREMENT.md). For the X409JA itself: not done yet, [PREDICTION.md](PREDICTION.md).

---

<a id="ru"></a>

# 🇷🇺 Как это устроено и что придумано

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

## Идея

Прошивка — это 128 КБ машинного кода. Её загружают без изменений и выполняют с адреса 0, как делает микросхема после подачи питания. С внешним миром прошивка общается одним способом: читает и пишет *регистры*, особые адреса от `0xF00000` и выше. Запись по одному адресу меняет напряжение на ножке, чтение по другому говорит, нажата ли клавиша. Значит, достаточно отвечать на эти чтения и следить за этими записями.

```
      настоящее                      придуманное
 ┌───────────────────┐      ┌───────────────────────────┐
 │ прошивка, 128 КБ  │      │ начинка микросхемы:       │      ┌──────────────────┐
 │        ↓          │ рег. │ прерывания, таймеры,      │      │ ноутбук:         │
 │ ядро NDS32  ──────┼──────┤ ножки, опрос клавиш, шина ├──────┤ чипсет, питания, │
 │ (cpu.py, nds32.py)│      │ (board.py, smbus.py)      │      │ батарея, зарядник│
 └───────────────────┘      └───────────────────────────┘      │ (laptop.py)      │
                                                               └──────────────────┘
```

## Ядро

- Andes NDS32, 32 регистра, команды по 16 и 32 бита вперемешку. Команды лежат старшим байтом вперёд, данные — младшим.
- `nds32.py` переводит каждую команду в строчку на Python. `cpu.py` собирает строчки до ближайшего перехода в функцию и запоминает её. Когда выполнение приходит туда снова, работает готовая функция. Так получаются миллионы команд в секунду без всяких библиотек.
- Неизвестная команда останавливает прогон. Молча её не пропускают никогда.
- Попытки писать в саму прошивку или мимо карты памяти считаются. В опубликованных прогонах их ноль.
- Прерывания: прошивка пользуется одной аппаратной линией, номер события читает из регистра `0xF01110`.

Не сделано, потому что эта прошивка этим не пользуется: условные вызовы (`ifcall`), таблица коротких команд (`ex9`, разбирается, но выключена), арифметика с насыщением, сопроцессоры, кеш.

## Микросхема вокруг ядра

Карта регистров *родственного* семейства IT83xx открыта в ChromiumOS EC. Она стала отправной точкой, каждую часть сверяли с тем, что делает эта прошивка. Прерывания, ножки, опрос клавиатуры и eSPI стоят на тех же местах. Контроллеры шины — нет: их адреса взяты из таблиц внутри самой прошивки.

| Часть | Что изображено |
|---|---|
| Контроллер прерываний | 21 группа, регистры состояния и разрешения, старший номер первым |
| Таймеры | тик 33 мс / 5 мс и таймер задержек |
| Ножки | направление, выходная защёлка, входной уровень, порты A–M |
| Клавиатура | готовые регистры столбцов и прерывание «опрос окончен». Матрицу опрашивает сама микросхема, прошивка читает результат |
| Порт к компьютеру | байты для порта 60h, команды от компьютера и порт сообщений, по которому компьютер говорит, что готов (`93 00`) |
| Шина | четыре канала; слова, байты и блоки; «никто не ответил» |
| eSPI | несколько регистров с сигналами сна и сброса от чипсета |

## Адреса внутри прошивки

Программе нужны несколько адресов внутри прошивки: главный цикл, таблица клавиш, таблицы аналоговых входов, две переменные. От версии к версии они переезжают. Старый адрес в новой версии не роняет программу, а даёт правдоподобный неверный результат. Поэтому `versions.py` сначала узнаёт образ по отпечатку. Не узнал — ищет адреса в самом коде. Что не нашлось, остаётся неизвестным, и команды, которым это нужно, отказываются работать: [VERSIONS.md](VERSIONS.md#search-ru).

## Что придумано

Это самый важный список в проекте. Если здесь что-то неверно, неверным может быть и результат, хотя прошивка выполнена правильно.

| Придумано | Значение | Что от этого зависит |
|---|---|---|
| Скорость ядра | 4 млн команд в секунду, в долгих прогонах меньше | только мелкие сдвиги времени |
| Задержка от включения питания до «готово» | 2 мс (для I3 — 4 мс) | время после кнопки |
| Какое питание какой сигнал поднимает | E4 → I1, E0 → I2 и I3 | порядок в модели. *Что прошивка ждёт эти ножки — факт из её кода; что ими управляет — нет* |
| Ответы чипсета | 20 мс на кнопку, 30 мс между двумя его сигналами, 10 мс до снятия сброса | время |
| Батарея | две банки, 50 %, просит 2560 мА и 8400 мВ, изготовитель `ASUSTeK0AA` | в регистры 14 и 15 уходит то, что просит батарея (прошивки X415EA и X515 отбрасывают младшие биты, на этих круглых числах это не видно); регистр 39 зависит от седьмого знака имени изготовителя |
| Вход «мощность» | код `0x180`, 45 Вт | первое слово, 3F, и пятое, 3B |
| Зарядник | память, которая возвращает записанное, и один бит только для чтения, «блок есть» | слово 37 в рабочем состоянии. Бит [увидели на живой плате](MEASUREMENT.md#changes-ru); без него: `smbus --plain-charger` |
| Вторая шина | никто не отвечает | заряд разрешён |
| Время байта на шине | 90 мкс, примерно 100 кГц. На X415EA такт шёл на 95 кГц | промежутки между обменами |
| Период опроса клавиш | 5 мс | ничего заметного |

## Время

Времени, которое идёт от таймеров микросхемы, верить можно больше, чем остальному, но измерено не было ничего.

- Тик: у выключенного ноутбука прошивка загружает в таймер 1089, у включённого — 163. При частоте 32 768 Гц это 33,3 и 5,0 мс. Сама прошивка делит эти тики на 30 и на 200, чтобы получить секунду, и это сходится.
- Задержки в прошивке — записи в регистр `0xF0200B`, каждая ждёт следующего такта частоты 65 536 Гц.
- Обе частоты взяты из описания родственной микросхемы.

## Как проверить, что эмулятор не обманывает

1. **Без прошивки:** `python -m unittest` выполняет крошечные программы, собранные вручную по форматам команд, и дёргает начинку микросхемы регистр за регистром.
2. **Против двух других реализаций:** `compare.py`, см. [REPRODUCE.md](REPRODUCE.md#ru).
3. **Против других версий прошивки:** `versions`, их пять, см. [VERSIONS.md](VERSIONS.md#ru).
4. **Против ноутбука:** `hardware-check`, пять клавиш.
5. **Против логического анализатора:** `measured`, двенадцать записей с настоящего X415EA, см. [MEASUREMENT.md](MEASUREMENT.md#ru). Для самого X409JA ещё не сделано, [PREDICTION.md](PREDICTION.md#ru).
