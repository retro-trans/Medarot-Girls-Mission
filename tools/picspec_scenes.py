"""picspec_scenes.py - title, tutorial, battle, message and staff roll pictures.

pic(name, texts, erase) gives a finished picture to picspec: each picture is drawn the first time it is asked for and
handed over as a "clean copy" of the whole texture. Texts here have several outlines, glows and shadows, and coloured
words inside a line, which pics.put does not do.

A text is (x, y, 'words', style, changes): x = left / middle / right by style['al'], y = middle of the capitals.
[r:words] draws words in the colour style['pal']['r'].
Style: font, cap (height of the capitals), fill (colour, or list = top to bottom), hfill (list = left to right),
  lines ((extra width, colour or list), ...) from the letter outwards, glow (colour, reach, strength), shadow (dx, dy, colour, alpha),
  slant, al, w (widest allowed; the text is squeezed to it), sp (letter spacing).
"""
import re
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import pics
from picspec import box

K, P = 4, 12                                             # drawn 4x larger; border in final px
TIGHT = []                                               # texts squeezed below .8: (picture, text, factor)
_font = {}


class Lazy(Image.Image):
    """picture that is made when pics.wipe asks for it"""
    def __init__(self, fn):
        super().__init__()
        self.fn, self.im_ = fn, None

    def convert(self, mode=None, **k):
        if self.im_ is None:
            self.im_ = self.fn()
        return self.im_


def pic(name, texts=(), erase=(), ground=None, after=None):
    def make():
        im = ground() if ground else pics.load(name)
        for b, how in erase:
            pics.wipe(im, b, how() if callable(how) else how)
        for t in texts:
            write(im, *t, name=name)
        return after(im) or im if after else im
    w, h = pics.jtex.info(open('%s/%s.jtex' % (pics.DEC, name), 'rb').read())[1:3]
    box(name, [(0, 0, w, h, '', dict(erase=Lazy(make), fill=(0, 0, 0), edge=None))])


def c(s):
    """'f80' as in the 4-bit textures"""
    return tuple(int(x, 16) * 17 for x in s) if isinstance(s, str) else tuple(s)


def font(name, cap):
    """font whose capitals are cap * K px high"""
    if (name, cap) not in _font:
        file, _, var = name.partition('/')
        size = int(cap * K * 1.3)
        for _ in range(6):
            try:
                f = ImageFont.truetype(pics.FACES.get(file, file), size)
                if var:
                    f.set_variation_by_name(var)
            except OSError:
                f = ImageFont.truetype('arialbd.ttf', size)
            b = f.getbbox('H')
            h = b[3] - b[1]
            if abs(h - cap * K) < 1:
                break
            size = max(4, round(size * cap * K / h))
        _font[name, cap] = f
    return _font[name, cap]


def ramp(col, n, axis, a, b):
    """n colours; a list is spread from a to b"""
    if isinstance(col, list):
        cs = np.array([c(x) for x in col], float)
        t = np.clip((np.arange(n) + .5 - a) / max(b - a, 1), 0, 1) * (len(cs) - 1)
        r = np.stack([np.interp(t, np.arange(len(cs)), cs[:, i]) for i in range(3)], 1)
    else:
        r = np.tile(np.array(c(col), float), (n, 1))
    return r[:, None, :] if axis == 0 else r[None, :, :]


def layer(mask, col):
    a = np.asarray(mask, float)
    return Image.fromarray(np.dstack([np.broadcast_to(col, a.shape + (3,)), a]).round().clip(0, 255).astype('uint8'), 'RGBA')


def halo(mask, col, reach, strength):
    g = mask.filter(ImageFilter.GaussianBlur(reach / 1.6))
    return layer(g.point(lambda v: min(255, int(v * strength))), np.array(c(col), float)[None, None])


