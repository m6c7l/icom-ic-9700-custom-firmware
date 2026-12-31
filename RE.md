# Inside the IC-9700 firmware

How the features of the [IC-9700 custom firmware patcher](https://m6c7l.github.io/ic9700/) were found and built, and how you can look around on your own.

All addresses are for the main program of **Icom E 1.50** and are the same in **SQ6EMM 20261119v14**, unless noted.

No Icom code is shown or distributed here.
You need Icom's `9700E150.dat`.
Version 1.60 is not covered, because Icom has signed it and says that there is no way back.

## How it works

- [What was changed](#what-was-changed)
- [What it builds on](#what-it-builds-on)
- [The map](#the-map)
- [Try it: ten minutes to the first result](#try-it-ten-minutes-to-the-first-result)
- [The radio on the desk: an emulator that draws screens](#the-radio-on-the-desk-an-emulator-that-draws-screens)
- [Case 1: a wider scope](#case-1-a-wider-scope)
- [Case 2: thinner lines in the waterfall](#case-2-thinner-lines-in-the-waterfall)
- [Case 3: the meter](#case-3-the-meter)
- [Case 4: command 29](#case-4-command-29)
- [Where to put new code](#where-to-put-new-code)
- [A patch without Icom's code](#a-patch-without-icoms-code)
- [Mistakes worth knowing](#mistakes-worth-knowing)
- [If you want to start](#if-you-want-to-start)

## What was changed

| Feature | How it works inside |
|---|---|
| Display themes | A small loader exchanges only the parts that differ between the themes: colours, positions, pictures and fonts ([more](#where-to-put-new-code)) |
| Memory name in the scope | Own code in the drawing of the title bar takes the channel name instead of the fixed text |
| Wider scope spans | Extended tables, the hardware can already do it ([case 1](#case-1-a-wider-scope)) |
| Thinner lines in the waterfall | A filter setting of the hardware that Icom never offers, plus a new menu line ([case 2](#case-2-thinner-lines-in-the-waterfall)) |
| Expanded meter | New level tables, scales and pictures ([case 3](#case-3-the-meter)) |
| Hidden scope keys | The short press of M.SCOPE goes to own code, which gives the scope a taller layout |
| Two band memory scan | The list of scan types is copied to a new place and gets one more entry with its own scan code |
| CAT command 29 | A wrapper around Icom's command handler ([case 4](#case-4-command-29)) |

## What it builds on

This firmware needs the published work of [Dawid SQ6EMM](https://github.com/sq6emm/icom-custom-firmware) (MIT license):

- **[Unpacker, repacker and format description](https://github.com/sq6emm/ic705-ic9700-ic905-bring-your-own-firmware):** they turn Icom's `.dat` file into a normal ARM program and back. The analysis could start directly with the program.
- **Bootloader:** it can start the previous firmware from the second slot, which makes tests on a real radio less risky. It is part of both patched versions.
- **Start screen code**, and his "Scope dB/div" setting as an example for a new menu line.

The patcher works with Icom's original file and with his version 20261119v14.

## The map

The main processor is an ARM Cortex-A9 (Renesas RZ/A1 family).
The DSPs and the FPGA have their own programs, which this project does not touch.

| Address | Content |
|---|---|
| `0x18010000`, `0x18800000` | the two firmware slots in the flash memory, packed |
| `0x20005000` to `0x2040A334` | main program, 4.2 MB, unpacked into RAM at start |
| `0x2040A334` to `0x20410000` | 23 KB free in Icom's version, almost completely used by SQ6EMM's |
| from `0x20410000` | variables |
| `0x0C000000` | graphics pack: 541 pictures, 32 bits per pixel |
| `0x04000000` | registers of the FPGA |

The program runs from RAM and contains ARM and Thumb code.
It has no function names, but about 4000 readable texts.
Two fonts are ordinary TrueType files.

## Try it: ten minutes to the first result

You need Python 3, `pip install unicorn`, Icom's file and SQ6EMM's unpacker:

```sh
git clone https://github.com/sq6emm/ic705-ic9700-ic905-bring-your-own-firmware tools
python3 tools/icom_rza1_decode.py 9700E150.dat out
cp out/main.bin .
```

`out/main.elf` opens directly in [Ghidra](https://ghidra-sre.org/) (ARM v7, little endian).
The automatic analysis takes a while and finds most functions.

### Who uses this table?

Compilers store addresses as plain 32-bit numbers next to the code.
So a search for the number finds the users of a table, without any disassembler.

`xref.py`:

```python
import struct, sys
BASE = 0x20005000
img = open("main.bin", "rb").read()
want = struct.pack("<I", int(sys.argv[1], 16))
at = img.find(want)
while at >= 0:
    print(hex(BASE + at))
    at = img.find(want, at + 1)
```

`0x2030BB98` is the table of scope spans:

```
$ python3 xref.py 0x2030bb98
0x200d2774
0x200d45ac
```

Two hits, two places to read. That is the basic move: **text or number → table → code that uses it → meaning.**

### Run the radio's own S-meter

You don't have to understand a function to use it.
`0x20108794` turns a raw level into steps of the meter.
This program loads the firmware into an emulated ARM processor and simply calls it.

`smeter.py`:

```python
import struct
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import *

BASE, STACK, STOP = 0x20005000, 0x30008000, 0x30009000
mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
mu.mem_map(0x20000000, 0x1000000)                  # program and variables
mu.mem_map(0x30000000, 0x10000)                    # our own stack
mu.mem_write(BASE, open("main.bin", "rb").read())

def call(addr, *args):
    for reg, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
        mu.reg_write(reg, v)
    mu.reg_write(UC_ARM_REG_SP, STACK)
    mu.reg_write(UC_ARM_REG_LR, STOP)              # returning here ends the run
    mu.emu_start(addr, STOP)
    return mu.reg_read(UC_ARM_REG_R0)

# interpolate(raw level, table of inputs, table of outputs, number of entries)
OUT = 0x2030A68A
print("inputs ", struct.unpack("<9H", mu.mem_read(OUT - 18, 18)))
print("outputs", struct.unpack("<9H", mu.mem_read(OUT, 18)))
for raw in range(0, 16384, 1024):
    print("%5d -> %3d" % (raw, call(0x20108794, raw, OUT - 18, OUT, 9) & 255))
```

```
inputs  (0, 728, 2366, 4186, 6189, 8191, 10922, 13652, 16383)
outputs (0, 6, 22, 38, 54, 70, 92, 113, 134)
    0 ->   0
 1024 ->   8
 2048 ->  18
 ...
```

Nine support points and straight lines in between: that is the large S-meter of the IC-9700.
The emulator in the next section is the same idea, only larger.

## The radio on the desk: an emulator that draws screens

The next step was to let the firmware draw its complete screen in the emulator.
The trick is where to cut.
Emulating the graphics hardware would be a project of its own.
But all drawing goes through 17 small routines such as *picture at x, y*, *text*, *rectangle* and *copy*.
These are caught and replaced by a few lines of Python.
Everything above them, meaning every decision about position, colour, size and state, is still the real firmware.

### The skeleton, ready to run

[emulator.py](emulator.py) is a small version of it, about 240 lines.
It works with Icom's unchanged file and needs no patch:

```sh
git clone https://github.com/sq6emm/ic705-ic9700-ic905-bring-your-own-firmware tools
pip install unicorn numpy pillow
python3 emulator.py 9700E150.dat
```

After a few seconds there are two pictures: `main.png`, two receivers with frequency and S-meter, and `menu.png`, the MENU screen.
The program also lists every single drawing call.
The pictures are not shown here, because they contain Icom's icons.

The core is two methods:
`call` runs a routine of the firmware, `catch` does the opposite - when the firmware reaches a replaced routine, Python takes over and then returns to the caller.

```python
def call(self, address, *args):
    for reg, value in zip(ARGS, args):
        self.u.reg_write(reg, value)
    self.u.reg_write(UC_ARM_REG_SP, STACK)
    self.u.reg_write(UC_ARM_REG_LR, STOP)
    self.u.emu_start(address, STOP)
    return self.u.reg_read(UC_ARM_REG_R0)

def catch(self, u, address, size, f):
    stack = struct.unpack("<4I", u.mem_read(u.reg_read(UC_ARM_REG_SP), 16))
    result = f(*(u.reg_read(r) for r in ARGS), *stack)
    back = u.reg_read(UC_ARM_REG_LR)
    u.reg_write(UC_ARM_REG_R0, result or 0)
    if back & 1:                                    # the caller is Thumb code
        u.reg_write(UC_ARM_REG_CPSR, u.reg_read(UC_ARM_REG_CPSR) | 0x20)
    u.reg_write(UC_ARM_REG_PC, back & ~1)
```

The rest is a list of what is replaced:

| Address | Routine | Replaced by |
|---|---|---|
| `0x20109270`, `0x20109294` | get and free memory | a counter that only goes up |
| `0x20123020`, `0x20125CD8`, `0x20125ECC` | picture: normal, scaled, repeated | Pillow |
| `0x20123A60` | digits of the frequency | bitmaps from the program |
| `0x2017DB48`, `0x2017E070` | pen and text | Pillow with the radio's own font |
| `0x2012514C`, `0x20125614`, `0x2012280C` | clear, copy, rectangle | Pillow |
| `0x20125B58`, `0x20125A60` | block of pixels from and to the memory | numpy |

A screen is only a block of memory at `0x204F54F0`.
Byte 0 is the kind of screen (1 = normal, 2 = MENU).
From 0x50 on, each receiver has 0xA4 bytes with mode, digits, channel name and meter level.
Write something there, call `0x2011A590`, and the firmware draws it.

**Things to try:**

- Change the frequency, the name or the S-meter level in `main()`.
- Change byte 0: 3 is the FUNCTION screen, 8 a list. Others stay empty or stop with an error, because they need more values in the memory block.
- Take a picture number from the list, and change its pixels in the graphics pack before the call. That is how a new icon starts.
- Print the return address in `catch`. Then you know which code draws a certain text.

### What it was good for

- A new layout is visible in seconds, without an SD card and without flashing.
- The unchanged firmware draws the same screen, so a comparison shows **unwanted** differences too.
- All drawing calls can be logged. That answers questions like "which code draws this label, and with which font size?" faster than reading code.
- The CAT interface runs the same way. A test sends commands into the emulated main loop and compares the answer and 4 MB of memory with a reference.

What the emulator cannot tell is anything about the FPGA and the DSPs, timing, and how it looks to the eye.
For that you need the radio, and the next two cases show why.

## Case 1: a wider scope

Icom's scope ends at ±500 kHz. Is this a limit of the hardware or only of the menu?

Following the span value from the menu down leads to a register of the FPGA at `0x04000800 + receiver * 0x400`.
Offset 4 holds the centre in Hz, offset 8 the width in units of 100 Hz.
So the number is not a choice between eight steps.
It is a free value.

- ±1, ±2 and ±3 MHz work on the radio.
- ±5 MHz does not. The register value would be 100000, which is more than 16 bits.
- The FPGA always returns 475 points. At ±3 MHz one point stands for about 12.6 kHz, so a wide span is good for finding signals and not for looking at them.

The hard part was in **one new step needs changes in many places**, because every list with one entry per span has its own copy:

| What | Where |
|---|---|
| span, line spacing, digits | `0x2030BB98`, 12 bytes per step |
| span for CI-V | `0x202E8E20` |
| popup text | `0x203081F9`, 6 bytes per step |
| scale and labels | four tables from `0x2031E1E8` |
| last step of the SPAN key | a constant in the code at `0x200D4784` |
| number of steps for CI-V | a constant in the code |

The popup text was one of them that was missed at first.
The firmware read behind the end of the table and copied 83 bytes into a field of 5, over whatever comes next in memory.

> **Rule:** if you extend a table, look for all other tables with the same index first.

## Case 2: thinner lines in the waterfall

The IC-7610 has a scope setting called RBW, the IC-9700 has not.
The control word of the scope (offset 0 of the same registers, built at `0x2010367C`) has bits for VBW and speed that follow the menu.
Two bits next to them never change since Icom always writes a 1 there.
A field that is always the same and sits next to VBW is worth a test.

On the radio, 0 gave thin lines and 2 gave wide ones.
The FPGA of the IC-9700 can do RBW, only the menu line is missing.

Two surprises that no disassembler shows:

- The order is the other way round compared with the remote control of the IC-7610. Never trust a sister model blindly.
- Value 2 with a span of ±2 MHz draws only the right part of the waterfall. ±1 and ±3 MHz are fine. The patch sends Mid in this one case.

A setting also has to survive switching off.
The block of saved settings has no free byte.
RBW therefore lives in two unused bits of the VBW byte.

## Case 3: the meter

The raw level goes from 0 to 16383, and each meter type has its own pair of tables, as in the S-meter example above.
Reading the SWR table explained a detail that the input is the **reflection factor**, not the SWR.
Half of the full range is SWR 3, because (3 - 1) / (3 + 1) = 0.5.
With this, a new scale with more segments can be calculated instead of guessed.

Icom draws the small meter with 31 segments.
The new one uses the full width with 47 segments and a scale for each transmit meter.
The new pictures lie exactly over the old ones in the graphics pack, so nothing else had to move.

## Case 4: command 29

On the IC-7610, `29 00` and `29 01` in front of a CAT command select MAIN or SUB.
The IC-9700 does not know this command.
Its firmware is built around "the selected receiver", thus most CAT routines read one flag and one working copy of frequency and mode.

Rewriting all these routines would be a large and risky job.
The solution is a wrapper around the one place that calls the command handler (`0x2000FDAC`):

1. Remove `29 rr` from the received command.
2. Set the flag to receiver `rr` and load its working copy.
3. Let Icom's own code run the normal command.
4. Put the flag and the working copy back.
5. If it was a read command, put `29 rr` in front of the answer.

The important detail is the moment of step 4.
After a successful change the firmware updates the screen, and it does this for the selected receiver.
The flag must be back **before** that, otherwise the display shows the wrong receiver.
So a second hook sits right between "change done" and "draw".

The wrapper is 1220 bytes of compiled C.
A list decides which commands are allowed, and transmit, scan and memory writing are not.
The emulator test compares "`29 rr X`" with "receiver `rr` really selected, then X", and normal commands with the version before.
On the radio it answered more than 200 commands per second.
The commands are described in [CAT29.md](CAT29.md).

## Where to put new code

Finding the feature is half of the work.
The other half is finding room.
SQ6EMM's program uses nearly all of the free space behind Icom's, so new code has to live in gaps:

- **Data that is never used.** The built-in bitmap characters include an empty one that the radio never draws: 1440 bytes. Command 29 lives there.
- **Tables that moved.** A longer table goes to a new place, and the old place is free.
- **The flash behind the graphics pack.** The four themes are stored there. At start and at a theme change, a small loader copies only the parts that differ: colours, positions and pictures.

A place that is full of zeros is **not** automatically free.
It can be a table of zeros, or a buffer.
Look for its users, and watch it in the emulator while the radio does everything it can.

## A patch without Icom's code

The patcher must not contain anything from Icom.
The recipe in the web page therefore holds only four kinds of things: 1. own code, 2. own drawings, 3. colour tables, and 4. instructions such as "copy 200 bytes from your file".
Icom's icons are not included in new colours.
The recipe has a table from old to new colours, and your browser applies it to the icons in your file.

## Mistakes worth knowing

- **Too low a level.** The routine for remote control and the one behind a key often do "the same". The remote one also opened and closed windows, so the scope disappeared. Prefer the routine that the menu uses.
- **Emulator memory that is only partly restored** between two tests gives false results. Take a full snapshot, or start fresh.
- **Switching in all directions.** Going from theme A to B worked. The way back used font pointers in the wrong order and would have crashed the radio. Test every change from every state.
- **"All tests ok"** can mean that a test only ran to its end. Read the output.
- **A second display type** (DR, satellite, single receiver) often has its own table. A label that looks right in one view can hide behind a box in another.

**More to read**

- [icom-custom-firmware](https://github.com/sq6emm/icom-custom-firmware) and [firmware tools](https://github.com/sq6emm/ic705-ic9700-ic905-bring-your-own-firmware) by SQ6EMM
- [icom-docs](https://github.com/OpenHamShack/icom-docs) by OpenHamShack: hardware, FPGA link and signal path of several Icom radios
- [Unicorn](https://www.unicorn-engine.org/) (emulator), [Capstone](https://www.capstone-engine.org/) (disassembler), [Ghidra](https://ghidra-sre.org/)

*You do this at your own risk. A changed firmware can void the warranty, and a failed update can require a repair with a flash programmer. Icom is a trademark of Icom Incorporated; this project has no connection with the company.*

73, Manfred DF4MC