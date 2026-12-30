#!/usr/bin/env python3
"""cells.py - layout cells widened for the English labels (tools/bjae.py explains the format).

Every cell whose border cuts through an English label grows to the end of the label. The part that was visible
stays where it was; ALIGN 'c' keeps the middle of the cell in place instead. SKIP: cells that are fine as they are.
Keys: (picture, x, y, w, h) of the original cell, or the picture alone.
"""
import bjae

ALIGN = {('Common_Letter2', 0, 80, 56, 24): 'c', ('SU_Index', 0, 48, 24, 16): 'c'}
SKIP = {'MedalStr_U_Rankuptxt',                          # one word in two halves that fly in and meet
        'MedalStrL_Letter', 'MedalStrL_Txt_mpt', 'MyDataU_Deco', 'Common_NumberA',      # neighbours touch, cells are right
        ('Common_Letter2', 0, 32, 32, 16),               # hidden below a window
        ('MissionU_TextPt', 152, 0, 32, 16), ('MyDataU_Text', 0, 32, 32, 16), ('MyDataU_Text', 0, 48, 32, 16),
        ('MyDataU_Text', 32, 32, 96, 16), ('MyDataU_Text', 32, 48, 96, 16)}
SET = {                  # (picture, x, y, w, h) or (layout, picture, x, y, w, h): (x, y, w, h, dx, dy)
    ('SU_Index', 0, 16, 40, 16): (0, 16, 40, 16, -12, 0), ('SU_Index', 0, 16, 32, 16): (0, 16, 40, 16, -8, 0),       # Model
    ('SU_Index', 0, 32, 32, 16): (0, 32, 44, 16, -16, 0), ('SU_Index', 0, 32, 40, 16): (0, 32, 44, 16, -16, 0),
    ('SU_Index', 0, 32, 38, 16): (0, 32, 44, 16, -16, 0),   # Gender: clear of the edge
    ('MyDataU_Deco', 464, 34, 32, 14): (448, 34, 58, 14, -3, 0),
    ('Letter_Medalia0', 0, 0, 80, 24): (0, 0, 96, 24, 8, 0), ('Pick_Medalia0', 0, 0, 80, 24): (0, 0, 96, 24, 8, 0),
    ('INRobottleU_General', 'SU_Index', 0, 240, 32, 16): (0, 240, 32, 16, -6, 0),
    ('SettingGeneral_U', 'SU_Index', 0, 240, 32, 16): (0, 240, 32, 16, -6, 0),                              # Level | Gender
    # Medal Boost: long skill names; the list, the question ("Rank up" + name) and the splash
    ('MedalStr_L_Main', 'MedalStrL_Letter', 24, 0, 32, 16): (0, 200, 64, 16, 7, 0),
    ('MedalStr_L_Main', 'MedalStrL_Letter', 24, 32, 32, 16): (0, 218, 64, 16, 7, 0),
    ('MedalStr_L_Main', 'MedalStrL_Letter', 24, 48, 32, 16): (0, 236, 64, 16, 7, 0),
    ('MedalStrL_Dlg1', 'MedalStrL_Txt_mpt', 0, 32, 176, 16): (0, 32, 176, 16, -44, 0),
    **{('MedalStr_U_Rankuptxt', 0, 96 + 48 * i, 96, 48): (0, 96 + 48 * i, 160, 48, 0, 0) for i in range(5)},
    **{('MedalStr_U_Rankuptxt', 96, 96 + 48 * i, 96, 48): (176, 100 + 48 * i, 8, 8, 0, 0) for i in range(5)},   # empty in the original too
    ('MissionU_MedalMission', 'MissionU_ResultTxt', 256, 120, 48, 16): (152, 0, 80, 16, 16, 0),                 # 10 Rounds Left
    ('MissionU_MedalResult', 'MissionU_ResultTxt', 160, 120, 80, 16): (160, 120, 80, 16, -102, 0),              # Round 1 Defeat
    ('MissionU_MedalResult', 'MissionU_ResultTxt', 32, 112, 56, 32): (32, 112, 56, 32, -52, 0),
    ('MissionU_MedalResult', 'MissionU_ResultTxt', 112, 112, 56, 32): (112, 112, 56, 32, -52, 0),
}
# (layout, picture, x, y, w, h, centre x, centre y): (dx, dy) for one cell of several with the same source
MOVE = {('MissionU_MedalMission', 'MissionU_TextPt', 80, 112, 40, 16, x, y): (-72 - x, 0) for x, y in ((-100, -88), (-86, -50), (-97, -13), (-110, 24))}
MOVE.update({('MissionU_MedalMission', 'MissionU_TextPt', 40, 0, 48, 16, x, y): (-31 - x, 0) for x, y in ((-64, -87), (-50, -49), (-61, -12), (-74, 25))})
MOVE.update({('MissionU_MedalMission', 'MissionU_TextPt', *k): (dx, 0) for k, dx in                       # one left edge for the four labels
             (((0, 0, 40, 16, -141, 25), 3), ((0, 48, 88, 16, -116, -87), 2))})
