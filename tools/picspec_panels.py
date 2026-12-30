"""picspec_panels.py - tabs, index rows, headings, buttons, My Data, medal boost, missions, keyboard, name lists."""
from PIL import Image, ImageDraw
import pics
from picspec import seg, box, grid


class Clean(Image.Image):
    """a cleaned copy of a texture, made only when it is drawn: fn(image) removes the old text"""

    def __init__(self, name, fn):
        super().__init__()
        self.name, self.fn = name, fn

    def convert(self, *a, **k):
        im = pics.load(self.name)
        self.fn(im)
        return im


def _bright(box):
    """rows of a box filled with their brightest pixel: light ground under darker letters"""
    def fn(im):
        for y in range(box[1], box[3]):
            c = max((im.getpixel((x, y)) for x in range(box[0], box[2])), key=lambda v: sum(v))
            im.paste(c, (box[0], y, box[2], y + 1))
    return fn


def empty(name, *areas):
    box(name, [a + ('', dict(erase=(255, 255, 255, 0), fill=(0, 0, 0), edge=None)) for a in areas])


def tbox(name, items, **st):
    """box on a transparent ground; the whole region is emptied first, so that no faint rim of the old letters stays"""
    empty(name, *[tuple(i[:4]) for i in items])
    box(name, items, **st)


ROW = dict(erase='row', edge=None)
SKILL = ['Shooting', 'Melee', 'Support', 'Repair', 'Trap']
LEGS = ['Biped', 'Multileg', 'Wheeled', 'Tank', 'Hover', 'Flying', 'Diving']
MISSIONS = ['Challenge Missions', 'Medal Point Missions', 'Robattle Tower', 'Training Missions']

# ---- tabs of the lower screen ------------------------------------------------------------------------------
_ON = dict(fnt='ital', size=15, fill=(255, 238, 0), edge=(150, 88, 0))
_OFF = dict(fnt='ital', size=12, fill=(255, 226, 20), edge=(196, 140, 60))


def tabs(name, labels, rows, heads=(), only=False, ink=(255, 255, 175)):
    """rows: (y, number of the open tab); heads: per row a list of (x0, x1, text, align)"""
    def fn(im):                                          # the line under the text shows the bare tab
        for y, on in rows:
            for i in range(len(labels)):
                x = 48 * i + (32 if i > on else 0)
                a, b, top, n, m = (8, 73, 10, 3, 1) if i == on else (4, 43, 12, 2, 2)
                if only and i != on:
                    continue
                for j in range(top - n, 22):
                    k = m if j < top else 0
                    im.paste(im.crop((x + a + k, y + 22, x + b - k, y + 23)), (x + a + k, y + j))

    out, bare = [], Clean(name, fn)
    for r, (y, on) in enumerate(rows):
        for i, t in enumerate(labels):
            x = 48 * i + (32 if i > on else 0)
            if i == on:
                out.append((x + 8, y + 7, x + 73, y + 22, t, dict(_ON, erase=bare)))
            elif not only:
                out.append((x + 4, y + 10, x + 43, y + 22, t, dict(_OFF, erase=bare, room=(x + 6, y + 10, x + 43, y + 22))))
        for x0, x1, t, al in (heads[r] if r < len(heads) else ()):
            out.append((x0, y + 25, x1, y + 38, t, dict(ROW, fnt='sans', size=12, align=al, fill=ink)))
    box(name, out)


