"""MV timeline: the one place where sections, shots and colours are defined.

Both the After Effects script (MV_HeadwindSensation.jsx) and the preview
renderer (render_preview.py) are generated/driven from this data, so edit
here and run build_jsx.py again to re-time the whole video.

Coordinates are in a 1920x1080 comp. Times are seconds.
"""
import json
import math
import os

BPM = 84.99          # measured from song.mp3 (spectral-flux autocorrelation)
OFFSET = 0.235       # time of the first downbeat
BAR = 240.0 / BPM    # 4 beats = ~2.824 s
DURATION = 219.38    # song length
FPS = 24
W, H = 1920, 1080


def bar(k):
    return 0.0 if k == 0 else round(OFFSET + k * BAR, 3)


def hexrgb(h):
    h = h.lstrip('#')
    return [round(int(h[i:i + 2], 16) / 255.0, 4) for i in (0, 2, 4)]


# face = [x, y] of the face centre, as a fraction of the PNG's width/height
# file = full-body image, faceFile = bust used for close-ups (both in assets/chars)
# face = [x, y] face centre as a fraction of faceFile's width/height; faceW = face width / faceFile width
CHARS = [
    dict(id='noir',     file='miyu_body.png',  faceFile='miyu_face.png',  face=[0.52, 0.49], faceW=0.42,
         no='01', label='MIYU',  sub='vocal / songwriter', accent=hexrgb('#b9a8ff'), glow=1.0),
    dict(id='glasses',  file='azure_body.png', faceFile='azure_face.png', face=[0.47, 0.47], faceW=0.50,
         no='02', label='AZURE', sub='quiet sky',          accent=hexrgb('#7fb2ff'), glow=1.0),
    dict(id='twintail', file='ruri_body.png',  faceFile='ruri_face.png',  face=[0.47, 0.50], faceW=0.42,
         no='03', label='RURI',  sub='dance / game',       accent=hexrgb('#ff8fc0'), glow=1.0),
    dict(id='fox',      file='sera_body.png',  faceFile='sera_face.png',  face=[0.45, 0.57], faceW=0.38,
         no='04', label='SERA',  sub='piano / ballet',     accent=hexrgb('#ffd2ea'), glow=0.45),
    dict(id='ribbon',   file='hana_body.png',  faceFile='hana_face.png',  face=[0.41, 0.55], faceW=0.40,
         no='05', label='HANA',  sub='rap / performance',  accent=hexrgb('#ff4060'), glow=1.0),
]
CI = {c['id']: i for i, c in enumerate(CHARS)}

# name, start bar, end bar (None = song end), bg top, bg bottom, intensity 0..1
SECTIONS = [
    ('INTRO',       0,  3,  '#14040a', '#2a0a14', 0.20),
    ('VERSE 1',     3, 11,  '#0d1030', '#3a3f8f', 0.30),
    ('PRE-CHORUS', 11, 15,  '#1c0d2e', '#7a2f7a', 0.60),
    ('CHORUS 1',   15, 24,  '#120a24', '#5a2a9a', 1.00),
    ('VERSE 2',    24, 34,  '#0a1420', '#2f5f7a', 0.35),
    ('BREAK',      34, 36,  '#f4f2ff', '#cfd6ff', 0.50),
    ('CHORUS 2',   36, 52,  '#0d0820', '#3b2fb0', 1.00),
    ('BRIDGE',     52, 56,  '#05070f', '#1d2a5a', 0.40),
    ('FINAL',      56, 75,  '#1a0820', '#a0306a', 1.00),
    ('OUTRO',      75, None, '#05030a', '#000000', 0.25),
]

# Flat background colour used behind each character in 'pattern' shots
FLAT = {'noir': '#a8285e', 'glasses': '#0b0f86', 'twintail': '#5b23a8', 'fox': '#c26460', 'ribbon': '#2a8bd0'}
# Profile ('flat') shots: diagonal gradient dark -> mid in each character's own colour
PALETTE = {'noir': ('#100a22', '#45307e'), 'glasses': ('#05102a', '#245a9e'), 'twintail': ('#22071a', '#8e2c64'),
           'fox': ('#241020', '#9c4e72'), 'ribbon': ('#1a0409', '#82122e')}

