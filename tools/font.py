#!/usr/bin/env python3
"""font.py - proportional Latin letters for the game's three text fonts.

  python tools/font.py build OUT_ROMFS     write MedarotACT_Font/FontB/FontS .bin and .jtex (LZ11)
  python tools/font.py width TEXT [FONT]   width of a line in pixels, as the game draws it

The game draws `width` columns of a cell from its left offset and moves on by width + letter spacing. The spacing is 0
nearly everywhere; exe.py sets it to 0 in the dialogue as well. So width = the whole advance, with the gap to the next letter. Full-width letters and digits get the same
narrow shapes, because the game makes them itself for numbers and player names. FontS has no ASCII at all:
its hiragana and katakana places are given to ASCII (all names drawn with it are translated).
"""
import os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jtex, lz11

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEC = os.path.join(ROOT, 'work/source/dec')
#            face, size, baseline row in the cell, glyphs per row
FONTS = {'MedarotACT_Font': (12, 12, 11, 16), 'MedarotACT_FontB': (12, 12, 11, 16),
         'MedarotACT_FontS': (10, 10, 10, 25)}
# Fusion Pixel, proportional, Latin (SIL Open Font License, licences beside it). A pixel font: draw it at its own size only.
FACE = os.path.join(ROOT, 'tools/fonts/fusion-pixel-%dpx-proportional-latin.ttf.woff2')
ASCII = [chr(c) for c in range(0x20, 0x7f)]
EXTRA = ['\u2019', '\u201c', '\u201d', '\u2026', '\u00d7', '\u2020']      # drawn too when the font has a place for them
NARROW = '`'                                             # no text uses this sign: its place holds a space 2 px narrower
CODES = re.compile('\u9e1a[a-zA-Z]\\d*(?:[a-zA-Z])?\u9d61')


class Font:
    def __init__(self, name, folder=DEC):
        self.name = name
        b = self.bin = open(os.path.join(folder, name + '.bin'), 'rb').read()
        self.n, self.w, self.h, size = struct.unpack_from('<4I', b)
        self.chars = list(struct.unpack_from('<%dH' % self.n, b, 16))
        self.metric = bytearray(b[16 + size:])
        self.size = size
        self.tex = open(os.path.join(folder, name + '.jtex'), 'rb').read()

    def table(self):
        t = {}
        for i, c in enumerate(self.chars):
            if c or not i:
                t.setdefault(c, self.metric[2 * i + 1])
        return t

    def save(self, out):
        b = self.bin[:16] + struct.pack('<%dH' % self.n, *self.chars) + self.bin[16 + 2 * self.n:16 + self.size] + bytes(self.metric)
        assert len(b) == len(self.bin)
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, self.name + '.bin'), 'wb').write(lz11.compress(b))
        open(os.path.join(out, self.name + '.jtex'), 'wb').write(lz11.compress(self.tex))


def glyph(face, ch, w, h, base):
    """(alpha cell, width): ink and side bearings as the font has them"""
    adv = int(round(face.getlength(ch)))
    if ch == ' ':
        return np.zeros((h, w), int), adv
    if ch == NARROW:
        return np.zeros((h, w), int), int(round(face.getlength(' '))) - 2
    big = Image.new('L', (40, 40))
    ImageDraw.Draw(big).text((10, 20), ch, font=face, fill=255, anchor='ls')
    a = np.asarray(big).astype(int)
    a[a < 24] = 0
    xs = np.nonzero(a.any(0))[0]
    x0, x1 = xs[0], xs[-1] + 1
    if ch == '\u2020':                                     # full width in the font: here 5 px, so that her name fits its plate
        trim = (x1 - x0 - 5) // 2                         # (exe.py counts it like 'v')
        x0, x1, adv = x0 + trim, x1 - trim, 6
    ink, lsb = x1 - x0, x0 - 10 if ch != '\u2020' else 0
    width = min(w, max(ink, adv))
    left = max(0, min(lsb, width - ink))
    c = np.zeros((h, w), int)
    cut = a[20 - base:20 - base + h, x0:x0 + min(ink, w)]
    c[:, left:left + cut.shape[1]] = cut
    if a[20 - base + h:].any() or a[:20 - base].any():
        print('glyph clipped:', ascii(ch))
    return c, width


def make(name):
    f = Font(name)
    face_name, size, base, per_row = FONTS[name]
    face = ImageFont.truetype(FACE % face_name, size)
    where = {}
    for i, c in enumerate(f.chars):
        where.setdefault(c, i)
    if name.endswith('S'):
        # the places of hiragana and katakana, in order, for ASCII
        free = [i for i, c in enumerate(f.chars) if 0x3041 <= c <= 0x30f6]
        for ch in ASCII:
            if ord(ch) not in where:
                i = free.pop(0)
                f.chars[i] = ord(ch)
                where[ord(ch)] = i
    im = np.asarray(jtex.decode(f.tex)).copy()
    ink = im[im[..., 3] == im[..., 3].max()]
    colour = np.median(ink[ink[:, :3].sum(1) == ink[:, :3].sum(1).max()], 0)[:3].astype(int)
    todo = {ch: ch for ch in ASCII + EXTRA}
    todo.update({chr(ord(c) + 0xfee0): c for c in ASCII[1:] if c.isalnum() or c == '%'})
    for ch, look in todo.items():
        i = where.get(ord(ch))
        if i is None:
            continue
        a, w = glyph(face, look, f.w, f.h, base)
        y, x = i // per_row * f.h, i % per_row * f.w
        cell = im[y:y + f.h, x:x + f.w]
        cell[..., :3] = np.where(a[..., None] > 0, colour, cell[0, 0, :3] if cell[0, 0, 3] == 0 else 0)
        cell[..., 3] = a
        f.metric[2 * i], f.metric[2 * i + 1] = 0, w
    f.tex = jtex.encode(f.tex, Image.fromarray(im, 'RGBA'))
    return f


_cache = {}


def width(text, name='MedarotACT_Font', spacing=0):
    """widest line of a text, control codes removed"""
    if name not in _cache:
        _cache[name] = make(name).table()
    t = _cache[name]
    miss = t.get(ord('?'), 6)
    return max(sum(t.get(ord(c), miss) + spacing for c in l) for l in CODES.sub('', text).split('\n'))


def missing(text, name='MedarotACT_Font'):
    width('', name)
    return sorted({c for c in CODES.sub('', text) if c != '\n' and ord(c) not in _cache[name]})


def main():
    a = sys.argv[1:]
    if a[:1] == ['build'] and len(a) == 2:
        for n in FONTS:
            make(n).save(a[1])
        print('fonts written')
    elif a[:1] == ['width'] and len(a) in (2, 3):
        print(width(a[1].replace('\\n', '\n'), *a[2:]))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
