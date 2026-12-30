<a id="en"></a>

# The repair behind the project

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

How a dead ASUS X409JA came back, why its keyboard typed the wrong letters, how the key table was found inside the firmware, how the BIOS was changed so that Windows would not undo the repair, and how the wrong letters later became a test for an emulator.

The repair was done by the owner of this project: they measured, soldered and flashed. The AI agent (Claude Code) read the board files and the firmware and proposed the next step. Everything here comes from the notes made at the time. Where the notes are silent, this text says so.

> ⚠️ This is a story, not a recipe. Read the [warnings](#warning-en) before you try to repeat any of it.

## 1. A laptop that does not start

**26 December 2026.** ASUS X409JA, a board with an Intel Core i3-1005G1. The power button does nothing.

A laptop adapter gives 19 volts. They enter through a socket, pass two electronic switches (transistors), and reach the main supply line of the board. A small chip, the *charger*, opens those switches when it sees a proper adapter. For that it must lift their control pins to about 25 volts, higher than the 19 volts they pass.

The owner measured, and compared with a working board of a similar model (X415EA):

| Where | Should be | This board | Working board |
|---|---|---|---|
| power socket | 19 V | 19 V | not recorded |
| main supply line | 19 V | **3.2 V** | not recorded |
| input where the charger checks the adapter | about 2.6 V | 2.6 V | 2.6 V |
| supply of the charger chip | about 19 V | 19.5 V | not recorded |
| the charger's own 6 V | about 6 V | about 6 V | not recorded |
| control pins of the two switches | about 25 V | **3.2 V** | **25 V** |

**How the conclusion was reached:**

1. There are 19 V at the socket and not on the main line, so they are lost at the switches.
2. The line is not shorted to ground: its resistance was in megaohms.
3. 3.2 V is not "weak 19 V". A small protection circuit feeds the line with about that much while the switches are closed. So the switches are closed.
4. The charger has power and sees the adapter. It should open the switches, but their control pins stand at 3.2 V, exactly the voltage of the main line. That suggests that inside one transistor the control pin has shorted to that line.

That was only a suspicion. If the charger had been at fault, a new transistor would have changed nothing. So the advice was to check the transistor first and replace it afterwards. The owner found it broken and replaced it with one taken from the donor board. The laptop started.

**Not recorded:** which of the two transistors it was, how it was tested, and why it had failed.

**A wrong turn:** the board view that lay in the same folder as a PDF was for a different motherboard, one with an NVIDIA graphics chip. Measuring by it would have meant looking for parts that do not exist. Only the second file matched the board.

## 2. The keyboard types the wrong letters

The board had been put into the case of another model, an X515EA. Case, palm rest and keyboard were from the 15-inch laptop, the board from the 14-inch one. The connector fitted. The keyboard itself had been tested separately and was fine. But keys typed the wrong letters, and some were silent.

### Where the letters live

Under the keys there is a grid of wires: 16 columns and 8 rows on this machine. Pressing a key connects one column with one row. The keyboard does not know its letters. The embedded controller sees "column 6, row 6" and looks the crossing up in a table: this is R. A keyboard from another model has the same connector but another arrangement of keys on the grid.

So the question was where this table is stored. It was answered by comparing files, without touching the laptop:

- The BIOS chip was read into a file, a *dump*, 16 MB long. At `0x900000` there is text naming an ITE chip, `ITE8226-EC`, and the version `F0031509.X409JA.30A`. So the firmware of the controller lies in the same chip as the BIOS.
- In it there is a block of 128 bytes (16 × 8, one per crossing). Most bytes are ordinary keyboard codes, and `BF` repeats where there is no key. In the X409JA dump it starts at `0x916B58`, which is `0x16B58` from the beginning of the controller's firmware.
- The same kind of block, followed by nearly the same eight bytes, was found in dumps of the X515EA, the X515EAU and the X415EA.

| | X409JA (14") | X515EA (15") |
|---|---|---|
| Filled cells | 96 | 110 |
| Number pad | no | yes |
| Where in the dump | `0x916B58` | `0x616348` |

Not one key is in the same cell in both tables: only 10 of the 128 bytes match, and all ten mean "no key".

### Checking the idea before flashing anything

If this is really the table, the wrong letters can be calculated. For every key of the X515 keyboard: take its cell from the X515 table, and see which letter the X409JA table has in that cell. The prediction was written down first, then the owner pressed the keys:

| Key pressed | R | 5 | 4 | 8 | 9 |
|---|---|---|---|---|---|
| Predicted | G | T | Y | W | U |
| The laptop printed | G | T | Y | W | U |

Five out of five. The prediction also covered L→H, G→6, E→0, and silence for N, J, 0, Num 7 and Num 9. Those were not pressed.

### Why changing 128 bytes was enough

- Everything else in the controller's firmware belongs to *this* board: its power sequence, charger and temperatures. The keyboard only needs the lookup table.
- The wiring was compatible. The table of the X415EA differs from that of the X409JA in one byte, and the owner had already seen an X415EA board work with such a 15-inch keyboard once its layout had been changed.
- No checksum over the table was found. Two versions of the firmware, 30A and 30B, differ only in code and version text; nothing that looks like a sum changes with them. That was an observation, not a proof. The proof came when the laptop started.

What exactly was changed: 128 bytes were replaced, of which 118 are different. One byte needed care. The X515 table marks the F key with code `E4` (F with an extra function), and the X409JA firmware does not know this code. It was replaced with the ordinary F.

A script made a *copy* of the dump with the new table. It refused to work on any other dump, checked the old table by its fingerprint, and compared the result byte by byte. The owner wrote the file into the chip with a programmer. **The keyboard worked.**

You can build the same controller image from two files published by ASUS: see `swap-keys` in [REPRODUCE.md](REPRODUCE.md#swap-en).

### What went wrong on the way

- **One rule was too strong.** While working on a neighbour, the X415EA, the agent had taken two bytes of the ITE signature for a checksum and decided that a controller's firmware must only be replaced as a whole. For the X409JA this turned out to be wrong. For the other models it is still unknown.
- **Two numbers were confused.** The notes first said "BIOS 300" for the version in the laptop. It was 203. And `30A`, the version text next to the table, is the number of the controller's firmware, not of the BIOS.
- **The backup was 272 bytes too long.** The file read from the chip before flashing had extra bytes, apparently at the end. Everything else matched. Who made it and with what is not recorded. The scripts refuse a file of the wrong size, and rightly so.
- **The day before, another laptop had shown what a wrong file does.** An X515EA stopped starting after a complete image of an X409JA had been written into it: another processor generation, another layout of the chip. That is why every script here first checks which laptop a file comes from.

**Not checked:** whether every single key works, including the number pad and the Fn combinations. The owner said "it works" and did not go into details.

## 3. Why the BIOS had to be changed as well

The table lives in the same chip as the BIOS. A BIOS update rewrites the controller's firmware too, and the old table comes back with it. Windows Update can install a BIOS by itself, and in the owner's experience it offers versions newer than those on the manufacturer's site. "Install the latest version once" therefore does not help.

The notes do not record an update that really undid *this* repair. It was a danger known from other laptops, where a changed BIOS had been overwritten again and again.

**The owner's idea:** let the BIOS tell Windows that its version is enormous. Then nothing on offer is ever newer.

How it works, in general terms. The BIOS gives Windows an identifier and a version number of the system firmware. Windows shows it in Device Manager as `REV_203` and looks for a "driver" with a higher number. The firmware was changed to report `FFFFFFF` instead of `203`.

What was found out on the way:

- **The obvious copy was the wrong one.** The number is stored openly in the settings area of the chip. Changing it is useless: the BIOS compares it at every start and writes the right one back.
- The real source is one instruction inside a compressed module. The compressed block had to be unpacked, changed and packed again without becoming longer.
- **There were two such places.** One supplies the number to Windows. The other checks versions when a BIOS is flashed by hand. Only the first was changed.
- Some laptops check the signature of the BIOS in the processor itself (Boot Guard). A changed BIOS will not start there. No trace of Boot Guard was found in this dump. In dumps of several other laptops, including the X515EA, there were traces.

After unpacking, the new file differs from the old one in 4 bytes. The owner flashed it. The laptop starts, and Windows shows `REV_FFFFFFF`.

**The honest price:** this laptop will no longer get BIOS security updates through Windows. The owner of such a laptop must be told. The change does not stop the manufacturer's own update program or an update by hand. Whether Windows Update really stays away in the long run had not been checked when the notes were written.

The script for this is not published here. The idea is described; a ready tool that takes security updates away from a laptop is not something to hand out.

## 4. Four days later: the wrong letters become a test

On 30 December three AI models wrote emulators for this very firmware (see [EXPERIMENT.md](EXPERIMENT.md)). How do you check an emulator when nobody has an official one to compare with?

The models had been given the *repaired* firmware, with the X515 table. A separate checker put the *factory* firmware into all three and "pressed" the cells of R 5 4 8 9 on the X515 keyboard. Every emulator answered G T Y W U.

Nobody had told the emulators about the repair. They made the same mistakes as the laptop because they run the same program in the same way. It is a small check, five keys, and it says nothing about the charger or the power button. But it is a check against real hardware, not against another model's opinion.

<a id="warning-en"></a>

## ⚠️ Before you try this yourself

- **You can turn a laptop into a brick.** Without a programmer and a clip or a desoldered chip there is no way back.
- **Read the chip twice and compare the files.** Different files mean a bad contact: do not write anything. Keep the original for ever.
- **Check the voltage of the chip first,** 1.8 V or 3.3 V. The wrong one destroys it.
- **BitLocker:** Windows may ask for the recovery key after a BIOS change. Find it *before* you start.
- **Never flash a dump from another laptop as a whole.** It contains the settings, serial number and management firmware of that machine.
- `swap-keys` accepts only the factory EC version 30A of the X409JA. It was tried on the hardware in the form described above, on one laptop.
- With another keyboard, first predict a few wrong letters from the tables and press the keys. If the prediction fails, the idea is wrong, and nothing has been broken yet.

---

<a id="ru"></a>

# 🇷🇺 Ремонт, с которого всё началось

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Как ожил мёртвый ASUS X409JA, почему его клавиатура печатала не те буквы, как нашли таблицу клавиш внутри прошивки, как изменили BIOS, чтобы Windows не отменила ремонт, и как неправильные буквы потом стали проверкой для эмулятора.

Ремонт делал владелец проекта: замеры, пайка, прошивка. ИИ-агент (Claude Code) читал файлы платы и прошивку и предлагал следующий шаг. Всё здесь взято из записей, сделанных тогда же. Где записи молчат, так и сказано.

> ⚠️ Это рассказ, а не инструкция. Прежде чем что-то повторять, прочитайте [предупреждения](#warning-ru).

## 1. Ноутбук не включается

**26 декабря 2026 года.** ASUS X409JA, плата с процессором Intel Core i3-1005G1. На кнопку не реагирует.

Блок питания ноутбука даёт 19 вольт. Они входят через разъём, проходят два электронных ключа (транзистора) и попадают на главную линию питания платы. Открывает ключи небольшая микросхема, *зарядник*, когда видит правильный блок. Для этого она должна поднять их управляющие выводы примерно до 25 вольт, выше тех 19, которые ключи пропускают.

Владелец измерил и сравнил с рабочей платой похожей модели (X415EA):

| Где | Должно быть | Эта плата | Рабочая плата |
|---|---|---|---|
| разъём питания | 19 В | 19 В | не записано |
| главная линия питания | 19 В | **3,2 В** | не записано |
| вход, которым зарядник проверяет блок | около 2,6 В | 2,6 В | 2,6 В |
| питание самого зарядника | около 19 В | 19,5 В | не записано |
| собственные 6 В зарядника | около 6 В | около 6 В | не записано |
| управляющие выводы двух ключей | около 25 В | **3,2 В** | **25 В** |

**Как пришли к выводу:**

1. На разъёме 19 В есть, на главной линии нет. Значит, теряются на ключах.
2. Линия не замкнута на землю: сопротивление было в мегаомах.
3. 3,2 В — это не «просевшие 19». Примерно столько даёт линии маленькая схема защиты, пока ключи закрыты. Значит, ключи закрыты.
4. Зарядник запитан и видит блок. Он должен открыть ключи, но на их управляющих выводах 3,2 В, ровно столько же, сколько на главной линии. Похоже, что внутри одного транзистора управляющий вывод замкнуло на эту линию.

Это было только подозрение. Будь виноват зарядник, новый транзистор ничего бы не дал. Поэтому совет был: сначала проверить транзистор, потом менять. Владелец нашёл его пробитым и поставил такой же с платы-донора. Ноутбук включился.

**Не записано:** какой из двух транзисторов это был, как его проверяли и почему он сгорел.

**Неверный поворот:** чертёж платы в виде PDF, лежавший в той же папке, оказался от другой платы, с видеочипом NVIDIA. По нему пришлось бы искать детали, которых здесь нет. Подошёл только второй файл.

## 2. Клавиатура печатает не те буквы

Плата стояла в корпусе от другой модели, X515EA. Корпус, панель и клавиатура от 15-дюймового ноутбука, плата от 14-дюймового. Разъём подошёл. Саму клавиатуру проверили отдельно, она исправна. Но клавиши печатали не те буквы, а часть молчала.

### Где живут буквы

Под клавишами сетка проводов: у этой машины 16 столбцов и 8 строк. Нажатие соединяет один столбец с одной строкой. Своих букв клавиатура не знает. Мультиконтроллер видит «столбец 6, строка 6» и смотрит в таблицу: это R. У клавиатуры другой модели разъём такой же, а клавиши на сетке расставлены иначе.

Оставалось найти, где лежит эта таблица. Нашли сравнением файлов, не трогая ноутбук:

- Микросхему BIOS прочитали в файл, *дамп*, 16 МБ. По адресу `0x900000` там есть текст с названием микросхемы ITE, `ITE8226-EC`, и версия `F0031509.X409JA.30A`. Значит, прошивка мультиконтроллера лежит в одной микросхеме с BIOS.
- Внутри неё есть кусок в 128 байт (16 × 8, по одному на пересечение). Почти все байты — обычные клавиатурные коды, а там, где клавиши нет, повторяется `BF`. В дампе X409JA он начинается с `0x916B58`, то есть с `0x16B58` от начала прошивки мультиконтроллера.
- Такой же кусок, за которым идут почти такие же восемь байт, нашёлся в дампах X515EA, X515EAU и X415EA.

| | X409JA (14") | X515EA (15") |
|---|---|---|
| Занятых клеток | 96 | 110 |
| Цифровой блок | нет | есть |
| Где в дампе | `0x916B58` | `0x616348` |

Ни одна клавиша не стоит в обеих таблицах в одной и той же клетке: из 128 байт совпадают только 10, и все десять значат «клавиши нет».

### Проверка догадки до прошивки

Если таблица та самая, неправильные буквы можно вычислить. Для каждой клавиши X515: взять её клетку из таблицы X515 и посмотреть, какая буква стоит в этой клетке у X409JA. Сначала записали предсказание, потом владелец нажал клавиши:

| Нажали | R | 5 | 4 | 8 | 9 |
|---|---|---|---|---|---|
| Предсказано | G | T | Y | W | U |
| Ноутбук напечатал | G | T | Y | W | U |

Пять из пяти. Ещё были предсказаны L→H, G→6, E→0 и молчание N, J, 0, Num 7 и Num 9. Их не нажимали.

### Почему хватило 128 байт

- Всё остальное в прошивке мультиконтроллера относится к *этой* плате: порядок питаний, зарядник, температуры. Клавиатуре нужна только таблица.
- По проводам всё совместимо. Таблица X415EA отличается от таблицы X409JA одним байтом, а плата X415EA с такой 15-дюймовой клавиатурой у владельца уже работала, когда ей сменили раскладку.
- Контрольной суммы, которая закрывала бы таблицу, не нашли. Две версии прошивки, 30A и 30B, отличаются только кодом и текстом версии, ничего похожего на сумму вместе с ними не меняется. Это наблюдение, а не доказательство. Доказательством стал включившийся ноутбук.

Что именно сменили: 128 байт, из них отличаются 118. Один байт потребовал внимания. В таблице X515 клавиша F помечена кодом `E4` (F с дополнительной функцией), а прошивка X409JA такого кода не знает. Поставили обычную F.

Скрипт сделал *копию* дампа с новой таблицей. От любого другого дампа он отказывался, старую таблицу проверял по отпечатку, а результат сличал с исходником побайтно. Владелец записал файл в микросхему программатором. **Клавиатура заработала.**

Такой же образ мультиконтроллера можно собрать из двух файлов с сайта ASUS: команда `swap-keys` в [REPRODUCE.md](REPRODUCE.md#swap-ru).

### Что пошло не так по дороге

- **Одно правило оказалось слишком строгим.** Разбирая соседнюю модель, X415EA, агент принял два байта подписи ITE за контрольную сумму и решил, что прошивку мультиконтроллера можно менять только целиком. Для X409JA это оказалось неверно. Для остальных моделей неизвестно до сих пор.
- **Перепутали два номера.** Сначала в записях стояло, что в ноутбуке BIOS 300. На самом деле был 203. А `30A` рядом с таблицей — это номер прошивки мультиконтроллера, а не BIOS.
- **Копия оказалась на 272 байта длиннее.** В файле, снятом с микросхемы до прошивки, были лишние байты, видимо, в конце. Остальное совпало. Кто и чем его снял, не записано. Скрипты отказываются от файла неверного размера, и правильно делают.
- **Днём раньше другой ноутбук показал, что делает чужой файл.** X515EA перестал включаться после того, как в него записали полный образ от X409JA: другое поколение процессора, другая разбивка микросхемы. Поэтому каждый скрипт здесь сначала проверяет, от какого ноутбука файл.

**Не проверено:** все ли клавиши работают, в том числе цифровой блок и сочетания с Fn. Владелец сказал «работает» и в подробности не вдавался.

## 3. Зачем понадобилось менять ещё и BIOS

Таблица лежит в одной микросхеме с BIOS. Обновление BIOS переписывает и прошивку мультиконтроллера, вместе с ней вернётся старая таблица. Windows умеет ставить BIOS сама, и, по опыту владельца, предлагает версии новее, чем лежат на сайте производителя. Поэтому «один раз поставить последнюю» не помогает.

Записи о том, что обновление отменило именно *этот* ремонт, нет. Опасность была известна по другим ноутбукам, где правленый BIOS перезаписывался снова и снова.

**Идея владельца:** пусть BIOS назовёт Windows огромный номер версии. Тогда ничего новее ему уже не предложат.

Как это работает в общих чертах. BIOS сообщает Windows свой идентификатор и номер версии. В диспетчере устройств он виден как `REV_203`, и Windows ищет «драйвер» с номером больше. Прошивку изменили так, чтобы она называла `FFFFFFF` вместо `203`.

Что выяснилось по дороге:

- **Самая заметная копия оказалась не той.** Номер открыто лежит в области настроек микросхемы. Менять его бесполезно: при каждом включении BIOS сверяет его и пишет обратно правильный.
- Настоящий источник — одна команда внутри сжатого модуля. Сжатый кусок пришлось распаковать, изменить и упаковать снова так, чтобы он не стал длиннее.
- **Таких мест оказалось два.** Одно даёт номер для Windows. Другое проверяет версию при ручной прошивке. Меняли только первое.
- У части ноутбуков подпись BIOS проверяет сам процессор (Boot Guard). Изменённый BIOS там не запустится. В этом дампе следов Boot Guard не нашли. В дампах нескольких других ноутбуков, в том числе X515EA, следы были.

После распаковки новый файл отличается от старого четырьмя байтами. Владелец прошил его. Ноутбук включается, Windows показывает `REV_FFFFFFF`.

**Честная цена:** обновлений безопасности BIOS через Windows этот ноутбук больше не получит. Владельцу такого ноутбука об этом надо сказать. От фирменной программы обновления и от ручной установки эта правка не защищает. Действительно ли Windows надолго отстала от BIOS, на момент записи не проверяли.

Скрипт для этого здесь не выложен. Идея описана, а готовый инструмент, который лишает ноутбук обновлений безопасности, раздавать не стоит.

## 4. Через четыре дня: неправильные буквы стали проверкой

30 декабря три ИИ-модели написали эмуляторы как раз для этой прошивки (см. [EXPERIMENT.md](EXPERIMENT.md#ru)). Как проверить эмулятор, если образцового ни у кого нет?

Моделям дали *исправленную* прошивку, с таблицей X515. Отдельный проверяющий вставил во все три *родную* и «нажал» места клавиш R 5 4 8 9 клавиатуры X515. Все три эмулятора ответили G T Y W U.

О ремонте эмуляторам никто не говорил. Они ошиблись так же, как ноутбук, потому что так же выполняют ту же программу. Проверка маленькая, пять клавиш, и про зарядник или кнопку включения она ничего не говорит. Но это сверка с настоящим железом, а не с мнением другой модели.

<a id="warning-ru"></a>

## ⚠️ Прежде чем повторять самому

- **Ноутбук можно превратить в кирпич.** Без программатора, прищепки или выпаянной микросхемы пути назад нет.
- **Считайте микросхему дважды и сравните файлы.** Файлы разные — плохой контакт, писать ничего нельзя. Исходный файл хранить всегда.
- **Сначала узнайте напряжение микросхемы,** 1,8 или 3,3 В. Неверное её сожжёт.
- **BitLocker:** после смены BIOS Windows может спросить ключ восстановления. Найдите его *до* начала.
- **Никогда не шейте целиком дамп от другого ноутбука.** В нём настройки, серийный номер и служебная прошивка той машины.
- `swap-keys` принимает только родную прошивку EC версии 30A от X409JA. На железе такая правка проверена на одном ноутбуке.
- С другой клавиатурой сначала вычислите по таблицам несколько неправильных букв и нажмите эти клавиши. Не сошлось — догадка неверна, и ничего ещё не сломано.
