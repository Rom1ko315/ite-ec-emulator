<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# Photos from the laptop: Micro Claude OS running on a real ASUS X415EA

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← the demo](../demo/README.md) · [← the benchmark](DHRYSTONE.md) · [← repository](../README.md)

These were taken on 1 January 2027 on the owner's workbench. Everything on the screen is drawn by the Core i3 from a short description the ITE keyboard controller provides; the logic runs inside the controller. Photographs are cropped to the screen.

## The boot splash

![The boot splash](../demo/media/boot_splash.jpg)

"A tiny OS inside the keyboard controller. Hold P and G on the laptop." The demo sleeps until those two keys are held.

## The launcher

![The launcher menu](../demo/media/menu.jpg)

"Micro Claude OS — choose an app": Enter for PROGAR, Tab for WIRE, C for the shell, D for the Dhrystone benchmark, M for Morse. Server-tan waves from the corner.

## PROGAR, and the two numbers

![PROGAR running, DRAW 11 FPS, CONTROL ~208 FPS](../demo/media/progar_draw11.jpg)

![PROGAR running, DRAW 10 FPS, CONTROL ~208 FPS](../demo/media/progar_draw10.jpg)

`DRAW` is how many finished pictures reach the screen each second (about 10–11). `CONTROL ~208` is how many times a second the controller's main loop reacts — the key scan. [Why they differ](../demo/README.md#numbers-en).

## WIRE

![WIRE](../demo/media/wire.jpg)

A wire grows from drops of solder and must not touch itself.

## Dhrystone

![Dhrystone result: ITE 4.2 DMIPS, Core i3 17840.7 DMIPS, i3 4216 times faster](../demo/media/dhrystone.jpg)

The Core i3 ran 31 346 226 loops per second (≈17 840 DMIPS); the ITE controller 7 434 (≈4.2 DMIPS); the i3 is **4216 times faster** on this run, and the answers are all correct. [The numbers in full](DHRYSTONE.md).

## The shell

![Shell: info](../demo/media/shell_info.jpg)

`info` — the chip (ITE IT5125E-128, NDS32 core), the firmware (X415EA 305 / EC 307), and where the demo lives.

![Shell: mem](../demo/media/shell_mem.jpg)

`mem` — sixteen bytes of the controller's RAM at `0x80D2C`. The first four are our own magic, `PRGR`: this is the game's state, our code's own memory.

![Shell: help](../demo/media/shell_help.jpg)

`help` — the shell commands: `play`, `wire`, `bench`, `morse`, `mem`, `info`, `help`, `clear`, `menu`.

---

<a id="ru"></a>

# Фото с ноутбука: Micro Claude OS на настоящем ASUS X415EA

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← демо](../demo/README.md#ru) · [← бенчмарк](DHRYSTONE.md#ru) · [← репозиторий](../README.md#ru)

Сняты 1 января 2027 года на верстаке владельца. Всё на экране рисует Core i3 по короткому описанию, которое даёт мультиконтроллер клавиатуры ITE; логика считается внутри мультиконтроллера. Фотографии обрезаны по экрану.

## Заставка

![Заставка](../demo/media/boot_splash.jpg)

«Крошечная ОС внутри контроллера клавиатуры. Зажмите P и G на ноутбуке.» Демо спит, пока эти две клавиши не зажаты.

## Меню

![Меню запуска](../demo/media/menu.jpg)

«Micro Claude OS — выберите приложение»: Enter — PROGAR, Tab — WIRE, C — консоль, D — бенчмарк Dhrystone, M — Морзе. Из угла машет Сервер-тян.

## PROGAR и два числа

![PROGAR, DRAW 11 FPS, CONTROL ~208 FPS](../demo/media/progar_draw11.jpg)

![PROGAR, DRAW 10 FPS, CONTROL ~208 FPS](../demo/media/progar_draw10.jpg)

`DRAW` — сколько готовых картинок в секунду попадает на экран (около 10–11). `CONTROL ~208` — сколько раз в секунду реагирует главный цикл мультиконтроллера, опрос клавиш. [Почему они разные](../demo/README.md#numbers-ru).

## WIRE

![WIRE](../demo/media/wire.jpg)

Провод растёт от капель припоя и не должен коснуться сам себя.

## Dhrystone

![Результат Dhrystone: ITE 4,2 DMIPS, Core i3 17840,7 DMIPS, i3 в 4216 раз быстрее](../demo/media/dhrystone.jpg)

Core i3 прошёл 31 346 226 оборотов в секунду (≈17 840 DMIPS); мультиконтроллер ITE — 7 434 (≈4,2 DMIPS); i3 в этом прогоне быстрее в **4216 раз**, и ответы все верны. [Числа полностью](DHRYSTONE.md#ru).

## Консоль

![Консоль: info](../demo/media/shell_info.jpg)

`info` — микросхема (ITE IT5125E-128, ядро NDS32), прошивка (X415EA 305 / EC 307) и где живёт демо.

![Консоль: mem](../demo/media/shell_mem.jpg)

`mem` — шестнадцать байт ОЗУ мультиконтроллера по `0x80D2C`. Первые четыре — наша собственная магия `PRGR`: это состояние игры, память нашего же кода.

![Консоль: help](../demo/media/shell_help.jpg)

`help` — команды консоли: `play`, `wire`, `bench`, `morse`, `mem`, `info`, `help`, `clear`, `menu`.
