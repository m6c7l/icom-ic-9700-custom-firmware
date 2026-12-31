#!/usr/bin/env python3
"""
emulator.py - skeleton of the emulator behind the IC-9700 patch: Icom's own code draws a screen on your PC.

needs
  SQ6EMM tools (https://github.com/sq6emm/ic705-ic9700-ic905-bring-your-own-firmware)
  unicorn numpy pillow

use
  python3 emulator.py 9700E150.dat  # writes main.png and menu.png and lists what was drawn

(c) 2026 DF4MC. MIT license.
"""

import io, os, struct, sys
import numpy as np

from PIL import Image, ImageDraw, ImageFont
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import *

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
try: import icom_rza1_decode as icom
except ImportError: sys.exit("SQ6EMM's tools (unpacker) are missing")

PROGRAM, GFX, FLASH = 0x20005000, 0x0C000000, 0x18010000
STACK, STOP, HEAP = 0x300E0000, 0x300F0000, 0x50000000
STATE, BEFORE = 0x204F54F0, 0x204F8088                  # what the screen shows now, and what it showed before
ARGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)


def unpack(name):
    with open(name, "rb") as f:
        raw = f.read()
    key, _ = icom.derive_key(raw)
    start, first, _ = icom.find_start(raw, key)
    body, _ = icom.autokey_decode(raw[start:start + 0x800000], start, key, first)
    pos, out = 0x10000, []                              # behind the bootloader: packed size, size, data - twice
    for _ in range(2):
        packed, size = struct.unpack_from("<II", body, pos)
        out.append(icom.lzss_decompress(body[pos + 8:pos + 8 + packed], size)[0])
        pos += 8 + packed
    return out[0], out[1], body