# Duotone tints (black -> white), like the reference's orange / cyan / violet grades
TINTS = {
    'orange': ('#220400', '#ffb070'),
    'cyan':   ('#001826', '#aef6ff'),
    'violet': ('#12002a', '#e6b8ff'),
    'green':  ('#001a0c', '#d6ff9a'),
    'blue':   ('#00062a', '#9fc0ff'),
}

# Shot list per section: (type, chars, bars[, options])
#   eye     - extreme close-up of the eyes
#   hud     - HUD title card: rotating rings, title, then names + portrait frames
#   flat    - profile shot: one character large on a gradient with headwind streaks, a sliding band, a huge
#             outlined name and a motion echo; the first one per character also gets the name card
#   face    - tilted, off-centre close-up
#   duo     - two characters overlapping in depth (front / back)
#   lineup  - all five in a depth formation (front member rotates each time)
#   split   - five slanted panels, one face each
#   pattern - scrolling tiled face icons on a flat colour
#   word    - one glowing word on black
#   sil     - all five as silhouettes in the depth formation (break: dark on white; outro: glitter fill)
# options: tint=<name in TINTS>, word='TEXT'
# Shot types: eye / hud / flat (profile) / face / split / pattern / word / duo / lineup / sil, plus pieces from the
# library (library.py, cut from all the sheets and profile cards) matched to what the lyric says:
#   react   (piece = expression bust)  big on one side, snaps in
#   pose    (piece = side / back view) full body: back views for leaving / pushing on, side view for 横顔
#   closeup (piece = framed picture: eye, detail, card art) pops in as a tilted card
#   collage (pieces = 2-4 framed pictures) pop in one after another
# n is in bars (0.5 = half a bar).
SHOTS = {
    'INTRO':      [('collage', 'all', 1, dict(pieces=['azure_eye', 'ruri_eye', 'sera_eye', 'hana_eye'], tint='orange')),
                   ('hud', 'all', 2)],
    # members are introduced in order 01..05 before the first chorus
    'VERSE 1':    [('flat', 'noir', 2),
                   ('closeup', 'noir', 1, dict(piece='miyu_portrait')),          # the songwriter, pen in hand
                   ('flat', 'glasses', 2),
                   ('react', 'glasses', 0.5, dict(piece='azure_think')),         # 言い訳並べて
                   ('pose', 'glasses', 0.5, dict(piece='azure_back')),           # 明日へと逃げても
                   ('flat', 'twintail', 2)],
    'PRE-CHORUS': [('flat', 'fox', 1.5), ('flat', 'ribbon', 1.5), ('word', '', 1, dict(word='HEADWIND'))],
    'CHORUS 1':   [('lineup', 'all', 2), ('split', 'all', 1),
                   ('react', 'ribbon', 1, dict(piece='hana_wink')),              # 笑われてもいい
                   ('react', 'twintail', 1, dict(piece='ruri_reach')),           # ストーリーは私が描くから
                   ('closeup', 'fox', 1, dict(piece='sera_eye')),                # かすかな光
                   ('duo', 'twintail,fox', 1),                                   # 掴んで離さない
                   ('collage', 'noir', 1, dict(pieces=['miyu_e2', 'miyu_e1', 'miyu_e4', 'miyu_e3'])),
                   ('lineup', 'all', 1)],
    'VERSE 2':    [('flat', 'fox', 2),
                   ('pose', 'fox', 1, dict(piece='sera_side')),                  # 横顔が
                   ('react', 'fox', 1, dict(piece='sera_shy')),                  # 昨日の私と少し違ってた
                   ('flat', 'ribbon', 2),
                   ('pose', 'ribbon', 1, dict(piece='hana_back')),               # 片道でいいよ 戻らないから
                   ('react', 'ribbon', 1, dict(piece='hana_smile')),
                   ('duo', 'noir,ribbon', 2)],
    'BREAK':      [('sil', 'all', 2)],
    'CHORUS 2':   [('lineup', 'all', 2),
                   ('closeup', 'glasses', 0.5, dict(piece='azure_eye')),         # 眩しすぎる
                   ('closeup', 'glasses', 0.5, dict(piece='azure_glasses')),
                   ('react', 'glasses', 1, dict(piece='azure_soft')),            # 届かなくていい
                   ('split', 'all', 1),
                   ('react', 'fox', 1, dict(piece='sera_soft')),                 # 遠回りの傷跡が
                   ('closeup', 'fox', 1, dict(piece='sera_flower')),             # 煌めきに変わる
                   ('react', 'ribbon', 1, dict(piece='hana_peace')),             # 確率なんて 全部裏切ってく
                   ('flat', 'glasses', 1), ('flat', 'twintail', 1),
                   ('duo', 'glasses,noir', 1),
                   ('pose', 'twintail', 1, dict(piece='ruri_back')),             # 背中押してく
                   ('collage', 'all', 1, dict(pieces=['miyu_portrait', 'ruri_card', 'sera_card', 'hana_card'])),  # 一人じゃない
                   ('duo', 'twintail,ribbon', 1),
                   ('lineup', 'all', 2)],
    'BRIDGE':     [('word', '', 1, dict(word='SENSATION')), ('flat', 'fox', 1),
                   ('collage', 'all', 2, dict(pieces=['azure_glasses', 'sera_flower', 'hana_ribbon', 'ruri_eye'], tint='blue'))],
    'FINAL':      [('lineup', 'all', 3), ('split', 'all', 1),
                   ('react', 'ribbon', 1, dict(piece='hana_big')),
                   ('face', 'noir', 1, dict(tint='green')),
                   ('react', 'twintail', 1, dict(piece='ruri_joy')),
                   ('react', 'glasses', 1, dict(piece='azure_wink')),
                   ('react', 'fox', 1, dict(piece='sera_big')),
                   ('pattern', 'ribbon', 1), ('flat', 'noir', 1), ('flat', 'glasses', 1), ('flat', 'twintail', 1),
                   ('duo', 'fox,ribbon', 2), ('duo', 'noir,glasses', 2), ('lineup', 'all', 2)],
    'OUTRO':      [('sil', 'all', None)],
}

