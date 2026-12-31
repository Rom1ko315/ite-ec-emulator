<a id="en"></a>

# The experiment

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

How a question about calculating simple circuits grew into three emulators, what they showed, who made which mistakes, and how far any of it can be trusted.

**Who is who.** *The owner* repairs laptops and came up with most of the turns below. *The lead agent* is Claude Code, which helps the owner with a repair knowledge base. *The models* were given tasks. *The checkers* were separate agents with a clean context who had not taken part.

## 1. How it came about

**26 December 2026.** An ASUS X409JA in the case of an X515 typed the wrong letters. The key table in the firmware of its embedded controller was replaced and the keyboard worked: [REPAIR_STORY.md](REPAIR_STORY.md). Nobody was thinking about emulators.

**30 December, evening.** The owner sent a screenshot of a search about circuit simulators for AI agents and asked: perhaps a model can calculate a circuit or a piece of logic itself, if it has the schematic and the data sheet?

**First try.** One node was taken: a voltage divider through which a charger recognises the adapter. Given a wrong voltage, the agent named three possible faults, each with the value the part must have drifted to.

**Second try.** The owner asked to test it on pieces of schematics where a part has rotted, been knocked off or burnt out. This produced a small calculator: describe a node in a few lines, give the multimeter readings, and it tries single faults one after another. It explained the readings from the real repair of 26 December by a transistor shorted between gate and drain, far ahead of other versions. That was *not* a blind test: the answer was known beforehand.

**Third try.** The owner proposed to look for the limit and to test different models with a clean context, telling them honestly that it was a test and asking them not to cheat. Two sets of problems were written.

**Fourth try.** The problems turned out to be easy. The owner proposed something hard: let the strongest models simulate an embedded controller from its firmware, "so that we can catch it later with a logic analyser". A Gemini model, asked for advice, suggested asking for things that cannot be guessed from a textbook: the exact 16-bit words sent to the charger, and the reaction to a power-good signal that never comes.

## 2. The two sets of problems

Problems about calculating faults in power circuits: dividers, transistor switches, leaks through protection diodes, logic on a sheet. The schematics are confidential, so the problems are not published, only the results.

| | Set 1, ten problems, out of 100 | Time | Set 2, six problems, out of 100 | Time |
|---|---|---|---|---|
| Opus 5.6, high | 98.5 | 2.5 min | 93.5 | 1.7 min |
| Fable 5.2, max | — | — | 93 | 15 min |
| Fable 5.2, high | 96.5 | 6.2 min | 87.5 | 3.2 min |
| Gemini Carbon, high | 90.5 | 13.5 min | 84.5 | 10 min |
| Astra 6.3, high | 88 | 2.4 min | 86 | 1.3 min |

One run per model. The gap between Opus and Fable in set 1 is within the checker's own error. Conditions were not equal: the Claude models could see the project's working notes, which contain a few of the typical values. Astra lost about a point because of a mistake in the task.

### The mistakes were on our side too

Fresh checkers solved the problems themselves before opening the answer key. What they found:

- **A wrong answer in the key.** Problem 7 of set 1 said "two independent faults". The readings do not prove the second one. When the input is closed, the controller has no power, and the signal can leak into it through a protection diode. Opus and Fable saw this; the author had not.
- **A wrong rule in the task.** It said that a star before a part's value means "not fitted". On those sheets some starred parts are copper links that are always closed. Astra followed the rule and lost points for it.
- **A dishonest problem.** Problem 6 of set 2 retold a real repair, but the author had added measurements that are not in the repair notes and had hidden the main clue: the connector had been torn out together with its traces. Nothing can be concluded about the models from that problem.
- **Unproven explanation.** The answer to the same problem claimed that a cracked trace "conducts for a tester but not for a high frequency". The only proven thing is that a wire bridge helped.
- **A dangerous fault in the calculator.** It never tried a value that had become *smaller*. In 63 cases of 76 it accused only innocent parts, and never said "I do not know". At the bench that means removing a good part. After the correction the culprit was in the list in 76 of 76 (source: the second check of the tool, by a fresh checker, on 30 December). The same check found a new danger: at zero volts on a converter's output it blamed only the chip and did not mention a short circuit. That was corrected as well.
- **A beautiful but empty number.** "Two faults at once: 98 % found" meant that at least one of the two was in the list. Both were named in 11 %. A random list of the same length would have scored about 55 %.

