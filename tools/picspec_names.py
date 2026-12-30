"""picspec_names.py - name lists in pictures, taken from the glossary. The Japanese order of each list is in
work/glossary/picnames.json and in the part name table. Pick_* are developer placeholders and stay."""
import difflib, json, os, re, unicodedata
import text, pics
from names import tables
from terms import norm
from picspec import grid, box

ORDER = json.load(open(os.path.join(text.ROOT, 'work/glossary/picnames.json'), encoding='utf-8'))
_BY = {}
for k, v in tables().items():
    _BY.setdefault(norm(unicodedata.normalize('NFKC', k)), []).extend(v)


def en(jp, cats, short=False):
    k = norm(unicodedata.normalize('NFKC', jp))
    c = _BY.get(k) or _BY.get(k.replace('高校', '')) or _BY.get(k.replace('女子高校', '女子高'))
    if not c:
        k = difflib.get_close_matches(k, [n for n, v in _BY.items() if v[0][0] in cats], 1, .7)[0]   # spelling slips in the picture
        c = _BY[k]
    c = sorted(c, key=lambda y: cats.index(y[0]) if y[0] in cats else 9)[0]
    return short and c[2].get('short') or c[1]


def lst(key, cats, short=False):
    return [None if j == '-' else en(j, cats, short) for j in ORDER[key].split()]


# parts: the table rows from 2 on, 16 px per line; file 3 repeats rows 128-135 at 24 px
_t = text.load('IdxRes_PartName_SettingSort')
for c, n in enumerate(('Hd', 'RA', 'LA', 'Lg')):
    p = [en(r[0], ('parts',)) if r[0].strip() else None for r in _t.text[c]][2:]
    a, lo = 'Letter_PartsName_' + n, 0
    for i in range(4):
        im = pics.load(a + str(i))
        pitch = 24 if i == 3 else 16
        k = im.height // pitch
        grid(a + str(i), pitch, p[126:126 + 8] if i == 3 else (p[lo:lo + k] + [None] * k)[:k], align='l', room=(0, 80), size=12)
        lo += k

_m = lst('medarot', ('medarots',))
for i, (lo, n, p) in enumerate(((0, 64, 16), (64, 64, 16), (128, 36, 16), (164, 8, 24))):
    grid('Letter_MedarotName%d' % i, p, _m[lo:lo + n], align='l', room=(0, 80), size=12)

_q = lst('technique', ('weapons',))
for i in (0, 2):
    grid('Letter_Technique%d' % i, 24, _q[:42], room=(0, 80), size=13)
    grid('Letter_Technique%d' % (i + 1), 24, _q[42:], room=(0, 80), size=13)
grid('Letter_HUDfont', 8, lst('technique', ('weapons',), True), room=(0, 48), size=8)

_a = lst('medalia', ('medalia',))
for i in (0, 1):
    n = 'Letter_Medalia%d' % i
    W = 92 if i else 79                                  # Check Opponents draws 80 px of sheet 0
    red = [t.startswith('All ') for t in _a]
    grid(n, 24, [None if r else t for t, r in zip(_a, red)], align='l', room=(1, W), size=13)
    for k, (t, r) in enumerate(zip(_a, red)):
        if r:                                            # the first character is red
            y = k * 24
            box(n, [(16, y, 100, y + 24, t[4:], dict(align='l', room=(22, y, W, y + 24), size=13)),
                    (0, y, 16, y + 24, 'All', dict(align='l', room=(1, y, 21, y + 24), size=13, fill=(236, 40, 56)))])

grid('Letter_MedaForce0', 24, lst('medaforce', ('medaforces',)), room=(0, 80), size=13)
_n = lst('medal', ('medals',))
grid('Letter_MedalName0', 24, _n, align='l', fnt='ital', room=(1, 68), size=13)
grid('MedalStr_U_MedaName', 16, _n, room=(4, 116))

_g = [en(x, ('characters',)) for x in ORDER['girls'].split('|')]
grid('Letter_ChrName', 16, _g, room=(0, 96))
grid('ChrSel_Name', 16, _g, room=(0, 96))
grid('MyDataU_ChrNAme', 16, ['Not selected'] + _g, align='l', room=(5, 104))
grid('MainMenu_U_ChrName', 24, _g, room=(0, 128), size=18)
box('MainMenu_U_PlayerName', [(0, 34, 128, 62, _g[0])])
_s = lst('school', ('schools',))
grid('Letter_SclName', 16, _s, room=(0, 120))
box('Letter_SclName', [(32, 176, 52, 192, 'Yr', dict(align='l', room=(33, 176, 52, 192)))])
grid('ChrSel_U_SclName', 16, _s, room=(0, 104))
grid('INRobtlU_SclN', 24, _s[:10], room=(13, 163), fnt='ital', size=18)
