#!/usr/bin/env python3
"""banner.py - HOME Menu banner picture (ETC1A4, 512x256, inside an LZ11 packed CGFX) and icon titles.

  python tools/banner.py png VER OUT.png       the picture as it is in the source
  python tools/banner.py build VER EXEFSDIR    writes icon.bin and banner.bin with English titles and picture
"""
import os, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etc1, lz11

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AT, W, H = 0x2200, 512, 256


def cells():
    i = 0
    for _, y, x in etc1.blocks(W, H):
        yield i, y, x
        i += 16


def load(ver):
    b = open(os.path.join(ROOT, 'work/source', ver, 'content0/exefs/banner.bin'), 'rb').read()
    o, end = struct.unpack_from('<I', b, 8)[0], struct.unpack_from('<I', b, 0x84)[0]
    return b, o, end, lz11.decompress(b[o:end])


def picture(d):
    o = np.zeros((H, W, 4), np.uint8)
    for i, y, x in cells():
        a, v = struct.unpack_from('<QQ', d, AT + i)
        o[y:y + 4, x:x + 4, :3] = etc1.unblock(v)
        for k in range(16):
            o[y + k % 4, x + k // 4, 3] = (a >> (4 * k) & 15) * 17
    return o


def store(d, new):
    old, out, n = picture(d), bytearray(d), 0
    for i, y, x in cells():
        p, q = new[y:y + 4, x:x + 4], old[y:y + 4, x:x + 4]
        if (p != q).any():
            a = sum(int(round(p[k % 4, k // 4, 3] / 17)) << (4 * k) for k in range(16))
            c = p[..., :3].astype(float)
            m = p[..., 3] > 0
            if m.any() and not m.all():
                c[~m] = c[m].mean(0)                     # hidden pixels must not spoil the colours of the block
            struct.pack_into('<QQ', out, AT + i, a, etc1.block(c) if m.any() else 0)
            n += 1
    return bytes(out), n


def icon(ver):
    b = bytearray(open(os.path.join(ROOT, 'work/source', ver, 'content0/exefs/icon.bin'), 'rb').read())
    b[8:0x208] = b[0x208:0x408]                          # the Japanese slot gets the game's own English titles
    return bytes(b)


def build(ver, out):
    import bannerspec
    b, o, end, d = load(ver)
    new, n = store(d, np.asarray(bannerspec.draw(ver, Image.fromarray(picture(d), 'RGBA'))))
    z = lz11.compress(new)
    assert lz11.decompress(z) == new
    z += bytes(-(o + len(z)) % 32)                       # the sound that follows starts on 32 bytes
    h = bytearray(b[:o])
    struct.pack_into('<I', h, 0x84, o + len(z))
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'banner.bin'), 'wb').write(bytes(h) + z + b[end:])
    open(os.path.join(out, 'icon.bin'), 'wb').write(icon(ver))
    print(ver, n, 'blocks of the banner changed')


def main():
    a = sys.argv[1:]
    if len(a) != 3:
        sys.exit(__doc__)
    if a[0] == 'png':
        Image.fromarray(picture(load(a[1])[3]), 'RGBA').save(a[2])
    else:
        build(a[1], a[2])


if __name__ == '__main__':
    main()
