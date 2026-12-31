<a id="en"></a>

# Prediction for a logic analyser

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

> **Written on 30 December 2026, before any measurement. Nothing here has been checked on a live board.**
> After the measurement the tables must not be corrected. The result goes into the last section, whatever it is.

What should appear on the two wires between the embedded controller and the charger of an ASUS X409JA with EC version 30A. Under the same conditions all three emulators gave the same words for sections A and B and for the start of charging.

## 1. Where to connect

| What | Where |
|---|---|
| Charger chip | marked SN2867RUYR, considered an analogue of the BQ24780S; there is no data sheet for it |
| **Data (SDA): pin 11, clock (SCL): pin 12** of the charger | pin table and package drawing of the TI data sheet SLUSC27C, page 3. **The block diagram on page 15 of the same document has the numbers swapped: do not trust it** |
| Ground | ground of the board, connected first |

- Do not hook onto the chip itself, its pins are too close together. Find larger parts on the same lines on the board view of *your* board.
- The battery is on the same bus. Its connector carries the full battery voltage right next to the bus lines: never put a hook there.

## 2. A multimeter first

Adapter connected, black probe on ground, red on SDA, then on SCL:

| Reading | What to do |
|---|---|
| 3.0–3.4 V on both | connect |
| about 1.8 V | wrong place or another pull-up; the analyser may not see such a level |
| **above 3.6 V** | **do not connect** |
| 0 V on one or both | the line is held down or has no pull-up. According to the emulators the EC sends nothing at all in this case. No analyser needed: look for the short |

- Never connect the inputs of the analyser to 19 V, the main supply line, the battery, the charger's own 6 V supply, the control pins of the input transistors (about 25 V) or coils.
- Attach and remove hooks only with the adapter and the battery disconnected.

## 3. How to record

1. Two channels: D0 is SCL, D1 is SDA. Sampling 2 MHz (1 MHz is enough: the bus is not faster than 100 kHz), 20–25 seconds.
2. I²C decoder with 7-bit addresses: charger `09`, battery `0B`. On the wire these are the bytes `12`/`13` and `16`/`17`.
3. **Recording 1, the main one.** Battery disconnected, adapter out for a minute. Start recording, **then** plug the adapter in. Do not touch the button for 5 seconds.
4. **Recording 2.** The same with the battery connected.
5. **Recording 3.** Adapter and battery connected, start recording, press the power button.

The first word depends on a voltage at an analogue input of the controller. On closely related ASUS boards a divider sets it and tells the controller which adapter the board was built for. So it is probably a setting of the board, and another adapter should not change it. Whether the X409JA has the same divider was not checked.

| The input, if full scale is 3.0 V | The firmware takes it for | Word 3F | Bytes after `12 3F` | Input current limit |
|---|---|---|---|---|
| 1.0–1.4 V | 45 W | 0800 | `00 08` | 2.05 A |
| 1.4–2.2 V | 65 W | 0B80 | `80 0B` | 2.94 A |
| 2.2–2.6 V | 90 W | 1000 | `00 10` | 4.10 A |
| above 2.6 V | 120 W | 1500 | `00 15` | 5.38 A |

Below 1.0 V the firmware chooses 0C00 or 0E00, and the fifth word becomes `10 DE` instead of `10 CE`. That variant suits a current-sense resistor of 20 mΩ. This board has 10 mΩ, so it is not expected.

## 4. Expected bytes

A write is START, `12`, register, low byte, high byte, STOP. A read is START, `12`, register, START, `13`, low byte, high byte, STOP.

### A. Nine writes in a row as soon as the controller gets power. The most reliable part

| No. | Bytes | Register = word | Meaning according to TI |
|---|---|---|---|
| 1 | `12 3F` + see the table above | InputCurrent | current limit from the adapter, **depends on the board** |
| 2 | `12 12 08 01` | ChargeOption0 = 0108 | 800 kHz, watchdog off |
| 3 | `12 14 00 00` | ChargeCurrent = 0 | no charging |
| 4 | `12 15 00 00` | ChargeVoltage = 0 | no charging |
| 5 | `12 3B 10 CE` | ChargeOption1 = CE10 | monitoring outputs on |
| 6 | `12 37 10 96` | ChargeOption3 = 9610 | discharge limit and overcurrent protection on, battery assistance off |
| 7 | `12 3C 4E 12` | ProchotOption0 = 124E | thresholds of the "slow down" signal |
| 8 | `12 3D 3F 33` | ProchotOption1 = 333F | 6.1 A; all sources except the comparator |
| 9 | `12 39 00 02` | DischargeCurrent = 0200 | 512 mA |

