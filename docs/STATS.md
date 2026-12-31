<a id="en"></a>

# How much work it took: tokens, models, time

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

One laptop repairer and several AI models made three things in a little over a day: the EC emulator, the laptop simulator and the game PROGAR. The numbers were counted from the logs of the sessions themselves. **The count stops at 19:33 on 31 December 2026, local time;** later fixes and this page are not in it. The totals cover all three; the list of tasks below is about this repository, [the rest is in the neighbouring one](https://github.com/Rom1ko315/interactive-laptop-board-simulator/blob/main/docs/STATS.md#en).

## In short

- **6.00 million tokens** written by Claude, including its advisor.
- **1.48 million** tokens of GPT-6.3 Astra and **1.08 million** of the two Gemini models, reading and writing together.
- **The simulator took the most:** 59% of what Claude wrote, without the advisor. The game was the cheapest: the emulator and the study of the firmware were already there.
- **Each of the three models wrote its own emulator from scratch in 20–28 minutes.** The rest of the time went into checking, describing and hardware.
- **From the first question to the open simulator:** from 18:13 on 30 December to 19:24 on 31 December.

## Claude: tokens by project

"Written" is answers, code and thinking. "New reading" was loaded for the first time, or again after a long pause. "From cache" is the same conversation read again at every step: a huge number with no new work in it.

| Project | Answers | Written | of it thinking | New reading | From cache |
|---|--:|--:|--:|--:|--:|
| EC emulator | 567 | 1,136,695 | 279,499 | 4,741,906 | 221M |
| Live board capture | 368 | 496,381 | 123,749 | 1,689,375 | 134M |
| Laptop simulator | 1,645 | 2,990,724 | 983,992 | 19,261,168 | 675M |
| PROGAR, the game | 245 | 461,688 | 98,508 | 1,333,018 | 108M |
| **Total** | 2,825 | 5,085,488 | 1,485,748 | 27,025,467 | 1138M |

The recordings from the live board serve both the emulator and the simulator, so they have a line of their own. The repair of that laptop is in it too.

## By model

| Model | Written | New reading | From cache | Share of what Claude wrote |
|---|--:|--:|--:|--:|
| Claude Opus 5.6 | 4,141,932 | 22,862,332 | 980M | 81.4% |
| Claude Fable 5.2 | 910,484 | 3,792,767 | 156M | 17.9% |
| Claude Sonnet 5.6 | 21,720 | 276,124 | 1.45M | 0.4% |
| Claude Haiku 5.5 | 11,352 | 94,244 | 113K | 0.2% |
| Claude Fable 5.2 as the advisor | 910,835 | 14,759,335 | — | on top of the total |

The advisor is a built-in second look: it reads the whole conversation anew each time, 47 times in all, so it reads a lot.

| Model | Where | Runs | Tokens in all | of it written | Minutes |
|---|---|--:|--:|--:|--:|
| GPT-6.3 Astra | Codex | 12 | 1,476,881 | not reported | 103 |
| Gemini 4 Neon | Antigravity | 6 | 501,214 | 171,771 | 21 |
| Gemini 4 Carbon | Antigravity | 5 | 583,125 | 264,006 | 42 |

Here the cache is not included. These numbers can be compared with each other, but not with the cache of Claude.

## Time

| Project | When | Lead model | Helpers | Number of helpers | Messages of the owner |
|---|---|--:|--:|--:|--:|
| EC emulator | 30 Dec 18:13–20:28 and 21:32–21:51, 31 Dec 05:45–06:41 | 1.7 h | 3.1 h | 11 | 33 |
| Live board capture | 30 Dec 23:17 – 31 Dec 02:09 | 2.1 h | 1.0 h | 5 | 80 |
| Laptop simulator | 31 Dec 02:09–19:33, with breaks | 4.2 h | 17.8 h | 15 | 60 |
| PROGAR, the game | 31 Dec 08:32–11:47, edits 19:14–19:27 | 2.0 h | 0.5 h | 2 | 24 |

Working time is approximate: pauses over five minutes are left out. Helpers worked side by side, so their hours add up to more than the clock on the wall. Messages include pressed buttons.

## Every task of the helpers

The owner gave the ideas and the turns, did the soldering, the recordings and the measurements, and made every decision. Claude Opus 5.6 led: it wrote the tasks, read the results, ran the checks and put everything together. Everyone below got one narrow task.

### EC emulator

| Claude model | What it did | Written | New reading | Minutes |
|---|---|--:|--:|--:|
| Opus 5.6 | Its own emulator from scratch: 37.5 points of 40. The only one of the three to bring the firmware to charging; it became the base of the repository | 104,112 | 456,652 | 21 |
| Fable 5.2 | Its own emulator from scratch: 33.5 of 40. Good report on faults; charging did not start because of an invented battery name | 137,251 | 343,372 | 28 |
| Opus 5.6 | A fresh judge of the three works. Found that the words to the charger differed because of different surroundings, not because of the firmware | 55,607 | 379,641 | 10 |
| Opus 5.6 | Rewrote the emulator in a readable form; repository, tests, documents | 191,723 | 510,005 | 35 |
| Opus 5.6 | Five firmware versions of the X409JA, the owner's idea. On BIOS 305 fixed addresses gave believable wrong words; now addresses are searched for | 87,291 | 441,383 | 19 |
| Opus 5.6 | Fresh check of the finished repository | 33,443 | 279,188 | 11 |
| Opus 5.6 | Search for similar projects | 35,128 | 224,094 | 13 |
| Opus 5.6 | The story of the project and the repairs | 72,047 | 338,154 | 9 |
| Opus 5.6 | Final edits before publishing | 88,836 | 354,939 | 18 |
| Opus 5.6 | Prediction for the X415EA, written before the recording. On the live board 15 exchanges of 15 matched | 63,374 | 320,257 | 19 |
| Opus 5.6 | Checked the numbers in the description against the recordings | 21,894 | 254,288 | 4 |

| Other models | Task | Tokens in all | Minutes |
|---|---|--:|--:|
| GPT-6.3 Astra | its own emulator from scratch, 35 points of 40 | 251,899 | 20 |

### Live board capture

| Claude model | What it did | Written | New reading | Minutes |
|---|---|--:|--:|--:|
| Opus 5.6 | Recording plan: which lines and why | 38,068 | 255,801 | 11 |
| Opus 5.6 | How to show a live board | 42,646 | 219,608 | 10 |
| Opus 5.6 | Independent comparison of the recording with the prediction | 16,930 | 131,627 | 6 |
| Opus 5.6 | The page made of real recordings | 162,158 | 406,107 | 32 |
| Haiku 5.5 | Found the datasheet of the charger | 11,352 | 94,244 | 1 |

### PROGAR, the game

| Claude model | What it did | Written | New reading | Minutes |
|---|---|--:|--:|--:|
| Fable 5.2 | Second look at the plan. Warned that a frozen chip does not recover by itself | 76,428 | 295,724 | 30 |
| Sonnet 5.6 | Comments in the sources translated into English | 9,989 | 133,814 | 1 |

| Other models | Task | Tokens in all | Minutes |
|---|---|--:|--:|
| GPT-6.3 Astra | plan and memory map | 90,749 | 5 |
| GPT-6.3 Astra | code review | 46,049 | 2 |
| GPT-6.3 Astra | second code review | 28,300 | 1 |
| GPT-6.3 Astra | subtitles for the video | 38,117 | 3 |
| Gemini 4 Neon | plan of the game | 31,222 | 1.6 |
| Gemini 4 Neon | code review | 89,035 | 5.9 |
| Gemini 4 Carbon | plan of the game | 63,511 | 7.1 |
| Gemini 4 Carbon | code review | 110,502 | 9.9 |

## How the work went

1. **A contest.** Three models wrote the emulator independently, a fourth, fresh one compared them. The differences showed where the surroundings had been invented.
2. **The prediction before the measurement.** Answers were written down before the recording, before the BIOS was downloaded and before the video. On the board 15 exchanges of 15 matched; on an unknown BIOS 5 hard questions of 5 and 8 general ones of 12; on the keyboard 23 keys of 23. The down arrow, checked separately, did not match.
3. **The one who wrote it does not check it.** One finds, another fixes, a third tries to break it again.
4. **Mistakes stay in sight.** Two lines of 14,098 are not explained, and the project says so.

## What is not counted

- The owner's own talks with the models outside these sessions, among them the one where the idea of the game was born.
- A few calls that broke off or came back empty: their tokens are not in the logs.
- Everything after 19:33 on 31 December.
- The border between the recording and the simulator is drawn by the clock, at 02:09, so it is approximate.

---

<a id="ru"></a>

# Сколько работы на это ушло: токены, модели, время

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md)