_PARTS = ['Head', 'R. Arm', 'L. Arm', 'Legs']
_MED = [(45, 91, 'Medarot', 'l'), (106, 134, 'Head', 'c'), (145, 175, 'R. Arm', 'c'), (181, 211, 'L. Arm', 'c'), (216, 245, 'Legs', 'c'), (248, 279, 'Gender', 'c')]
_TEC = [(28, 80, 'Part Name', 'l'), (108, 160, 'Technique', 'l'), (193, 229, 'Skill', 'l')]
_OWN = _TEC + [(248, 278, 'Own', 'c')]
_SHOP = [(28, 80, 'Part Name', 'l'), (122, 176, 'Technique', 'l'), (199, 231, 'Gender', 'c'), (247, 275, 'Price', 'c')]
_R5 = [(40 * i, i) for i in range(5)]
_COM = [(0, 0), (80, 1), (120, 2), (160, 3), (200, 4)]
tabs('COML_TabIndex', ['Medarot'] + _PARTS, _COM, [_MED] + [_TEC] * 4, only=True)
tabs('MAlbumL_TabIndex', ['Medarot'] + _PARTS, _COM, [_MED] + [_TEC] * 4, ink=(255, 255, 255))
tabs('SettingL_TabIndex0', ['Medalia'] + _PARTS, _R5, [[(24, 81, 'Medalia', 'l')]] + [_OWN] * 4)
tabs('SettingL_TabIndexFirst', _PARTS, _R5[:4], [_OWN] * 4)
tabs('ShopL_TabIndex0', _PARTS, _R5[:4], [_SHOP] * 4)
tabs('ShopValueL_TabIndex', ['Medalia'], [(0, 0)], [[(28, 80, 'Part Name', 'l'), (247, 275, 'Price', 'c')]])
tabs('PresetL_TabIndex', ['Preset'], [(0, 0)])
tabs('PresetL_TabIndex_Gender', ['Male', 'Female'], _R5[:2])
tabs('BuddyL_TabIndex', ['Buddies', 'Favorites'], _R5[:2])
tabs('MailL_TabIndex', ['News', 'Buddies'], [(0, 0), (40, 1)])
tabs('MailL_TabIndex', ['News'], [(80, 0)])
_BLUE = dict(erase='right', fnt='round', size=14, fill=[(30, 80, 240), (10, 20, 150)], edge=(236, 240, 250))
box('MAlbumL_TabIndexFirst', [(48 * i + (20 if i == 4 else 25), 40 * i + 3, 48 * i + 77, 40 * i + 18, t, dict(_BLUE, room=(48 * i + 25, 40 * i + 3, 48 * i + 77, 40 * i + 18))) for i, t in enumerate(['Set', 'Medal'] + _PARTS)])
box('RankingL_TabIndex', [(26, 3, 76, 18, 'Ranking', _BLUE)])

# ---- index rows of lists -----------------------------------------------------------------------------------
_T, _S = dict(ROW, fnt='round', size=14, align='l'), dict(ROW, fnt='sans', size=10, fill=(255, 208, 0), edge=(118, 96, 40), stroke=.6)
_li = []
for _i, (_w, _t) in enumerate([(94, 'Medal List'), (131, 'Head Parts List'), (143, 'Right Arm Parts List'), (155, 'Left Arm Parts List'),
                               (143, 'Leg Parts List'), (107, 'Medalia List')]):
    _y = 40 * _i
    _li.append((21, _y + 5, _w, _y + 18, _t, _T))
    if _i == 0:
        _c = [(7, 47, 'Medal', 'l'), (86, 118, 'Nature', 'l'), (152, 176, 'Level', 'l'), (208, 234, 'Eq.', 'c')]
    elif _i == 5:
        _c = [(7, 53, 'Medalia', 'l'), (86, 111, 'Effect', 'l'), (222, 276, 'Eq. / Own', 'c')]
    else:
        _c = [(6, 46, 'Part Name', 'l'), (86, 140, 'Leg Type', 'l')] if _i == 4 else [(6, 46, 'Part Name', 'l'), (86, 111, 'Skill', 'l'), (129, 147, 'Tech', 'l')]
        _c += [(207, 235, 'Gender', 'c'), (237, 280, 'Eq. / Own', 'c')]
    _li += [(a, _y + 20, b, _y + 30, t, dict(_S, align=al, room=(a, _y + 18, b, _y + 32))) for a, b, t, al in _c]
box('SettingL_ListIndex', _li)

_li = []
for _i, _t in enumerate(['Medal', 'Head Part', 'R. Arm Part', 'L. Arm Part', 'Leg Part']):
    _c = [(4, 88, _t, 'l')]
    if _i == 0:
        _c += [(93, 131, 'Nature', 'l'), (210, 264, 'Total LV', 'c')]
    elif _i == 4:
        _c += [(93, 154, 'Leg Type', 'l'), (230, 267, 'Armor', 'c')]
    else:
        _c += [(93, 121, 'Skill', 'l'), (156, 176, 'Tech', 'l'), (234, 268, 'Armor', 'c')]
    _li += [(a, 16 * _i + 5, b, 16 * _i + 16, t, dict(ROW, fnt='bold', size=11, align=al, fill=(255, 255, 255), room=(a, 16 * _i + 3, b, 16 * _i + 17))) for a, b, t, al in _c]
box('SettingL_PartsIndex', _li)