# framing in comp pixels (kept clear of the 90px letterbox bars)
# framing in comp pixels (kept clear of the 90px letterbox bars).
# Close-ups are sized by the on-screen face width, so the source art is never enlarged more than ~3.5x
# (the eye shot is the stylised exception).
FRAME = dict(
    # profile: full body (height, top y, x for card shots / others, slide-in, echo offset) next to a
    # close-up in a slanted panel (left edge x at mid height for card shots / others, slant, face width,
    # face centre), plus band, huge outlined name and the name card (header / name / role / number)
    flat=dict(height=880, top=104, xcard=930, x=330, slide=700, push=1.03, echo=60, band=380,
              panelCard=1330, panel=1110, slant=110, faceW=330, faceY=470,
              bigName=520, header=300, name=480, nameSize=150, sub=540, no=950, noSize=260),
    face=dict(faceW=360, y0=500, y1=488, offx=150, tilt=8, push=1.06),
    eye=dict(faceW=640, lift=0.12, push=1.08),     # lift: eyes sit this many face widths above the face centre
    # group shots: depth formation instead of a row. slot = [x offset, top y, body height, darken 0..1, blur px];
    # chars[0] is the front (featured) member. Each depth layer pans at its own speed (drift px over the shot).
    duo=dict(slots=[[-210, 105, 1450, 0.0, 0], [290, 135, 1250, 0.22, 2.5]], drift=[90, 45], rise=60, push=1.04),
    lineup=dict(slots=[[0, 105, 1550, 0.0, 0], [-340, 128, 1330, 0.18, 2], [340, 128, 1330, 0.18, 2],
                       [-650, 150, 1150, 0.38, 4.5], [650, 150, 1150, 0.38, 4.5]],
                drift=[110, 60, 60, 30, 30], rise=60, push=1.04, outro=0.96),
    split=dict(panels=5, slant=110, faceW=300),
    pattern=dict(cell=270, icon=210, speed=90, ring=0.8),   # icon circle radius = ring x face width
    hud=dict(icon=190, box=0.85),                            # square crop half-size in face widths
    word=dict(size=190, tracking=250),
    # library pieces. react: bust height / top / x offset from centre (away from the lyric column) / slide-in / push
    react=dict(height=1000, top=95, x=330, slide=260, push=1.04, echo=50),
    # pose: body height / top / x offset / sideways drift (side views) / shrink (back views walk away)
    pose=dict(height=900, top=125, x=230, drift=120, back=0.93),
    # closeup: framed card fitting maxW x maxH, centre x offset / y, tilt (deg), border (px), pop-in scale
    closeup=dict(maxW=1040, maxH=700, x=250, y=520, tilt=3, border=12, pop=1.18),
    # collage: card width, slot = [x, y, tilt] from centre, stagger between cards (s)
    collage=dict(w=540, slots=[[-345, -195, -4], [345, -190, 3], [-330, 200, 2], [355, 205, -3]], y=470, stagger=0.12),
)

