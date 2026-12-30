"""bannerspec.py - English logo on the HOME Menu banner (used by banner.py)"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = 'C:/Windows/Fonts/ariblk.ttf'


def word(text, w, h, slant=.32, stroke=2, face=FONT):
    """black slanted letters with a white rim, letters exactly h high and w wide (without the rim)"""
    k = 4
    f = ImageFont.truetype(face, h * k * 2)
    b = f.getbbox(text)
    m = Image.new('L', (b[2] - b[0], b[3] - b[1]), 0)
    ImageDraw.Draw(m).text((-b[0], -b[1]), text, font=f, fill=255)
    m = m.crop(m.getbbox()).resize((int((w - h * slant) * k), h * k), Image.LANCZOS)
    p = (stroke + 1) * k
    c = Image.new('L', (w * k + 2 * p, h * k + 2 * p), 0)
    c.paste(m, (p, p))
    c = c.transform(c.size, Image.AFFINE, (1, slant, -slant * (h * k + p), 0, 1, 0), Image.BICUBIC)
    rim = c.filter(ImageFilter.MaxFilter(2 * stroke * k + 1))
    s = (w + 2 * stroke + 2, h + 2 * stroke + 2)
    a, r = np.asarray(c.resize(s, Image.BOX)) / 255., np.asarray(rim.resize(s, Image.BOX))
    v = ((1 - a) * 255).round().astype('uint8')
    return Image.fromarray(np.dstack([v, v, v, r]), 'RGBA'), stroke + 1


def fill(a, mask, n=120):
    """grow the surrounding picture into the masked pixels"""
    a = a.astype(float)
    a[..., :3] *= a[..., 3:] / 255
    a[mask] = 0
    known = ~mask
    for _ in range(n):
        todo = ~known
        if not todo.any():
            break
        s, c = np.zeros_like(a), np.zeros(mask.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            q = np.roll(known, (dy, dx), (0, 1))
            s += np.roll(a, (dy, dx), (0, 1)) * q[..., None]
            c += q
        new = todo & (c > 0)
        a[new] = s[new] / c[new][:, None]
        known = known | new
    al = a[..., 3:]
    a[..., :3] = np.where(al > 0, a[..., :3] * 255 / np.maximum(al, 1), 0)
    hard = mask & (a[..., 3] < 128)
    a[hard] = 0
    a[mask & (a[..., 3] >= 128), 3] = 255
    return np.clip(a, 0, 255).astype('uint8')


def draw(ver, im):
    a = np.array(im)
    H, W = a.shape[:2]
    reg = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(reg)
    d.polygon([(164, 95), (180, 84), (206, 84), (330, 84), (360, 84), (356, 128), (352, 176), (160, 176), (156, 142)], fill=1)     # katakana logo
    d.rectangle((240, 178, 306, 202) if ver == 'kabuto' else (222, 178, 306, 202), fill=1)        # version name
    d.polygon([(206, 76), (262, 76), (262, 92), (246, 104), (208, 104)], fill=0)                  # the emblem stays
    d.rectangle((240, 80, 336, 96), fill=0)                                                       # so does MEDAROT
    keep = Image.new('L', (W, H), 0)
    k = ImageDraw.Draw(keep)
    k.polygon([(206, 76), (262, 76), (262, 92), (246, 104), (208, 104)], fill=1)
    k.rectangle((240, 80, 336, 96), fill=1)
    keep = np.asarray(keep) > 0
    src = a.copy()
    c = a[..., :3].astype(int)
    grey = c.max(2) - c.min(2) < 26
    ink = grey & ((c.max(2) < 70) | (c.min(2) > 200)) & (a[..., 3] > 0)
    ink = np.asarray(Image.fromarray(ink).convert('L').filter(ImageFilter.MaxFilter(5))) > 0
    a = fill(a, ink & ((np.asarray(reg) > 0) | keep))        # the kept parts must not bleed into the ground
    a[keep] = src[keep]
    out = Image.fromarray(a, 'RGBA')
    name = 'Kabuto' if ver == 'kabuto' else 'Kuwagata'
    for t, x, y, w, h, st in (('GIRLS', 172, 103, 176, 29, 2), ('MISSION', 162, 140, 194, 32, 2),
                              (name, 304 - 13 * len(name) + (10 if ver != 'kabuto' else 6), 183, 13 * len(name) - 10, 15, 2)):
        p, o = word(t, w, h, .32 if h > 20 else .2, st)
        out.alpha_composite(p, (x - o, y - o))
    return out