grid('SU_AbilityRuby', 24, ['Power', 'Armor', 'Charge', 'Cool', 'Move', 'Flat', 'Sand', 'Water', 'Ice', 'Uses', 'Charge Time', 'Dash'], fnt='tight', size=14, align='l')
tbox('SU_Index', [(x, 16 * i, y, 16 * i + 13, t, dict(fnt='sans', size=12, align='l', edge=None, fill=(125, 240, 250) if t == 'Critical' else (255, 255, 204), room=(x, max(0, 16 * i - 2), y, 16 * i + (13 if i else 12)), tight=False))
     for x, y, c in [(0, 63, ['Part Name', 'Model', 'Gender', 'Technique', 'Skill', 'Stats', 'Leg Type', 'Leg Aptitude', 'Terrain', 'Medaforce', 'Medalia', 'Medal EXP',
                              'To Next Lv', 'Medal Type', 'Nature', 'Level']), (64, 136, ['Critical', 'Awakened', 'Details', 'Medarot', '/ Medachange'])] for i, t in enumerate(c)])
seg('SU_IndexLeg', [None, 'F', 'S', 'W', 'I'], 1, 1, fnt='bold', size=14)
box('CommonL_MissionList', [(12, 11, 53, 23, 'Mission', dict(ROW, fnt='round', size=13, align='l'))])

# ---- headings of the upper screen --------------------------------------------------------------------------
_HB = dict(erase='row', fnt='ital', size=16, align='l', fill=[(240, 90, 30), (225, 60, 10)], edge=(255, 255, 255))   # wide band
_HS = dict(erase='row', fnt='ital', size=16, align='l', fill=[(240, 90, 40), (228, 58, 10)], edge=(255, 255, 255), stroke=1.4)


def small(name, items):
    box(name, [(x0, y + 5, x1, y + 25, t, dict(_HS, room=(x0, y + 5, x1, y + 23))) for x0, x1, y, t in items])


def big(name, items):
    box(name, [(x0, y + 5, x1, y + 22, t, dict(_HB, room=(x0, y + 5, x1, y + 21))) for x0, x1, y, t in items])


small('MissonU_letter2', [(41, 189, 0, MISSIONS[0]), (41, 219, 56, MISSIONS[1]), (41, 189, 112, MISSIONS[2]), (41, 189, 168, MISSIONS[3])])
big('MissonU_Letter', [(45, 170, 0, 'Missions')])
big('COMU_letter', [(43, 186, 0, 'Network Versus'), (43, 186, 56, 'Friend Versus')])
small('COMU_letter', [(43, 206, 112, "Join a Friend's Game"), (43, 206, 168, 'Invite a Friend to Play')])
big('Shop_U_letter', [(44, 170, 0, 'Shop'), (44, 170, 56, 'Buy Parts'), (44, 170, 112, 'Buy Medalia'), (44, 170, 168, 'Sell Parts')])
small('Setting_U_letter', [(41, 180, 0, 'Setup')])
small('Buddy_U_letter', [(39, 180, 0, 'Buddies')])
small('MAlbumU_letter', [(41, 180, 0, 'Meda-Album')])
small('MainMenuL_letter', [(143, 184, 0, 'Info')])
small('ExpertU_letter', [(39, 200, 0, 'Select Difficulty')])
_TS = dict(_HS, size=12, stroke=1.2)
box('MyDataL_TextS', [(8, 7, 96, 23, 'Robattle Difficulty', dict(_TS, room=(8, 5, 96, 21))), (8, 39, 96, 55, 'Robattle Controls', dict(_TS, room=(8, 37, 96, 53)))])
box('MedalStr_U_Main', [(22, 0, 150, 20, 'Medal Boost', _HB)])
box('ChrMake_Text', [(46, 5, 184, 21, 'Enter Player Name', _HB)])

# ---- My Data -----------------------------------------------------------------------------------------------
_G = dict(erase='row', fill=(250, 250, 250), edge=(130, 130, 130), fnt='round')
box('MyDataL_Guide', [(16, 66, 84, 79, 'Robattle Difficulty', dict(_G, size=11, align='l', room=(16, 66, 120, 79))), (16, 106, 74, 119, 'Robattle Controls', dict(_G, size=11, align='l', room=(16, 106, 120, 119))),
     (16, 146, 75, 159, 'System Voice', dict(_G, size=11, align='l', room=(16, 146, 120, 159))), (42, 85, 82, 101, 'Hard', _G), (132, 85, 180, 101, 'Normal', _G), (230, 85, 278, 101, 'Easy', _G),
     (64, 125, 106, 141, 'Normal', _G), (209, 125, 262, 141, 'Simple', _G), (69, 162, 252, 183, '', _G)])
