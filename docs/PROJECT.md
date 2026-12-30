<a id="en"></a>

# The project behind the emulator

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

A repairer and an AI agent have been keeping a common notebook on laptop repair since 26 December 2026. The emulator grew out of it. This page tells how the notebook is built, how a repair goes, what we closed together, where the agent was wrong, and how an ordinary week led to an emulated chip.

**Who is who.** *The owner* repairs laptops and owns this project. *The lead agent* is Claude Code. *Helpers* are separate AI agents that get one narrow task each.

**What to expect.** The notebook itself is private: it holds schematics and dumps that are not ours to publish. Dates and numbers come from notes made at the time. If something was not written down, this page says so. The quotations are real messages from the owner, translated.

**On this page:** [why](#why-en) · [what the notebook consists of](#base-en) · [how a repair goes](#steps-en) · [who does what](#roles-en) · [one repair in full](#example-en) · [all the repairs](#all-en) · [what worked and what did not](#lessons-en) · [five days](#days-en) · [from a doubt to an emulator](#day-en) · [what next](#next-en)

<a id="why-en"></a>

## 1. Why a repairer needs this

A modern laptop does not simply "switch on". It climbs a ladder. The adapter brings the voltage in. Two switches let it onto the board. Standby supplies appear. The embedded controller wakes up, sees the button and asks the chipset to start. The chipset allows the next group of supplies, then memory, then the processor. Each step waits for a signal from the step before.

If one step fails, everything above it stays dark. **From outside, twenty different faults look the same: a black screen.**

That is why the main question of a repair is not "which part is dead?" but **"what is the board waiting for?"** The answer shortens the search from a whole board to a few parts around one step.

What a repairer usually has:

- a schematic, if one can be found: often a hundred pages or more, and sometimes for a slightly different board;
- a *board file*, a drawing that shows where each part sits and what it is connected to;
- a multimeter and experience;
- other people's cases from well-known repair forums, which may or may not fit;
- a *donor*, a broken board with good parts on it, and the temptation to swap chips one after another.

This works, but slowly. And the knowledge gained stays in the head, in a chat or on a scrap of paper. Half a year later the same fault is searched for again.

The idea of the notebook: every repair leaves a record that helps the next one, and the agent does the part that is dull for a human. It leafs through the schematic, compares, calculates and writes down.

<a id="base-en"></a>

## 2. What the notebook consists of

It is a folder of plain text files with a history of changes. No server, no special program. State on 30 December 2026:

| Part | How much | What it is for |
|---|---|---|
| Repair records | 18 | one case, one record |
| Knowledge cards | 29 | one topic each, with steps for the bench |
| Routes by complaint | 19 | complaint → first question → first point → which card to open |
| Dangerous steps | 13 | what must be read *before* applying power, soldering, flashing |
| Resistance values | 1,179 | what is usual on a supply line, each value with its origin |
| Register of dumps | 68 | which file works, which came from a dead laptop, which is unknown |
| Scripts | 46 | dull work, see below; seven of them test the others |
| Journal | 267 entries | what was done and decided, day by day |
| Saved changes | 377 | the history lets us return to any earlier state |

There is also our own library of schematics and dumps, with an index that tells on which sheet of a schematic to look for the start-up sequence or the charger.

### A repair record

Every record has a short header that a program can read: device, board, chips, complaint in ordinary words, cause, fix, status, and how it was verified. Then come the same sections every time:

- history of the board: liquid, a fall, someone else's repair;
- readings: the point, the state of the board, the mode of the instrument, the normal value, this board, a healthy board;
- **versions**: what was suspected, which reading tested it, how it ended;
- the cause, and what proved it *before* soldering;
- **what is removed from or changed on the board right now.** This line is read again before anyone suggests applying power;
- what helped, and what slowed us down;
- **what was not checked.**

### A knowledge card

Topics so far: no input voltage, start-up sequence, a missing supply, normal resistances, Type-C, no picture, screens and how to rebuild them, batteries, embedded controllers, Intel ME, BIOS chips, checking an edited dump, blink codes, memory, SSDs, cases and paint, identifying parts, the tools themselves. The cards draw on our own repairs, open documents and experience from well-known repair forums.

**How far they can be trusted.** Each card states its own level. Four are partly confirmed on hardware. Thirteen were checked against files and documents. Twelve are still marked as assumptions. None is fully confirmed. A card is a good question to ask the board, not an answer.

### How a similar case is found

The search takes ordinary words, such as "x409 no 19v". It forgives typos and a wrong keyboard layout, and shows the text itself, not only the name of a file. The order of answers matters:

1. **Warnings first:** "the schematic under this name is for another board".
2. Our own confirmed cases for this board.
3. Everything else about this board.
4. Similar cases on *other* boards, under a separate heading, so that nobody takes a part number from them.

The first search was poor. On 44 test questions the right answer was among the first three lines only 10 times; after rework, 40 times. On 40 questions it had never seen, 30. If a search fails in a real repair, the question is added to the test list, which now has 156 entries.

### The tools

They replace dull work that is slow and easy to get wrong by hand.

| What it does | Why |
|---|---|
| compares two readings of a chip, and an edited dump with the plan of the edit | nothing outside the plan may change |
| shows the structure of a dump: regions, volumes, model, versions | to learn whose dump it is before writing it |
| edits the keyboard table, or the record of soldered memory, in a *copy* of a dump | refuses a file from another laptop |
| asks the open board file about a part or a line, and highlights a pin | the number is checked before the owner sees it |
| cuts a piece of a schematic sheet around a part | the whole sheet is too large to read |
| puts a measuring point on a photo of the real board | refuses if photo and drawing differ by more than 1 mm |
| finds the names of the start-up signals in a schematic | each manufacturer has its own names |
| tells on which boards a chip can be found | to choose a donor |
| adds a reading to the record | an old number is not overwritten, both stay |
| calculates a node: which single fault gives these readings | made on 30 December, see [below](#day-en) |

### Checks and protection

- After records are edited, a program checks them. "Solved" without "on hardware", or without the section "not checked", is an error.
- The agent cannot change or delete an original dump. It works on a copy. This is insurance against a slip, not a wall.
- A copy of the project on another disk is made automatically.
- The tools are tested on artificial files, about 1,400 checks in all by the notes.

### The rules of honesty

1. A guess is called a guess, in the chat and in the record.
2. "Solved" only after the laptop itself has worked.
3. No part number, pin or normal value from memory: only from the schematic, the board file, a data sheet or a measurement.
4. Someone else's case suggests the next point to measure. No part is replaced because of it.
5. Three versions about one spot have failed: stop. Check the board revision, the schematic and the complaint again.
6. A chip is read twice before writing. The owner writes it, or gives a direct yes.
7. If a file looks intact, that does not mean it works.

<a id="steps-en"></a>

## 3. How a repair goes, step by step

1. **Questions.** Model, board, complaint, history, what has been measured. The first question comes from the route for this complaint.
2. **The record is opened at once,** with the status "in progress".
3. **Search.** Has this happened before? Is there a schematic, a board file, a dump, and for exactly *this* revision?
4. **The first point.** The route gives a purpose, for example "the main supply line". The part and the pin are then taken from the drawing of this board.
5. **Showing the point.** The agent opens the board drawing and highlights the pin: the pin red, the rest of its line yellow. The same point is marked on a photo of the board.
6. **One measurement.** The agent names the state of the board (with or without power), the instrument, the mode, the place of *both* probes, the normal value and what each result would mean. The owner measures and types a number.
7. **The number decides.** It goes into the record. A version either lives or is crossed out, and the next point follows. An odd voltage is calculated first: which faults could give exactly this number?
8. **Before soldering** the culprit is confirmed without power. After a part is removed, one continuity test shows whether it was the right one.
9. **After the repair:** voltages, heat, battery. Then the section "not checked", and the journal.

If the owner is busy with the mouse or in another window, the agent does not take over the screen. It goes on with files and gives the next point in words.

<a id="roles-en"></a>

## 4. Who does what

| The owner | The agent |
|---|---|
| sees the board under a microscope, notices a scratch or a burnt spot | sees only the numbers and photos it is given |
| measures | says where, with what, and what each result would mean |
| solders, flashes | prepares and compares files |
| decides what is worth repairing, and when to stop | keeps the record, reminds what is still unchecked |
| doubts the agent | must check and answer with facts, not with confidence |

**One point at a time** is the owner's rule. **Points right on a photo of the real board** suited the owner best of all: a drawing of a similar board had twice led to the wrong place.

### The lead agent and its helpers

Long reading fills up a chat. The chat of one repair grew by 734 thousand tokens (a token is a small piece of text), and about 270 thousand of them were pictures. So part of the reading goes to helpers.

| Helpers | Only the lead agent |
|---|---|
| a summary of a board: where the drawing is, which sheets matter | choosing the point: part, pin, line, normal value |
| a question that needs three sheets or more | showing the point to the owner |
| the passport of a dump, comparing two dumps | conclusions from the owner's numbers |
| research for a card, several helpers with different angles | everything before a dangerous step |
| putting files in order | the record and the journal |

A helper returns a *place*, not a verdict: this sheet, this part, these words on the sheet. It must also say what it did not find and did not check. The lead agent looks at the sheet itself before the number reaches the probe. If one thing in a report proves false, the rest is not trusted until checked.

In the first trial a helper spent 12.5 minutes on one board. A spot check found no errors, and it dug out a drawing that had been missed during the repair itself.

### A fresh pair of eyes

Whoever made a thing does not judge it. Important work goes to an agent with a clean context that has not seen the reasoning, sometimes to a model from another company, with the request to find what is wrong.

- The first big review, on 27 December, gathered fifteen reports and found 22 dangerous places in cards and scripts; 21 were corrected at once.
- A later review saw that while a battery card was being shortened, a protective diode had dropped out of one step. That could have damaged the bench supply.
- On 30 December fresh checkers found a dangerous fault in the new calculator.

Several models agreeing is not proof, because they may have learnt the same mistake. A measurement is proof.

<a id="example-en"></a>

## 5. One repair in full

**Lenovo ThinkBook 14 G4, 29 December, four hours.** It starts, runs for 3–15 seconds and goes dark, with no picture. One of the two Type-C sockets had been broken, and the owner had already replaced it.

| Time | What happened | What it gave |
|---|---|---|
| 18:26 | the complaint; two readings of the BIOS chip | the readings are identical, the BIOS code is intact |
| 18:35–18:46 | seven supply lines measured without power | no short circuit |
| 18:46–18:59 | the owner flashes a BIOS from the same model, just in case; the agent puts this laptop's own data into the file | nothing changes |
| about 19:00 | **the owner connects the battery, and a picture appears** | the board is alive, the fault is in the Type-C input |
| 19:11–19:28 | the lower socket: one signal line 74 Ω to ground instead of megaohms; its supply line 9 Ω | two faults on one socket |
| 19:38 | 3 V from a bench supply onto the shorted line | 0.3 A flows, and the Type-C controller gets warm: found |
| 19:52 | the controller replaced | 150 kΩ and rising, the supply line is clean |
| 20:02 | **the owner discovers that the wrong chip had been removed earlier**: its twin stood in the mirror position | with the right chip replaced, the signal line is clean too |
| 20:06–20:43 | a false trail, see below | both sockets resoldered for nothing |
| 21:44 | the owner solders in a controller from a second donor: 50 balls, 0.4 mm apart, made with an iron, without a stencil | 20 V in all four plug positions |
| 22:23 | charging and USB work | closed |

**The agent's mistakes here,** from the report written after the repair:

- It did not suggest starting from the battery. That was the most useful test of the evening, and it should have been the first.
- It declared the protection chip innocent without checking that the right chip had been removed. One continuity test would have been enough.
- It believed the labels on a small test adapter. They were shifted by one hole. The agent announced a cause that did not exist, and the sockets were resoldered in vain. The owner compared with a working laptop, and the version collapsed.
- Twice it pushed aside the right idea, a badly soldered controller. The owner had named it first.
- It asked again about things already described, and gave several points at once when the rule says one.

Two short rules came out of this repair: look for a twin before removing a chip, and check with one continuity test that the right one is off.

<a id="all-en"></a>

## 6. All the repairs

Eighteen records: thirteen solved, two closed without a solution, three open. "Works" below means the owner's words. Figures after the repair were seldom written down.

### In the notebook, 26–30 December

**ASUS X409JA, no start.** 3.2 V instead of 19 V behind the input. One of two transistors had broken through. Which one was not written down. A replacement came from a donor board.

**The same ASUS in an X515 case, wrong letters.** 128 bytes in the controller's firmware, and later a changed BIOS version number so that Windows would not undo the repair. The number was the owner's idea. Both stories: [REPAIR_STORY.md](REPAIR_STORY.md).

**Acer Aspire 3 A315-23** (the model is taken from a catalogue). A bad power socket. The owner fitted a similar one and filed the board for it. The agent found the files and showed on the drawing where the third contact goes.

**Acer Aspire A515-57.** Did not start because of a damaged BIOS. The owner flashed it without the agent. Which file was written is not recorded. The lesson: the bad dump *looked* intact. A file check finds only gross damage.

**Dell XPS 13 7390, two boards.**
- *The first* drew nothing from Type-C. The charger chip made 2.8 V for itself instead of 5. The chip and two capacitors were resoldered, and the standby supplies came back. The board still did not start. The cause was not found, and it became a donor.
- *The second*, the former donor, had suffered from liquid and had its SSD socket torn out. The owner washed and resoldered it. Two tiny resistors had rotted away, and there was no board file for this model. The agent compared the schematic with the board of a related model and got two candidates. The owner's measurement, 47 and 100 kΩ, fitted only one of them. A missing switch gave the backlight back.
- *The last riddle:* a SATA disk was seen, an NVMe one was not. The contacts tested fine. A wire bridge on one contact of the clock pair helped. The notes blame a partly cracked trace. Strictly, only the bridge is proven.

**Lenovo ThinkBook G4, severe mechanical damage.** It hurts to look at this board. Someone had gone over it with a screwdriver: deep scratches down to bare copper. The SSD connector had been torn out together with the post the disk is screwed to, and next to the post a power trace, the one that carries the supply, was cut. The Wi-Fi connector was broken, with empty places beside it where the Wi-Fi power chip and capacitors used to be. There is no single "burnt part" here. First you have to work out what is missing at all: only bare pads are left on the board, and what stood on them has to be found in the schematic and the board file. Then you take the same parts from a donor. Some of them are smaller than a millimetre and are soldered under a microscope. Then you rebuild a trace and a pad, because otherwise there would be nothing to solder the part to. And only after all that do you learn whether it was worth it. It was: the Wi-Fi sees networks again.

The agent named the missing parts from a photo and the drawing. At first it had called the connector "melted". It had not melted, it had been broken. About the SSD connector, the post and the power trace the agent learnt only later: the owner had simply restored them without a word. How exactly is not in the notes.

There is a reason for the silence. Torn-out M.2 connectors, for the SSD and for Wi-Fi alike, come in almost all the time, so the owner hardly mentions them any more. The exception was the liquid-damaged Dell XPS 13 7390 above: there the traces had to be rebuilt, and first it had to be worked out which of them were needed and which were not.

**Lenovo ThinkBook 14 G4, Type-C.** Told above. The hardest one.

**Dell XPS 15 9575, other fans.** Two HP fans instead of the original ones. The agent matched the wires from schematics and photos, the owner joined them. Under load the temperature is fine, says the owner. There are no figures.

### Before the notebook, October–December

These were separate chats with Claude. The records were made later from short summaries, so there are few details.

- **Lenovo ThinkPad L14 Gen 2.** The map at the start of the firmware was damaged and the BIOS cut short. A prepared clean set was flashed. Which one exactly, the owner remembers only roughly.
- **HP 15-ay, four boards.** On one the embedded controller was held in reset by a bad solder joint: pressing on the pin started the board. How the joint was fixed is not recorded. The other three were healthy: without a battery they refused a 330 W adapter and started with a suitable one.
- **Dell Vostro 3568.** The disk had been connected with loose wires instead of a cable. The connections were right, but the signal wires must be twisted in pairs. After that the disk appeared.
- **HP Elite Dragonfly Chromebook.** Two broken USB-C sockets of an unusual stepped shape. Sockets from a Lenovo ThinkBook fitted.
- **ASUS ExpertBook B1400.** The Type-C firmware update stopped at 1 %. A new BIOS did not help. A new ANX7447 chip did.

### Not solved, or not confirmed

- **ASUS X415EA** in a 15-inch case: keyboard and sound. Probable causes were found in the files, but the repair was no longer needed. Not confirmed on hardware.
- **ASUS X515EA**, stopped starting after a complete image from another model had been written. The owner thinks it was repaired. There is no confirmation, so the record stays open.
- **ThinkPad T14s Gen 2** after liquid, and an **Acer Extensa** waiting for a different power socket: work has not finished.

<a id="lessons-en"></a>

## 7. What worked and what did not

**Worked**

- One point, two probes, one number.
- Points marked on a photo of the real board.
- A related board instead of a missing one, as long as every part is checked against the right schematic.
- The same measurement on a healthy board. "25 V there, 3.2 V here" says more than any table.
- Writing down failed versions. They stop us from walking in circles.

**Let us down**

- Early verdicts. A confident mistake of the agent costs the owner soldering.
- "It rings, so the trace is good." A multimeter does not show everything.
- Places named in words from someone else's drawing.
- Long messages with three variants, at the moment when the repairer has both hands full.
- Knowledge prepared in advance. It looks finished, but the board has not had its say.

<a id="days-en"></a>

## 8. Five days

**26 December.** The ASUS X409JA started, then typed the right letters, then got its new version number. The notes from a long chat became a base with records, rules and protection.

**27 December.** A day of putting things in order: the first big cards, the routes, a new search, two large reviews. Five old repairs from the chats were written down.

**28 December.** The first big test: two XPS 13 boards in one day. By the evening the second one was running. The Acer with the bad power socket was closed. The division of work with helpers was written down.

**29 December.** Two ThinkBooks, one that had been gone over with a screwdriver, one with dead Type-C chips. Both work. The XPS 13 was closed. Points on photos became the normal way of working.

**30 December.** The day of the emulator. It deserves its own chapter.

<a id="day-en"></a>

## 9. 30 December: from a doubt to an emulator

Most of the day went into cards: identifying parts, rebuilding screens, repairing cases. In the late afternoon the owner asked for research on repairing DDR4 and DDR5 modules, and then on SSDs too, with one clarification: the data does not matter, a working disk does. Eight helpers worked on it. The contacts of the slots were checked against schematics, and two cards came out.

**About 18:00.** The owner sent screenshots of a search about circuit simulators for AI agents, and a doubt:

> "…in theory you can emulate some logic, or some basic chips, or circuits from a schematic, and you should have more than enough power for that, or am I wrong?"

The agent answered: mostly right, but the limit is the input data. And it calculated a node at once: a divider by which the charger recognises the adapter, with three versions of the fault.

> "Maybe look for information about this on the internet, and test it on some pieces of schematics where, say, a part is missing, or it has rotted, or been knocked off, or burnt."

Then the thought that explains the whole experiment:

> "It's just that we often have the schematic and the data sheets for the parts, where their logic and logic diagram are often described, so your power should, in theory, be enough, and we can use this in work too."

This gave the calculator: it breaks the parts of a described circuit one by one and looks for the breakage that produces the measured numbers. The agent also read three schematic sheets by eye, 209 parts, and all of them agreed with the board file.

> "We can try testing different modes and find the limit."

The owner also showed advice from Gemini and proposed to give the same problems to different models with a clean context:

> "Just write in the brief, I guess, that this is a test, and ask them not to cheat, and add 'please'."

And had no illusions about it:

> "…only the especially strong models will cheat anyway, because they are very strong, but never mind, truly blind tests won't work out."

The problems were too easy: the best models solved almost everything. The checkers were more useful than the scores. They were fresh agents who had not seen the reasoning, and they found mistakes of the lead agent: in the answers, in the wording of the tasks and, worst of all, in the calculator. It could accuse only healthy parts and never say "I do not know". All of this is in [EXPERIMENT.md](EXPERIMENT.md).

Then came the step that made this repository:

> "If our problems are too easy for them, ask them to emulate some complex piece of a schematic… or complex logic, say, an embedded controller from its firmware and data sheet… so that we can catch it later with a logic analyser."

> "I wonder if there is enough power for that."

There was. Three models worked separately for 20–28 minutes, each wrote its own emulator, and the real firmware ran on all three. By about 18:45 the reports were ready. The best check came from the old repair: with the factory key table the emulators printed the same five wrong letters as the laptop four days earlier.

> "Amazing, I'm impressed."

> "If this is used in work, then in theory it really should take diagnostics to a completely higher level: if they managed the EC, then network, sound and other chips could, say, be calculated too, in theory, if there is a data sheet and a logic diagram."

**Here the agent had to slow down, and it is worth repeating.** The controller worked out because we had *its firmware*: the program itself told us what the chip does. For a network or sound chip there is usually no such file. From a data sheet one can calculate the *conditions* a chip needs, such as supplies, resets and clocks, but not its inner logic. And of everything the emulator says, only the keys have so far agreed with real hardware.

The owner proposed to publish the emulator separately:

> "…I think this is really quite worthy."

and came up with a test of their own:

> "Oh, by the way, I've thought of a test for the emulator: we can test it on different firmware for this Asus from the official site, because if it works, it should fit there."

**It did fit.** Eight BIOS releases from the ASUS site, 203 to 310, contain five different versions of the controller's firmware. All five reach the main loop on all three emulators without a change in the emulators. Some *scenarios* broke: they had fixed addresses inside, and in newer versions the tables had moved. One of them did not stop but quietly gave believable wrong words, which is the worst kind of failure. With the new addresses, keys and charger words agree everywhere. A check of the cores also found one real mistake, a rare form of division in Astra's core, in a place that these runs never used.

The limit of this result: it is the same program in five versions, for the same board. About other laptops it proves nothing. The tables: [VERSIONS.md](VERSIONS.md).

> "And by the way, try googling it with a subagent too, maybe something like this has existed for a long time?"

**It has.** Running the closed firmware of a laptop's controller on a computer is not a new idea: [ecsim](https://github.com/system76/ecsim) by System76 has done it since 2019, for controllers with another processor core. Separate functions of an ITE firmware with the same NDS32 core have been run too. What we did not find is only this combination: a full run of such firmware with a made-up board, for the sake of a repair, and three independent emulators compared with each other and partly with a real laptop. The search was limited, so "we did not find it" does not mean "it does not exist". The list is in the [README](../README.md#related-en).

> "The main thing is that it's clearly described how to repeat this."

That is what [REPRODUCE.md](REPRODUCE.md) is for.

<a id="next-en"></a>

## 10. What comes next

1. **A real measurement.** Connect a logic analyser to the board and compare it with [what was predicted beforehand](PREDICTION.md). Until then the charger and power button results are a prediction.
2. **If it agrees, use it at the bench:** standby power is there, the laptop does not start, so run the firmware of that board and see which signal it waits for.
3. **Try the calculator on a new repair,** where nobody knows the answer.
4. **Let real boards judge the cards.** Twenty-nine cards need readings more than they need new cards.

---

<a id="ru"></a>

# 🇷🇺 Проект, из которого вырос эмулятор

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

С 26 декабря 2026 года мастер и ИИ-агент ведут общую рабочую тетрадь по ремонту ноутбуков. Из неё и вырос эмулятор. Здесь рассказано, как она устроена, как идёт ремонт, что мы закрыли вместе, где агент ошибался и как обычная неделя привела к сэмулированной микросхеме.

**Кто есть кто.** *Владелец* чинит ноутбуки, это его проект. *Ведущий агент* — Claude Code. *Помощники* — отдельные ИИ-агенты, каждый получает одно узкое задание.

**Чего ждать.** Сама тетрадь закрыта: в ней схемы и дампы, публиковать которые мы не вправе. Даты и числа взяты из записей, сделанных тогда же. Чего не записали, о том так и сказано. Цитаты — настоящие сообщения владельца, исправлены только опечатки и знаки препинания.

**На этой странице:** [зачем](#why-ru) · [из чего состоит тетрадь](#base-ru) · [как идёт ремонт](#steps-ru) · [кто что делает](#roles-ru) · [один ремонт целиком](#example-ru) · [все ремонты](#all-ru) · [что сработало, а что подвело](#lessons-ru) · [пять дней](#days-ru) · [от сомнения до эмулятора](#day-ru) · [что дальше](#next-ru)

<a id="why-ru"></a>

## 1. Зачем это мастеру

Современный ноутбук не просто «включается», он поднимается по лестнице. Блок питания приносит напряжение. Два ключа пускают его на плату. Появляются дежурные питания. Просыпается мультиконтроллер, видит кнопку и просит чипсет стартовать. Чипсет разрешает следующую группу питаний, потом память, потом процессор. Каждая ступень ждёт сигнала от предыдущей.

Не сработала одна ступень — всё, что выше, остаётся тёмным. **Снаружи двадцать разных поломок выглядят одинаково: чёрный экран.**

Поэтому главный вопрос ремонта не «какая деталь умерла?», а **«чего ждёт плата?»**. Ответ сужает поиск с целой платы до нескольких деталей вокруг одной ступени.

Что обычно есть у мастера:

- схема, если её удалось найти: часто сто листов и больше, а иногда ещё и от чуть другой платы;
- *борда*, файл с чертежом платы: где стоит каждая деталь и с чем соединена;
- мультиметр и опыт;
- чужие случаи с известных форумов, которые могут подойти, а могут и нет;
- *донор*, неисправная плата с целыми деталями, и соблазн менять микросхемы одну за другой.

Так работать можно, но медленно. А то, что выяснили, остаётся в голове, в чате или на клочке бумаги. Через полгода ту же поломку ищут заново.

Замысел тетради: каждый ремонт оставляет запись, которая поможет следующему, а агент берёт на себя скучное для человека. Он листает схему, сличает, считает и записывает.

<a id="base-ru"></a>

## 2. Из чего состоит тетрадь

Это папка обычных текстовых файлов с историей изменений. Ни сервера, ни особой программы. Состояние на 30 декабря 2026 года:

| Часть | Сколько | Зачем |
|---|---|---|
| Записи ремонтов | 18 | один случай — одна запись |
| Карточки знаний | 29 | по одной теме, с действиями у стола |
| Маршруты по жалобам | 19 | жалоба → первый вопрос → первая точка → какую карточку открыть |
| Опасные шаги | 13 | что обязательно прочитать *до* того, как подать питание, паять или шить |
| Значения сопротивлений | 1179 | что обычно бывает на линии питания, у каждого числа указано происхождение |
| Реестр дампов | 68 | какой файл рабочий, какой снят с неисправного ноутбука, о каком не известно |
| Скрипты | 46 | скучная работа, о них ниже; семь из них проверяют остальные |
| Журнал | 267 записей | что сделали и решили, по дням |
| Сохранённые изменения | 377 | история позволяет вернуться к любому прежнему состоянию |

Ещё есть своя библиотека схем и дампов и указатель к ней: на каком листе схемы искать порядок запуска или зарядник.

### Запись ремонта

У каждой записи есть короткая шапка, которую читает программа: аппарат, плата, микросхемы, жалоба обычными словами, причина, решение, статус и чем проверено. Дальше всегда одни и те же разделы:

- история платы: залитие, удар, чужой ремонт;
- замеры: точка, состояние платы, режим прибора, норма, эта плата, исправная плата;
- **версии**: что подозревали, каким замером проверили, чем кончилось;
- причина и чем она подтверждена *до* пайки;
- **что сейчас снято с платы или изменено на ней.** Эту строку перечитывают, прежде чем предложить подать питание;
- что помогло и что тормозило;
- **что не проверено.**

### Карточка знаний

Темы на сегодня: нет входного напряжения, порядок запуска, пропало одно из питаний, нормы сопротивлений, Type-C, нет изображения, матрицы и их пересборка, батареи, мультиконтроллеры, Intel ME, микросхемы BIOS, проверка правленого дампа, коды миганий, память, SSD, корпуса и краска, опознание деталей, сами приборы. Карточки опираются на свои ремонты, открытые документы и опыт с известных форумов.

**Насколько им верить.** На каждой карточке стоит свой уровень. Четыре частично подтверждены на железе. Тринадцать сверены по файлам и документам. Двенадцать пока помечены как предположение. Полностью не подтверждена ни одна. Карточка — это хороший вопрос к плате, а не ответ.

### Как ищется похожий случай

Поиск понимает обычные слова, например «нет 19в х409». Он прощает опечатки и неверную раскладку и показывает сам текст, а не только имя файла. Важен порядок ответов:

1. **Сначала предупреждения:** «схема под этим именем — от другой платы».
2. Свои подтверждённые случаи по этой плате.
3. Остальное об этой плате.
4. Похожее на *других* платах, под отдельным заголовком, чтобы никто не взял оттуда номер детали.

Первый поиск был плох. На 44 проверочных вопросах нужное попадало в первые три строки только 10 раз, после переделки — 40. На 40 вопросах, которых он раньше не видел, — 30. Промахнулся поиск в живом ремонте — вопрос дописывают в проверочный список, сейчас в нём 156 строк.

### Инструменты

Они заменяют скучную работу, которую руками делать долго и легко ошибиться.

| Что делает | Зачем |
|---|---|
| сличает два чтения микросхемы, а правленый дамп — с планом правки | вне плана не должно измениться ничего |
| показывает строение дампа: области, тома, модель, версии | узнать, чей это дамп, до записи |
| правит таблицу клавиш или запись о распаянной памяти в *копии* дампа | от чужого файла отказывается |
| спрашивает у открытой борды про деталь или линию, подсвечивает вывод | номер проверен раньше, чем его увидит владелец |
| вырезает кусок листа схемы вокруг детали | целый лист слишком велик для чтения |
| ставит точку замера на фото настоящей платы | отказывается, если фото и чертёж расходятся больше чем на 1 мм |
| находит в схеме имена сигналов запуска | у каждого производителя они свои |
| отвечает, на каких платах есть нужная микросхема | выбрать донора |
| дописывает замер в запись | старое число не затирается, остаются оба |
| считает узел: какая одиночная поломка даёт такие замеры | сделан 30 декабря, [рассказ ниже](#day-ru) |

### Проверки и защита

- После правки записей их проверяет программа. «Решено» без «на железе» или без раздела «не проверено» — ошибка.
- Изменить или удалить исходный дамп агент не может. Он работает с копией. Это страховка от промаха, а не стена.
- Копия проекта на другом диске делается сама.
- Инструменты проверяются на искусственных файлах, по записям это около 1400 проверок.

### Правила честности

1. Догадку называть догадкой, и в чате, и в записи.
2. «Решено» — только когда заработал сам ноутбук.
3. Ни номера детали, ни вывода, ни нормы по памяти: только из схемы, борды, даташита или замера.
4. Чужой случай подсказывает следующую точку замера. Деталь из-за него не меняют.
5. Три версии об одном месте не подтвердились — стоп. Перепроверить ревизию платы, схему и саму жалобу.
6. Перед записью микросхему читаем дважды. Пишет владелец или прямо говорит «да».
7. Файл выглядит целым — это ещё не значит, что он рабочий.

<a id="steps-ru"></a>

## 3. Как идёт ремонт, по шагам

1. **Вопросы.** Модель, плата, жалоба, история, что уже мерили. Первый вопрос берётся из маршрута по этой жалобе.
2. **Запись заводится сразу,** со статусом «в работе».
3. **Поиск.** Было ли уже такое? Есть ли схема, борда, дамп, и именно ли от *этой* ревизии?
4. **Первая точка.** Маршрут называет её по назначению, например «силовая шина». Деталь и вывод берутся уже из борды этой платы.
5. **Показ точки.** Агент открывает борду и подсвечивает вывод: сам он красный, остальная линия жёлтая. Та же точка отмечается на фото платы.
6. **Один замер.** Агент называет состояние платы (с питанием или без), прибор, режим, место *обоих* щупов, норму и что будет значить каждый исход. Владелец мерит и пишет число.
7. **Решает число.** Оно идёт в запись. Версия либо живёт, либо вычёркивается, и появляется следующая точка. Странное напряжение сначала считают: какие поломки дают именно такое число?
8. **До пайки** виновника подтверждают без питания. После снятия детали одна прозвонка показывает, та ли снята.
9. **После ремонта:** напряжения, нагрев, батарея. Потом раздел «не проверено» и журнал.

Если владелец занят мышью или ушёл в другое окно, агент экран не перехватывает. Он продолжает с файлами и называет следующую точку словами.

<a id="roles-ru"></a>

## 4. Кто что делает

| Владелец | Агент |
|---|---|
| видит плату под микроскопом, замечает царапину или горелое место | видит только числа и фото, которые ему дали |
| мерит | говорит где, чем и что будет значить каждый исход |
| паяет, прошивает | готовит и сличает файлы |
| решает, что стоит чинить и когда остановиться | ведёт запись, напоминает, что ещё не проверено |
| сомневается в агенте | обязан проверить и ответить фактами, а не уверенным тоном |

**По одной точке за раз** — правило владельца. **Точки прямо на фото настоящей платы** оказались для владельца удобнее всего: чертёж похожей платы дважды привёл не туда.

### Ведущий агент и помощники

Долгое чтение забивает переписку. Чат одного ремонта вырос на 734 тысячи токенов (токен — маленький кусочек текста), и около 270 тысяч из них — картинки. Поэтому часть чтения отдаётся помощникам.

| Помощники | Только ведущий агент |
|---|---|
| справка по плате: где чертёж, какие листы важны | выбор точки: деталь, вывод, линия, норма |
| вопрос, для которого нужны три листа и больше | показ точки владельцу |
| паспорт дампа, сличение двух дампов | выводы по числам владельца |
| исследование для карточки, несколько помощников с разных сторон | всё, что перед опасным шагом |
| порядок в файлах | запись ремонта и журнал |

Помощник возвращает *место*, а не приговор: вот лист, вот деталь, вот надпись на листе. И обязан сказать, чего не нашёл и не проверил. Ведущий агент сам смотрит на лист, прежде чем число дойдёт до щупа. Одно в отчёте оказалось неверным — остальному не верят, пока не проверено.

На первой пробе помощник потратил на одну плату 12,5 минуты. Выборочная сверка ошибок не нашла, а он ещё и откопал чертёж, который в самом ремонте пропустили.

### Свежий взгляд

Кто сделал, тот сам себя не оценивает. Важную работу отдают агенту с чистым контекстом, который не видел хода рассуждений, иногда модели другой компании, с просьбой найти, что не так.

- Первое большое ревью, 27 декабря, собрало пятнадцать отчётов и нашло 22 опасных места в карточках и скриптах; 21 исправили сразу.
- Следующее заметило, что при сокращении карточки о батареях из одного шага выпал защитный диод. Это могло повредить лабораторный блок питания.
- 30 декабря свежие проверяющие нашли опасную ошибку в новом расчёте.

Согласие нескольких моделей — не доказательство: они могли выучить одну и ту же ошибку. Доказательство — замер.

<a id="example-ru"></a>

## 5. Один ремонт целиком

**Lenovo ThinkBook 14 G4, 29 декабря, четыре часа.** Стартует, работает 3–15 секунд и гаснет, картинки нет. Один из двух разъёмов Type-C был сломан, владелец его уже заменил.

| Время | Что было | Что это дало |
|---|---|---|
| 18:26 | жалоба; два чтения микросхемы BIOS | чтения одинаковы, код BIOS цел |
| 18:35–18:46 | семь линий питания промерены без напряжения | замыкания нет |
| 18:46–18:59 | владелец на всякий случай прошивает BIOS от такой же модели; агент вложил в файл данные этого ноутбука | ничего не изменилось |
| около 19:00 | **владелец подключает батарею, и появляется картинка** | плата жива, неисправен вход Type-C |
| 19:11–19:28 | нижний разъём: одна сигнальная линия 74 Ом на землю вместо мегаомов, линия питания 9 Ом | две поломки на одном разъёме |
| 19:38 | на замкнутую линию подали 3 В от лабораторного блока | ток 0,3 А, греется контроллер Type-C: нашли |
| 19:52 | контроллер заменён | 150 кОм и растёт, линия питания чистая |
| 20:02 | **владелец обнаруживает, что раньше сняли не ту микросхему**: её двойник стоял зеркально | после замены нужной сигнальная линия тоже чистая |
| 20:06–20:43 | ложный след, о нём ниже | оба разъёма перепаяны зря |
| 21:44 | владелец ставит контроллер со второго донора: 50 шариков с шагом 0,4 мм, накатаны паяльником, без трафарета | 20 В во всех четырёх положениях вилки |
| 22:23 | заряд и USB работают | закрыто |

**Ошибки агента в этом ремонте,** из отчёта, написанного после ремонта:

- Не предложил запуск от батареи. Это была самая полезная проба вечера, и она должна была быть первой.
- Объявил микросхему защиты невиновной, не проверив, та ли снята. Хватило бы одной прозвонки.
- Поверил надписям на маленьком переходнике для замеров. Они оказались сдвинуты на одну дырку. Агент назвал причину, которой не было, и разъёмы перепаяли напрасно. Владелец сравнил с исправным ноутбуком, и версия рухнула.
- Дважды отодвинул верную мысль о плохо припаянном контроллере. Первым её назвал владелец.
- Переспрашивал уже описанное и давал по несколько точек сразу, хотя правило — одна.

Из этого ремонта вышли два коротких правила: перед снятием микросхемы посмотреть, нет ли рядом двойника, а после — одной прозвонкой убедиться, что снята та.

<a id="all-ru"></a>

## 6. Все ремонты

Восемнадцать записей: тринадцать решены, две закрыты без решения, три открыты. «Работает» ниже — слова владельца. Числа после ремонта записывали редко.

### В тетради, 26–30 декабря

**ASUS X409JA, не включался.** За входом 3,2 В вместо 19 В. Пробит один из двух транзисторов, какой — не записано. Замену сняли с донора.

**Тот же ASUS в корпусе X515, не те буквы.** 128 байт в прошивке мультиконтроллера, а потом ещё и другой номер версии BIOS, чтобы Windows не отменила ремонт. Номер придумал владелец. Обе истории: [REPAIR_STORY.md](REPAIR_STORY.md#ru).

**Acer Aspire 3 A315-23** (модель взята из каталога). Плохой разъём питания. Владелец поставил похожий и подпилил под него плату. Агент нашёл файлы и показал на чертеже, куда идёт третий контакт.

**Acer Aspire A515-57.** Не включался из-за испорченного BIOS. Владелец прошил его без агента. Каким файлом — не записано. Урок: испорченный дамп *выглядел* целым. Проверка файла находит только грубые поломки.

**Dell XPS 13 7390, две платы.**
- *Первая* ничего не потребляла от Type-C. Микросхема зарядника делала себе 2,8 В вместо 5. Её и два конденсатора перепаяли, дежурные питания вернулись. Плата всё равно не стартовала. Причину не нашли, она стала донором.
- *Вторая*, бывший донор, была залита, разъём SSD вырван. Владелец отмыл её и пропаял. Два крошечных резистора сгнили, а борды для этой модели не было. Агент сравнил схему с бордой родственной модели и получил два варианта. Замер владельца, 47 и 100 кОм, подошёл только к одному. Подсветку вернул недостающий ключ.
- *Последняя загадка:* диск SATA видно, NVMe — нет. Контакты звонились как надо. Помогла перемычка на один контакт тактовой пары. В записи виновата частичная трещина дорожки. Строго говоря, доказано только, что помогла перемычка.

**Lenovo ThinkBook G4, сильные механические повреждения.** На эту плату больно смотреть. По ней прошлись отвёрткой: глубокие царапины до голой меди. Разъём SSD вырван вместе со стойкой, на которую прикручивают диск, а рядом с ней перебита силовая дорожка, по которой идёт питание. Разъём Wi-Fi сломан, возле него пустые места, где раньше стояли микросхема питания Wi-Fi и конденсаторы. Одной «сгоревшей детали» здесь нет. Сначала надо понять, чего вообще не хватает: на плате остались только голые площадки, и что на них стояло, приходится узнавать по схеме и файлу платы. Потом снять такие же детали с донора. Некоторые меньше миллиметра, паяют их под микроскопом. Потом восстановить дорожку и площадку: иначе припаивать деталь было бы не к чему. И только после этого узнаёшь, не зря ли всё это было. Не зря: Wi-Fi снова видит сети.

Чего не хватает, агент назвал по фото и чертежу. Сначала он написал, что разъём «оплавлен». Он не оплавился, его сломали. О разъёме SSD, стойке и силовой дорожке агент узнал позже: владелец просто сделал эту часть молча. Как именно, в записи нет.

У этого молчания есть причина. Выломанные разъёмы M.2, и под SSD, и под Wi-Fi, приходят практически постоянно, поэтому владелец о них уже особо и не упоминает. Исключение — залитый Dell XPS 13 7390, о котором сказано выше: там пришлось восстанавливать дорожки, а сначала понять, какие из них нужны, а какие нет.

**Lenovo ThinkBook 14 G4, Type-C.** Рассказан выше. Самый трудный.

**Dell XPS 15 9575, другие вентиляторы.** Два вентилятора HP вместо родных. Агент сопоставил провода по схемам и фото, владелец их срастил. Под нагрузкой температура в порядке, говорит владелец. Чисел нет.

### До тетради, октябрь–декабрь

Это были отдельные чаты с Claude. Записи сделаны позже по кратким сводкам, поэтому подробностей мало.

- **Lenovo ThinkPad L14 Gen 2.** Карта в начале прошивки испорчена, BIOS обрезан. Прошит готовый чистый комплект. Какой именно, владелец помнит неточно.
- **HP 15-ay, четыре платы.** На одной мультиконтроллер сидел в сбросе из-за непропая: прижали вывод, и плата стартовала. Как закрепили пайку, не записано. Остальные три были исправны: без батареи они не принимали блок на 330 Вт, а с подходящим заработали.
- **Dell Vostro 3568.** Диск подключили проводами вместо шлейфа. Соединено было верно, но сигнальные провода надо скручивать парами. После этого диск появился.
- **HP Elite Dragonfly Chromebook.** Сломаны два разъёма USB-C необычной ступенчатой формы. Подошли разъёмы от Lenovo ThinkBook.
- **ASUS ExpertBook B1400.** Обновление прошивки Type-C вставало на 1 %. Новый BIOS не помог. Помогла замена микросхемы ANX7447.

### Не решено или не подтверждено

- **ASUS X415EA** в корпусе 15 дюймов: клавиатура и звук. Вероятные причины нашли по файлам, но ремонт уже не понадобился. На железе не подтверждено.
- **ASUS X515EA**, перестал включаться после записи полного образа от другой модели. Владелец думает, что его починили. Подтверждения нет, поэтому запись открыта.
- **ThinkPad T14s Gen 2** после залития и **Acer Extensa**, который ждёт другой разъём питания: работа не закончена.

<a id="lessons-ru"></a>

## 7. Что сработало, а что подвело

**Сработало**

- Одна точка, два щупа, одно число.
- Точки, отмеченные на фото настоящей платы.
- Родственная плата вместо недостающей, если каждую деталь сверять по своей схеме.
- Такой же замер на исправной плате. «Там 25 В, здесь 3,2 В» говорит больше любой таблицы.
- Запись неудачных версий. Она не даёт ходить по кругу.

**Подвело**

- Ранние приговоры. Уверенная ошибка агента стоит владельцу лишней пайки.
- «Звонится, значит, дорожка целая». Мультиметр показывает не всё.
- Места, названные словами по чужому чертежу.
- Длинные сообщения с тремя вариантами, когда у мастера заняты обе руки.
- Знания, заготовленные впрок. Они выглядят готовыми, но плата своего слова ещё не сказала.

<a id="days-ru"></a>

## 8. Пять дней

**26 декабря.** ASUS X409JA включился, потом стал печатать правильные буквы, потом получил новый номер версии. Заметки из длинного чата стали базой с записями, правилами и защитой.

**27 декабря.** День наведения порядка: первые большие карточки, маршруты, новый поиск, два больших ревью. Записали пять старых ремонтов из чатов.

**28 декабря.** Первая большая проверка: две платы XPS 13 за день. К вечеру вторая работала. Закрыт Acer с плохим разъёмом питания. Записано, как делить работу с помощниками.

**29 декабря.** Два ThinkBook: по одному прошлись отвёрткой, у другого пробиты микросхемы Type-C. Оба работают. Закрыт XPS 13. Точки на фото стали обычным порядком работы.

**30 декабря.** День эмулятора. Он заслуживает отдельной главы.

<a id="day-ru"></a>

## 9. 30 декабря: от сомнения до эмулятора

Большая часть дня ушла на карточки: опознание деталей, пересборка матриц, ремонт корпусов. Ближе к вечеру владелец попросил исследование о ремонте планок DDR4 и DDR5, а следом и SSD, с уточнением: данные не важны, нужен рабочий диск. Работали восемь помощников. Контакты слотов сверили по схемам, вышли две карточки.

**Около 18:00.** Владелец прислал снимки поиска про симуляторы схем для ИИ-агентов и своё сомнение:

> «…в теории ты можешь сэмулировать какую-то логику, или какие-то базовые микрухи, или цепи схемы, и у тебя по идее для этого мощности за глаза, или я не прав?»

Агент ответил: в основном прав, но упираемся в исходные данные. И тут же посчитал узел: делитель, по которому зарядник узнаёт блок питания, с тремя версиями поломки.

> «Может, в интернете поищи инфу по этому поводу и потести на каких-то кусках схем, где, условно, элемента нет, или он сгнил, или сбит, или сгорел».

А потом мысль, которая объясняет весь опыт:

> «Просто учитывая, что у нас зачастую есть схема и даташиты на элементы, где зачастую описана их логика и логическая схема, — твоей мощности, по идее, должно хватить, и мы можем это использовать в работе тоже».

Так появился расчёт: он по одной «ломает» детали описанной цепи и ищет поломку, которая даёт измеренные числа. Ещё агент прочитал глазами три листа схемы, 209 деталей, и все сошлись с бордой.

> «Можно попробовать потестить разные режимы и найти предел».

Ещё владелец показал совет от Gemini и предложил дать одни и те же задачи разным моделям с чистым контекстом:

> «Просто в брифе напиши, наверное, что это испытание, и попроси не жульничать, и добавь „пожалуйста“».

И иллюзий при этом не питал:

> «…только особо сильные модели всё равно сжульничают, потому что они очень сильные, но не суть, прям слепых тестов не получится».

Задачи оказались слишком лёгкими: лучшие модели решили почти всё. Проверяющие дали больше пользы, чем баллы. Это были свежие агенты, которые не видели хода рассуждений, и они нашли ошибки у ведущего агента: в ответах, в условиях задач и, что хуже всего, в самом расчёте. Он мог обвинить одни только целые детали и ни разу не сказать «не знаю». Всё это — в [EXPERIMENT.md](EXPERIMENT.md#ru).

И тут был сделан шаг, из которого вышел этот репозиторий:

> «Если наши задачи им слишком лёгкие, попроси их сэмулировать какой-то сложный кусок схемы… или сложную логику, условно, мультиконтроллер по его прошивке и даташиту… чтоб потом отловить логическим анализатором это».

> «Мне интересно, хватит ли на такое мощности».

Хватило. Три модели работали отдельно, по 20–28 минут, каждая написала свой эмулятор, и настоящая прошивка заработала на всех трёх. Примерно к 18:45 отчёты были готовы. Лучшую проверку дал старый ремонт: с родной таблицей клавиш эмуляторы напечатали те же пять неправильных букв, что и ноутбук четырьмя днями раньше.

> «Удивительно, я впечатлён».

> «Если это использовать в работе — то это прям должно, в теории, вывести процесс диагностики на совершенно более высокий уровень, ведь если потянули ЕС, то можно и, условно, сеть, звук и прочие микрухи просчитывать, в теории, если будет даташит и логическая схема».

**Здесь агенту пришлось притормозить, и это стоит повторить.** С мультиконтроллером вышло потому, что была *его прошивка*: программа сама рассказала, что делает микросхема. У микросхем сети и звука такого файла обычно нет. По даташиту можно посчитать *условия* работы, то есть питания, сбросы и частоты, но не внутреннюю логику. А из всего, что говорит эмулятор, с настоящим железом пока сошлись только клавиши.

Владелец предложил выложить эмулятор отдельно:

> «…я считаю, что это прям весьма достойно».

и придумал свою проверку:

> «О, я тест придумал, кстати, для эмулятора: можно потестить на разных прошивках для этого асуса с офсайта, так как если он работает — он должен туда подходить».

**Подошёл.** В восьми выпусках BIOS с сайта ASUS, от 203 до 310, лежат пять разных прошивок мультиконтроллера. Все пять доходят до главного цикла на всех трёх эмуляторах, сами эмуляторы не меняли. Сломалась часть *сценариев*: в них были вписаны адреса, а в новых версиях таблицы переехали. Один сценарий при этом не остановился, а молча выдал правдоподобные неверные слова, и это худший вид сбоя. С новыми адресами клавиши и слова в зарядник сошлись везде. Сличение ядер нашло и одну настоящую ошибку: редкий вид деления в ядре Astra, в месте, которое в этих прогонах не использовалось.

Предел этого вывода: это одна и та же программа в пяти версиях, для одной и той же платы. О других ноутбуках он ничего не доказывает. Таблицы: [VERSIONS.md](VERSIONS.md#ru).

> «А кстати, попробуй погуглить ещё подагентом, может, такое уже давно есть?»

**Есть.** Запускать закрытую прошивку мультиконтроллера ноутбука на компьютере придумали не мы: [ecsim](https://github.com/system76/ecsim) от System76 делает это с 2019 года, для контроллеров с другим процессорным ядром. Отдельные функции прошивки ITE на том же ядре NDS32 тоже уже выполняли. Не нашли мы только такое сочетание: полный прогон подобной прошивки с выдуманной платой ради ремонта и три независимых эмулятора, сверенных между собой и частично с настоящим ноутбуком. Искали ограниченно, поэтому «не нашли» не значит «не существует». Список — в [README](../README.md#related-ru).

> «Главное, чтоб понятно было описано, как повторить это».

Для этого и написан [REPRODUCE.md](REPRODUCE.md#ru).

<a id="next-ru"></a>

## 10. Что дальше

1. **Настоящий замер.** Подключить к плате логический анализатор и сравнить с тем, [что предсказано заранее](PREDICTION.md#ru). До этого всё о заряднике и кнопке включения — только предсказание.
2. **Если сойдётся — в работу:** дежурное питание есть, ноутбук не стартует, значит, запустить прошивку этой платы и посмотреть, какого сигнала она ждёт.
3. **Проверить расчёт на новом ремонте,** где ответа не знает никто.
4. **Пусть карточки рассудят живые платы.** Двадцати девяти карточкам замеры нужнее, чем новые карточки.