def write(im, x, y, text, style, over=None, name=''):
    s = dict(font='round', cap=10, fill='fff', hfill=None, lines=(), glow=None, shadow=None, slant=0, al='c', w=None, sp=0, pal={}, flat=None)
    s.update(style); s.update(over or {})
    f = font(s['font'], s['cap'])
    runs = [(m.group(1), m.group(2)) if m.group(1) else ('', m.group(0)) for m in re.finditer(r'\[(\w):(.*?)\]|[^\[]+', text)]
    px, xs = 0.0, []
    for _, t in runs:
        if s['sp']:
            xs.append([px + f.getlength(t[:i]) + s['sp'] * K * i for i in range(len(t))])
            px += f.getlength(t) + s['sp'] * K * len(t)
        else:
            xs.append(px); px += f.getlength(t)
    px -= s['sp'] * K
    cap = s['cap'] * K
    lean = s['slant'] * cap
    W, H = int(px + lean) + 2 * P * K, int(cap * 1.5) + 2 * P * K
    W += -W % K; H += -H % K
    base = P * K + int(round(cap))
    q = min(1, s['w'] / ((px + lean) / K + 2 * sum(l[0] for l in s['lines']))) if s['w'] else 1
    if q < .8:
        TIGHT.append((name, text, round(q, 2)))
    size = (max(1, round(W / K * q)), H // K)

    def mask(stroke, only=None):
        m = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(m)
        for i, (k, t) in enumerate(runs):
            if only is None or i == only:
                for ch, cx in zip(t, xs[i]) if s['sp'] else [(t, xs[i])]:
                    d.text((P * K + cx, base), ch, fill=255, font=f, anchor='ls', stroke_width=round(stroke * K))
        if s['slant']:
            m = m.transform(m.size, Image.AFFINE, (1, s['slant'], -s['slant'] * base, 0, 1, 0), Image.BILINEAR)
        return m.resize(size, Image.BOX if q == 1 else Image.LANCZOS)

    top, bot = P, P + s['cap']
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    widths = np.cumsum([l[0] for l in s['lines']]) if s['lines'] else []
    outer = mask(widths[-1]) if len(widths) else mask(0)
    if s['glow']:
        col, reach, power = s['glow']
        out.alpha_composite(halo(outer, col, reach, power))
    if s['shadow']:
        dx, dy, col, al = s['shadow']
        out.alpha_composite(layer(ImageChops.offset(outer, dx, dy).filter(ImageFilter.GaussianBlur(.7)).point(lambda v: int(v * al)),
                                  np.array(c(col), float)[None, None]))
    for wd, (_, col) in reversed(list(zip(widths, s['lines']))):
        out.alpha_composite(layer(mask(wd), ramp(s['flat'] or col, size[1], 0, top - wd, bot + wd)))
    for i, (k, t) in enumerate(runs):
        col = s['flat'] or s['pal'].get(k) or s['fill']
        if s['hfill'] and not k and not s['flat']:
            col = ramp(s['hfill'], size[0], 1, P * q, size[0] - P * q)
        else:
            col = ramp(col, size[1], 0, top, bot)
        out.alpha_composite(layer(mask(0, i), col))
    tw = (px + lean) / K * q
    left = {'l': x, 'c': x - tw / 2, 'r': x - tw}[s['al']]
    im.alpha_composite(*clip(im, out, round(left - P * q), round(y - s['cap'] / 2) - P))


def clip(im, o, x, y):
    x0, y0 = max(0, -x), max(0, -y)
    o = o.crop((x0, y0, min(o.width, im.width - x), min(o.height, im.height - y)))
    return o, (max(0, x), max(0, y))


def st(base=None, **k):
    return dict(base or {}, **k)


def rows(x, items, style):
    return [(x, y, t, style) for y, t in items if t]


D = 'bahnschrift.ttf/Bold SemiCondensed'                 # square display type; slanted by the engine
CL = 'clear'

# ---- title -------------------------------------------------------------------------------------------------
_touch = st(font='ital', cap=12, lines=((1, '0af'),), glow=('0af', 4, 1.1), sp=1, w=174)
pic('TitleL_Icon', [(216, 237, 'Touch the Screen', _touch)], [((122, 222, 312, 256), CL)])
pic('TitleL_Icon_KWG', [(216, 237, 'Touch the Screen', st(_touch, lines=((1, 'fb0'),), glow=('fb0', 4, 1.1)))], [((122, 222, 312, 256), CL)])
pic('REvent_Test_Icon', [(56, 79, 'Touch the Screen', st(cap=8, lines=((.6, '3cf'),), glow=('3cf', 4, 1), w=102))], [((0, 70, 112, 92), CL)])
_ver = st(font='seguibli.ttf', cap=10)
pic('TitleU_VerKBT', [(122, 38, 'Kabuto Ver.', _ver)], [((80, 30, 166, 45), 'left')])
pic('TitleU_VerKWG', [(121, 38, 'Kuwagata Ver.', st(_ver, w=98))], [((75, 29, 172, 45), 'left')])
_say = st(font='verdana.ttf', cap=8, fill='eee')
pic('TitleU_Responsibility', rows(210, [(100, 'The names of people, schools and organizations in this game'),
    (121, 'are all fictional and were created for this game.'),
    (142, 'They have no connection to any real people, schools or organizations.')], st(_say, w=400)), [((40, 88, 390, 156), 'row')])


# the logo: letters cut from bars like the original ones, in the colours of the original
def letter(ch, w, h, t):
    k = t * .45                                          # cut corners
    a, b = (h - t) / 2, (h + t) / 2
    ring = [(k, 0), (w - k, 0), (w, k), (w, h - k), (w - k, h), (k, h), (0, h - k), (0, k)]
    hole = [(t, t), (w - t, t), (w - t, h - t), (t, h - t)]
    return {
        'I': [[(0, 0), (t, 0), (t, h), (0, h)]],
        'L': [[(0, 0), (t, 0), (t, h - t), (w, h - t), (w, h), (0, h)]],
        'O': [ring, hole],
        'G': [ring, [(t, t), (w + 1, t), (w + 1, a), (w - t, a), (w - t, a + 1), (t, a + 1)], hole,
              [(w * .5, a), (w, a), (w, h - k), (w - t, h - k), (w - t, b), (w * .5, b)]],
        'S': [[(k, 0), (w, 0), (w, t), (t, t), (t, a), (w - k, a), (w, a + k), (w, h - k), (w - k, h), (0, h), (0, h - t), (w - t, h - t),
               (w - t, b), (k, b), (0, b - k), (0, k)]],
        'R': [[(0, 0), (w - k, 0), (w, k), (w, h * .56 - k), (w - k * 1.2, h * .56), (w, h), (w - t * 1.15, h), (w * .42, h * .56), (t, h * .56), (t, h), (0, h)],
              [(t, t * .85), (w - t, t * .85), (w - t, h * .56 - t * .75), (t, h * .56 - t * .75)]],
        'M': [[(0, 0), (t, 0), (w / 2, h * .42), (w - t, 0), (w, 0), (w, h), (w - t, h), (w - t, h * .42), (w / 2, h * .84), (t, h * .42), (t, h), (0, h)]],
        'N': [[(0, 0), (t, 0), (w - t, h * .58), (w - t, 0), (w, 0), (w, h), (w - t, h), (t, h * .42), (t, h), (0, h)]],
    }[ch]


def logo(flash):
    src = pics.load('TitleU_LogoComp')
    p = np.asarray(src).astype(float)
    red = (p[..., 3] > 200) & (p[..., 1] < 150) & (p[..., 2] < 110) & (p[..., 0] > 150)
    yy, xx = np.mgrid[0:src.height, 0:src.width]
    f = lambda x, y: np.stack([np.ones_like(x), x, y, x * y, x * x, y * y], -1)
    A = f(xx / 300., yy / 200.)
    core = np.asarray(Image.fromarray((red * 255).astype('uint8')).filter(ImageFilter.MinFilter(3))) > 0
    col = np.stack([A @ np.linalg.lstsq(A[core], p[core][:, i], rcond=None)[0] for i in range(3)], -1).clip(0, (255, 112, 60))
    col[95:, :, 0] = 255
    # what stays: the Latin word and the medal with its cable
    keep = Image.new('L', src.size, 0)
    d = ImageDraw.Draw(keep)
    d.polygon([(151, 43), (258, 43), (252, 61), (147, 61)], fill=255)
    d.polygon([(111, 63), (113, 54), (124, 42), (139, 37), (150, 44), (147, 54), (140, 68), (128, 68), (124, 64)], fill=255)
    soft = ((p[..., 3] / 255) * np.clip((255 - p[..., 1:3].mean(-1)) / 230, 0, 1) * 255) * (np.asarray(keep) > 0)
    k = 8
    m = Image.new('L', (src.width * k, src.height * k), 0)
    d = ImageDraw.Draw(m)
    slope = .5
    for word, x, base, sizes, t, gap in (('GIRLS', 60, 98, ((38, 41), (11, 29), (43, 29), (37, 29), (43, 29)), 10, 4.5),
                                         ('MISSION', 58, 145, ((38, 40), (11, 40), (28, 40), (28, 40), (11, 40), (31, 40), (32, 40)), 10.5, 4)):
        for ch, (w, h) in zip(word, sizes):
            tt = t if h > 30 else 8.5
            for i, poly in enumerate(letter(ch, tt if ch == 'I' else w, h, tt)):
                on = 0 if i and not (ch == 'G' and i == 3) else 255
                d.polygon([((x + px + slope * (h - py)) * k, (base - h + py) * k) for px, py in poly], fill=on)
            x += (tt if ch == 'I' else w) + gap
    m = m.resize(src.size, Image.BOX)
    ink = Image.fromarray(np.maximum(np.asarray(m), soft).astype('uint8'))
    big = ink.resize((ink.width * 4, ink.height * 4), Image.BICUBIC)
    for r in (9, 9, 5):
        big = big.filter(ImageFilter.MaxFilter(r if r % 2 else r + 1))
    big = big.filter(ImageFilter.GaussianBlur(3)).point(lambda v: 0 if v < 100 else min(255, (v - 100) * 5))
    white = big.resize(ink.size, Image.BOX)
    out = Image.new('RGBA', src.size, (255, 255, 255, 0))
    out.alpha_composite(halo(white, 'fff', 3.4, 1.15))
    out.alpha_composite(layer(white, np.array([255., 255, 255])[None, None]))
    if not flash:
        out.alpha_composite(layer(ink, col))
    return out


pic('TitleU_LogoComp', ground=lambda: logo(False))
pic('TitleU_LogoFlash', ground=lambda: logo(True))

# ---- story and tutorial ------------------------------------------------------------------------------------
_crawl = st(cap=10, lines=((.8, '456'),), glow=('234', 3, .9), pal={'g': '6f4'}, w=420)
pic('TalkU_IntroTXT', rows(216, [
    (18, '...  [g:"The Ogre Phenomenon"]  ...'),
    (40, 'This event, in which Medarots unleash demonic power,'),
    (62, 'was first brought about some 20 years ago'),
    (84, 'at the Robattle World Championship, by a high school girl.'),
    (122, 'Ten years later,'),
    (143, 'MR Corp announced that the source of the [g:"Ogre"]\'s power'),
    (166, 'is a form of life energy called [g:"Charm"].'),
    (204, 'At the same time, it unveiled [g:"OGRES"],'),
    (226, 'a new system that recreates the [g:"Ogre Phenomenon"],'),
    (248, 'and the founding of a Robattle tournament'),
    (270, 'that would make use of it:'),
    (292, 'the [g:"Goddess Cup (Artemis Cup)"].'),
    (323, 'As girls are said to be rich in [g:"Charm"],'),
    (345, 'only pairs of high school girls may enter,'),
    (367, 'and this drew a great deal of media attention.'),
    (389, "The tournament's popularity spread worldwide in no time,"),
    (412, 'and today it is a major event that everyone follows.'),
    (465, 'And this year marks its milestone 10th tournament...')], _crawl), [((0, 0, 432, 512), CL)])

_guide = st(cap=9, al='l')
pic('TalkL_XGuide', [(112, 12, 'Skip', _guide)], [((110, 4, 166, 20), 'left')])
pic('INRobottleL_YGuide', [(133, 12, 'Details', st(_guide, w=37))], [((131, 4, 164, 20), 'left')])

_step = st(cap=9, glow=('667', 2.2, 1.2), w=250, pal={'b': '4ff', 'y': 'fd0'})
_seq = lambda ls: rows(128, [(8.5 + 16 * i, t) for i, t in enumerate(ls)], _step)
pic('TutorialL_SettingMestxt', _seq([
    "First, let's set a Part", "on the Tinpet's Head.", 'Press [b:Up/Down] on the [b:+Control Pad]', 'to choose the [y:Meta-Missile].',
    "Next, let's set a Part", 'on the Right Arm.', 'Press [b:Left/Right] on the [b:+Control Pad]', 'to switch to the [y:Right Arm] tab.',
    'Now you can set a Part', 'on the Right Arm.', 'Press [b:Up/Down] on the [b:+Control Pad]', 'and set the [y:Meta-Revolver].',
    'Switch tabs in the same way,', 'set the remaining Parts too,', 'and complete your Medarot!', 'When done, press the [b:A Button] to confirm.']),
    [((0, 0, 256, 256), CL)])
for _n, _head, _arm in (('KBT', 'Meta-Missile', 'Meta-Revolver'), ('KWG', 'Antenna', 'Chanbara Sword')):
    pic('TutorialL_SettingMestxt' + _n, [t[:3] + (st(_step, pal={'b': 'e00', 'y': 'ff0'}),) for t in _seq([
        "First, let's set a Part", "on the Tinpet's Head.", 'Press [b:Down on the +Control Pad]', 'to choose the [y:%s].' % _head,
        'Press the [b:A Button]', 'to equip the [y:%s].' % _head, "Next, let's set a Part", 'on the Right Arm.',
        'Press [b:Right on the +Control Pad]', 'to switch to the [y:Right Arm tab].', 'Now you can set a Part', 'on the Right Arm.',
        'In the same way,', 'equip the [y:%s].' % _arm, 'Set the remaining Parts too,', 'and complete your Medarot!',
        'When done, press the [b:B Button] to [y:go back].'])], [((0, 0, 256, 280), CL)])

_plate = st(cap=8, lines=((.8, '087'),), w=40)
pic('TutorialU_MedaSetDeco', [(176, 11, 'Head', _plate), (176, 23, 'Part', _plate), (224, 11, 'R. Arm', _plate), (224, 23, 'Part', _plate),
    (176, 51, 'L. Arm', _plate), (176, 63, 'Part', _plate), (224, 51, 'Legs', _plate), (224, 63, 'Part', _plate), (176, 91, 'Medal', _plate)],
    ground=lambda: _plates())


def _plates():
    im = pics.load('TutorialU_MedaSetDeco')
    pics.wipe(im, (157, 4, 195, 31), 'row'); pics.wipe(im, (157, 84, 195, 99), 'row')
    clean = im.crop((156, 4, 196, 31))
    for at in ((204, 4), (156, 44), (204, 44)):
        im.paste(clean, at)
    return im


def heal(im, b, lo=70, hi=200):
    """paint over white letters with a black outline inside b from what is around them"""
    x0, y0, x1, y1 = b
    p = np.asarray(im).astype(float).copy()
    s = p[y0:y1, x0:x1, :3]
    m = ((s.min(-1) > hi) | (s.max(-1) < lo)) & True
    m = np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MaxFilter(3))) > 0
    full = np.zeros(p.shape[:2], bool); full[y0:y1, x0:x1] = m
    v = p[..., :3].copy()
    v[full] = p[y0:y1, x0:x1, :3][~m].mean(0) if (~m).any() else 0
    for _ in range(300):
        a = (np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1)) / 4
        v[full] = a[full]
    p[..., :3] = v
    im.paste(Image.fromarray(p.round().astype('uint8'), 'RGBA'))


