<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Micro Claude OS: a menu, a shooter and a benchmark inside a laptop's keyboard controller

**🇬🇧 English** · [🇷🇺 Русский](#ru)

> # ⚠️ None of this runs on the Core i3.
> ## A boot splash, a menu and several apps run on the embedded controller — the small ITE IT5125 chip that normally reads the keyboard and charges the battery. The Core i3 is only a cable to the screen.
>
> ## And the laptop keeps working completely normally while it does.

On 1 January 2027 a combined image we call **Micro Claude OS** started on a real ASUS X415EA. It lives in the empty tail of the controller's firmware: a boot splash, a text menu, and apps you pick with a key — the [**PROGAR**](../progar/README.md) shooter, the **WIRE** game, a **Dhrystone** benchmark, a Morse blinker on the power LED, and a tiny shell. The controller calculates everything; the Core i3 only draws what it is told, 296 bytes at a time, through the same port window the BIOS uses to read the battery.

It is the same trick as [PROGAR](../progar/README.md), grown into a small system with a launcher. Read that page first if you have not: it explains the chip, the window, the signature, and the RISC-V → NDS32 translator. This page is about the combined image, the two on-screen numbers, the benchmark and how to repeat it.

**On this page:** [the laptop is still a laptop](#normal-en) · [what is inside](#inside-en) · [the two numbers on screen](#numbers-en) · [the benchmark](#bench-en) · [the message at the end](#message-en) · [the tricky parts](#magic-en) · [**repeat it yourself**](#repeat-en) · [keep a BIOS update from wiping it](#protect-en) · [what is proven](#proof-en) · [rights and risks](#risk-en)

---

<a id="normal-en"></a>

## The laptop is still a laptop

This is the part the owner cares about most: **while the demo sits in the chip, the machine works exactly as before.** The keyboard types, the battery charges, the lid and the power button behave normally. The demo is asleep until you boot the USB stick and hold **P and G** together; it wakes, and **Esc** puts it back to sleep.

How that is possible, stated plainly and without overstating it:

- **It does not replace the firmware.** The factory firmware is untouched except for three small things: one empty instruction (`nop`) in the main loop becomes a call, two signature bytes are recomputed, and the previously empty tail of the image is filled with our code. Everything the controller did before, it still does.
- **It is dormant until P+G is held.** The controller scans its own keys, so holding **P and G** together for about a second is what wakes the demo; `Esc`, or five minutes with no keys, puts it back to sleep. The USB stick does not start it — the stick's program only *draws* what the controller computes. Without the stick you could still wake the controller with P+G, but there would be nothing to show it.
- **The factory work goes on underneath.** In [the emulator of this repository](../README.md) the exchange with the charger, the battery and the temperature sensor is byte-for-byte the same with the demo present and without it, on the firmware the demo was built on. On the real laptop the owner saw charging and the keyboard keep working during the demo.
- **Sleep and long sessions:** the owner reports the machine sleeps and resumes as usual. We have not tested sleep or hours of play ourselves — treat it as the owner's observation, to be confirmed.

So "does not touch the firmware" would be too strong. The honest version: **it adds itself to the empty space and changes three small things, and the controller keeps doing its real job.**

<a id="inside-en"></a>

## What is inside

A boot splash, then a menu, then the app you choose:

| App | Key | What it is |
|---|---|---|
| **PROGAR** | `Enter` | the first-person shooter ([its own page](../progar/README.md)) |
| **WIRE** | `Tab` | a wire that grows and must not touch itself |
| **Dhrystone** | `D` | the benchmark: the controller runs it, the Core i3 holds the stopwatch ([results](../docs/DHRYSTONE.md)) |
| **Shell** | `C` | a tiny text console: `info`, `mem`, `help`, and a few more |
| **Morse** | `M` | the power LED blinks a message in Morse code |

These keys work from the menu (the title screen). `Esc` leaves the demo; inside the shell, type `menu` to return to the launcher. All of it is our own code, 17 638 bytes, in the ~33 KB of empty flash at the end of the controller image, sharing the ~800 bytes of free RAM that PROGAR found. The menu, the text font and a few strings live in the chip; every picture is drawn by the Core i3 from a short description.

**Confirmed on the real laptop on 1 January 2027** (the owner flashed it and tried it): the boot splash, the menu, PROGAR with its on-screen numbers, WIRE, the shell commands `info`, `mem` and `help`, and the Dhrystone benchmark.

**Tried in the emulator only, not yet on hardware:** the Morse blinker, the victory screen, the other shell commands, and the PROGAR cheats.

<a id="numbers-en"></a>

## The two numbers on the screen, and why they differ

In PROGAR the top-left corner shows two counters:

```
DRAW 11 FPS    CONTROL ~208 FPS
```

They measure two different things, and the gap between them is the clearest window into how this works.

- **`DRAW` (about 10–11 frames per second)** is how many finished pictures reach the screen each second. Each frame is a whole cast of rays; the controller does not do it in one go, it spreads the work across many passes of its main loop. So finished pictures are few.
- **`CONTROL ~208 FPS`** is how many times a second the controller *reacts*: its main loop — which reads the keyboard straight from the wires and steps the game — runs about **200 times a second**. The tilde `~` is there on purpose: this is not frames, it is passes, and it is read off a counter that advances in steps of 16, so you will see **192, 208 or 224**, not a smooth number. We label it `FPS` only to sit beside `DRAW`; it is really the control rate.

**Why the controls feel instant even though the picture is slow.** The key you press and the picture you see travel different paths. The ITE chip *is* the keyboard controller: it scans the key matrix itself, with no USB, no operating system, no Core i3 in the way. A keystroke is noticed within one loop pass — about 5 ms if you compute it from 200 passes a second (we did not measure the latency directly). The picture, on the other hand, is cast ray by ray and then shipped 296 bytes at a time to the i3, which is slow. On an ordinary PC a keystroke goes the long way — USB polling, the OS input stack, then v-sync — so it is actually *less* immediate than here. That contrast is the whole point of showing two numbers: responsiveness and frame rate are not the same thing.

We did not change how these numbers are counted — only their labels and layout. The counting is PROGAR's own: the main loop bumps a beat every 16 passes, and the i3 turns the difference over one second into the control rate.

<a id="bench-en"></a>

## The benchmark: how fast is a keyboard controller, really?

The owner, in the video, calls the controller "about a 486". So we measured it, with the classic **Dhrystone 2.1**, on the real chip and on the laptop's own Core i3. The short answer: **it is not a 486 — it is closer to a 386.** The full numbers, the method and the honest caveats are on a page of their own:

### → [docs/DHRYSTONE.md — ITE vs 386 vs 486 vs Core i3](../docs/DHRYSTONE.md)

In one line: the ITE measured about **4.2 DMIPS**, the Core i3-1115G4 on one core about **17 840 DMIPS** — roughly **4 200 times** faster. A 486DX-40 (~20 DMIPS) is several times faster than the ITE; a 386DX-40 without optimisation (~4.5 DMIPS) is right where the ITE lands.

<a id="message-en"></a>

## The message at the end, and a note for the curious

Finish PROGAR and the Core i3 draws a closing screen. The text, word for word from the source:

```
NOTHING HERE WAS MADE FOR THIS.
IT RAN ANYWAY.
THE ONLY LIMITS WERE IN YOUR HEAD.

one repairer and a few machines that think,
in a single day.
thank you - to the neural networks that
made the impossible feel simple.
```

**For people who take things apart:** the same message is also stored as a plain ASCII string in two places — inside the Core i3's UEFI program, and in the tail of the controller blob. Run `strings` over either the `.EFI` file or a dump of the chip and it is there to find. The victory screen itself has only been seen in the emulator so far.

<a id="magic-en"></a>

## The tricky parts (the "black magic")

The hard bits, stated as facts:

- **No compiler for this processor.** clang cannot target the Andes NDS32 core. So the code is compiled for RISC-V, and a translator (`../progar/src/rv2nds.py`) rewrites it into NDS32. Only instructions seen running in the factory firmware are allowed; each one that comes out is decoded back and checked against that list.
- **Tiny budget.** About 800 bytes of free RAM and about 33 KB of empty flash. The whole system — menu, two games, benchmark, Morse, shell — is 17 638 bytes and shares that RAM; the game and the benchmark take turns in the same memory.
- **The controller computes, the i3 only draws.** The raycaster runs inside the keyboard controller; the Core i3 receives a 296-byte description of a frame and stamps the pixels. Close the i3 program and the logic keeps running, there is just nobody to show it.
- **It is a keyboard controller, so it scans keys itself.** The main loop runs about 200 times a second and reads the key matrix straight from the chip's own register — no USB, no OS. That is why the controls feel instant (about 5 ms, computed from 200 Hz) while the picture is slow.
- **Flash writes are closed by SMM.** On these laptops the BIOS control register locks the flash while Windows runs, so the image is written with a **programmer**, not from the operating system. This is a fact about the platform, not a trick. The chip also carries RPMC, so treat the flash gently.
- **Morse without a speaker.** The only output the controller has on its own is the power LED (GPIO port A, line 0). Morse is blinked there with a read-modify-write so the factory firmware's use of the same port is not disturbed.
- **The real chip was faster than the cautious estimate.** The emulator predicted about 2 million instructions per second from the bus; the real chip managed about 5 million in the tight test loop (a cache and a short loop help).
- **Fragile spots found in review, and fixed:** a key-drain loop that could spin forever on a stuck key is now bounded; a frame could be read while half-built, so the reader checks a counter before and after and never shows a torn frame.

<a id="repeat-en"></a>

## Repeat it yourself

**Read [the PROGAR warnings](../progar/README.md#repeat-en) first** — a mistake can brick the laptop, you need a programmer, and only the combination below was run on hardware. Everything there applies.

- **Only the ASUS X415EA with controller firmware `X415EA.307` and a 14-inch keyboard was run on hardware** for the combined demo. The builder here accepts that one firmware only; PROGAR alone ([`../progar`](../progar)) supports six versions.
- **There is no ASUS firmware here.** You read your own chip. A file from the ASUS website is an update, not a full dump, and will not do.
- **If the disk is encrypted with BitLocker, find the recovery key before you flash.**

You need the laptop, a FAT32 USB stick, a programmer for SPI flash at the voltage of your chip (read the marking — a 1.8 V chip dies from 3.3 V), and [Python](https://www.python.org/downloads/) 3.10+ on another computer. Unpack the repository.

**Step 1 — the read-only test (from PROGAR).** Nothing is flashed. It checks that the port window works and the memory is free on your laptop:

```
cd progar
python make_usb.py probe E:\
```

Boot the stick with Secure Boot off, press keys while the dots run. `OK: the memory is free` means go on; any `STOP` means do not flash.

**Step 2 — read your chip twice.** Adapter unplugged, battery disconnected. Read, take the clip off, put it on, read again. **Keep both files: this is your way back.**

```
cd ../demo
python make_bios.py check read1.bin read2.bin
```

**Step 3 — build your own image.** Replace `read1.bin`/`read2.bin` with your own reads:

```
python make_bios.py build read1.bin read2.bin new.bin
```

The script refuses reads that differ, empty files, website updates and any firmware other than `X415EA.307`. It never changes your files and never overwrites `new.bin`. It prints the three places that change — signature, one instruction, and our code in the empty tail.

**Step 4 — flash and compare.** Write `new.bin`, then **before powering the laptop** read the chip back:

```
python make_bios.py verify new.bin readback.bin
```

If the write was interrupted, do not switch the laptop on — write again.

**Step 5 — run it.**

```
python make_usb.py demo E:\
```

Boot the stick and hold **P and G** together for about a second. The menu appears; pick an app with the keys in the table above. `Esc` leaves the demo; the laptop is as before.

**Rebuild from source (optional).** The ready blob and `.EFI` are in the repository. To rebuild them, install the compiler (`python -m pip install ziglang==0.17.1`) and run `python build_demo.py`; `python emu.py` runs the benchmark in the controller emulator and checks the blob against the flashed fingerprint.

<a id="protect-en"></a>

## Keep a BIOS update from wiping it

A BIOS update can rewrite the whole chip, including the controller tail where the demo lives, and remove it. Windows Update can install a UEFI/BIOS update on its own. To keep the demo, block that one update in Windows with a registry policy — the safe, reversible way. **Do not edit the firmware's own version table to refuse updates:** the X415EA/X515EA family shows signs of Boot Guard, and a patched BIOS may not start. Do not connect the laptop to the internet until the policy is set.

**1. Find the firmware's hardware ID.** Device Manager → *Firmware* → *System Firmware* → double-click → *Details* tab → *Hardware Ids*. You will see a line like `UEFI\RES_{xxxxxxxx-xxxx-…}` (possibly with `&REV_…`; take the part **without** `&REV_…`).

**2. Deny the install of that "device."** In an elevated PowerShell, with your own `UEFI\RES_{…}`:

```powershell
$k='HKLM:\SOFTWARE\Policies\Microsoft\Windows\DeviceInstall\Restrictions'
New-Item "$k\DenyDeviceIDs" -Force | Out-Null
New-ItemProperty $k DenyDeviceIDs -Value 1 -PropertyType DWord -Force
New-ItemProperty $k DenyDeviceIDsRetroactive -Value 0 -PropertyType DWord -Force
New-ItemProperty "$k\DenyDeviceIDs" 1 -Value 'UEFI\RES_{YOUR-ID-FROM-DEVICE-MANAGER}' -PropertyType String -Force
```

To undo it, delete that value. If such denies already exist, use the next free number instead of `1`.

**3. Also:** do not install MyASUS or ASUS's own utilities (they update the BIOS their own way, which this policy may not stop); keep your original dump to hand — if the BIOS updates anyway, writing it back brings the demo home; after a couple of Windows updates, check the demo is still there.

**Honest caveats:** the policy is lost on a Windows reinstall (set it again); it was not tested across firmware versions; you get no BIOS security updates while it is in place, so do not update the BIOS yourself. A manufacturer BIOS update you run by hand will still overwrite the demo — that is expected, and writing your original read back restores everything.

<a id="proof-en"></a>

## What is proven, and what is not

**On the real laptop, 1 January 2027** (the owner flashed it and tried it): the controller accepted our signature and the laptop starts as before; the boot splash, the menu, PROGAR with its two on-screen numbers (`DRAW` ~10–11, `CONTROL` ~208), WIRE, the shell commands `info`/`mem`/`help`, and the Dhrystone benchmark all ran; the keyboard and charging kept working.

**In the emulator of this repository:**

- the blob built from these sources is byte-for-byte the one that was flashed (SHA-256 `92cff88c…`), and its Dhrystone answers are all correct;
- inserting it changes only three small regions, and the controller region matches the flashed image byte-for-byte;
- the exchange with the charger, the battery and the sensor is the same with the demo and without it.

**Not checked on hardware:** the Morse blinker, the victory screen, the cheats, the other shell commands; sleep and long sessions; any other firmware version, keyboard or laptop. After flashing, the chip was not read back by us, though step 4 asks you to do it.

<a id="risk-en"></a>

## Rights and risks

- The firmware belongs to ASUS and ITE and is **not** included here. The image you build contains it, so **do not publish that image**; it also holds your laptop's serial number.
- Our code is under the [MIT license](../LICENSE). Server-tan, who appears in the menu, is a character of [Rom1ko315](https://github.com/Rom1ko315), created with the help of AI, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Micro Claude OS, PROGAR and WIRE are not connected with id Software, ASUS, ITE, Intel or Anthropic. Names are used only to explain things.
- You do this at your own risk. A BIOS update may remove the demo or refuse to install; some boards lock firmware writes and verified boot in ways that differ from this one.

---

<a id="ru"></a>

# 🇷🇺 Micro Claude OS: меню, шутер и бенчмарк внутри контроллера клавиатуры

[🇬🇧 English](#en) · **🇷🇺 Русский**

> # ⚠️ Ничего из этого не идёт на Core i3.
> ## Заставка, меню и несколько приложений работают в мультиконтроллере — маленькой микросхеме ITE IT5125, которая обычно опрашивает клавиатуру и заряжает батарею. Core i3 здесь только провод до экрана.
>
> ## И при этом ноутбук продолжает работать совершенно обычно.

1 января 2027 года объединённый образ, который мы назвали **Micro Claude OS**, запустился на настоящем ASUS X415EA. Он живёт в пустом хвосте прошивки мультиконтроллера: заставка, текстовое меню и приложения, которые выбираются клавишей, — шутер [**PROGAR**](../progar/README.md#ru), игра **WIRE**, бенчмарк **Dhrystone**, мигалка азбукой Морзе на светодиоде питания и крохотная командная строка. Всё считает мультиконтроллер; Core i3 лишь рисует, что ему скажут, по 296 байт за раз, через то же окно портов, которым BIOS читает заряд батареи.

Это тот же трюк, что в [PROGAR](../progar/README.md#ru), выросший в маленькую систему с меню. Если не читали ту страницу — начните с неё: там про саму микросхему, окно, подпись и переводчик RISC-V → NDS32. Эта страница — про объединённый образ, два числа на экране, бенчмарк и как это повторить.

**На этой странице:** [ноутбук остаётся ноутбуком](#normal-ru) · [что внутри](#inside-ru) · [два числа на экране](#numbers-ru) · [бенчмарк](#bench-ru) · [послание в конце](#message-ru) · [самое хитрое](#magic-ru) · [**повторить самому**](#repeat-ru) · [как уберечь от обновления BIOS](#protect-ru) · [что доказано](#proof-ru) · [права и риски](#risk-ru)

---

<a id="normal-ru"></a>

## Ноутбук остаётся ноутбуком

Это то, что владельцу важнее всего: **пока демо лежит в микросхеме, машина работает ровно как раньше.** Клавиатура печатает, батарея заряжается, крышка и кнопка питания ведут себя как обычно. Демо спит, пока вы не загрузитесь с флешки и не зажмёте **P и G** вместе; оно просыпается, а **Esc** снова его усыпляет.

Почему так, честно и без преувеличений:

- **Оно не заменяет прошивку.** Родная прошивка не тронута, кроме трёх мелочей: одна пустая команда (`nop`) в главном цикле стала вызовом, два байта подписи пересчитаны, а прежде пустой хвост образа заполнен нашим кодом. Всё, что мультиконтроллер делал раньше, он делает и теперь.
- **Оно спит, пока не зажмёшь P+G.** Мультиконтроллер сам сканирует свои клавиши, поэтому будит демо именно зажатие **P и G** вместе примерно на секунду; `Esc` или пять минут без клавиш снова его усыпляют. Флешка демо не запускает — её программа только *рисует* то, что считает мультиконтроллер. Без флешки мультиконтроллер по P+G тоже проснётся, но показать его будет некому.
- **Родная работа идёт под спудом.** В [эмуляторе из этого репозитория](../README.md#ru) обмен с зарядником, батареей и датчиком температуры с демо и без него байт в байт одинаков — на той прошивке, на которой демо собрано. На живом ноутбуке владелец видел, что во время демо продолжают работать заряд и клавиатура.
- **Сон и долгая работа:** владелец сообщает, что машина засыпает и просыпается как обычно. Сами мы сон и долгую игру не проверяли — это наблюдение владельца, его надо подтвердить.

Так что «не трогает прошивку» было бы слишком сильно. Честная формулировка: **оно добавляет себя в пустое место и меняет три мелочи, а мультиконтроллер продолжает делать свою настоящую работу.**

<a id="inside-ru"></a>

## Что внутри

Заставка, потом меню, потом выбранное приложение:

| Приложение | Клавиша | Что это |
|---|---|---|
| **PROGAR** | `Enter` | шутер от первого лица ([своя страница](../progar/README.md#ru)) |
| **WIRE** | `Tab` | провод растёт и не должен коснуться себя |
| **Dhrystone** | `D` | бенчмарк: считает мультиконтроллер, секундомер держит Core i3 ([результаты](../docs/DHRYSTONE.md#ru)) |
| **Shell** | `C` | крохотная консоль: `info`, `mem`, `help` и ещё несколько |
| **Морзе** | `M` | светодиод питания мигает послание азбукой Морзе |

Эти клавиши работают из меню (с заставки). `Esc` выходит из демо; в самой консоли команда `menu` возвращает в меню. Всё это — наш собственный код, 17 638 байт, в ~33 КБ пустого флеша в конце образа мультиконтроллера, в тех же ~800 байтах свободного ОЗУ, что нашёл PROGAR. Меню, шрифт и несколько строк лежат в микросхеме; каждую картинку рисует Core i3 по короткому описанию.

**Подтверждено на настоящем ноутбуке 1 января 2027** (владелец прошил и попробовал): заставка, меню, PROGAR с числами на экране, WIRE, команды shell `info`, `mem` и `help`, бенчмарк Dhrystone.

**Пробовали только в эмуляторе, на железе пока нет:** мигалку Морзе, победный экран, остальные команды shell и коды PROGAR.

<a id="numbers-ru"></a>

## Два числа на экране и почему они разные

В PROGAR слева сверху два счётчика:

```
DRAW 11 FPS    CONTROL ~208 FPS
```

Они мерят разное, и зазор между ними — самое наглядное окно в устройство всего этого.

- **`DRAW` (примерно 10–11 кадров в секунду)** — сколько готовых картинок в секунду попадает на экран. Каждый кадр — это полный набор лучей; мультиконтроллер делает его не за раз, а размазывает по многим проходам главного цикла. Поэтому готовых картинок мало.
- **`CONTROL ~208 FPS`** — сколько раз в секунду мультиконтроллер *реагирует*: его главный цикл, который читает клавиатуру прямо с проводов и шагает игру, идёт около **200 раз в секунду**. Тильда `~` стоит нарочно: это не кадры, это проходы, и число снимается со счётчика, который растёт шагами по 16, так что вы увидите **192, 208 или 224**, а не плавное значение. `FPS` мы пишем только чтобы стояло рядом с `DRAW`; на самом деле это частота управления.

**Почему управление кажется мгновенным при медленной картинке.** Нажатая клавиша и увиденная картинка идут разными путями. Микросхема ITE *и есть* контроллер клавиатуры: она сканирует матрицу сама, без USB, без операционной системы, без Core i3 на пути. Нажатие замечается за один проход цикла — около 5 мс, если посчитать от 200 проходов в секунду (саму задержку мы не мерили). А картинка бросается луч за лучом и потом отправляется по 296 байт в i3, и это медленно. На обычном ПК нажатие идёт длинным путём — опрос USB, стек ввода ОС, потом v-sync — и выходит даже *менее* мгновенным, чем здесь. В этом весь смысл двух чисел: отзывчивость и частота кадров — не одно и то же.

Как эти числа считаются, мы не меняли — только подписи и расположение. Подсчёт — собственный у PROGAR: главный цикл отмечает такт каждые 16 проходов, а i3 превращает разницу за секунду в частоту управления.

<a id="bench-ru"></a>

## Бенчмарк: насколько быстр контроллер клавиатуры на самом деле?

Владелец на видео называет мультиконтроллер «примерно 486-м». Мы измерили — классическим **Dhrystone 2.1**, на настоящей микросхеме и на родном Core i3 этого же ноутбука. Коротко: **это не 486, а скорее 386.** Полные числа, метод и честные оговорки — на отдельной странице:

### → [docs/DHRYSTONE.md — ITE против 386, 486 и Core i3](../docs/DHRYSTONE.md#ru)

В одну строку: ITE намерил около **4,2 DMIPS**, Core i3-1115G4 на одном ядре около **17 840 DMIPS** — примерно в **4 200 раз** быстрее. 486DX-40 (~20 DMIPS) в несколько раз быстрее ITE; 386DX-40 без оптимизации (~4,5 DMIPS) — как раз туда ITE и попадает.

<a id="message-ru"></a>

## Послание в конце и находка для любопытных

Пройдите PROGAR — и Core i3 рисует финальный экран. Текст, слово в слово из исходника (он на английском):

```
NOTHING HERE WAS MADE FOR THIS.
IT RAN ANYWAY.
THE ONLY LIMITS WERE IN YOUR HEAD.

one repairer and a few machines that think,
in a single day.
thank you - to the neural networks that
made the impossible feel simple.
```

**Для тех, кто любит копаться:** то же послание лежит ещё и простой ASCII-строкой в двух местах — внутри UEFI-программы Core i3 и в хвосте блоба мультиконтроллера. Запустите `strings` по файлу `.EFI` или по дампу микросхемы — и оно найдётся. Сам победный экран мы пока видели только в эмуляторе.

<a id="magic-ru"></a>

## Самое хитрое («чёрная магия»)

Трудные места, как факты:

- **Компилятора для этого процессора нет.** clang не умеет целиться в ядро Andes NDS32. Поэтому код собирается для RISC-V, а переводчик (`../progar/src/rv2nds.py`) переписывает его в NDS32. Разрешены только команды, которые исполняла родная прошивка; каждая выданная разбирается обратно и сверяется с этим списком.
- **Крохотный бюджет.** Около 800 байт свободного ОЗУ и около 33 КБ пустого флеша. Вся система — меню, две игры, бенчмарк, Морзе, консоль — это 17 638 байт, и она делит это ОЗУ; игра и бенчмарк работают в одной памяти по очереди.
- **Считает мультиконтроллер, i3 только рисует.** Бросание лучей идёт внутри контроллера клавиатуры; Core i3 получает описание кадра в 296 байт и печатает точки. Закройте программу i3 — логика продолжит работать, просто показать её будет некому.
- **Это контроллер клавиатуры, и клавиши он сканирует сам.** Главный цикл идёт около 200 раз в секунду и читает матрицу прямо из регистра самой микросхемы — без USB, без ОС. Поэтому управление кажется мгновенным (около 5 мс, если посчитать от 200 Гц), а картинка медленная.
- **Запись флеша закрыта SMM.** На этих ноутбуках регистр управления BIOS запирает флеш, пока работает Windows, поэтому образ пишется **программатором**, а не из операционной системы. Это факт о платформе, а не трюк. На микросхеме ещё есть RPMC, так что флешку берегите.
- **Морзе без динамика.** Единственный выход, который есть у мультиконтроллера сам по себе, — светодиод питания (порт A, линия 0). Морзе мигается там через read-modify-write, чтобы не спорить с тем, как тот же порт использует родная прошивка.
- **Настоящая микросхема оказалась быстрее осторожной оценки.** Эмулятор предсказывал около 2 млн команд в секунду по шине; настоящая в плотном цикле теста выдала около 5 млн (кеш и короткий цикл помогают).
- **Хрупкие места, найденные на ревью и починенные:** цикл очистки клавиш, который мог крутиться вечно на залипшей клавише, теперь ограничен; кадр можно было прочитать недостроенным, поэтому читающая сторона сверяет счётчик до и после и рваный кадр не показывает.

<a id="repeat-ru"></a>

## Повторить самому

**Сначала прочитайте [предупреждения PROGAR](../progar/README.md#repeat-ru)** — ошибка может превратить ноутбук в кирпич, нужен программатор, и на железе проверено только сочетание ниже. Всё оттуда в силе.

- **На железе объединённое демо запускалось только** на ASUS X415EA с прошивкой мультиконтроллера `X415EA.307` и 14-дюймовой клавиатурой. Сборщик здесь принимает только эту прошивку; один PROGAR ([`../progar`](../progar)) поддерживает шесть версий.
- **Прошивки ASUS здесь нет.** Вы читаете свою микросхему. Файл с сайта ASUS — обновление, а не полный дамп, он не подойдёт.
- **Если диск зашифрован BitLocker, найдите ключ восстановления до прошивки.**

Нужны ноутбук, флешка FAT32, программатор SPI-памяти на напряжение вашей микросхемы (прочитайте маркировку — микросхему на 1,8 В убьёт 3,3 В) и [Python](https://www.python.org/downloads/) 3.10+ на другом компьютере. Распакуйте репозиторий.

**Шаг 1 — проба только на чтение (из PROGAR).** Ничего не прошивается. Проверяет, что окно портов работает и память на вашем ноутбуке свободна:

```
cd progar
python make_usb.py probe E:\
```

Загрузитесь с флешки с выключенным Secure Boot, жмите клавиши, пока бегут точки. `OK: the memory is free` — можно дальше; любой `STOP` — не прошивать.

**Шаг 2 — прочитать микросхему дважды.** Блок отключён, батарея отсоединена. Прочитали, сняли прищепку, поставили, прочитали снова. **Сохраните оба файла: это дорога назад.**

```
cd ../demo
python make_bios.py check read1.bin read2.bin
```

**Шаг 3 — собрать свой образ.** Замените `read1.bin`/`read2.bin` своими чтениями:

```
python make_bios.py build read1.bin read2.bin new.bin
```

Скрипт откажется от несовпавших чтений, пустых файлов, обновлений с сайта и любой прошивки, кроме `X415EA.307`. Ваши файлы он не меняет и `new.bin` не перезаписывает. Напечатает три места, которые меняются, — подпись, одну команду и наш код в пустом хвосте.

**Шаг 4 — прошить и сверить.** Запишите `new.bin`, затем **до включения ноутбука** перечитайте микросхему:

```
python make_bios.py verify new.bin readback.bin
```

Если запись оборвалась, ноутбук не включайте — запишите заново.

**Шаг 5 — запустить.**

```
python make_usb.py demo E:\
```

Загрузитесь с флешки и зажмите **P и G** вместе примерно на секунду. Появится меню; приложение выбирается клавишами из таблицы выше. `Esc` выходит из демо; ноутбук как раньше.

**Пересобрать из исходников (необязательно).** Готовый блоб и `.EFI` лежат в репозитории. Чтобы пересобрать, поставьте компилятор (`python -m pip install ziglang==0.17.1`) и запустите `python build_demo.py`; `python emu.py` гоняет бенчмарк в эмуляторе мультиконтроллера и сверяет блоб с прошитым отпечатком.

<a id="protect-ru"></a>

## Как уберечь от обновления BIOS

Обновление BIOS может переписать всю микросхему, включая хвост мультиконтроллера, где живёт демо, и стереть его. Центр обновления Windows умеет сам поставить прошивку поверх. Чтобы демо уцелело, запретите именно это обновление в Windows через реестр — безопасно и обратимо. **Не правьте собственную таблицу версий прошивки, чтобы она отказалась от обновления:** у семейства X415EA/X515EA есть следы Boot Guard, и правленый BIOS может не стартовать. К интернету не подключайтесь, пока запрет не выставлен.

**1. Узнать ИД прошивки.** Диспетчер устройств → *Встроенное ПО* → *Встроенное ПО системы* → двойной щелчок → вкладка *Сведения* → *ИД оборудования*. Там строка вида `UEFI\RES_{xxxxxxxx-xxxx-…}` (возможно с `&REV_…`; берём часть **без** `&REV_…`).

**2. Запретить установку этого «устройства».** PowerShell от администратора, подставьте свой `UEFI\RES_{…}`:

```powershell
$k='HKLM:\SOFTWARE\Policies\Microsoft\Windows\DeviceInstall\Restrictions'
New-Item "$k\DenyDeviceIDs" -Force | Out-Null
New-ItemProperty $k DenyDeviceIDs -Value 1 -PropertyType DWord -Force
New-ItemProperty $k DenyDeviceIDsRetroactive -Value 0 -PropertyType DWord -Force
New-ItemProperty "$k\DenyDeviceIDs" 1 -Value 'UEFI\RES_{ВАШ-ИД-ИЗ-ДИСПЕТЧЕРА}' -PropertyType String -Force
```

Отменить — удалить эту строку. Если такие запреты уже есть, взять следующий свободный номер вместо `1`.

**3. Ещё:** не ставьте MyASUS и фирменные утилиты ASUS (они обновляют BIOS своим путём, этот запрет их может не остановить); держите под рукой чистый дамп — если BIOS всё же обновится, запись его прищепкой вернёт демо; после пары обновлений Windows проверьте, что демо на месте.

**Честные оговорки:** запрет слетает при переустановке Windows (поставить заново); на разных прошивках способ не проверялся; обновлений безопасности BIOS при нём не будет, поэтому сам BIOS не обновляйте. Обновление от производителя, запущенное вручную, всё равно сотрёт демо — это ожидаемо, и запись вашего первого чтения возвращает всё как было.

<a id="proof-ru"></a>

## Что доказано, а что нет

**На настоящем ноутбуке, 1 января 2027** (владелец прошил и попробовал): мультиконтроллер принял нашу подпись, ноутбук стартует как раньше; заставка, меню, PROGAR с двумя числами (`DRAW` ~10–11, `CONTROL` ~208), WIRE, команды shell `info`/`mem`/`help` и бенчмарк Dhrystone — всё запустилось; клавиатура и заряд продолжали работать.

**В эмуляторе из этого репозитория:**

- блоб, собранный из этих исходников, байт в байт совпадает с прошитым (SHA-256 `92cff88c…`), и ответы его Dhrystone все верны;
- вставка меняет только три небольшие области, и область мультиконтроллера совпадает с прошитым образом байт в байт;
- обмен с зарядником, батареей и датчиком с демо и без него одинаков.

**Не проверено на железе:** мигалка Морзе, победный экран, коды, остальные команды shell; сон и долгая работа; любая другая версия прошивки, клавиатура или ноутбук. После прошивки микросхему мы не перечитывали, хотя шаг 4 просит это сделать.

<a id="risk-ru"></a>

## Права и риски

- Прошивка принадлежит ASUS и ITE, здесь её **нет**. В образе, который вы соберёте, она есть, поэтому **не выкладывайте этот образ**; в нём ещё и серийный номер вашего ноутбука.
- Наш код под [лицензией MIT](../LICENSE). Сервер-тян, которая появляется в меню, — персонаж [Rom1ko315](https://github.com/Rom1ko315), создана с помощью ИИ, под [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ru).
- Micro Claude OS, PROGAR и WIRE не связаны с id Software, ASUS, ITE, Intel и Anthropic. Названия упомянуты только для объяснения.
- Всё это вы делаете на свой риск. Обновление BIOS может стереть демо или не установиться; на некоторых платах запись прошивки и доверенная загрузка заперты иначе, чем здесь.
