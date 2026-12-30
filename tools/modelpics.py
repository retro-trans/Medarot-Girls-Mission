#!/usr/bin/env python3
"""modelpics.py - text on the textures of 3D models and effects (.bctex): names of special attacks, game logo.

  python tools/modelpics.py preview OUT.png [REGEX]     original above, English below
  python tools/modelpics.py build DIR                   packed files for the RomFS

SPEC: texture name -> function that gives the finished picture. Text engine: picspec_scenes.write.
"""
import os, re, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import bctex, lz11, picspec
picspec.names()
import picspec_scenes as ps
from picspec_scenes import D, st

SPEC = {}


def load(name):
    return bctex.decode(open(os.path.join(bctex.DEC, name + '.bctex'), 'rb').read())


def art(name, size, *texts):
    def make():
        im = Image.new('RGBA', size, (0, 0, 0, 0))
        for t in texts:
            ps.write(im, *t, name=name)
        return im
    SPEC[name] = make


# ---- Medaforce names and Medachange -------------------------------------------------------------------------
_force = st(font=D, slant=.28, cap=30, w=244, sp=1.5, fill=['a00', 'd10', 'e20', 'f50'], lines=((1.7, ['ffe', 'ff8', 'fd3']), (1.7, '500'), (.8, 'f5a')))
for f, t in dict(AttackTrap='Attack Trap', Binder='Binder', Burning='Burning', Fusillade='Fusillade', Genocide='Genocide', Glacier='Glacier',
                 HolyGospel='Holy Gospel', Issen='Yoko Issen', Karatakewari='Karatakewari', Lightning='Lightning', LovelyHeart='Lovely Heart',
                 MagicBlast='Magic Blast', PhotonBullet='Photon Bullet', Punishment='Punishment', RockCrusher='Rock Crusher', SonicShot='Sonic Shot',
                 StealthAttack='Stealth Attack', StormBlade='Storm Blade', Survival='Survival', Transition='Transition', Volcain='Volcain',
                 Vortex='Vortex').items():
    art(f + 'Name_JPN', (256, 64), (128, 31, t, _force))
art('MedaChangeName_JPN', (256, 64), (128, 31, 'Medachange', st(_force, cap=29, fill=['fe4', 'f90', 'c30'], lines=((1.2, '000'), (1.4, 'fff'), (1.2, '000')))))
art('MCB_Name', (256, 64), (84, 18, 'Medachange', st(_force, cap=20, w=164)), (184, 43, 'Burst', st(_force, cap=28, w=140)))

# ---- Medachange special attacks: logo and, on a second sheet, the reading below it ----------------------------
_kana = st(font=D, slant=.2, cap=24, w=244, sp=1, fill=['ff0', 'ff2', 'f90'], lines=((2.6, '000'),))
_logo = st(font=D, slant=.2, cap=30, w=232, sp=1, fill=['d10', 'e60', 'b10'], lines=((1, 'fb4'), (3.4, '000'), (1.6, '2ec')))
for n, a, b in (('TNS', 'Royal', 'Meteor Serve'), ('arn', 'Arachno', 'Hellfire'), ('bbb', 'Duel', 'Checkmate'), ('chl', 'Starlight', 'Halation'),
                ('cla', 'Sumidagger', 'Splash'), ('da', 'Double', 'Avenger'), ('ec', 'Electric', 'Cyclone'), ('gkd', 'Nyoi Rod', 'Extreme'),
                ('gt', 'Gigantic', 'Thunder'), ('gtd', 'Harisen', 'Holy Land'), ('os', 'Odin', 'Punishment'), ('owl', 'Divine', 'Judgment'),
                ('pie', 'Juggling', 'Overdrive'), ('smj', 'Ecstasy', 'Maximum'), ('stg', 'Scimitar', 'Execution'), ('ur', 'Ultimate', 'Revolver')):
    art('rogo_%s_kana' % n, (256, 128), (128, 32, a, _kana), (128, 95, b, _kana))
art('rogo_APL_kana', (256, 128), (128, 22, 'High-Maneuver', st(_kana, cap=22)), (128, 64, 'Anti-Medarot', st(_kana, cap=22)), (128, 106, 'Missile', st(_kana, cap=22)))
# misspelt in the original: CHECMATE, PUNISHUMENT, EXCUTION
art('rogo_bbb', (256, 128), (128, 31, 'DUEL', _logo), (128, 95, 'CHECKMATE', _logo))
art('rogo_odin_spear', (256, 128), (128, 31, 'ODIN', _logo), (128, 95, 'PUNISHMENT', _logo))
art('rogo_stg', (256, 128), (128, 31, 'SCIMITAR', _logo), (128, 95, 'EXECUTION', _logo))

# brush writing; the quarters fly in one by one, in reading order, so every quarter holds one word
_brush = st(font=D, slant=.2, cap=20, w=61, fill=['f33', 'a00'], lines=((1.2, '600'), (1.2, 'fff')))
_Q = ((31, 32), (95, 32), (31, 96), (95, 96))
art('rogo_sam', (128, 128), *[(x, y, t, _brush) for (x, y), t in zip(_Q, ('Fierce', 'Demon', 'Slashing', 'Blade'))])
_long = st(_brush, cap=30, w=240)
art('rogo_nin', (256, 128), (112, 31, 'Exploding', _long), (134, 95, 'Gale Cross Sword', _long))
art('rogo_kwg', (128, 128), *[(x, y, t, _brush) for (x, y), t in zip(_Q, ('Heaven', 'Quake', 'White', 'Thunder'))])


def gacha():
    """logo on the Medagacha machine, without the white rim of the title screen"""
    im = ps.logo(False)
    p = np.asarray(im).astype(float)
    a = p[..., 3] * np.clip((255 - p[..., 2]) / 200, 0, 1)
    q = Image.fromarray(np.dstack([p[..., :3], a]).clip(0, 255).astype('uint8'), 'RGBA')
    q = q.crop(Image.fromarray((a > 40).astype('uint8') * 255).getbbox())
    k = min(240 / q.width, 114 / q.height)
    q = q.resize((round(q.width * k), round(q.height * k)), Image.LANCZOS)
    o = Image.new('RGBA', (256, 128), (0, 0, 0, 0))
    o.alpha_composite(q, ((256 - q.width) // 2, (128 - q.height) // 2))
    return o


SPEC['dual_logo_jpn'] = gacha


def encode(name):
    return bctex.encode(open(os.path.join(bctex.DEC, name + '.bctex'), 'rb').read(), SPEC[name]())


def one(a):
    n, d = a
    open(os.path.join(d, n + '.bctex'), 'wb').write(lz11.compress(encode(n)))


def build(d):
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as x:
        list(x.map(one, [(n, d) for n in SPEC]))
    print('model pictures:', len(SPEC))


def preview(out, rx=''):
    L = [n for n in SPEC if re.search(rx, n)]
    s = Image.new('RGB', (1820, 3000), (70, 70, 110)); d = ImageDraw.Draw(s); x = y = hh = 0
    for n in L:
        a, b = load(n), bctex.decode(encode(n))
        if x + a.width > s.width:
            x, y, hh = 0, y + hh + 6, 0
        d.text((x, y), n, fill='yellow'); s.paste(a, (x, y + 11), a); s.paste(b, (x, y + 13 + a.height), b)
        x += a.width + 4; hh = max(hh, 2 * a.height + 13)
    s.crop((0, 0, s.width, y + hh)).save(out)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['preview'] and len(a) > 1:
        preview(*a[1:3])
    elif a[:1] == ['build'] and len(a) == 2:
        build(a[1])
    else:
        sys.exit(__doc__)
