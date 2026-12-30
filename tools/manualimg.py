#!/usr/bin/env python3
"""manualimg.py - pictures of the electronic manual (JPN_ja_texture.arc): decode, English labels, encode.

  python tools/manualimg.py OUTDIR [NAME ...]    old and new picture side by side, 4x, for every redrawn picture

tools/manual.py calls apply(). The list SPEC says what is drawn where, in pixels of the picture.
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etc1

BITS = {5: 16, 7: 16, 8: 16}


def order(pw, ph):
    """pixel order of the 8x8 Z-order tiles: arrays y, x"""
    i = np.arange(64)
    x = (i & 1) | (i >> 1 & 2) | (i >> 2 & 4)
    y = (i >> 1 & 1) | (i >> 2 & 2) | (i >> 3 & 4)
    ty, tx = np.mgrid[0:ph:8, 0:pw:8]
    return (ty.reshape(-1, 1) + y).ravel(), (tx.reshape(-1, 1) + x).ravel()


def info(b):
    w, h, f = struct.unpack_from('<HHI', b, len(b) - 12)
    p = lambda n: max(8, 1 << (n - 1).bit_length())
    return w, h, f, p(w), p(h)


def decode(b):
    w, h, f, pw, ph = info(b)
    if f == 10:
        return etc1.decode(b).convert('RGBA')
    if f == 11:                                          # small frame piece without text
        return Image.new('RGBA', (w, h), (200, 200, 200, 255))
    v = np.frombuffer(b, '<u2', pw * ph).astype(int)
    if f == 5:
        c = [(v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31, v * 0 + 255]
    elif f == 7:
        c = [(v >> 11) * 255 // 31, (v >> 6 & 31) * 255 // 31, (v >> 1 & 31) * 255 // 31, (v & 1) * 255]
    else:
        assert f == 8, f
        c = [(v >> s & 15) * 17 for s in (12, 8, 4, 0)]
    a = np.zeros((ph, pw, 4), np.uint8)
    a[order(pw, ph)] = np.stack(c, 1)
    return Image.fromarray(a[:h, :w], 'RGBA')


def encode(b, im):
    """the picture im in the format of b; pixels that did not change keep their value"""
    w, h, f, pw, ph = info(b)
    old = np.asarray(decode(b)).astype(int)
    new = np.asarray(im.convert('RGBA')).astype(int)
    if f == 10:
        return etc1.encode(b, im.convert('RGB'))
    v = np.frombuffer(b, '<u2', pw * ph).copy()
    grid = np.zeros((ph, pw), int)
    y, x = order(pw, ph)
    grid[y, x] = np.arange(pw * ph)
    q = lambda c, m: (new[..., c] * m + 127) // 255
    if f == 5:
        n = q(0, 31) << 11 | q(1, 63) << 5 | q(2, 31)
    else:
        assert f == 8, f
        n = q(0, 15) << 12 | q(1, 15) << 8 | q(2, 15) << 4 | q(3, 15)
    m = (old != new).any(2)
    v[grid[:h, :w][m]] = n[m]
    return v.tobytes() + b[pw * ph * 2:]


# ---- drawing -----------------------------------------------------------------------
FACES = {'B': 'trebucbd.ttf', 'N': 'ARIALNB.TTF', 'I': 'trebucbi.ttf', 'H': 'ariblk.ttf', 'A': 'arialbd.ttf'}
W, K = (255, 255, 255), (0, 0, 0)
_fonts = {}


def letters(text, size, face, stroke, slant=0):
    """masks (letters, letters + edge) drawn 8 times larger, cut to the ink; cap line for centring"""
    k = 8
    f = _fonts.setdefault((face, size), ImageFont.truetype(FACES[face], int(size * k)))
    w, h = int(f.getlength(text)) + 12 * k, int(size * k * 1.7)
    out = []
    for s in (0, stroke):
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).text((6 * k, 2 * k), text, fill=255, font=f, stroke_width=int(round(s * k)))
        out.append(m)
    box = out[1].getbbox()
    cap = f.getbbox('H')
    return [m.crop((box[0], 0, box[2], h)) for m in out], 2 * k + (cap[1] + cap[3]) / 2, k


def write(a, box, text, colour, size=9, align='c', face='B', edge=None, stroke=.8, dim=1):
    """text centred on the middle of the box, squeezed to its width; colour may be a (top, bottom) pair"""
    x0, y0, x1, y1 = box
    ms, mid, k = letters(text, size, face, stroke if edge else 0)
    w = min(x1 - x0, ms[0].width / k)
    if w < ms[0].width / k * .55:
        print('squeezed to %d%%: %s' % (w / ms[0].width * k * 100, text))
    left = {'l': x0, 'c': x0 + (x1 - x0 - w) / 2, 'r': x1 - w}[align]
    top = (y0 + y1) / 2 - mid / k
    H, WD = a.shape[:2]
    layers = []
    for m in ms:
        big = Image.new('L', (WD * 4, H * 4), 0)
        big.paste(m.resize((max(1, round(w * 4)), max(1, round(m.height * 4 / k))), Image.LANCZOS), (round(left * 4), round(top * 4)))
        layers.append(np.asarray(big.resize((WD, H), Image.BOX)).astype(float) / 255)
    ink = np.clip(layers[0] * 1.25, 0, 1)[..., None]
    full = np.clip(layers[1] * 1.15, 0, 1)[..., None] if edge else ink
    c = np.zeros((H, WD, 3)) + (0 if isinstance(colour[0], tuple) else np.array(colour, float))
    if isinstance(colour[0], tuple):
        t = np.clip((np.arange(H) - y0) / max(1, y1 - y0 - 1), 0, 1)[:, None, None]
        c = c + np.array(colour[0], float) * (1 - t) + np.array(colour[1], float) * t
    if edge:
        c = c * ink + np.array(edge, float) * (1 - ink)
    full = full * dim
    if a.shape[2] == 4:                                  # transparent picture
        al = a[..., 3:] / 255
        na = full + al * (1 - full)
        a[..., :3] = np.where(na > 0, (c * full + a[..., :3] * al * (1 - full)) / np.maximum(na, 1e-6), 0)
        a[..., 3:] = na * 255
    else:
        a[:] = c * full + a * (1 - full)


def wipe(a, box, how):
    """row: blend from the pixels left and right of the box; left / right: only one side; col: from above and below;
    ('ink', colour, distance): only letters of that colour (and their surroundings) are filled from around;
    clear: transparent; a colour: filled with it"""
    x0, y0, x1, y1 = box
    p = a[y0:y1, x0:x1]
    if how is None:
        return
    if how == 'clear':
        p[:] = 0
    elif how in ('row', 'left', 'right'):
        l = a[y0:y1, max(0, x0 - 2):x0].mean(1) if x0 else a[y0:y1, x1:x1 + 2].mean(1)
        r = a[y0:y1, x1:x1 + 2].mean(1) if x1 < a.shape[1] else l
        l, r = (l, l) if how == 'left' else (r, r) if how == 'right' else (l, r)
        t = np.linspace(0, 1, x1 - x0)[None, :, None]
        p[:] = l[:, None] * (1 - t) + r[:, None] * t
    elif how == 'col':
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        p[:] = a[y0 - 1, x0:x1][None] * (1 - t) + a[y1, x0:x1][None] * t
    elif how[0] == 'ink':
        hole = np.zeros(a.shape[:2], bool)
        hit = np.zeros((y1 - y0, x1 - x0), bool)
        for c in (how[1] if isinstance(how[1], list) else [how[1]]):
            hit |= np.abs(p[..., :3] - np.array(c)).sum(2) < how[2]
        for _ in range(how[3] if len(how) > 3 else 1):
            g = hit.copy()
            g[1:] |= hit[:-1]; g[:-1] |= hit[1:]; g[:, 1:] |= hit[:, :-1]; g[:, :-1] |= hit[:, 1:]
            hit = g
        hole[y0:y1, x0:x1] = hit
        while hole.any():                                # from the rim inwards: mean of the known neighbours
            s, n = np.zeros_like(a), np.zeros(a.shape[:2])
            pad = np.pad(np.where(hole[..., None], 0, a), ((1, 1), (1, 1), (0, 0)))
            kn = np.pad((~hole).astype(float), 1)
            for dy in (0, 1, 2):
                for dx in (0, 1, 2):
                    s += pad[dy:dy + a.shape[0], dx:dx + a.shape[1]]
                    n += kn[dy:dy + a.shape[0], dx:dx + a.shape[1]]
            now = hole & (n > 0)
            if not now.any():
                break
            a[now] = s[now] / n[now][:, None]
            hole &= ~now
    else:
        p[..., :3] = how


# ---- what is drawn where -----------------------------------------------------------
# T(box of the old text, text, colour, size, align, box for the new text (default the same), how to erase, write options)
def T(box, text, colour=W, size=9, align='c', room=None, how='row', **o):
    return box, text, colour, size, align, room or box, how, o


RED, YEL, CRM = (222, 62, 0), (255, 232, 60), (255, 246, 205)
BTN = dict(colour=YEL, size=9, edge=(205, 85, 0), stroke=.5)


def back(*more):
    """button row at the bottom"""
    r = [T((42, 286, 60, 296), 'Back', align='l', room=(41, 286, 62, 296), **BTN), T((197, 286, 214, 296), 'OK', room=(194, 286, 216, 296), how='right', **BTN)]
    return r + [T((x0, 286, x1, 296), t, room=(x0 - 1, 286, x1 + 1, 296), **BTN) for x0, x1, t in more]


def title(x1, text, x0=26):
    return T((x0, 4, x1, 16), text, RED, 13, 'l', (x0, 4, x1 + 20, 16), face='I', how='right')


def tabs(y, *items):
    return [T((x0, y, x1, y + 9), t, YEL, 8, 'c', (c0, y, c1, y + 9), face='I', edge=(110, 60, 0), stroke=.4) for x0, x1, c0, c1, t in items]


def heads(y, colour, *items, size=7):
    return [T((x0, y, x1, y + 7), t, colour, size, 'c', (c0, y, c1, y + 7), face='N') for x0, x1, c0, c1, t in items]


def count_rows(x0, x1, ys, names):
    return [T((x0, int(y - 6), x1, int(y + 6)), t, W, 10, 'l', (x0, int(y - 6), x1 + 3, int(y + 6)), face='I') for y, t in zip(ys, names)]


LIMBS = ['Head', 'R. Arm', 'L. Arm', 'Legs']
SKILLS = ['Shooting', 'Melee', 'Support', 'Repair', 'Trap']
BLU, ORG, GRN, RD2 = (110, 190, 255), (255, 150, 50), (150, 240, 70), (255, 105, 90)
SKY = (120, 225, 255)


def text_lines(x0, y0, pitch, lines, colour, size, x1, old, **o):
    """erase old (a box) and write lines from y0 with the given pitch"""
    r = [T(old, '', how=o.pop('how', 'row'))]
    return r + [T((x0, int(y0 + i * pitch), x1, int(y0 + i * pitch) + 9), t, colour, size, 'l', how=None, **o) for i, t in enumerate(lines)]


def setup(part, tech, skill, col, kind, info, name, nx, rows):
    r = [title(82, 'Setup')]
    r += heads(5, CRM, (134, 159, 134, 165, 'Part Name'), (200, 213, 197, 216, 'Model'), (229, 242, 224, 243, 'Gender'))
    r += heads(24, CRM, (155, 165, 145, 176, 'Technique'), (205, 224, 202, 227, 'Skill'))
    r += heads(59, CRM, (133, 147, 133, 172, 'Stats'))
    r += [T((135, 14, 181, 23), part, W, 9, 'l', (136, 14, 188, 23)), T((135, 33, 187, 43), tech, col, 9, 'c', (134, 33, 188, 43)),
          T((205, 33, 226, 43), skill, col, 9, 'c', (199, 33, 228, 43), face='N'), T((138, 46, 182, 56), kind, SKY, 9, 'c', (134, 46, 188, 56))]
    r += [T((133, 71, 152, 80), 'Armor', W, 8, 'l', (134, 71, 154, 80), face='N'), T((174, 71, 192, 80), 'Power', W, 8, 'l', (175, 71, 196, 80), face='N'),
          T((133, 86, 152, 95), 'Charge', W, 8, 'l', (134, 86, 157, 95), face='N'), T((174, 86, 192, 95), 'Cooling', W, 8, 'l', (175, 86, 199, 95), face='N')]
    r += text_lines(132, 101, 9.4, info, W, 8.5, 242, (131, 101, 212, 138), face='A', how='right')
    r += [T(nx, name, W, 9, 'c', (35, 134, 95, 143), how=('ink', W, 130), edge=(60, 150, 190), stroke=.6)]
    r += tabs(155, (45, 56, 32, 70, 'Head'), (82, 99, 79, 101, 'R. Arm'), (112, 129, 109, 131, 'L. Arm'), (142, 159, 139, 161, 'Legs'))
    r += heads(166, CRM, (43, 72, 40, 76, 'Part Name'), (92, 123, 88, 127, 'Technique'), (146, 168, 146, 168, 'Skill'), (181, 196, 178, 199, 'Own'), size=8)
    for y, (p, t, s, c) in zip((193, 207), rows):
        r += [T((33, y, 79, y + 9), p, W, 9, 'l', (34, y, 82, y + 9), face='N', how='right'), T((82, y, 134, y + 9), t, c, 9, 'c', (84, y, 133, y + 9), face='N', edge=(0, 50, 130), stroke=.4),
              T((148, y, 168, y + 9), s, c, 9, 'c', (142, y, 175, y + 9), face='N', edge=(0, 50, 130), stroke=.4)]
    return r + back((142, 173, 'Sort'))


def parts_list(rows):
    r = []
    for y, (p, t, c) in zip((32, 47, 62, 77), rows):
        r += [T((140, y, 191, y + 12), p, W, 9, 'l', (142, y, 196, y + 12), face='N', how='col'),
              T((195, y, 245, y + 12), t, c, 9, 'c', (199, y, 243, y + 12), face='N', how='col')]
    return r


def album(name, rows, y, nx):
    r = [title(80, 'Meda-Album')]
    r += heads(5, CRM, (134, 169, 134, 172, 'Medarot Name'), (200, 213, 197, 216, 'Model'), (229, 242, 224, 243, 'Gender'))
    r += heads(24, CRM, (133, 158, 133, 162, 'Part Name'), (215, 224, 203, 236, 'Technique'))
    r += [T((135, 14, 181, 23), name, W, 9, 'l', (136, 14, 188, 23))] + parts_list(rows)
    r += tabs(155, (30, 70, 30, 71, 'Medarot'), (85, 96, 79, 101, 'Head'), (112, 129, 109, 131, 'R. Arm'), (142, 159, 139, 161, 'L. Arm'), (172, 189, 169, 191, 'Legs'))
    r += [T((196, 151, 224, 158), 'COMPLETE', W, 6.5, 'c', (196, 151, 224, 158), face='N')]
    r += heads(166, CRM, (53, 81, 54, 82, 'Name'), (96, 104, 92, 109, 'Head'), (117, 132, 114, 135, 'R. Arm'), (140, 155, 137, 158, 'L. Arm'),
               (162, 177, 160, 180, 'Legs'), (182, 197, 181, 202, 'Gender'))
    r += [T((48, y, nx, y + 9), name, W, 9, 'l', (51, y, 90, y + 9), face='N', edge=(30, 100, 215), stroke=.6, how='right')]
    return r + back()[:1] + [T((90, 286, 116, 296), 'Details', **BTN),
        T((139, 286, 174, 296), 'Medachange', (255, 225, 120), 8.5, 'c', (138, 286, 175, 296), face='N', edge=(235, 165, 70), stroke=.4)]


def buddy(medal, rows, force, medalia, names):
    r = [title(54, 'Buddies')]
    r += heads(5, CRM, (134, 170, 134, 166, 'Medal Type'), (199, 216, 197, 218, 'Level'), (229, 242, 224, 243, 'Gender'))
    r += heads(24, CRM, (133, 158, 133, 162, 'Part Name'), (215, 224, 203, 236, 'Technique'))
    r += [T((140, 13, 169, 23), medal, W, 9, 'l', (142, 13, 188, 23), how='right')] + parts_list(rows)
    r += heads(93, CRM, (133, 215, 133, 215, 'Medaforce / Medachange')) + heads(118, CRM, (133, 163, 133, 170, 'Medalia Name'))
    r += [T((134, 104, 186, 113), force, W, 9, 'l', (136, 104, 210, 113)), T((134, 129, 175, 138), medalia, W, 9, 'l', (136, 129, 230, 138))]
    r += tabs(155, (37, 62, 32, 70, 'Buddies'), (77, 102, 78, 102, 'Favorites'))
    r += [T((122, y, 174, y + 10), t, W, 9, 'l', (123, y, 188, y + 10), face='N') for y, t in zip((186, 211, 236, 261), ['No Buddy'] + names)]
    return r + back() + [T((114, 286, 147, 297), 'Favorite', how=('ink', [(255, 225, 40), (250, 180, 20), (200, 80, 0)], 110, 1), room=(113, 286, 148, 296), **BTN)]


def tiny(top, left, right):
    """technique plates of the battle screen"""
    P = lambda x, y, t, c: T((x, y, x + 26, y + 5), t, c, 6, 'c', (x, y, x + 26, y + 5), face='N', how=(28, 48, 62))
    return [P(184, 83, *top), P(146, 110, *left), P(221, 110, *right), P(184, 137, 'Biped', RD2)]


def names(p1, p2, e1, e2, *down):
    r = []
    for x, y, t in ((48, 231, p1), (48, 266, p2), (159, 231, e1), (159, 266, e2)):
        if t:
            r.append(T((x, y, 108 if x < 100 else 218, y + 7), t, YEL, 7.5, 'l', (x + 2, y, x + 56, y + 7), face='N', how=(62, 68, 80)))
    return r + [T((142, y, 219, y + 11), 'Function Ceased', (245, 80, 40), 10, 'c', (143, y, 218, y + 11), face='I', how=(18, 20, 26)) for y in down]


def plate(x, y, w, text):
    """name on the dark bar over an enemy"""
    return T((x, y, x + w, y + 5), text, W, 6.5, 'l', (x, y - 1, x + w + 12, y + 5), face='N', how=('ink', [W, (200, 200, 200), (160, 160, 160)], 150), edge=(50, 40, 40), stroke=.5)


def story(school, sx, name):
    return [T((34, 10, 115, 22), 'Story Mode', RED, 14, 'l', (36, 10, 112, 22), face='I', how='right'),
            T((44, 27, 113, 39), 'Match 1 Clear', YEL, 11, 'c', (42, 27, 112, 39), face='I', how='left'),
            T((226, 103, 250, 112), 'Progress', (215, 100, 20), 7, 'c', (226, 103, 249, 112), face='N', how='left'),
            T((111, 127, 122, 138), '', how='right'),
            T((sx[0], 126, sx[1], 136), school, (30, 130, 225), 9, 'l', (152, 126, 222, 136), face='N'),
            T((229, 126, 246, 136), 'Yr 1', (30, 130, 225), 8.5, 'c', (228, 126, 247, 136), face='N'),
            T((158, 138, 215, 149), name, W, 10, 'c', (150, 138, 224, 149))]


def medal(name, x0, x1):
    r = [T((13, 0, 71, 13), 'Medal Boost', RED, 12, 'l', (15, 0, 90, 13), face='I', how='right'), T((x0, 41, x1, 52), name, W, 10, 'c', (30, 41, 95, 52), how='row')]
    for y, t in zip((36, 57, 78, 100, 121), SKILLS):
        r.append(T((117, y, 137, y + 10), t, W, 7.5, 'r', (109, y, 137, y + 10), face='N', how=('ink', [W, (30, 90, 170), (90, 140, 200)], 130), edge=(15, 80, 165), stroke=.9))
    r += [T((55, y, 76, y + 10), t, W, 9, 'l', (56, y, 88, y + 10), face='I') for y, t in zip((189, 207, 225, 243, 261), SKILLS)]
    return r + back()


def options(name):
    r = [T((21, 2, 78, 14), 'Options', RED, 13, 'l', (22, 2, 90, 14), face='I', how='right')]
    r += [T((140, 38, 205, 47), 'Selected Medarotter', RED, 7.5, 'l', (141, 38, 204, 47), face='N', how='left')]
    r += [T((148, 51, 200, 61), name, W, 9, 'c', (143, 51, 203, 61), face='N')]
    r += count_rows(27, 75, (55, 71, 87, 103, 119, 135), ['Medarotter', 'Medalia'] + LIMBS)
    r += [T((172, 83, 237, 94), 'Match 1 Clear', (40, 130, 215), 9.5, 'r', (172, 83, 236, 94), face='I')]
    r += text_lines(41, 156, 8.7, ['Changes how strong enemies are in Robattles.', 'Enemies get stronger from Easy to Normal', 'to Hard.'], W, 8, 210, (40, 154, 168, 183), face='N')
    r += [T((29, 194, 85, 204), 'Robattle Difficulty', RED, 7.5, 'l', (30, 194, 85, 203), face='N', how='left'),
          T((29, 229, 77, 239), 'Robattle Controls', RED, 7.5, 'l', (30, 229, 85, 238), face='N', how='left')]
    for x0, x1, y, t in ((49, 77, 213, 'Hard'), (108, 143, 213, 'Normal'), (170, 206, 213, 'Easy'), (70, 88, 248, 'Normal'), (163, 182, 248, 'Simple')):
        r.append(T((x0, y, x1, y + 10), t, W, 9, 'c', (x0 - 8, y, x1 + 8, y + 10), face='I'))
    return r + back((87, 118, 'Switch'))


def anatomy(*b):
    return [T((x0, y, x1, y + 10), t, W, 9, al, (x0 - (4 if al == 'r' else 0), y, x1 + 2, y + 10), face='N', how='clear', edge=K, stroke=.8)
            for (x0, x1, y, al), t in zip(b, ['Head Part', 'Tinpet', 'R. Arm Part', 'L. Arm Part', 'Leg Part', 'Medal'])]


WHT = dict(colour=W, size=11, face='I')
SPEC = {
 '04_01': [T((19, 1, 83, 14), 'Mode Select', RED, 13, 'l', (20, 1, 95, 14), face='I', how='right'),
    T((140, 38, 205, 47), 'Selected Medarotter', RED, 7.5, 'l', (141, 38, 204, 47), face='N', how='left'), T((157, 51, 188, 61), 'Not selected', W, 9, room=(143, 51, 203, 61))]
    + count_rows(27, 75, (54, 71, 87, 103, 119, 135), ['Medarotter', 'Medalia'] + LIMBS)
    + [T((93, 174, 165, 193), 'Story', W, 17, 'c', face='I', edge=(80, 190, 255), stroke=.8), T((83, 207, 141, 223), 'Multiplayer', W, 12, 'c', (70, 207, 155, 223), face='I', edge=(60, 170, 220), stroke=.7),
       T((73, 232, 152, 248), 'Add-On Content', W, 12, 'c', (70, 232, 155, 248), face='I', edge=(60, 170, 220), stroke=.7),
       T((84, 257, 141, 273), 'Gallery', W, 12, 'c', (70, 257, 155, 273), face='I', edge=(60, 170, 220), stroke=.7),
       T((113, 286, 145, 296), 'Switch', **BTN), T((197, 286, 214, 296), 'OK', room=(194, 286, 216, 296), how='right', **BTN)],
 '04_02': [T((95, 31, 155, 47), 'Continue', **WHT), T((79, 61, 171, 77), 'Other Medarotter', **WHT), T((75, 91, 176, 107), 'Delete Save Data', **WHT), T((115, 117, 142, 127), 'Close', how='right', **BTN)],
 '02_01': anatomy((211, 243, 46, 'l'), (227, 273, 72, 'l'), (14, 52, 144, 'r'), (234, 273, 171, 'l'), (231, 270, 209, 'l'), (77, 103, 235, 'l')),
 '02_02': anatomy((214, 246, 45, 'l'), (230, 276, 71, 'l'), (28, 66, 140, 'r'), (239, 277, 169, 'l'), (236, 272, 209, 'l'), (81, 105, 233, 'l')),
 '07_02': [T((x0, y, x1, y + 10), t, W, 9, 'c', (c - 21, y, c + 21, y + 10), face='N', edge=(10, 60, 80), stroke=.6) for x0, x1, y, c, t in (
      (43, 67, 47, 55, 'Mail'), (80, 119, 51, 99, 'Setup'), (131, 170, 51, 150, 'Medal Boost'), (179, 210, 47, 194, 'Shop'),
      (36, 74, 102, 55, 'Meda-Album'), (88, 112, 107, 100, 'Buddies'), (131, 169, 107, 150, 'Missions'), (179, 211, 102, 195, 'Options'))]
    + [T((38, 131, 55, 141), 'Back', **BTN), T((101, 131, 157, 141), 'Next Robattle', (225, 60, 25), 9.5, 'c', (102, 131, 156, 141), face='I', how=(255, 252, 238)), T((195, 131, 212, 141), 'Info', **BTN)],
 'kabuto/07_03': story('Medaka Agri High', (157, 219), 'Minori Houjou'),
 'kuwagata/07_03': story('Teiou High', (166, 209), 'Megumi Kaidou'),
 'kabuto/08_01': setup('Meta-Missile', 'Missile', 'Shooting', BLU, 'Full Charge', ['A high-power missile. It is', 'slow, but it chases the', 'target for a long time.'], 'Metabee', (47, 133, 83, 143),
      [('Meta-Missile', 'Missile', 'Shooting', BLU), ('TR Head', 'Radar Sight', 'Support', ORG)]),
 'kuwagata/08_01': setup('Antenna', 'Radar Sight', 'Support', ORG, 'Single', ['Improves the accuracy of', 'the whole team.'], 'Rokusho', (43, 133, 88, 143),
      [('Antenna', 'Radar Sight', 'Support', ORG), ('TR Head', 'Radar Sight', 'Support', ORG)]),
 '08_02': [T((8, 0, 36, 22), 'Power', W, 10, 'l', (8, 7, 37, 21), face='B', how='right')],
 '09_01': [T((35, 5, 142, 14), 'Added: Charge Down Training', W, 8.5, 'l', (36, 5, 236, 14), face='A'), T((33, 25, 93, 35), 'Tournament Committee', W, 8.5, 'l', (34, 25, 154, 35), face='A')]
    + text_lines(12, 46, 9, ['Charge Down Training has', 'been added to the Training', 'Missions menu.', '', 'Learn how to use new parts and', 'what makes them special, and', 'become an even stronger', 'Medarotter!'], W, 8.5, 154, (11, 45, 132, 108), face='A')
    + tabs(155, (34, 67, 32, 70, 'News'))
    + [T((47, 177, 154, 187), 'Added: Charge Down Training', W, 8.5, 'l', (50, 177, 195, 187), face='A'), T((47, 191, 113, 201), 'Added: Scouting Training', W, 8.5, 'l', (50, 191, 195, 201), face='A')] + back(),
 '09_02': [T((28, 3, 71, 14), 'Missions', RED, 12, 'l', (29, 3, 100, 14), face='I', how='right'), T((14, 44, 77, 56), 'Training Missions', W, 11, 'l', (15, 44, 130, 56), face='I')]
    + text_lines(20, 72, 9.2, ['Missions for learning the basics of controlling', 'a Medarot. Clear the Robattle with the', 'given setup.'], W, 9, 236, (19, 72, 176, 109), face='A', how='right')
    + [T((76, 176, 175, 188), 'Challenge Missions', (200, 205, 220), 11, face='I'), T((66, 203, 185, 215), 'Medal Point Missions', **WHT), T((89, 231, 161, 243), 'Robattle Tower', **WHT), T((89, 257, 161, 271), 'Training Missions', colour=W, size=11, face='I', room=(70, 259, 180, 271))]
    + back(),
 '09_03': [T((28, 3, 64, 15), 'Shop', RED, 13, 'l', (29, 3, 90, 15), face='I', how='right'), T((19, 44, 97, 54), 'Parts Owned', (30, 140, 215), 9, 'l', (20, 44, 120, 54))]
    + count_rows(26, 66, (64, 80, 96, 112, 128), ['Medalia'] + LIMBS)
    + [T((92, y - 2, 157, y + 12), t, room=(80, y, 170, y + 12), **WHT) for y, t in ((174, 'Buy Parts'), (201, 'Buy Medalia'), (228, 'Medagacha'), (255, 'Sell Parts'))] + back(),
 'kabuto/10_01': medal('Kabuto', 44, 77),
 'kuwagata/10_01': medal('Kuwagata', 38, 80),
 'kabuto/11_01': album('Metabee', [('Meta-Missile', 'Missile', BLU), ('Meta-Revolver', 'Rifle', BLU), ('Meta-MG', 'Gatling', BLU), ('Ochitsuker', 'Biped', RD2)], 193, 77),
 'kuwagata/11_01': album('Rokusho', [('Antenna', 'Radar Sight', ORG), ('Chanbara Sword', 'Sword', RD2), ('Piko Hammer', 'Hammer', RD2), ('Tatacker', 'Biped', RD2)], 207, 84),
 'kabuto/12_01': options('Minori Houjou'),
 'kuwagata/12_01': options('Megumi Kaidou'),
 'kabuto/13_01': buddy('Lion', [('Cheer Head', 'Disrupt Clear', GRN), ('Pompom Shot', 'Tornado', BLU), ('Pompom Gun', 'Gatling', BLU), ('High Jumper', 'Biped', RD2)], 'Rock Crusher', 'Head Protect+',
      ['Mizuho Tanigawa', '\u2020Shikkoku no Yami\u2020', 'Asumi Naruko']),
 'kuwagata/13_01': buddy('Dragon', [('Elegance Hair', 'Cycle Boost', ORG), ('Buster Racket', 'Hammer', RD2), ('Pressure Ball', 'Gatling', BLU), ('Noble Shoes', 'Biped', RD2)], 'Genocide', 'Legs Protect+',
      ['Toki Asou', 'Sayuri Kunishiro', 'Kiyomi Shigeno']),
 'kabuto/14_02': [plate(91, 23, 27, '\u2020Shikkoku no Yami\u2020'), T((106, 33, 126, 42), 'Beam', (150, 235, 255), 8, 'c', how=('ink', [(110, 190, 215), (170, 230, 240)], 130), edge=(40, 90, 110), stroke=.5)]
    + tiny(('Missile', SKY), ('Gatling', SKY), ('Rifle', SKY)) + names('Minori', 'Mizuho', '\u2020Shikkoku no Yami\u2020', 'Asumi'),
 'kuwagata/14_02': [plate(110, 12, 14, 'Sayuri'), plate(183, 10, 10, 'Toki'), T((195, 21, 227, 30), 'Gatling', (150, 235, 255), 8, 'c', how=('ink', [(110, 190, 215), (170, 230, 240)], 130), edge=(40, 90, 110), stroke=.5)]
    + tiny(('Radar Sight', ORG), ('Hammer', RD2), ('Sword', RD2)) + names('Megumi', 'Toki', 'Sayuri', 'Kiyomi'),
 '15_01': [T((32, 8, 90, 21), 'Multiplayer', RED, 13, 'l', (32, 8, 103, 21), face='I', how='left'), T((119, 5, 165, 14), 'Player Name', W, 8.5, 'l', (121, 5, 180, 14), edge=(205, 60, 0), stroke=.7, how='right'),
    T((123, 15, 159, 24), 'Rocket', W, 9, 'l', (125, 15, 200, 24))]
    + [T((28, y, 80, y + 9), t, SKY, 9, 'l', (29, y, 150, y + 9), face='B', how='right' if y < 60 else 'left') for y, t in ((49, 'Versus'), (69, 'Co-op Robattle'), (89, 'Parts Transfer'), (109, 'Change Name'))]
    + [T((38, y, x, y + 9), t, YEL, 8.5, 'l', (39, y, 226, y + 9), face='N', how='left') for y, x, t in ((59, 216, 'Battle over the Internet or local wireless.'), (79, 216, 'Help out in a Robattle using infrared.'),
       (99, 214, 'Exchange parts using infrared.'), (119, 128, 'Change your player name.'))]
    + [T((44, y, 97, y + 10), t, W, 9.5, 'l', (45, y, 180, y + 10)) for y, t in ((176, 'Versus'), (204, 'Co-op Robattle'), (231, 'Parts Transfer'), (259, 'Change Name'))] + back(),
 '21_01': [T((5, 34, 75, 44), 'Ogre Maxim Gauge', W, 9, 'l', (6, 34, 76, 44), face='N', how=('ink', [W, K, (128, 128, 128)], 170), edge=K, stroke=1),
    T((181, 34, 242, 44), 'Medaforce Gauge', W, 9, 'r', (178, 34, 241, 44), face='N', how=('ink', [W, K, (128, 128, 128)], 170), edge=K, stroke=1),
    T((22, 98, 109, 123), '', how=(232, 236, 242)), T((143, 98, 228, 123), '', how=(232, 236, 242)),
    T((25, 100, 57, 110), 'Touch to use', K, 9, 'l', (25, 100, 63, 110), how=None, face='N'), T((25, 100, 57, 110), 'Ogre Maxim', (225, 40, 40), 9, 'l', (66, 100, 107, 110), how=None, face='N'),
    T((25, 111, 57, 121), 'Can be used only once', K, 9, 'l', (25, 111, 107, 121), how=None, face='N'),
    T((145, 100, 57, 110), 'Touch at 100% to use', K, 9, 'l', (146, 100, 226, 110), how=None, face='N'), T((145, 111, 57, 121), 'Medaforce', (40, 130, 215), 9, 'l', (146, 111, 226, 121), how=None, face='N')],
 '21_02': names('Minori', 'Mizuho', 'Sayuri', 'Kiyomi', 279),
 '21_03': [T((58, 105, 192, 136), 'Fusillade', ((250, 60, 20), (255, 215, 60)), 27, 'c', (60, 105, 190, 136), face='I', how=('ink', [(230, 60, 20), (250, 200, 60), (150, 30, 30), (255, 240, 200), (200, 90, 90)], 190, 2), edge=(150, 20, 20), stroke=1.6)]
    + names('Minori', 'Mizuho', 'Riko', 'Sakura', 244),
 '21_04': [plate(101, 9, 14, 'Sakura'), plate(176, 10, 14, 'Mizuho')] + tiny(('Missile', SKY), ('Gatling', SKY), ('Rifle', SKY)) + names('Minori', 'Mizuho', '', 'Sakura', 244),
 '21_05': [T((47, 168, 204, 179), 'Enter the Hyper Finish Command!', W, 11, 'c', (48, 168, 203, 179), face='I')],
}


def spec(ver, name):
    n = '21' + name[3:] if name.startswith('021_') else name
    return SPEC.get(ver + '/' + n) or SPEC.get(n)


def redraw(im, items):
    a = np.asarray(im if im.getextrema()[3][0] < 255 else im.convert('RGB')).astype(float).copy()
    for box, *_, how, _o in items:
        wipe(a, box, how)
    for _, text, colour, size, align, room, _h, o in items:
        if text:
            write(a, room, text, colour, size, align, **o)
    return Image.fromarray(a.clip(0, 255).round().astype(np.uint8)).convert('RGBA')


def apply(inner, ver):
    """redraw the pictures inside the unpacked texture archive; returns how many"""
    n = 0
    for f in inner['JPN_ja_texture.arc'].files:
        s = spec(ver, f[1].rsplit('/', 1)[-1][:-6])
        if s:
            f[2] = encode(f[2], redraw(decode(f[2]), s))
            n += 1
    return n


if __name__ == '__main__':
    import manual
    out, only = sys.argv[1], sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    for ver in manual.VERSIONS:
        for f in manual.load(ver)[1]['JPN_ja_texture.arc'].files:
            k = f[1].rsplit('/', 1)[-1][:-6]
            if spec(ver, k) and (not only or k in only) and not (ver == 'kuwagata' and ver + '/' + k not in SPEC and k != '02_02'):
                old = decode(f[2])
                new = decode(encode(f[2], redraw(old, spec(ver, k))))
                s = Image.new('RGBA', (old.width * 2 + 4, old.height), (90, 120, 90, 255))
                s.alpha_composite(old)
                s.alpha_composite(new, (old.width + 4, 0))
                s.resize((s.width * 4, s.height * 4), Image.LANCZOS).save(os.path.join(out, '%s_%s.png' % (ver, k)))