TITLE = 'HEADWIND SENSATION'
TITLE_SUB = 'Lumi\u00e9ra \u00b7 virtual idol group'


def build():
    sections, shots, glitch, invert = [], [], [], []
    seen_card = set()
    flip = 1
    feature = 0
    for name, b0, b1, top, bot, inten in SECTIONS:
        t0 = bar(b0)
        t1 = DURATION if b1 is None else bar(b1)
        sections.append(dict(name=name, t0=t0, t1=t1, top=hexrgb(top), bottom=hexrgb(bot), intensity=inten))
        cur = b0
        for i, shot in enumerate(SHOTS[name]):
            typ, who, n = shot[:3]
            opt = shot[3] if len(shot) > 3 else {}
            s0 = bar(cur)
            s1 = DURATION if n is None else bar(cur + n)
            cur = cur + (n or 0)
            ids = list(range(5)) if who == 'all' else [CI[w] for w in who.split(',')] if who else []
            if typ in ('lineup', 'sil'):
                # rotate who stands in front; the next two go to the middle row, the rest to the back
                ids = [(feature + k) % 5 for k in (0, 1, 4, 2, 3)]
                feature += 1
            card = False
            if typ == 'flat' and ids[0] not in seen_card and name != 'FINAL':
                card = True
                seen_card.add(ids[0])
            if inten >= 0.9:
                flash = 0.9 if i == 0 else 0.4
            elif i == 0 and name not in ('INTRO', 'VERSE 1'):
                flash = 0.6
            else:
                flash = 0.0
            if (inten >= 0.9 and i == 0) or typ == 'word':
                glitch.append([round(s0, 3), 0.7, 0.2])
            if inten >= 0.9 and i == 0:
                invert.append(round(s0, 3))
            flip = -flip
            mode = ''
            if typ == 'sil':
                mode = 'glitter' if name == 'OUTRO' else 'dark'
            col = FLAT[CHARS[ids[0]]['id']] if ids else '#000000'
            pal = [hexrgb(v) for v in PALETTE[CHARS[ids[0]]['id']]] if ids else None
            tint = TINTS.get(opt.get('tint', ''))
            shots.append(dict(type=typ, chars=ids, t0=round(s0, 3), t1=round(s1, 3), section=name,
                              dir=flip, card=card, flash=flash, mode=mode, fadeout=(name == 'OUTRO'),
                              flat=hexrgb(col), pal=pal, word=opt.get('word', ''),
                              piece=opt.get('piece', ''), pieces=opt.get('pieces', []),
                              tint=[hexrgb(tint[0]), hexrgb(tint[1])] if tint else None,
                              wind=typ in ('flat', 'face', 'react', 'pose', 'closeup') and not tint))
        if b1 is not None:
            assert cur == b1, (name, cur, b1)
    for i, sh in enumerate(shots):
        if sh['type'] in ('lineup', 'duo'):
            nxt = shots[i + 1] if i + 1 < len(shots) else None
            sh['cho'] = choreo(sh, whip=bool(nxt) and nxt['section'] == sh['section'])
            sh['wind'] = True
    return dict(bpm=BPM, offset=OFFSET, bar=BAR, duration=DURATION, fps=FPS, width=W, height=H,
                title=TITLE, titleSub=TITLE_SUB, frame=FRAME, chars=CHARS, sections=sections, shots=shots,
                glitch=glitch, invert=invert, group=GROUP, wind=wind_streaks(), flares=flares(shots, sections),
                lyrics=lyric_layout(shots), lyric=LYRIC, verticalForms=VERTICAL_FORMS, particles=''.join(sorted(PARTICLES)),
                libSize=lib_sizes(shots))