def gauges():
    im = pics.load('TutorialU_OM_MF_Hint')
    heal(im, (10, 54, 118, 69)); heal(im, (288, 54, 388, 69))
    return im


_tag = st(cap=10, font='round', lines=((1.6, '000'),), glow=('000', 3, .9), al='l')
_note = st(cap=9, fill='000', al='l', w=127, pal={'r': 'd11', 'b': '09f'})
pic('TutorialU_OM_MF_Hint', [(15, 62, 'Ogre Maxim Gauge', st(_tag, w=112)), (384, 62, 'Medaforce Gauge', st(_tag, al='r', w=104)),
    (41, 169, 'Touch to use [r:Ogre Maxim].', _note), (41, 187, 'Usable only once.', _note),
    (233, 169, 'Touch at 100% to use', _note), (233, 187, 'your [b:Medaforce].', _note)],
    [((39, 161, 173, 196), 'col'), ((231, 161, 363, 196), 'col')], ground=gauges)

_grid = []


def grid():
    """the card without anything on it: at each point the value that most cards have, leaving out white, green and red"""
    if not _grid:
        ns = ['tutorial_KBT_%02d_0' % i for i in range(9)] + ['tutorial_KWG_%02d_0' % i for i in range(1, 12)]
        a = np.stack([np.asarray(pics.load(n)) for n in ns]).astype(int)
        v = a[..., 0] << 24 | a[..., 1] << 16 | a[..., 2] << 8 | a[..., 3]
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        odd = (g > b + 20) | (r > b + 10) | (r > 130)
        odd[:, :100] |= g[:, :100] > 170
        odd[:, :10] = odd[:, 127:] = False
        best, pick = np.full(v.shape[1:], -1), a[0].copy()
        for i in range(len(ns)):
            n = ((v == v[i]) & ~odd).sum(0) - odd[i] * 50
            pick[n > best] = a[i][n > best]
            best = np.maximum(best, n)
        _grid.append(Image.fromarray(pick.astype('uint8'), 'RGBA'))
    return _grid[0]


_big = st(cap=12, lines=((1, '000'),))
_mid = st(cap=10, lines=((1, '000'),))
_low = st(cap=8, lines=((1, '000'),))