# the question of Medal Boost: opening mark, name and closing mark behind "Rank up" (words of different width)
NAME = [(0, 44), (44, 32), (76, 40), (116, 32), (148, 28)]
_new = None


def grown(m, x, y, w, h, bad):
    """the cell enlarged sideways until the ink ends"""
    H, W = m.shape
    a, b = x, x + w
    row = m[max(y, 0):y + h].any(0)
    if 'right' in bad:
        gap = 0
        while b < W and gap < 3:                         # letters are up to 2 pixels apart, words up to 5
            gap = 0 if row[b] else gap + 1
            b += 1
        b -= gap - 1 if gap else 0
    if 'left' in bad:
        gap = 0
        while a > 0 and gap < 3:
            gap = 0 if row[a - 1] else gap + 1
            a -= 1
        a += gap - 1 if gap else 0
    return a, y, b - a + (b - a - w) % 2, h


def changes():
    global _new
    if _new is None:
        _new = {}
        for t, x, y, w, h, bad, at in bjae.audit():
            k = (t, x, y, w, h)
            if k in SKIP or t in SKIP or k in SET or not ({'left', 'right'} & set(bad)):
                continue
            m = bjae.ink(t, True)
            n = grown(m, x, y, w, h, bad)
            keep = (n[0] + n[2] // 2) - (x + w // 2)     # every pixel stays where it was
            _new[k] = (*n, 0 if ALIGN.get(k, ALIGN.get(t)) == 'c' else keep, 0)
        _new.update(SET)
    return _new


def middle(k):
    """button labels start at the left of their cell: move them to where the middle of the Japanese label was"""
    t, x, y, w, h = k
    a, b = (bjae.np.flatnonzero(bjae.ink(t, en)[y:y + h, x:x + w].any(0)) for en in (True, False))
    return round((b[0] + b[-1] - a[0] - a[-1]) / 2) if len(a) and len(b) else 0


def layout(name):
    l = bjae.load(name)
    new = changes()
    for i, g in enumerate(l.groups):
        for c in g:
            k = (l.tex[c[0]][:-4], *c[1:5])
            n = new.get((name, *k)) or new.get(k)
            m = MOVE.get((name, *k, *c[5:7]), (0, 0))
            if k[0] == 'CommonL_Letter_Button':
                m = (max(0, middle(k)), 0)
            if name == 'INRobottleU_Intro' and k[0] == 'SU_AbilityRuby':     # Flat, Sand ... on top of the dim words, which are centred
                a = bjae.np.flatnonzero(bjae.ink(k[0], True)[k[2]:k[2] + k[4], k[1]:k[1] + k[3]].any(0))
                m = (round((k[3] - 1 - a[0] - a[-1]) / 2), 0)
            if name == 'MedalStrL_Dlg1' and 28 <= i <= 32:
                x, w = NAME[i - 28]
                if k[0] == 'MedalStrL_Txt_mpt':
                    n, m = (x, 16, w, 16, 0, 0), (60 - 13 + w // 2, -3)
                else:
                    m = (60, 0) if k[1] == 24 else (66 + w - 32, 0)
            if n:
                c[1:5] = n[:4]; c[5] += n[4]; c[6] += n[5]
            c[5] += m[0]; c[6] += m[1]
    return l


def files():
    """changed layout files: name -> bytes"""
    r = {}
    for n in bjae.names():
        d = layout(n).build()
        if d != open(bjae.os.path.join(bjae.DEC, n + '.bjae'), 'rb').read():
            r[n + '.bjae'] = d
    return r