_L = dict(fnt='ital', align='l')
_O = dict(_L, fill=(238, 68, 0), edge=None)


def _expert(im):
    im.paste((0, 0, 0, 0), (172, 5, 187, 18))
    im.paste((0, 0, 0, 0), (211, 5, 224, 18))
    pics.wipe(im, (187, 5, 211, 17), 'col')


tbox('MyDataU_Text', [(0, 16 * i, x, 16 * i + 16, t, _L) for i, x, t in [(0, 90, 'Medarotter'), (1, 90, 'Medalia'), (2, 31, 'Head'), (3, 32, 'R. Arm'), (4, 32, 'L. Arm'),
     (5, 32, 'Legs'), (6, 90, 'Story'), (7, 88, 'Co-op Robattle'), (8, 100, 'Local Versus'), (9, 106, 'Internet Versus'), (10, 30, 'Total'), (11, 17, 'pcs')]] +
    [(33, 46, 124, 66, 'Options', dict(_O, size=16, room=(33, 49, 124, 66), tight=False)), (128, 46, 224, 66, 'Mode Select', dict(_O, size=16, room=(128, 49, 224, 66), tight=False)),
     (0, 208, 112, 222, 'Selected Medarotter', dict(_L, room=(1, 208, 97, 222))),
     (0, 258, 170, 279, 'Spare Parts', dict(_L, fnt='round', size=16)), (0, 282, 190, 303, 'Parts will be sold.', dict(_L, fnt='round', size=16)), (0, 312, 130, 328, 'Parts owned', dict(fnt='round', align='l')),
     (186, 306, 206, 326, 'pcs', dict(fnt='ital')),
     (173, 3, 224, 18, 'EXPERT', dict(erase=Clean('MyDataU_Text', _expert), fnt='ital', size=14, room=(175, 3, 221, 18), fill=[(255, 60, 60), (230, 10, 20)], edge=(255, 255, 255), stroke=1.4, glow=((20, 130, 20), .7)))])
tbox('MyDataU_Deco', [(264, 9, 281, 25, ''), (281, 9, 297, 25, 'W', dict(fnt='ital')), (338, 0, 438, 24, 'My Data', dict(fnt='ital')), (334, 26, 447, 48, 'Robattle Record', dict(fnt='ital', room=(339, 26, 446, 48))),
     (366, 56, 482, 78, 'Robattle Record', dict(fnt='ital')), (446, 2, 508, 18, 'Robattles', dict(fnt='round', size=11, room=(450, 2, 504, 16), tight=False)), (449, 18, 490, 33, 'Wins', dict(fnt='round', size=11, room=(450, 18, 504, 32), tight=False)), (450, 34, 500, 51, 'Win Rate', dict(fnt='round', size=11, room=(450, 34, 504, 48), tight=False))])
tbox('MyDataU_Stage', [(38, 0, 114, 16, 'Cleared', dict(fnt='ital')), (2, 16, 104, 32, 'Tutorial', dict(fnt='ital')), (2, 32, 104, 48, 'Pre-Tournament', dict(fnt='ital'))])
tbox('MyDataU_Number', [(174, 0, 194, 16, '')])

# ---- medal boost -------------------------------------------------------------------------------------------
tbox('MedalStr_U_ste', [(48 * i + 1, 32, 48 * i + 44, 50, t, dict(fnt='ital', size=13, align='l')) for i, t in enumerate(SKILL)])
tbox('MedalStr_U_Rankuptxt', [(8, 100 + 48 * i, 160, 140 + 48 * i, t, dict(fnt='ital', align='l', fill=[(255, 0, 0), (255, 60, 0), (255, 200, 60)], edge=(255, 255, 255), stroke=1.6, glow=((225, 200, 40), 1))) for i, t in enumerate(SKILL)])
# long skill names stand in the empty lower part of the sheet (tools/cells.py points the layout there)
tbox('MedalStrL_Letter', [(25, 16 * i, 54, 16 * i + 16, t if t in ('Melee', 'Trap') else '', dict(fnt='ital', size=13)) for i, t in enumerate(SKILL)] +
    [(23, 80, 33, 97, '\u201c', dict(fnt='ital', size=17)), (46, 80, 58, 97, '\u201d', dict(fnt='ital', size=17, room=(46, 80, 58, 97), tight=False, valign='t')), (0, 160, 124, 175, 'Shooting Rank Up!', dict(fnt='ital', align='l'))])
