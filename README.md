<!-- Language: English first, Русский ниже -->
<a id="en"></a>

# ITE EC Emulator

**🇬🇧 English** · [🇷🇺 Русский](#ru)

**Runs the firmware of a laptop's embedded controller on an ordinary PC, to find out what the motherboard is waiting for when it does not start.**

It is a small Python program: no installation, no dependencies, no cloud, nothing is sent anywhere. It was written for one laptop, the ASUS X409JA, and also runs the firmware of its siblings X415EA and X515EA. Three AI models each wrote such an emulator from scratch as an experiment; this repository holds the best one, cleaned up, plus the other two for comparison and the whole story.

> ⬇️ **Download (zip, no install, needs Python 3.10+) → [latest release »](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest)**
>
> 🖥️ **See it with a face → [Interactive Laptop Board Simulator »](https://github.com/Rom1ko315/interactive-laptop-board-simulator)**: a whole ASUS X415EA around this emulator. [Run it in your browser](https://rom1ko315.github.io/interactive-laptop-board-simulator/)
>
> 📖 **Step by step → [docs/REPRODUCE.md](docs/REPRODUCE.md)** · **The project behind it → [docs/PROJECT.md](docs/PROJECT.md)**
>
> 🧪 **Tested on:** Windows 11, Python 3.14; all five versions of the ASUS X409JA controller firmware (BIOS 203–310 from asus.com); six versions for the X415EA and X515EA
>
> 🔬 **Checked on a real board:** on 31 December 2026 a logic analyser recorded an ASUS X415EA. The first 15 exchanges with the charger agreed with the prediction byte for byte. Photos, screenshots and all the misses → [docs/MEASUREMENT.md](docs/MEASUREMENT.md)
>
> 🕹️ **Micro Claude OS & a benchmark:** the same controller now runs a shooter *and* a Dhrystone benchmark — about **4.2 DMIPS**, 386-class — while the laptop keeps working normally → [Micro Claude OS](demo/README.md) · [the numbers](docs/DHRYSTONE.md)
>
> ⚠️ **Only part of the result was confirmed on a real laptop, and the firmware is not included** — see [limits](#limits-en) and [rights](#note-en).

**On this page:** [start here](#intro-en) · [🔥 the game inside the controller](#progar-en) · [🕹️ Micro Claude OS & Dhrystone](#demo-en) · [🤖 the AI models](#ai-en) · [repeat it in 5 minutes](#reproduce-en) · [what came out](#results-en) · [**checked on a real board**](#measured-en) · [five firmware versions](#versions-en) · [the project behind this](#project-en) · [repairs](#repairs-en) · [how we got here](#how-en) · [what comes next](#next-en) · [in the owner's words](#words-en) · [related work](#related-en) · [limits](#limits-en) · [for developers](#dev-en) · [rights and risks](#note-en)

---

<a id="intro-en"></a>

## New to this? Start here

**A laptop has a second, tiny computer inside.** It is a separate chip on the motherboard called the *embedded controller*, or EC. It works even when the laptop is off. It reads the keyboard and the power button, decides when to charge the battery, and switches on the supply voltages of the board one after another, in a strict order. Think of a caretaker in a building at night: everyone is asleep, but somebody has to unlock the doors in the right order in the morning.

**The EC follows a program, called *firmware*.** It is stored in a chip on the board. When a laptop does not start, the EC may have stopped at some step, waiting for a signal that never comes. From outside you see a black screen. But the step is written in the firmware. If you run that same firmware separately and watch it, you can learn what it waits for instead of guessing.

**An *emulator* is a program that pretends to be another device.** This one pretends to be the EC chip. The firmware inside is real. Everything around it is made up: the motherboard, the battery, the chip that charges it, and all the delays. We decided what they answer.

**Why this is hard:**

- The full description of this chip does not seem to be publicly available.
- There is no readable program text inside, only 128 KB of bare numbers.
- The processor type (Andes NDS32) is rare. Its model had to be written from zero.
- The firmware executes about 250,000 instructions just to get ready. One wrong instruction, and everything after it is nonsense.
- The made-up surroundings must answer believably, or the firmware simply stops and waits.

**What was surprising.** Three AI models worked separately, 20–28 minutes each. Given the same surroundings, all three emulators behaved alike in everything we compared. And a part of the answer matched a real laptop: five keys printed exactly the wrong letters that the owner of this project had seen four days earlier on the machine.

**What a repairer gets.** The place to measure first. For example: "the EC has switched on these lines and is waiting for that signal, so measure there" instead of ten measurements in a row.

**What it cannot do.** It does not see cracks, bad solder joints or liquid damage. It knows nothing about chips whose firmware we do not have. And only a part of its answers has been compared with [a real board](#measured-en).

| Word | Meaning |
|---|---|
| EC | embedded controller, the small always-on computer described above |
| Firmware | the program stored inside a device |
| Dump | a file with everything read out of a memory chip |
| Keyboard matrix | keys sit on a grid of wires; a table in the firmware says which crossing is which letter |
| SMBus | two wires over which the EC talks to the battery and the charger |
| Charger | the chip that takes power from the adapter and charges the battery |
| Logic analyser | a device that records the signals on such wires |
| SHA-256 | a fingerprint of a file: same fingerprint, same file |

<a id="progar-en"></a>

> # 🔥 A first-person shooter now runs INSIDE the keyboard controller
> ## It does NOT run on the Core i3. The i3 only puts the picture on the screen.
>
> [![PROGAR on a real ASUS X415EA](progar/media/play.gif)](progar/README.md)
>
> On 31 December 2026 **PROGAR**, our own shooter in the spirit of Doom, started on a real ASUS X415EA. The world, the walls, the enemies and the keys are all calculated by the **ITE IT5125**, the little chip that reads the keyboard and charges the battery, and it goes on doing both. About 15 frames per second, 11.7 KB of code, 804 bytes of memory. From the first idea about simulation to this picture: about sixteen hours.
>
> 🎬 **[Watch the video](https://www.youtube.com/watch?v=xEATdScgVQU)** · 📖 **[How it works and how to repeat it](progar/README.md)** · ⬇️ **[Files and scripts](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest)**

<a id="demo-en"></a>

> # 🕹️ It grew into a tiny system — and a benchmark settled the "486" question
> ## "Micro Claude OS": a boot splash, a menu and apps (the shooter, a wire game, Dhrystone, Morse, a shell) in the empty tail of the controller's firmware. And the laptop keeps working completely normally — keyboard, charging and all.
>
> On 1 January 2027 the combined image started on a real ASUS X415EA. The same chip also ran **Dhrystone 2.1**, the classic benchmark: the controller measures about **4.2 DMIPS** — not a 486 as the video guessed, but close to a **386**. The Core i3 beside it is about **4 200×** faster.
>
> | Processor | DMIPS | |
> |---|---:|---|
> | Core i3-1115G4, one core | ≈17 840 | measured here |
> | 486DX-40 | ≈20 | interpolated from neighbours |
> | **ITE IT5125E** | **≈4.2** | **measured here** |
> | 386DX-40, no optimisation | ≈4.5 | reference |
>
> 📖 **[Micro Claude OS: how it works and how to repeat it](demo/README.md)** · 📊 **[Dhrystone: ITE vs 386 vs 486 vs Core i3](docs/DHRYSTONE.md)** · 🖼️ **[Photos from the laptop](docs/GALLERY.md)**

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
> They also made mistakes, and mostly caught each other's: [the list](progar/README.md#mistakes-en).

<a id="reproduce-en"></a>

## Reproduce it in 5 minutes

You need a computer and [Python](https://www.python.org/downloads/) 3.10 or newer. On Windows, the big button on that page gives the "Python install manager": install it, and the `python` command will fetch Python itself the first time you use it. If you choose the standalone installer instead, tick "Add python.exe to PATH" in its first window. Nothing here touches your own laptop's BIOS: files are only read.

**1.** Download the ZIP from the [latest release](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest) and unpack it. Open the unpacked folder `ite-ec-emulator`, the one with `README.md` inside. On Windows, click the address bar of the folder, type `powershell` and press Enter. A window for commands opens. (On Linux and macOS, open a terminal there and type `python3` instead of `python`.)

**2.** Get the firmware. This downloads 5 MB from the ASUS website and cuts the needed 128 KB out of it:

```
python -m ec_emulator fetch
```

You should see `SHA-256 of the ZIP: matches`, and the last line `Saved to firmware\ec.bin`.

**3.** Run the whole experiment. It takes about 15 seconds:

```
python -m ec_emulator check
```

You should see seven lines starting with `[OK]` and this at the end (the seconds will differ):

```
RESULT: 7 of 7 checks agree with the published results (13 s)
```

**4.** See the part that was confirmed on the real laptop:

```
python -m ec_emulator hardware-check
```

```
An X515 keyboard on an X409JA board. What each key prints:
key pressed   KSO,KSI   emulator   real laptop
R              6,6      G          G
5              6,4      T          T
4              6,5      Y          Y
8             10,5      W          W
9              8,5      U          U
```

The columns: the key you press, its place on the grid of wires (column, row), what the emulator printed, what the real laptop printed. Eight more keys follow, which were not pressed on the laptop, and then the line `5 of 5 keys pressed on the real laptop agree`.

You press R and get G. That is not a mistake of the emulator: the laptop had a keyboard from another model, and [this is what it really did](docs/REPAIR_STORY.md).

**5.** See the laptop fail to start because one signal never comes:

```
python -m ec_emulator power-fail
```

Near the end it says:

```
25 seconds later: stage code 56, waiting for I2 (main rails good)
```

How to read this line. **Stage code** is a number that the firmware itself writes into its memory before each step of the start-up, like a bookmark; 56 is the step it has stopped at. **I2** is the name of one pin of the controller chip: group I, number 2. Over it the board should report "the main supplies are good". What the pin is for is our guess from the behaviour of the firmware. The firmware waits forever and never tries again.

**How to tell that you got the same result:** the fingerprint of the firmware is `70c4522b…c024`; the start-up takes 247,340 instructions and ends at address `0x3036`; keys R 5 4 8 9 print G T Y W U; the first nine words sent to the charger are `3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200`.

**It did not work?** No download, your own dump, comparing all three emulators, repeating the test of the AI models: [docs/REPRODUCE.md](docs/REPRODUCE.md).

<a id="results-en"></a>

## What came out

| What was asked | What the firmware did in the emulator | How sure |
|---|---|---|
| Does it start? | Reached its main loop after 247,340 instructions, no unknown instruction | three emulators |
| Which code does each key send? | 95 positions send a code with the factory key table, 109 with the X515 table | three emulators; **five keys on a real X409JA, five more on an X415EA** |
| What is sent to the charger? | Nine words at start, then a different set for every event: adapter in or out, battery found, charging, full | three emulators under the same conditions, for the main events; **on a real board only for the sibling X415EA, [see below](#measured-en)** |
| What does the power button do? | Twelve pin changes in a fixed order | three emulators for the order; the times are not confirmed |
| What if a "power is good" signal is missing? | Waits forever, no retry, and all talk with the charger and battery stops | waiting: three emulators, for two of the signals; silence on the bus: this emulator only |

The last line is useful at the bench: the power light is on, the screen is black, and the two bus wires are silent. That would mean the EC is alive and waiting, so there is no reason to replace it.

The three models, one run each, scored by a separate fresh checker:

| | Opus 5.6 | Astra 6.3 | Fable 5.2 |
|---|---|---|---|
| Time | 22 min | 20 min | 28 min |
| Score out of 40 | 37.5 | 35 | 33.5 |

One run per model: a difference of one or two points proves nothing. The task word for word, all the tables, and the mistakes, including those of the people and models who wrote the tests: [docs/EXPERIMENT.md](docs/EXPERIMENT.md).

📊 Tokens, models, hours and every task, for the emulator, the live board and the game: **[docs/STATS.md](docs/STATS.md)**

**A riddle solved: the silent "." key.** With the X515 keyboard, "." and "Num ." sent nothing when pressed, only when released. It is not a fault. The firmware holds back two places of the key grid until the computer tells it "I am ready", with the command `93 00`. After that both keys print. On the factory keyboard the same two places are F9 and the left arrow. See it with your own eyes: `python -m ec_emulator quiet-keys`. Who sends the command on a real laptop, the BIOS or Windows, we do not know.

<a id="measured-en"></a>

## Checked on a real board

![A laptop with eight wires soldered to its board and a logic analyser](docs/measurement/wired.jpg)

In the night of 31 December 2026 we soldered eight wires to the board of a working **ASUS X415EA** (controller marked **ITE IT5125E-128**, second line 2131-CXA) and recorded what the controller really says. What the emulator expected had been written down before.

| | Predicted | On the board |
|---|---|---|
| Adapter plugged in, the first 15 exchanges with the charger | 15 | **15 of 15, byte for byte, in the same order** |
| The setting that changes with the battery charge | from 41 %, about a second later (from the X409JA firmware) | **41 %, 0.96 s later, the same two words** |
| Five keys with foreign firmware | `r l 5 8 3` | **`r l 5 8 3`** |
| Power button, three times | sensor wakes up, one word to the charger | the same words, but we had written down the wrong order |
| Adapter pulled out | three words | **two of them wrong the first time.** We had calculated for a laptop that is switched off. Corrected, the second time all three agreed |
| Current and voltage for charging | exactly what the battery asks for | **not exactly:** this firmware drops the low bits |
| A write into the battery at every power-on | nothing | **it is there, and the emulator does not do it.** Not explained yet |

**What it means.** In the words to the charger we found no difference between the emulated firmware and the real one under the same conditions. The mistakes there were in the conditions we had given it, or in our notes. Those words and their order can be believed, pauses only sometimes.

**Before and after.** The version written before anybody had seen a real signal, once given the answers of the real battery, repeats 10 of the 12 recordings, 11 with one option switched on. The difference was one read-only bit of the charger that we had modelled wrongly; now it is 12 of 12. The processor core did not need a single change. [What agreed, what differed, what was a mistake](docs/MEASUREMENT.md#before-after-en).

**What it does not mean.** This was a sibling board with another firmware. The X409JA itself has not been measured.

Repeat it without a laptop, with a BIOS file from asus.com:

```
python -m ec_emulator extract X515EAAS316.zip --out firmware/x515ea309.bin
python -m ec_emulator measured
```

The file is BIOS 316 for the X515EA, 8.4 MB, from its support page. [Step by step](docs/MEASUREMENT.md#repeat-en). The command needs version 1.1.0 or newer.

![The live board: a page built from the recordings, at the moment when the processor starts](docs/measurement/live-start.jpg)

The whole evening, with [every soldering point and its signal](docs/MEASUREMENT.md#points-en), the trouble with a cheap analyser, a healthy start-up step by step, the fan held by a finger and every miss: **[docs/MEASUREMENT.md](docs/MEASUREMENT.md)**.

<a id="versions-en"></a>

## The same test on five firmware versions

This test was the owner's idea: if the emulator really works, it must also run the other firmware for this laptop from the ASUS website. There are eight BIOS releases there, 203 to 310. Inside them are five different versions of the controller's firmware.

```
python -m ec_emulator versions --fetch
```

This downloads the versions you do not have yet (27 MB for all five), runs every check on each of them in about half a minute, and prints a table:

```
EC version                     30A        30B        30C           30E           30F
BIOS on asus.com               203, 300   301, 303   305, 306      308           310
address of the key table       16B58      16B58      16B60         16B88         167DC
instructions to the main loop  247,340    247,340    247,343       247,343       247,359
keys that send a code          95         95         95            95            95
X515 keys R 5 4 8 9 print      G T Y W U  G T Y W U  G T Y W U     G T Y W U     G T Y W U
charger, first nine words      as in 300  as in 300  as in 300     as in 300     as in 300
charger, start of charging     as in 300  as in 300  as in 300     as in 300     as in 300
power button                   J6 early   J6 late    J6 late, LED  J6 late, LED  J6 late, LED
missing signal I2              waits, 56  waits, 56  waits, 56     waits, 56     waits, 56
missing signal I3              waits, 57  waits, 57  waits, 57     waits, 57     waits, 57
two quiet keys after 93 00     wake up    wake up    wake up       wake up       wake up
```

- **All five start,** and nothing in the processor core had to be changed for it.
- **What matters to a repairer is the same in all of them:** the keys, the words to the charger, the endless wait for a missing signal. ASUS changed small things: pin J6 switches later, and from 30C on an LED blinks until the computer reports that it is ready.
- **The most useful part was a failure.** The first version of this program had the addresses of BIOS 300 built in. In BIOS 305 and 308 the tables had moved by a few bytes. The program did not crash. It calmly printed wrong words for the charger, `3F=0E00` and `3B=DE10` instead of `3F=0800` and `3B=CE10`, as if ASUS had changed the settings. A mistake that looks like a result is worse than a crash.
- **Now it checks first.** It recognises the five versions by their fingerprint. In any other firmware it searches the code for the addresses. What it cannot find it does not guess: it says so and refuses to draw conclusions.

This proves less than it seems. It is one program in five versions, for one laptop. About other laptops it says nothing. All the details: [docs/VERSIONS.md](docs/VERSIONS.md).

<a id="project-en"></a>

## The project behind this

This emulator is a by-product. The main thing is a private notebook for laptop repair, kept by two: a repairer and an AI agent (Claude Code).

**Who does what.** The owner measures, solders and flashes. The agent cannot hold a probe and does not see the board. It reads schematics, board files and firmware dumps, names **one point at a time** (which instrument, where to put both probes, what each result would mean), waits for the number, and writes everything down.

**What is inside** (30 December 2026): 18 repair records, 29 knowledge cards, a table of 19 routes "complaint → first question → first point", 46 small Python scripts, a journal, and a search that understands ordinary words and typos. The cards draw on our own repairs, on open documents and on experience from well-known repair forums.

**The rules that matter most:**

- A guess is called a guess.
- "Solved" is written only after the laptop itself has worked. A script checks the records for this.
- Three versions about the same spot have failed: stop and check the starting facts, do not invent a fourth.
- Original dumps are never changed. Writing to a chip is the owner's decision.

**Honestly:** none of the 29 cards is fully confirmed on hardware yet; four are confirmed in part. They were collected in five days and are waiting for real boards.

The notebook itself stays closed: it holds schematics and dumps that are not ours to publish. How it is built and how the work goes, in detail: [docs/PROJECT.md](docs/PROJECT.md).

Thank you to the repairers who share their experience on well-known forums. Without their generosity there would be much less to start from.

<a id="repairs-en"></a>

## Repairs we closed together

A *donor* is a broken board from which good parts are taken. "Confirmed" mostly means the owner's words: "it works". Where there are numbers, they are given.

| Laptop | Complaint | What was found and done | Confirmed by | The agent's part |
|---|---|---|---|---|
| ASUS X409JA | does not start | a broken input transistor; replaced from a donor | voltage is back, it starts | read the board file, named the suspect from the readings |
| the same, in an X515 case | keys type wrong letters | the key table in the controller's firmware; 128 bytes replaced | five wrong letters predicted in advance, then the keyboard worked | found the table, made the file |
| Lenovo ThinkBook 14 G4 | starts and dies, Type-C faulty | two dead Type-C chips; replaced, with both sockets | 20 V in all four plug positions, charging, USB | led the search, with costly mistakes |
| Lenovo ThinkBook G4, another board | severe mechanical damage: someone had gone over the board with a screwdriver; scratches down to the copper; the SSD connector torn out together with its mounting post, a power trace cut, the Wi-Fi connector broken, tiny parts torn off | the missing parts taken from a donor; the SSD connector, the post, the traces and a pad rebuilt | Wi-Fi sees networks | named the missing parts from a photo; the SSD connector, the post and the power trace the owner restored alone |
| Dell XPS 13 7390 | liquid damage, no backlight, SSD socket torn out | the missing backlight switch, two rotted resistors, SSD and Type-C sockets, a wire bridge | works normally, no figures | worked out what should stand on the empty places |
| Dell XPS 15 9575 | needed other fans | two HP fans joined to the original cable | work, temperature is fine under load, no figures | worked out which wire goes where |
| Acer Aspire 3 A315-23 (model from a catalogue) | bad power socket | a similar socket, the board filed to fit | works, no figures | small: files and one contact |
| Acer Aspire A515-57 | does not start | damaged BIOS; the owner flashed it | starts | none in the repair, compared files afterwards |
| ASUS ExpertBook B1400 ¹ | Type-C firmware update hangs at 1 % | dead ANX7447 chip, replaced from a donor | works | advice in a chat |
| HP Elite Dragonfly Chromebook ¹ | both USB-C sockets broken, one burnt | sockets from a Lenovo ThinkBook fitted | works | advice in a chat |
| Dell Vostro 3568 ¹ | disk on hand-soldered wires not seen | each signal pair had to be twisted | the disk works | advice in a chat |
| HP 15-ay, four boards ¹ | do not start | one: a bad joint on the controller. Three were healthy, the 330 W adapter did not suit them | all four started | advice in a chat |
| Lenovo ThinkPad L14 Gen 2 ¹ | damaged firmware map in the dump | a prepared clean set flashed | works | advice in a chat |

¹ October–December, before the notebook existed: separate chats with Claude, written down later from short summaries.

**The first two lines led to the emulator.** The board of the X409JA had been put into the case of another model, the X515. Keys typed the wrong letters, because the key table lives in the controller's firmware. The table was replaced and the keyboard worked. Four days later those wrong letters became the perfect test: an emulator that knows nothing about the repair must make the same mistakes as the laptop did. The full story, with dead ends: [docs/REPAIR_STORY.md](docs/REPAIR_STORY.md).

**Not in the table, on purpose.** Two cases were closed without a solution: the first XPS 13 board became a donor, and a fix for an ASUS X415EA was not needed in the end. Three are still open: a ThinkPad T14s after liquid, an Acer Extensa waiting for a power socket, and an ASUS X515EA that seems to be repaired but was never confirmed.

<a id="how-en"></a>

## How we got here

It started with ordinary work. In the autumn and early December of 2026 the owner asked an AI about single repairs in separate chats. What was learnt in a chat stayed in that chat.

On 26 December a dead ASUS X409JA came back to life, and its keyboard was cured by editing the firmware of its embedded controller. The same day the notes became a proper base of records and cards.

In the next days the base went through real repairs. The best moments were joint ones: the agent found a place in the schematic, the owner noticed what the agent had missed.

On 30 December, after most of a day spent on cards about screens, cases, memory and SSDs, the owner sent a screenshot about circuit simulators for AI agents, with a doubt. Is a separate simulator needed at all? The schematic is known, the parts are known. Perhaps a modern model has enough power to work the circuit out itself.

The agent answered: mostly yes, but everything depends on the input data. And it calculated one node on the spot, with three versions of what could be broken.

The owner's next idea was to test it where a part is missing, rotten or burnt. That gave a small calculator: a piece of circuit and multimeter readings in, a list of suspects out.

Then the owner wanted to find the limit. Several AI models got the same problems, were told honestly that it was a test, and were asked not to cheat. The problems turned out to be too easy. The most useful find was unpleasant: fresh checkers caught mistakes of the lead agent, one of them dangerous.

So the owner raised the bar: let the strongest models imitate an embedded controller from its real firmware. Later that can be compared with a live board, using a logic analyser.

The power was enough: three models wrote three emulators. Then the owner thought of one more test, [other firmware versions](#versions-en). It passed too, and showed where our own scenarios were fragile.

The main thing was missing: a measurement on a live board. It came sooner than expected, a few hours later, on another laptop that was at hand: [what came out](#measured-en). The whole day of 30 December, hour by hour: [docs/PROJECT.md](docs/PROJECT.md#day-en).

<a id="next-en"></a>

## What comes next

✅ **Done the same day: [a simulator of a whole laptop](https://github.com/Rom1ko315/interactive-laptop-board-simulator).** This emulator has no face, it prints text. The new project gives it one: the ASUS X415EA on your screen, with the real controller firmware running inside. Press its power button, pull out the adapter, drain the battery, type on its keyboard, cut a line on the board, and watch what the firmware decides. It shows which numbers were measured on the real board and which are only a model. **[Open it in your browser](https://rom1ko315.github.io/interactive-laptop-board-simulator/)**, with a BIOS file from the ASUS website.

> ✅ **Done the same day: [PROGAR](progar/README.md), our own shooter in the spirit of Doom, runs on the real controller, and a snake-like game, WIRE, is next to it.** It was half the work it could have been — ASUS engineers had already wired the keyboard to the controller at the factory. The joke below is kept as it was written that morning.
>
> 🎮 **And after that, naturally, Doom.**
> Well, Snake first: written for the embedded controller itself and tried on real hardware. Half of the work is already done, after all. The keyboard has been connected to this chip since the factory. :)

And the serious part of the list: record the X409JA itself, and see on a real board what happens when a signal is missing.

<a id="words-en"></a>

## In the owner's words

Real messages of 30 December, translated from Russian.

> "…in theory you can emulate some logic, or some basic chips, or circuits from a schematic, and you should have more than enough power for that, or am I wrong?" *(this is how it began)*

> "Just write in the brief, I guess, that this is a test, and ask them not to cheat, and add 'please'." *(about testing the models)*

> "I wonder if there is enough power for that." *(before the emulators)*

> "Amazing, I'm impressed." *(after them)*

> "If this is used in work, then in theory it really should take diagnostics to a completely higher level: if they managed the EC, then network, sound and other chips could, say, be calculated too, in theory, if there is a data sheet and a logic diagram."

The agent's answer to that was more careful. The controller worked out because we had *its firmware*. For a network or sound chip there is usually no such file. From a data sheet one can calculate the conditions a chip needs, not what goes on inside it.

> "The main thing is that it's clearly described how to repeat this." *(about this repository)*

<a id="related-en"></a>

## Related work

Running a laptop's vendor EC firmware on a PC is not a new idea, and we build on ground others have covered.

- [system76/ecsim](https://github.com/system76/ecsim) (since 2019) simulates 8051-based ITE controllers. Its history mentions reaching the main loop and adding registers used by a [proprietary EC firmware](https://github.com/system76/ecsim/commit/851fb41422565a5d286cf6fff81095a8d7cb17eb).
- A [ThinkPad E490 research log](https://github.com/TeaShaman-cyber/local-lab/issues/348) (2026) replays individual functions of an ITE NDS32 EC firmware in Ghidra's emulator.
- [ite-it8227e-ec-re](https://github.com/SergeyZh/ite-it8227e-ec-re) (2026) statically documents the power-up sequence and conditions of a related ITE NDS32 controller.
- [ChromiumOS EC](https://chromium.googlesource.com/chromiumos/platform/ec/+/HEAD/docs/chromeos-ec-firmware-test-requirements.md) tests its own open-source firmware natively on a PC, which is a different task from running a closed binary.
- NDS32 is supported by [Ghidra 12.0](https://ghidradocs.com/12.0_PUBLIC/docs/ChangeHistory.html) and [IDA 9.3](https://hex-rays.com/blog/ida-9.3-disassemblers-aplenty).
- [thinkpad-ec](https://github.com/hamishcoleman/thinkpad-ec) and [ite-upgrade-mode-fix](https://github.com/TeaFaris/ite-upgrade-mode-fix) study EC and keyboard-controller firmware to modify or repair laptops.
- [c64-hw-simulator](https://github.com/antirez/c64-hw-simulator) (2026) injects faults into a simulated board to help decide what to check on a real one.

What we tried here is a combination: a full run of one NDS32 EC firmware against an invented board, aimed at repair, with three independently written emulators compared to each other and partly to a real laptop. We did not find the same combination elsewhere, but our search was limited. If you know of one, please open an issue.

<a id="limits-en"></a>

## Limits & compatibility

- **Confirmed on a real X409JA:** the location of the key table, the order of rows and columns, and the translation into letters, on five keys. Nothing else.
- **Confirmed on a real X415EA with X515EAU firmware:** the words to the charger and their order in [ten situations](docs/MEASUREMENT.md#result-en), some of them predicted, some only repeated afterwards. One board, one evening.
- **Not confirmed:** the charger words of the X409JA itself, most pauses, the pins one by one, and what happens when a signal is missing. Times in milliseconds are estimates.
- **Pin meanings are guesses** from behaviour. The names in the output were not probed on the board.
- **One family.** All five firmware versions of the X409JA from asus.com are recognised, and six of the X415EA and X515EA. For those six the laptop around the firmware is still the invented X409JA, except in `measured`. Other laptops need work: see [below](#dev-en).
- Run only on Windows 11 with Python 3.14. For Python 3.10 only the syntax was checked; Linux and macOS were not tried.
- Not modelled: sleep, the fan, the temperature of the processor, the chip's own watchdog, a reset by holding the power button. The temperature sensor of the board exists only in `measured`. Sleep and the fan were recorded on a real board, see [the measurement](docs/MEASUREMENT.md#rest-en); the fan is modelled in the [laptop simulator](https://github.com/Rom1ko315/interactive-laptop-board-simulator).
- The NDS32 core was not compared with a reference emulator. The indirect evidence: two independent cores agree on every instruction of this code, and in the third one mistake was found, [in a place these runs never reach](independent-implementations/README.md).
- The owner did not check every key. Whether "." and "Num ." are silent on a real laptop before it reports that it is ready, for example in the BIOS setup, was not tried.

How it works and what is made up: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

<a id="dev-en"></a>

## For developers

No build step and no packages to install.

```
python -m ec_emulator --help                      all commands
python -m unittest                                tests; those that need the firmware are skipped without it
python independent-implementations/compare.py     all three emulators under the same conditions
```

| Command | What it does |
|---|---|
| `fetch`, `extract FILE` | get the firmware from ASUS (`--version 305` for another BIOS), or from your BIOS file or dump |
| `check` | run everything and compare with the published results |
| `versions` | the same on all five versions, as a table |
| `measured` | repeat the recordings from the real X415EA and compare the words |
| `boot` | from reset to the main loop |
| `keys`, `hardware-check` | press keys, see the codes sent to the PC |
| `quiet-keys` | the two keys that are silent until the PC reports that it is ready |
| `smbus`, `smbus --raw` | words sent to the charger, or every transfer as an analyser shows it |
| `power`, `power-fail --missing I3` | the power button, with and without a missing signal |
| `swap-keys` | put the X515 key table into your X409JA file (a new file, nothing is flashed) |
| `trace`, `trace START` | execute one instruction at a time and show which registers it changed: from where the core is after two seconds, or from an address |
| `disasm START END` | disassemble your own image |

| Folder | What is inside |
|---|---|
| `ec_emulator/` | the main emulator: `nds32.py` instructions, `cpu.py` core, `board.py` and `smbus.py` the chip, `laptop.py` the made-up world, `versions.py` known versions and the search for addresses, `x409ja.py` facts about this laptop, `measured.py` the recordings from the real board |
| `independent-implementations/` | the works of Fable and Astra almost as submitted, the reports of all three, and the comparison |
| `tests/` | the core is tested on tiny hand-made programs without any firmware |
| `tools/` | the recorder for cheap logic analysers that sigrok cannot start |
| `docs/` | the documents linked above |
| `progar/` | the game inside the controller: scripts, ready files, sources, [its own page](progar/README.md) |

### Improving it with an AI agent

The project is meant to be adapted: another laptop, another EC, a better model of the board. Give your agent [AGENTS.md](AGENTS.md). It explains the structure, how to move to a new firmware, and what must never be committed.

<a id="note-en"></a>

## ⚠️ Whose firmware it is, and what can break

- **The firmware belongs to ASUS and ITE.** It is not in this repository. The program downloads it from the manufacturer's website to your computer. This project is not connected with ASUS or ITE. The MIT license covers only the code and documents here.
- **The emulator is harmless:** it reads files and prints text. It never writes to a chip.
- **[PROGAR](progar/README.md) is not:** its scripts only build files, but you then flash one of them yourself. Read its warnings first.
- **Flashing is not harmless.** The command `swap-keys` builds a new file as in the repair story. Writing such a file into a chip can brick a laptop. You need a programmer, your own copy of the chip read twice, and the BitLocker recovery key. Read [docs/REPAIR_STORY.md](docs/REPAIR_STORY.md#warning-en) first.

License: [MIT](LICENSE), code and documents only. References: [THIRD-PARTY.md](THIRD-PARTY.md).

---

<a id="ru"></a>

# 🇷🇺 Русский

[🇬🇧 English](#en) · **🇷🇺 Русский**

**Запускает прошивку мультиконтроллера ноутбука на обычном компьютере, чтобы узнать, чего ждёт материнская плата, когда ноутбук не включается.**

Это небольшая программа на Python: без установки, без дополнительных пакетов, без облака, ничего никуда не отправляет. Написана для одного ноутбука, ASUS X409JA, но запускает и прошивки его родственников X415EA и X515EA. Три ИИ-модели в виде опыта написали по такому эмулятору с нуля. Здесь лучший из них, приведённый в порядок, два других для сравнения и вся история.

> ⬇️ **Скачать (zip, без установки, нужен Python 3.10+) → [последний релиз »](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest)**
>
> 🖥️ **То же самое с лицом → [Interactive Laptop Board Simulator »](https://github.com/Rom1ko315/interactive-laptop-board-simulator#ru)**: целый ASUS X415EA вокруг этого эмулятора. [Запустить в браузере](https://rom1ko315.github.io/interactive-laptop-board-simulator/?lang=ru)
>
> 📖 **По шагам → [docs/REPRODUCE.md](docs/REPRODUCE.md#ru)** · **Проект, из которого это выросло → [docs/PROJECT.md](docs/PROJECT.md#ru)**
>
> 🧪 **Проверено на:** Windows 11, Python 3.14; все пять версий прошивки мультиконтроллера ASUS X409JA (BIOS 203–310 с сайта ASUS); шесть версий для X415EA и X515EA
>
> 🔬 **Проверено на живой плате:** 31 декабря 2026 года логический анализатор записал ASUS X415EA. Первые 15 обращений к заряднику совпали с предсказанием байт в байт. Фотографии, скриншоты и все промахи → [docs/MEASUREMENT.md](docs/MEASUREMENT.md#ru)
>
> 🕹️ **Micro Claude OS и бенчмарк:** тот же мультиконтроллер теперь гоняет шутер *и* бенчмарк Dhrystone — около **4,2 DMIPS**, уровня 386 — и при этом ноутбук работает как обычно → [Micro Claude OS](demo/README.md#ru) · [числа](docs/DHRYSTONE.md#ru)
>
> ⚠️ **На настоящем ноутбуке подтверждена только часть результата, а самой прошивки здесь нет** — см. [пределы](#limits-ru) и [права](#note-ru).

**На этой странице:** [с чего начать](#intro-ru) · [🔥 игра внутри контроллера](#progar-ru) · [🕹️ Micro Claude OS и Dhrystone](#demo-ru) · [🤖 нейросети](#ai-ru) · [повторить за 5 минут](#reproduce-ru) · [что получилось](#results-ru) · [**проверено на живой плате**](#measured-ru) · [пять версий прошивки](#versions-ru) · [проект, из которого это выросло](#project-ru) · [ремонты](#repairs-ru) · [как к этому пришли](#how-ru) · [что дальше](#next-ru) · [словами владельца](#words-ru) · [похожие проекты](#related-ru) · [пределы](#limits-ru) · [для разработчиков](#dev-ru) · [права и риски](#note-ru)

---

<a id="intro-ru"></a>

## Впервые слышите об этом? Начните отсюда

**Внутри ноутбука есть второй, крошечный компьютер.** Это отдельная микросхема на материнской плате: мультиконтроллер, по-английски embedded controller, коротко EC; мастера говорят «мульт». Он работает, даже когда ноутбук выключен. Он опрашивает клавиатуру и кнопку включения, решает, когда заряжать батарею, и по очереди, в строгом порядке, включает напряжения на плате. Похоже на ночного вахтёра: все спят, но утром кто-то должен отпереть двери в правильном порядке.

**Мультиконтроллер работает по программе, она называется прошивкой.** Прошивка лежит в микросхеме на плате. Когда ноутбук не включается, мультиконтроллер мог дойти до какого-то шага и встать: он ждёт сигнала, который не приходит. Снаружи виден просто чёрный экран. Но сам шаг записан в прошивке. Если запустить ту же прошивку отдельно и смотреть, что она делает, можно узнать, чего она ждёт, а не гадать.

**Эмулятор — это программа, которая притворяется другим устройством.** Эта притворяется микросхемой мультиконтроллера. Прошивка внутри настоящая. Всё вокруг неё ненастоящее: материнская плата, батарея, микросхема зарядки и все задержки. Что они отвечают, решили мы.

**Почему это трудно:**

- Полного описания этой микросхемы в открытом доступе, судя по всему, нет.
- Внутри не текст программы, а 128 КБ голых чисел.
- Процессор редкий (Andes NDS32). Его модель пришлось писать с нуля.
- Только чтобы подготовиться к работе, прошивка выполняет около 250 тысяч команд подряд. Одна неверная команда, и дальше чушь.
- Придуманное окружение должно отвечать правдоподобно, иначе прошивка просто встанет и будет ждать.

**Что удивило.** Три ИИ-модели работали отдельно друг от друга, по 20–28 минут. При одинаковом окружении все три эмулятора повели себя одинаково во всём, что мы сравнили. А часть ответа сошлась с настоящим ноутбуком: пять клавиш напечатали ровно те неправильные буквы, которые владелец проекта видел на машине четырьмя днями раньше.

**Зачем это мастеру.** Сразу видно, где мерить в первую очередь. Например: «мультиконтроллер включил вот эти линии и ждёт вот этого сигнала, мерить здесь» вместо десяти замеров подряд.

**Чего это не умеет.** Не видит трещин, непропая и следов залития. Ничего не знает о микросхемах, прошивки которых у нас нет. И с [живой платой](#measured-ru) сверена только часть ответов.

| Слово | Что значит |
|---|---|
| EC, мультиконтроллер | маленький всегда включённый компьютер, о котором сказано выше |
| Прошивка | программа, записанная внутрь устройства |
| Дамп | файл со всем, что прочитано из микросхемы памяти |
| Матрица клавиатуры | клавиши стоят на сетке проводов; таблица в прошивке говорит, какое пересечение — какая буква |
| SMBus | два провода, по которым мультиконтроллер говорит с батареей и зарядником |
| Зарядник | микросхема, которая берёт ток от блока питания и заряжает батарею |
| Логический анализатор | прибор, который записывает сигналы на таких проводах |
| SHA-256 | отпечаток файла: отпечатки одинаковые, значит, и файлы одинаковые |

<a id="progar-ru"></a>

> # 🔥 Шутер от первого лица теперь идёт ВНУТРИ контроллера клавиатуры
> ## Игра идёт НЕ на Core i3. Он здесь только выводит картинку на экран.
>
> [![PROGAR на настоящем ASUS X415EA](progar/media/play.gif)](progar/README.md#ru)
>
> 31 декабря 2026 года **PROGAR**, наш собственный шутер в духе Doom, запустился на настоящем ASUS X415EA. Мир, стены, врагов и клавиши считает **ITE IT5125**, маленькая микросхема, которая опрашивает клавиатуру и заряжает батарею, причём обе эти работы она продолжает. Около 15 кадров в секунду, 11,7 КБ кода, 804 байта памяти. От первой мысли о симуляции до этой картинки прошло около шестнадцати часов.
>
> 🎬 **[Смотреть видео](https://www.youtube.com/watch?v=xEATdScgVQU)** · 📖 **[Как устроено и как повторить](progar/README.md#ru)** · ⬇️ **[Файлы и скрипты](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest)**

<a id="demo-ru"></a>

> # 🕹️ Это выросло в маленькую систему, а бенчмарк закрыл вопрос про «486»
> ## «Micro Claude OS»: заставка, меню и приложения (шутер, игра с проводом, Dhrystone, Морзе, консоль) в пустом хвосте прошивки мультиконтроллера. И ноутбук при этом работает совершенно обычно — клавиатура, заряд и всё остальное.
>
> 1 января 2027 объединённый образ запустился на настоящем ASUS X415EA. На той же микросхеме прошёл и **Dhrystone 2.1**, классический бенчмарк: мультиконтроллер намерил около **4,2 DMIPS** — не 486, как предполагалось на видео, а ближе к **386**. Core i3 рядом примерно в **4 200×** быстрее.
>
> | Процессор | DMIPS | |
> |---|---:|---|
> | Core i3-1115G4, одно ядро | ≈17 840 | замер здесь |
> | 486DX-40 | ≈20 | пересчёт от соседей |
> | **ITE IT5125E** | **≈4,2** | **замер здесь** |
> | 386DX-40, без оптимизации | ≈4,5 | справочно |
>
> 📖 **[Micro Claude OS: как устроено и как повторить](demo/README.md#ru)** · 📊 **[Dhrystone: ITE против 386, 486 и Core i3](docs/DHRYSTONE.md#ru)** · 🖼️ **[Фото с ноутбука](docs/GALLERY.md#ru)**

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
> Ошибались они тоже, и в основном ловили ошибки друг друга: [список](progar/README.md#mistakes-ru).

<a id="reproduce-ru"></a>

## Повторить за 5 минут

Нужны компьютер и [Python](https://www.python.org/downloads/) 3.10 или новее. В Windows большая кнопка на той странице даёт «Python install manager»: установите его, и команда `python` сама докачает Python при первом запуске. Если выбрали отдельный установщик (standalone installer), поставьте в его первом окне галочку «Add python.exe to PATH». BIOS вашего ноутбука программа не трогает: она только читает файлы.

**1.** Скачайте ZIP из [последнего релиза](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest) и распакуйте. Откройте распакованную папку `ite-ec-emulator`, ту, где лежит `README.md`. В Windows щёлкните по адресной строке папки, наберите `powershell` и нажмите Enter. Откроется окно для команд. (В Linux и macOS откройте в этой папке терминал и вместо `python` пишите `python3`.)

**2.** Получите прошивку. Команда скачает 5 МБ с сайта ASUS и вырежет оттуда нужные 128 КБ:

```
python -m ec_emulator fetch
```

Должно появиться `SHA-256 of the ZIP: matches` (отпечаток файла совпал), а последней строкой `Saved to firmware\ec.bin` (сохранено).

**3.** Запустите весь опыт. Это примерно 15 секунд:

```
python -m ec_emulator check
```

Должно быть семь строк, которые начинаются с `[OK]`, и в конце вот это (секунды будут другие):

```
RESULT: 7 of 7 checks agree with the published results (13 s)
```

То есть 7 проверок из 7 совпали с опубликованными.

**4.** Посмотрите на ту часть, что подтверждена настоящим ноутбуком:

```
python -m ec_emulator hardware-check
```

```
An X515 keyboard on an X409JA board. What each key prints:
key pressed   KSO,KSI   emulator   real laptop
R              6,6      G          G
5              6,4      T          T
4              6,5      Y          Y
8             10,5      W          W
9              8,5      U          U
```

Столбцы: какую клавишу нажали, её место на сетке, что напечатал эмулятор, что напечатал настоящий ноутбук. Ниже будут ещё восемь клавиш, которые на ноутбуке не нажимали, а за ними строка `5 of 5 keys pressed on the real laptop agree`: сошлись пять из пяти.

Нажали R, вышло G. Это не ошибка эмулятора: у ноутбука была клавиатура от другой модели, и [он действительно так делал](docs/REPAIR_STORY.md#ru).

**5.** Посмотрите, как ноутбук не включается, потому что один сигнал не пришёл:

```
python -m ec_emulator power-fail
```

Ближе к концу будет:

```
25 seconds later: stage code 56, waiting for I2 (main rails good)
```

Как это прочитать. Прошло 25 секунд. **Stage code** (код шага) — число, которое прошивка сама записывает себе в память перед каждым шагом запуска, как закладку; 56 — шаг, на котором она встала. **I2** — имя одной ножки микросхемы: группа I, номер 2. По ней плата должна сообщить «основные питания в порядке» (main rails good). Для чего служит ножка, мы догадались по поведению прошивки. Ждать она будет вечно и ни разу не попробует снова.

**Как понять, что вышло то же самое:** отпечаток прошивки `70c4522b…c024`; запуск занимает 247 340 команд и приходит на адрес `0x3036`; клавиши R 5 4 8 9 печатают G T Y W U; первые девять слов заряднику: `3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200`.

**Не получилось?** Не скачивается, свой дамп, сравнение всех трёх эмуляторов, как повторить испытание моделей: [docs/REPRODUCE.md](docs/REPRODUCE.md#ru).

<a id="results-ru"></a>

## Что получилось

| Что спрашивали | Что прошивка сделала в эмуляторе | Насколько верить |
|---|---|---|
| Запускается ли? | Дошла до главного цикла за 247 340 команд, неизвестных команд нет | три эмулятора |
| Какой код шлёт каждая клавиша? | С родной таблицей код шлют 95 мест, с таблицей X515 — 109 | три эмулятора; **пять клавиш на настоящем X409JA и ещё пять на X415EA** |
| Что уходит в зарядник? | Девять слов при старте, потом свой набор на каждое событие: блок вставлен или вынут, батарея найдена, заряд, полная | три эмулятора при одинаковых условиях, для главных событий; **на живой плате — только у родственного X415EA, [см. ниже](#measured-ru)** |
| Что делает кнопка включения? | Двенадцать переключений ножек в одном порядке | порядок — три эмулятора; время не подтверждено |
| А если сигнал «питание в порядке» не пришёл? | Ждёт вечно, без повторов, обмен с зарядником и батареей прекращается | ожидание — три эмулятора, для двух сигналов; тишина на шине — только этот |

Последняя строка полезна у стола: индикатор питания горит, экран чёрный, два провода шины молчат. Это значило бы, что мультиконтроллер жив и ждёт, менять его незачем.

Три модели, по одному прогону, оценки ставил отдельный свежий проверяющий:

| | Opus 5.6 | Astra 6.3 | Fable 5.2 |
|---|---|---|---|
| Время | 22 мин | 20 мин | 28 мин |
| Баллы из 40 | 37,5 | 35 | 33,5 |

По одному прогону на модель: разница в один-два балла ничего не доказывает. Задание дословно, все таблицы и ошибки, в том числе у самих авторов задач: [docs/EXPERIMENT.md](docs/EXPERIMENT.md#ru).

📊 Токены, модели, часы и каждое задание, для эмулятора, живой платы и игры: **[docs/STATS.md](docs/STATS.md#ru)**

**Разгадано молчание клавиши «.».** С клавиатурой X515 «.» и «Num .» при нажатии не слали ничего, только при отпускании. Это не поломка. Прошивка придерживает два места на сетке клавиш, пока компьютер не сообщит ей «я готов» командой `93 00`. После этого обе клавиши печатают. На родной клавиатуре на этих местах F9 и стрелка влево. Можно увидеть самому: `python -m ec_emulator quiet-keys`. Кто шлёт эту команду на настоящем ноутбуке, BIOS или Windows, мы не знаем.

<a id="measured-ru"></a>

## Проверено на живой плате

![Ноутбук, к плате которого подпаяны восемь проводов, и логический анализатор](docs/measurement/wired.jpg)

В ночь на 31 декабря 2026 года мы подпаяли восемь проводов к плате исправного **ASUS X415EA** (мультиконтроллер с маркировкой **ITE IT5125E-128**, вторая строка 2131-CXA) и записали, что он говорит на самом деле. Чего ждёт эмулятор, было записано заранее.

| | Предсказано | На плате |
|---|---|---|
| Включили блок, первые 15 обращений к заряднику | 15 | **15 из 15, байт в байт, в том же порядке** |
| Настройка, которая зависит от заряда батареи | от 41 %, примерно через секунду (по прошивке X409JA) | **41 %, через 0,96 с, те же два слова** |
| Пять клавиш с чужой прошивкой | `r l 5 8 3` | **`r l 5 8 3`** |
| Кнопка включения, три раза | просыпается датчик, заряднику одно слово | слова те же, но порядок мы записали неверно |
| Вынули блок | три слова | **два из них в первый раз неверные.** Считали для выключенного ноутбука. Исправили, и во второй раз совпали все три |
| Ток и напряжение заряда | ровно то, что просит батарея | **не ровно:** эта прошивка отбрасывает младшие биты |
| Запись в батарею при каждом включении | ничего | **она есть, а эмулятор её не делает.** Пока не объяснено |

**Что это значит.** В словах заряднику при одинаковых условиях разницы между прошивкой в эмуляторе и настоящей мы не нашли. Ошибки там были в условиях, которые ей дали мы, или в наших записях. Этим словам и их порядку верить можно, паузам — не всегда.

**До железа и после.** Версия, написанная до первого настоящего сигнала, если дать ей ответы настоящей батареи, повторяет 10 записей из 12, а с одним ключом 11. Разница — в одном бите зарядника, который мы изобразили неверно; теперь 12 из 12. В ядре процессора менять не пришлось ничего. [Что сошлось, что отличалось и что было ошибкой](docs/MEASUREMENT.md#before-after-ru).

**Чего это не значит.** Это родственная плата с другой прошивкой. Сам X409JA не снимали.

Повторить можно без ноутбука, с файлом BIOS с сайта ASUS:

```
python -m ec_emulator extract X515EAAS316.zip --out firmware/x515ea309.bin
python -m ec_emulator measured
```

Файл — это BIOS 316 для X515EA, 8,4 МБ, со страницы его поддержки. [По шагам](docs/MEASUREMENT.md#repeat-ru). Команда есть начиная с версии 1.1.0.

![«Живая плата»: страница, собранная по записям, в момент, когда стартует процессор](docs/measurement/live-start.jpg)

Весь вечер целиком, с [каждой точкой пайки и её сигналом](docs/MEASUREMENT.md#points-ru), проблемами дешёвого анализатора, исправным запуском по шагам, вентилятором под пальцем и каждым промахом: **[docs/MEASUREMENT.md](docs/MEASUREMENT.md#ru)**.

<a id="versions-ru"></a>

## Тот же тест на пяти версиях прошивки

Этот тест придумал владелец: если эмулятор и правда работает, он должен запускать и другие прошивки этого ноутбука с сайта ASUS. Там лежит восемь выпусков BIOS, от 203 до 310. Внутри них пять разных версий прошивки мультиконтроллера.

```
python -m ec_emulator versions --fetch
```

Команда скачает версии, которых у вас ещё нет (все пять — 27 МБ), прогонит на каждой все проверки примерно за полминуты и напечатает таблицу. Строки сверху вниз: версия мультиконтроллера, выпуски BIOS, адрес таблицы клавиш, сколько команд до главного цикла, сколько клавиш шлют код, что печатают пять проверенных клавиш, слова заряднику при старте и при начале заряда, кнопка включения, два пропавших сигнала, две молчащие клавиши.

```
EC version                     30A        30B        30C           30E           30F
BIOS on asus.com               203, 300   301, 303   305, 306      308           310
address of the key table       16B58      16B58      16B60         16B88         167DC
instructions to the main loop  247,340    247,340    247,343       247,343       247,359
keys that send a code          95         95         95            95            95
X515 keys R 5 4 8 9 print      G T Y W U  G T Y W U  G T Y W U     G T Y W U     G T Y W U
charger, first nine words      as in 300  as in 300  as in 300     as in 300     as in 300
charger, start of charging     as in 300  as in 300  as in 300     as in 300     as in 300
power button                   J6 early   J6 late    J6 late, LED  J6 late, LED  J6 late, LED
missing signal I2              waits, 56  waits, 56  waits, 56     waits, 56     waits, 56
missing signal I3              waits, 57  waits, 57  waits, 57     waits, 57     waits, 57
two quiet keys after 93 00     wake up    wake up    wake up       wake up       wake up
```

- **Запускаются все пять,** и в ядре процессора ради этого не пришлось менять ничего.
- **Важное для мастера во всех одинаково:** клавиши, слова в зарядник, вечное ожидание пропавшего сигнала. ASUS меняла мелочи: ножка J6 переключается позже, а с версии 30C мигает индикатор, пока компьютер не сообщит, что готов.
- **Полезнее всего оказалась неудача.** В первую версию программы были вписаны адреса из BIOS 300. В BIOS 305 и 308 таблицы сдвинулись на несколько байт. Программа не упала. Она спокойно напечатала неверные слова для зарядника, `3F=0E00` и `3B=DE10` вместо `3F=0800` и `3B=CE10`, будто ASUS поменяла настройки. Ошибка, похожая на результат, хуже падения.
- **Теперь она сначала проверяет.** Пять версий узнаёт по отпечатку. В любой другой прошивке ищет адреса по самому коду. Чего не нашла, того не угадывает: так и говорит и выводов не делает.

Доказывает это меньше, чем кажется. Это одна программа в пяти версиях, для одного ноутбука. О других ноутбуках отсюда не следует ничего. Все подробности: [docs/VERSIONS.md](docs/VERSIONS.md#ru).

<a id="project-ru"></a>

## Проект, из которого это выросло

Этот эмулятор — побочный результат. Главное — закрытая рабочая тетрадь по ремонту ноутбуков, которую ведут двое: мастер и ИИ-агент (Claude Code).

**Кто чем занят.** Владелец мерит, паяет и прошивает. Агент щуп держать не может и платы не видит. Он читает схемы, файлы плат и дампы прошивок, называет **по одной точке за раз** (какой прибор, куда поставить оба щупа, что будет значить каждый исход), ждёт число и всё записывает.

**Что внутри** (на 30 декабря 2026 года): 18 записей о ремонтах, 29 карточек знаний, таблица из 19 маршрутов «жалоба → первый вопрос → первая точка», 46 небольших скриптов на Python, журнал и поиск, который понимает обычные слова и опечатки. Карточки опираются на свои ремонты, открытые документы и опыт с известных форумов.

**Самые важные правила:**

- Догадку называть догадкой.
- «Решено» пишем, только когда заработал сам ноутбук. Записи на это проверяет скрипт.
- Три версии об одном и том же месте не подтвердились — стоп: перепроверить исходные сведения, а не придумывать четвёртую.
- Исходный дамп не меняем никогда. Писать ли в микросхему, решает владелец.

**Честно:** ни одна из 29 карточек пока не подтверждена на железе полностью, четыре подтверждены частично. Их собрали за пять дней, и они ждут живых плат.

Сама тетрадь остаётся закрытой: в ней схемы и дампы, публиковать которые мы не вправе. Как она устроена и как идёт работа, подробно: [docs/PROJECT.md](docs/PROJECT.md#ru).

Спасибо мастерам, которые делятся опытом на известных форумах. Без их щедрости начинать пришлось бы почти с пустого места.

<a id="repairs-ru"></a>

## Ремонты, которые мы закрыли вместе

*Донор* — неисправная плата, с которой снимают целые детали. «Чем подтверждено» — чаще всего слова владельца: «работает». Где есть числа, они приведены.

| Ноутбук | Что было | Что нашли и сделали | Чем подтверждено | Что делал агент |
|---|---|---|---|---|
| ASUS X409JA | не включается | пробит входной транзистор, заменён на снятый с донора | напряжение вернулось, ноутбук запустился | прочитал файл платы, по замерам назвал подозреваемого |
| он же, в корпусе X515 | клавиши печатают не то | таблица клавиш в прошивке мультиконтроллера, заменены 128 байт | пять неправильных букв предсказаны заранее, потом клавиатура заработала | нашёл таблицу, собрал файл |
| Lenovo ThinkBook 14 G4 | стартует и гаснет, Type-C неисправен | пробиты две микросхемы Type-C; заменены вместе с обоими разъёмами | 20 В во всех четырёх положениях вилки, заряд, USB | вёл поиск, ошибки дорого стоили |
| Lenovo ThinkBook G4, другая плата | сильные механические повреждения: по плате прошлись отвёрткой, царапины до меди; разъём SSD вырван вместе с крепёжной стойкой, перебита силовая дорожка, разъём Wi-Fi сломан, мелкие детали сорваны | недостающие детали сняты с донора; разъём SSD, стойка, дорожки и площадка восстановлены | Wi-Fi видит сети | по фото назвал недостающие детали; разъём SSD, стойку и силовую дорожку владелец восстановил сам |
| Dell XPS 13 7390 | залит, нет подсветки, вырван разъём SSD | не хватало ключа подсветки, сгнили два резистора; заменены разъёмы SSD и Type-C, поставлена перемычка | работает нормально, чисел нет | вычислил, что должно стоять на пустых местах |
| Dell XPS 15 9575 | нужны другие вентиляторы | два вентилятора HP сращены с родным жгутом | работают, под нагрузкой температура в порядке, чисел нет | разобрался, какой провод куда |
| Acer Aspire 3 A315-23 (модель по каталогу) | плохой разъём питания | похожий разъём, плата под него подпилена | работает, чисел нет | немного: файлы и один контакт |
| Acer Aspire A515-57 | не включается | испорченный BIOS, владелец прошил | запустился | в ремонте не участвовал, потом сравнил файлы |
| ASUS ExpertBook B1400 ¹ | обновление прошивки Type-C висит на 1 % | неисправна микросхема ANX7447, заменена с донора | работает | советы в чате |
| HP Elite Dragonfly Chromebook ¹ | сломаны оба разъёма USB-C, один сгорел | подошли разъёмы от Lenovo ThinkBook | работает | советы в чате |
| Dell Vostro 3568 ¹ | не виден диск, припаянный проводами | каждую сигнальную пару надо было скрутить | диск работает | советы в чате |
| HP 15-ay, четыре платы ¹ | не включаются | одна: непропай у мультиконтроллера. Три исправны, им не подходил блок на 330 Вт | запустились все четыре | советы в чате |
| Lenovo ThinkPad L14 Gen 2 ¹ | в дампе испорчена карта прошивки | прошит готовый чистый комплект | работает | советы в чате |

¹ Октябрь–декабрь, до появления тетради: отдельные чаты с Claude, записаны позже по кратким сводкам.

**Первые две строки и привели к эмулятору.** Плату X409JA поставили в корпус другой модели, X515. Клавиши печатали не те буквы, потому что таблица клавиш лежит в прошивке мультиконтроллера. Таблицу заменили, клавиатура заработала. Через четыре дня те неправильные буквы стали идеальной проверкой: эмулятор, который ничего не знает о ремонте, должен ошибаться так же, как ошибался ноутбук. Вся история, с тупиками: [docs/REPAIR_STORY.md](docs/REPAIR_STORY.md#ru).

**Чего в таблице нет намеренно.** Два случая закрыты без решения: первая плата XPS 13 ушла в доноры, а исправление для ASUS X415EA в итоге не понадобилось. Три ещё открыты: ThinkPad T14s после залития, Acer Extensa, который ждёт разъём питания, и ASUS X515EA: его, похоже, починили, но подтверждения нет.

<a id="how-ru"></a>

## Как мы к этому пришли

Началось с обычной работы. Осенью и в начале декабря 2026 года владелец спрашивал ИИ об отдельных ремонтах в отдельных чатах. Что выяснили в чате, в нём и оставалось.

26 декабря ожил мёртвый ASUS X409JA, а его клавиатуру вылечили правкой прошивки мультиконтроллера. В тот же день заметки превратились в настоящую базу записей и карточек.

Следующие дни база прошла через живые ремонты. Лучше всего выходило вдвоём: агент находил место в схеме, владелец замечал то, что агент упустил.

30 декабря, когда большая часть дня ушла на карточки о матрицах, корпусах, памяти и SSD, владелец прислал снимок про симуляторы схем для ИИ-агентов и усомнился: а нужен ли отдельный симулятор? Схема известна, детали известны. Может, у современной модели хватит мощности просчитать цепь самой?

Агент ответил: в основном да, но всё упирается в исходные данные. И тут же посчитал один узел, с тремя версиями поломки.

Тогда владелец предложил проверить там, где детали нет, она сгнила или сгорела. Так появился небольшой расчёт: на входе кусок схемы и показания мультиметра, на выходе список подозреваемых.

Дальше владелец захотел найти предел. Несколько ИИ-моделей получили одинаковые задачи; им честно написали, что это испытание, и попросили не жульничать. Задачи оказались слишком лёгкими. Самая полезная находка была неприятной: свежие проверяющие поймали ошибки у самого ведущего агента, одну из них опасную.

Тогда владелец поднял планку: пусть самые сильные модели изобразят мультиконтроллер по его настоящей прошивке. Потом это можно сверить с живой платой логическим анализатором.

Мощности хватило: три модели написали три эмулятора. Потом владелец придумал ещё одну проверку, [другие версии прошивки](#versions-ru). Она тоже прошла и показала, где хрупкими были наши собственные сценарии.

Не хватало главного: замера на живой плате. Он случился раньше, чем мы думали, через несколько часов, на другом ноутбуке, который оказался под рукой: [что вышло](#measured-ru). Весь день 30 декабря по часам: [docs/PROJECT.md](docs/PROJECT.md#day-ru).

<a id="next-ru"></a>

## Что дальше

✅ **Сделано в тот же день: [симулятор целого ноутбука](https://github.com/Rom1ko315/interactive-laptop-board-simulator#ru).** У этого эмулятора нет лица, он печатает текст. Новый проект его даёт: ASUS X415EA у вас на экране, а внутри работает настоящая прошивка мультиконтроллера. Можно нажать кнопку включения, выдернуть блок, посадить батарею, понажимать клавиши, перерезать линию на плате и смотреть, что решит прошивка. Видно, какие числа измерены на живой плате, а какие — только модель. **[Открыть в браузере](https://rom1ko315.github.io/interactive-laptop-board-simulator/?lang=ru)**, понадобится BIOS с сайта ASUS.

> ✅ **Сделано в тот же день: [PROGAR](progar/README.md#ru), наш шутер в духе Doom, идёт на настоящем мультиконтроллере, а рядом с ним WIRE, игра вроде змейки.** Вышло вдвое проще, чем могло бы: клавиатуру к мультиконтроллеру инженеры ASUS подключили ещё на заводе. Шутку ниже оставили такой, какой она была утром.
>
> 🎮 **А потом, конечно же, Doom.**
> Ладно, сначала змейка: написать её прямо для мультиконтроллера и проверить на настоящем железе. Полдела ведь уже сделано: клавиатуру к нему подключили ещё на заводе :)

А из серьёзного: снять шину самого X409JA и посмотреть на живой плате, что будет, если сигнал пропал.

<a id="words-ru"></a>

## Словами владельца

Настоящие сообщения от 30 декабря, исправлены только опечатки и знаки препинания.

> «…в теории ты можешь сэмулировать какую-то логику, или какие-то базовые микрухи, или цепи схемы, и у тебя по идее для этого мощности за глаза, или я не прав?» *(с этого началось)*

> «Просто в брифе напиши, наверное, что это испытание, и попроси не жульничать, и добавь „пожалуйста“». *(об испытании моделей)*

> «Мне интересно, хватит ли на такое мощности». *(перед эмуляторами)*

> «Удивительно, я впечатлён». *(после них)*

> «Если это использовать в работе — то это прям должно, в теории, вывести процесс диагностики на совершенно более высокий уровень, ведь если потянули ЕС, то можно и, условно, сеть, звук и прочие микрухи просчитывать, в теории, если будет даташит и логическая схема».

Агент ответил осторожнее. С мультиконтроллером вышло потому, что была *его прошивка*. У микросхем сети и звука такого файла обычно нет. По даташиту можно посчитать условия, которые нужны микросхеме для работы, но не то, что происходит у неё внутри.

> «Главное, чтоб понятно было описано, как повторить это». *(об этом репозитории)*

<a id="related-ru"></a>

## Похожие проекты

Запускать заводскую прошивку EC ноутбука на компьютере придумали не мы.

- [system76/ecsim](https://github.com/system76/ecsim) (с 2019) — симулятор контроллеров ITE на ядре 8051. В его истории есть и выход в главный цикл, и регистры для [закрытой прошивки EC](https://github.com/system76/ecsim/commit/851fb41422565a5d286cf6fff81095a8d7cb17eb).
- [Журнал по ThinkPad E490](https://github.com/TeaShaman-cyber/local-lab/issues/348) (2026) — отдельные функции прошивки EC ITE на NDS32 исполняются в эмуляторе Ghidra.
- [ite-it8227e-ec-re](https://github.com/SergeyZh/ite-it8227e-ec-re) (2026) — разбор родственного контроллера ITE на NDS32 без запуска: порядок и условия включения.
- [ChromiumOS EC](https://chromium.googlesource.com/chromiumos/platform/ec/+/HEAD/docs/chromeos-ec-firmware-test-requirements.md) проверяет на компьютере свою открытую прошивку. Это другая задача: у нас закрытый двоичный файл.
- Ядро NDS32 понимают [Ghidra 12.0](https://ghidradocs.com/12.0_PUBLIC/docs/ChangeHistory.html) и [IDA 9.3](https://hex-rays.com/blog/ida-9.3-disassemblers-aplenty).
- [thinkpad-ec](https://github.com/hamishcoleman/thinkpad-ec) и [ite-upgrade-mode-fix](https://github.com/TeaFaris/ite-upgrade-mode-fix) разбирают прошивки EC и контроллера клавиатуры, чтобы переделать или починить ноутбук.
- [c64-hw-simulator](https://github.com/antirez/c64-hw-simulator) (2026) — поломки на модели платы, чтобы понять, что проверять на настоящей.

Мы попробовали сочетание: полный прогон одной прошивки EC на NDS32 с выдуманной платой, ради ремонта, и три независимо написанных эмулятора, которые сверили между собой и частично с настоящим ноутбуком. Такого же сочетания мы не нашли, но искали ограниченно. Если знаете похожий проект — напишите в issues.

<a id="limits-ru"></a>

## Пределы и совместимость

- **Подтверждено на настоящем X409JA:** место таблицы клавиш, порядок строк и столбцов и перевод в буквы, на пяти клавишах. Больше ничего.
- **Подтверждено на настоящем X415EA с прошивкой X515EAU:** слова заряднику и их порядок в [десяти случаях](docs/MEASUREMENT.md#result-ru); часть из них предсказана, часть только повторена потом. Одна плата, один вечер.
- **Не подтверждено:** слова заряднику у самого X409JA, большинство пауз, ножки по отдельности и то, что будет, если сигнал пропал. Время в миллисекундах — оценка.
- **Назначение ножек — догадки** по поведению. На плате их никто не проверял.
- **Одно семейство.** Узнаются все пять версий прошивки X409JA с сайта ASUS и шесть — X415EA и X515EA. Для этих шести ноутбук вокруг прошивки всё ещё придуманный X409JA, кроме команды `measured`. Другие ноутбуки требуют работы, см. [ниже](#dev-ru).
- Запускали только в Windows 11 с Python 3.14. Для Python 3.10 проверен лишь синтаксис; Linux и macOS не пробовали.
- Не изображены: сон, вентилятор, температура процессора, собственный сторож микросхемы, сброс долгим удержанием кнопки. Датчик температуры платы есть только в `measured`. Сон и вентилятор мы сняли с живой платы, их записи — в [описании съёмки](docs/MEASUREMENT.md#rest-ru), а вентилятор изображён в [симуляторе ноутбука](https://github.com/Rom1ko315/interactive-laptop-board-simulator#ru).
- Ядро NDS32 с эталонным эмулятором не сравнивалось. Косвенное подтверждение: два независимых ядра согласны на каждой команде этого кода, а в третьем нашлась одна ошибка, [в месте, до которого прогоны не доходят](independent-implementations/README.md#ru).
- Каждую клавишу владелец не проверял. Молчат ли «.» и «Num .» на настоящем ноутбуке, пока он не сообщил о готовности, например в настройках BIOS, не пробовали.

Как это устроено и что придумано: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md#ru).

<a id="dev-ru"></a>

## Для разработчиков

Ни сборки, ни установки пакетов.

```
python -m ec_emulator --help                      все команды
python -m unittest                                тесты; те, которым нужна прошивка, без неё пропускаются
python independent-implementations/compare.py     все три эмулятора при одинаковых условиях
```

| Команда | Что делает |
|---|---|
| `fetch`, `extract ФАЙЛ` | взять прошивку у ASUS (`--version 305` — другой BIOS) либо из вашего файла BIOS или дампа |
| `check` | прогнать всё и сравнить с опубликованным |
| `versions` | то же на всех пяти версиях, таблицей |
| `measured` | повторить записи с настоящего X415EA и сверить слова |
| `boot` | от сброса до главного цикла |
| `keys`, `hardware-check` | нажать клавиши и посмотреть коды, которые уходят компьютеру |
| `quiet-keys` | две клавиши, которые молчат, пока компьютер не сообщит, что готов |
| `smbus`, `smbus --raw` | слова в зарядник либо весь обмен, как его покажет анализатор |
| `power`, `power-fail --missing I3` | кнопка включения, с пропавшим сигналом и без |
| `swap-keys` | вставить таблицу клавиш X515 в ваш файл X409JA (новый файл, ничего не прошивается) |
| `trace`, `trace НАЧАЛО` | выполнять по одной команде и показывать, какие регистры она изменила: с того места, где ядро окажется через две секунды, или с нужного адреса |
| `disasm НАЧАЛО КОНЕЦ` | разобрать на команды свою копию прошивки |

| Папка | Что внутри |
|---|---|
| `ec_emulator/` | основной эмулятор: `nds32.py` — команды, `cpu.py` — ядро, `board.py` и `smbus.py` — микросхема, `laptop.py` — придуманный мир вокруг, `versions.py` — известные версии и поиск адресов, `x409ja.py` — сведения об этом ноутбуке, `measured.py` — записи с живой платы |
| `independent-implementations/` | работы Fable и Astra почти как были сданы, отчёты всех трёх и сравнение |
| `tests/` | ядро проверяется на крошечных самодельных программах, прошивка для этого не нужна |
| `tools/` | программа записи для дешёвых анализаторов, которые sigrok не может запустить |
| `docs/` | документы по ссылкам выше |
| `progar/` | игра внутри мультиконтроллера: скрипты, готовые файлы, исходники, [своя страница](progar/README.md#ru) |

### Как доработать под себя с помощью ИИ-агента

Проект рассчитан на переделку: другой ноутбук, другой мультиконтроллер, более точная модель платы. Дайте своему агенту файл [AGENTS.md](AGENTS.md). Там устройство программы, порядок переноса на новую прошивку и список того, что нельзя выкладывать.

<a id="note-ru"></a>

## ⚠️ Чья это прошивка и что можно сломать

- **Прошивка принадлежит ASUS и ITE.** В репозитории её нет. Программа скачивает её с сайта производителя на ваш компьютер. Проект не связан ни с ASUS, ни с ITE. Лицензия MIT действует только на код и документы отсюда.
- **Эмулятор безвреден:** он читает файлы и печатает текст. В микросхемы он ничего не пишет.
- **[PROGAR](progar/README.md#ru) — нет:** скрипты только собирают файлы, но один из них вы потом прошиваете сами. Сначала прочитайте предупреждения.
- **Прошивать — не безвредно.** Команда `swap-keys` собирает новый файл, как в истории ремонта. Запись такого файла в микросхему может превратить ноутбук в кирпич. Нужны программатор, своя копия микросхемы, считанная дважды, и ключ восстановления BitLocker. Сначала прочитайте [docs/REPAIR_STORY.md](docs/REPAIR_STORY.md#warning-ru).

Лицензия: [MIT](LICENSE), только код и документы. Справочники: [THIRD-PARTY.md](THIRD-PARTY.md).
