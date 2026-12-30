#!/usr/bin/env python3
"""bctex.py - textures of the 3D models and effects (.bctex = CGFX with one TXOB, after LZ11).

  python tools/bctex.py list [REGEX]             size, format, mipmaps
  python tools/bctex.py sheet OUT.png [REGEX]    contact sheets OUT0.png, OUT1.png ...

Decodes every PICA format; encode() writes ETC1A4 and RGBA4 (all pictures with text). The picture is stored upright,
8x8 tiles in Morton order, no padding.
"""
import glob, os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DEC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work/source/dec')
BITS = [32, 24, 16, 16, 16, 16, 16, 8, 8, 8, 4, 4, 4, 8]
NAME = 'RGBA8 RGB8 RGB5A1 RGB565 RGBA4 LA8 HILO8 L8 A8 LA4 L4 A4 ETC1 ETC1A4'.split()
MOD = np.array([[2, 8], [5, 17], [9, 29], [13, 42], [18, 60], [24, 80], [33, 106], [47, 183]])
MOD = np.concatenate([MOD, -MOD], 1)                     # index = msb * 2 + lsb


def info(b):
    p = b.find(b'TXOB')
    if b[:4] != b'CGFX' or p < 0:
        raise ValueError('not a texture')
    t = p - 4
    h, w = struct.unpack_from('<2I', b, t + 0x18)
    mips, = struct.unpack_from('<I', b, t + 0x28)
    f, = struct.unpack_from('<I', b, t + 0x34)
    size, off = struct.unpack_from('<2I', b, t + 0x44)
    off += t + 0x48
    if f > 13 or not w or w % 8 or h % 8 or off + w * h * BITS[f] // 8 > len(b):
        raise ValueError('unsupported texture %d %dx%d' % (f, w, h))
    return f, w, h, mips, off, size


