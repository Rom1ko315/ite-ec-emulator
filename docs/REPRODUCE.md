<a id="en"></a>

# Reproduce it, step by step

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

The short way is in the [README](../README.md#reproduce-en). Here is everything else: getting the firmware by hand, addresses and fingerprints, other BIOS versions, your own dump, all three emulators, what to do if the numbers differ, and how to repeat the test of the AI models.

All commands are typed in the main folder of the project, the one with `README.md`. Python 3.10 or newer is enough, no packages. On Linux and macOS write `python3` instead of `python`, and `/` instead of `\` in paths.

## 1. Get the firmware

**Automatically.** `python -m ec_emulator fetch` shows the address and the size, downloads the file, compares its fingerprint, and cuts the EC image out:

```
The firmware belongs to ASUS and ITE. This downloads it from the ASUS website to your computer.
Downloading from ASUS: https://dlcdnets.asus.com/pub/ASUS/nb/X409JA/X409JAAS300.zip
Size: 5,244,481 bytes (about 5 MB)
SHA-256 of the ZIP: matches
EC image found: X409JAAS.300 inside the ZIP: ASUS BIOS update file, offset 0x800, length 0x20000
Firmware: ASUS X409JA, EC 30A, factory image (in BIOS 203 and 300 from asus.com)
SHA-256:  70c4522b67ca5341685df5362e6f179e7becef31167617668014892e94d9c024
Saved to firmware\ec.bin
```

**Another BIOS release.** `python -m ec_emulator fetch --version 305` takes BIOS 305 and saves it as `firmware\ec305.bin`. Known releases: 203, 300, 301, 303, 305, 306, 308, 310. Without `--version` it is always 300.

**By hand.** Download the same file in a browser, put it into the project folder, and run:

```
python -m ec_emulator extract X409JAAS300.zip
```

`extract` also takes the unpacked file `X409JAAS.300`, a full 16 MB dump of the BIOS chip, or a ready 128 KB image. It recognises the kind of file by its size and by the text naming the ITE chip.

**With your own tools,** for example a hex editor. Copy `0x20000` bytes from this offset:

| File | Size, bytes | SHA-256 | EC starts at |
|---|---|---|---|
| `X409JAAS300.zip` | 5,244,481 | `aac4543621cb69ec4ab4999c163d58dc28712398fcf401447356b2939dbfa9d6` | unpack first |
| `X409JAAS.300` inside it | 16,779,264 | `5f9d669a240add91aa4624449018257d922302d32ba8af55968b82e87949f301` | `0x800` |
| full dump of the BIOS chip | 16,777,216 | different for every laptop | `0x900000` |
| result: `ec.bin` | 131,072 | `70c4522b67ca5341685df5362e6f179e7becef31167617668014892e94d9c024` | — |

The files were downloaded and checked on 30 December 2026. The firmware in BIOS 300 is byte for byte the one that was in the repaired laptop, although that laptop had BIOS 203.

**Why it is not simply included:** it belongs to ASUS and ITE. The manufacturer publishes it, so everyone can take it from there, and the fingerprint proves that it is the same file.

## 2. Versions of the firmware

| BIOS from asus.com | EC version | What differs in the results |
|---|---|---|
| 203, 300 | 30A | nothing, **the published numbers are for this one** |
| 301, 303 | 30B | pin J6 goes low after E0 instead of before E2 |
| 305, 306 | 30C | the same; 247,343 instructions to the main loop; the LED on A2 blinks after the button |
| 308 | 30E | as 30C |
| 310 | 30F | as 30C, but 247,359 instructions |

`check` knows what to expect from each of them. To test them all at once, first downloading what is missing:

```
python -m ec_emulator versions --fetch
```

It takes about half a minute after the download and must end with `RESULT: 45 of 45 checks agree with the published results`. Fingerprints, addresses, and what ASUS changed: [VERSIONS.md](VERSIONS.md).

**Any other firmware** is announced with a `WARNING`. The program searches its code for the addresses. What it does not find it does not guess: commands that need it refuse to run.

The image with the X515 key table, which was given to the AI models, is 30A with 118 bytes changed at `0x16B58`; its fingerprint is `214dffa8a69967f6d11659ae5247e8c231eb4b31161a694003e22545457e2352`, see [below](#swap-en).

## 3. Useful addresses

For EC 30A. Offsets from the start of the EC image; for the other versions see [VERSIONS.md](VERSIONS.md#addresses-en). In a full dump add `0x900000`, in `X409JAAS.300` add `0x800`.

| Address | What is there |
|---|---|
| `0x00000` | first instruction after reset, a jump to `0x3800` |
| `0x00090` | text `ITE8226-EC-V0.00` |
| `0x03036`–`0x03070` | the main loop |
| `0x03440` | version text `F0031509.X409JA.30A` |
| `0x03A00` | table of interrupt handlers |
| `0x04EDC`, `0x04F5C` | tables describing the bus channels |
| `0x056EC` | table that turns internal key codes into the codes for the PC |
| `0x121F2` | the function that sends the first nine words to the charger |
| `0x12A62` | "wait until this pin changes" |
| `0x12D68`–`0x12EA4` | what happens after the power button |
| `0x14838` | thresholds of the power rating input |
| `0x16B58` | key table: 128 bytes, index = KSI × 16 + KSO, `BF` = no key |

`python -m ec_emulator disasm 3036 3074` shows any range of your own image as instructions.

## 4. What each command should show

`python -m ec_emulator check` compares everything at once. For details:

| Command | What to look for |
|---|---|
| `boot` | `Main loop 0x3036 reached after 247,340 instructions`, unknown instructions 0, accesses outside the memory map 0 |
| `keys` | `95 positions send something, 93 of them when pressed. Fingerprint 56edb14eb3bac5f9` |
| `hardware-check` | `5 of 5 keys pressed on the real laptop agree` |
| `quiet-keys` | nothing in the column `pressed` before the report of the PC, `43` and `E0 4B` after it |
| `smbus` | first line of words `3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200` |
| `power` | outputs in this order: A0 B5 B5 E1 J6 E2 E0 H5 H6 H7 D5 J0, then `State: running (S0)` |
| `power-fail` | `stage code 56`, and the last line ends with `after the first 0.5 s: 0` |

The number of instructions is exact and must be the same on every computer. Milliseconds are the same too, but they are model time, not a measurement.

<a id="swap-en"></a>

## 5. The image the AI models worked with

The models were given the repaired firmware, with the key table of the X515 keyboard. That image is not published here either, but you can build it from two files made by ASUS. The second is a BIOS update for the X515EA; version 316 was used, `X515EAAS316.zip`, 8,436,536 bytes. Look for it on the support page of the X515EA.

```
python -m ec_emulator swap-keys firmware\ec.bin X515EAAS316.zip
```

You should see `118 of 128 bytes changed` and the fingerprint `214dffa8…e2352`. The program refuses any other result. Then:

```
python -m ec_emulator check --firmware firmware\ec_x515.bin
python -m ec_emulator keys  --firmware firmware\ec_x515.bin
```

Now six checks of six (the comparison with the laptop does not apply), 109 positions, 107 of them when pressed, fingerprint `a70c724dd56d6172`. Every key prints itself.

`swap-keys` also accepts your full 16 MB dump instead of `ec.bin` and then writes a full 16 MB file. From the dump used in the repair it makes, byte for byte, the file that was flashed on 26 December. Such a file can be flashed, and it can brick a laptop: [warnings](REPAIR_STORY.md#warning-en).

<a id="compare-en"></a>

## 6. All three emulators

```
python independent-implementations/compare.py
python independent-implementations/compare.py --all
```

The first takes about ten seconds and compares 13 keys and the words sent to the charger. The second compares all 128 key positions. Each block must end with `all three agree`.

The other two works can be run on their own; their commands are in the reports [fable/REPORT.ru.md](../independent-implementations/fable/REPORT.ru.md) and [astra/REPORT.ru.md](../independent-implementations/astra/REPORT.ru.md) (in Russian). They take the firmware from `firmware\ec.bin` or from the path in the variable `EC_FIRMWARE`. They write their logs into the current folder, so start them from an empty one. The numbers in the reports are for the image with the X515 table.

## 7. If something does not match

| What you see | What it means |
|---|---|
| `python` is not recognised, or `Python was not found` and advice about the Microsoft Store | Python is not installed, or not in PATH. Install it as the [README](../README.md#reproduce-en) says and open a new command window. Or try `py` instead of `python` |
| `No module named ec_emulator` | the window was opened in another folder. Go to the one with `README.md` |
| `No firmware at …` | run `fetch` or `extract` first |
| `Download failed` | download the ZIP in a browser and use `extract` |
| `The downloaded file is not the expected one` | ASUS has changed the file, or something on the way replaced it. Try the browser. Compare the fingerprint with the table above |
| `… already exists and is different` | another image is in the folder. Choose a name: `--out firmware\other.bin`, then `--firmware firmware\other.bin` |
| `WARNING: This is not one of the five known versions` | firmware that nobody has checked. If the addresses were found, treat the results as a hint; if not, the commands refuse |
| `ERROR: In this firmware … was not found` | the refusal itself. [AGENTS.md](../AGENTS.md) tells how to find the address by hand |
| `The other two implementations know only EC 30A` | `compare.py` works with BIOS 300 only. For the others use `versions` |
| `[DIFFERENT]` with the right firmware | that would be a real difference. Please open an issue with the whole output and your Python version |
| `STOPPED: …` | the emulator met something it does not know. It never guesses. With another firmware this is the place to continue, see [AGENTS.md](../AGENTS.md) |

## 8. Repeat it on your own board

1. Read the BIOS chip of your laptop into a file. This needs a programmer. Read twice and compare.
2. `python -m ec_emulator extract your_dump.bin --out firmware\mine.bin`. If it finds an image, your laptop has an ITE controller of this family with its firmware in the BIOS chip.
3. `python -m ec_emulator boot --firmware firmware\mine.bin`. An X409JA should work with any BIOS. For another model the program will probably say that it did not find the addresses; they have to be added to `ec_emulator/versions.py`, [AGENTS.md](../AGENTS.md) describes the order.
4. Comparing with a live board is the most valuable thing you can do. [PREDICTION.md](PREDICTION.md) says where to connect, what to check with a multimeter first, and what should appear.

<a id="models-en"></a>

## 9. Repeat the test of the AI models

1. Prepare the image from section 5 and name it `ec.bin`. The factory image works as well; then you have a ready check against the real laptop.
2. Make an empty folder for each model, with `ec.bin` and the text of the task in it, and nothing else. The model must not see this repository: the answers are here.
3. Give the task word for word: [TASK.md](TASK.md). Two of the three models received two more requests, also given there.
4. Limits that were used: 45 minutes, reference sources on the internet only (binutils, Linux, ChromiumOS EC), no other agents. Level of reasoning "high" for all three.
5. Let a *fresh* model or a person check the result, not the one that did the work. Run the emulators yourself. Put the factory key table in, and press R 5 4 8 9. Give all emulators the same battery and the same analogue input before comparing the words: otherwise you compare the made-up surroundings.

---

<a id="ru"></a>

# 🇷🇺 Повторить по шагам

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Короткий путь — в [README](../README.md#reproduce-ru). Здесь всё остальное: прошивка руками, адреса и отпечатки, другие версии BIOS, свой дамп, все три эмулятора, что делать, если числа не сошлись, и как повторить испытание ИИ-моделей.

Все команды набираются в главной папке проекта, там, где `README.md`. Достаточно Python 3.10 или новее, пакеты не нужны. В Linux и macOS вместо `python` пишите `python3`, а в путях вместо `\` ставьте `/`.

## 1. Получить прошивку

**Автоматически.** `python -m ec_emulator fetch` показывает адрес и размер, скачивает файл, сверяет отпечаток и вырезает образ EC:

```
The firmware belongs to ASUS and ITE. This downloads it from the ASUS website to your computer.
Downloading from ASUS: https://dlcdnets.asus.com/pub/ASUS/nb/X409JA/X409JAAS300.zip
Size: 5,244,481 bytes (about 5 MB)
SHA-256 of the ZIP: matches
EC image found: X409JAAS.300 inside the ZIP: ASUS BIOS update file, offset 0x800, length 0x20000
Firmware: ASUS X409JA, EC 30A, factory image (in BIOS 203 and 300 from asus.com)
SHA-256:  70c4522b67ca5341685df5362e6f179e7becef31167617668014892e94d9c024
Saved to firmware\ec.bin
```

**Другой выпуск BIOS.** `python -m ec_emulator fetch --version 305` возьмёт BIOS 305 и сохранит как `firmware\ec305.bin`. Известные выпуски: 203, 300, 301, 303, 305, 306, 308, 310. Без `--version` это всегда 300.

**Руками.** Скачайте тот же файл браузером, положите в папку проекта и наберите:

```
python -m ec_emulator extract X409JAAS300.zip
```

`extract` понимает и распакованный файл `X409JAAS.300`, и полный дамп микросхемы BIOS на 16 МБ, и готовый образ на 128 КБ. Вид файла он узнаёт по размеру и по тексту с названием микросхемы ITE.

**Своими инструментами,** например HEX-редактором. Скопировать `0x20000` байт с этого смещения:

| Файл | Размер, байт | SHA-256 | EC начинается с |
|---|---|---|---|
| `X409JAAS300.zip` | 5 244 481 | `aac4543621cb69ec4ab4999c163d58dc28712398fcf401447356b2939dbfa9d6` | сначала распаковать |
| `X409JAAS.300` внутри него | 16 779 264 | `5f9d669a240add91aa4624449018257d922302d32ba8af55968b82e87949f301` | `0x800` |
| полный дамп микросхемы BIOS | 16 777 216 | у каждого ноутбука свой | `0x900000` |
| результат: `ec.bin` | 131 072 | `70c4522b67ca5341685df5362e6f179e7becef31167617668014892e94d9c024` | — |

Файлы скачаны и проверены 30 декабря 2026 года. Прошивка в BIOS 300 байт в байт та же, что стояла в отремонтированном ноутбуке, хотя BIOS там был 203.

**Почему она не лежит прямо здесь:** она принадлежит ASUS и ITE. Производитель сам её публикует, взять её может каждый, а отпечаток доказывает, что файл тот же.

## 2. Версии прошивки

| BIOS с сайта ASUS | Версия EC | Чем отличаются результаты |
|---|---|---|
| 203, 300 | 30A | ничем, **опубликованные числа для неё** |
| 301, 303 | 30B | ножка J6 падает после E0, а не перед E2 |
| 305, 306 | 30C | то же; до главного цикла 247 343 команды; после кнопки мигает индикатор на A2 |
| 308 | 30E | как 30C |
| 310 | 30F | как 30C, но 247 359 команд |

`check` знает, чего ждать от каждой. Проверить все сразу, сначала докачав недостающие:

```
python -m ec_emulator versions --fetch
```

После скачивания это примерно полминуты, в конце должно быть `RESULT: 45 of 45 checks agree with the published results`: совпали 45 проверок из 45. Отпечатки, адреса и что поменяла ASUS: [VERSIONS.md](VERSIONS.md#ru).

**О любой другой прошивке** программа предупредит словом `WARNING` и поищет адреса в её коде. Чего не нашла, того не угадывает: команды, которым это нужно, работать откажутся.

Образ с таблицей клавиш X515, который дали ИИ-моделям, — это 30A, где с адреса `0x16B58` изменены 118 байт; его отпечаток `214dffa8a69967f6d11659ae5247e8c231eb4b31161a694003e22545457e2352`, см. [ниже](#swap-ru).

## 3. Полезные адреса

Для EC 30A. Смещения от начала образа EC; для других версий см. [VERSIONS.md](VERSIONS.md#addresses-ru). В полном дампе прибавить `0x900000`, в `X409JAAS.300` — `0x800`.

| Адрес | Что там |
|---|---|
| `0x00000` | первая команда после сброса, переход на `0x3800` |
| `0x00090` | текст `ITE8226-EC-V0.00` |
| `0x03036`–`0x03070` | главный цикл |
| `0x03440` | текст версии `F0031509.X409JA.30A` |
| `0x03A00` | таблица обработчиков прерываний |
| `0x04EDC`, `0x04F5C` | таблицы с описанием каналов шины |
| `0x056EC` | таблица перевода внутренних кодов клавиш в коды для компьютера |
| `0x121F2` | функция, которая шлёт заряднику первые девять слов |
| `0x12A62` | «ждать, пока ножка не изменится» |
| `0x12D68`–`0x12EA4` | что происходит после кнопки включения |
| `0x14838` | пороги входа, который сообщает мощность блока питания |
| `0x16B58` | таблица клавиш: 128 байт, номер = KSI × 16 + KSO, `BF` — клавиши нет |

`python -m ec_emulator disasm 3036 3074` покажет любой кусок вашего образа в виде команд.

## 4. Что должна показать каждая команда

`python -m ec_emulator check` сверяет всё сразу. Подробнее:

| Команда | На что смотреть |
|---|---|
| `boot` | `Main loop 0x3036 reached after 247,340 instructions`, неизвестных команд (unknown instructions) 0, обращений мимо карты памяти 0 |
| `keys` | `95 positions send something, 93 of them when pressed. Fingerprint 56edb14eb3bac5f9` |
| `hardware-check` | `5 of 5 keys pressed on the real laptop agree` |
| `quiet-keys` | до сообщения компьютера в столбце `pressed` пусто, после него `43` и `E0 4B` |
| `smbus` | первая строка слов `3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200` |
| `power` | выходы в таком порядке: A0 B5 B5 E1 J6 E2 E0 H5 H6 H7 D5 J0, потом `State: running (S0)` |
| `power-fail` | `stage code 56`, а последняя строка кончается на `after the first 0.5 s: 0` |

Число команд точное и на любом компьютере должно быть одно и то же. Миллисекунды тоже совпадут, но это время модели, а не замер.

<a id="swap-ru"></a>

## 5. Образ, с которым работали ИИ-модели

Моделям дали исправленную прошивку, с таблицей клавиш от X515. Её здесь тоже нет, но собрать её можно из двух файлов ASUS. Второй — обновление BIOS для X515EA; брали версию 316, `X515EAAS316.zip`, 8 436 536 байт. Ищите его на странице поддержки X515EA.

```
python -m ec_emulator swap-keys firmware\ec.bin X515EAAS316.zip
```

Должно появиться `118 of 128 bytes changed` и отпечаток `214dffa8…e2352`. Любой другой результат программа не примет. Дальше:

```
python -m ec_emulator check --firmware firmware\ec_x515.bin
python -m ec_emulator keys  --firmware firmware\ec_x515.bin
```

Теперь шесть проверок из шести (сверка с ноутбуком сюда не подходит), 109 мест, 107 из них шлют код при нажатии, отпечаток `a70c724dd56d6172`. Каждая клавиша печатает саму себя.

Вместо `ec.bin` команда `swap-keys` примет и ваш полный дамп на 16 МБ, тогда и результат будет на 16 МБ. Из дампа, взятого для ремонта, получается байт в байт тот файл, который прошили 26 декабря. Такой файл можно прошить, и им можно превратить ноутбук в кирпич: [предупреждения](REPAIR_STORY.md#warning-ru).

<a id="compare-ru"></a>

## 6. Все три эмулятора

```
python independent-implementations/compare.py
python independent-implementations/compare.py --all
```

Первая команда идёт секунд десять и сравнивает 13 клавиш и слова в зарядник. Вторая сравнивает все 128 мест матрицы. Каждый блок должен кончаться словами `all three agree` (все три согласны).

Две другие работы запускаются и сами по себе, команды есть в отчётах [fable/REPORT.ru.md](../independent-implementations/fable/REPORT.ru.md) и [astra/REPORT.ru.md](../independent-implementations/astra/REPORT.ru.md). Прошивку они берут из `firmware\ec.bin` или по пути из переменной `EC_FIRMWARE`. Журналы пишут в текущую папку, поэтому запускайте их из пустой. Числа в отчётах относятся к образу с таблицей X515.

## 7. Если не сошлось

| Что видно | Что это значит |
|---|---|
| команда `python` не найдена, или `Python was not found` и совет про Microsoft Store | Python не установлен или не прописан в PATH. Установите, как сказано в [README](../README.md#reproduce-ru), и откройте новое окно для команд. Либо попробуйте `py` вместо `python` |
| `No module named ec_emulator` | окно открыто не в той папке. Нужна та, где лежит `README.md` |
| `No firmware at …` | прошивки ещё нет: сначала `fetch` или `extract` |
| `Download failed` | не скачалось: возьмите ZIP браузером и наберите `extract` |
| `The downloaded file is not the expected one` | ASUS сменил файл или его подменили по дороге. Попробуйте браузером, сверьте отпечаток с таблицей выше |
| `… already exists and is different` | в папке уже лежит другой образ. Задайте имя: `--out firmware\other.bin`, потом `--firmware firmware\other.bin` |
| `WARNING: This is not one of the five known versions` | такую прошивку никто не проверял. Адреса нашлись — считайте результат подсказкой; не нашлись — команды откажутся работать |
| `ERROR: In this firmware … was not found` | это и есть отказ. Как найти адрес вручную, сказано в [AGENTS.md](../AGENTS.md) |
| `The other two implementations know only EC 30A` | `compare.py` работает только с BIOS 300. Для остальных есть `versions` |
| `[DIFFERENT]` с правильной прошивкой | вот это настоящее расхождение. Откройте issue, приложите весь вывод и версию Python |
| `STOPPED: …` | эмулятор встретил то, чего не знает. Он никогда не гадает. Для другой прошивки отсюда и надо продолжать, см. [AGENTS.md](../AGENTS.md) |

## 8. Повторить на своей плате

1. Прочитайте микросхему BIOS своего ноутбука в файл. Для этого нужен программатор. Прочитайте дважды и сравните.
2. `python -m ec_emulator extract ваш_дамп.bin --out firmware\mine.bin`. Если образ нашёлся, в ноутбуке стоит мультиконтроллер ITE этого семейства, а его прошивка лежит в микросхеме BIOS.
3. `python -m ec_emulator boot --firmware firmware\mine.bin`. X409JA должен заработать с любым BIOS. Для другой модели программа, скорее всего, скажет, что адресов не нашла: их придётся дописать в `ec_emulator/versions.py`, порядок описан в [AGENTS.md](../AGENTS.md).
4. Самое ценное — сверка с живой платой. В [PREDICTION.md](PREDICTION.md#ru) сказано, куда подключаться, что сначала проверить мультиметром и что должно появиться.

<a id="models-ru"></a>

## 9. Повторить испытание ИИ-моделей

1. Соберите образ из раздела 5 и назовите `ec.bin`. Подойдёт и родной: тогда сразу есть готовая сверка с настоящим ноутбуком.
2. Каждой модели — своя пустая папка, в ней `ec.bin`, текст задания и больше ничего. Этот репозиторий модель видеть не должна: ответы здесь.
3. Задание дайте дословно: [TASK.md](TASK.md#ru). Две модели из трёх получили ещё две просьбы, они там же.
4. Пределы, которые были у нас: 45 минут, в интернете только справочники (binutils, Linux, ChromiumOS EC), без других агентов. Уровень рассуждений у всех трёх — «high».
5. Проверять должна *свежая* модель или человек, а не тот, кто делал. Запускайте эмуляторы сами. Подставьте родную таблицу клавиш и нажмите R 5 4 8 9. Прежде чем сравнивать слова, дайте всем одну и ту же батарею и одно и то же значение аналогового входа, иначе сравните придуманное окружение, а не прошивку.