box('MedalStrL_Letter', [(1, 200 + 18 * i, 63, 216 + 18 * i, t, dict(fnt='ital', size=13, erase=None, fill=(255, 255, 255), edge=None)) for i, t in enumerate(['Shooting', 'Support', 'Repair'])])
tbox('MedalStrL_Txt_rankup', [(4, 24 * i, 49, 24 * i + 24, t, dict(fnt='ital', size=16)) for i, t in enumerate(SKILL)])
tbox('MedalStrL_Txt_mpt', [(6, 0, 140, 16, 'Medal Points Cost', dict(fnt='round', align='l')), (2, 33, 152, 48, 'Rank up', dict(fnt='round', align='l'))] +
    [(x, 17, x + w, 33, t, dict(fnt='tight', size=12, valign='t', tight=False, room=(x + 1, 17, x + w - 1, 32))) for t, x, w in zip(SKILL, (0, 44, 76, 116, 148), (44, 32, 40, 32, 28))])
_B = dict(ROW, fnt='round', size=14, fill=(255, 240, 0))
box('MedalStrL_btn', [(21, 29, 90, 43, 'Rank Up', _B), (22, 53, 84, 67, 'Cancel', _B)])
box('MedalStrL_btn_pic', [(25, 41, 93, 55, 'Rank Up', dict(_B, erase='right')), (26, 73, 88, 87, 'Cancel', _B)])
box('MedalStrL_btn_select', [(25, 41, 95, 55, 'Rank Up', dict(_B, erase='right')), (26, 73, 88, 87, 'Cancel', _B)])

# ---- main menu ---------------------------------------------------------------------------------------------
_W, _Y = dict(ROW, fnt='bold', size=13, fill=(255, 255, 255)), dict(ROW, fnt='bold', size=13, fill=(255, 250, 0))
box('MainMenu_L_Button', [(22, 13 + 80 * i, 48, 27 + 80 * i, 'Back', _W if i else _Y) for i in range(3)] + [(97, 53 + 80 * i, 123, 67 + 80 * i, 'Info', _W if i else _Y) for i in range(3)] +
    [(44, 252 + 40 * i, 132, 269 + 40 * i, 'Next Robattle', dict(erase=Clean('MainMenu_L_Button', _bright((44, 252 + 40 * i, 132, 269 + 40 * i))), edge=None, fnt='ital', size=15, fill=f)) for i, f in enumerate([[(250, 90, 20), (240, 70, 0)], [(240, 70, 110), (250, 130, 180)], [(250, 160, 180), (255, 190, 215)]])])
_li = []
for _j, _r in enumerate([['Mail', 'Setup', 'Medal Boost', 'Shop'], ['Meda-Album', 'Buddies', 'Missions', 'Options']]):
    _li += [(6 + 72 * _i, 356 + 24 * _j, 66 + 72 * _i, 371 + 24 * _j, t, dict(ROW, fnt='round', size=13, fill=(255, 255, 255))) for _i, t in enumerate(_r)]
box('MainMenu_L_Main', _li)
box('MainMenu_U_Info', [(11, 134, 32, 158, 'No.', dict(erase='row', fnt='heavy', size=15, fill=[(0, 240, 255), (255, 240, 60), (255, 120, 0), (225, 0, 30)], edge=(70, 20, 110), stroke=.8)),
     (56, 134, 200, 158, 'Medarot Cup', dict(erase='row', fnt='heavy', size=18, fill=[(0, 240, 255), (255, 240, 60), (255, 120, 0), (225, 0, 30)], edge=(70, 20, 110))),
     (60, 160, 152, 176, 'Cleared', dict(erase='row', fnt='bold', size=14, align='l', fill=[(0, 240, 130), (235, 255, 245)], edge=(0, 100, 20))),
     (0, 176, 92, 192, 'Medal Points', dict(fnt='round', align='l')), (0, 192, 92, 208, 'Money Points', dict(fnt='round', align='l')), (0, 208, 92, 224, 'Buddies', dict(fnt='round', align='l')),
     (168, 208, 192, 226, '', dict(erase=(255, 255, 255, 0), fill=(0, 0, 0), edge=None))])