def card(n, texts, erase=(), **k):
    pic('tutorial_%s_0' % n, texts, [(b, grid) for b in erase], **k)


def note(n, *lines):
    """explanation box; four lines are set closer"""
    y0, dy = (19, 16) if len(lines) > 3 else (27, 18)
    pic('tutorial_%s_1' % n, [(20, y0 + dy * i, t, st(cap=9, fill='000', al='l', pal={'r': 'e11'}, w=284)) for i, t in enumerate(lines)],
        [((16, 13, 306, 76), (238, 238, 255))])


card('KBT_00', [(80, 19, 'Gatling', _mid), (184, 19, 'Missile', _mid), (287, 19, 'Rifle', _mid), (81, 89, 'Press / Hold', _low),
    (187, 89, 'Charge, Release', _low), (287, 89, 'Press', _low)], [(40, 10, 125, 28), (147, 10, 216, 28), (252, 10, 319, 28), (42, 80, 122, 96), (158, 80, 216, 96), (274, 80, 303, 96)])
note('KBT_00', 'How a technique is used depends on the Part.', 'Each button is linked to the Part', 'that it sets off.')
_cooling = [(270, 28, 'Cooling Down', _mid), (163, 103, 'Charge', _mid)]
_armor = [(175, 18, 'Head Armor', st(_mid, fill='ff0', cap=9)), (175, 32, 'Gauge', st(_mid, fill='ff0', cap=9)), (174, 104, 'Armor', _mid)]
_use = 'Using a technique costs [r:Charge].', 'When you run out, [r:Cooling] begins', 'and the technique cannot be used.'
_move = 'Slide the Circle Pad quickly to [r:dash],', 'or slowly to [r:walk].'
_break = 'A Part is destroyed when its [r:Armor Gauge]', 'is empty. If the Head is destroyed,', "the Medarot's [r:function ceases]."
_lock = 'Press the L / R Button to [r:switch] the target', 'that you [r:lock on] to.'
for _n in ('KBT_01', 'KWG_01'):
    card(_n, [(128, 53, 'Press', _mid), (225, 104, 'Jump', _mid)], [(112, 44, 146, 62), (194, 95, 258, 115)])
    note(_n, 'Press the B Button to [r:jump].')
for _n in ('KBT_02', 'KWG_04'):
    card(_n, _cooling, [(243, 19, 299, 37), (140, 94, 188, 111)])
    note(_n, *_use)
note('KBT_03', *_move)
note('KWG_05', *_move)
for _n in ('KBT_04', 'KWG_06'):
    card(_n, _armor, [(145, 10, 208, 42), (151, 95, 197, 113)])
    note(_n, *_break)
for _n in ('KBT_05', 'KWG_07'):
    card(_n, [(169, 36, 'to Switch', st(_mid, al='l', w=60))], [(167, 27, 232, 45)])
    note(_n, *_lock)


def part(n, x, limb, arm, how, hx, wide=40):
    card(n, [(x, 22, limb, _big), (x, 49, arm, _mid)] + how, [(x - wide, 10, x + wide, 34), (x - wide, 39, x + wide, 59)] + hx)


part('KBT_06', 184, 'Left Arm', 'Gatling', [(288, 113, 'Press / Hold', _low)], [(246, 105, 332, 123)], wide=38)
note('KBT_06', 'Press the Y Button to use the [r:Gatling].', 'Hold the button down for [r:rapid fire].')
part('KBT_07', 184, 'Right Arm', 'Rifle', [(285, 113, 'Press', _low)], [(272, 105, 301, 123)], wide=38)
note('KBT_07', 'Press the A Button to use the [r:Rifle].')
part('KBT_08', 160, 'Head', 'Missile', [(229, 113, 'Charge', _low), (318, 113, 'Release', _low)], [(211, 105, 250, 123), (307, 105, 335, 123)], wide=30)
note('KBT_08', 'Press the X Button to use the [r:Missile].', 'Hold the button down until the', '[r:Charge Gauge] is full, then release it', 'to fire the Missile.')
_test = st(cap=10, al='l')
card('KWG_00', [(38, 33, 'Tutorial', _test), (107, 53, 'Kuwagata  00', _test)], [], after=None, ground=lambda: _blank00())


def _blank00():
    im = pics.load('tutorial_KWG_00_0')
    pics.wipe(im, (34, 22, 230, 66), 'left')
    return im


pic('tutorial_KWG_00_1', [(22, 27, 'TEXT Size 12px', st(cap=9, fill='000', al='l')), (22, 46, 'FOT-Seurat ProN B', st(cap=9, fill='000', al='l')),
    (22, 66, '23 wide letters x 3 lines', st(cap=9, fill='000', al='l'))],
    [((18, 16, 212, 38), (238, 238, 255)), ((18, 38, 212, 57), (238, 238, 255)), ((18, 57, 306, 76), (238, 238, 255))])
note('KWG_02', "When the A Button's [r:Sword] hits, use the", "Y Button's [r:Hammer] right away", 'to [r:attack in succession].')
card('KWG_03', [(91, 112, 'Charge', st(_mid, al='l')), (267, 112, 'Release', st(_mid, al='l'))], [(90, 102, 137, 122), (267, 102, 300, 122)])
note('KWG_03', 'Hold the A Button down until the', '[r:Charge Gauge] is full, then release it', 'to perform a [r:Charge Attack].')
_press = [(287, 113, 'Press', _low)], [(273, 105, 301, 123)]
part('KWG_08', 184, 'Right Arm', 'Sword', *_press)
note('KWG_08', 'Press the A Button to use the [r:Sword].')
part('KWG_09', 184, 'Left Arm', 'Hammer', *_press)
note('KWG_09', 'Press the Y Button to use the [r:Hammer].')
part('KWG_10', 184, 'Head', 'Radar Sight', *_press, wide=52)
note('KWG_10', 'Press the X Button to use the [r:Radar Sight].')
card('KWG_11', [(100, 21, 'Normal Lock', _mid), (268, 21, 'Melee Lock', _mid)], [(62, 10, 143, 32), (226, 10, 308, 32)])
note('KWG_11', 'Get close to an opponent to enter [r:Melee Lock].', 'Use a melee technique in this state', 'to [r:home in] on your opponent and attack.')

# ---- mission results ---------------------------------------------------------------------------------------
_head = st(font=D, slant=.3, cap=21, sp=2.5)


def pair(items):
    """word with two outlines, and its silhouette"""
    out = []
    for x, y, text, hfill, line, glow, y2, flat, glow2, w, cap in items:
        s = st(_head, cap=cap, hfill=hfill, lines=((2, 'fff'), (1.6, line)), glow=(glow, 2.6, .8), w=w)
        out += [(x, y, text, s), (x, y2, text, st(s, flat=flat, glow=(glow2, 2.6, .8)))]
    return out