# Lyrics, transcribed from the song (vocal stem separated with MDX-Net, then Whisper large-v3-turbo per
# vocal phrase; see tools/transcribe.py). Start / end = when the phrase is sung (s). Lines marked "?" in
# the comment were hard to hear: check them against the official lyrics.
# (start, end, text, key word shown huge in the background, 'hit' = chorus title composition)
LYRICS = [
    (10.38, 16.18, '小さなテーブル　広げたノートには', 'ノート'),
    (16.18, 21.28, 'くしゃくしゃの夢が　まだ消えないまま', '夢'),
    (21.70, 24.66, '言い訳並べて', '言い訳'),
    (24.66, 27.46, '明日へと逃げても', '明日'),
    (27.46, 31.30, '胸のざわめきは　ついてくるだけ', '胸'),
    (31.30, 34.76, '転んだ数だけ', '数'),
    (34.76, 37.62, '空を見上げたよ', '空'),
    (37.62, 43.68, '滲んだ街が　ステージに変わる', '街'),
    (43.68, 45.24, '逆風センセーション', '逆風', 'hit'),
    (45.24, 49.12, 'この痛みごと　抱きしめて進むよ', '痛み'),
    (49.12, 53.36, '笑われてもいい　私の', '私'),
    (53.36, 56.20, 'ストーリーは私が描くから', '描く'),
    (56.20, 59.54, '途切れそうな声でも　かすかな光', '光'),
    (59.54, 61.44, '掴んで離さない', '掴'),
    (61.44, 64.10, '運命なんて　書き換えてみせるよ', '運命'),
    (64.10, 69.92, '今ここから', '今'),
    (72.56, 76.42, '朝焼けの駅で映った', '朝焼け'),
    (76.42, 82.60, '横顔が　昨日の私と少し違ってた', '昨日'),
    (82.60, 89.14, '不器用なままでも　握りしめた切符', '切符'),
    (89.14, 94.04, '片道でいいよ　戻らないから', '片道'),
    (94.04, 96.72, 'できない理由を', '理由'),
    (96.72, 99.06, '数えるのはやめた', '数'),
    (99.06, 104.52, '震える指の　扉を叩く', '扉'),                 # ? 指の / 指で
    (104.52, 106.10, '逆風センセーション', '逆風', 'hit'),
    (106.10, 109.78, '眩しすぎる', '眩'),
    (109.78, 113.14, '世界に飛び込む', '世界'),
    (113.14, 117.38, '届かなくていい　届くまで足掻いていたいだけ', '届'),   # ? 届かなくてもいい
    (117.38, 123.54, '遠回りの傷跡が　胸の真ん中で煌めきに変わる', '傷跡'),
    (123.54, 126.56, '確率なんて　全部裏切ってく', '確率'),
    (126.56, 129.00, '私になる', '私'),
    (129.00, 134.30, '聞こえる　あの日の諦めかけた泣き声', '声'),
    (134.30, 139.60, 'まだ終われないって　背中押してく', '背中'),
    (139.60, 145.30, '一人じゃない　孤独ごと連れてゆく', '孤独'),
    (145.30, 147.92, '重ねた日々が', '日々'),
    (147.92, 154.46, '味方になる', '味方'),
    (173.38, 175.00, '逆風センセーション', '逆風', 'hit'),
    (175.00, 179.00, 'この痛みごと　抱きしめて進むよ', '痛み'),
    (179.00, 183.22, '笑われてもいい　私のストーリー', '私'),
    (183.22, 186.00, '私が描くから', '描く'),
    (186.00, 189.56, '途切れそうな声でも　かすかな光', '光'),
    (189.56, 191.60, '掴んで離さない', '掴'),                      # ? a word (夢?) may follow
    (191.60, 193.98, '運命なんて　書き換えてみせるよ', '運命'),
    (193.98, 198.50, '今ここから', '今'),
    (198.50, 202.98, '今ここから　何度だって', '何度'),
    (202.98, 206.42, '始まる', '始'),
    (206.42, 212.00, '拍手の中', '拍手'),                           # ? heard as 「じゃくす/着数」
    (212.00, 214.40, '私は歌うだけ', '歌'),
]

# lyric typography (comp px): vertical columns beside the characters, horizontal lines over group shots
# Kinetic type after the 『はじめての』 trailer (studied frame by frame): every character snaps in within ~0.2 s
# from a tumble / flip / scatter / zoom with accent-coloured echoes, the cascade runs about one character per
# frame, particles (の が に を …) are set smaller than kanji, keywords assemble from horizontal slices, and
# characters leave by flickering out in random order. Huge outlined text drifts behind.
LYRIC = dict(vSize=84, vMax=10, vTop=150, vGap=1.55, hSize=80, hY=930, ghost=0.20, ghostSize=620,
             hitBig=560, hitSub=118, color='#ffffff',
             enter=0.24,          # s for one character to land
             stagMin=0.022, stagMax=0.055,   # cascade step per character
             kana=0.70,           # size of particles relative to kanji
             echo=[0.04, 0.08],   # echo copies this far behind (s)
             exit=0.30,           # flicker-out window at the end of a line
             reenter=0.012, lead=0.1,       # cascade step when a line re-enters after a cut
             bgSize=230, bgAlpha=0.22)