Один мастер по ноутбукам и несколько нейросетей за сутки с небольшим сделали три вещи: эмулятор мультиконтроллера, симулятор ноутбука и игру PROGAR. Числа посчитаны по записям самих сессий. **Счёт остановлен в 19:33 31 декабря 2026 года, время местное:** более поздних правок и этой страницы в нём нет. Итоги общие на всё, а список заданий ниже — про этот репозиторий, [остальное в соседнем](https://github.com/Rom1ko315/interactive-laptop-board-simulator/blob/main/docs/STATS.md#ru).

## Коротко

- **6,00 млн токенов** написал Claude вместе с советником.
- **1,48 млн** токенов у GPT-6.3 Astra и **1,08 млн** у двух Gemini, чтение и ответ вместе.
- **Больше всего ушло на симулятор:** 59 % написанного Claude, без советника. Дешевле всех обошлась игра: эмулятор и разбор прошивки к ней уже были.
- **Свой эмулятор с нуля каждая из трёх моделей написала за 20–28 минут.** Остальное время ушло на проверку, описание и железо.
- **От первого вопроса до открытого симулятора:** с 18:13 30 декабря до 19:24 31 декабря.

## Claude: токены по проектам

«Написано» — ответы, код и размышления. «Новое чтение» — загруженное впервые или заново после долгой паузы. «Из кеша» — та же переписка, которую модель перечитывает на каждом шаге: число огромное, но новой работы в нём нет.

| Проект | Ответов | Написано | из них размышления | Новое чтение | Из кеша |
|---|--:|--:|--:|--:|--:|
| Эмулятор | 567 | 1 136 695 | 279 499 | 4 741 906 | 221 млн |
| Съёмка с живой платы | 368 | 496 381 | 123 749 | 1 689 375 | 134 млн |
| Симулятор ноутбука | 1 645 | 2 990 724 | 983 992 | 19 261 168 | 675 млн |
| Игра PROGAR | 245 | 461 688 | 98 508 | 1 333 018 | 108 млн |
| **Всего** | 2 825 | 5 085 488 | 1 485 748 | 27 025 467 | 1138 млн |

Записи с живой платы нужны и эмулятору, и симулятору, поэтому у них своя строка. В неё же попал и ремонт того ноутбука.

## По моделям

| Модель | Написано | Новое чтение | Из кеша | Доля написанного Claude |
|---|--:|--:|--:|--:|
| Claude Opus 5.6 | 4 141 932 | 22 862 332 | 980 млн | 81,4 % |
| Claude Fable 5.2 | 910 484 | 3 792 767 | 156 млн | 17,9 % |
| Claude Sonnet 5.6 | 21 720 | 276 124 | 1,45 млн | 0,4 % |
| Claude Haiku 5.5 | 11 352 | 94 244 | 113 тыс. | 0,2 % |
| Claude Fable 5.2, советник | 910 835 | 14 759 335 | — | сверх итога |

Советник — встроенный второй взгляд. Он каждый раз читает весь разговор заново, всего 47 раз, поэтому чтения у него так много.

| Модель | Где | Запусков | Всего токенов | из них написано | Минут |
|---|---|--:|--:|--:|--:|
| GPT-6.3 Astra | Codex | 12 | 1 476 881 | не разделено | 103 |
| Gemini 4 Neon | Antigravity | 6 | 501 214 | 171 771 | 21 |
| Gemini 4 Carbon | Antigravity | 5 | 583 125 | 264 006 | 42 |

Кеш здесь не включён. Эти числа можно сравнивать между собой, а с кешем Claude — нельзя.

## Время

| Проект | Когда | Главная модель | Помощники | Сколько помощников | Сообщений владельца |
|---|---|--:|--:|--:|--:|
| Эмулятор | 30.12 18:13–20:28 и 21:32–21:51, 31.12 05:45–06:41 | 1,7 ч | 3,1 ч | 11 | 33 |
| Съёмка с живой платы | 30.12 23:17 – 31.12 02:09 | 2,1 ч | 1,0 ч | 5 | 80 |
| Симулятор ноутбука | 31.12 02:09–19:33, с перерывами | 4,2 ч | 17,8 ч | 15 | 60 |
| Игра PROGAR | 31.12 08:32–11:47, правки 19:14–19:27 | 2,0 ч | 0,5 ч | 2 | 24 |

Время работы примерное: паузы длиннее пяти минут не считаются. Помощники работали одновременно, поэтому их часов больше, чем прошло на стене. Сообщения посчитаны вместе с нажатыми кнопками.

## Каждое задание помощников

Владелец давал идеи и повороты, паял, снимал записи, мерил и принимал все решения. Claude Opus 5.6 вёл работу: писал задания, читал результаты, запускал проверки и сводил всё вместе. Каждый ниже получал одно узкое задание.

### Эмулятор

| Модель Claude | Что сделал | Написано | Новое чтение | Минут |
|---|---|--:|--:|--:|
| Opus 5.6 | Свой эмулятор с нуля: 37,5 балла из 40. Единственный из трёх довёл прошивку до заряда, стал основой репозитория | 104 112 | 456 652 | 21 |
| Fable 5.2 | Свой эмулятор с нуля: 33,5 из 40. Хорошо описал отказы; заряд не пошёл из-за выдуманного имени батареи | 137 251 | 343 372 | 28 |
| Opus 5.6 | Свежий судья трёх работ. Нашёл, что слова заряднику расходились из-за разного окружения, а не из-за прошивки | 55 607 | 379 641 | 10 |
| Opus 5.6 | Переписал эмулятор в читаемый вид; репозиторий, тесты, описания | 191 723 | 510 005 | 35 |
| Opus 5.6 | Пять версий прошивки X409JA, идея владельца. На BIOS 305 вшитые адреса дали правдоподобные неверные слова; теперь адреса ищутся сами | 87 291 | 441 383 | 19 |
| Opus 5.6 | Свежая проверка готового репозитория | 33 443 | 279 188 | 11 |
| Opus 5.6 | Поиск похожих проектов | 35 128 | 224 094 | 13 |
| Opus 5.6 | Рассказ о проекте и ремонтах | 72 047 | 338 154 | 9 |
| Opus 5.6 | Последние правки перед публикацией | 88 836 | 354 939 | 18 |
| Opus 5.6 | Предсказание для X415EA, записано до съёмки. На живой плате совпали 15 обращений из 15 | 63 374 | 320 257 | 19 |
| Opus 5.6 | Сверил числа в описании с записями | 21 894 | 254 288 | 4 |

| Другие модели | Задание | Всего токенов | Минут |
|---|---|--:|--:|
| GPT-6.3 Astra | свой эмулятор с нуля, 35 баллов из 40 | 251 899 | 20 |

### Съёмка с живой платы

| Модель Claude | Что сделал | Написано | Новое чтение | Минут |
|---|---|--:|--:|--:|
| Opus 5.6 | План съёмки: какие линии снимать и зачем | 38 068 | 255 801 | 11 |
| Opus 5.6 | Как показать живую плату | 42 646 | 219 608 | 10 |
| Opus 5.6 | Независимая сверка записи с предсказанием | 16 930 | 131 627 | 6 |
| Opus 5.6 | Страница по настоящим записям | 162 158 | 406 107 | 32 |
| Haiku 5.5 | Нашёл даташит зарядника | 11 352 | 94 244 | 1 |

### Игра PROGAR

| Модель Claude | Что сделал | Написано | Новое чтение | Минут |
|---|---|--:|--:|--:|
| Fable 5.2 | Второй взгляд на план. Предупредил, что зависшая микросхема сама не очнётся | 76 428 | 295 724 | 30 |
| Sonnet 5.6 | Комментарии исходников переведены на английский | 9 989 | 133 814 | 1 |

| Другие модели | Задание | Всего токенов | Минут |
|---|---|--:|--:|
| GPT-6.3 Astra | план и карта памяти | 90 749 | 5 |
| GPT-6.3 Astra | ревью кода | 46 049 | 2 |
| GPT-6.3 Astra | повторное ревью | 28 300 | 1 |
| GPT-6.3 Astra | субтитры к видео | 38 117 | 3 |
| Gemini 4 Neon | план игры | 31 222 | 1,6 |
| Gemini 4 Neon | ревью кода | 89 035 | 5,9 |
| Gemini 4 Carbon | план игры | 63 511 | 7,1 |
| Gemini 4 Carbon | ревью кода | 110 502 | 9,9 |

## Как шла работа

1. **Соревнование.** Три модели независимо написали эмулятор, четвёртая, свежая, сравнила. Расхождения показали, где придумано окружение.
2. **Предсказание раньше замера.** Ответ записывали до съёмки, до скачивания BIOS и до видео. На плате сошлось 15 обращений из 15; на незнакомом BIOS — 5 трудных вопросов из 5 и 8 общих из 12; на клавиатуре — 23 клавиши из 23. Стрелка вниз, проверенная отдельно, не сошлась.
3. **Проверяет не тот, кто писал.** Один находит, другой исправляет, третий пробует сломать снова.
4. **Ошибки остаются на виду.** Две строки из 14 098 не объяснены, и так и написано.

## Что не посчитано

- Разговоры владельца с моделями вне этих сессий, в том числе тот, где родилась идея игры.
- Несколько вызовов, которые оборвались или вернулись пустыми: их токенов в журналах нет.
- Всё после 19:33 31 декабря.
- Граница между съёмкой и симулятором проведена по времени, 02:09, поэтому она примерная.
