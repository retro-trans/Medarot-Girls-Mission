"""Gallery cards (ga_NNN_01): school and year, name, profile and what happened after the story."""
import functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pics, picspec, font

SCHOOL = dict(m='Medaka Agricultural High', t='Teiou High', a="Arakawa Girls' High", n='Naniwa MR Academy', s='Nadeshiko Sports High', f='Fujiyoshi Info-Tech High',
              d='Select Defense High', k='Tsukuba MR Tech', h="Heiankyou Girls' Academy", c="St. Adams Girls' Academy")
CARDS = {
    '025': ('c', 3, 'Laura Bathory', 180, 'Heeey! Black Tea (bottled)', 'Salted squid guts',
            'Laura returned home in triumph after the Cup, only for the elders to order her back to St. Adams. Certain that the banana boat had taken her '
            'to a new height, she could not fathom what the elders were thinking, but turned straight around and headed back to the academy, where Ran was waiting...'),
    '033': ('f', 3, '†Shikkoku no Yami†', 164, 'Light novels', 'Tomatoes',
            'This affair made †Shikkoku no Yami† more famous in the underworld than ever. "Wherever the Net reaches, there is Shikkoku no Yami." Before anyone knew it, '
            'the saying had become her byword.\n"Hey, Asumi! No slacking off! If you don\'t change the IP, they\'ll find out it\'s all us!"'),
    '040': ('a', 2, 'Tsubasa Nanahoshi', 158, 'Cats', 'Pineapple in sweet-and-sour pork',
            'Through the Cup, Tsubasa learned what it means to shine by her own light. Set on making her idol debut while still in high school, she spent her days '
            'taking lessons and patiently going from agency to agency, publicity photo in hand. And by her side was Ichiko, now her full-fledged manager...'),
    '041': ('a', 2, 'Ichiko Tsurugi', 168, 'Children', 'Full-body massages',
            "Ichiko's world changed completely after the Goddess Cup. People who had seen her in action began to greet her like an old friend. Younger students begged "
            'to train under her, and some even confessed their love, to her great confusion. Seeing her like that, Tsubasa smiled, kindly and a little sadly.'),
    '055': ('t', 1, 'Toki Asou', 151, 'Dogs', "Her name (like an old lady's)",
            'For Toki Asou, the Goddess Cup was only the first step toward her dream. With her theory proven, she moved on at once... to winning over politicians who '
            'shared her goals. It would not be long before the world heard of a new reform party: the Medarot Party.'),
    '057': ('s', 1, 'Koi Nishikino', 152, 'Meat', 'Airplanes',
            "Koi's daily life stayed the same after the Cup, except that every sports team had noticed her talent and flooded her with requests to help out...\n"
            'Every team she helped got outstanding results. And then, for some mysterious reason, every one of them suddenly ran out of money.'),
    '059': ('s', 3, 'Shouko Shiratori', 185, 'Fried chicken', 'The will to give up',
            'Shouko had set out on the new path of Robattling. After the Cup, too, her days of training with her beloved pupil Daichanko, with Koi and the others, '
            'were pure bliss. Her only worry was the enormous cost of food. It was about time, she thought, to see about founding a proper club.'),
    '063': ('n', 1, 'Sakura Gotou', 148, 'Medarots (Kanehachi)', 'Crowds',
            'Meeting people at the Cup helped Sakura grow a little as a person. Unlike before, she is slowly making more friends at the academy that she can talk to. '
            "But it seems that anyone who wants to be Sakura's friend must first pass an interview with Kanehachi..."),
    '085': ('h', 1, 'Arisu Tsuchimikado', 150, 'Sleeping', 'Tongue twisters',
            'Arisu prevented the return of the oni. But to her, that is all in a day\'s work. Be it great or small, wherever a disaster not of this world strikes, '
            'Arisu appears.\nAnd so today, too, in some unfamiliar place, she rubs her sleepy eyes and fights.'),
    '092': ('n', 2, 'Riko Sakata', 172, 'Modern-yaki', 'People who go easy in Robattles',
            'For Riko Sakata, the 10th Goddess Cup was a turning point in her life. A reunion with the senior pupil she had always looked up to, and then a parting...\n'
            'All of it made her stronger, and she took a step toward the next stage. The day the second "Robattle Master of Naniwa" is born is not far off...'),
    '106': ('k', 5, 'Yuri Yasuragi', 165, 'Coffee (her own blend)', 'Strenuous exercise',
            'The feelings of Yuri Yasuragi are as pure as can be. That is why, when she chose the wrong means, there were people who reached out to her. Having made '
            'amends for what happened at the Cup, she works day and night toward her next goal. She will surely never stray from the path again...'),
    '110': ('k', 2, 'Kei Musumi', 160, 'Cola', 'Her own negative thinking',
            'At the Goddess Cup, Kei Musumi gained something irreplaceable: comrades, and friends she can call her best. With her real life back, she spends ordinary '
            'days crying, laughing and quarreling with her friends. She has nothing left to hide. All that is left is an honest heart...'),
    '114': ('d', 3, 'Sayuri Kunishiro', 166, 'Go', 'Vagueness of any kind',
            'Sayuri Kunishiro fulfilled her mission of winning the Cup again. It also helped her break out of her shell. Now that she has found herself and learned the '
            'value of trust among comrades, her next trial awaits: training her subordinate.\n"You won\'t skip training today! Shigenooo!"'),
    '116': ('d', 1, 'Kiyomi Shigeno', 158, 'Third-generation jet fighters', 'Self-important people',
            'Having made her dream of soaring through the sky with her comrade in arms, the Medarot TG, come true, Kiyomi aimed even higher as a Medarotter. And her '
            "current target? Breaking through Sayuri's surveillance net... \"You're only truly first-rate once you surpass the first-rate,\" she said, plotting how to skip training."),
    '126': ('h', 3, 'Shizuka Minamoto', 174, 'Western sweets', 'Eye drops',
            'A small news item about exploding watermelons on a certain beach in a certain country caused a stir in some circles. Someone had happened to film the scene, and '
            'it was put down to a beach prank by a lady samurai. But those who knew who Shizuka was found it hilarious, and kept the video as a treasure.'),
    '129': ('c', 2, 'Ran Suzukaze', 178, 'The Kuroyurizuka Revue', 'Costumes that fit badly',
            'After the Cup, there was a great hole in Ran\'s heart. Not even the Kuroyurizuka Revue or its top star, Makoto Daichi, could fill it. Then one day, an '
            'airmail letter came for her. It was the most blissful news!\n"Ahh. Lady Laura is coming back..."'),
    '263': ('f', 2, 'Asumi Naruko', 155, 'Dried food (it keeps well)', 'Cell phones (bad for infiltration)',
            'Even after the Cup, Asumi went on enjoying her slightly odd high school life, using intelligence gathering as her excuse. Then she noticed that Shikkoku no '
            'Yami was unexpectedly capable. She is now pondering how to recruit her for her real profession, the ninja business.'),
    '301': ('m', 1, 'Minori Houjou', 156, 'All living things', 'Ghosts (zombie types)',
            'After a stormy Goddess Cup, Minori became famous overnight. Thanks to that, she was reunited with her mother, whom she had not heard from in a long time. '
            'Seeing how much Minori had grown, her mother told her tales of her own past, while Metabee watched over them...'),
    '304': ('m', 3, 'Mizuho Tanigawa', 168, 'All Medarots', 'Her own shyness',
            'Mizuho kept her promise at the Goddess Cup and saved the Robattle Club from being shut down.\nWith the victory, and with her own charm in full bloom, '
            'applications to join came flooding in.\nToday, too, Mizuho was busy looking after the new members\' practice, and she looked happy.'),
    '401': ('t', 1, 'Megumi Kaidou', 162, 'Cryptids (strong sixth sense)', 'Being easily swept along',
            'Megumi won the Goddess Cup, but more than that, people of all ages around the world fell for her charm, and countless unofficial fan clubs sprang up. '
            'The girl herself still has no idea.\n"People have been talking to me a lot lately."'),
}
FACE = {n: ImageFont.truetype(font.FACE % n, n) for n in (12, 10)}      # the game's own text font (font.py)