_red, _blue, _green = ['b01', 'f05', 'f05', 'c02'], ['05e', '0af', '09f', '05e'], ['0a4', '1c3', '1d2', '0a4']
_bad = ('f3f', '200', 'c44')
pic('MissionU_ClrWord', pair([
    (115, 121, 'MISSION', _red, ['204', '507', 'f3f'], 'f3f', 24, '200', 'c44', 150, 25), (113, 160, 'FAILED', _red, ['f3f', '507', '204'], 'f3f', 63, '200', 'c44', 150, 25),
    (115, 292, 'MISSION', _blue, ['033', '088', '0ff'], '0f8', 212, 'fff', 'ff8', 150, 25), (113, 331, 'SUCCESS', _blue, ['0ff', '088', '033'], '0f8', 251, 'fff', 'ff8', 150, 25),
    (118, 452, 'STAGE', _green, ['025', '06a', '0bf'], '3ff', 372, 'fff', 'ff8', 150, 25), (118, 492, 'CLEAR', _green, ['0bf', '06a', '025'], '3ff', 412, 'fff', 'ff8', 150, 25)]),
    [((0, 0, 256, 512), CL)])

_gold = st(font=D, slant=.25, cap=15, fill=['fe6', 'fe6', 'eb2', 'eb2'], lines=((1, 'd40'),), sp=1)
_white = st(font=D, slant=.25, cap=10)
pic('MissionU_ClrDeco', [(81, 16, 'Robattle', st(_gold, cap=13)), (155, 16, 'Rating', st(_gold, w=52, cap=13)), (222, 16, 'Reward', st(_gold, w=52, cap=13)),
    (5, 113, 'Current Points', st(cap=9, al='l')), (19, 168, 'acquired', st(cap=10, al='l')), (86, 371, 'Mission', st(_gold, cap=13)),
    (217, 371, 'Victory', st(_gold, w=54, cap=13))],
    [((12, 0, 256, 31), CL), ((2, 106, 110, 119), 'right'), ((16, 157, 112, 178), CL), ((10, 350, 256, 384), CL)])

pic('MissionU_ResultTxt', [(3, 8, 'Reward Medal Points', st(_white, fill='0ff', al='l', w=108)), (129, 8, 'W', _white), (192, 8, 'Rounds Left', st(_white, cap=10, w=74)),
    (3, 70, 'Medal Points Won', st(_white, cap=15, al='l', w=184)), (57, 97, 'Perfect Clear', st(_white, cap=13, fill=['ff0', 'fff', 'fb0', 'fd0'], lines=((1.8, '730'),), w=110)),
    (13, 128, 'Bout', st(_white, cap=10, w=22)), (60, 128, 'Victory', st(_white, cap=12, fill=['ff0', 'fc0', 'fe0'], lines=((1.8, '730'),), w=44)),
    (139, 128, 'Defeat', st(_white, cap=12, fill=['f40', 'f63', 'f9a'], lines=((1.8, '730'),), w=43)),
    (202, 128, 'Round', st(_white, cap=13, sp=1)), (278, 130, 'Round', st(_white, cap=10, sp=.6))]
    + pair([(92, 36, 'MISSION RESULTS', _blue, ['0ff', '088', '033'], '0f8', 164, 'fff', 'ff8', 178, 19),
            (293, 36, 'MISSION RESULTS', _red, ['f27', '905', '604'], 'f3f', 163, '200', 'c44', 178, 19)]),
    [((0, 0, 136, 16), CL), ((0, 17, 400, 56), CL), ((0, 57, 190, 80), CL), ((0, 82, 114, 111), CL), ((0, 114, 305, 144), CL), ((0, 145, 400, 184), CL)])

pic('INRobtlU_GetPointText', [(64, 12, 'Medal Points', st(_white, cap=15, fill=['fcc', 'f77', 'f33'], lines=((1, 'a00'),), w=124)),
    (164, 12, 'Won!', st(_white, cap=15, fill=['fcc', 'f77', 'f33'], lines=((1, 'a00'),), w=46)),
    (64, 36, 'Money Points', st(_white, cap=15, fill=['efa', 'ae7', '6c4'], lines=((1, '260'),), w=124)),
    (164, 36, 'Won!', st(_white, cap=15, fill=['efa', 'ae7', '6c4'], lines=((1, '260'),), w=46)),
    (31, 63, 'Armor', st(_white, cap=15, fill=['fe5', 'fb2', 'fa0'], lines=((1, 'a40'),), w=52)),
    (108, 63, 'Repair', st(_white, cap=15, fill=['fe5', 'fb2', 'fa0'], lines=((1, 'a40'),), w=52))],
    [((0, 0, 192, 25), CL), ((0, 25, 192, 50), CL), ((0, 50, 60, 79), CL), ((78, 50, 138, 79), CL)])

pic('INRobtlU_Num', [(78, 17, 'Artemis Cup', st(_white, cap=16, sp=1, fill=['fa0', 'fc0', 'ff0'], lines=((1, 'a50'),), w=150)),
    (176, 17, 'Rd.', st(_white, cap=14, fill=['fa0', 'fc0', 'ff0'], lines=((1, 'a50'),), w=24))], [((0, 0, 248, 34), CL)])

# ---- battle ------------------------------------------------------------------------------------------------
_part = st(font=D, slant=.2, cap=15, fill=['fff', 'fff', 'fff', 'feb'], lines=((1.6, 'f80'),), glow=('f80', 2.5, .7), sp=.6, w=96)
pic('HeadLine_Destroy', [(63, 16, 'Right Arm', _part), (63, 48, 'Left Arm', _part), (63, 80, 'Legs', _part),
    (64, 113, 'Destroyed!!', st(_part, cap=17, fill='600', lines=((1.5, 'd31'),), glow=('d41', 2.5, .8), w=112))],
    [((33, 0, 96, 31), 'left'), ((33, 32, 96, 63), 'left'), ((33, 64, 96, 95), 'left'), ((0, 97, 128, 128), CL)])
pic('HeadLine_Fight', [(76, 20.5, 'ROBATTLE', st(font=D, slant=.2, cap=21, fill=['0bf', '09e', '07e', '07e'], lines=((1.8, 'fff'),), glow=('0ff', 5, 1.6), sp=2, w=142))],
    [((0, 0, 152, 41), CL)])


def flare(im):
    w, h = im.size
    y, x = np.mgrid[0:h, 0:w].astype(float)
    line = 36 - (x - 8) * 8 / 209                        # the light streak and the burst of the original
    d = np.abs(y - line)
    fade = np.clip(1 - np.abs(x - 112) / 106, 0, 1) ** .5
    a = np.clip(1.5 * fade - d, 0, 1) * 200
    r = np.hypot(x - 112, y - 32)
    a = np.maximum(a, np.clip(1 - r / 16, 0, 1) ** 1.6 * 230)
    im.alpha_composite(layer(Image.fromarray(a.astype('uint8')), np.array([255., 250, 190])[None, None]))


pic('HeadLine_Outage', [(112, 32, 'FUNCTION CEASED', st(font=D, slant=.2, cap=25, fill=['fe0', 'ea0', 'd80', 'eb0', 'fe0'], lines=((1.2, 'ffc'), (2.4, 'f70')),
    glow=('f70', 4, 1.5), sp=.5, w=208))], [((0, 0, 224, 64), CL)], after=flare)


def got(name, text, col, fill):
    pic(name, [(59, 15.5, text, st(font=D, slant=.18, cap=17, fill=fill, lines=((1.7, 'fff'), (1.8, col)), shadow=(1, 2, '000', .5), sp=.3, w=112))],
        [((0, 0, 120, 32), CL)])