# ---- missions ----------------------------------------------------------------------------------------------
seg('MissionU_TextPCTop', [MISSIONS[3], MISSIONS[0], MISSIONS[2], MISSIONS[1]], 14, 1, fnt='ital')
empty('MissionU_Text', (0, 0, 256, 128))
seg('MissionU_Text', ['Add-On Content', 'Play Add-On Missions', 'Play the missions you have bought.', 'Buy Add-On Content', 'Buy add-on content', '(missions and system voices).'], 14, 0, fnt='round', opts={5: dict(grow=60)})
_C = dict(fnt='ital', align='l')
tbox('MissionU_TextPt', [(0, 0, 40, 16, 'Current', _C), (43, 0, 120, 16, 'Points', _C), (0, 16, 60, 32, 'Next Win', _C), (0, 32, 60, 48, 'If You Leave', _C), (0, 48, 60, 64, 'If You Lose', _C),
     (0, 64, 60, 80, 'Height', _C), (0, 80, 118, 96, 'Medarotters Used', _C), (0, 96, 90, 112, 'Money Points', _C), (0, 112, 60, 128, 'Parts', _C), (80, 112, 119, 128, 'Medal', _C),
     (121, 0, 151, 16, 'Reward', dict(fnt='tight', align='l')), (155, 0, 191, 16, 'Details', dict(fnt='tight', align='l')), (121, 17, 184, 32, 'Mission No.', _C),
     (122, 50, 140, 64, 'F', _C), (152, 50, 170, 64, ''), (186, 50, 208, 64, 'etc.', _C),
     (0, 131, 20, 148, 'W', _C), (38, 131, 108, 148, '', _C), (112, 131, 134, 148, ''),
     (0, 150, 222, 166, 'Buy this in Add-On Content to play it', dict(fnt='round', align='l')), (10, 170, 90, 184, '* Purchase bonus', dict(fnt='round', align='l'))])
tbox('MissionU_ValueTerms', [(50, 0, 170, 16, 'Rating Conditions', dict(fnt='ital', align='l'))])
box('MissionU_MainMissionWindow', [(23, 9, 70, 23, 'Reward', dict(ROW, fnt='bold', size=12, align='l', fill=(255, 255, 255)))])
box('MissionU_ChrName', [(13, 10, 60, 23, 'Client', dict(ROW, fnt='bold', size=12, align='l', fill=(255, 255, 255)))])
for _n, _a, _b in [('MissionL_MedaPoint_btn', (225, 240, 255), (255, 250, 150)), ('MissionL_MedaPoint_btn_pic', (255, 255, 255), (255, 255, 255))]:
    box(_n, [(60, 17, 164, 48, 'Challenge', dict(ROW, fnt='round', size=24, fill=_a)), (72, 80, 152, 112, 'Leave', dict(ROW, fnt='round', size=24, fill=_b))])

# ---- keyboard (the kana keys stay) -------------------------------------------------------------------------
for _n in ('KeyboardL_KeyTopHira', 'KeyboardL_KeyTopKata'):
    tbox(_n, [(126, 134, 164, 154, 'Small', dict(fnt='ital'))])
tbox('KeyboardL_KeyTopL', [(4, 8, 48, 30, 'Kata', dict(fnt='ital')), (4, 46, 48, 70, 'Hira', dict(fnt='ital'))])
tbox('KeyboardL_KeyTopR', [(4, 4, 52, 28, 'Delete', dict(fnt='ital')), (4, 84, 52, 108, 'Cancel', dict(fnt='ital'))])
tbox('KeyboardL_KeyTopM_F', [(12, 68, 52, 82, 'Male', dict(fnt='round', size=12)), (124, 68, 164, 82, 'Female', dict(fnt='round', size=12))])