PARTICLES = set('のがにをはへとでもやねよ、。っゃゅょ')
STYLES = ['tumble', 'flip', 'scatter', 'zoom']

VERTICAL_FORMS = {'ー': '｜', '、': '︑', '。': '︒', '「': '﹁', '」': '﹂', '（': '︵', '）': '︶'}


def lyric_place(sh, text, hit):
    """Where a line goes on shot sh: vertical column beside a close-up / profile, else a horizontal line."""
    d = sh['dir']
    parts = text.split('\u3000')
    n = max(len(p) for p in parts)
    mode, x, y, size = 'h', W / 2, LYRIC['hY'], min(LYRIC['hSize'], 1500 / max(1, len(text)))
    if hit:
        mode = 'hit'
    elif sh['type'] in ('face', 'eye', 'flat', 'react', 'pose', 'closeup') and n <= LYRIC['vMax'] * 2:
        mode = 'v'
        size = min(LYRIC['vSize'], 700 / n)
        if sh['type'] == 'flat' and sh['card']:
            # one narrow column between the body and the close-up panel
            size = min(72, 700 / n)
            x = 1250
        else:
            side = W / 2 - d * (660 if sh['type'] == 'flat' else 640)
            x = side + size * LYRIC['vGap'] * (len(parts) - 1) / 2
        y = LYRIC['vTop']
    acc = CHARS[sh['chars'][0]]['accent'] if sh.get('chars') and sh['type'] in ('face', 'eye', 'flat', 'react', 'panel') \
        else '#ff8fc0'
    return dict(mode=mode, parts=parts, x=round(x, 1), y=round(y, 1), size=round(size, 1),
                color=[1, 1, 1], accent=hexrgb(acc) if isinstance(acc, str) else acc,
                ghostX=round(W / 2 + (d * 260 if mode == 'v' else 0), 1))


def lib_sizes(shots):
    """Pixel size of every library piece the shots use (assets/lib/<name>.png), for the AE layout."""
    from PIL import Image
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'lib')
    out = {}
    for sh in shots:
        for name in sh.get('pieces') or ([sh['piece']] if sh.get('piece') else []):
            if name not in out:
                with Image.open(os.path.join(here, name + '.png')) as im:
                    out[name] = list(im.size)
    return out


def column_box(pl):
    """Bounding box of a vertical piece (for the 「 」 corner lines), and particle flags per character."""
    xs, ys = [], []
    for j, part in enumerate(pl['parts']):
        x = pl['x'] - j * pl['size'] * LYRIC['vGap']
        y = pl['y']
        for ch in part:
            cell = pl['size'] * 1.08 * (0.82 if ch in PARTICLES else 1)
            xs.append(x); ys.append(y + cell / 2)
            y += cell
    sz = pl['size']
    return [round(min(xs) - sz * 0.75, 1), round(min(ys) - sz * 0.75, 1), round(max(xs) + sz * 0.75, 1), round(max(ys) + sz * 0.75, 1)]


# Group shots (lineup / duo) are staged like an anime opening instead of a still row:
# members smash in one after another on the beat (back row first, the front member last as the
# hero landing), every landing is an impact (shockwave ring, star burst, focus lines, flash), a virtual
# camera pushes, punches in on the front member and rolls (each depth row with its own parallax),
# accent slash bands sweep the background and the shot ends on a whip pan with directional blur.
GROUP = dict(enter=0.26,        # s for a member to fly in
             echo=[0.05, 0.10],  # accent after-images this far behind during the entrance (s)
             push=1.06,         # slow camera push over the shot
             punch=1.24,        # zoom punch on the front member (shots of 2+ bars)
             roll=3.0,          # camera roll (deg)
             whip=0.20, whipPan=760, whipBlur=140,
             lines=0.22,        # focus lines resting opacity (impacts raise it)
             bandAlpha=0.32, bandW=[300, 170, 90], bandSlant=420,
             lineCount=90, lineIn=[430, 640],   # focus lines: count, inner radius range (px)
             stars=10)                         # star burst size per impact


def beat_at(t, after=True):
    b = 60.0 / BPM
    k = math.ceil((t - OFFSET) / b) if after else math.floor((t - OFFSET) / b)
    return OFFSET + k * b