class Radio:

    def __init__(self, name):
        program, gfx, body = unpack(name)
        if b"AVSX3913 V5.43-E00" not in program:
            sys.exit("this is not Icom E 1.50, so the addresses do not fit")
        u = self.u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        for at, size in ((0x20000000, 0x1000000), (GFX, 0x1000000), (0x18000000, 0x2000000), (0x30000000, 0x100000), (HEAP, 0x4000000)):
            u.mem_map(at, size)
        u.mem_write(PROGRAM, program)
        u.mem_write(GFX, gfx)
        u.mem_write(FLASH, body[0x10000:])
        u.reg_write(UC_ARM_REG_C1_C0_2, 0xF << 20)  # switch the floating point unit on
        u.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
        self.heap, self.layers, self.log, self.fonts, self.layer = HEAP, {}, [], [], 0
        for at in (0x400000, 0x7F0000):  # main and small font: length, TrueType file
            n = struct.unpack_from("<I", body, at)[0]
            self.fonts.append(body[at + 4:at + 4 + n])
            u.mem_write(0x204107F4 + 8 * (len(self.fonts) - 1), struct.pack("<II", FLASH - 0x10000 + at + 4, n))
        for at, f in self.replaced().items():
            u.hook_add(UC_HOOK_CODE, self.catch, f, at, at)
        u.hook_add(UC_HOOK_CODE, self.use_layer, None, 0x2012279C, 0x2012279C)
        self.call(0x20122E74)  # let the firmware open its fonts
        self.lines = [self.read("I2H", self.call(0x2017B77C, n))[2] for n in range(15)]  # height of each layer
        self.start = bytes(u.mem_read(0x20400000, 0xC00000))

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
        if back & 1: # the caller is Thumb code
            u.reg_write(UC_ARM_REG_CPSR, u.reg_read(UC_ARM_REG_CPSR) | 0x20)
        u.reg_write(UC_ARM_REG_PC, back & ~1)

    def replaced(self):
        nothing = lambda *a: 0
        return {0x20109270: self.malloc, 0x20109294: nothing, 0x202E250C: nothing,      # malloc, free, printf
                0x20123020: self.picture, 0x201262FC: self.picture, 0x20125CD8: self.scaled, 0x20125ECC: self.tiled,
                0x2012514C: self.clear, 0x20125614: self.copy, 0x20123A60: self.digits,
                0x2017DB48: self.pen, 0x2017E070: self.text, 0x2012280C: self.rectangle,
                0x20125B58: self.from_memory, 0x20125A60: self.to_memory, 0x20125748: nothing,
                0x2025C90C: nothing, 0x2025C8C8: nothing, 0x20119090: nothing, 0x2015E144: nothing}

    def malloc(self, n, *_):
        at = self.heap
        self.heap += (n + 31) & ~15
        return at

    def read(self, form, at):
        return struct.unpack("<" + form, self.u.mem_read(at, struct.calcsize("<" + form)))

    def floats(self):
        return [struct.unpack("<f", struct.pack("<I", self.u.reg_read(r)))[0] for r in (UC_ARM_REG_S0, UC_ARM_REG_S1, UC_ARM_REG_S2, UC_ARM_REG_S3)]

    def use_layer(self, u, *_):
        self.layer = u.reg_read(UC_ARM_REG_R0)

    def put(self, n, x, y, im):  # im: PIL picture with alpha
        self.layers.setdefault(n, Image.new("RGBA", (480, 272))).alpha_composite(im.crop((max(-x, 0), max(-y, 0), im.width, im.height)), (max(x, 0), max(y, 0)))

    def load(self, k):  # picture number k of the graphics pack
        at = self.read("I", self.read("I", 0x2012649C)[0] + 4 * k)[0]
        _, offset, _, w, h = self.read("3I2H", at)
        row = (w + 3) // 4 * 4
        px = np.frombuffer(bytes(self.u.mem_read(at + offset, row * h * 4)), np.uint8).reshape(h, row, 4)[:, :w]
        return Image.fromarray(px[..., [2, 1, 0, 3]].copy(), "RGBA")

    def picture(self, n, k, at, *_):
        x, y = self.read("hh", at)
        self.log.append(("picture", k, x, y))
        self.put(n, x, y, self.load(k))

    def scaled(self, n, k, at, w, h, *_):
        x, y = self.read("hh", at)
        self.log.append(("scaled", k, x, y, w & 0xFFFF, h & 0xFFFF))
        if w & 0xFFFF and h & 0xFFFF:
            self.put(n, x, y, self.load(k).resize((w & 0xFFFF, h & 0xFFFF)))

    def tiled(self, n, k, at, count, w, h, *_):
        x, y = self.read("hh", at)
        self.log.append(("tiled", k, x, y, count))
        im = self.load(k)
        for i in range(count):
            self.put(n, x + i * w, y, im.crop((0, 0, w, im.height)).resize((w, h)))

    def clear(self, n, box, colour, *_):
        x, y, w, h = self.read("4h", box)
        self.layers.setdefault(n, Image.new("RGBA", (480, 272))).paste(tuple(colour.to_bytes(4, "big")), (x, y, x + w, y + h))

    def copy(self, a, src, b, dst, w, h, *_):
        (x, y), (X, Y) = self.read("hh", src), self.read("hh", dst)
        part = self.layers.setdefault(a, Image.new("RGBA", (480, 272))).crop((x, y, x + w, y + h))
        self.layers.setdefault(b, Image.new("RGBA", (480, 272))).paste(part, (X, Y))

    def from_memory(self, n, box, *_):  # a block of 16 bit pixels that the program has prepared itself
        x, y, w, h = self.read("4h", box)
        px = np.frombuffer(bytes(self.u.mem_read(self.read("I", 0x201264A0)[0], 960 * h)), "<u2").reshape(h, 480)[:, :w].astype(int)
        rgb = np.dstack([(px >> 11) * 255 // 31, (px >> 5 & 63) * 255 // 63, (px & 31) * 255 // 31])
        self.put(n, x, y, Image.fromarray(rgb.astype(np.uint8), "RGB").convert("RGBA"))

    def to_memory(self, n, box, *_):
        x, y, w, h = self.read("4h", box)
        px = np.asarray(self.layers.setdefault(n, Image.new("RGBA", (480, 272))).crop((x, y, x + 480, y + h))).astype(int)
        px = (px[..., 0] >> 3) << 11 | (px[..., 1] >> 2) << 5 | px[..., 2] >> 3
        self.u.mem_write(self.read("I", 0x201264A0)[0], px.astype("<u2").tobytes())

    def pen(self, context, size, colour, *_):
        self.size, self.colour = size, tuple(colour.to_bytes(4, "big"))
        return 1

    def text(self, context, chars, n, *_):
        x, y, spacing, _ = self.floats()
        s = "".join(map(chr, self.read("%dH" % n, chars)))
        small = (context - 4 - 0x204FC1CC) // 0x2214 == 3
        f = ImageFont.truetype(io.BytesIO(self.fonts[small]), self.size)
        y = self.lines[self.layer] - y
        self.log.append(("text", s, round(x), round(y), self.size))
        im = Image.new("RGBA", (480, 272), self.colour[:3] + (0,))
        draw = ImageDraw.Draw(im)
        for part in (s if spacing else [s]):
            draw.text((x, y), part, self.colour, f, anchor="ls")
            x += f.getlength(part) + spacing
        self.put(self.layer, 0, 0, im)
        return 1

    def rectangle(self, colour, *_):
        x, y, w, h = self.floats()
        self.put(self.layer, round(x), round(self.lines[self.layer] - y - h), Image.new("RGBA", (max(1, round(w)), max(1, round(h))), tuple(colour.to_bytes(4, "big"))))

    def digits(self, n, chars, length, style, colour, at, align, gap, *_):  # bitmap digits of the frequency
        x, y = self.read("hh", at)
        s, table, parts = bytes(self.u.mem_read(chars, length)), self.read("I", self.read("I", 0x201246C4)[0] + 4 * style)[0], []
        for c in s:
            _, w, h, _, px = self.read("5I", table + 20 * c)
            row = (w + 3) // 4 * 4
            parts.append(np.frombuffer(bytes(self.u.mem_read(px, row * h)), np.uint8).reshape(h, row)[:, :w])
        gap = gap - (gap >> 31 << 32)
        width = sum(p.shape[1] for p in parts) + gap * (len(parts) - 1)
        x -= (0, (width + 1) // 2 - 1, width - 1)[align]
        self.log.append(("digits", s.decode("latin1"), x, y, style))
        rgba = colour.to_bytes(4, "big")
        for p in parts:
            im = Image.new("RGBA", (p.shape[1], p.shape[0]), tuple(rgba))
            im.putalpha(Image.fromarray(p))
            self.put(n, x, y, im)
            x += p.shape[1] + gap

    def frame(self, state):
        u = self.u
        u.mem_write(0x20400000, self.start)
        self.layers, self.log = {}, []
        u.mem_write(BEFORE, b"\x01" + b"\xff" * 255)  # everything has changed, draw it all
        u.mem_write(0x20410AE2, b"\x01\x00")
        for offset, value in state.items():
            u.mem_write(STATE + offset, bytes([value]) if isinstance(value, int) else value)
        self.call(0x2011A590)
        out, y = Image.new("RGB", (480, 272)), 0
        for n in sorted(self.layers):  # the layers lie one below the other
            out.paste(self.layers[n].convert("RGB"), (0, y))
            y += self.lines[n]
        return out


def receiver(n, freq, mode, channel, name, level):  # n: 0 MAIN, 1 SUB; mode: 7 FM; level: 0 to 31 segments of the S-meter
    b = 0x50 + n * 0xA4  # each receiver has a block of 0xA4 bytes
    return {b: 1, b + 4: 1, b + 5: mode, b + 8: 1, b + 0x60: 1, b + 0x6B: 1, b + 0x6C: 1, b + 0x79: 1, b + 0x7B: channel, b + 0x88: 1,
            b + 0x6D: freq.replace(".", "").rjust(10).encode(), b + 0x38: 1, b + 0x49: b"\1" + name.encode().ljust(16),
            b + 0x10: 1, b + 0x14: level, b + 0x18: 1, b + 0x1C: level, b + 0x20: 1}


if __name__ == "__main__":

    if len(sys.argv) != 2: sys.exit("usage: python3 emulator.py 9700E150.dat")

    radio = Radio(sys.argv[1])
    both = {5: 1, **receiver(0, "145.662.500", 7, 16, "DM0NDR", 18), **receiver(1, "438.925.000", 7, 44, "DM0NDR", 9)}
    for name, state in (("main", {0: 1, **both}), ("menu", {0: 2, **both})):
        radio.frame(state).save(name + ".png")
        print(name + ".png")
        for entry in radio.log:
            print("  ", *entry)