# ---- add-on content ----------------------------------------------------------------------------------------
_U = dict(_C, fill=(0, 120, 235), edge=(130, 225, 255))
_D = dict(erase='row', fnt='tight', size=13, fill=(240, 240, 240), edge=(20, 20, 20))
box('DLC_', [(48 * i + 5, 12, 48 * i + 43, 24, 'Scenario', _D) for i in range(9)] + [(48 * i + 5, 60, 48 * i + 43, 74, 'Voice', _D) for i in range(8)])
tbox('DLC_Text', [(0, 0, 66, 18, 'Shop', _C), (116, 0, 190, 17, 'Mission', _C), (193, 0, 256, 17, 'Difficulty', _C), (0, 24, 98, 44, 'Blocks Needed', _U), (114, 24, 176, 42, 'Blocks', _C),
     (0, 48, 78, 68, 'Released', _U), (80, 50, 98, 68, '/', dict(fnt='ital')), (104, 50, 124, 68, '/', dict(fnt='ital')), (130, 50, 148, 68, ''), (196, 54, 256, 72, 'Scenario', _C),
     (0, 72, 48, 92, 'Balance:', _C), (60, 72, 78, 92, 'yen', _C), (83, 72, 222, 92, 'Buy Add-On Content', _C)])
_N = dict(ROW, fnt='bold', size=14, fill=(255, 240, 0))
box('DLCL_Button', [(112, y, 144, y + 16, 'Yes', _N) for y in (7, 48, 89)] + [(151, y, 193, y + 16, 'No', _N) for y in (7, 48, 89)] +
    [(296, y, x, y + 16, t, dict(fnt='bold', align='l')) for y, x, t in [(1, 328, 'Buy'), (17, 326, 'Delete'), (33, 326, 'Reload'), (65, 372, 'Add Funds'), (97, 340, 'End')]] +
    [(331, 20, 358, 36, 'Buy', dict(erase='right', fnt='bold', size=14, align='l', fill=(10, 80, 0), edge=(190, 240, 150))), (331, 44, 358, 60, 'Get', dict(erase='right', fnt='bold', size=14, align='l', fill=(10, 80, 0), edge=(190, 240, 150)))])

# ---- album, multiplayer, others ----------------------------------------------------------------------------
grid('MAlbumL_SetText', 16, [None, 'Medarot', 'Head', 'R. Arm', 'L. Arm', 'Legs', 'Gender'], fnt='sans', size=11)
tbox('MAlbumL_CompText', [(0, 0, 48, 8, 'COMPLETE', dict(fnt='sans', size=9))])
tbox('COML_PartsText', [(4, 46, 124, 64, 'Send Parts', dict(fnt='ital')), (2, 114, 126, 132, 'Receive Parts', dict(fnt='ital'))])
box('BuddyL_Ranking', [(76, 15, 91, 30, '', dict(erase='row'))])
box('COML_OnOffLine', [(6, 2, 59, 14, 'Online', dict(ROW, fnt='ital', size=14, fill=(255, 250, 0))), (6, 18, 59, 30, 'Offline', dict(ROW, fnt='ital', size=14, fill=(215, 215, 215)))])