def choreo(s, whip):
    """Entrances, camera keys, impacts, focus-line opacity keys and slash bands of a group shot."""
    t0, t1, d = s['t0'], s['t1'], s['dir']
    duo = s['type'] == 'duo'
    F = FRAME['duo' if duo else 'lineup']
    G = GROUP
    n = len(F['slots'])
    B = 60.0 / BPM
    long_ = t1 - t0 >= 2 * BAR - 0.01
    step = B / 2 if long_ else B / 4
    order = sorted(range(n), key=lambda k: F['slots'][k][2])        # back row first, front member last
    ent, imp = [None] * n, []
    for j, k in enumerate(order):
        dx, top, hh = F['slots'][k][:3]
        dx = dx * (d if duo else 1)
        ti = t0 + 0.04 + j * step
        hero = k == 0
        side = (1 if dx > 0 else -1) if dx else (-d if duo else 0)
        if hero:
            ent[k] = [round(ti, 3), 0, -40, 1.6, d * 6]        # drops in from the camera
        else:
            ent[k] = [round(ti, 3), side * 1150, -120 if j % 2 else 90, 1.18, side * 16]
        acc = CHARS[s['chars'][k]]['accent']
        imp.append([round(ti + G['enter'] * 0.6, 3), round(W / 2 + dx, 1), round(top + hh * 0.30, 1), acc, 1.0 if hero else 0.5])
    # camera: [t, zoom, pan x, pan y, roll]
    te = max(e[0] for e in ent) + G['enter'] + 0.1
    tw = t1 - G['whip'] if whip else t1
    cam = [[t0, 1.0, 0, 0, 0], [te, 1.0, 0, 0, 0]]
    hx, htop, hh = F['slots'][0][0] * (d if duo else 1), F['slots'][0][1], F['slots'][0][2]
    face = (W / 2 + hx, htop + hh * 0.13)
    if long_:
        tp = beat_at(t0 + (t1 - t0) * 0.55)
        if tp > tw - 0.6:
            tp = beat_at(tw - 0.6, after=False)
        z = G['punch']
        # keep the front member's face at (W/2, 380) after the punch
        px, py = (face[0] - W / 2) * z - 0, (face[1] - H / 2) * z - (380 - H / 2)
        cam += [[tp - 0.02, G['push'] * 0.5 + 0.5, 0, 0, -d * G['roll'] * 0.4],
                [tp + 0.12, z, px, py, d * G['roll']],
                [tw, z * 1.04, px * 1.04, py * 1.04, d * G['roll'] * 1.3]]
        imp.append([round(tp + 0.06, 3), round(W / 2, 1), 380.0, CHARS[s['chars'][0]]['accent'], 0.8])
    else:
        cam += [[tw, G['push'], 0, 0, -d * G['roll'] * 0.6]]
    if whip:
        lz = cam[-1]
        cam.append([t1, lz[1] * 1.12, lz[2] - d * G['whipPan'], lz[3], lz[4] - d * 4])
    cam = [[round(c[0], 3)] + [round(v, 4) for v in c[1:]] for c in cam]
    # focus lines opacity: resting level, a peak on every impact fading over 0.4 s (sampled at every corner)
    def fl(t):
        v = G['lines'] * min(1.0, (t - t0) / 0.08)
        for ti, x, y, col, st in imp:
            if ti <= t:
                v += 0.7 * st * max(0.0, 1 - (t - ti) / 0.4)
        return min(1.0, v)
    pts = {t0, t0 + 0.08, t1}
    for ti, *_ in imp:
        pts |= {ti - 0.01, ti, ti + 0.4}
    focus = [[round(t, 3), round(fl(t), 3)] for t in sorted(pts) if t0 <= t <= t1]
    cols = [CHARS[s['chars'][k]]['accent'] for k in (0, 1, 2 if n > 2 else 0)]
    bands = [[cols[i], G['bandW'][i], round(-260 + 300 * i, 1)] for i in range(3)]
    return dict(ent=ent, cam=cam, imp=imp, focus=focus, bands=bands, whip=[round(tw, 3), round(t1, 3)] if whip else None)