### B. About half a second later, if the standby voltages came up (the time is an estimate)

| Bytes | What it is |
|---|---|
| read `12`: `08 01`; write `12 12 08 01` | economy mode cleared |
| read `3D`: `3F 33`; write `12 3D 3B 33` | adapter noticed |
| read `12`: `08 01`; write `12 12 09 01` | charging forbidden |

### C. Only with a battery: the numbers depend on it

| Bytes | What it is |
|---|---|
| address `16`/`17`: reads 16, 02; write `16 02 E4 00`; blocks 20, 22, 21; reads 1B, 1C, 18, 19 | getting to know the battery |
| `12 39 xx xx`, `12 3D xx xx` | depend on the seventh character of the maker's name (command 20). For letters `F` to `Z`: `00 28` and `3B 33`. No such writes if the name does not begin with "AS" |
| about a second later: `12 3F` as in A, `12 3C 4E 12`, `12 12 08 01`, `12 14` + current, `12 15` + voltage | **charging starts.** Current and voltage are exactly the two bytes the battery returned for commands 14 and 15 |
| then once a second: 03 08 09 0A 0B 0C 0D 0E 0F 10 11 14 15 16 17 3F 3E 3D 3C | ordinary polling of the battery |
| battery present but silent: `12 14 00 01`, `12 15 D0 20`, then `12 12 08 01` | trial charge, 256 mA and 8.4 V; after about 30 seconds `12 12 09 01` |

### D. After the power button

- Without a battery `12 12 09 01`; with a battery and charging allowed `12 12 08 01`.
- With a battery of 41 % or more and a board of 45 W or more, about a second later: a write to 37 and `12 3C 4E 32`.
  Expected is **`12 37 14 9E`**, although the emulators wrote `12 37 14 96`. The controller reads the register, sets one bit and writes it back. In a real chip bit 11, "adapter present", reads as one; the emulated charger was plain memory. `smbus --status-bit` shows the difference.

## 5. If something else appears

| What you see | What it means |
|---|---|
| both lines high all the time, no traffic | the controller did not start: supply, reset or firmware. Or the hook is on the wrong line |
| **only A, no B** | the controller is alive and waits for a standby voltage. **Measure those, do not replace the controller** |
| no acknowledgement after `12`, words of A are right, in B `00 00` and `01 00` are written | the controller is fine, the charger is silent: its supply (pin 28), soldering, the chip |
| only the first word differs | another power setting, see section 3. Not a fault |
| `10 DE` instead of `10 CE` | the firmware decided on less than 41 W: check the divider |
| other words in A at places 2–4 or 6–9 | the BIOS version is not the reason: in the emulator all five versions from asus.com send the same words. So the emulators are wrong: write it down |
| other words in B while A agrees | the charger did not return what was written: compare with the read next to it |
| no `12 14` and `12 15`, and `12 12 09 01` stays | the controller itself forbids charging. Look at the battery's answers to 14, 15, 16 |
| **after the button the traffic stops completely** | the controller hangs waiting for a power-good signal or for the chipset |

Another *order* in A would mean that the emulators are wrong: all three agree on one order.

## 6. What it would give a repairer

- **"The EC is dead" can be told from "the EC is waiting".** Nine writes without group B show that the controller works and its firmware is intact.
- **No needless replacement of the charger** when the laptop runs from the adapter but does not charge: you can see who forbade it, the controller or the battery, or whether the charger is silent.
- **The wait is endless.** If a signal does not come, there is no second try, and pressing the button again changes nothing.
- All of this is about the X409JA with EC 30A. Other boards will have other words.

<a id="result-en"></a>

## Result of the measurement

**The X409JA itself has not been measured yet.** The tables above stay as they were written.