got('InRobtlU_ResultText', 'Got a Part!', 'e70', ['d50', 'd50', 'fa2'])
got('InRobtlU_ResultText_2', 'Level UP!', '09f', ['07b', '07b', '0bf'])
got('InRobtlU_ResultText_3', 'Friendship UP!', 'e5a', ['d38', 'd38', 'f7d'])
got('InRobtlU_ResultText_4', 'Rank UP!', '3c0', ['0a0', '0a0', '1e1'])

_dim = st(cap=9, font='tight', fill='047')
pic('InRobtlU_Frame', [(285, 13.5, 'Flat', _dim), (316, 13.5, 'Sand', _dim), (347, 13.5, 'Water', st(_dim, w=29)), (377, 13.5, 'Ice', _dim)],
    [((273, 7, 390, 20), 'right')])

_badge = st(font='round', cap=9, lines=((1, 'da0'),), glow=('b80', 2, .8), w=54)
_lost = st(_badge, fill='400', lines=((1, 'd30'),), glow=('d30', 2, .8))
pic('RobtrU_Challenge', [(38, 12, 'Challenge', st(_badge, cap=8)), (38, 36, 'Success', st(_badge, cap=11, w=64)), (38, 60, 'Success', _badge),
    (38, 84, 'Failed', st(_lost, cap=11, w=60)), (38, 108, 'Failed', _lost)],
    [((11, y, 65, y + 24), 'left') for y in (0, 24, 48, 72, 96)])
pic('RobtrL_Frame', [(191, 96, 'FUNCTION CEASED', st(font='tight', cap=9, fill='f51', glow=('e30', 4, 1.3), w=90))], [((143, 80, 240, 108), CL)])

_menu = st(cap=9, lines=((1, '444'),))
pic('RobtlU_Pause', [(89, 24, 'Resume', _menu), (89, 40, 'Retire', _menu), (63, 68, 'End this Robattle?', st(_menu, w=112)), (72, 83, 'Yes', _menu), (74, 101, 'No', _menu)],
    [((64, 16, 128, 48), CL), ((6, 61, 120, 75), 'row'), ((58, 76, 90, 91), 'row'), ((58, 94, 97, 110), 'left')])
pic('RobtlU_ResultText', [(64, 8, 'Damage Dealt', st(cap=10, lines=((.8, '457'),), w=106))], [((0, 0, 128, 16), CL)])
pic('RobtruHUD_Num', [(22.5, 23, 'Medaforce', st(font='ital', cap=7, fill=['fea', 'fc6', 'fa2'], shadow=(1, 1, '000', .5), w=43))], [((0, 17, 48, 30), CL)])
pic('RobtruHUD_EnmGauge', [(5, 23, 'Ticonderogue', st(cap=8, al='l', shadow=(1, 1, '333', .9)))], [((3, 17, 92, 30), 'right')])
pic('finish', [(123, 58.5, 'Enter the Hyper Finish Command!', st(_white, cap=11, sp=.6, glow=('0ff', 4, 1), w=242))], [((0, 48, 256, 67), CL)])
pic('SU_MedaChange', [(63, 17, 'Medachange', st(font='ital', cap=10, fill=['dfe', 'afb', '7e9'], lines=((1, '142'),), glow=('011', 5, 1.2), w=94))], [((0, 0, 128, 32), CL)])

# ---- shop, camera, buttons ---------------------------------------------------------------------------------
pic('ARL_LRButton', [(36, 30, 'Photo', st(cap=9, fill='fe0', lines=((.8, 'e60'),)))], [((14, 23, 58, 37), 'row')])


def forbidden():
    """the lower part of the sign was under the words: mirror the upper part"""
    im = pics.load('CharaSel_L_Mark_X')
    p = np.asarray(im).copy()
    for y in range(43, 64):
        p[y] = p[65 - y] if 65 - y >= 2 else 0
    return Image.fromarray(p, 'RGBA')


pic('CharaSel_L_Mark_X', [(36, 54, 'Unavailable', st(font='ital', cap=10, lines=((1.8, '410'),), glow=('410', 2, .8), w=70))], ground=forbidden)
pic('GachyaU_Bonanza', [(63, 16, 'JACKPOT!!', st(font='seguibl.ttf', cap=16, fill=['f90', 'fd4', 'fec', 'fec', 'fc2'], lines=((1.6, 'f00'),), glow=('f00', 4, 1.3), w=114))],
    [((0, 0, 128, 32), CL)])
pic('GachyaU_Text', [(48, 15, 'Medagacha', st(_white, cap=14, sp=.8, fill=['ff0', 'ffc', 'fd0', 'fe0'], lines=((1, 'c62'),), glow=('c62', 2, .6), w=86))],
    [((0, 0, 94, 32), CL)])


def notready():
    """stripes and light edge from the rows below, moved along the edge"""
    im = pics.load('Warning_Creating')
    p = np.asarray(im).copy()
    p[23:39, 70:247] = p[39:55, 54:231]
    p[23:39, 64:70] = p[23:39, 63:64]
    return Image.fromarray(p, 'RGBA')


pic('Warning_Creating', [(156, 31, 'This feature is not available yet.', st(cap=9, lines=((.6, '7ef'),), glow=('0cf', 4, 1.1), w=176))], ground=notready)


def buttons():
    im = pics.load('CommonL_HintText')
    p = np.asarray(im).copy()
    p[4:20, 44:86] = p[4:20, 43:44]
    side = p[36:53, 31].copy()
    side[2:5] = side[5]                                  # thin line of the ground, drawn again below
    p[36:53, 41:118] = side[:, None]
    p[36:53, 31:41] = np.where(np.arange(36, 53)[:, None, None] == 39, p[36:53, 31:32], side[:, None])
    p[47:50, 92:118] = p[47:50, 119:120]
    return Image.fromarray(p, 'RGBA')


_btn = st(font='ital', cap=11, sp=.8)
pic('CommonL_HintText', [(66, 12, 'Hint', st(_btn, lines=((.9, 'd70'),))), (75, 43.5, 'Tutorial', st(_btn, lines=((.9, '08e'),)))], ground=buttons)

# ---- saving and errors -------------------------------------------------------------------------------------
_msg = st(cap=10, w=296)
pic('SaveL_SaveInfo', rows(152, [(12, 'Saving...'), (36, 'Saved.'), (116, 'Initializing save data...'), (140, 'Initialized.'),
    (164, 'Deleting save data...'), (188, 'Save data deleted.'), (324, 'Saved.'), (342, 'Returning to the title screen.')], _msg)
    + rows(152, [(61, 'The save data is corrupted.'), (77, 'It will be deleted and'), (93, 'new save data will be created.')], st(_msg, fill='f88'))
    + rows(152, [(213, 'Could not write the save data.'), (229, 'Reinsert the Game Card,'), (245, 'then turn the power off and on again.'),
                 (269, 'Could not read the save data.'), (285, 'Reinsert the Game Card,'), (301, 'then turn the power off and on again.')], st(_msg, fill='fd2')),
    [((0, 0, 304, 356), CL)])
_key = st(cap=9, al='l', lines=((.8, '235'),))
pic('SaveL_Window', [(290, 7.5, 'Updated', st(font='ital', cap=8, fill='f44', lines=((1, 'a00'),), al='l')),
    (290, 39.5, 'New Game', st(cap=11, fill=['fff', 'ccc', 'eed'], lines=((.8, '677'),), al='l')),
    (345, 70, 'Delete Save Data', st(_key, w=116)), (359, 103, 'Back to Title', _key)],
    [((286, 0, 400, 15), CL), ((286, 31, 400, 50), CL), ((343, 63, 464, 78), 'left'), ((356, 96, 463, 111), 'left')])