def sung_times():
    """Per line, one time per non-space character: when it is sung (tools/align_lyrics.py)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lyric_timing.json')
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8') as f:
        ct = json.load(f)
    return ct if len(ct) == len(LYRICS) else None


def lyric_layout(shots):
    """One entry per (line, shot) piece: a line that runs over a cut moves to the new shot's layout at the cut.
    t0 / sung / t1 drive the letter timing of the whole line; in / out are when this piece is on screen."""
    out = []
    CT = sung_times()
    for i, ly in enumerate(LYRICS):
        a, b, text, key = ly[:4]
        n = len([ch for ch in text if ch not in ' \u3000'])
        if CT:
            ct = CT[i]
        else:   # even cascade over the first 30 % of the line
            st = min(LYRIC['stagMax'], max(LYRIC['stagMin'], (b - a) * 0.3 / max(1, n)))
            ct = [round(a + 0.04 + k * st, 3) for k in range(n)]
        hit = len(ly) > 4 and ly[4] == 'hit'
        nxt = LYRICS[i + 1][0] if i + 1 < len(LYRICS) else DURATION
        t1 = min(b + 0.6, nxt - 0.05)
        cuts = [a - 0.1] + [s['t0'] for s in shots if a - 0.1 < s['t0'] < t1 - 0.05 and not hit] + [t1]
        for k in range(len(cuts) - 1):
            c0, c1 = cuts[k], cuts[k + 1]
            sh = next((s for s in shots if s['t0'] <= c0 + 0.02 < s['t1']), shots[-1])
            pl = lyric_place(sh, text, hit)
            out.append(dict(t0=round(a, 3), sung=round(b, 3), t1=round(t1, 3), inT=round(c0, 3), outT=round(c1, 3),
                            first=k == 0, last=k == len(cuts) - 2, text=text, key=key, seed=i, ct=ct,
                            style='slice' if hit else STYLES[(i * 3 + k) % len(STYLES)],
                            flags=''.join('1' if ch in PARTICLES else '0' for ch in text if ch not in ' \u3000'),
                            box=column_box(pl) if pl['mode'] == 'v' else None,
                            ghost=[pl.pop('ghostX'), 560], ghostSize=round(min(LYRIC['ghostSize'], 1650 / len(key)), 1),
                            **pl))
    return out


def flares(shots, sections):
    """Lens flare passes: [t0, t1, [x0, y0], [x1, y1], peak brightness %]. They must not overlap.
    Profile shots: a flare slides along the top of the close-up panel edge. Chorus openings: a burst.
    Outro: a sweep across the title."""
    F = FRAME['flat']
    out = []
    for s in shots:
        if s['type'] == 'flat':
            sd = 1 if s['card'] else s['dir']
            px = F['panelCard'] if s['card'] else F['panel']
            x0 = W / 2 + sd * (px + F['slant'] - W / 2)
            out.append([s['t0'] + 0.2, s['t1'], [x0, 140], [x0 - sd * 220, 170], 110])
        elif s['flash'] >= 0.9:
            out.append([s['t0'], min(s['t1'], s['t0'] + 2.6), [W * 0.86, 112], [W * 0.66, 118], 130])
    t0 = sections[-1]['t0'] + 3.0
    out.append([t0, t0 + 3.5, [W * 0.18, H / 2 - 110], [W * 0.82, H / 2 - 110], 90])
    out.sort()
    for a, b in zip(out, out[1:]):
        assert a[1] <= b[0], (a, b)
    return [[round(f[0], 3), round(f[1], 3), [round(v, 1) for v in f[2]], [round(v, 1) for v in f[3]], f[4]] for f in out]


def wind_streaks(n=30, seed=11):
    """Headwind streaks for the FX_Wind precomp: [y, length, thickness, speed px/s, phase px, opacity 0..1]."""
    import random
    r = random.Random(seed)
    return [[round(r.uniform(110, 970), 1), round(r.uniform(160, 720), 1), round(r.uniform(1.5, 4.5), 2),
             round(r.uniform(1700, 3400), 1), round(r.uniform(0, 5000), 1), round(r.uniform(0.12, 0.5), 3)]
            for _ in range(n)]


if __name__ == '__main__':
    import json
    d = build()
    for s in d['shots']:
        print(f"{s['t0']:7.2f}-{s['t1']:7.2f} {s['section']:<11} {s['type']:<7} {[CHARS[i]['id'] for i in s['chars']]}"
              + (' [card]' if s['card'] else '') + (f" flash={s['flash']}" if s['flash'] else '')
              + (' tint' if s['tint'] else '') + (f" '{s['word']}'" if s['word'] else ''))
    print(len(d['shots']), 'shots')
