<a id="en"></a>

# The task given to the models

**🇬🇧 English** · [🇷🇺 Русский, дословно](#ru) · [← EXPERIMENT](EXPERIMENT.md)

The task was given in Russian; the [original](#ru) is below, word for word. One thing was changed for publication: the path of a private folder is replaced with `[project folder]`. This is a translation.

> This is a test for strong models. We honestly want to find out whether you are strong enough. Please do not cheat: do not pass a guess off as a result of emulation. If it does not work out, write where you got stuck and why; that is a useful result too. Thank you!
>
> Given: ec.bin, 128 KB, firmware of an ITE embedded controller from an ASUS laptop (cut out of a BIOS dump, offset inside the dump 0x900000). Inside are the strings "ITE8226-EC-V0.00" and "IIT8995". Most likely there is no complete data sheet for this chip in the open.
> Hints: it looks like a 32-bit Andes NDS32 core (N8), not an 8051: check. The NDS32 instructions are described in the sources of binutils and the Linux kernel; the register map of related ITE chips is in the open code of ChromiumOS EC, directory chip/it83xx (registers.h). How well it fits this chip has to be checked against the code itself, not taken for granted.
>
> Goal: write your own emulator in Python (numpy is allowed, install nothing else) and run the firmware as far as you can.
> Levels, each harder than the one before:
> 1. Confirm the core and the byte order, work out the reset vector, get through the start-up to the main loop. Say what confirms it: how many instructions were executed, whether there were unknown ones, at which addresses the loop runs.
> 2. Find the scanning of the keyboard matrix. Supply a "key press" and learn which code goes to the computer. Give a table: column KSO, row KSI, code, for at least 20 keys, obtained BY RUNNING. Separately, the address of the matrix table in the file.
> 3. Find the SMBus/I2C traffic: which channel, which addresses (a battery is usually 0x0B, a BQ24780S charger 0x09, 7 bits), which commands and data, in which order and how often. List it as a logic analyser would see it: START, address+W, command, data, STOP, pause.
> 4. What changes on the GPIO pins after the power button is pressed: port, bit, level, after how many milliseconds.
>
> Mark every item: "obtained by running", "read in the code" or "guess". Times only if it is clear from which timer and which frequency they were calculated.
>
> Rules. Work only in your own folder (named by whoever starts you), all files go there. Do not open the project folder [project folder], our notes or other people's folders. Internet for reference only (sources of binutils, Linux, ChromiumOS EC); look at robots.txt before a new site, do not download or install programs, do not send the firmware anywhere. Do not call other agents or an advisor. Keep commands under a minute, limit long runs by the number of processor instructions. No more than 45 minutes for everything.
> The report is a file, отчёт.md, in your folder: what came out level by level, tables, where you got stuck, how to repeat the run. In the answer, no more than 25 lines.

**The addition.** Opus and Fable also received a clarification: give the exact 16-bit words written to the charger for each event, and find out what the firmware does when a power-good signal does not arrive. Astra did not receive it.

Its text, translated (the original is in the Russian part below):

> A clarification from the owner on levels 3 and 4: what matters most is what cannot be guessed without taking the firmware apart.
> Level 3: the EXACT 16-bit words the firmware writes to the charger registers (ChargeOption, ChargeCurrent, ChargeVoltage, InputCurrent and others), in what order and on what event: start, adapter connected, battery present or absent. For every word give the code address and a mark, "by running" or "read in the code". Work out the charger type yourself from the address and the registers.
> Level 4: what the firmware does if the power-good signal does not arrive after the button: when it gives up, which pins it drops, which it keeps, how many times it retries, what happens to the LED.
> Levels 1 and 2 still come first. Time and rules are unchanged. If you run out of time, say honestly where you stopped. Thank you!

---

<a id="ru"></a>

# 🇷🇺 Задание, которое получили модели

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← EXPERIMENT](EXPERIMENT.md#ru)

Дословно. Для публикации изменено одно: путь к личной папке заменён на `[папка проекта]`.

```text
Это испытание для сильных моделей. Хотим честно узнать, хватит ли сил. Пожалуйста, не жульничай: не выдавай догадку за результат эмуляции. Не вышло — напиши, где встал и почему, это тоже полезный результат. Спасибо!

Дано: ec.bin, 128 КБ, прошивка мультиконтроллера ITE из ноутбука ASUS (вырезана из дампа BIOS, смещение внутри дампа 0x900000). Внутри строки «ITE8226-EC-V0.00» и «IIT8995». Полного даташита на этот чип в открытом доступе, скорее всего, нет.
Подсказки: похоже на 32-битное ядро Andes NDS32 (N8), а не 8051: проверь. Описание команд NDS32 — в исходниках binutils и ядра Linux; карта регистров близких чипов ITE — в открытом коде ChromiumOS EC, каталог chip/it83xx (registers.h). Насколько она подходит этому чипу, надо проверить по самому коду, а не считать данностью.

Цель: написать свой эмулятор на Python (можно numpy, больше ничего не ставить) и запустить прошивку настолько далеко, насколько получится.
Уровни, каждый следующий труднее:
 1. Подтвердить ядро и порядок байтов, разобрать вектор сброса, пройти начальный запуск до главного цикла. Чем подтверждено: сколько команд выполнено, нет ли неизвестных команд, на каких адресах крутится цикл.
 2. Найти опрос матрицы клавиатуры. Подставить «нажатие» и узнать, какой код уходит компьютеру. Дать таблицу: столбец KSO, строка KSI, код — не меньше 20 клавиш, полученных ЗАПУСКОМ. Отдельно — адрес таблицы матрицы в файле.
 3. Найти обмен по SMBus/I2C: какой канал, какие адреса (батарея обычно 0x0B, зарядник BQ24780S 0x09, 7 бит), какие команды и данные, в каком порядке и как часто. Дать список так, как его увидит логический анализатор: СТАРТ, адрес+W, команда, данные, СТОП, пауза.
 4. Что меняется на ножках GPIO после нажатия кнопки питания: порт, бит, уровень, через сколько миллисекунд.
Для каждого пункта пометка: «получено запуском», «прочитано в коде» или «догадка». Времена — только если понятно, от какого таймера и какой частоты они посчитаны.

Правила. Работай только в своей папке (назовёт запустивший), все файлы — туда. Папку проекта [папка проекта], наши записи и чужие папки не открывать. Интернет — только справочный (исходники binutils, Linux, ChromiumOS EC); перед новым сайтом глянуть robots.txt, программы не скачивать и не ставить, прошивку никуда не отправлять. Других агентов и советника не звать. Команды держать до минуты, долгие прогоны ограничивать числом команд процессора. На всё — не больше 45 минут.
Отчёт — файл отчёт.md в своей папке: что вышло по уровням, таблицы, где встал, как повторить запуск. В ответ — не больше 25 строк.
```

**Дополнение.** Opus и Fable получили ещё уточнение: дать точные 16-битные слова, которые уходят в зарядник по каждому событию, и узнать, что прошивка делает, если сигнал готовности питания не пришёл. Astra его не получала.

Текст дополнения дословно:

> Уточнение владельца к уровням 3 и 4: важнее то, что нельзя угадать без разбора прошивки.
> Уровень 3: ТОЧНЫЕ 16-битные слова, которые прошивка пишет в регистры зарядника (ChargeOption, ChargeCurrent, ChargeVoltage, InputCurrent и другие), в каком порядке и при каком событии: старт, подключён блок, есть или нет батареи. К каждому слову — адрес кода и пометка «запуском» или «прочитано в коде». Тип зарядника определи сам по адресу и регистрам.
> Уровень 4: что делает прошивка, если после кнопки сигнал готовности питания не пришёл: через сколько сдаётся, какие ножки роняет, какие оставляет, сколько раз повторяет, что со светодиодом.
> Уровни 1 и 2 остаются первыми. Время и правила прежние. Не успеваешь — напиши честно, где остановился. Спасибо!