def _burst(im):
    old = im.copy()
    im.paste((0, 0, 0, 0), (6, 5, 60, 21))
    d = ImageDraw.Draw(im)
    for x, y in [(4, 22), (18, 23), (28, 26), (38, 25), (50, 25), (62, 7), (44, 3), (36, 4), (27, 4), (12, 5), (60, 20), (6, 12)]:
        d.polygon([(32 + (y - 13) // 4, 13 - (x - 32) // 14), (x, y), (32 - (y - 13) // 4, 13 + (x - 32) // 14)], fill=(255, 255, 255, 255))
    for r in [(0, 0, 64, 5), (0, 21, 64, 28), (0, 5, 6, 21), (60, 5, 64, 21)]:
        im.paste(old.crop(r), r[:2])


box('COML_IconWanted', [(6, 5, 60, 21, 'VS Wanted!', dict(erase=Clean('COML_IconWanted', _burst), fnt='sans', size=13, fill=[(255, 250, 60), (255, 200, 0), (240, 120, 0)], edge=(140, 10, 0), stroke=1.3))])
box('RankingL_AreaName', [(10, 12, 65, 22, 'Main Area', dict(ROW, fnt='sans', size=11, align='l', fill=(235, 165, 0)))])
tbox('SurechigaiU_Text', [(2, 0, 126, 16, "'s present", dict(fnt='round', align='l')), (2, 17, 126, 32, 'People passed', dict(fnt='round', align='l')), (17, 33, 34, 48, '')])
tbox('Common_NumberA', [(206, 0, 224, 16, ''), (175, 16, 222, 32, 'Progress', dict(fnt='ital', room=(179, 16, 223, 32)))])
tbox('Common_Percent', [(187, 0, 224, 16, 'Progress', dict(fnt='ital', room=(187, 0, 224, 16)))])
tbox('Common_Letter2', [(24, 4, 160, 26, 'Story Mode', dict(fnt='ital')), (2, 30, 80, 50, 'Cleared', _C), (88, 30, 110, 50, ''), (2, 54, 110, 74, 'Tutorial', _C), (2, 78, 110, 98, 'Pre-Tournament', _C)])
box('INRobtrU_Rec', [(12, y, 62, y + 16, t, dict(ROW, fnt='bold', size=13, align='l', fill=(255, 255, 255))) for y, t in [(18, 'Wins'), (55, 'Losses'), (91, 'Win Rate')]])
box('INRobtrU_MissionBG', [(98, 36, 302, 62, 'Challenge Mission', dict(erase='row', fnt='ital', size=22, fill=(255, 255, 255), edge=(40, 170, 255), stroke=1.6))])

# ---- names written over the Medarots and in lists ----------------------------------------------------------
_K = dict(fnt='round', size=14)
for _n in ('Letter_LegType0', 'Letter_LegType1'):
    grid(_n, 24, LEGS, room=(1, 63), **_K)
empty('Letter_ShotType', (0, 0, 80, 128))
grid('Letter_ShotType', 24, ['Single', 'Rapid', 'Charge', 'Full Charge'], room=(1, 79), **_K)
grid('Letter_Skill0', 24, SKILL, room=(8, 62), **_K)        # the rank badge of the part panel starts at 64
grid('Letter_MedalPersonality0', 24, ['Speed', 'Sniper', 'Power', 'Hunter', 'Shooter', 'Fighter', 'Assist', 'Recovery', 'Remove'], room=(1, 79), **_K)
grid('Letter_TergetParts', 24, ['Leg Part', 'Head Part', 'High Armor Part', 'Low Armor Part', 'Shooting Part', 'Melee Part', 'Support Part', 'Repair Part', 'Trap Part'], room=(1, 79), **_K)
tbox('LetterCompatibility', [(14, 1, 60, 9, ''), (3, 9, 77, 22, 'All Stats+', dict(fnt='round', size=14))])
_place = ['Park', 'Riverbank', 'Stadium', 'Arena 1', 'Arena 2', 'Arena 3', 'Arena 4', 'Residential Area', 'Crossroads', 'Snowy Mountain', 'Forest', 'Seashore', 'Factory', None,
          'Aband. Factory In', 'Aband. Factory Out', 'Gym', None, 'Grassland', 'Desert', 'Cave', 'Snowfield', None, 'Cup Final Stage']
for _t in ('Colosseum', 'Tower'):
    for _i in range(1, 5 if _t == 'Tower' else 3):
        _place += ['%s %d' % (_t, _i)] + ['%s %d %s' % (_t, _i, g) for g in ('Snow', 'Sand', 'Water')]
    if _t == 'Colosseum':
        _place += ['Colosseum 3', None]
_place += ['MR Dev Lab', 'MR Dev Lab Final', 'Random']
grid('Letter_Location_BFLD', 16, _place, room=(1, 95), **_K)
grid('Letter_Location_BFLD_2', 16, ['10-Floor Tower', '100-Floor Tower', 'Fire Tower', 'Wind Tower', 'Mountain Tower', 'Forest Tower', 'Colosseum'], room=(1, 95), **_K)
_HUD = [((255, 120, 110), (150, 20, 20)), ((255, 240, 60), (130, 110, 0)), ((255, 140, 255), (150, 30, 150)), ((235, 170, 120), (120, 60, 20)),
        ((130, 255, 110), (20, 120, 20)), ((160, 245, 255), (20, 120, 190)), ((180, 190, 255), (50, 50, 190))]
tbox('Letter_HUDfontleg', [(4, 8 * i, 44, 8 * i + 8, t, dict(fnt='sans', size=9, fill=_HUD[i][0], edge=_HUD[i][1], stroke=.8)) for i, t in enumerate(LEGS)])
for _s in ('', '_Bdy', '_En1', '_En2', '_Ply'):                    # sample pictures; the red marks of the makers go too
    for _n, _w, _t in [('Pick_LegType0', 64, 'Biped'), ('Pick_Skill0', 80, 'Shooting'), ('Pick_MedalPersonality0', 80, 'Medal Nature')]:
        tbox(_n + _s, [(0, 0, _w, 24, _t, dict(fnt='round', size=14, room=(1, 4, _w - 1, 20), fill=(255, 255, 255), edge=(40, 130, 180)))])
