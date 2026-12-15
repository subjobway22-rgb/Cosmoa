"""MV timeline: the one place where sections, shots and colours are defined.

Both the After Effects script (MV_HeadwindSensation.jsx) and the preview
renderer (render_preview.py) are generated/driven from this data, so edit
here and run build_jsx.py again to re-time the whole video.

Coordinates are in a 1920x1080 comp. Times are seconds.
"""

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
CHARS = [
    dict(id='noir',     file='01_noir.png',     no='01', label='NOIR',    sub='black lily',      face=[0.52, 0.115], accent=hexrgb('#b9a8ff')),
    dict(id='glasses',  file='02_glasses.png',  no='02', label='AZURE',   sub='quiet sky',       face=[0.45, 0.115], accent=hexrgb('#7fb2ff')),
    dict(id='twintail', file='03_twintail.png', no='03', label='CHERRY',  sub='first wind',      face=[0.47, 0.135], accent=hexrgb('#ff8fc0')),
    dict(id='fox',      file='04_fox.png',      no='04', label='KITSUNE', sub='white blossom',   face=[0.49, 0.145], accent=hexrgb('#ffd2ea')),
    dict(id='ribbon',   file='05_ribbon.png',   no='05', label='SCARLET', sub='red promise',     face=[0.48, 0.135], accent=hexrgb('#ff4060')),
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

# Flat background colour used behind each character in 'flat' and 'pattern' shots
FLAT = {'noir': '#a8285e', 'glasses': '#0b0f86', 'twintail': '#5b23a8', 'fox': '#c26460', 'ribbon': '#2a8bd0'}

# Duotone tints (black -> white), like the reference's orange / cyan / violet grades
TINTS = {
    'orange': ('#220400', '#ffb070'),
    'cyan':   ('#001826', '#aef6ff'),
    'violet': ('#12002a', '#e6b8ff'),
    'green':  ('#001a0c', '#d6ff9a'),
    'blue':   ('#00062a', '#9fc0ff'),
}

# Shot list per section: (type, chars, bars[, options])
#   eye     - extreme close-up of the eyes (stepped motion)
#   hud     - HUD title card: rotating rings, title, then names + portrait frames
#   flat    - one character, full body, on a flat colour, slides in (stepped motion)
#   face    - tilted, off-centre close-up (stepped motion)
#   duo     - two characters side by side
#   lineup  - all five, group slowly rotates
#   split   - five slanted panels, one face each
#   pattern - scrolling tiled face icons on a flat colour
#   word    - one glowing word on black
#   sil     - all five as silhouettes (break: dark on white; outro: glitter fill)
# options: tint=<name in TINTS>, word='TEXT'
SHOTS = {
    'INTRO':      [('eye', 'noir', 1, dict(tint='orange')), ('hud', 'all', 2)],
    'VERSE 1':    [('flat', 'glasses', 2), ('face', 'glasses', 2), ('flat', 'noir', 2), ('face', 'noir', 2, dict(tint='violet'))],
    'PRE-CHORUS': [('flat', 'twintail', 1), ('face', 'twintail', 1), ('flat', 'ribbon', 1), ('word', '', 1, dict(word='HEADWIND'))],
    'CHORUS 1':   [('lineup', 'all', 2), ('split', 'all', 1), ('face', 'fox', 1, dict(tint='cyan')), ('face', 'ribbon', 1),
                   ('pattern', 'fox', 1), ('duo', 'twintail,fox', 1), ('face', 'noir', 1, dict(tint='violet')), ('lineup', 'all', 1)],
    'VERSE 2':    [('flat', 'fox', 2), ('face', 'fox', 2), ('flat', 'ribbon', 2), ('face', 'ribbon', 2, dict(tint='cyan')),
                   ('duo', 'noir,ribbon', 2)],
    'BREAK':      [('sil', 'all', 2)],
    'CHORUS 2':   [('lineup', 'all', 2), ('face', 'noir', 1), ('face', 'glasses', 1, dict(tint='cyan')), ('split', 'all', 1),
                   ('face', 'twintail', 1, dict(tint='violet')), ('face', 'fox', 1), ('pattern', 'noir', 1),
                   ('flat', 'glasses', 1), ('flat', 'twintail', 1), ('duo', 'glasses,noir', 2), ('duo', 'twintail,ribbon', 2),
                   ('lineup', 'all', 2)],
    'BRIDGE':     [('word', '', 1, dict(word='SENSATION')), ('flat', 'fox', 1), ('face', 'fox', 2, dict(tint='blue'))],
    'FINAL':      [('lineup', 'all', 3), ('split', 'all', 1), ('face', 'ribbon', 1), ('face', 'noir', 1, dict(tint='green')),
                   ('face', 'twintail', 1), ('face', 'glasses', 1, dict(tint='cyan')), ('face', 'fox', 1),
                   ('pattern', 'ribbon', 1), ('flat', 'noir', 1), ('flat', 'glasses', 1), ('flat', 'twintail', 1),
                   ('duo', 'fox,ribbon', 2), ('duo', 'noir,glasses', 2), ('lineup', 'all', 2)],
    'OUTRO':      [('sil', 'all', None)],
}

# framing in comp pixels (kept clear of the 90px letterbox bars)
FRAME = dict(
    flat=dict(height=780, y=575, slide=1100, push=1.04),
    face=dict(region=0.15, y0=520, y1=505, offx=170, tilt=9, push=1.07),  # region = fraction of PNG height filling the frame
    eye=dict(region=0.06, lift=0.012, push=1.10),
    duo=dict(height=860, y=560, x0=360, x1=320, push=1.04),
    lineup=dict(height=850, y=562, rise=90, gap=345, push=1.035, outro=0.92, roll=2.5),
    split=dict(panels=5, slant=110, region=0.2),
    pattern=dict(cell=270, icon=210, speed=90, face_r=0.07),
    word=dict(size=190, tracking=250),
)
STEP_FPS = 12   # 'stepped' shots animate on twos, like the reference

TITLE = 'HEADWIND SENSATION'
TITLE_SUB = 'an anime power ballad'


def build():
    sections, shots, glitch, invert = [], [], [], []
    seen_card = set()
    flip = 1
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
            if inten >= 0.9 or typ in ('word', 'split', 'eye'):
                glitch.append([round(s0, 3), 0.9 if i == 0 else 0.6, 0.25])
            if inten >= 0.9 and i == 0:
                invert.append(round(s0, 3))
            flip = -flip
            mode = ''
            if typ == 'sil':
                mode = 'glitter' if name == 'OUTRO' else 'dark'
            col = FLAT[CHARS[ids[0]]['id']] if ids else '#000000'
            tint = TINTS.get(opt.get('tint', ''))
            shots.append(dict(type=typ, chars=ids, t0=round(s0, 3), t1=round(s1, 3), section=name,
                              dir=flip, card=card, flash=flash, mode=mode, fadeout=(name == 'OUTRO'),
                              flat=hexrgb(col), word=opt.get('word', ''),
                              tint=[hexrgb(tint[0]), hexrgb(tint[1])] if tint else None,
                              stepped=typ in ('eye', 'flat', 'face')))
        if b1 is not None:
            assert cur == b1, (name, cur, b1)
    return dict(bpm=BPM, offset=OFFSET, bar=BAR, duration=DURATION, fps=FPS, width=W, height=H, stepFps=STEP_FPS,
                title=TITLE, titleSub=TITLE_SUB, frame=FRAME, chars=CHARS, sections=sections, shots=shots,
                glitch=glitch, invert=invert)


if __name__ == '__main__':
    import json
    d = build()
    for s in d['shots']:
        print(f"{s['t0']:7.2f}-{s['t1']:7.2f} {s['section']:<11} {s['type']:<7} {[CHARS[i]['id'] for i in s['chars']]}"
              + (' [card]' if s['card'] else '') + (f" flash={s['flash']}" if s['flash'] else '')
              + (' tint' if s['tint'] else '') + (f" '{s['word']}'" if s['word'] else ''))
    print(len(d['shots']), 'shots')