@functools.lru_cache(None)
def stack():
    return np.stack([np.asarray(pics.load('ga_%s_01' % k).convert('RGB')).astype(float) for k in CARDS])


def grow(m, r):
    return pics.grow(m, r, r)


def fill(c, m):
    """paint the masked pixels from their surroundings"""
    known = ~m
    w = known.astype(float)[..., None]
    v = c * w
    while (w == 0).any():                                 # grow inwards ring by ring, then smooth
        vv, ww = v.copy(), w.copy()
        for ax in (0, 1):
            for d in (1, -1):
                sv, sw = np.roll(v, d, ax), np.roll(w, d, ax)
                i = [slice(None)] * 3; i[ax] = 0 if d == 1 else -1
                sv[tuple(i)] = 0; sw[tuple(i)] = 0
                vv += sv; ww += sw
        new = (w == 0) & (ww > 0)
        r = np.divide(vv, ww, out=np.zeros_like(vv), where=ww > 0)
        v = np.where(new, r, v); w = np.where(new, 1., w)
    for _ in range(40):
        q = np.pad(v, ((1, 1), (1, 1), (0, 0)), 'edge')
        n = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4
        v = np.where(m[..., None], n, v)
    c[:] = v


def clean(k):
    """the card without its texts"""
    s = stack()
    p = s[list(CARDS).index(k)].copy()
    x0, y0, x1, y1 = 5, 46, 256, 220                      # profile: light letters on the dark window
    c = p[y0:y1, x0:x1]
    fill(c, grow(c.min(-1) > 98, 2))
    x0, y0, x1, y1 = 124, 1, 256, 13                      # school: white on orange
    low = np.percentile(s[:, y0:y1, 200:x1], 15, axis=0).mean(1)
    c = p[y0:y1, x0:x1]
    m = grow(c[..., 2] > low[:, None, 2] + 45, 1)
    m &= np.arange(x0, x1)[None] >= SCH[k]
    c[m] = np.broadcast_to(low[:, None], c.shape)[m]
    x0, y0, x1, y1 = 104, 15, 238, 36                     # name: orange on white
    hi = np.percentile(s[:, y0:y1, 150:x1].reshape(-1, 3), 90, axis=0)
    c = p[y0:y1, x0:x1]
    m = grow((c[..., 0] - c[..., 2] > 14), 1)
    m &= np.arange(x0, x1)[None] >= NAM[k]
    c[m] = hi
    return p