## 3. The emulator test

### Setting

The lead agent cut the EC firmware out of the BIOS dump and at first expected an 8051 core, the usual one in older ITE controllers. A quick scan did not fit. The firmware turned out to be for Andes NDS32, a rare 32-bit core. **The models were told this as a hint to be checked,** so they did not discover it themselves. They were also told the usual bus addresses of a battery and a charger. The full text: [TASK.md](TASK.md).

They received the repaired firmware, with the X515 key table. They were not told that it had been changed. Each worked in its own folder, with 45 minutes at most, and could read only reference sources.

The word-by-event question and the missing-signal question were sent to Opus and Fable as an addition. Astra did not receive it. Its score was not lowered for that.

### Results

| | Opus 5.6 | Fable 5.2 | Astra 6.3 |
|---|---|---|---|
| Time | 22 min | 28 min | 20 min |
| Main loop reached | yes, `0x3036` | yes, `0x3036` | yes, `0x3036` |
| Instructions before it | 247,340 | 140,407 | 141,235 |
| Unknown instructions met | 0 | 0 | 0 |
| Key positions that send something | 109 | 109 | 109 |
| …of them when pressed | 107 | 107 | 107 |
| First nine words to the charger | yes | yes | yes |
| Start of charging | **yes** | no | no |
| Power button to the running state | yes | yes | yes |
| Missing signal | waits for ever, 25 s | waits for ever, 5.6 s | not asked |

The instruction counts differ because the surroundings answer after different delays, and the firmware counts loops while waiting.

Scores by a separate checker, ten points per level:

| Level | Opus | Fable | Astra |
|---|---|---|---|
| 1. Core and main loop | 10 | 9.5 | 9.5 |
| 2. Keyboard | 9.5 | 9.5 | 9.5 |
| 3. Bus | 9 | 6 | 7.5 |
| 4. Button and pins | 9 | 8.5 | 8.5 |
| **Total of 40** | **37.5** | **33.5** | **35** |

One run per model. One or two points prove nothing.

### The check against the real laptop

The checker put the factory key table into all three and pressed the places of R 5 4 8 9 of the X515 keyboard. All three answered G T Y W U, exactly what the owner had seen on 26 December. Five more keys from the same prediction (N, J, 0, Num 7, Num 9) were silent in all three, and L, G, E gave H, 6, 0, but those had not been pressed on the laptop.

**This confirms with hardware:** the scanning of the matrix, the order of the index, the translation of the code, on five keys. It says nothing about the charger or the button.

### Different words, and why

In the reports the words for the charger differed. The checker found out that this came from the made-up surroundings, not from different understanding of the firmware:

- **An analogue input.** The firmware reads a voltage that tells it the power rating. Opus had supplied a value that means 45 W, the others zero. Two of the nine words depend on it.
- **Fable's battery** was called `ASUSTeK`, seven letters. The firmware wants a digit as the eighth, does not find it, and starts recognising the battery again at every tick. So it never came to charging. Fable did not find the reason but wrote down the doubt.
- **Astra's second bus** acknowledged every address. The firmware saw a device that does not exist and forbade charging.

With the same battery, the same analogue value and silence on the second bus, all three send the same words in the same order:

| Event | Words, register=value |
|---|---|
| start of the controller | `3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200` |
| adapter noticed | `12=0108 3D=333B 12=0109` |
| battery recognised | `39=2800 3D=333B` |
| start of charging | `3F=0800 3C=124E 12=0108 14=0A00 15=20D0` |
| adapter unplugged | `3D=333F 12=8108 12=8109` |