On 31 December 2026 a sibling board was recorded instead, an ASUS X415EA with the firmware X515EAU.204: [MEASUREMENT.md](MEASUREMENT.md). For that firmware there was a prediction of its own. How the tables on this page look next to that recording:

| Section | On the X415EA |
|---|---|
| A, nine writes, 45 W row | the same bytes |
| B, six exchanges | the same bytes, after 0.63 s |
| C, silent battery `14=0100 15=20D0`, then `12=0108` | the same |
| C, "exactly the two bytes the battery returned" | **not so there:** `0E3D` became `0E00`, `2198` became `2190`. The firmware of the X409JA does not round in the emulator, so for it the line may still hold |
| C, `16 02 E4 00` | not sent when the battery is connected, because it already held this value. Sent later instead, about 0.3 s after the processor starts, at every power-on. Not explained |
| D, one word after the button | the same |
| D, from 41 %, about a second later, `12 37 14 9E` and `12 3C 4E 32` | **the same, at 41 %, after 0.96 s.** The bit that this page expected from the real chip is there |

It makes the prediction for the X409JA more likely. It does not confirm it.

Source for registers and pins: [Texas Instruments, BQ24780S, SLUSC27C](https://www.ti.com/lit/gpn/bq24780s), read on 30 December 2026.

*Compared with the working notes, part numbers and values taken from schematics were left out for publication. The expected bytes were not changed.*

---

<a id="ru"></a>

# 🇷🇺 Предсказание для логического анализатора

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

> **Записано 30 декабря 2026 года, до съёмки. На живой плате ничего из этого не проверено.**
> После съёмки таблицы не править. Результат, каким бы он ни был, дописать в последний раздел.

Что должно появиться на двух проводах между мультиконтроллером и зарядником ASUS X409JA с прошивкой EC 30A. При одинаковых условиях все три эмулятора дали одни и те же слова для групп А и Б и для начала заряда.

## 1. Куда подключаться

| Что | Где |
|---|---|
| Зарядник | маркировка SN2867RUYR, считается аналогом BQ24780S; даташита на неё нет |
| **Данные (SDA) — вывод 11, такт (SCL) — вывод 12** зарядника | таблица выводов и чертёж корпуса в даташите TI SLUSC27C, стр. 3. **На блок-схеме того же документа, стр. 15, номера переставлены: ей не верить** |
| Земля | земля платы, цеплять первой |

- К самой микросхеме не цепляться: выводы слишком близко друг к другу. Найдите на борде *своей* платы детали покрупнее на тех же линиях.
- На той же шине висит батарея. На её разъёме рядом с линиями шины стоит полное напряжение батареи: крючок туда не ставить.

## 2. Сначала мультиметр

Блок подключён, чёрный щуп на землю, красный на SDA, потом на SCL:

| Показывает | Что делать |
|---|---|
| 3,0–3,4 В на обеих | можно подключать |
| около 1,8 В | не то место или другая подтяжка, анализатор такой уровень может не увидеть |
| **выше 3,6 В** | **не подключать** |
| 0 В на одной или обеих | линия прижата или нет подтяжки. По эмуляторам, EC тогда вообще ничего не передаёт. Анализатор не нужен: искать замыкание |

- Входы анализатора никогда не ставить на 19 В, главную линию питания, батарею, собственные 6 В зарядника, управляющие выводы входных транзисторов (около 25 В) и дроссели.
- Крючки ставить и снимать только без блока и батареи.

## 3. Как записать

1. Два канала: D0 — SCL, D1 — SDA. Частота 2 МГц (хватит и 1: шина не быстрее 100 кГц), 20–25 секунд.
2. Декодер I²C с 7-битными адресами: зарядник `09`, батарея `0B`. На проводе это байты `12`/`13` и `16`/`17`.
3. **Запись 1, главная.** Батарея отключена, блок вынут на минуту. Включить запись, **потом** вставить блок. Кнопку 5 секунд не трогать.
4. **Запись 2.** То же с подключённой батареей.
5. **Запись 3.** Блок и батарея подключены, включить запись, нажать кнопку включения.

Первое слово зависит от напряжения на аналоговом входе мультиконтроллера. На близкородственных платах ASUS его задаёт делитель: он говорит, под какой блок сделана плата. Значит, это, скорее всего, настройка платы, и от другого блока она меняться не должна. Стоит ли такой делитель на X409JA, не проверено.

| На входе, если шкала 3,0 В | Прошивка считает | Слово 3F | Байты после `12 3F` | Предел тока от блока |
|---|---|---|---|---|
| 1,0–1,4 В | 45 Вт | 0800 | `00 08` | 2,05 А |
| 1,4–2,2 В | 65 Вт | 0B80 | `80 0B` | 2,94 А |
| 2,2–2,6 В | 90 Вт | 1000 | `00 10` | 4,10 А |
| выше 2,6 В | 120 Вт | 1500 | `00 15` | 5,38 А |

Ниже 1,0 В прошивка берёт 0C00 или 0E00, а пятое слово становится `10 DE` вместо `10 CE`. Этот вариант подходит к токовому резистору 20 мОм. На этой плате 10 мОм, поэтому его не ждём.

## 4. Ожидаемые байты

Запись: СТАРТ, `12`, регистр, младший байт, старший байт, СТОП. Чтение: СТАРТ, `12`, регистр, СТАРТ, `13`, младший, старший, СТОП.

### А. Девять записей подряд, как только мультиконтроллер получил питание. Самое надёжное

| № | Байты | Регистр = слово | Смысл по TI |
|---|---|---|---|
| 1 | `12 3F` + из таблицы выше | InputCurrent | предел тока от блока, **зависит от платы** |
| 2 | `12 12 08 01` | ChargeOption0 = 0108 | 800 кГц, сторож выключен |
| 3 | `12 14 00 00` | ChargeCurrent = 0 | заряда нет |
| 4 | `12 15 00 00` | ChargeVoltage = 0 | заряда нет |
| 5 | `12 3B 10 CE` | ChargeOption1 = CE10 | измерительные выходы включены |
| 6 | `12 37 10 96` | ChargeOption3 = 9610 | предел разряда и защита по току включены, помощь батареей выключена |
| 7 | `12 3C 4E 12` | ProchotOption0 = 124E | пороги сигнала «притормозить» |
| 8 | `12 3D 3F 33` | ProchotOption1 = 333F | 6,1 А; все источники, кроме компаратора |
| 9 | `12 39 00 02` | DischargeCurrent = 0200 | 512 мА |

### Б. Примерно через полсекунды, если дежурные напряжения поднялись (время — оценка)

| Байты | Что это |
|---|---|
| чтение `12`: `08 01`; запись `12 12 08 01` | снят экономичный режим |
| чтение `3D`: `3F 33`; запись `12 3D 3B 33` | блок замечен |
| чтение `12`: `08 01`; запись `12 12 09 01` | заряд запрещён |

### В. Только с батареей: числа зависят от неё

| Байты | Что это |
|---|---|
| адрес `16`/`17`: чтение 16, 02; запись `16 02 E4 00`; блоки 20, 22, 21; чтение 1B, 1C, 18, 19 | знакомство с батареей |
| `12 39 xx xx`, `12 3D xx xx` | зависят от седьмого знака имени изготовителя (команда 20). Для букв `F`–`Z`: `00 28` и `3B 33`. Имя начинается не на «AS» — этих записей нет |
| ещё примерно через секунду: `12 3F` как в А, `12 3C 4E 12`, `12 12 08 01`, `12 14` + ток, `12 15` + напряжение | **начало заряда.** Ток и напряжение — ровно те два байта, что батарея ответила на команды 14 и 15 |
| дальше раз в секунду: 03 08 09 0A 0B 0C 0D 0E 0F 10 11 14 15 16 17 3F 3E 3D 3C | обычный опрос батареи |
| батарея есть, но молчит: `12 14 00 01`, `12 15 D0 20`, затем `12 12 08 01` | пробный заряд, 256 мА и 8,4 В; примерно через 30 секунд `12 12 09 01` |

### Г. После кнопки включения

- Без батареи `12 12 09 01`; с батареей и разрешённым зарядом `12 12 08 01`.
- С батареей от 41 % и платой на 45 Вт и выше, примерно через секунду: запись в 37 и `12 3C 4E 32`.
  Ждём **`12 37 14 9E`**, хотя эмуляторы писали `12 37 14 96`. Мультиконтроллер читает регистр, ставит один бит и пишет обратно. У настоящей микросхемы бит 11, «блок есть», читается единицей, а зарядник в эмуляторе был простой памятью. Разницу показывает `smbus --status-bit`.

## 5. Если вышло не так

| Что видно | Что это значит |
|---|---|
| обе линии всё время высокие, обмена нет | мультиконтроллер не запустился: питание, сброс или прошивка. Или крючок не на той линии |
| **есть только А, группы Б нет** | мультиконтроллер жив и ждёт дежурного напряжения. **Мерить их, а не менять мультиконтроллер** |
| после `12` нет подтверждения, слова группы А правильные, в Б пишутся `00 00` и `01 00` | мультиконтроллер исправен, молчит зарядник: его питание (вывод 28), пайка, сам чип |
| отличается только первое слово | другая настройка мощности, см. раздел 3. Не поломка |
| `10 DE` вместо `10 CE` | прошивка насчитала меньше 41 Вт: проверить делитель |
| в А другие слова на местах 2–4 или 6–9 | версия BIOS ни при чём: в эмуляторе все пять версий с сайта ASUS шлют одни и те же слова. Значит, ошиблись эмуляторы: записать |
| в Б другие слова, а группа А совпала | зарядник вернул не то, что в него записали: сравнить с соседним чтением |
| нет `12 14` и `12 15`, а `12 12 09 01` стоит | мультиконтроллер сам запретил заряд. Смотреть ответы батареи на 14, 15, 16 |
| **после кнопки обмен замолчал совсем** | мультиконтроллер завис в ожидании сигнала готовности или ответа чипсета |

Другой *порядок* в группе А значил бы, что ошиблись эмуляторы: все три сошлись на одном порядке.

## 6. Что это дало бы мастеру

- **Отличить «мульт мёртв» от «мульт ждёт».** Девять записей без группы Б показывают, что мультиконтроллер работает и прошивка цела.
- **Не менять зарядник напрасно,** когда ноутбук от сети работает, а батарею не заряжает: видно, кто запретил заряд, мультиконтроллер или батарея, либо что молчит сам зарядник.
- **Ожидание бесконечное.** Сигнал не пришёл — второй попытки не будет, повторное нажатие кнопки ничего не меняет.
- Всё это про X409JA с EC 30A. У других плат слова будут свои.

<a id="result-ru"></a>

## Результат съёмки

**Сам X409JA ещё не снимали.** Таблицы выше остаются такими, как были записаны.

31 декабря 2026 года вместо него сняли родственную плату, ASUS X415EA с прошивкой X515EAU.204: [MEASUREMENT.md](MEASUREMENT.md#ru). Для той прошивки было своё предсказание. Как таблицы этой страницы выглядят рядом с той записью:

| Раздел | На X415EA |
|---|---|
| А, девять записей, строка 45 Вт | те же байты |
| Б, шесть обращений | те же байты, через 0,63 с |
| В, молчащая батарея: `14=0100 15=20D0`, потом `12=0108` | то же |
| В, «ровно те два байта, что батарея ответила» | **там не так:** `0E3D` стало `0E00`, `2198` стало `2190`. Прошивка X409JA в эмуляторе не округляет, для неё строка может быть верной |
| В, `16 02 E4 00` | при подключении батареи не посылалось: в ней это значение уже стояло. Зато посылается позже, примерно через 0,3 с после старта процессора, при каждом включении. Не объяснено |
| Г, одно слово после кнопки | то же |
| Г, от 41 %, примерно через секунду, `12 37 14 9E` и `12 3C 4E 32` | **то же, при 41 %, через 0,96 с.** Бит, который эта страница ждала от настоящей микросхемы, есть |

Предсказание для X409JA от этого стало вероятнее. Подтверждением это не считается.

Источник по регистрам и выводам: [Texas Instruments, BQ24780S, SLUSC27C](https://www.ti.com/lit/gpn/bq24780s), прочитан 30 декабря 2026 года.

*По сравнению с рабочей записью для публикации убраны номера и номиналы деталей, взятые из схем. Ожидаемые байты не менялись.*
