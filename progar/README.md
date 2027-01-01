<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# PROGAR: a first-person shooter that runs inside a laptop's keyboard controller

**🇬🇧 English** · [🇷🇺 Русский](#ru)

> # ⚠️ The game does NOT run on the Core i3.
> ## It runs on the embedded controller, the small ITE IT5125 chip that normally reads the keyboard and charges the battery. The Core i3 is only a cable to the screen here.

![PROGAR on a real ASUS X415EA](media/play.gif)

🎬 **[Watch the video on YouTube](https://www.youtube.com/watch?v=xEATdScgVQU)** · ⬇️ **[Download everything needed to repeat it](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest)**

PROGAR is our own game in the spirit of the classic shooters of the nineties: corridors inside a burnt motherboard, a hot-air gun that overheats, three kinds of living faults, three fuses to collect and a connector to reach. **It is not Doom itself:** the engine, the level, the enemies and the pictures are ours. The joke in our README was "and after that, naturally, Doom", so the owner calls it Doom in the video.

There is a second game on the same chip, **WIRE**: a wire that grows from drops of solder and must not touch itself.

<a id="ai-en"></a>

> ## 🤖 None of this would exist without today's AI models
>
> *"This would have been impossible if modern neural networks were not so amazing and did not give such boundless possibilities, like this one."* (the owner)
>
> **Claude Code, Codex and Antigravity** worked on this project together with one repairer:
>
> | Who | Model | What it did |
> |---|---|---|
> | **The owner** | a human :) | the ideas, the laptop, the soldering, the measurements, reading and flashing the chip, every decision |
> | **Claude Code** | Claude Opus 5.6 | led the work: the main emulator, the checksum of the firmware, both games, the translator to NDS32, the scripts, the tests, this description |
> | | Claude Fable 5.2 | an emulator of its own from scratch; for PROGAR, trial runs of the plan and a warning that the chip will not wake up by itself if it hangs |
> | | Claude Sonnet 5.6 | translated the comments in the sources |
> | | the built-in advisor (its model is not shown to us) | demanded a read-only test first, and a check of the memory on exactly the firmware that would be flashed |
> | **Codex** | GPT-6.3 Astra | an emulator of its own from scratch; found that our first memory map would have spoiled the data of the battery; found the place for the call and the map of the keys; listened to the video and made the subtitles |
> | **Antigravity** | Gemini 4 Neon | **the idea itself: the Core i3 as a mere display for the little chip**; the pause when the processor is hot; found two enemies that never appeared, a torn frame and a menu without a way back |
> | | Gemini 4 Carbon | compared the ways to send a frame to the i3; warned that the BIOS may move the shared window; found that the read-only test could give a false "all clear" |
>
> They also made mistakes, and mostly caught each other's: [the list](#mistakes-en).

**On this page:** [who does what](#who-en) · [why this is surprising](#why-en) · [how it is built](#how-en) · [the tricks](#tricks-en) · [**repeat it yourself**](#repeat-en) · [other firmware](#port-en) · [what is proven](#proof-en) · [our mistakes](#mistakes-en) · [timeline](#time-en) · [guest](#guest-en) · [rights and risks](#risk-en)

---

<a id="who-en"></a>

## Who does what, and why the Core i3 is resting

| Job | ITE IT5125, the keyboard controller | Core i3-1115G4 |
|---|---|---|
| Reading the keys | ✅ straight from the wires of the keyboard | no |
| Walking, walls, collisions | ✅ | no |
| Enemies, shooting, heat, health, items, time | ✅ | no |
| Casting rays: which wall is seen in each column | ✅ | no |
| Which enemy is where on the screen, and in what order | ✅ | no |
| Cheat codes | ✅ | no |
| Battery charging, fan, power sequencing, power button | ✅ at the same time, by the factory firmware | no |
| Fetching the finished description of a frame | no | ✅ 296 bytes at a time |
| Stretching strips and stamping sprites | no | ✅ 480 × 270 pixels, enlarged four times |

The i3 holds no game state. It does not know where the player is, does not send keys, and cannot influence anything. Close its program and the game goes on inside the controller, there is just nobody to show it. Any other computer that can read those 296 bytes could draw the same picture.

"Resting" means exactly this: no game logic. The program itself is not idle, it keeps asking the controller for the next frame. That is slow work: one byte through the port window took **17.9 microseconds**, so most of the time a processor with billions of operations per second is simply waiting for the little chip.

<a id="why-en"></a>

## Why this is surprising

- **It is not a games chip.** Its job is to watch the keyboard, the battery and the supply lines. It works even while the laptop is off.
- **It never stopped doing that job.** In the video the battery runs low in the middle of the game, the owner plugs in the adapter, and charging starts. The factory firmware keeps running, and the game lives in the gaps between its tasks.
- **There are 6 KB of RAM in use for everything**, and the factory firmware occupies them end to end. We found two holes, 592 and 212 bytes. The whole game fits there: two frames and the state of the world. This page is many times larger.
- **One screen of 480 × 270 pixels would not fit into this chip even once**, not even with one bit per pixel (16 KB).
- **There is no public description of this chip that we could find**, no source code of its firmware, and no ready compiler for its processor under Windows.
- **It worked on the first flash.** Everything had been tried in [the emulator of this repository](../README.md) first.

| | |
|---|---|
| Both games together | 11 660 bytes |
| Memory for two frames and the state | 804 bytes reserved |
| Extra stack | 172 bytes |
| One frame | 296 bytes: 120 columns and up to 11 sprites |
| Speed on the real laptop | **13–16 frames per second** on the screen counter, usually 15 |
| Main loop on the real laptop | 192–224 passes per second; the emulator had predicted 200 |

At 200 passes per second the controller finishes about 22 frames a second. The screen shows 15, so roughly a third is lost on the way to the display, in reading and drawing. We have not measured which of the two costs more. So the slow part here is, funnily enough, the side of the Core i3.

The owner compares the controller with a 486. We later measured it with Dhrystone: it lands closer to a **386** (about 4.2 DMIPS), and a 486 is several times faster — [the numbers and the method](../docs/DHRYSTONE.md). The clock of its core is still unknown to us; the DMIPS figure is a real measurement, the clock is not.

<a id="how-en"></a>

## How it is built

```
 keyboard wires ─► ITE IT5125 ───────────────────────────────┐
                   │ factory firmware: keys, battery, fan,   │
                   │ power, button                           │   ports 381 / 382 / 383
                   │   └─ one empty instruction in the main  │   page / offset / data
                   │      loop now calls PROGAR              ├──────────────► Core i3
                   │ PROGAR: world, rays, enemies            │   296 bytes    UEFI program
                   │   └─ finished frame in 592 bytes of RAM │                from a USB stick
                   └─────────────────────────────────────────┘                     │
                                                                                   ▼
                                                                                 screen
```

**1. Where the game lives.** The BIOS chip of these ASUS laptops holds 16 MB. 128 KB of them, from `0x600000`, are the firmware of the controller. When power arrives, the controller copies them into itself. The end of those 128 KB is empty: 38.6 KB in our version, about 33 KB in the others. The game is written there.

**2. How it gets control.** The main loop of the factory firmware contains a few empty instructions (`nop`). One of them becomes a call. The loop goes round 200 times a second, and each time the game does a small portion of work and returns at once. If it ever kept the chip for long, charging and the fan would suffer.

**3. The signature.** The controller accepts an image only with a mark of 16 bytes. Two of them turned out to be a checksum: **CRC-16, polynomial `0x8005`, start value `0xFFFF`, not reflected, high byte first, over the 128 KB without the 16 bytes of the mark**. We tried common sums on five images until one agreed with all five. That the real chip accepts an image signed this way is now proven.

**4. The window to the i3.** The BIOS of the laptop itself reads the battery charge from the memory of the controller through ports `0x381` (page), `0x382` (offset) and `0x383` (data). The hardware answers, the firmware does not even notice. We read the frame through the same window. Page `0xC0` is the beginning of the RAM.

**5. A frame without pixels.** For every one of 120 columns the controller stores 16 bits: height of the wall, material, side, place in the texture. Then up to 11 sprites of 32 bits, already sorted by distance. The pictures themselves lie in the UEFI program: the controller says "enemy number 2 here, this tall", the i3 stamps it.

**6. Two frames in turn.** While one is being built, the other is ready. A counter tells when they swap. The reader checks it before and after, so a half-built frame never reaches the screen.

**7. Two inventions to get a program at all.** clang cannot make code for this processor (Andes NDS32). So the game is compiled for RISC-V, and [`src/rv2nds.py`](src/rv2nds.py) translates the assembly text into NDS32. Only instructions seen running in the factory firmware are allowed (plus one basic comparison), and only the 16 registers it uses. Each instruction that comes out is decoded back and checked.

<a id="tricks-en"></a>

## The tricks

| Problem | What we did |
|---|---|
| No room for a picture | the controller sends a list of columns, not pixels |
| A ray for each of 120 columns is too expensive | a full ray only for every fourth column. If two neighbours hit the same flat wall, the columns between them are calculated from its plane. It is exact, not a guess; near corners the full ray is used |
| Division is slow | a table of 320 ready values for the direction of a ray |
| No fractions in this processor | all distances are whole numbers counted in 1/256 of a cell |
| A long calculation would disturb charging | the frame is cut into nine portions |
| The player turns while the frame is being built | the point of view is frozen for the whole frame |
| The BIOS uses the same window and may move it | after every byte the reader checks the address, and reads again if it was moved |
| The laptop heats up | above 90 °C the game stops and waits for 80 °C |
| Keys are mixed up, because this laptop runs the firmware of another model | the game reads the wires of the keyboard, not the codes |

**Cheats.** Type them during the game: `IDDQD` no damage, `IDKFA` all fuses and a gun that never overheats, `IDCLIP` walk through walls. The controller recognises them too.

<a id="repeat-en"></a>

## Repeat it yourself

### Read this before you start

- **A mistake can brick the laptop.** You need a programmer and the skill to use it. Take a laptop you can afford to lose.
- **It fits only the ASUS X415EA and X515EA with an ITE controller**, and only six versions of its firmware. Some boards of similar models carry a controller of another maker: look at the chip.
- **Only one combination ran on real hardware:** an X415EA board with the controller firmware `X515EAU.204` and a 14-inch keyboard. The other five firmware versions and the 15-inch keyboard were tried in the emulator only.
- **There is no ASUS firmware here.** You read your own chip. A file from the ASUS website is an update, not a full image, and will not do: it lacks the settings and the serial number of your laptop.
- If the disk is encrypted with BitLocker, find the recovery key first.

### What you need

- the laptop, a USB stick formatted as FAT32, any size;
- a programmer for SPI flash that works at the voltage of your chip. The voltage is in the data sheet: read the marking on the chip first. A 1.8 V chip dies from 3.3 V;
- [Python](https://www.python.org/downloads/) 3.10 or newer on another computer. No packages.

Unpack the release and open a terminal in the folder `progar`.

### Step 1. The read-only test

Nothing is flashed here. The program looks whether the window works and whether the memory for the game is really free on your laptop.

```
python make_usb.py probe E:\
```

`E:\` is your stick. Nothing on it is deleted: an old boot file gets another name, and `python make_usb.py restore E:\` brings it back.

Switch Secure Boot off in the BIOS (the program is not signed), start from the stick, press different keys while the dots run. With a battery connected, unplug the adapter and plug it in again once.

![The test on our laptop](media/probe_ok.jpg)

| Last lines | Meaning |
|---|---|
| `OK: the memory is free` | go on |
| `STOP: this memory is used` | do not flash |
| `STOP: the window does not work` | do not flash |

On our laptop this test was done without a battery.

### Step 2. Read the chip twice

Adapter unplugged, battery disconnected. Read, take the clip off, put it on, read again. Keep both files somewhere safe: **this is your way back.**

```
python make_bios.py check read1.bin read2.bin
```

### Step 3. Build your own image

```
python make_bios.py build read1.bin read2.bin new.bin
```

For a 15-inch keyboard add `--keyboard 15`. The script refuses reads that differ, empty files, updates from the website and unknown firmware. It never changes your files. At the end it prints what has changed, and there are only three places:

```
    0x60008A       2 bytes  signature
    0x601846       4 bytes  one empty instruction becomes a call
    0x616940   11660 bytes  the two games
```

### Step 4. Flash and compare

Write `new.bin`. **Before powering the laptop** read the chip once more:

```
python make_bios.py verify new.bin readback.bin
```

If the writing was interrupted, do not switch the laptop on: the controller takes its firmware from this chip. Write again.

### Step 5. Play

```
python make_usb.py game E:\
```

Start from the stick and hold **P and G together for about a second**. Then `Enter` for PROGAR or `Tab` for WIRE.

| Key | |
|---|---|
| arrows, or `W` `S` and `Q` `E` | move and turn |
| `A` `D` | step aside |
| `Space` | hot-air gun |
| `Esc` | quit |

In the top left corner there are two numbers. `PASSES` should be about 200: it is the main loop of the controller.

![First start on the real laptop](media/first_start.jpg)

### If something goes wrong

- **`NO GAME IN THE CONTROLLER`**: the controller still runs the old firmware. Disconnect the adapter and the battery completely, wait a minute, try again.
- **Everything is frozen, even the power button:** unplug the adapter and disconnect the battery. In the emulator the factory firmware did not start its watchdog, so the chip may not wake up by itself.
- **The laptop does not start:** write your first read back.
- **Back to normal:** the same, write your first read back. Until P and G are held, the game sleeps.

<a id="port-en"></a>

## Another firmware version, or your own game

The scripts refuse unknown firmware on purpose. An address that is wrong by a little does not crash, it quietly spoils the data of the battery. To add a version, check in this order:

1. the 16-byte mark is at `0x80` and its CRC-16 agrees (`signature()` in [`make_bios.py`](make_bios.py));
2. the main loop contains empty instructions `40000009`, and its registers are free at that place;
3. the tail of the image from `0x18040` is all `FF`;
4. no instruction and no pointer in the image refers to `0x809B0–0x80BFF` or `0x80D2C–0x80DFF`, and the firmware does not read or write them in the emulator. Clearing the RAM at the start does not count;
5. the bitmap of pressed keys is at `0x8006D`, one byte per line of the keyboard;
6. with the game running, the words to the charger, the battery and the sensor are the same as without it;
7. then the read-only test on the laptop itself.

Your own game: change [`src/progar.c`](src/progar.c) (the world) and [`src/draw.h`](src/draw.h) (the pictures) and build with [`src/build.py`](src/build.py). [`src/fuzz.c`](src/fuzz.c) presses random keys for millions of passes and stops at any access outside an array.

| File | What it is |
|---|---|
| `make_bios.py`, `make_usb.py` | the two scripts from the instructions |
| `payload/games.json` | the compiled games, our own code only |
| `usb/probe`, `usb/game` | the two ready UEFI programs |
| `src/progar.c`, `src/frame.h` | both games; the format of a frame |
| `src/screen_uefi.c`, `src/draw.h`, `src/server_tan.h` | what the Core i3 does |
| `src/probe_uefi.c` | the read-only test |
| `src/rv2nds.py`, `src/build.py`, `src/fuzz.c` | the translator, the build, the random test |

<a id="proof-en"></a>

## What is proven, and what is not

**On the real laptop, 31 December 2026:**

- the window works: at `0x80400` it shows the word `ASUS`, which the firmware keeps there;
- the reserved memory was free: 0 of 804 bytes changed in half a minute (without a battery);
- the controller accepted our signature, and the laptop starts as before;
- PROGAR runs at 13–16 frames per second, the main loop at about 200 passes;
- the laptop ran from its battery during the game, and charging started when the adapter was connected.

**In the emulator only:**

- the code for the controller and the same source compiled for a PC gave identical bytes after every pass, in five kinds of play;
- on all six firmware versions the exchange with the charger, the battery and the temperature sensor is the same with the game and without it;
- a bot finishes the level using only keys;
- 16 million passes with random keys: no access outside the memory of the game.

**Not checked:** WIRE and the cheats on the real laptop; the pause above 90 °C; the behaviour of the fan; hours of play; any other laptop. The chip was not read back after our own flashing, although step 4 asks you to do it.

<a id="mistakes-en"></a>

## Our mistakes, so that you do not repeat them

- **The first memory map was wrong.** A 13-second run showed two free holes. One of them belonged to the data of the battery and to tables of the firmware. A second AI model, Astra, found it by reading the code instead of watching it.
- **"64 KB of RAM" from the first chat with Gemini Neon was not confirmed.** The firmware behaves as if there were 6 KB, and we planned for 6.
- **The picture would have torn at every turn.** The view changed in the middle of a frame. Random keys with memory checks found it in a second.
- **Enemies did not see the player past a corner,** because a step of the ray was rounded.
- **Two of the ten enemies never appeared:** there was room for eight.
- **The read-only test could have lied.** With a closed window it would have shown "0 bytes changed". Now it says STOP.
- **A test that passes for nothing:** for the 15-inch keyboard our random keys were those of the 14-inch one, so the game had not even started. The counters gave it away.

<a id="time-en"></a>

## Timeline: about sixteen hours

| When | What |
|---|---|
| 30 December, about 18:00 | the owner asks whether a modern AI could simulate circuits by itself |
| about 18:45 | three AI models have written three emulators of the controller |
| the night | a logic analyser on the live board confirms the predictions |
| 31 December, 08:32 | "try to make a micro Doom" |
| 09:34 | the read-only test on the laptop: OK |
| **09:55** | **the first start of PROGAR** |
| 10:01 | the video |

So from the first idea about simulation to a shooter inside the controller took about sixteen hours, and the game itself less than an hour and a half. The laptop, the soldering, the flashing and the decisions are the owner's. Who of the AI models did what is [at the top of this page](#ai-en).

**Where the idea came from.** The owner asked **Gemini Neon** how to do without any external devices, with nothing but the laptop and its own screen. The controller has no wires to the pixels, so on its own it could only blink the backlight in Morse code. Playing music on the inductors of the board was considered too. Then Neon proposed what became PROGAR: let the controller calculate the whole game, and let the mighty Core i3 humbly draw what it is told.

<a id="guest-en"></a>

## Who is the girl in the corner

**Server-tan came to visit from here: [zhelezo-os](https://github.com/Rom1ko315/zhelezo-os).** She got lost and wandered in from the repo next door.

**Server-tan (her name, her look, her drawings) is a character of [Rom1ko315](https://github.com/Rom1ko315), the owner of both projects.** She was created with the help of AI: Claude drew her for the owner. You may use her and change her under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): say whose character she is and note your changes.

![The menu, with Server-tan](media/menu.jpg)

<a id="risk-en"></a>

## Rights and risks

- The firmware belongs to ASUS and ITE and is not included. The image you build contains it, so **do not publish that image**. It also holds the serial number of your laptop.
- The code is under the [MIT license](../LICENSE). Server-tan is a character of [Rom1ko315](https://github.com/Rom1ko315), created with the help of AI; she is not covered by MIT and has a license of her own, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- PROGAR is not connected with id Software, ASUS, ITE or Intel. Names are used only to explain things.
- You do this at your own risk. A BIOS update may remove the game or refuse to install; we have not tried.

---

<a id="ru"></a>

# 🇷🇺 PROGAR: шутер от первого лица внутри контроллера клавиатуры

[🇬🇧 English](#en) · **🇷🇺 Русский**

> # ⚠️ Игра идёт НЕ на Core i3.
> ## Её считает мультиконтроллер ITE IT5125, маленькая микросхема, которая обычно опрашивает клавиатуру и заряжает батарею. Core i3 здесь только провод до экрана.

![PROGAR на настоящем ASUS X415EA](media/play.gif)

🎬 **[Смотреть видео на YouTube](https://www.youtube.com/watch?v=xEATdScgVQU)** · ⬇️ **[Скачать всё, что нужно для повтора](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest)**

PROGAR — наша собственная игра в духе классических шутеров девяностых: коридоры внутри горелой платы, паяльный фен, который перегревается, три вида оживших неисправностей, три предохранителя и разъём, до которого надо дойти. **Это не сам Doom:** движок, уровень, враги и картинки свои. В нашем README была шутка «а потом, конечно же, Doom», поэтому в видео владелец так его и называет.

На той же микросхеме есть вторая игра, **WIRE**: провод растёт от капель припоя и не должен коснуться сам себя.

<a id="ai-ru"></a>

> ## 🤖 Без современных нейросетей ничего этого бы не было
>
> *«Это было бы невозможно, если бы современные нейросети не были такими потрясающими и не давали настолько безграничные возможности, такие как это».* (владелец)
>
> Над проектом вместе с одним мастером по ремонту работали **Claude Code, Codex и Antigravity**:
>
> | Кто | Модель | Что сделано |
> |---|---|---|
> | **Владелец** | человек :) | идеи, ноутбук, пайка, замеры, чтение и прошивка микросхемы, все решения |
> | **Claude Code** | Claude Opus 5.6 | вёл работу: основной эмулятор, контрольная сумма прошивки, обе игры, переводчик в NDS32, скрипты, тесты, это описание |
> | | Claude Fable 5.2 | свой эмулятор с нуля; для PROGAR — пробные прогоны замысла и предупреждение, что зависшая микросхема сама не очнётся |
> | | Claude Sonnet 5.6 | перевод комментариев в исходниках |
> | | встроенный советник (какая это модель, нам не показывают) | потребовал сначала пробу только на чтение и проверку памяти именно на той прошивке, которую будут шить |
> | **Codex** | GPT-6.3 Astra | свой эмулятор с нуля; нашла, что первая наша карта памяти испортила бы данные батареи; нашла место для вызова и карту клавиш; прослушала видео и сделала субтитры |
> | **Antigravity** | Gemini 4 Neon | **сама идея: Core i3 просто как дисплей для маленькой микросхемы**; пауза при горячем процессоре; двое врагов, которые не появлялись, рваный кадр и меню, в которое нельзя было вернуться |
> | | Gemini 4 Carbon | сравнение способов передать кадр в i3; предупреждение, что BIOS может сдвинуть общее окно; находка, что проба на чтение могла ложно сообщить «всё чисто» |
>
> Ошибались они тоже, и в основном ловили ошибки друг друга: [список](#mistakes-ru).

**На этой странице:** [кто что делает](#who-ru) · [почему это удивительно](#why-ru) · [как устроено](#how-ru) · [ухищрения](#tricks-ru) · [**повторить самому**](#repeat-ru) · [другая прошивка](#port-ru) · [что доказано](#proof-ru) · [наши ошибки](#mistakes-ru) · [хронология](#time-ru) · [гостья](#guest-ru) · [права и риски](#risk-ru)

---

<a id="who-ru"></a>

## Кто чем занят и почему Core i3 отдыхает

| Работа | ITE IT5125, контроллер клавиатуры | Core i3-1115G4 |
|---|---|---|
| Опрос клавиш | ✅ прямо с проводов клавиатуры | нет |
| Ходьба, стены, столкновения | ✅ | нет |
| Враги, стрельба, нагрев, здоровье, предметы, время | ✅ | нет |
| Бросание лучей: какая стена видна в каждом столбце | ✅ | нет |
| Где на экране какой враг и кто кого заслоняет | ✅ | нет |
| Секретные коды | ✅ | нет |
| Заряд батареи, вентилятор, порядок питаний, кнопка | ✅ одновременно, это делает родная прошивка | нет |
| Забрать готовое описание кадра | нет | ✅ по 296 байт |
| Растянуть полоски и наложить картинки | нет | ✅ 480 × 270 точек, увеличение вчетверо |

У i3 нет состояния игры. Он не знает, где игрок, не передаёт клавиши и ни на что не влияет. Закройте его программу — игра продолжится внутри мультиконтроллера, просто показать её будет некому. Нарисовать ту же картинку мог бы любой компьютер, который прочитает эти 296 байт.

«Отдыхает» значит именно это: игровых вычислений на нём нет. Сама программа не простаивает, она всё время спрашивает у мультиконтроллера следующий кадр. И это медленно: один байт через окно портов занял **17,9 микросекунды**. Так что процессор с миллиардами операций в секунду в основном ждёт маленькую микросхему.

<a id="why-ru"></a>

## Почему это удивительно

- **Это не игровая микросхема.** Её дело — клавиатура, батарея и линии питания. Она работает, даже когда ноутбук выключен.
- **Свою работу она не бросила.** На видео посреди игры садится батарея, владелец подключает блок, и начинается заряд. Родная прошивка продолжает работать, а игра живёт в промежутках между её делами.
- **На всё про всё 6 КБ оперативной памяти**, и родная прошивка занимает их от края до края. Мы нашли две дырки, 592 и 212 байт. Туда поместилась вся игра: два кадра и состояние мира. Эта страница во много раз больше.
- **Один экран 480 × 270 точек не влез бы в эту микросхему ни разу**, даже если отвести на точку один бит (16 КБ).
- **Открытого описания микросхемы мы не нашли**, исходного кода прошивки нет, готового компилятора для её процессора под Windows тоже.
- **Заработало с первой прошивки.** Всё заранее прогнали в [эмуляторе из этого репозитория](../README.md#ru).

| | |
|---|---|
| Обе игры вместе | 11 660 байт |
| Память под два кадра и состояние | отведено 804 байта |
| Дополнительный стек | 172 байта |
| Один кадр | 296 байт: 120 столбцов и до 11 картинок |
| Скорость на настоящем ноутбуке | **13–16 кадров в секунду** по счётчику на экране, обычно 15 |
| Главный цикл на настоящем ноутбуке | 192–224 прохода в секунду; эмулятор предсказал 200 |

При 200 проходах мультиконтроллер заканчивает около 22 кадров в секунду. На экране их 15, то есть примерно треть теряется по дороге к дисплею, на чтении и рисовании. Что из них дороже, мы не измеряли. Забавно, но медленная сторона тут та, где Core i3.

Владелец сравнивает мультиконтроллер с 486-м процессором. Позже мы измерили его бенчмарком Dhrystone: он оказался ближе к **386-му** (около 4,2 DMIPS), а 486-й в несколько раз быстрее — [числа и метод](../docs/DHRYSTONE.md#ru). Частоту ядра мы по-прежнему не знаем; сам DMIPS — настоящий замер, а частота нет.

<a id="how-ru"></a>

## Как это устроено

```
 провода клавиатуры ─► ITE IT5125 ───────────────────────────┐
                   │ родная прошивка: клавиши, батарея,      │
                   │ вентилятор, питания, кнопка             │   порты 381 / 382 / 383
                   │   └─ одна пустая команда в главном      │   страница / смещение / данные
                   │      цикле теперь вызывает PROGAR       ├──────────────► Core i3
                   │ PROGAR: мир, лучи, враги                │   296 байт     UEFI-программа
                   │   └─ готовый кадр в 592 байтах памяти   │                с флешки
                   └─────────────────────────────────────────┘                     │
                                                                                   ▼
                                                                                 экран
```

**1. Где живёт игра.** В микросхеме BIOS этих ноутбуков ASUS 16 МБ. Из них 128 КБ, с адреса `0x600000`, — прошивка мультиконтроллера. При подаче питания он копирует их в себя. Конец этих 128 КБ пустой: в нашей версии 38,6 КБ, в остальных около 33. Туда и записана игра.

**2. Как она получает управление.** В главном цикле родной прошивки есть несколько пустых команд (`nop`). Одна из них стала вызовом. Цикл проходит 200 раз в секунду, и каждый раз игра делает небольшую порцию работы и сразу возвращается. Займи она микросхему надолго, пострадали бы заряд и вентилятор.

**3. Подпись.** Мультиконтроллер принимает образ только с меткой из 16 байт. Два из них оказались контрольной суммой: **CRC-16, полином `0x8005`, начальное значение `0xFFFF`, без отражения, старший байт первым, по всем 128 КБ без самих 16 байт метки**. Мы перебирали обычные суммы на пяти образах, пока одна не сошлась со всеми пятью. То, что настоящая микросхема принимает такую подпись, теперь доказано.

**4. Окно к i3.** Сам BIOS ноутбука читает заряд батареи из памяти мультиконтроллера через порты `0x381` (страница), `0x382` (смещение) и `0x383` (данные). Отвечает железо, прошивка этого даже не замечает. Через то же окно мы читаем кадр. Страница `0xC0` — начало оперативной памяти.

**5. Кадр без пикселей.** Для каждого из 120 столбцов мультиконтроллер хранит 16 бит: высоту стены, материал, сторону и место в текстуре. Дальше до 11 картинок по 32 бита, уже по порядку дальности. Сами рисунки лежат в UEFI-программе: мультиконтроллер говорит «враг номер 2 вот здесь, такого роста», а i3 его печатает.

**6. Два кадра по очереди.** Пока один строится, другой готов. Счётчик говорит, когда они поменялись. Читающая сторона сверяет его до и после, поэтому недостроенный кадр на экран не попадает.

**7. Чем это собрано.** clang не умеет делать код для этого процессора (Andes NDS32). Поэтому игра собирается для RISC-V, а [`src/rv2nds.py`](src/rv2nds.py) переводит текст ассемблера в NDS32. Разрешены только команды, которые исполняла родная прошивка (и ещё одно простое сравнение), и только те 16 регистров, которыми она пользуется. Каждая выданная команда разбирается обратно и проверяется.

<a id="tricks-ru"></a>

## Ухищрения

| Трудность | Что сделали |
|---|---|
| Картинке негде лежать | мультиконтроллер отдаёт список столбцов, а не точки |
| Луч на каждый из 120 столбцов слишком дорог | полный луч только на каждый четвёртый. Если соседние два попали в одну плоскую стену, столбцы между ними считаются по её плоскости. Это точный расчёт, а не догадка; у углов идёт полный луч |
| Деление медленное | таблица из 320 готовых значений для направления луча |
| Дробных чисел у процессора нет | все расстояния целые, в 1/256 клетки |
| Долгий расчёт помешал бы заряду | кадр разрезан на девять порций |
| Игрок поворачивается, пока кадр строится | взгляд замирает на весь кадр |
| Тем же окном пользуется BIOS и может его сдвинуть | после каждого байта проверяется адрес; сдвинули — читаем заново |
| Ноутбук греется | выше 90 °C игра останавливается и ждёт 80 °C |
| Клавиши перепутаны: в ноутбуке прошивка другой модели | игра смотрит на провода клавиатуры, а не на коды |

**Коды.** Набирать прямо в игре: `IDDQD` — без урона, `IDKFA` — все предохранители и фен без перегрева, `IDCLIP` — сквозь стены. Их тоже узнаёт мультиконтроллер.

<a id="repeat-ru"></a>

## Повторить самому

### Прочитайте до начала

- **Ошибка может превратить ноутбук в кирпич.** Нужны программатор и умение им пользоваться. Берите ноутбук, который не жалко.
- **Подходят только ASUS X415EA и X515EA с мультиконтроллером ITE** и только шесть версий его прошивки. На некоторых платах похожих моделей стоит мультиконтроллер другой фирмы: посмотрите на микросхему.
- **На настоящем железе проверено одно сочетание:** плата X415EA, прошивка мультиконтроллера `X515EAU.204`, клавиатура 14 дюймов. Остальные пять прошивок и клавиатура 15 дюймов проверены только в эмуляторе.
- **Прошивки ASUS здесь нет.** Вы читаете свою микросхему. Файл с сайта ASUS — обновление, а не полный образ, он не подойдёт: в нём нет настроек и серийного номера вашего ноутбука.
- Диск зашифрован BitLocker — сначала найдите ключ восстановления.

### Что понадобится

- сам ноутбук и флешка в FAT32 любого размера;
- программатор SPI-памяти на напряжение вашей микросхемы. Напряжение указано в даташите, поэтому сначала прочитайте маркировку. Микросхему на 1,8 В напряжение 3,3 В убьёт;
- [Python](https://www.python.org/downloads/) 3.10 или новее на другом компьютере. Дополнительных пакетов не нужно.

Распакуйте релиз и откройте терминал в папке `progar`.

### Шаг 1. Проба, которая только читает

Здесь ничего не прошивается. Программа смотрит, работает ли окно и правда ли на вашем ноутбуке свободна память для игры.

```
python make_usb.py probe E:\
```

`E:\` — ваша флешка. С неё ничего не удаляется: прежний загрузочный файл получает другое имя, а `python make_usb.py restore E:\` возвращает его.

В BIOS выключите Secure Boot (программа не подписана), загрузитесь с флешки и, пока бегут точки, нажимайте разные клавиши. Если подключена батарея, один раз выньте и вставьте блок питания.

![Проба на нашем ноутбуке](media/probe_ok.jpg)

| Последние строки | Что значит |
|---|---|
| `OK: the memory is free` | можно дальше |
| `STOP: this memory is used` | память занята, не прошивать |
| `STOP: the window does not work` | окно закрыто, не прошивать |

На нашем ноутбуке пробу делали без батареи.

### Шаг 2. Прочитать микросхему дважды

Блок отключён, батарея отсоединена. Прочитали, сняли прищепку, поставили, прочитали снова. Оба файла сохраните в надёжном месте: **это ваша дорога назад.**

```
python make_bios.py check read1.bin read2.bin
```

### Шаг 3. Собрать свой образ

```
python make_bios.py build read1.bin read2.bin new.bin
```

Для клавиатуры 15 дюймов добавьте `--keyboard 15`. Скрипт откажется от чтений, которые не совпали, от пустых файлов, обновлений с сайта и незнакомых прошивок. Ваши файлы он не меняет. В конце напечатает, что изменилось, и таких мест всего три:

```
    0x60008A       2 bytes  signature                                подпись
    0x601846       4 bytes  one empty instruction becomes a call     пустая команда стала вызовом
    0x616940   11660 bytes  the two games                            обе игры
```

### Шаг 4. Прошить и сверить

Запишите `new.bin`. **До включения ноутбука** прочитайте микросхему ещё раз:

```
python make_bios.py verify new.bin readback.bin
```

Если запись оборвалась, ноутбук не включайте: мультиконтроллер берёт прошивку из этой микросхемы. Запишите заново.

### Шаг 5. Играть

```
python make_usb.py game E:\
```

Загрузитесь с флешки и зажмите **P и G вместе примерно на секунду**. Потом `Enter` — PROGAR, `Tab` — WIRE.

| Клавиша | |
|---|---|
| стрелки или `W` `S` и `Q` `E` | ход и поворот |
| `A` `D` | шаг вбок |
| `Пробел` | фен |
| `Esc` | выход |

Слева сверху два числа. `PASSES` должно быть около 200: это главный цикл мультиконтроллера.

![Первый запуск на настоящем ноутбуке](media/first_start.jpg)

### Если что-то пошло не так

- **`NO GAME IN THE CONTROLLER`**: мультиконтроллер работает на старой прошивке. Полностью отключите блок и батарею, подождите минуту и попробуйте снова.
- **Всё замерло, даже кнопка питания:** выньте блок и отсоедините батарею. В эмуляторе родная прошивка сторожевой таймер не включала, так что сама микросхема может и не очнуться.
- **Ноутбук не включается:** запишите обратно своё первое чтение.
- **Вернуть как было:** то же самое, записать первое чтение. Пока не зажаты P и G, игра спит.

<a id="port-ru"></a>

## Другая прошивка или своя игра

От незнакомой прошивки скрипты отказываются нарочно. Чуть-чуть неверный адрес не роняет систему, он тихо портит данные батареи. Чтобы добавить версию, проверьте по порядку:

1. метка из 16 байт стоит по `0x80`, и её CRC-16 сходится (`signature()` в [`make_bios.py`](make_bios.py));
2. в главном цикле есть пустые команды `40000009`, и регистры в этом месте свободны;
3. хвост образа с `0x18040` состоит из `FF`;
4. ни одна команда и ни один указатель в образе не ссылаются на `0x809B0–0x80BFF` и `0x80D2C–0x80DFF`, и в эмуляторе прошивка их не читает и не пишет. Обнуление памяти при старте не в счёт;
5. карта нажатых клавиш лежит по `0x8006D`, по байту на линию клавиатуры;
6. с игрой слова заряднику, батарее и датчику такие же, как без неё;
7. и только потом проба на самом ноутбуке.

Своя игра: меняйте [`src/progar.c`](src/progar.c) (мир) и [`src/draw.h`](src/draw.h) (картинки), собирайте через [`src/build.py`](src/build.py). [`src/fuzz.c`](src/fuzz.c) миллионы проходов жмёт случайные клавиши и останавливается при любом выходе за границу массива.

| Файл | Что это |
|---|---|
| `make_bios.py`, `make_usb.py` | два скрипта из инструкции |
| `payload/games.json` | собранные игры, только наш код |
| `usb/probe`, `usb/game` | две готовые UEFI-программы |
| `src/progar.c`, `src/frame.h` | обе игры; формат кадра |
| `src/screen_uefi.c`, `src/draw.h`, `src/server_tan.h` | то, что делает Core i3 |
| `src/probe_uefi.c` | проба, которая только читает |
| `src/rv2nds.py`, `src/build.py`, `src/fuzz.c` | переводчик, сборка, случайная проверка |

<a id="proof-ru"></a>

## Что доказано, а что нет

**На настоящем ноутбуке, 31 декабря 2026 года:**

- окно работает: по `0x80400` видно слово `ASUS`, прошивка хранит его именно там;
- отведённая память свободна: за полминуты изменилось 0 из 804 байт (без батареи);
- мультиконтроллер принял нашу подпись, ноутбук включается как раньше;
- PROGAR идёт 13–16 кадров в секунду, главный цикл — около 200 проходов;
- во время игры ноутбук работал от батареи, а когда подключили блок, начался заряд.

**Только в эмуляторе:**

- код для мультиконтроллера и тот же исходник, собранный для ПК, после каждого прохода дают одинаковые байты, в пяти видах игры;
- на всех шести прошивках обмен с зарядником, батареей и датчиком температуры с игрой такой же, как без неё;
- бот проходит уровень одними клавишами;
- 16 миллионов проходов со случайными клавишами: ни одного выхода за пределы памяти игры.

**Не проверено:** WIRE и коды на настоящем ноутбуке; пауза выше 90 °C; поведение вентилятора; долгая игра; любой другой ноутбук. После своей прошивки мы микросхему не перечитали, хотя шаг 4 просит вас это сделать.

<a id="mistakes-ru"></a>

## Наши ошибки, чтобы вы их не повторяли

- **Первая карта памяти была неверной.** Прогон на 13 секунд показал две свободные дырки. Одна из них принадлежала данным батареи и таблицам прошивки. Нашла это вторая модель, Astra: она читала код, а не наблюдала за ним.
- **«64 КБ памяти» из первого чата с Gemini Neon не подтвердились.** Прошивка ведёт себя так, будто их 6, и мы рассчитывали на 6.
- **Картинка рвалась бы на каждом повороте.** Взгляд менялся посреди кадра. Случайные клавиши с проверкой памяти нашли это за секунду.
- **Враги не видели игрока из-за угла,** потому что шаг луча округлялся.
- **Двое из десяти врагов не появлялись:** места хватало на восьмерых.
- **Проба могла соврать.** При закрытом окне она показала бы «изменено 0 байт». Теперь пишет STOP.
- **Проверка, которая проходит вхолостую:** для клавиатуры 15 дюймов случайные клавиши были от 14-дюймовой, и игра даже не включалась. Выдали счётчики.

<a id="time-ru"></a>

## Хронология: около шестнадцати часов

| Когда | Что |
|---|---|
| 30 декабря, около 18:00 | владелец спрашивает, не сможет ли современный ИИ сам симулировать схемы |
| около 18:45 | три модели написали три эмулятора мультиконтроллера |
| ночь | логический анализатор на живой плате подтверждает предсказания |
| 31 декабря, 08:32 | «попробуй создать микро дум» |
| 09:34 | проба на ноутбуке: OK |
| **09:55** | **первый запуск PROGAR** |
| 10:01 | видео |

От первой мысли о симуляции до шутера внутри мультиконтроллера прошло около шестнадцати часов, а на саму игру ушло меньше полутора. Ноутбук, пайка, прошивка и решения — владельца. Что сделала какая модель — [вверху страницы](#ai-ru).

**Откуда взялась идея.** Владелец попросил **Gemini Neon** подкинуть идей, как обойтись без внешних устройств, одним ноутбуком и его родным экраном. До пикселей у мультиконтроллера проводов нет, так что сам он мог бы разве что мигать подсветкой азбукой Морзе. Была ещё мысль играть музыку на дросселях платы. И тогда Neon предложила то, что стало PROGAR: пусть всю игру считает мультиконтроллер, а могучий Core i3 смиренно рисует, что ему скажут.

<a id="guest-ru"></a>

## Кто эта девушка в углу

**Сервер-тян пришла в гости отсюда: [zhelezo-os](https://github.com/Rom1ko315/zhelezo-os).** Она заблудилась и забрела из соседнего репозитория.

**Сервер-тян (имя, внешность, рисунки) — персонаж [Rom1ko315](https://github.com/Rom1ko315), владельца обоих проектов.** Создана с помощью ИИ: её для владельца нарисовал Claude. Её можно брать и переделывать по лицензии [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ru): укажите, чей это персонаж, и отметьте свои изменения.

![Меню с Сервер-тян](media/menu.jpg)

<a id="risk-ru"></a>

## Права и риски

- Прошивка принадлежит ASUS и ITE, здесь её нет. В образе, который вы соберёте, она есть, поэтому **не выкладывайте этот образ**. В нём ещё и серийный номер вашего ноутбука.
- Код под [лицензией MIT](../LICENSE). Сервер-тян — персонаж [Rom1ko315](https://github.com/Rom1ko315), создана с помощью ИИ; MIT на неё не распространяется, у неё своя лицензия, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ru).
- PROGAR не связан с id Software, ASUS, ITE и Intel. Названия упомянуты только для объяснения.
- Всё это вы делаете на свой риск. Обновление BIOS может стереть игру или не установиться: мы не пробовали.