_warn = st(cap=9, lines=((.8, '667'),), w=296)
pic('RobtrU_ComWarning', rows(147, [(8, 'The SD Card cannot be recognized.'), (73, 'The add-on content is corrupted.')], st(_warn, fill='f65', lines=((1, '800'),), glow=('800', 2, .8)))
    + rows(147, [(24, 'Turn the system off,'), (41, 'reinsert the SD Card,'), (56, 'then try again.'),
        (89, 'In System Settings, select'), (105, '"Data Management" > "Nintendo 3DS" >'), (121, '"Add-On Content",'),
        (136, 'delete the add-on content,'), (152, 'then download it again.'), (169, 'If the same error keeps appearing,'),
        (185, 'please contact the Nintendo support center'), (201, "listed in the system's"), (217, 'Operations Manual.')], _warn), [((0, 0, 304, 256), CL)])

# ---- communication -----------------------------------------------------------------------------------------
_top = st(cap=10, al='l', lines=((.5, '5ff'),), glow=('0ff', 3.2, .9), sp=.5)
_exp = st(cap=9, al='l', fill='ff7', lines=((.5, 'fb2'),), glow=('f80', 3.2, .95), w=300)
_mind = st(_exp, fill='f66', lines=((.5, 'b45'),), glow=('824', 3, .9))
pic('COMU_ComplyText', rows(16, [(13, 'Versus'), (45, 'Co-op Robattle'), (77, 'Parts Transfer'), (109, 'Change Name'), (157, 'Offline'), (189, 'Online'),
    (221, 'Seeking Opponent'), (301, 'Friend Versus'), (348, 'Random Versus'), (413, 'Invite a Friend'), (450, "Join a Friend's Game"),
    (573, 'Single Robattle'), (624, 'Dual Robattle'), (685, 'Internet'), (732, 'Local Versus'), (797, 'Send Part'), (861, 'Receive Part')], _top)
    + rows(32, [(29, 'Battle over the Internet or local wireless.'), (61, 'Help out in a Robattle using infrared.'),
    (93, 'Exchange Parts using infrared.'), (125, 'Change your player name.'), (173, 'This friend is not connected to the network.'),
    (205, 'This friend is connected to the network.'), (237, 'This friend is looking for an opponent.'), (254, 'Choose such a friend to start a battle.'),
    (317, 'Battle a player who is registered as a friend'), (333, 'on your Nintendo 3DS.'), (364, 'Battle a random player who is online.'),
    (429, 'Invite a friend to a battle.'), (466, 'Join a battle that a friend has set up.'), (525, 'Waiting for your friend to join. Please wait.'),
    (589, 'A one-on-one Robattle.'), (640, 'A two-on-two Robattle.'), (701, 'Battle people far away over the Internet.'),
    (748, 'Battle people nearby over local wireless.'), (813, 'Send a Part you own to another player.'), (831, 'You keep your own Part after sending it.'),
    (878, 'Receive a Part from another player.'), (896, 'You cannot receive Parts you already own.')], _exp)
    + rows(32, [(485, '* The names shown here are not player names'), (500, '   but the friend names on your Nintendo 3DS.'),
                (605, '* Buddies cannot take part.')], _mind), [((0, 0, 336, 928), CL)])
_pink = st(cap=10, lines=((1.2, 'd07'),), glow=('e29', 3.2, 1), w=248)
pic('COML_CoopCOM', rows(128, [(9, 'Point your infrared port'), (27, "at your co-op partner's."), (180, 'Point your infrared port at that of'),
    (198, 'the player sending or receiving.')], _pink) + [(90, 221, 'Cancel', st(cap=9, al='l'))],
    [((0, 0, 256, 41), CL), ((0, 170, 256, 208), CL), ((88, 213, 150, 229), 'right')])
_send = st(font=D, slant=.2, cap=15, sp=2, w=130)
_cyan = st(_send, lines=((.4, '4ff'),), flat='4ff', glow=('4ff', 2, .6))
pic('COML_PartsCommunication', [(120, 36, 'Sending', _send), (120, 100, 'Sending', _cyan), (120, 164, 'Receiving', _send), (120, 228, 'Receiving', _cyan)],
    [((0, 0, 240, 256), CL)])
_or = st(font=D, slant=.35, cap=13, fill='e40')
pic('COM_Common', [(4, 9, 'Host', st(font='ital', cap=8, fill='4f3', al='l')), (86, 13, 'Versus Robattle', st(_or, w=100)),
    (213, 37, 'Player Name', st(font='ital', cap=8, fill='e40', lines=((1.6, 'fff'),), w=71)),
    (83, 80, 'Local Versus', st(_white, fill='fe3', cap=9, w=64, slant=.2)), (83, 96, 'Internet', st(_white, fill='fe3', cap=9, sp=.8, slant=.2)),
    (84, 116, 'Multiplayer', st(_or, w=88, cap=14))],
    [((0, 0, 34, 15), CL), ((35, 0, 140, 23), CL), ((174, 26, 256, 47), CL), ((48, 74, 120, 87), CL), ((46, 89, 121, 103), CL), ((38, 106, 132, 128), CL)])
pic('ExpertU_Text', rows(16, [(13, 'Normal'), (45, 'Expert')], _top) + rows(29, [(29, 'The regular story mode.'), (61, 'A story mode harder than Normal.'),
    (93, 'If you change the difficulty partway through'), (110, 'the story, you start again from the first match.')], _exp), [((0, 0, 336, 144), CL)])

# ---- staff roll --------------------------------------------------------------------------------------------
_sh = (0, 2, '000', .55)
_job = st(font='ital', cap=14, fill=['fff', 'fff', 'fff', 'cde'], lines=((1, '444'),), shadow=_sh)
_firm = st(font='ital', cap=12, fill=['f33', 'f63', 'f83'], lines=((1, '630'),), shadow=_sh, sp=.5, w=270)
_role = st(font='ital', cap=10, fill='fe3', lines=((1, '650'),), shadow=_sh, al='r', w=180)
_name = st(font='round', cap=11, fill=['fff', 'eff', '8df'], lines=((1, '06e'),), shadow=_sh, sp=.5, al='l', w=185)
_mids = st(_name, al='c')


def roll(name, jobs, firms=(), roles=(), names=(), mids=(), clear=(), wide=(), more=()):
    """jobs: (x0, x1, y, text) between the drawn lines; clear: rows without lines;
    wide: (y0, y1, a, b, c, d, n) moves the bend a..b of the left line n px left and the bend c..d of the right line n px right"""
    def ground():
        p = np.asarray(pics.load(name)).copy()
        for y0, y1, a, b, c1, d1, n in wide:
            left, right = p[y0:y1, a:b].copy(), p[y0:y1, c1:d1].copy()
            p[y0:y1, b - n:c1 + n] = 0
            p[y0:y1, a - n:b - n], p[y0:y1, c1 + n:d1 + n] = left, right
        return Image.fromarray(p, 'RGBA')
    texts = [((a + b) / 2, y, t, st(_job, w=b - a)) for a, b, y, t in jobs]
    for x, items, s in ((200, firms, _firm), (192, roles, _role), (212, names, _name), (200, mids, _mids)):
        texts += rows(x, items, s)
    pic(name, texts + list(more), [((a, max(0, y - 15), b, y + 18), CL) for a, b, y, _ in jobs] + [((0, a, 400, b), CL) for a, b in clear], ground)


