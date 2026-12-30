#!/usr/bin/env python3
"""jtex.py - the game's textures (.jtex, after LZ11).

  python tools/jtex.py png FILE OUT.png           one texture
  python tools/jtex.py baseline DIR               decode and encode every texture unchanged
  python tools/jtex.py sheet DIR OUT.png REGEX    contact sheet of matching textures

Header, u32: data offset (0x80), format, picture width, height, texture width, height; the rest is zero.
Pixels: 8x8 Morton-order tiles from the top left; the picture sits at the bottom left of the texture. Formats: 2 RGBA8, 3 RGB8, 4 RGBA4, 5 RGB5A1, 6 RGB565.
TeamTag.jtex is a raw picture dump of another kind and is skipped.
"""
import glob, os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw

BPP = {2: 4, 3: 3, 4: 2, 5: 2, 6: 2}
_ord = {}


def order(w, h):
    """position in the file of each pixel, as an h x w array"""
    if (w, h) not in _ord:
        y, x = np.mgrid[0:h, 0:w]
        m = sum((x >> i & 1) << 2 * i | (y >> i & 1) << 2 * i + 1 for i in range(3))
        if w < 8 or h < 8:
            _ord[w, h] = None
        else:
            _ord[w, h] = ((y // 8) * (w // 8) + x // 8) * 64 + m
    return _ord[w, h]


def info(b):
    h = struct.unpack_from('<6I', b)
    if h[0] != 0x80 or h[1] not in BPP or len(b) < 0x80 + h[4] * h[5] * BPP[h[1]] or order(h[4], h[5]) is None:
        raise ValueError('unsupported texture')
    return h[1:]


def decode(b, full=False):
    """RGBA picture; full=True keeps the padding of the texture"""
    f, w, h, tw, th = info(b)
    n = BPP[f]
    raw = np.frombuffer(b, np.uint8, tw * th * n, 0x80).reshape(-1, n)[order(tw, th)]
    if n > 2:
        a = raw[..., ::-1]
        out = a if f == 2 else np.dstack([a, np.full((th, tw), 255, np.uint8)])
    else:
        v = raw[..., 0].astype(int) | raw[..., 1].astype(int) << 8
        if f == 4:
            c = [(v >> s & 15) * 17 for s in (12, 8, 4, 0)]
        elif f == 5:
            c = [(v >> s & 31) * 255 // 31 for s in (11, 6, 1)] + [(v & 1) * 255]
        else:
            c = [(v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31, v * 0 + 255]
        out = np.dstack(c)
    im = Image.fromarray(out.astype(np.uint8), 'RGBA')
    return im if full else im.crop((0, th - h, w, th))


def encode(b, im):
    """same texture with new pixels; pixels that look the same after decoding keep their old value"""
    f, w, h, tw, th = info(b)
    old = np.asarray(decode(b, True)).astype(int)
    new = old.copy()
    a = np.asarray(im.convert('RGBA')).astype(int)
    y = 0 if a.shape[0] == th else th - h                # the picture sits at the bottom of the texture
    new[y:y + a.shape[0], :a.shape[1]] = a
    n = BPP[f]
    if n > 2:
        px = new[..., [3, 2, 1, 0]] if f == 2 else new[..., [2, 1, 0]]
    else:
        q = lambda c, m: (new[..., c] * m + 127) // 255
        if f == 4:
            v = q(0, 15) << 12 | q(1, 15) << 8 | q(2, 15) << 4 | q(3, 15)
        elif f == 5:
            v = q(0, 31) << 11 | q(1, 31) << 6 | q(2, 31) << 1 | (new[..., 3] > 127)
        else:
            v = q(0, 31) << 11 | q(1, 63) << 5 | q(2, 31)
        px = np.dstack([v & 255, v >> 8])
    raw = np.frombuffer(b, np.uint8, tw * th * n, 0x80).reshape(-1, n).copy()
    o = order(tw, th)
    ch = (new != old).any(2)
    raw[o[ch]] = px[ch]
    return b[:0x80] + raw.astype(np.uint8).tobytes() + b[0x80 + tw * th * n:]


def sheet(paths, out, width=1800, scale=1.0, maxh=260):
    x = y = row = 0
    place = []
    for p in paths:
        try:
            im = decode(open(p, 'rb').read())
        except (ValueError, struct.error):
            continue
        s = min(scale, maxh / im.height, 512 / im.width)
        if s < 1:
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        w = max(im.width, 90)
        if x + w > width:
            x, y, row = 0, y + row + 16, 0
        place.append((x, y, im, os.path.basename(p)[:-5]))
        x += w + 4
        row = max(row, im.height)
    s = Image.new('RGB', (width, y + row + 16), (70, 90, 110))
    d = ImageDraw.Draw(s)
    for x, y, im, n in place:
        s.paste(im, (x, y + 12), im)
        d.text((x, y), n, fill=(255, 255, 0))
    s.save(out)
    print(out, s.size, len(place))


def main():
    a = sys.argv[1:]
    if a[:1] == ['png'] and len(a) == 3:
        decode(open(a[1], 'rb').read()).save(a[2])
    elif a[:1] == ['sheet'] and len(a) == 4:
        sheet([p for p in sorted(glob.glob(os.path.join(a[1], '*.jtex'))) if re.search(a[3], os.path.basename(p))], a[2])
    elif a[:1] == ['baseline'] and len(a) == 2:
        good = bad = skip = 0
        for p in glob.glob(os.path.join(a[1], '*.jtex')):
            b = open(p, 'rb').read()
            try:
                im = decode(b)
            except (ValueError, struct.error):
                skip += 1
                continue
            # force every pixel through the encoder: compare against a blank copy of the texture
            z = b[:0x80] + bytes(len(b) - 0x80)
            f, w, h, tw, th = info(b)
            ok = np.array_equal(np.asarray(decode(encode(z, decode(b, True)), True)), np.asarray(decode(b, True))) and encode(b, im) == b
            good, bad = good + ok, bad + (not ok)
        print(good, 'identical,', bad, 'differ,', skip, 'skipped')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