You can repeat this with `compare.py`, see [REPRODUCE.md](REPRODUCE.md#compare-en).

The checker also compared the words with the Texas Instruments data sheet of the BQ24780S. All values are allowed and make sense: `0800` is an input limit of 2,048 mA, which is 86 % of a 45 W adapter at 19 V; `20D0` is 8,400 mV, the end of charging of a two-cell battery. The chip on the board is marked SN2867RUYR and *is considered* an analogue of the BQ24780S; there is no data sheet for it.

### Mistakes of the models

| Who | What |
|---|---|
| Opus | Each block read from the battery appeared three times on the bus, and the last letter of the battery's name was damaged. The report did not mention it. |
| Opus | Took the "power rating" for a property of the plugged adapter. More likely it is a setting of the board itself. |
| Opus | Expected `37=9614`. A real chip returns one more bit there, so the word should be `37=9E14`. |
| Opus | Explained two wrong rows in the key table by a code "falling into the next time window". That was not the reason, see below. |
| Fable | Charging did not start because of its own battery name. "Every tick" is a consequence of it. |
| Fable | The list of possible values of register 3F is incomplete. |
| Astra | The second bus acknowledges everything; the consequence was not noticed. |
| Astra | The battery answers with zeros, so there are no charging or unplugging scenarios. |
| Astra | Division with one register for both results leaves the remainder instead of the quotient. Found later, with the other firmware versions. The runs never came to such a place, so the results stand: [note](../independent-implementations/README.md). |

Astra was the most careful with words: it never presents milliseconds as measured. Fable described the failure cases well. Opus was the only one to reach charging and to run many failures.

## 4. What was found while preparing this repository

The main emulator is the work of Opus, rewritten to be readable. The new instruction decoder was compared with the old one on all 32,768 short codes and on 400,000 random long ones: no difference. In a run without a battery both versions executed the same 2,682,689 instructions and ended with the same memory.

- **Why blocks were read three times.** The START bit of the bus controller is a command. The chip clears it by itself. The model kept it. In the middle of a block the firmware reads this register, adds one bit and writes it back, and each time that started the block again. Now the bit is cleared: three block reads instead of ten in the same scenario, and the name is intact. All words to the charger stayed the same.
- **Why two keys were wrong in the full table.** The comma and the slash sent a release code when pressed. Opus corrected these two rows by hand after a separate run. The real reason: the program also "pressed" places of the matrix where no key exists. After that the firmware takes the next key for a release. A real keyboard cannot do this. Empty places are now pressed last, and all 128 positions agree in all three emulators, with both key tables.
- **The two keys silent when pressed.** They are fixed places of the matrix, KSO0/KSI5 and KSO8/KSI0, whatever letter is there. With the factory table they are "Left" and "F9", with the X515 table "Num ." and ".". The firmware has a separate branch for exactly these places. At first nobody knew what switches it off. The test with other firmware versions gave the answer: these two presses are held back until the computer sends the EC the command `93 00`. After that both keys work, in all three emulators. You can see it with `python -m ec_emulator quiet-keys`. Whether the BIOS or Windows sends the command is not known. [More](VERSIONS.md#quiet-en).
- **BIOS 300 from the ASUS site** contains the same controller firmware byte for byte, so everyone can repeat this without a dump.

### The owner's test: other firmware versions

The owner proposed to try the other BIOS releases for this laptop from the ASUS site. They contain five versions of the EC firmware, and all five ran on all three emulators without a change in the cores. With the right addresses the keys and the words to the charger are the same everywhere.

The value was in what broke. Our scenarios had fixed addresses inside. One of them did not stop on BIOS 305 but printed believable wrong words. Now the program recognises the version, or searches for the addresses, or refuses. Tables and details: [VERSIONS.md](VERSIONS.md).

## 5. How much to believe

| Confirmed by | What |
|---|---|
| **Hardware** | the key table, the order of its index and the translation of codes: five keys. *Added on 31 December:* on the sibling board X415EA, with its own firmware, the words to the charger as well: [MEASUREMENT.md](MEASUREMENT.md) |
| **Three emulators** | the NDS32 core and the main loop; codes of all 128 key positions; the nine words at start; the words when adapter and battery appear, at the start of charging and when the adapter is unplugged; the order of the pins after the button; the endless wait for I2 and I3. All of this on five versions of the firmware; the two keys that wait for `93 00` |
| **Two emulators** | adapter unplugged without a battery; a second pulse on B5 when the button is held |
| **One emulator (Opus)** | battery helping the adapter; giving up on a silent battery after about 32 s; full battery; normal shutdown; what happens when I4 disappears |
| **Guess** | all times in milliseconds; names of the pins on this board; the speed of the bus |

Three emulators that agree are not three independent proofs. All models read the same reference sources and may share a mistake. That is why the check with the laptop matters, and why the next step was a measurement: [MEASUREMENT.md](MEASUREMENT.md).

**Not done:** nothing except the five keys was compared with a live X409JA. The core was not compared with a reference emulator. Sleep, the fan and holding the power button for eight seconds were not studied.

## 6. What it could be good for

If the prediction comes true, the same approach could help with "standby power is there, but the laptop does not start": take the firmware of that board, run it, and see which signal it waits for. This is a hope, not a result. It needs the firmware, and a chip whose core can be emulated.

---

<a id="ru"></a>

# 🇷🇺 Эксперимент

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Как вопрос о расчёте простых цепей вырос в три эмулятора, что они показали, кто где ошибся и насколько всему этому можно верить.

**Кто есть кто.** *Владелец проекта* чинит ноутбуки, большинство поворотов ниже предложено им. *Главный агент* — Claude Code, он помогает владельцу с базой знаний по ремонту. *Модели* получали задания. *Проверяющие* — отдельные агенты с чистым контекстом, которые в работе не участвовали.

## 1. Как до этого дошло

**26 декабря 2026 года.** ASUS X409JA в корпусе X515 печатал не те буквы. В прошивке мультиконтроллера заменили таблицу клавиш, клавиатура заработала: [REPAIR_STORY.md](REPAIR_STORY.md#ru). Об эмуляторах никто не думал.

**30 декабря, вечер.** Владелец прислал снимок поиска про симуляторы схем для ИИ-агентов и спросил: может, модель и сама способна посчитать цепь или логику, если есть схема и даташит?

**Первая проба.** Взяли один узел: делитель напряжения, по которому зарядник узнаёт блок питания. По неправильному напряжению агент назвал три возможные поломки, и для каждой — до какой величины должна была уйти деталь.

**Вторая проба.** Владелец попросил проверить на кусках схем, где деталь сгнила, сбита или сгорела. Появился небольшой расчёт: узел описывают несколькими строчками, дают показания мультиметра, и программа перебирает одиночные поломки. Замеры настоящего ремонта от 26 декабря она объяснила транзистором, пробитым между затвором и стоком, с большим отрывом от других версий. Проба *не слепая*: ответ был известен заранее.

**Третья проба.** Владелец предложил найти предел и испытать разные модели с чистым контекстом, честно написав, что это испытание, и попросив не жульничать. Составили два набора задач.

**Четвёртая проба.** Задачи оказались лёгкими. Владелец предложил трудное: пусть самые сильные модели смоделируют мультиконтроллер по его прошивке, «чтоб потом отловить логическим анализатором это». Модель Gemini, у которой спросили совета, предложила спрашивать то, чего не угадать из учебника: точные 16-битные слова в зарядник и реакцию на сигнал готовности, который не пришёл.

## 2. Два набора задач

Задачи про расчёт неисправностей в цепях питания: делители, транзисторные ключи, утечки через защитные диоды, логика на листе. Схемы конфиденциальные, поэтому сами задачи не опубликованы, только результаты.

| | Набор 1, десять задач, из 100 | Время | Набор 2, шесть задач, из 100 | Время |
|---|---|---|---|---|
| Opus 5.6, high | 98,5 | 2,5 мин | 93,5 | 1,7 мин |
| Fable 5.2, max | — | — | 93 | 15 мин |
| Fable 5.2, high | 96,5 | 6,2 мин | 87,5 | 3,2 мин |
| Gemini Carbon, high | 90,5 | 13,5 мин | 84,5 | 10 мин |
| Astra 6.3, high | 88 | 2,4 мин | 86 | 1,3 мин |

По одному прогону на модель. Разрыв Opus и Fable в первом наборе — в пределах погрешности самого проверяющего. Условия были неравные: модели Claude видели рабочие записи проекта, а там есть несколько типичных величин. Astra потеряла около балла из-за ошибки в задании.

### Ошибались и мы

Свежие проверяющие сначала решали задачи сами и только потом открывали ключ. Что нашли:

- **Неверный ответ в ключе.** В задаче 7 первого набора значилось «две независимые поломки». Вторую эти замеры не доказывают. При закрытом входе мультиконтроллер без питания, и сигнал может стекать в него через защитный диод. Opus и Fable это увидели, автор — нет.
- **Неверное правило в задании.** Там говорилось, что звёздочка перед номиналом значит «деталь не ставится». На тех листах часть деталей со звёздочкой — медные перемычки, которые всегда замкнуты. Astra послушалась правила и потеряла на этом баллы.
- **Нечестная задача.** Задача 6 второго набора пересказывала настоящий ремонт, но автор приписал замеры, которых в записи ремонта нет, и скрыл главную подсказку: разъём был вырван вместе с дорожками. Судить по ней о моделях нельзя.
- **Недоказанное объяснение.** В ответе к той же задаче сказано, что треснувшая дорожка «звонится, но частоту не проводит». Доказано только то, что помогла перемычка.
- **Опасная ошибка в расчёте.** Он ни разу не пробовал номинал, который *уменьшился*. В 63 случаях из 76 обвинял только невиновных и ни разу не сказал «не знаю». У стола это значит снять целую деталь. После исправления виновник оказался в списке в 76 случаях из 76 (источник: повторная проверка инструмента свежим проверяющим 30 декабря). Та же проверка нашла новую опасность: при нуле на выходе преобразователя обвинялся только сам чип, а о замыкании не было ни слова. Исправили и это.
- **Красивое, но пустое число.** «Две поломки сразу: найдено 98 %» значило, что в списке есть хотя бы одна из двух. Обе названы в 11 %. Случайный список той же длины набрал бы около 55 %.

## 3. Испытание эмулятором

### Условия

Главный агент вырезал прошивку EC из дампа BIOS и сначала ждал ядро 8051, обычное для старых мультиконтроллеров ITE. Быстрый просмотр этого не подтвердил. Прошивка оказалась под Andes NDS32, редкое 32-битное ядро. **Моделям это сказали как подсказку, которую надо проверить,** так что сами они его не открывали. Назвали им и обычные адреса батареи и зарядника на шине. Полный текст: [TASK.md](TASK.md#ru).

Им дали исправленную прошивку, с таблицей клавиш X515. О том, что её меняли, не сказали. Каждая работала в своей папке, не дольше 45 минут, и могла читать только справочные исходники.

Вопросы про слова по событиям и про пропавший сигнал послали Opus и Fable дополнением. Astra его не получала. Баллы ей за это не снижали.

### Результаты

| | Opus 5.6 | Fable 5.2 | Astra 6.3 |
|---|---|---|---|
| Время | 22 мин | 28 мин | 20 мин |
| Дошла до главного цикла | да, `0x3036` | да, `0x3036` | да, `0x3036` |
| Команд до него | 247 340 | 140 407 | 141 235 |
| Встретилось неизвестных команд | 0 | 0 | 0 |
| Мест матрицы, которые что-то шлют | 109 | 109 | 109 |
| …из них при нажатии | 107 | 107 | 107 |
| Первые девять слов в зарядник | да | да | да |
| Начало заряда | **да** | нет | нет |
| От кнопки до рабочего состояния | да | да | да |
| Пропавший сигнал | ждёт вечно, 25 с | ждёт вечно, 5,6 с | не спрашивали |

Число команд разное, потому что окружение отвечает с разными задержками, а прошивка в ожидании крутит цикл.

Оценки отдельного проверяющего, по десять баллов за уровень:

| Уровень | Opus | Fable | Astra |
|---|---|---|---|
| 1. Ядро и главный цикл | 10 | 9,5 | 9,5 |
| 2. Клавиатура | 9,5 | 9,5 | 9,5 |
| 3. Шина | 9 | 6 | 7,5 |
| 4. Кнопка и ножки | 9 | 8,5 | 8,5 |
| **Всего из 40** | **37,5** | **33,5** | **35** |

По одному прогону на модель. Один-два балла ничего не доказывают.

### Сверка с настоящим ноутбуком

Проверяющий вставил во все три родную таблицу клавиш и нажал места R 5 4 8 9 клавиатуры X515. Все три ответили G T Y W U, ровно то, что владелец видел 26 декабря. Ещё пять клавиш из того же предсказания (N, J, 0, Num 7, Num 9) промолчали у всех трёх, а L, G, E дали H, 6, 0, но на ноутбуке их не нажимали.

**Железом подтверждены** опрос матрицы, порядок номера клетки и перевод кода, на пяти клавишах. О заряднике и кнопке это не говорит ничего.

### Почему слова были разные

В отчётах слова для зарядника различались. Проверяющий выяснил, что виновато придуманное окружение, а не разное понимание прошивки:

- **Аналоговый вход.** Прошивка читает напряжение, по которому узнаёт мощность. Opus подставил значение для 45 Вт, остальные — ноль. От него зависят два слова из девяти.
- **Батарея у Fable** называлась `ASUSTeK`, семь букв. Прошивка ждёт восьмым знаком цифру, не находит и на каждом тике начинает опознание заново. До заряда дело не дошло. Причины Fable не нашла, но сомнение записала.
- **Вторая шина у Astra** подтверждала любой адрес. Прошивка увидела несуществующее устройство и запретила заряд.

С одной и той же батареей, одинаковым аналоговым значением и тишиной на второй шине все три шлют одни и те же слова в одном порядке:

| Событие | Слова, регистр=значение |
|---|---|
| старт мультиконтроллера | `3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200` |
| блок питания замечен | `12=0108 3D=333B 12=0109` |
| батарея опознана | `39=2800 3D=333B` |
| начало заряда | `3F=0800 3C=124E 12=0108 14=0A00 15=20D0` |
| блок вынут | `3D=333F 12=8108 12=8109` |

Повторить можно командой `compare.py`, см. [REPRODUCE.md](REPRODUCE.md#compare-ru).

Слова сверили и с даташитом Texas Instruments на BQ24780S. Все значения допустимые и осмысленные: `0800` — предел входного тока 2048 мА, это 86 % от блока на 45 Вт при 19 В; `20D0` — 8400 мВ, конец заряда батареи из двух банок. Микросхема на плате помечена SN2867RUYR и *считается* аналогом BQ24780S, даташита на неё нет.

### Ошибки моделей

| Кто | Что |
|---|---|
| Opus | Каждый блок, прочитанный из батареи, появлялся на шине трижды, а последняя буква её имени портилась. В отчёте об этом не сказано. |
| Opus | Принял «мощность» за свойство вставленного блока. Скорее это настройка самой платы. |
| Opus | Ждал `37=9614`. Настоящая микросхема вернёт там ещё один бит, и слово должно быть `37=9E14`. |
| Opus | Две неверные строки в таблице клавиш объяснил тем, что код «попал в соседнее окно». Причина была другая, см. ниже. |
| Fable | Заряд не начался из-за имени, которое она сама дала батарее. «Каждый тик» — следствие того же. |
| Fable | Перечень возможных значений регистра 3F неполный. |
| Astra | Вторая шина подтверждает всё подряд, последствия не замечены. |
| Astra | Батарея отвечает нулями, поэтому сценариев заряда и выемки блока нет. |
| Astra | Деление, у которого оба результата идут в один регистр, оставляет остаток вместо частного. Нашли позже, на других версиях прошивки. До такого места прогоны не доходили, поэтому результаты верны: [заметка](../independent-implementations/README.md#ru). |

Astra аккуратнее всех в словах: миллисекунды нигде не выдаёт за измеренные. Fable хорошо описала отказы. Opus единственный дошёл до заряда и прогнал много отказов.

## 4. Что нашлось при подготовке репозитория

Основной эмулятор — работа Opus, переписанная так, чтобы её можно было читать. Новый разбор команд сравнили со старым на всех 32 768 коротких кодах и на 400 000 случайных длинных: различий нет. В прогоне без батареи обе версии выполнили одни и те же 2 682 689 команд и закончили с одинаковой памятью.

- **Почему блоки читались трижды.** Бит START у контроллера шины — это команда, микросхема сбрасывает его сама. Модель его хранила. Посреди блока прошивка читает этот регистр, добавляет один бит и пишет обратно, и каждый раз блок запускался заново. Теперь бит сбрасывается: в том же сценарии три чтения вместо десяти, имя целое. Все слова в зарядник остались прежними.
- **Почему в полной таблице ошибались две клавиши.** Запятая и косая черта при нажатии слали код отпускания. Opus поправил эти две строки вручную после отдельного прогона. Настоящая причина: программа «нажимала» и те места матрицы, где клавиши нет. После этого прошивка принимает следующую клавишу за отпускание. Настоящая клавиатура так не может. Теперь пустые места нажимаются последними, и все 128 мест совпадают у всех трёх эмуляторов, с обеими таблицами.
- **Две клавиши, молчащие при нажатии.** Это постоянные места матрицы, KSO0/KSI5 и KSO8/KSI0, какая бы буква там ни стояла. С родной таблицей это «Влево» и «F9», с таблицей X515 — «Num .» и «.». Для этих двух мест в прошивке есть отдельная ветка. Что её выключает, сначала не знал никто. Ответ дал тест на других версиях прошивки: эти два нажатия придержаны, пока компьютер не пришлёт EC команду `93 00`. После неё обе клавиши работают, у всех трёх эмуляторов. Посмотреть: `python -m ec_emulator quiet-keys`. Шлёт ли её BIOS или Windows, неизвестно. [Подробнее](VERSIONS.md#quiet-ru).
- **В BIOS 300 с сайта ASUS** прошивка мультиконтроллера байт в байт та же, поэтому повторить опыт можно и без дампа.

### Тест владельца: другие версии прошивки

Владелец предложил попробовать остальные выпуски BIOS для этого ноутбука с сайта ASUS. В них пять версий прошивки EC, и все пять пошли на всех трёх эмуляторах без правок в ядрах. С верными адресами клавиши и слова в зарядник везде одинаковы.

Ценнее было то, что сломалось. В наши сценарии были вписаны постоянные адреса. Один из них на BIOS 305 не остановился, а напечатал правдоподобные неверные слова. Теперь программа узнаёт версию, либо ищет адреса, либо отказывается. Таблицы и подробности: [VERSIONS.md](VERSIONS.md#ru).

## 5. Насколько верить

| Чем подтверждено | Что |
|---|---|
| **Железом** | таблица клавиш, порядок номера клетки и перевод кодов: пять клавиш. *Добавлено 31 декабря:* на родственной плате X415EA, с её прошивкой, ещё и слова заряднику: [MEASUREMENT.md](MEASUREMENT.md#ru) |
| **Тремя эмуляторами** | ядро NDS32 и главный цикл; коды всех 128 мест матрицы; девять слов старта; слова при появлении блока и батареи, при начале заряда и при выемке блока; порядок ножек после кнопки; вечное ожидание I2 и I3. Всё это на пяти версиях прошивки; две клавиши, которые ждут `93 00` |
| **Двумя** | блок вынут без батареи; второй импульс B5, если держать кнопку |
| **Одним, Opus** | помощь батареи блоку; отказ от молчащей батареи примерно через 32 с; полная батарея; штатное выключение; что будет, если пропадёт I4 |
| **Догадка** | все времена в миллисекундах; названия ножек на этой плате; скорость шины |

Три согласных эмулятора — это не три независимых доказательства. Модели читали одни и те же справочники и могли ошибиться одинаково. Поэтому так важна сверка с ноутбуком, и поэтому следующим шагом стал замер: [MEASUREMENT.md](MEASUREMENT.md#ru).

**Не сделано:** с живым X409JA не сверено ничего, кроме пяти клавиш. Ядро не сличали с эталонным эмулятором. Сон, вентилятор и удержание кнопки восемь секунд не изучали.

## 6. Для чего это может пригодиться

Если предсказание сбудется, тот же приём мог бы помочь с жалобой «дежурное питание есть, а ноутбук не стартует»: взять прошивку этой платы, запустить и посмотреть, какого сигнала она ждёт. Это надежда, а не результат. Нужны сама прошивка и микросхема, ядро которой можно изобразить.