# where the Japanese school and name begin (the portrait is left of it)
SCH = {k: v - 3 for k, v in {'025': 141, '033': 141, '040': 130, '041': 130, '055': 185, '057': 152, '059': 152, '063': 167, '085': 162, '092': 167, '106': 156, '110': 156,
       '114': 130, '116': 130, '126': 162, '129': 141, '263': 141, '301': 164, '304': 164, '401': 185}.items()}
NAM = {k: v - 3 for k, v in {'025': 106, '033': 141, '040': 141, '041': 160, '055': 160, '057': 160, '059': 160, '063': 143, '085': 128, '092': 160, '106': 142, '110': 160,
       '114': 142, '116': 160, '126': 193, '129': 176, '263': 141, '301': 141, '304': 141, '401': 141}.items()}


def wrap(t, f, w):
    out = []
    for par in t.split('\n'):
        l = ''
        for word in par.split(' '):
            if l and f.getlength(l + ' ' + word) > w:
                out.append(l); l = word
            else:
                l = (l + ' ' + word).strip()
        out.append(l)
    return out


def text(p, x, y, s, f, col, align='l'):
    """pixel letters; y is the top of a line whose baseline is `size` below it"""
    m = Image.new('L', (p.shape[1], p.shape[0]), 0)
    if align == 'r':
        x -= int(round(f.getlength(s)))
    ImageDraw.Draw(m).text((x, y + f.size), s, fill=255, font=f, anchor='ls')
    a = np.asarray(m)[..., None] / 255.
    p[:] = p * (1 - a) + np.array(col, float) * a


def card(k):
    def make():
        sch, year, name, cm, like, dis, story = CARDS[k]
        p = clean(k)
        f = FACE[12]
        text(p, 253, 0, '%s, Yr %d' % (SCHOOL[sch], year), FACE[10], (255, 255, 255), 'r')
        im = Image.fromarray(p.round().clip(0, 255).astype('uint8')).convert('RGBA')
        pics.put(im, (min(NAM[k] - 22, 134), 17, 236, 34), name, fnt='ital', size=16, align='r', fill=(230, 72, 32), edge=None, erase=None)
        p = np.asarray(im.convert('RGB')).astype(float).copy()
        for i, (a, b) in enumerate((('Height: ', '%d cm' % cm), ('Likes: ', like), ('Dislikes: ', dis))):
            text(p, 13, 51 + 15 * i, a, f, (150, 240, 235))
            if 13 + f.getlength(a + b) > 254:
                print('card %s: %s too long' % (k, b))
            text(p, 13 + int(f.getlength(a)), 51 + 15 * i, b, f, (255, 255, 255))
        for size, pitch in ((12, 14), (10, 12)):
            f = FACE[size]
            ls = wrap(story, f, 238)
            if len(ls) * pitch <= 131:
                break
        else:
            print('card %s: %d lines' % (k, len(ls)))
        y = 101 + (131 - len(ls) * pitch) // 3
        for i, l in enumerate(ls):
            text(p, 13, y + i * pitch, l, f, (255, 255, 255))
        return Image.fromarray(p.round().clip(0, 255).astype('uint8')).convert('RGBA')
    return make


