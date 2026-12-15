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
SHOTS = {
    'INTRO':      [('eye', 'noir', 1, dict(tint='orange')), ('hud', 'all', 2)],
    # members are introduced in order 01..05 before the first chorus
    'VERSE 1':    [('flat', 'noir', 2), ('face', 'noir', 1), ('flat', 'glasses', 2), ('face', 'glasses', 1),
                   ('flat', 'twintail', 2)],
    'PRE-CHORUS': [('flat', 'fox', 1.5), ('flat', 'ribbon', 1.5), ('word', '', 1, dict(word='HEADWIND'))],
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
                              tint=[hexrgb(tint[0]), hexrgb(tint[1])] if tint else None,
                              wind=typ in ('flat', 'face') and not tint))
        if b1 is not None:
            assert cur == b1, (name, cur, b1)
    return dict(bpm=BPM, offset=OFFSET, bar=BAR, duration=DURATION, fps=FPS, width=W, height=H,
                title=TITLE, titleSub=TITLE_SUB, frame=FRAME, chars=CHARS, sections=sections, shots=shots,
                glitch=glitch, invert=invert, wind=wind_streaks(), flares=flares(shots, sections))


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