def order(w, h):
    y, x = np.mgrid[0:h, 0:w]
    return ((y // 8) * (w // 8) + x // 8) * 64 + sum((x >> i & 1) << 2 * i | (y >> i & 1) << 2 * i + 1 for i in range(3))


def blockpos(w, h):
    """top left corner of every 4x4 block in file order"""
    ty, tx, k = np.mgrid[0:h // 8, 0:w // 8, 0:4]
    return (ty * 8 + (k >> 1) * 4).ravel(), (tx * 8 + (k & 1) * 4).ravel()


def etc(raw, w, h, alpha):
    q = np.frombuffer(raw, '<u8')
    a = np.full((len(q) // (2 if alpha else 1), 16), 255)
    sh = np.arange(16, dtype=np.uint64)
    if alpha:
        a = ((q[0::2, None] >> (sh * np.uint64(4))) & np.uint64(15)).astype(int) * 17
        q = q[1::2]
    c, lo = (q >> np.uint64(32)).astype(np.int64), (q & np.uint64(0xffffffff)).astype(np.int64)
    flip, diff, t = c & 1, c >> 1 & 1, np.stack([c >> 5 & 7, c >> 2 & 7], 1)
    B = np.stack([c >> 24 & 255, c >> 16 & 255, c >> 8 & 255], 1)
    d = B & 7
    d = np.where(d > 3, d - 8, d)
    five = B >> 3
    e = lambda v: (v << 3 | v >> 2) & 255
    base = np.stack([np.where(diff[:, None], e(five), (B >> 4) * 17), np.where(diff[:, None], e((five + d) & 31), (B & 15) * 17)], 1)
    i = np.arange(16)
    idx = (lo[:, None] >> i & 1) | (lo[:, None] >> (i + 16) & 1) << 1
    x, y = i // 4, i % 4
    half = np.where(flip[:, None], y >= 2, x >= 2).astype(int)
    n = np.arange(len(q))[:, None]
    rgb = np.clip(base[n, half] + MOD[t[n, half], idx][..., None], 0, 255)
    out = np.zeros((h, w, 4), np.uint8)
    by, bx = blockpos(w, h)
    out[by[:, None] + y, bx[:, None] + x] = np.dstack([rgb, a[..., None]])
    return out


def decode(b):
    f, w, h, _, off, _ = info(b)
    raw = b[off:off + w * h * BITS[f] // 8]
    if f >= 12:
        return Image.fromarray(etc(raw, w, h, f == 13), 'RGBA')
    if BITS[f] == 4:
        v = np.frombuffer(raw, np.uint8)
        v = np.stack([v & 15, v >> 4], 1).ravel()[order(w, h)].astype(int) * 17
    else:
        r = np.frombuffer(raw, np.uint8).reshape(-1, BITS[f] // 8)[order(w, h)].astype(int)
        v = sum(r[..., i] << 8 * i for i in range(r.shape[2]))
    full = v * 0 + 255
    c = {0: lambda: [v >> 24 & 255, v >> 16 & 255, v >> 8 & 255, v & 255], 1: lambda: [v >> 16, v >> 8 & 255, v & 255, full],
         2: lambda: [(v >> s & 31) * 255 // 31 for s in (11, 6, 1)] + [(v & 1) * 255],
         3: lambda: [(v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31, full],
         4: lambda: [(v >> s & 15) * 17 for s in (12, 8, 4, 0)], 5: lambda: [v >> 8] * 3 + [v & 255], 6: lambda: [v >> 8, v & 255, full, full],
         7: lambda: [v] * 3 + [full], 8: lambda: [full] * 3 + [v], 9: lambda: [(v >> 4) * 17] * 3 + [(v & 15) * 17],
         10: lambda: [v] * 3 + [full], 11: lambda: [full] * 3 + [v]}[f]()
    return Image.fromarray(np.dstack(c).astype(np.uint8), 'RGBA')


def encode(b, im):
    """same texture with a new picture (ETC1A4 without mipmaps). Unchanged blocks keep their bytes."""
    import etc1
    f, w, h, mips, off, _ = info(b)
    if f not in (4, 13) or mips != 1:
        raise ValueError('encode: ETC1A4 and RGBA4 without mipmaps only')
    old, new = np.asarray(decode(b)).astype(int), np.asarray(im.convert('RGBA')).astype(int)
    if new.shape != old.shape:
        raise ValueError('picture must be %dx%d' % (w, h))
    out = bytearray(b)
    if f == 4:
        q = (new * 15 + 127) // 255
        v = np.zeros(w * h, '<u2'); v[order(w, h).ravel()] = (q[..., 0] << 12 | q[..., 1] << 8 | q[..., 2] << 4 | q[..., 3]).ravel()
        out[off:off + 2 * w * h] = v.tobytes()
        return bytes(out)
    for i, (y, x) in enumerate(zip(*blockpos(w, h))):
        o, n = old[y:y + 4, x:x + 4], new[y:y + 4, x:x + 4]
        if (o == n).all() or not (o[..., 3].any() or n[..., 3].any()):
            continue
        a = (n[..., 3] * 15 + 127) // 255
        q = sum(int(a[r, c]) << 4 * (c * 4 + r) for r in range(4) for c in range(4))
        m, rgb = a > 0, n[..., :3].astype(float)
        if m.any():
            rgb[~m] = rgb[m].mean(0)                     # invisible pixels must not cost quality
        struct.pack_into('<QQ', out, off + 16 * i, q, etc1.block(rgb) if m.any() else 0)
    return bytes(out)


def main():
    a = sys.argv[1:]
    rx = re.compile(a[-1] if len(a) > (1 if a[:1] != ['sheet'] else 2) else '')
    fs = [p for p in sorted(glob.glob(DEC + '/*.bctex')) if rx.search(os.path.basename(p)[:-6])]
    if a[:1] == ['list']:
        for p in fs:
            try:
                f, w, h, m, off, size = info(open(p, 'rb').read()); print(os.path.basename(p), NAME[f], '%dx%d' % (w, h), 'mips', m, hex(off), size)
            except ValueError as e:
                print(os.path.basename(p), e)
    elif a[:1] == ['sheet']:
        W, H, x, y, hh, page, n = 1900, 1400, 0, 0, 0, 0, 0
        o = Image.new('RGB', (W, H), (70, 70, 110)); d = ImageDraw.Draw(o)
        for p in fs:
            try:
                im = decode(open(p, 'rb').read())
            except (ValueError, struct.error) as e:
                print(os.path.basename(p), e); continue
            im.thumbnail((256, 128)); w = max(im.width, 60)
            if x + w > W: x, y, hh = 0, y + hh + 13, 0
            if y + im.height + 13 > H:
                o.save('%s%d.png' % (a[1], page)); page += 1; x = y = hh = 0
                o = Image.new('RGB', (W, H), (70, 70, 110)); d = ImageDraw.Draw(o)
            d.text((x, y), os.path.basename(p)[:-6][:w // 6], fill='yellow'); o.paste(im, (x, y + 11), im)
            x += w + 4; hh = max(hh, im.height); n += 1
        o.save('%s%d.png' % (a[1], page)); print(n, 'pictures,', page + 1, 'pages')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