roll('StaffRoll_SCR00', [(66, 334, 27, 'Original Story & Medarot Design'), (100, 301, 104, 'Character Design'), (111, 292, 182, 'Character Voices')],
    firms=[(224, '- Medaka Agricultural High -'), (323, '- Teiou High -'), (421, "- Arakawa Girls' High -"), (519, '- Naniwa MR Academy -'), (618, '- Nadeshiko Sports High -'),
           (717, '- Fujiyoshi Info-Tech High -'), (814, '- Select Defense High -'), (912, '- Tsukuba MR Tech -')],
    roles=[(255, 'Minori Houjou'), (282, 'Mizuho Tanigawa'), (353, 'Megumi Kaidou'), (380, 'Toki Asou'), (452, 'Tsubasa Nanahoshi'), (479, 'Ichiko Tsurugi'),
           (548, 'Riko Sakata'), (575, 'Sakura Gotou'), (647, 'Shouko Shiratori'), (674, 'Koi Nishikino'), (746, '†Shikkoku no Yami†'), (773, 'Asumi Naruko'),
           (843, 'Sayuri Kunishiro'), (870, 'Kiyomi Shigeno'), (941, 'Kei Musumi'), (968, 'Yuri Yasuragi')],
    names=[(255, 'Ibuki Kido'), (282, 'Saki Ogasawara'), (353, 'Aya Suzaki'), (380, 'Izumi Chiba'), (452, 'Ayane Sakura'), (479, 'Sarah Emi Bridcutt'),
           (548, 'Minami Fujii'), (575, 'Shiki Aoki'), (647, 'Yu Asakawa'), (674, 'Mari Shiraishi'), (746, 'Eriko Nakamura'), (773, 'Kana Asumi'),
           (843, 'Rina Kitagawa'), (870, 'Hiromi Igarashi'), (941, 'Nao Toyama'), (968, 'Sayaka Gomi')],
    mids=[(59, 'Horumarin'), (137, 'Sai Izumi')], clear=[(46, 76), (124, 152), (210, 1024)], wide=[(8, 46, 36, 87, 314, 362, 20)])
roll('StaffRoll_SCR01', [(74, 326, 549, 'Recording Director'), (143, 257, 667, 'Development')],
    firms=[(11, "- Heiankyou Girls' Academy -"), (109, "- St. Adams Girls' Academy -"), (591, 'Fellow Co., Ltd.'), (709, 'Engines Co., Ltd.')],
    roles=[(41, 'Arisu Tsuchimikado'), (68, 'Shizuka Minamoto'), (139, 'Laura Bathory'), (166, 'Ran Suzukaze'), (454, 'Mirei Tatara'), (491, 'Navigator'),
           (739, 'Director'), (774, 'Planners'), (861, 'Designers'), (947, 'Setting / Scenario')],
    names=[(41, 'Ai Kakuma'), (68, 'Lynn'), (139, 'Ayumi Fujimura'), (166, 'Yu Kobayashi'), (454, 'Riho Sugiyama'), (491, 'Aya Endo'),
           (739, 'Toyohisa Tanabe'), (774, 'Kazuhiro Kobayashi'), (800, 'Hiroki Nagai'), (826, 'Shuri Miyamoto'), (861, 'Yoshihisa Maeda'),
           (887, 'Yukiko Tomita'), (913, 'Michi Kasugano'), (947, 'Shinichi Yusa')],
    mids=[(242, 'Sayaka Kunimatsu'), (270, 'Shiho Seki'), (298, 'Natsuko Tauchi'), (326, 'Yuki Takada'), (355, 'Marika Kouno'), (382, 'Rika Tachibana'),
          (411, 'Aya Henzan'), (621, 'Ryuichi Onuma')], clear=[(0, 520), (575, 640), (692, 1024)],
    wide=[(645, 690, 84, 173, 228, 312, 32)], more=[(200, 212, 'Rival Medarotters', st(_role, al='c', cap=11))])
roll('StaffRoll_SCR02', [(161, 242, 680, 'Sound'), (110, 290, 929, 'Composition Support')],
    firms=[(325, 'KUROGANE Co., Ltd.'), (717, 'Saion Honpo Ltd.'), (821, 'Sound Fontein Co., Ltd.')],
    roles=[(17, 'Scenario Writers'), (115, 'Managers'), (186, 'Special Thanks'), (355, 'Programmers'), (481, 'Designers')],
    names=[(17, 'Kenji Okahata'), (46, 'Kenichi Yamamoto'), (76, 'Takahiro Fumoto'), (115, 'Yasushi Adachi'), (144, 'Tomoaki Fukui'), (186, 'Ai Tamura'),
           (215, 'Kyosuke Imada'), (245, 'Jun Nitta'), (273, 'Saori Tanabe'), (355, 'Yuki Suekawa'), (384, 'Tadao Maruta'), (413, 'Seiichi Ishii'),
           (442, 'Tomoyuki Nishishita'), (481, 'Katsuyoshi Koya'), (510, 'Sumire Yamada'), (539, 'Yuki Tamura'), (568, 'Zhou Boyou'), (598, 'Rie Imagawa'),
           (627, 'Erina Yamaguchi')],
    mids=[(748, 'Yasumasa Yamada'), (778, 'Akira Yamazaki'), (852, 'Kaoru Mizutani'), (882, 'Hisako Mizutani'), (963, 'Kinuyo Yamashita')],
    clear=[(0, 660), (703, 905), (948, 1024)], wide=[(912, 948, 104, 157, 243, 292, 50)])
roll('StaffRoll_SCR03', [(109, 291, 12, 'Development Support'), (139, 262, 210, 'Debug Support'), (141, 261, 287, 'Artwork'), (113, 287, 390, 'Production & Sales')],
    firms=[(47, 'Jupiter Corporation'), (243, 'Digital Hearts Co., Ltd.'), (426, 'Rocket Company Co., Ltd.')],
    roles=[(78, 'Special Thanks'), (460, 'Producer'), (493, 'Promotion'), (559, 'Sales'), (596, 'Special Thanks'), (834, 'Sales Manager'), (868, 'Executive Producer')],
    names=[(78, 'Makoto Nakayama'), (107, 'Hirofumi Murakami'), (138, 'Kazutaka Koyama'), (169, 'Naoki Sugimoto'), (460, 'Yutaka Saito'), (493, 'Hiroyuki Hashida'),
           (521, 'Emi Sato'), (559, 'Kozo Kayanuma'), (596, 'Koichi Kobayashi'), (625, 'Tetsuya Ino'), (654, 'Shiho Akiyama'), (684, 'Yukiko Toguchi'),
           (712, 'Masashi Kato'), (741, 'Yasumichi Watanabe'), (771, 'Tomoki Uemura'), (800, 'Fumiaki Higuchi'), (834, 'Hikaru Horiuchi'), (868, 'Shuhei Iida')],
    mids=[(348, 'Takashi Maeda')], clear=[(30, 191), (228, 268), (333, 370), (408, 880)],
    wide=[(0, 28, 104, 157, 243, 292, 50), (374, 407, 96, 149, 250, 302, 38)])