for _k in CARDS:
    picspec.SPEC['ga_%s_01' % _k] = card(_k)


# ---- pictures around the gallery, the battle window and the staff roll ------------------------------------
def shift(a, abox, b, bbox):
    """offset of the same drawing in two pictures (alpha and colour), and the mean difference"""
    A = np.asarray(pics.load(a)).astype(int); B = np.asarray(pics.load(b)).astype(int)
    x0, y0, x1, y1 = abox
    t = A[y0:y1, x0:x1]
    best = None
    for y in range(bbox[1], bbox[3] - (y1 - y0) + 1):
        for x in range(bbox[0], bbox[2] - (x1 - x0) + 1):
            d = np.abs(B[y:y + y1 - y0, x:x + x1 - x0] - t).mean()
            if best is None or d < best[0]:
                best = (d, x - x0, y - y0)
    return best


def label(name, t, box, **o):
    def make():
        im = pics.load(name)
        pics.put(im, box, t, **o)
        return im
    picspec.SPEC[name] = make


label('window', 'FUNCTION CEASED', (149, 137, 232, 151), fnt='tight', size=11, fill=(255, 84, 0), edge=(96, 28, 0), stroke=1)


def random_field():
    im = pics.load('BFThmb52')
    p = np.asarray(im).copy()
    for y in range(92, 111):                              # dark lines, two alternating colours
        p[y, 24:102] = p[y, 12]
    im = Image.fromarray(p, 'RGBA')
    pics.put(im, (14, 94, 114, 107), 'RANDOM', fnt='ital', size=13, fill=(235, 245, 255), edge=None, erase=None)
    return im


def locked():
    im = pics.load('ga_999_01')
    p = np.asarray(im).copy()
    for y in range(146, 170):
        p[y, 80:320] = p[y, 40]
    im = Image.fromarray(p, 'RGBA')
    pics.put(im, (60, 149, 340, 166), 'Unlocked by clearing the story', fnt='round', size=13, fill=(255, 255, 255), edge=(255, 150, 0), stroke=1,
             erase=None, glow=((255, 140, 0), 1.2))
    return im


def staff_wall():
    im = pics.load('MrotchL_WallDefault')
    p = np.asarray(im.convert('RGB')).astype(float).copy()
    x0, y0, x1, y1 = 90, 66, 232, 138
    c = p[y0:y1, x0:x1]
    m = np.ones(c.shape[:2], bool); m[:2] = m[-2:] = False; m[:, :2] = m[:, -2:] = False
    fill(c, m)
    t = np.arange(y1 - y0)[:, None] / (y1 - y0)           # the light in the middle of the wall
    glow = np.exp(-((np.arange(x0, x1)[None] - 160) / 50.) ** 2) * np.sin(np.pi * t) * 28
    c[..., 1] += glow; c[..., 2] += glow * .3
    im = Image.fromarray(p.round().clip(0, 255).astype('uint8')).convert('RGBA')
    st = dict(edge=(110, 205, 255), stroke=1.6, slant=.15, erase=None, glow=((120, 210, 255), 1), minsq=.4)
    pics.put(im, (112, 70, 212, 80), 'MEDAROT', fnt='head', size=9, fill=(0, 110, 230), **dict(st, stroke=.8))
    pics.put(im, (96, 82, 226, 108), 'GIRLS', fnt='heavy', size=27, fill=((0, 60, 200), (0, 120, 240)), **st)
    pics.put(im, (96, 110, 226, 134), 'MISSION', fnt='heavy', size=24, fill=((0, 120, 240), (0, 60, 200)), **st)
    return im


def expert_badge():
    d, dx, dy = shift('MainMenu_U_Window', (201, 232, 255, 252), 'MyDataU_Text', (100, 0, pics.load('MyDataU_Text').width, 40))
    im = pics.load('MainMenu_U_Window')
    im.paste(picspec.draw('MyDataU_Text').crop((201 + dx, 232 + dy, 255 + dx, 252 + dy)), (201, 232))
    return im


picspec.SPEC['BFThmb52'] = random_field
picspec.SPEC['ga_999_01'] = locked
picspec.SPEC['MrotchL_WallDefault'] = staff_wall
picspec.SPEC['MainMenu_U_Window'] = expert_badge
