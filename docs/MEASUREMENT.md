<a id="en"></a>

# The measurement: a logic analyser on a real board

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

**In the night of 31 December 2026 the emulator met a real motherboard.** We soldered wires to the board of a working ASUS X415EA (without power), switched it on, recorded what its embedded controller says to the charger and the battery, and compared that with a list written down before the recording.

- **The first 15 exchanges with the charger agreed with the prediction byte for byte, in the same order.**
- The setting that changes at a battery charge of 41 % changed at 41 %, 0.96 s later. We had written "41 %, about a second later", from the firmware of the X409JA.
- **There were misses too:** two wrong words when the adapter is pulled out, a rounding nobody had noticed, one word for an unknown battery name. They are all listed [below](#misses-en).
- **This was not the X409JA** for which the emulator was written. It was a sibling board with another firmware. The X409JA itself has still not been measured.

You can repeat the comparison without a laptop and without an analyser: [here is how](#repeat-en).

![The laptop with eight wires soldered to its board and the analyser on the right](measurement/wired.jpg)

*Eight signals and ground. The grey boxes in the photos cover labels with serial numbers.*

**On this page:** [the laptop](#laptop-en) · [what was written down before](#before-en) · [the wires](#wires-en) · [**the points and their signals**](#points-en) · [trouble with the analyser](#trouble-en) · [how the evening went](#evening-en) · [result](#result-en) · [what we got wrong](#misses-en) · [**before and after hardware**](#before-after-en) · [a start-up, step by step](#startup-en) · [fan, sleep, touchpad](#rest-en) · [what changed in the emulator](#changes-en) · [repeat it](#repeat-en) · [what this does not prove](#limits-en)

<a id="laptop-en"></a>

## The laptop

| | |
|---|---|
| Board | ASUS X415EA, printed on it: `X415EA MAIN BOARD R2.0` |
| Processor, memory | Intel Core i3-1115G4, 8 GB |
| **Embedded controller** | **ITE, marked `IT5125E-128`, second line `2131-CXA`** |
| What the firmware calls it | the text inside says `ITE8226-EC`. The marking on the chip and the name in the firmware differ, on this board and on the X409JA. The core is Andes NDS32 |
| Firmware in the chip that night | EC `X515EAU.204`, from BIOS X515EAU 303 |
| Charger | marked `SN2867RUYR`, considered the same chip as the [BQ24780S](https://www.ti.com/lit/gpn/bq24780s) of Texas Instruments |
| Battery | ASUS X412-47, two cells; by its own data 4,730 mAh when new, a full charge now is 4,027 mAh |

**The firmware was not the board's own.** The X415EA is a 14-inch laptop, and the BIOS of a 15-inch X515 had been written into it earlier. So its keyboard printed wrong letters. For a repair that is a fault. For us it was a gift: the emulator had to predict nonsense, and nonsense is hard to guess by luck.

The laptop was a parts donor that was allowed to break. Before the evening the owner had replaced a missing power transistor on it, and it had started.

| | |
|---|---|
| ![The board from below, with the cooler](measurement/board.jpg) | ![The controller and the keyboard connector](measurement/controller.jpg) |
| The side under the bottom cover. All the points are here, so the board stayed in the case | The large square chip on the left is the controller. The long white connector marked `KB`, top right, is the keyboard |

![X415EA MAIN BOARD R2.0 on the other side of the board](measurement/silkscreen.jpg)

<a id="before-en"></a>

## What was written down before

The order matters here: first the list, then the wires.

| Local time | What was written down |
|---|---|
| 30 December, about 20:00 | Version 1.0.0 of this repository was published with [a prediction for the X409JA](PREDICTION.md): the nine words, the six exchanges after them, the silent battery, the threshold of 41 % with the word `37=9E14` |
| 30 December, 21:51 | The same for the X415EA and X515 firmware, in our private notes |
| 30 December, 23:21 | Which letters the keyboard will print, after the chip had been read and its firmware recognised |
| 31 December, 00:14 | Last details: the first word will be `3F=0800`, and the sensor at address `7E` will not answer, because its place on the board is empty |
| **31 December, 00:41** | **the first real recording begins** |
| 00:50 | Corrected words for "adapter out", before the second try |
| 00:52 | What the power button will do, before it was pressed |

**What you can check yourself:** the first line. That release and its files were public before the recording. The other lines are commits in a private notebook. We cannot show it, so there you have only our word.

<a id="wires-en"></a>

## The wires

![The analyser with its pinout](measurement/analyser.jpg)

The analyser is the cheap kind: 24 MHz, eight channels, no name on it. The owner put the wires in as they came, and we kept those colours. **Black is a channel here and not ground**, which is worth reading twice.

| Channel | Colour | Signal in plain words | On schematics |
|---|---|---|---|
| CH1 | black | the processor may start | `PLTRST#` |
| CH2 | brown | the standby supplies are good, the chipset may wake up | `RSMRST#` |
| CH3 | white | clock of the bus with the charger and the battery | SMBus clock |
| CH4 | red | data of the same bus | SMBus data |
| CH5 | grey | fan speed, pulses from the fan | tachometer |
| CH6 | orange | the controller switches on the main supplies | pin E0 in this emulator |
| CH7 | violet | clock of the touchpad | I²C clock |
| CH8 | yellow | data of the touchpad | I²C data |
| CLK | blue | not used | |
| GND | **green** | ground | |

**How the points were found.** With the board view of exactly this revision, never on the chip itself: its pins are too close together. The place of every point was then marked on the owner's own photo of the board. We do not publish part numbers from the board file. All the points are shown [below](#points-en).

**How a wire was checked before power was applied**, one at a time:

1. No adapter, no battery. A thin wire is soldered to the point and fixed.
2. Ohms from the free end of the wire to the *far* side of the same resistor. The bus wire gave 4.6 kΩ, the touchpad wire 33 Ω: exactly the resistor, so the wire is on the right side and nothing is shorted.
3. For the bus, volts with the adapter connected: **3.3 V on both lines**. An input of such an analyser must not see more than about 3.6 V here. Only then the hook.

Never connect the analyser to 19 V, the main supply line, the battery or the coils. Put the hooks on and take them off without power.

<a id="points-en"></a>

## The points and their signals

These are the pictures by which the owner soldered. The only exception is the orange wire: for it the owner chose a handier point. On the left is the place on the board, on the right the same place enlarged; the red circle is the point. The coloured dot is the colour of the wire. The signals under them are cut from the real recordings, not drawn by hand.

**Reading the signals.** The analyser knows only two states: high and low. On the two bus lines high was 3.3 V by the multimeter; on the others we did not measure it. So the pictures show *when* a line changes, not how many volts it has.

**How the points were chosen.** Three rules: the point is on the side that is open when the bottom cover is off; it is larger than a pin of the controller; and there is nothing dangerous next to it.

### GND, green: ground

![The copper ring around a screw hole](measurement/points/gnd.jpg)

**What it is.** A bare copper ring around a hole, connected to the ground of the board.

**Why.** Every signal is measured against ground. Without this wire the analyser sees noise. It is connected first and taken off last. The ring is large, so the joint holds.

### CH3 white and CH4 red: the talk with the charger and the battery

| CH3, clock | CH4, data |
|---|---|
| ![Point of the clock line](measurement/points/ch3.jpg) | ![Point of the data line](measurement/points/ch4.jpg) |

**What it is.** The two wires of the SMBus. The controller, the charger, the battery and the temperature sensor all hang on them. The clock beats the time, the data line carries the bits.

**Why these signals.** This is the main check of the whole evening. The emulator predicted words, and words can be seen only here.

**Why this place.** Each line has a small resistor that pulls it up to 3.3 V. We took the end that faces the controller. The pins of the controller itself are too close together, and at the battery connector the full battery voltage is right next to the same lines.

![Nine orders to the charger, and the first one enlarged](measurement/signals/bus-en.svg)

**What you see.** Nine blocks, nine orders. Enlarged, the first one is four bytes: the address of the charger, the register, and the number `0800` with its low byte first. The clock makes nine beats per byte: eight bits and one for "received".

### CH2 brown: the standby supplies are good

![Point of the signal RSMRST#](measurement/points/ch2.jpg)

**What it is.** `RSMRST#`. With this line the controller tells the chipset: the standby supplies are there, you may wake up.

**Why this signal.** It is the first milestone of a start-up. If it stays low, nothing later can happen, and the fault has to be looked for in the standby supplies.

**Why this place.** A round tinned dot at the corner of the controller, easy to solder to.

### CH6 orange: switch on the main supplies

![The point that was suggested for the main supplies, not the one that was used](measurement/points/ch6.jpg)

*The picture shows the point the agent had suggested. **The wire was not soldered here.***

**What it is.** An output of the controller, pin E0 in this emulator. High means: switch on the main supplies of the board.

**Why this signal.** It is a decision of the firmware itself, so the emulator must make the same one.

**Why another place.** The suggested one is a narrow strip of bare copper at the edge of the board, and it was awkward to solder to. The owner looked at the board view, found a handier point of the same line and used that. We did not write down which one. For the signal it makes no difference: electrically it is the same line. Between the wire and ground there were 3.5 kΩ: not a short, not a break.

### CH1 black: the processor may start

![Point of the signal PLTRST#](measurement/points/ch1.jpg)

**What it is.** `PLTRST#`, the reset of the platform. Low: the processor is held. High: it runs.

**Why this signal.** It is the finish line. When it rises, the controller has done its part of the start-up.

**Why this place.** Two empty pads of a part that is not fitted. The upper one carries the signal. **The lower one is ground:** bridged with solder, the laptop would not start. We measured 80 kΩ to ground before applying power.

These three lines are best seen together:

![Start-up and reboot on the lines CH2, CH6 and CH1](measurement/signals/start-en.svg)

**What you see.** A healthy start: three steps, one after another, always in this order. On a dead board, look for the first step that is missing. Below is a reboot from Windows: only the processor is reset, the supplies do not even notice.

### CH5 grey: the speed of the fan

![Point of the fan pulses](measurement/points/ch5.jpg)

**What it is.** The tachometer. The fan sends pulses, the controller counts them.

**Why this signal.** It shows whether the fan really turns and how the controller reacts when it does not.

**Why this place.** Another tinned dot. The connector of the fan also carries 5 V, and that is too much for the analyser.

![Fan pulses, and the speed while a finger holds the fan](measurement/signals/fan-en.svg)

**What you see.** Above, single pulses: one every 12.4 ms. With two pulses per turn, the usual number, that is about 2,430 rpm. Below, the finger: the speed falls to zero, and after the release the fan runs faster than before for a while.

### CH7 violet and CH8 yellow: the touchpad

| CH7, clock | CH8, data |
|---|---|
| ![Point of the touchpad clock](measurement/points/ch7.jpg) | ![Point of the touchpad data](measurement/points/ch8.jpg) |

**What it is.** The I²C bus between the touchpad and the processor. The controller has nothing to do with it.

**Why these signals.** Not for the emulator. The owner asked whether a finger could be seen on the wires, and it could.

**Why this place.** Two resistors of 33 Ω side by side, one in each line, under the tip of the heat pipe. The colours were meant the other way round. Which line is the clock we saw only in the recording.

![Nine reports of the touchpad, and one of them enlarged](measurement/signals/touchpad-en.svg)

**What you see.** While the finger is on the pad, a report arrives about every 7 ms. Each contains the position of the finger. Thousands of such reports make [the drawing below](#rest-en).

<a id="trouble-en"></a>

## Trouble with the analyser

From the first solder joint to the first good recording it took more than an hour, with a break for the owner in between. If you have the same cheap analyser, this section may save you the evening.

| What happened | Why | What helped |
|---|---|---|
| **The ground check failed.** One probe on the green wire, the other on the metal shell of the USB plug: no beep | In this device the shell is not connected to ground. Our check was wrong, not the wire | The outer flat contact *inside* the plug is ground. There it beeped |
| **Black turned out to be a signal** | The wires were put in by order, and the first is black | We did not rewire. A table of colours stayed next to us, and every step named one wire |
| **The computer lost the device** once | loose USB plug | plugged in again |
| **sigrok-cli could not start it.** `LIBUSB_ERROR_PIPE` while loading firmware, although the WinUSB driver was installed with Zadig | The device (USB ID `0925:3881`, calls itself "Saleae LLC, Logic") already runs a firmware of its own and refused another one | A small recorder of our own. The built-in firmware understands the old protocol of the first Saleae Logic: one command with the speed, then a stream of samples. [tools/record_analyser.py](../tools/record_analyser.py) |
| **The recording stopped at once** | The page that shows the bus still held the output file | a new file name for each recording |
| **Eight channels, all zero,** with the adapter connected | A connector of the wires had bad contact | The owner pressed it in, and the signals came. All zeros mean a wire, a plug or no power. They do not mean that the board is silent |
| **The hooks tore the wires off,** "very, very, very easily", as the owner wrote | The weight of the hook hangs on a tiny solder joint | Tape the hook to the case. Because of this we did not take the hooks off again to measure the new wires with a multimeter: **the voltages of the later wires were never measured** |
| **The touchpad wires were swapped,** clock on violet and data on yellow | two equal resistors side by side | Seen in the recording and corrected in software, no soldering |
| **The fan line stayed silent** and looked like a bad wire | The processor was cold and the fan really stood still | waited two minutes |
| **One recording broke off** | the analyser was unplugged in the belief that soldering came next | started again |

sigrok was still useful, for reading the files. It and our own decoder found the same **6,498 of 6,498** messages in the first recording. Later a fresh checker, who did not know our conclusions, decoded the file with a third program: 7,614 bytes of 7,614 agreed, and no gaps were found.

<a id="evening-en"></a>

## How the evening went

![The table: the laptop upside down, its screen under it, analyser, multimeter](measurement/desk.jpg)

The owner soldered, pressed and unplugged. The AI agent named the next point, started the recordings and compared the bytes.

| Local time, 30–31 December | |
|---|---|
| 23:19 | The chip has been read and the firmware recognised. The board was still unknown |
| 23:27 | Keys `G H T W O` print `r l 5 8 3`. Five of five as written down |
| 23:32 – 00:00 | Ground, data and clock are soldered and checked, one wire at a time |
| 00:14 | The analyser works, with our own recorder |
| 00:17 | The owner asks: can this be shown on the screen, so that I can see what is going on? A live page appears |
| **00:41 – 00:43** | **First real recording. 15 of 15** |
| 00:43 | The battery is connected while the recording runs. The controller gets to know it and starts charging |
| 00:46 – 00:50 | Adapter out and in. Two of the three words for "out" are not as predicted |
| 01:18 | Touchpad wires work: the finger can be seen |
| 01:22 | Adapter out and in again, in Windows. This time every word agrees |
| 01:29 | Power button, three times |
| 01:46 – 01:58 | All eight channels: start-up, fan, sleep, 41 %, reboot |

![The page that showed the bus live, photographed from the screen](measurement/live-bus-page.jpg)

*The live page, in Russian. "Asked: charge in per cent. Answer: 0027", which is 39 % in hexadecimal. On the right the 15 predicted exchanges wait for the next start of the board.*

<a id="result-en"></a>

## Result

The notation: `W3F=0800` means that the controller wrote 0800 into register 3F of the charger, `R12=0108` that it read. On the wire the low byte goes first.

### The first 15 exchanges: 15 of 15

| | Predicted | Recorded |
|---|---|---|
| **As soon as the controller gets power,** nine words in 3.6 ms | `3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200` | the same |
| **Standby supplies are up,** six exchanges | read 12, write `12=0108`, read 3D, write `3D=333B`, read 12, write `12=0109` | the same |

![One message under the magnifier: clock, data and the bytes 12 3F 00 08](measurement/live-one-message.jpg)

*The very first word on the real wires: address `12`, register `3F`, bytes `00 08`. "Take no more than 2.05 A from the adapter." The clock ran at 95 kHz; the emulator assumes about 100.*

### Everything else

| What was done | What the board said | Written down before? |
|---|---|---|
| Battery line active, battery silent | `14=0100 15=20D0`, later `12=0108` | **yes**, agreed |
| Missing sensor `7E` | called five times, a second apart, then never again | **yes**, agreed |
| Temperature sensor `90` | asked who it is (`FE`, answer `50`), then `0B=50` | **yes**, agreed |
| Real battery connected | `39=2200 … 14=0140 15=2190`, three seconds later `14=0E00` | partly, [see the misses](#misses-en) |
| Adapter pulled out, laptop running | `3D=333F 12=0108 12=0109` | **first time wrong** in two words of three. Corrected, written down, second time agreed |
| Adapter back in | `12=0109 3D=333B 12=0108 14=0140 15=2190`, three to four seconds later `14=0E00` | the order and the first three words **yes**, both times. The numbers in 14 and 15 we knew only from the first recording |
| Power button, three times | sensor `90` wakes up, the charger gets one word, `12=0108` | the words yes, their order was written down wrong |
| Start from the battery alone | nine words, `12=0109`, `39=2200`, `3D=333F` | yes, except `39=2200` |
| **Battery reaches 41 %** | `37=9E14 3C=324E`, 0.96 s after the battery had said "41 %" | **yes**, agreed. The prediction came from the firmware of the X409JA, and one bit of `9E14` from the data sheet: the emulator itself wrote `9614` then |
| Adapter out above 41 % | the usual words and also `37=9610 3C=124E` | no |
| Adapter in above 41 % | `37=9E14 3C=324E` again. The charging current rose in three steps, 0.32, 2.30 and 3.58 A | no |
| Keys `G H T W O` | `r l 5 8 3` | **yes**, 5 of 5. Enter was on the list too, but nobody noted what it printed, so it does not count |

![The moment when the battery reaches 41 per cent](measurement/live-41-percent.jpg)

*Nobody did anything for this one. The battery simply charged while the recording ran. According to the data sheet of the charger, the new word allows the battery to help the adapter.*

After the recording we gave the emulator the answers of the real battery. Then it repeated **all 31 exchanges** from the plug to full charging current, and also the other rows of the table above, except the step of 2.30 A. That is a strong confirmation, but it is **not a prediction**: we already knew what had to come out.

One check from the side: the screen of the BIOS showed 18 %, and at the same time the battery answered 18 % on the wires.

![BIOS screen: fan 3593 rpm, processor 75 °C, battery 18 %](measurement/bios.jpg)

<a id="misses-en"></a>

## What we got wrong

| We expected | The board | Why |
|---|---|---|
| Adapter out: `12=8108`, `12=8109` | `12=0108`, `12=0109` | Our table was calculated for a laptop that is switched **off**, and we did not write that down. This one was running. The emulator, asked properly, gives the words of the board |
| The charger gets exactly the current and voltage the battery asks for | The battery asked for `0E3D` and `2198`, the charger got `0E00` and `2190` | This firmware drops the low bits. The numbers in our invented battery were round, so nobody could see it |
| Register 39: `39=2800`, as for all the names we had tried | `39=2200` | It depends on the seventh letter of the maker's name. This battery has a small `d` there, and we had not tried small letters |
| The controller writes `00E4` into cell 02 of the battery when it gets to know it | not there. **But the board writes it later, about 0.3 s after the processor starts, at every power-on and after a reboot,** although the cell already holds `00E4` | **Not explained.** With a filled cell the emulator writes nothing at all. Our guess: the BIOS asks for it, and there is no BIOS in the emulator |
| Button: first the charger, then the sensor | first the sensor | A mistake in our text. The emulator had shown the right order |
| About 0.5 s between the nine words and the next six | 0.63 s | The emulator does not know how fast the supplies of a real board rise. That delay is invented |
| *(nothing)* | A silent battery is called every 5 ms, 200 times a second, for as long as it is silent | We had not mentioned it. The emulator does the same, we had not looked |

**The pattern:** in the words to the *charger* we found no difference between the emulated firmware and the real one *under the same conditions*. There the mistakes were in the conditions we gave it, or in what we wrote down. The write into the battery is the one thing the board does and the emulator does not. Words to the charger and their order can be believed, pauses only sometimes.

<a id="before-after-en"></a>

## Before and after: what the emulator knew without ever seeing hardware

The AI models wrote the emulator on 30 December from the firmware and from public documents. No signal of a real board had been seen by them. Three of them worked separately, and on the X409JA firmware all three gave the same nine words, the same six exchanges and the same start of charging. The version published that evening, 1.0.0, is the state "before".

**We ran exactly that version against the recording,** with the firmware from the board and the answers of the real battery and sensor:

| Emulator | Recordings repeated |
|---|---|
| 1.0.0, default settings | 10 of 12 |
| 1.0.0 with the bit "adapter present" switched on (`--status-bit`) | 11 of 12 |
| now | 12 of 12 |

### What agreed at once

| In the emulator before | On the board |
|---|---|
| The processor core, timers, interrupts, pins, the bus controller | not a line had to be changed, for four new firmware images |
| Nine words at start, six exchanges after them | the same bytes, the same order |
| What is said to a silent battery, and that it is called every 5 ms | the same |
| Five calls to a missing sensor, a second apart | the same |
| Adapter pulled out and put back in a running laptop | the same words |
| The threshold of 41 % and the delay after it | 41 %; 0.97 s in the emulator, 0.96 s on the board |
| The pause before charging is allowed | 2.00 s and 1.99 s |
| Codes of the five keys | the same |

### What differed: the made-up world around the firmware

| In the emulator before | On the board | Now |
|---|---|---|
| **A mistake.** The bit "adapter present" was missing by default (`37=9614`), and with the option it was stuck (`37=9E10` without an adapter) | `9E14` with the adapter, `9610` without | **corrected** |
| The battery had round numbers, an empty cell 02 and another name, and asked for the full current at once | crooked numbers, `00E4` in the cell, a small `d` in the name, first 320 mA and later 3,645 mA | the real answers are used in `measured`. The invented battery stays in the other commands |
| Nobody answered at the address of the temperature sensor | it answers as soon as the laptop is on | added in `measured` |
| **No write of `00E4` into the battery** after the processor has started | there is one at every power-on and after a reboot | **not corrected,** the reason is not known |
| 0.49 s from the nine words to the next six | 0.63 s | **not corrected:** how fast the supplies rise is still invented |
| The laptop waits for the button | this one starts by itself when the adapter is plugged in | not modelled, `measured` presses the button |

### What was wrong in our own notes

The emulator was right and we were not: the words for "adapter out" were taken from a laptop that was off, and the order "charger, then sensor" was written down the wrong way round. And two rules in our text were too broad, because we had tried only round numbers and capital letters: that charging uses exactly what the battery asks for, and that register 39 is the same for all names. Details are in [the table above](#misses-en).

<a id="startup-en"></a>

## A healthy start-up, step by step

One recording, started by plugging in the adapter. This laptop then starts by itself.

| Seconds | What happened |
|---|---|
| 0 | the controller gets power and gives the charger nine orders |
| 0.24 | `RSMRST#` rises: the standby supplies are good, the chipset may wake up |
| 0.63 | the controller looks at the charger: adapter present |
| 0.66 | the controller switches on the main supplies, 0.418 s after `RSMRST#` |
| **0.90** | **the processor may start, 0.243 s after the main supplies** |
| 0.90 | the temperature sensor answers for the first time |
| 1.9 | charging allowed, first 0.32 A |
| 3.9 | charging with 3.58 A |
| 112 | the fan starts to turn, once the processor is warm |

The pause of 0.243 s had been expected as 0.247 s. Ten milliseconds of that number were invented by our model, so part of it is luck.

![The live board at the moment when the processor starts](measurement/live-start.jpg)

*These pictures come from a page we built on the recordings, "the live board". It is in Russian. Yellow is measured, violet was predicted, dotted lines are drawn by us.*

<a id="rest-en"></a>

## Fan, sleep and a finger on the touchpad

None of this was needed to check the emulator. It was simply interesting.

**The fan.** It ran at about 2,430 rpm. The owner held it with a finger for 19 seconds, and the line went to zero at once. Released, it ran up to 2,820 and came back to 2,580 within 15 seconds. That is how a healthy control loop behaves. (The speed assumes two pulses per turn, the usual number. We did not compare it with Windows.)

![The fan is stopped by a finger, then speeds up](measurement/live-fan.jpg)

**Sleep.** The fan stopped, and nothing else changed: the main supplies stayed on, the processor was not reset, the controller went on talking to the battery. **For a repairer this matters:** you cannot tell such a sleeping laptop from a running one by the voltages on its coils.

**Reboot from Windows.** The processor is held in reset for 0.154 s. The supplies are not switched off.

**The adapter's limit.** Charging took between 1.4 and 3.5 A and jumped. Our guess: the board considers its adapter a 45 W one, takes no more than 2.05 A from it, and the battery gets what the laptop leaves over.

**A finger.** The touchpad is an ELAN with its own pair of wires to the processor. It sends coordinates about 140 times a second. These are 4,847 positions of the owner's finger, taken from two wires on the board:

![The trace of a finger, decoded from the touchpad bus](measurement/finger.png)

*The straight lines at the top are false: a second finger touched, and the drawing takes both for one.*

<a id="changes-en"></a>

## What changed in the emulator

- **The bit "adapter present" of the charger.** Bit 11 of register 37 can only be read. The firmware reads the register, changes something and writes it back, so the bit appears in the next word. Version 1.0.0 had it only with `--status-bit`, and then always set. The board shows how it really is: `9E14` with the adapter, `9610` without. Now the emulator does the same, by default. The old behaviour is there with `smbus --plain-charger`.
- **Four more firmware images are recognised:** X415EA.307, X515EA.307, X515EA.309 and X515EAU.204. The processor core did not have to be changed for any of them. X415EA.308 and X415EA.309 were added later the same day, from the [simulator of the whole laptop](https://github.com/Rom1ko315/interactive-laptop-board-simulator).
- **New command `measured`:** it repeats the evening in the emulator and compares the words to the charger with the recording. In the three cases around 41 % it looks only at registers 37 and 3C.
- **New tool:** the recorder for analysers that sigrok cannot start.

The published results for the X409JA did not change: `check` still gives 7 of 7, `versions` 45 of 45.

<a id="repeat-en"></a>

## Repeat the comparison

No laptop and no analyser needed. You need the firmware. The image that was in the board that night came out of its chip and cannot be published. But ASUS offers a file whose controller firmware says the same words:

1. Download **BIOS 316 for the X515EA** from the support page on asus.com, the file `X515EAAS316.zip`, 8.4 MB. SHA-256 of our copy: `724fa145a4e9c618543b2adacd442f053be9bd5254613aa23e185c040cd58b16`.
2. Download the ZIP from the [latest release](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest) and unpack it. The command needs version 1.1.0 or newer.
3. In the folder of the repository:

```
python -m ec_emulator extract X515EAAS316.zip --out firmware/x515ea309.bin
python -m ec_emulator measured
```

It takes about ten seconds and ends with:

```
RESULT: 12 of 12 recordings repeated (8 s)
```

| Firmware | Result |
|---|---|
| X515EAU.204, the one in the board | 12 of 12 |
| X515EA.307 and 309 | 12 of 12 |
| X415EA.307, the board's own, and the newer 308 and 309 | 11 of 12, and the twelfth **must** differ: with its own firmware the keys print what is on them |
| X409JA, another laptop | 6 of 12. It does not drop the low bits, starts charging in another order and does not look for these sensors on this bus |

The last line shows that the comparison can fail. The decoded words from the wires: [measurement/decoded.txt](measurement/decoded.txt). The raw recordings stay with us, because the battery tells its serial number in them.

<a id="limits-en"></a>

## What this does not prove

- **It does not confirm the X409JA.** Its prediction is still [waiting](PREDICTION.md#result-en).
- **It does not tell which firmware is in a board.** All six images of this family say the same words to the charger. We knew the firmware from the chip and from the keys.
- **Pauses are mostly not confirmed.** The one before the six exchanges is wrong by 0.13 s.
- The write of `00E4` into the battery is not repeated and not explained.
- One board, one battery, one evening. The start-up with all eight channels was recorded once.
- Of the keyboard, five keys were pressed. The moment of pressing the power button was not recorded, there was no channel left.
- What happens when a signal is **missing** was not tried on the board. That the controller waits forever is still a result of the emulator only.
- A short circuit, a cracked joint or a sagging supply cannot be found with an emulator at all.

---

<a id="ru"></a>

# 🇷🇺 Съёмка: логический анализатор на живой плате

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

**В ночь на 31 декабря 2026 года эмулятор встретился с настоящей платой.** Мы подпаяли провода к плате исправного ASUS X415EA (без питания), включили его, записали, что его мультиконтроллер говорит заряднику и батарее, и сравнили со списком, который составили до съёмки.

- **Первые 15 обращений к заряднику совпали с предсказанием байт в байт, в том же порядке.**
- Настройка, которая меняется при заряде 41 %, сменилась при 41 %, через 0,96 с. У нас было записано: «41 %, примерно через секунду», по прошивке X409JA.
- **Были и промахи:** два неверных слова при вынутом блоке, округление, которого никто не заметил, одно слово для незнакомого имени батареи. Все они перечислены [ниже](#misses-ru).
- **Это был не X409JA,** для которого эмулятор написан, а родственная плата с другой прошивкой. Сам X409JA до сих пор не снимали.

Повторить сверку можно без ноутбука и без анализатора: [вот как](#repeat-ru).

![Ноутбук, к плате которого подпаяны восемь проводов, справа анализатор](measurement/wired.jpg)

*Восемь сигналов и земля. Серые плашки на фото закрывают наклейки с серийными номерами.*

**На этой странице:** [ноутбук](#laptop-ru) · [что записали заранее](#before-ru) · [провода](#wires-ru) · [**точки пайки и их сигналы**](#points-ru) · [проблемы с анализатором](#trouble-ru) · [как прошёл вечер](#evening-ru) · [результат](#result-ru) · [где мы ошиблись](#misses-ru) · [**до железа и после**](#before-after-ru) · [запуск по шагам](#startup-ru) · [вентилятор, сон, тачпад](#rest-ru) · [что изменилось в эмуляторе](#changes-ru) · [повторить](#repeat-ru) · [чего это не доказывает](#limits-ru)

<a id="laptop-ru"></a>

## Ноутбук

| | |
|---|---|
| Плата | ASUS X415EA, на ней напечатано `X415EA MAIN BOARD R2.0` |
| Процессор, память | Intel Core i3-1115G4, 8 ГБ |
| **Мультиконтроллер** | **ITE, маркировка `IT5125E-128`, вторая строка `2131-CXA`** |
| Как его называет прошивка | внутри стоит текст `ITE8226-EC`. Маркировка на корпусе и имя в прошивке не совпадают, и здесь, и на X409JA. Ядро — Andes NDS32 |
| Прошивка в чипе в ту ночь | EC `X515EAU.204`, из BIOS X515EAU 303 |
| Зарядник | маркировка `SN2867RUYR`, считается той же микросхемой, что [BQ24780S](https://www.ti.com/lit/gpn/bq24780s) от Texas Instruments |
| Батарея | ASUS X412-47, две банки; по её данным, новая вмещала 4730 мА·ч, полный заряд сейчас — 4027 |

**Прошивка была не родная.** X415EA — ноутбук на 14 дюймов, а в нём раньше оказался BIOS от 15-дюймового X515. Поэтому клавиатура печатала не те буквы. Для ремонта это поломка. Для нас это подарок: эмулятору надо было предсказать чепуху, а чепуху трудно угадать случайно.

Ноутбук был донором на запчасти, его не жалко. Перед съёмкой владелец запаял на нём недостающий силовой транзистор, и ноутбук запустился.

| | |
|---|---|
| ![Плата снизу, с системой охлаждения](measurement/board.jpg) | ![Мультиконтроллер и разъём клавиатуры](measurement/controller.jpg) |
| Сторона под нижней крышкой. Все точки здесь, поэтому плату из корпуса не вынимали | Большая квадратная микросхема слева — мультиконтроллер. Длинный белый разъём с надписью `KB` справа вверху — клавиатура |

![Надпись X415EA MAIN BOARD R2.0 на другой стороне платы](measurement/silkscreen.jpg)

<a id="before-ru"></a>

## Что записали заранее

Здесь важен порядок: сначала список, потом провода.

| Местное время | Что записано |
|---|---|
| 30 декабря, около 20:00 | Вышла версия 1.0.0 этого репозитория с [предсказанием для X409JA](PREDICTION.md#ru): девять слов, шесть обращений после них, молчащая батарея, порог 41 % со словом `37=9E14` |
| 30 декабря, 21:51 | То же для прошивок X415EA и X515, в нашей закрытой тетради |
| 30 декабря, 23:21 | Какие буквы напечатает клавиатура: чип к этому времени прочитали, прошивку узнали |
| 31 декабря, 00:14 | Последние уточнения: первое слово будет `3F=0800`, датчик по адресу `7E` не ответит, его место на плате пустое |
| **31 декабря, 00:41** | **начало первой настоящей записи** |
| 00:50 | Исправленные слова для «блок вынут», до второй попытки |
| 00:52 | Что будет от кнопки включения, до того как её нажали |

**Что можно проверить самому:** первую строку. Тот релиз и его файлы были открыты до съёмки. Остальные строки — коммиты закрытой тетради. Показать её мы не можем, так что тут придётся поверить на слово.

<a id="wires-ru"></a>

## Провода

![Анализатор и его распиновка](measurement/analyser.jpg)

Анализатор из самых дешёвых: 24 МГц, восемь каналов, без имени. Владелец вставил провода как получилось, и цвета мы менять не стали. **Чёрный здесь — канал, а не земля,** это стоит прочитать дважды.

| Канал | Цвет | Сигнал простыми словами | Как на схемах |
|---|---|---|---|
| CH1 | чёрный | процессору можно стартовать | `PLTRST#` |
| CH2 | коричневый | дежурные питания готовы, чипсету можно просыпаться | `RSMRST#` |
| CH3 | белый | такт шины с зарядником и батареей | такт SMBus |
| CH4 | красный | данные той же шины | данные SMBus |
| CH5 | серый | обороты, импульсы от вентилятора | тахометр |
| CH6 | оранжевый | мультиконтроллер включает основные питания | ножка E0 в этом эмуляторе |
| CH7 | фиолетовый | такт тачпада | такт I²C |
| CH8 | жёлтый | данные тачпада | данные I²C |
| CLK | синий | не используется | |
| GND | **зелёный** | земля | |

**Как искали точки.** По файлу платы ровно этой ревизии и никогда на самой микросхеме: её ножки слишком близко друг к другу. Потом место каждой точки отмечали на фото платы, снятом владельцем. Номера деталей из файла платы мы не публикуем. Все точки показаны [ниже](#points-ru).

**Как проверяли провод до подачи питания,** по одному:

1. Блока и батареи нет. К точке припаян и закреплён тонкий провод.
2. Омы от свободного конца провода до *дальнего* конца того же резистора. Провод шины показал 4,6 кОм, провод тачпада 33 Ом: ровно сам резистор. Значит, провод на нужной стороне и ничего не замкнуто.
3. Для шины ещё вольты с подключённым блоком: **3,3 В на обеих линиях**. Больше примерно 3,6 В на вход такого анализатора подавать нельзя. И только потом крючок.

Не подключайте анализатор к 19 В, главной линии питания, батарее и дросселям. Крючки ставьте и снимайте без питания.

<a id="points-ru"></a>

## Точки пайки и их сигналы

Это те самые картинки, по которым паял владелец. Исключение одно, оранжевый провод: для него владелец выбрал место удобнее. Слева место на плате, справа оно же крупно, красный кружок — точка. Цветной кружочек показывает цвет провода. Сигналы под ними вырезаны из настоящих записей, а не нарисованы от руки.

**Как читать сигналы.** Анализатор различает только два состояния: высокий уровень и низкий. На двух линиях шины высокий — это 3,3 В по мультиметру, на остальных мы его не мерили. Поэтому на картинках видно, *когда* линия переключилась, а не сколько на ней вольт.

**Как выбирали точки.** Три правила: точка на той стороне, что открыта при снятой нижней крышке; она крупнее ножки мультиконтроллера; рядом нет ничего опасного.

### GND, зелёный: земля

![Медное кольцо вокруг отверстия под винт](measurement/points/gnd.jpg)

**Что это.** Голое медное кольцо вокруг отверстия, соединённое с землёй платы.

**Зачем.** Любой сигнал меряется относительно земли. Без этого провода анализатор видит шум. Его подключают первым и снимают последним. Кольцо большое, пайка держится.

### CH3 белый и CH4 красный: разговор с зарядником и батареей

| CH3, такт | CH4, данные |
|---|---|
| ![Точка линии такта](measurement/points/ch3.jpg) | ![Точка линии данных](measurement/points/ch4.jpg) |

**Что это.** Два провода шины SMBus. На них висят мультиконтроллер, зарядник, батарея и датчик температуры. Такт отбивает ритм, по линии данных идут биты.

**Зачем эти сигналы.** Это главная проверка всего вечера. Эмулятор предсказал слова, а слова видно только здесь.

**Почему это место.** На каждой линии стоит маленький резистор, который подтягивает её к 3,3 В. Мы взяли его конец со стороны мультиконтроллера. Ножки самой микросхемы слишком близко друг к другу, а у разъёма батареи рядом с этими же линиями полное напряжение батареи.

![Девять приказов заряднику и первый из них крупно](measurement/signals/bus-ru.svg)

**Что видно.** Девять пачек — девять приказов. Крупно первый: четыре байта, то есть адрес зарядника, регистр и число `0800` младшим байтом вперёд. На каждый байт девять тактов: восемь битов и один на ответ «принял».

### CH2 коричневый: дежурные питания готовы

![Точка сигнала RSMRST#](measurement/points/ch2.jpg)

**Что это.** `RSMRST#`. Этой линией мультиконтроллер говорит чипсету: дежурные питания есть, можно просыпаться.

**Зачем этот сигнал.** Это первая веха запуска. Если он остался внизу, дальше ничего произойти не может, и искать надо в дежурных питаниях.

**Почему это место.** Круглый лужёный бугорок у угла мультиконтроллера, к нему легко припаяться.

### CH6 оранжевый: включить основные питания

![Точка, которую предложили для основных питаний, но паяли не к ней](measurement/points/ch6.jpg)

*На картинке точка, которую предложил агент. **Паяли не сюда.***

**Что это.** Выход мультиконтроллера, ножка E0 в этом эмуляторе. Высокий уровень — включить основные питания платы.

**Зачем этот сигнал.** Это решение самой прошивки, значит, и эмулятор должен принять такое же.

**Почему другое место.** Предложенная точка — узкая полоска голой меди у края платы, паяться к ней неудобно. Владелец посмотрел по борде, нашёл на той же линии точку удобнее и взял её. Какую именно, мы не записали. Для сигнала разницы нет: электрически это одна линия. Между проводом и землёй было 3,5 кОм: не замкнуто и не оборвано.

### CH1 чёрный: процессору можно стартовать

![Точка сигнала PLTRST#](measurement/points/ch1.jpg)

**Что это.** `PLTRST#`, общий сброс. Низкий уровень — процессор держат, высокий — он работает.

**Зачем этот сигнал.** Это финиш. Когда он поднялся, мультиконтроллер свою часть запуска выполнил.

**Почему это место.** Две пустые площадки от детали, которую на плату не поставили. На верхней сигнал. **Нижняя — земля:** замкни их припоем, и ноутбук не запустится. До подачи питания намерили 80 кОм на землю.

Эти три линии лучше смотреть вместе:

![Запуск и перезагрузка на линиях CH2, CH6 и CH1](measurement/signals/start-ru.svg)

**Что видно.** Исправный запуск: три ступеньки одна за другой, в таком порядке. На мёртвой плате ищите первую, которой нет. Ниже перезагрузка из Windows: сбрасывают только процессор, питания этого даже не замечают.

### CH5 серый: обороты вентилятора

![Точка импульсов вентилятора](measurement/points/ch5.jpg)

**Что это.** Тахометр. Вентилятор шлёт импульсы, мультиконтроллер их считает.

**Зачем этот сигнал.** Видно, крутится ли вентилятор на самом деле и что делает мультиконтроллер, если нет.

**Почему это место.** Ещё один лужёный бугорок. На самом разъёме вентилятора есть ещё и 5 В, для анализатора это много.

![Импульсы вентилятора и обороты, пока его держат пальцем](measurement/signals/fan-ru.svg)

**Что видно.** Сверху отдельные импульсы, один каждые 12,4 мс. При двух импульсах на оборот, а это обычное число, выходит около 2430 об/мин. Снизу палец: обороты падают до нуля, а после отпускания вентилятор какое-то время крутится быстрее, чем раньше.

### CH7 фиолетовый и CH8 жёлтый: тачпад

| CH7, такт | CH8, данные |
|---|---|
| ![Точка такта тачпада](measurement/points/ch7.jpg) | ![Точка данных тачпада](measurement/points/ch8.jpg) |

**Что это.** Шина I²C между тачпадом и процессором. Мультиконтроллер к ней отношения не имеет.

**Зачем эти сигналы.** Не для эмулятора. Владелец спросил, будет ли видно палец по проводам, и его стало видно.

**Почему это место.** Два резистора по 33 Ом рядом, по одному в каждой линии, под кончиком тепловой трубки. Цвета задумывались наоборот. Какая линия такт, стало ясно только по записи.

![Девять отчётов тачпада и один из них крупно](measurement/signals/touchpad-ru.svg)

**Что видно.** Пока палец на тачпаде, отчёт приходит примерно каждые 7 мс. В каждом — где палец. Из тысяч таких отчётов и вышел [рисунок ниже](#rest-ru).

<a id="trouble-ru"></a>

## Проблемы с анализатором

От первой пайки до первой хорошей записи прошло больше часа, правда, владелец в это время ненадолго отходил. Если у вас такой же дешёвый анализатор, этот раздел может сберечь вам вечер.

| Что случилось | Почему | Что помогло |
|---|---|---|
| **Не прошла проверка земли.** Один щуп на зелёном проводе, второй на металле USB-штекера: не пищит | У этого прибора корпус штекера не соединён с землёй. Неверной была проверка, а не провод | Земля — крайний плоский контакт *внутри* штекера. Там запищало |
| **Чёрный оказался сигналом** | Провода вставлены по порядку, и первый из них чёрный | Не переставляли. Табличка цветов лежала рядом, и каждый шаг называл один провод |
| **Компьютер потерял прибор,** один раз | отошёл USB | вставили заново |
| **sigrok-cli не смог его запустить.** `LIBUSB_ERROR_PIPE` при загрузке прошивки, хотя драйвер WinUSB поставлен программой Zadig | В приборе (USB `0925:3881`, называет себя «Saleae LLC, Logic») уже работает своя прошивка, чужую он не принял | Своя небольшая программа записи. Встроенная прошивка понимает старый протокол первого Saleae Logic: одна команда со скоростью, дальше поток отсчётов. [tools/record_analyser.py](../tools/record_analyser.py) |
| **Запись сразу обрывалась** | Файл ещё держала страница, которая показывает шину | новое имя файла для каждой записи |
| **Восемь каналов, и на всех ноль,** хотя блок подключён | Плохой контакт в разъёме проводов | Владелец поправил разъём, и сигналы пошли. Нули на всех каналах — это провод, разъём или нет питания. Это не значит, что плата молчит |
| **Крючки отрывали провода,** «очень и очень и очень легко», как написал владелец | Вес крючка висит на крошечной пайке | Приклеить крючок скотчем к корпусу. Из-за этого крючки не стали снимать, чтобы померить новые провода мультиметром: **напряжения на поздних проводах так и не измерены** |
| **Провода тачпада стояли наоборот:** на фиолетовом такт, на жёлтом данные | два одинаковых резистора рядом | Увидели по записи и поправили в программе, без пайки |
| **Линия вентилятора молчала,** и казалось, что провод плохой | Процессор был холодный, вентилятор и правда стоял | подождали две минуты |
| **Одна запись сорвалась** | анализатор выдернули: думали, что дальше пайка | начали заново |

Сам sigrok всё равно пригодился, для чтения файлов. Он и наш разбор нашли в первой записи одни и те же **6498 сообщений из 6498**. Потом свежий проверяющий, который не видел наших выводов, разобрал файл третьей программой: совпали 7614 байт из 7614, пропусков он не нашёл.

<a id="evening-ru"></a>

## Как прошёл вечер

![Стол: ноутбук вверх дном, под ним его экран, анализатор, мультиметр](measurement/desk.jpg)

Владелец паял, нажимал и выдёргивал. ИИ-агент называл следующую точку, включал запись и сверял байты.

| Местное время, 30–31 декабря | |
|---|---|
| 23:19 | Чип прочитан, прошивка узнана. Какая это плата, ещё неизвестно |
| 23:27 | Клавиши `G H T W O` печатают `r l 5 8 3`. Пять из пяти, как записано |
| 23:32 – 00:00 | Земля, данные и такт припаяны и проверены, по одному проводу |
| 00:14 | Анализатор работает, с нашей программой записи |
| 00:17 | Владелец спрашивает: а можно это как-то показать на экране, чтобы и мне было видно, что происходит? Появляется живая страница |
| **00:41 – 00:43** | **Первая настоящая запись. 15 из 15** |
| 00:43 | Прямо во время записи подключена батарея. Мультиконтроллер знакомится с ней и начинает заряд |
| 00:46 – 00:50 | Блок вынут и вставлен. Два слова из трёх для «вынут» не такие, как предсказано |
| 01:18 | Провода тачпада работают: виден палец |
| 01:22 | Блок вынут и вставлен ещё раз, уже в Windows. Теперь совпало каждое слово |
| 01:29 | Кнопка включения, три раза |
| 01:46 – 01:58 | Все восемь каналов: запуск, вентилятор, сон, 41 %, перезагрузка |

![Страница, которая показывала шину вживую, сфотографирована с экрана](measurement/live-bus-page.jpg)

*Живая страница. «Спросил: заряд в процентах. Ответ: 0027» — это 39 % в шестнадцатеричной записи. Справа 15 предсказанных обращений ждут следующего запуска платы.*

<a id="result-ru"></a>

## Результат

Обозначения: `W3F=0800` — мультиконтроллер записал 0800 в регистр 3F зарядника, `R12=0108` — прочитал. По проводу первым идёт младший байт.

### Первые 15 обращений: 15 из 15

| | Предсказано | Записано |
|---|---|---|
| **Мультиконтроллер получил питание,** девять слов за 3,6 мс | `3F=0800 12=0108 14=0000 15=0000 3B=CE10 37=9610 3C=124E 3D=333F 39=0200` | то же |
| **Поднялись дежурные питания,** шесть обращений | чтение 12, запись `12=0108`, чтение 3D, запись `3D=333B`, чтение 12, запись `12=0109` | то же |

![Одно сообщение под лупой: такт, данные и байты 12 3F 00 08](measurement/live-one-message.jpg)

*Самое первое слово на настоящих проводах: адрес `12`, регистр `3F`, байты `00 08`. «От блока бери не больше 2,05 А». Такт шёл на 95 кГц, в эмуляторе принято около 100.*

### Всё остальное

| Что делали | Что сказала плата | Записано заранее? |
|---|---|---|
| Линия батареи активна, сама батарея молчит | `14=0100 15=20D0`, позже `12=0108` | **да**, совпало |
| Датчик `7E`, которого нет | позвали пять раз с шагом в секунду и больше не звали | **да**, совпало |
| Датчик температуры `90` | спросили, кто он (`FE`, ответ `50`), потом `0B=50` | **да**, совпало |
| Подключили настоящую батарею | `39=2200 … 14=0140 15=2190`, через три секунды `14=0E00` | частично, [см. промахи](#misses-ru) |
| Вынули блок, ноутбук работает | `3D=333F 12=0108 12=0109` | **в первый раз неверно** два слова из трёх. Исправили, записали, во второй раз совпало |
| Вставили блок | `12=0109 3D=333B 12=0108 14=0140 15=2190`, через три-четыре секунды `14=0E00` | порядок и первые три слова **да**, оба раза. Числа в 14 и 15 мы знали уже из первой записи |
| Кнопка включения, три раза | просыпается датчик `90`, зарядник получает одно слово, `12=0108` | слова да, порядок записан неверно |
| Старт от одной батареи | девять слов, `12=0109`, `39=2200`, `3D=333F` | да, кроме `39=2200` |
| **Батарея дошла до 41 %** | `37=9E14 3C=324E` через 0,96 с после ответа батареи «41 %» | **да**, совпало. Предсказание взято из прошивки X409JA, а один бит в `9E14` — из даташита: сам эмулятор тогда писал `9614` |
| Вынули блок выше 41 % | обычные слова и ещё `37=9610 3C=124E` | нет |
| Вставили блок выше 41 % | снова `37=9E14 3C=324E`. Ток заряда рос в три ступени: 0,32, 2,30 и 3,58 А | нет |
| Клавиши `G H T W O` | `r l 5 8 3` | **да**, 5 из 5. В списке был ещё Enter, но что он напечатал, никто не записал, поэтому он не засчитан |

![Момент, когда батарея дошла до 41 процента](measurement/live-41-percent.jpg)

*Ради этого никто ничего не делал: батарея просто заряжалась, пока шла запись. Судя по даташиту зарядника, новое слово разрешает батарее помогать блоку.*

После съёмки мы дали эмулятору ответы настоящей батареи. Тогда он повторил **все 31 обращение** от включения блока до полного тока заряда, а ещё остальные строки таблицы выше, кроме ступени 2,30 А. Это сильное подтверждение, но **не предсказание**: мы уже знали, что должно выйти.

Проверка со стороны: экран BIOS показывал 18 %, и в те же минуты батарея отвечала по проводам 18 %.

![Экран BIOS: вентилятор 3593 об/мин, процессор 75 °C, батарея 18 %](measurement/bios.jpg)

<a id="misses-ru"></a>

## Где мы ошиблись

| Чего ждали | Что на плате | Почему |
|---|---|---|
| Блок вынут: `12=8108`, `12=8109` | `12=0108`, `12=0109` | Таблица посчитана для **выключенного** ноутбука, а мы этого не записали. Этот работал. Если спросить эмулятор правильно, он даёт слова платы |
| Зарядник получает ровно те ток и напряжение, что просит батарея | Батарея просила `0E3D` и `2198`, в зарядник ушло `0E00` и `2190` | Эта прошивка отбрасывает младшие биты. У нашей придуманной батареи числа были круглые, и заметить это было нельзя |
| Регистр 39: `39=2800`, как для всех имён, которые мы пробовали | `39=2200` | Он зависит от седьмой буквы имени изготовителя. Здесь там строчная `d`, а строчных мы не пробовали |
| Мультиконтроллер запишет `00E4` в ячейку 02 батареи, когда с ней знакомится | в этом месте записи нет. **Но плата делает её позже, примерно через 0,3 с после старта процессора, при каждом включении и после перезагрузки,** хотя в ячейке уже стоит `00E4` | **Не объяснено.** С заполненной ячейкой эмулятор не пишет вообще ничего. Наша догадка: об этом просит BIOS, а в эмуляторе его нет |
| Кнопка: сначала зарядник, потом датчик | сначала датчик | Ошибка в нашем тексте. Эмулятор показывал верный порядок |
| Около 0,5 с между девятью словами и следующими шестью | 0,63 с | Эмулятор не знает, как быстро поднимаются питания настоящей платы. Эта задержка придумана |
| *(ничего)* | Молчащую батарею зовут каждые 5 мс, 200 раз в секунду, пока она молчит | Мы об этом не написали. Эмулятор делает так же, просто мы не посмотрели |

**Что тут общего:** в словах *заряднику* при *одинаковых условиях* разницы между прошивкой в эмуляторе и настоящей мы не нашли. Ошибки там были в условиях, которые мы ей дали, или в том, что мы записали. А запись в батарею — единственное, что плата делает, а эмулятор нет. Словам заряднику и их порядку верить можно, паузам — не всегда.

<a id="before-after-ru"></a>

## До железа и после: что эмулятор знал, ни разу не видев платы

ИИ-модели написали эмулятор 30 декабря по прошивке и открытым документам. Ни одного сигнала с настоящей платы они не видели. Три модели работали отдельно, и на прошивке X409JA все три дали одни и те же девять слов, те же шесть обращений и то же начало заряда. Состояние «до» — это версия 1.0.0, опубликованная в тот же вечер.

**Мы прогнали против записи именно её,** с прошивкой из платы и ответами настоящих батареи и датчика:

| Эмулятор | Повторено записей |
|---|---|
| 1.0.0 с обычными настройками | 10 из 12 |
| 1.0.0 с включённым битом «блок есть» (`--status-bit`) | 11 из 12 |
| сейчас | 12 из 12 |

### Что сошлось сразу

| Что было в эмуляторе до железа | Что на плате |
|---|---|
| Ядро процессора, таймеры, прерывания, ножки, контроллер шины | не пришлось менять ни строчки, хотя прошивок добавилось четыре |
| Девять слов при старте и шесть обращений после них | те же байты в том же порядке |
| Что говорят молчащей батарее и что зовут её каждые 5 мс | то же |
| Пять вызовов отсутствующего датчика с шагом в секунду | то же |
| Блок вынут и вставлен у работающего ноутбука | те же слова |
| Порог 41 % и задержка после него | 41 %; в эмуляторе 0,97 с, на плате 0,96 с |
| Пауза перед разрешением заряда | 2,00 с и 1,99 с |
| Коды пяти клавиш | те же |

### Что отличалось: придуманный мир вокруг прошивки

| Что было в эмуляторе до железа | Что на плате | Сейчас |
|---|---|---|
| **Ошибка.** Бита «блок есть» по умолчанию не было (`37=9614`), а с ключом он залипал (`37=9E10` без блока) | `9E14` с блоком, `9610` без него | **исправлено** |
| У батареи круглые числа, пустая ячейка 02, другое имя, и она сразу просит полный ток | числа некруглые, в ячейке `00E4`, в имени строчная `d`, сначала просит 320 мА, потом 3645 | настоящие ответы стоят в `measured`. В остальных командах батарея по-прежнему придуманная |
| По адресу датчика температуры никто не отвечал | он отвечает, как только ноутбук включён | добавлен в `measured` |
| **Нет записи `00E4` в батарею** после старта процессора | она есть при каждом включении и после перезагрузки | **не исправлено,** причина неизвестна |
| 0,49 с от девяти слов до следующих шести | 0,63 с | **не исправлено:** скорость подъёма питаний по-прежнему придумана |
| Ноутбук ждёт кнопку | этот стартует сам, как только вставлен блок | не изображено, `measured` нажимает кнопку |

### Где ошиблись мы, а не эмулятор

Эмулятор был прав, а мы нет: слова для «блок вынут» взяли у выключенного ноутбука, а порядок «зарядник, потом датчик» записали наоборот. И два правила в нашем тексте оказались слишком общими, потому что пробовали мы только круглые числа и заглавные буквы: что заряд идёт ровно тем, что просит батарея, и что регистр 39 одинаков для всех имён. Подробно — в [таблице выше](#misses-ru).

<a id="startup-ru"></a>

## Исправный запуск по шагам

Одна запись, запуск от подключения блока. После этого ноутбук стартует сам.

| Секунды | Что произошло |
|---|---|
| 0 | мультиконтроллер получил питание и отдал заряднику девять приказов |
| 0,24 | поднялся `RSMRST#`: дежурные питания готовы, чипсету можно просыпаться |
| 0,63 | мультиконтроллер посмотрел на зарядник: блок есть |
| 0,66 | мультиконтроллер включил основные питания, через 0,418 с после `RSMRST#` |
| **0,90** | **процессору можно стартовать, через 0,243 с после основных питаний** |
| 0,90 | впервые ответил датчик температуры |
| 1,9 | заряд разрешён, сначала 0,32 А |
| 3,9 | заряд током 3,58 А |
| 112 | процессор нагрелся, тронулся вентилятор |

Паузу 0,243 с мы ждали как 0,247 с. Десять миллисекунд в этом числе придумала наша модель, так что отчасти это везение.

![Живая плата в момент, когда стартует процессор](measurement/live-start.jpg)

*Эти картинки — со страницы «живая плата», которую мы собрали по записям. Жёлтое снято с платы, фиолетовое предсказано, пунктир дорисован нами.*

<a id="rest-ru"></a>

## Вентилятор, сон и палец на тачпаде

Для проверки эмулятора это было не нужно. Просто интересно.

**Вентилятор.** Он держал около 2430 об/мин. Владелец придержал его пальцем на 19 секунд, и линия сразу упала в ноль. После отпускания вентилятор раскрутился до 2820 и за 15 секунд вернулся к 2580. Так ведёт себя исправное управление. (Обороты посчитаны из двух импульсов на оборот, это обычное число. С показаниями Windows не сверяли.)

![Вентилятор остановлен пальцем, потом разгоняется](measurement/live-fan.jpg)

**Сон.** Вентилятор остановился, и больше ничего не изменилось: основные питания остались, сброса процессора не было, мультиконтроллер продолжал говорить с батареей. **Мастеру это важно:** по напряжениям на дросселях такой спящий ноутбук не отличить от работающего.

**Перезагрузка из Windows.** Процессор держат в сбросе 0,154 с. Питания при этом не выключаются.

**Предел блока.** Ток заряда прыгал от 1,4 до 3,5 А. Наша догадка: плата считает свой блок 45-ваттным, не берёт от него больше 2,05 А, и батарее достаётся то, что оставил ноутбук.

**Палец.** Тачпад здесь ELAN, у него своя пара проводов к процессору. Координаты он шлёт примерно 140 раз в секунду. Вот 4847 положений пальца владельца, снятые с двух проводов на плате:

![След пальца, разобранный с шины тачпада](measurement/finger.png)

*Прямые линии сверху ложные: коснулся второй палец, а рисунок принимает оба за один.*

<a id="changes-ru"></a>

## Что изменилось в эмуляторе

- **Бит «блок есть» у зарядника.** Бит 11 регистра 37 можно только прочитать. Прошивка читает регистр, что-то в нём меняет и пишет обратно, поэтому бит виден в следующем слове. В версии 1.0.0 он был только с ключом `--status-bit` и тогда стоял всегда. Плата показала, как на самом деле: `9E14` с блоком, `9610` без него. Теперь эмулятор делает так же, без всяких ключей. Прежнее поведение осталось: `smbus --plain-charger`.
- **Узнаёт ещё четыре прошивки:** X415EA.307, X515EA.307, X515EA.309 и X515EAU.204. Ядро процессора ни для одной менять не пришлось. X415EA.308 и X415EA.309 добавлены позже в тот же день, из [симулятора целого ноутбука](https://github.com/Rom1ko315/interactive-laptop-board-simulator#ru).
- **Новая команда `measured`:** повторяет тот вечер в эмуляторе и сверяет слова заряднику с записью. В трёх случаях около 41 % смотрит только на регистры 37 и 3C.
- **Новый инструмент:** программа записи для анализаторов, которые sigrok не может запустить.

Опубликованные результаты для X409JA не изменились: `check` по-прежнему даёт 7 из 7, `versions` — 45 из 45.

<a id="repeat-ru"></a>

## Повторить сверку

Ни ноутбук, ни анализатор не нужны, нужна прошивка. Та, что стояла в плате в ту ночь, прочитана из её чипа, публиковать её нельзя. Но на сайте ASUS лежит файл, где прошивка мультиконтроллера говорит те же слова:

1. Скачайте со страницы поддержки на asus.com **BIOS 316 для X515EA**, файл `X515EAAS316.zip`, 8,4 МБ. SHA-256 нашего файла: `724fa145a4e9c618543b2adacd442f053be9bd5254613aa23e185c040cd58b16`.
2. Скачайте ZIP из [последнего релиза](https://github.com/Rom1ko315/ite-ec-emulator/releases/latest) и распакуйте. Команда есть начиная с версии 1.1.0.
3. В папке репозитория:

```
python -m ec_emulator extract X515EAAS316.zip --out firmware/x515ea309.bin
python -m ec_emulator measured
```

Это примерно десять секунд, в конце должно быть:

```
RESULT: 12 of 12 recordings repeated (8 s)
```

То есть повторены 12 записей из 12.

| Прошивка | Результат |
|---|---|
| X515EAU.204, та самая из платы | 12 из 12 |
| X515EA.307 и 309 | 12 из 12 |
| X415EA.307, родная для платы, и более новые 308 и 309 | 11 из 12, и двенадцатая **обязана** отличаться: с родной прошивкой клавиши печатают то, что на них написано |
| X409JA, другой ноутбук | 6 из 12. Она не отбрасывает младшие биты, начинает заряд в другом порядке и не ищет эти датчики на этой шине |

Последняя строка показывает, что сверка умеет и не сойтись. Расшифровка слов с проводов: [measurement/decoded.txt](measurement/decoded.txt). Сырые записи остаются у нас: батарея называет в них свой серийный номер.

<a id="limits-ru"></a>

## Чего это не доказывает

- **X409JA этим не подтверждён.** Его предсказание всё ещё [ждёт](PREDICTION.md#result-ru).
- **Узнать по шине, какая прошивка в плате, нельзя.** Все шесть прошивок этого семейства говорят заряднику одно и то же. Прошивку мы знали из чипа и по клавишам.
- **Паузы в основном не подтверждены.** Та, что перед шестью обращениями, ошибочна на 0,13 с.
- Запись `00E4` в батарею не повторена и не объяснена.
- Одна плата, одна батарея, один вечер. Запуск всеми восемью каналами снят один раз.
- На клавиатуре нажали пять клавиш. Сам момент нажатия кнопки включения не записан: свободного канала не осталось.
- Что будет, если сигнал **пропал**, на плате не пробовали. Что мультиконтроллер ждёт вечно, известно пока только из эмулятора.
- Замыкание, треснувшую пайку или просевшее питание эмулятором не найти вообще.
