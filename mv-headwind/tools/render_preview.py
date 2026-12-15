"""Approximate preview of the After Effects comp, rendered with numpy/PIL + ffmpeg.

It follows the same timeline (timeline.py) and the same placement maths as
MV_HeadwindSensation.jsx, so you can check timing and framing without AE.
It is a preview, not the final render: AE's glow, blur and type look better.

usage:
  python3 render_preview.py out.mp4                 # whole song, 960x540
  PREVIEW_SCALE=0.6667 python3 render_preview.py out.mp4   # 1280x720
  python3 render_preview.py out.mp4 --from 40 --to 60
  python3 render_preview.py sheet.png --stills 5 20 45 ...
"""
import argparse, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from timeline import build

D = build()
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
K = float(os.environ.get('PREVIEW_SCALE', '0.5'))   # preview scale (0.5: 1920x1080 -> 960x540)
PW, PH = int(D['width'] * K), int(D['height'] * K)
FPS = D['fps']
W, H = D['width'], D['height']


def font(size, bold=True):
    for p in ['/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if os.path.exists(p):
            return ImageFont.truetype(p, max(6, int(size)))
    return ImageFont.load_default()


JPFONT = {}
JP_PATHS = ['/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc']


def font_jp(size):
    """Bold Mincho (Noto Serif CJK JP) for the lyrics."""
    sz = max(6, int(size))
    if sz not in JPFONT:
        p = next((q for q in JP_PATHS if os.path.exists(q)), None)
        JPFONT[sz] = ImageFont.truetype(p, sz, index=0) if p else font(sz / K)
    return JPFONT[sz]


# ------------------------------------------------------------------ sprites
SPR, GLOW, FACE, FGLOW, SIL = [], [], [], [], {}


GPAD = 110   # glow canvas margin, so the blur is not clipped into a rectangle


def glow_of(im, accent):
    a = Image.new('L', (im.width + 2 * GPAD, im.height + 2 * GPAD), 0)
    a.paste(im.getchannel('A'), (GPAD, GPAD))
    a = a.filter(ImageFilter.GaussianBlur(35))
    g = Image.new('RGBA', a.size, tuple(int(v * 255) for v in accent) + (0,))
    g.putalpha(a.point(lambda v: int(v * 0.75)))
    return g


for c in D['chars']:
    im = Image.open(os.path.join(ASSETS, 'chars', c['file'])).convert('RGBA')
    SPR.append(im)
    GLOW.append(glow_of(im, c['accent']))
    fim = Image.open(os.path.join(ASSETS, 'chars', c['faceFile'])).convert('RGBA')
    FACE.append(fim)
    FGLOW.append(glow_of(fim, c['accent']))
SILCOL = {'dark': (26, 20, 64)}


def silhouette(ci, mode):
    key = (ci, mode)
    if key not in SIL:
        im = SPR[ci]
        col = SILCOL[mode] if mode in SILCOL else tuple(int(v * 255) for v in D['chars'][ci]['accent'])
        s = Image.new('RGBA', im.size, col + (0,))
        s.putalpha(im.getchannel('A'))
        SIL[key] = s
    return SIL[key]


# ----------------------------------------------------------------- helpers
def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def kf(times, values, t, ease=True):
    if t <= times[0]:
        return values[0]
    if t >= times[-1]:
        return values[-1]
    for i in range(len(times) - 1):
        if times[i] <= t <= times[i + 1]:
            u = (t - times[i]) / max(1e-6, times[i + 1] - times[i])
            if ease:
                u = smooth(u)
            a, b = values[i], values[i + 1]
            if isinstance(a, (list, tuple)):
                return [x + (y - x) * u for x, y in zip(a, b)]
            return a + (b - a) * u
    return values[-1]


def section_at(t):
    for i, s in enumerate(D['sections']):
        if s['t0'] <= t < s['t1']:
            return i
    return len(D['sections']) - 1


def bg_colors(t):
    secs = D['sections']
    i = section_at(t)
    top, bot = secs[i]['top'], secs[i]['bottom']
    if i > 0 and t < secs[i]['t0'] + 0.45:
        p = secs[i - 1]
        u = (t - (secs[i]['t0'] - 0.15)) / 0.6
        top = kf([0, 1], [p['top'], top], u, False)
        bot = kf([0, 1], [p['bottom'], bot], u, False)
    elif i + 1 < len(secs) and t > secs[i + 1]['t0'] - 0.15:
        n = secs[i + 1]
        u = (t - (n['t0'] - 0.15)) / 0.6
        top = kf([0, 1], [top, n['top']], u, False)
        bot = kf([0, 1], [bot, n['bottom']], u, False)
    return np.array(top), np.array(bot)


def beat_pulse(t):
    b = (t - D['offset']) * D['bpm'] / 60
    return 0.0 if b < 0 else math.exp(-(b - math.floor(b)) * 5)


YY, XX = np.mgrid[0:PH, 0:PW].astype(np.float32)
GRAD = (YY / (PH - 1))[..., None]
cx, cy, rx, ry = PW / 2, PH / 2, PW * 0.6, PH * 0.65
dv = np.sqrt(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)
VIG = (1 - 0.55 * np.clip((dv - 0.7) / 0.6, 0, 1) ** 1.5)[..., None]

# rays sprite
RS = 1800
rays = Image.new('L', (RS, RS), 0)
dr = ImageDraw.Draw(rays)
for i in range(16):
    a = math.radians(i * 22.5)
    w = math.radians(2.2)
    pts = [(RS / 2, RS / 2)] + [(RS / 2 + math.sin(a + s) * RS, RS / 2 - math.cos(a + s) * RS) for s in (-w, w)]
    dr.polygon(pts, fill=255)
rays = rays.filter(ImageFilter.GaussianBlur(14))

# particles (same distributions as the AE expressions)
rng = np.random.default_rng(7)
NP = 70
P_x0 = rng.uniform(0, W, NP); P_sp = rng.uniform(25, 110, NP); P_ph = rng.uniform(0, 2000, NP)
P_amp = rng.uniform(10, 70, NP); P_fr = rng.uniform(0.2, 0.8, NP); P_sc = rng.uniform(25, 160, NP)
P_op = rng.uniform(35, 100, NP); P_tw = rng.uniform(1, 4, NP)
P_col = np.array([[1, 1, 1], [1, 0.75, 0.88], [1, 0.9, 0.65]])[np.arange(NP) % 3]


def particles(frame, t, gain, scale=1.0, blur_r=1.0):
    span = H + 200
    y = H + 100 - ((t * P_sp + P_ph) % span)
    x = P_x0 + np.sin(t * P_fr + np.arange(NP) + 1) * P_amp
    if scale != 1.0:
        x = W / 2 + (x - W / 2) * scale
        y = H / 2 + (y - H / 2) * scale
    op = P_op * (0.55 + 0.45 * np.sin(t * P_tw + np.arange(NP) + 1)) / 100 * gain
    rad = 6 * P_sc / 100 * scale * K * blur_r
    for i in range(NP):
        px, py, r = x[i] * K, y[i] * K, max(0.8, rad[i])
        x0, x1 = int(px - 3 * r), int(px + 3 * r) + 1
        y0, y1 = int(py - 3 * r), int(py + 3 * r) + 1
        if x1 < 0 or y1 < 0 or x0 >= PW or y0 >= PH:
            continue
        x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(PW, x1), min(PH, y1)
        gx = XX[y0c:y1c, x0c:x1c] - px
        gy = YY[y0c:y1c, x0c:x1c] - py
        a = np.exp(-(gx * gx + gy * gy) / (2 * (r * 0.6) ** 2)) * op[i]
        frame[y0c:y1c, x0c:x1c] += a[..., None] * P_col[i]


MIP = {}


def mip(img, level):
    """img reduced by 2**level with a proper filter (bilinear affine alone aliases when shrinking)."""
    if level <= 0:
        return img
    key = (id(img), level)
    if key not in MIP:
        f = 2 ** level
        MIP[key] = (img, img.resize((max(1, round(img.width / f)), max(1, round(img.height / f))), Image.LANCZOS))
    return MIP[key][1]


def paste(frame, img, anchor, pos, scale, opacity, rot=0.0, poly=None, tint=None, glitter=None, dim=0.0):
    """Composite an RGBA PIL image placed like an AE layer (anchor/pos/scale%/rotation in degrees).
    poly: screen-space polygon (comp px) used as a mask."""
    if opacity <= 0.001:
        return
    s = scale / 100.0
    level = int(math.floor(math.log2(1.0 / (s * K)) + 0.3)) if s * K < 0.8 else 0
    if level > 0:
        f = 2 ** level
        img = mip(img, level)
        anchor = (anchor[0] / f, anchor[1] / f)
        s *= f
    th = math.radians(rot)
    co, si = math.cos(th), math.sin(th)
    a, b = co / (K * s), si / (K * s)
    d, e = -si / (K * s), co / (K * s)
    c = anchor[0] - (co * pos[0] + si * pos[1]) / s
    f = anchor[1] - (-si * pos[0] + co * pos[1]) / s
    out = img.transform((PW, PH), Image.AFFINE, (a, b, c, d, e, f), resample=Image.BILINEAR)
    arr = np.asarray(out, dtype=np.float32) / 255.0
    al = arr[..., 3:4] * opacity
    rgb = arr[..., :3]
    if poly is not None:
        m = Image.new('L', (PW, PH), 0)
        ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in poly], fill=255)
        al = al * (np.asarray(m, dtype=np.float32) / 255.0)[..., None]
    if dim:
        rgb = rgb * (1 - dim)
    if tint is not None:
        rgb = duotone(rgb, tint)
    if glitter is not None:
        n = np.random.default_rng(int(glitter * 1000)).random((PH, PW, 1)).astype(np.float32)
        rgb = np.clip(rgb * (0.75 + 0.6 * n), 0, 1)
    frame *= (1 - al)
    frame += rgb * al


def duotone(rgb, tint):
    lum = (rgb[..., 0:1] * 0.299 + rgb[..., 1:2] * 0.587 + rgb[..., 2:3] * 0.114)
    b, w = np.array(tint[0], np.float32), np.array(tint[1], np.float32)
    return b + (w - b) * lum


def face_px(ci):
    return D['chars'][ci]['faceW'] * FACE[ci].size[0]


def face_anchor(ci, lift=0.0):
    w, h = FACE[ci].size
    f = D['chars'][ci]['face']
    return (f[0] * w, f[1] * h - lift * face_px(ci))


def rot2(v, deg):
    th = math.radians(deg)
    return (v[0] * math.cos(th) - v[1] * math.sin(th), v[0] * math.sin(th) + v[1] * math.cos(th))


def shot_at(t):
    for s in D['shots']:
        if s['t0'] <= t < s['t1']:
            return s
    return D['shots'][-1]


def char_layers(s, t):
    """Yield paste() kwargs for the characters of shot s, bottom to top."""
    I = D['sections'][section_at(t)]['intensity']
    FR = 1.0 / FPS
    t0, t1, d = s['t0'], s['t1'], s['dir']
    # no shake: only a gentle beat pulse in the loud sections
    pul = 1 + 0.012 * beat_pulse(t) * max(0.0, (I - 0.5) / 0.5)
    FRM = D['frame']
    out = []
    typ = s['type']
    if typ == 'eye':
        F = FRM['eye']; ci = s['chars'][0]
        sc = F['faceW'] / face_px(ci) * 100
        out.append(dict(ci=ci, face=True, anchor=face_anchor(ci, F['lift']), pos=kf([t0, t1], [[W / 2, H / 2], [W / 2, H / 2 - 10]], t),
                        scale=kf([t0, t1], [sc, sc * F['push']], t), rot=kf([t0, t1], [-3 * d, 2 * d], t), opacity=1.0))
    elif typ == 'flat':
        F = FRM['flat']; ci = s['chars'][0]; w, h = SPR[ci].size
        sc = F['height'] / h * 100
        xc = profile_x(s)
        scl = kf([t0, t1], [sc, sc * F['push']], t)
        sway = 0.0

        def ppos(tt):
            return kf([t0, t0 + 0.55, t1], [[xc + F['slide'], F['top']], [xc + 25, F['top']], [xc - 25, F['top']]], tt)
        ep = ppos(t - 0.1)
        out.append(dict(ci=ci, anchor=(w / 2, 0), pos=(ep[0] + F['echo'], ep[1]), scale=scl, rot=sway,
                        opacity=0.35, sil='echo', noglow=True))
        out.append(dict(ci=ci, anchor=(w / 2, 0), pos=ppos(t), scale=scl, rot=sway, opacity=1.0, glow=0.6))
    elif typ == 'face':
        F = FRM['face']; ci = s['chars'][0]
        sc = F['faceW'] / face_px(ci) * 100
        pos = kf([t0, t1], [[W / 2 + d * F['offx'], F['y0']], [W / 2 + d * (F['offx'] - 40), F['y1']]], t)
        out.append(dict(ci=ci, face=True, anchor=face_anchor(ci), pos=pos, scale=kf([t0, t1], [sc, sc * F['push']], t),
                        rot=kf([t0, t1], [d * F['tilt'], d * (F['tilt'] - 3)], t),
                        opacity=kf([t0, t0 + 2 * FR], [0, 1], t, False)))
    elif typ in ('duo', 'lineup', 'sil'):
        out += formation(s, t)
    elif typ == 'split':
        F = FRM['split']; n = F['panels']; pw = W / n

        def bx(k, top):
            if k == 0:
                return -300
            if k == n:
                return W + 300
            return k * pw + (F['slant'] / 2 if top else -F['slant'] / 2)
        for i in range(n):
            ci = s['chars'][i % len(s['chars'])]
            sc = F['faceW'] / face_px(ci) * 100
            fin = ((i + 0.5) * pw, H * 0.48)
            d0 = t0 + i * 0.05
            pos = kf([d0, d0 + 0.35], [[fin[0], fin[1] + (-H if i % 2 else H)], list(fin)], t)
            dy = pos[1] - fin[1]
            poly = [(bx(i, 1), -10 + dy), (bx(i + 1, 1), -10 + dy), (bx(i + 1, 0), H + 10 + dy), (bx(i, 0), H + 10 + dy)]
            out.append(dict(ci=ci, face=True, anchor=face_anchor(ci), pos=pos, scale=sc, opacity=1.0, poly=poly, plain=True))
    for o in out:
        ci = o['ci']
        pos, scl = o['pos'], o['scale']
        if not o.get('plain'):
            scl = scl * pul
        kw = dict(anchor=o['anchor'], pos=pos, scale=scl, opacity=o['opacity'], rot=o.get('rot', 0.0), poly=o.get('poly'),
                  dim=o.get('dim', 0.0))
        gkw = dict(kw, anchor=(kw['anchor'][0] + GPAD, kw['anchor'][1] + GPAD))
        if o.get('face'):
            yield dict(gkw, img=FGLOW[ci], opacity=kw['opacity'] * D['chars'][ci]['glow'])
            yield dict(kw, img=FACE[ci])
            continue
        if not o.get('noglow'):
            yield dict(gkw, img=GLOW[ci], opacity=kw['opacity'] * o.get('glow', 1.0) * D['chars'][ci]['glow'])
        img = silhouette(ci, o['sil']) if o.get('sil') else SPR[ci]
        if o.get('blur'):
            img, pad = blurred(img, o['blur'] / (scl / 100.0))
            kw['anchor'] = (kw['anchor'][0] + pad, kw['anchor'][1] + pad)
        if o.get('sil'):
            yield dict(kw, img=img, glitter=(t if o['sil'] == 'glitter' else None))
        else:
            yield dict(kw, img=img)


BLUR = {}


def blurred(img, r):
    """img blurred by r image pixels (cached; r rounded to 2 px steps)."""
    r = max(1, int(round(r / 2.0)) * 2)
    key = (id(img), r)
    if key not in BLUR:
        pad = 3 * r     # blur on a padded canvas so the edges are not clipped into straight lines
        c = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
        c.paste(img, (pad, pad))
        BLUR[key] = (img, c.filter(ImageFilter.GaussianBlur(r)), pad)
    return BLUR[key][1], BLUR[key][2]


def formation(s, t):
    """Group shots (duo / lineup / sil): members overlap in depth rows instead of standing in a line.
    Returned back row first. Each row pans at its own speed; members rise in, back to front."""
    F = D['frame']['duo' if s['type'] == 'duo' else 'lineup']
    t0, t1, d = s['t0'], s['t1'], s['dir']
    n = len(F['slots'])
    order = sorted(range(n), key=lambda k: -F['slots'][k][2])[::-1]   # smallest (back) first
    out = []
    for rank, k in enumerate(order):
        dx, top, hh, dim, bl = F['slots'][k]
        ci = s['chars'][k]
        w, h = SPR[ci].size
        sc = hh / h * 100
        x = W / 2 + dx * (d if s['type'] == 'duo' else 1)
        dr = F['drift'][k]
        d1 = t0 + rank * 0.06
        dur = max(0.6, t1 - d1)
        xa, xb = x + d * dr / 2, x - d * dr / 2
        pos = kf([d1, d1 + 0.5, t1], [[xa, top + F['rise']], [xa + (xb - xa) * 0.5 / dur, top], [xb, top]], t)
        if s['fadeout']:
            op = kf([d1, d1 + 0.6, t0 + 2.4, t0 + 3.2], [0, 1, 1, 0], t)
            send = sc * F['outro']
        else:
            op = kf([d1, d1 + 0.3], [0, 1], t, False)
            send = sc * F['push']
        sil = s['mode'] if s['type'] == 'sil' else None
        out.append(dict(ci=ci, anchor=(w / 2, 0), pos=pos, scale=kf([t0, t1], [sc, send], t), opacity=op,
                        sil=sil, dim=0.0 if sil else dim, blur=bl, glow=1.0 - dim))
    return out


SILCOL['glitter'] = (122, 92, 255)


# ------------------------------------------------------------ profile shots
def profile_x(s):
    """x of the full body."""
    F = D['frame']['flat']
    return F['xcard'] if s['card'] else W / 2 - s['dir'] * F['x']


def panel_side(s):
    """(side, edge x): the close-up panel is on the right (side 1) or left (-1); edge x is for side 1."""
    F = D['frame']['flat']
    return (1, F['panelCard']) if s['card'] else (s['dir'], F['panel'])


def mx(sd, x):
    return x if sd > 0 else W - x


def panel_poly(s, dx):
    F = D['frame']['flat']
    sd, px = panel_side(s)
    pts = [(px + F['slant'], 80), (W + 60, 80), (W + 60, H - 80), (px - F['slant'], H - 80)]
    return [(mx(sd, x) + dx, y) for x, y in pts]


def panel_dx(s, t):
    sd, _ = panel_side(s)
    return sd * kf([s['t0'], s['t0'] + 0.45], [700, 0], t)


def profile_panel(fr, s, t):
    """Close-up of the same character in a slanted panel, with a glowing accent edge."""
    F = D['frame']['flat']
    ci = s['chars'][0]
    acc = np.array(D['chars'][ci]['accent'], np.float32)
    sd, px = panel_side(s)
    dx = panel_dx(s, t)
    poly = panel_poly(s, dx)
    m = Image.new('L', (PW, PH), 0)
    ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in poly], fill=255)
    a = np.asarray(m, dtype=np.float32)[..., None] / 255.0
    col = np.array(s['pal'][1], np.float32) * 0.75 + acc * 0.25
    fr = fr * (1 - a) + col * (1 - 0.45 * GRAD) * a
    cx = mx(sd, (px + W) / 2 + 40) + dx
    sc = F['faceW'] / face_px(ci) * 100
    paste(fr, FACE[ci], anchor=face_anchor(ci), pos=(cx, F['faceY']), scale=sc, opacity=1.0, poly=poly)
    e = Image.new('L', (PW, PH), 0)
    de = ImageDraw.Draw(e)
    (x0, y0), (x1, y1) = poly[0], poly[3]
    de.line([(x0 * K, y0 * K), (x1 * K, y1 * K)], fill=255, width=max(1, int(6 * K)))
    off = -sd * 22
    de.line([((x0 + off) * K, y0 * K), ((x1 + off) * K, y1 * K)], fill=110, width=max(1, int(2 * K)))
    eg = np.asarray(e.filter(ImageFilter.GaussianBlur(14 * K)), dtype=np.float32)[..., None] / 255.0
    ea = np.asarray(e, dtype=np.float32)[..., None] / 255.0
    fr += acc * eg * 1.6 + (acc * 0.5 + 0.5) * ea
    return fr


def lens_flare(fr, t):
    """Approximation of AE's Lens Flare (50-300mm zoom): core, halo, anamorphic streak, ring, ghosts."""
    for t0, t1, p0, p1, peak in D['flares']:
        if t0 <= t < t1:
            b = kf([t0, t0 + 0.25, t1 - 0.35, t1], [0, peak, peak * 0.55, 0], t) / 100.0
            cx, cy = kf([t0, t1], [p0, p1], t, False)
            dx, dy = XX - cx * K, YY - cy * K
            r = np.sqrt(dx * dx + dy * dy)
            add = (np.exp(-(r / (38 * K)) ** 2) + 0.35 * np.exp(-(r / (170 * K)) ** 2))[..., None] * np.array([1, 0.95, 0.85])
            add += (np.exp(-(dy / (5 * K)) ** 2) * np.exp(-np.abs(dx) / (650 * K)) * 0.7)[..., None] * np.array([0.65, 0.82, 1])
            add += (np.exp(-((r - 150 * K) / (10 * K)) ** 2) * 0.12)[..., None] * np.array([1, 0.8, 0.6])
            for k, rad, col, al in [(0.5, 30, (0.6, 1, 0.7), 0.18), (1.2, 70, (0.6, 0.7, 1), 0.10),
                                    (1.6, 22, (1, 0.6, 0.9), 0.2), (2.0, 110, (1, 0.85, 0.6), 0.07)]:
                gx, gy = (cx + (W / 2 - cx) * k) * K, (cy + (H / 2 - cy) * k) * K
                rg = np.sqrt((XX - gx) ** 2 + (YY - gy) ** 2) / (rad * K)
                add += (np.exp(-rg ** 4) * al)[..., None] * np.array(col)
            fr = fr + add * b
    return fr


DIAG = np.clip((XX / (PW - 1)) * 0.65 + (YY / (PH - 1)) * 0.35, 0, 1)[..., None]

# headwind streaks: the same list (timeline.wind_streaks) drives the FX_Wind precomp in AE
WY, WL, WT, WS, WP, WO = (np.array(v) for v in zip(*D['wind']))
NWIND = len(WY)


def wind(fr, t, gain):
    """Add white streaks flying right -> left (ADD blend), like the FX_Wind precomp."""
    ov = Image.new('L', (PW, PH), 0)
    dr = ImageDraw.Draw(ov)
    for i in range(NWIND):
        span = W + WL[i] + 400
        x = W + 200 - ((t * WS[i] + WP[i]) % span)
        y = WY[i]
        th = WT[i] * K
        dr.rounded_rectangle((x * K, y * K - th / 2, (x + WL[i]) * K, y * K + th / 2), radius=th / 2,
                             fill=int(255 * WO[i]))
    a = np.asarray(ov.filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float32)[..., None] / 255.0
    fr += a * gain
    return fr


def outline_text(text, size, color, alpha, width):
    """Stroke-only text on its own RGBA layer (so the transparent fill cannot erase what is below)."""
    f = font(size * K)
    d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, tp, r, b = d0.textbbox((0, 0), text, font=f, stroke_width=max(1, int(width * K)))
    im = Image.new('RGBA', (r - l + 4, b - tp + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - tp), text, font=f, fill=(0, 0, 0, 0), stroke_width=max(1, int(width * K)),
                           stroke_fill=tuple(int(c * 255) for c in color) + (int(255 * alpha),))
    return im


def over(fr, layer, xy):
    """Alpha-composite a PIL RGBA layer onto the float frame at pixel offset xy."""
    x, y = int(xy[0]), int(xy[1])
    arr = np.asarray(layer, dtype=np.float32) / 255.0
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(PW, x + layer.width), min(PH, y + layer.height)
    if x1 <= x0 or y1 <= y0:
        return fr
    a = arr[y0 - y:y1 - y, x0 - x:x1 - x]
    fr[y0:y1, x0:x1] = fr[y0:y1, x0:x1] * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]
    return fr


BIGNAME = {}


def profile_bg(s, t):
    F = D['frame']['flat']
    ci = s['chars'][0]
    ch = D['chars'][ci]
    acc = np.array(ch['accent'], np.float32)
    dark, mid = np.array(s['pal'][0], np.float32), np.array(s['pal'][1], np.float32)
    fr = dark * (1 - DIAG) + mid * DIAG
    t0, t1 = s['t0'], s['t1']
    xc = profile_x(s)
    # soft light behind the character
    g = np.exp(-(((XX - xc * K) / (520 * K)) ** 2 + ((YY - 430 * K) / (470 * K)) ** 2))[..., None]
    fr = 1 - (1 - fr) * (1 - g * acc * 0.38)
    # slanted band sliding in behind the character
    bx = kf([t0, t0 + 0.45, t1], [xc + 900, xc + 10, xc - 30], t)
    hw, sl = F['band'] / 2, 260
    m = Image.new('L', (PW, PH), 0)
    ImageDraw.Draw(m).polygon([((bx - hw + sl) * K, 0), ((bx + hw + sl) * K, 0), ((bx + hw - sl) * K, PH), ((bx - hw - sl) * K, PH)], fill=255)
    a = np.asarray(m, dtype=np.float32)[..., None] / 255.0 * 0.16
    fr = fr * (1 - a) + acc * a
    e = Image.new('L', (PW, PH), 0)
    ImageDraw.Draw(e).line([((bx - hw + sl) * K, 0), ((bx - hw - sl) * K, PH)], fill=255, width=max(1, int(5 * K)))
    fr += np.asarray(e, dtype=np.float32)[..., None] / 255.0 * acc * 0.55
    # huge outlined name drifting against the wind
    if ci not in BIGNAME:
        BIGNAME[ci] = outline_text(ch['label'], F['bigName'], ch['accent'], 0.30, 3)
    bn = BIGNAME[ci]
    x = (W / 2 + 260 - (t - t0) * 70) * K - bn.width / 2
    if not any(L['mode'] != 'hit' for L in lyric_at(t)):
        fr = over(fr, bn, (x, 650 * K - bn.height / 2))
    fr = wind(fr, t, 0.75)
    return profile_panel(fr, s, t)


def letters(ov, text, pos, size, color, alpha, tracking, prog, rise):
    """Left-aligned text whose letters pop in one by one (prog 0..1 over the word), rising by `rise` px."""
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(ov)
    f = font(size * K)
    sp = size * K * tracking / 1000.0
    x, y = pos[0] * K, pos[1] * K
    n = len(text)
    for i, chh in enumerate(text):
        a = min(1.0, max(0.0, prog * n - i))
        if a > 0:
            col = tuple(int(c * 255) for c in color) + (int(255 * alpha * a),)
            d.text((x, y + rise * (1 - a) * K), chh, font=f, fill=col, anchor='ls')
        x += d.textlength(chh, font=f) + sp


# ------------------------------------------------------------------ lyrics
LY = D['lyric']
VF = D['verticalForms']


def char_alpha(L, k, n, t):
    """Visibility of character k of n: in one by one while sung, out one by one at the end."""
    rs = L['t0'] - 0.1
    rv = min(max((L['sung'] - L['t0']) * 0.7, 0.3), 0.09 * n)
    ti = rs + rv * k / max(1, n)
    a = kf([ti, ti + 0.18], [0, 1], t, False)
    to = L['t1'] - 0.35 + 0.3 * k / max(1, n)
    return a * kf([to, to + 0.12], [1, 0], t, False)


def lyric_at(t):
    return [L for L in D['lyrics'] if L['inT'] <= t < L['outT']]


def piece_fade(L, t, a_in, a_out):
    """Fade of a whole piece: only the first piece fades in, only the last one fades out (cuts are hard)."""
    v = kf([L['t0'] - 0.1, L['t0'] - 0.1 + a_in], [0, 1], t, False) if L['first'] else 1.0
    return v * (kf([L['t1'] - a_out, L['t1']], [1, 0], t, False) if L['last'] else 1.0)


def ghost_layer(fr, t):
    """Huge key word of the current line, faint, behind the characters (fills the frame)."""
    for L in lyric_at(t):
        if L['mode'] == 'hit':
            continue
        al = piece_fade(L, t, 0.5, 0.4) * LY['ghost']
        if al <= 0.003:
            continue
        sc = kf([L['t0'], L['t1']], [1.08, 1.0], t)
        f = font_jp(L['ghostSize'] * sc * K)
        ov = Image.new('L', (PW, PH), 0)
        ImageDraw.Draw(ov).text((L['ghost'][0] * K, L['ghost'][1] * K), L['key'], font=f, fill=255, anchor='mm')
        a = np.asarray(ov, dtype=np.float32)[..., None] / 255.0 * al
        fr = fr * (1 - a) + a
    return fr


def lyric_layer(t):
    """Foreground lyric typography for time t (RGBA, preview size) or None."""
    ls = lyric_at(t)
    if not ls:
        return None
    ov = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    grid = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    dr, dg = ImageDraw.Draw(ov), ImageDraw.Draw(grid)
    band = 0.0
    for L in ls:
        if L['mode'] == 'v':
            f = font_jp(L['size'] * K)
            n = sum(len(p) for p in L['parts'])
            k = 0
            cell = L['size'] * 1.08
            for j, part in enumerate(L['parts']):
                x = L['x'] - j * L['size'] * LY['vGap']
                ga = piece_fade(L, t, 0.4, 0.3) * 0.22
                col = tuple(int(c * 255) for c in L['color'])
                if ga > 0:
                    for q in range(len(part)):
                        cy = L['y'] + q * cell
                        dg.rectangle(((x - cell / 2) * K, cy * K, (x + cell / 2) * K, (cy + cell) * K),
                                     outline=col + (int(255 * ga),), width=1)
                for q, ch in enumerate(part):
                    a = char_alpha(L, k, n, t)
                    k += 1
                    if a <= 0.01:
                        continue
                    ch = VF.get(ch, ch)
                    cy = L['y'] + (q + 0.5) * cell + 22 * (1 - a)
                    dr.text((x * K, cy * K), ch, font=f, fill=col + (int(255 * a),), anchor='mm')
        elif L['mode'] == 'h':
            f = font_jp(L['size'] * K)
            text = L['text']
            n = len(text)
            ws = [dr.textlength(ch, font=f) for ch in text]
            x = L['x'] * K - sum(ws) / 2
            col = tuple(int(c * 255) for c in L['color'])
            if L['color'][0] > 0.5:
                band = max(band, piece_fade(L, t, 0.3, 0.2))
            for k, ch in enumerate(text):
                a = char_alpha(L, k, n, t)
                if a > 0.01:
                    dr.text((x, (L['y'] + 18 * (1 - a)) * K), ch, font=f, fill=col + (int(255 * a),), anchor='ls')
                x += ws[k]
        else:   # hit: 逆風 huge + センセーション
            big, sub = L['key'], L['text'][len(L['key']):]
            fb, fs = font_jp(LY['hitBig'] * K), font_jp(LY['hitSub'] * K)
            wb = [dr.textlength(ch, font=fb) for ch in big]
            x = W / 2 * K - sum(wb) / 2
            for k, ch in enumerate(big):
                ti = L['t0'] - 0.05 + k * 0.12
                a = kf([ti, ti + 0.1], [0, 1], t, False) * kf([L['t1'] - 0.3, L['t1']], [1, 0], t, False)
                if a > 0.01:
                    sc = kf([ti, ti + 0.18], [1.35, 1.0], t)
                    fk = font_jp(LY['hitBig'] * sc * K)
                    dr.text((x + wb[k] / 2, 470 * K), ch, font=fk, fill=(255, 255, 255, int(255 * a)), anchor='mm')
                x += wb[k]
            sp = LY['hitSub'] * 0.35 * K
            ws = [dr.textlength(ch, font=fs) + sp for ch in sub]
            x = W / 2 * K - (sum(ws) - sp) / 2
            for k, ch in enumerate(sub):
                ti = L['t0'] + 0.2 + k * 0.05
                a = kf([ti, ti + 0.12], [0, 1], t, False) * kf([L['t1'] - 0.3 + k * 0.02, L['t1']], [1, 0], t, False)
                if a > 0.01:
                    dr.text((x, 860 * K), ch, font=fs, fill=(255, 255, 255, int(255 * a)), anchor='ls')
                x += ws[k]
    out = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    if band > 0:
        g = (np.clip((YY - 800 * K) / (120 * K), 0, 1) * 0.45 * band * 255).astype(np.uint8)
        out.alpha_composite(Image.fromarray(np.dstack([np.zeros_like(g)] * 3 + [g]), 'RGBA'))
    out.alpha_composite(grid)
    a = ov.getchannel('A')
    light = all(L['color'][0] > 0.5 for L in ls)
    sh = Image.new('RGBA', (PW, PH), (10, 0, 20, 0) if light else (255, 255, 255, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(6 * K)).point(lambda v: int(v * 0.7)))
    out.alpha_composite(sh)
    if light:
        out.alpha_composite(ov.filter(ImageFilter.GaussianBlur(10 * K)))
    out.alpha_composite(ov)
    return out


def card_layer(s, t):
    """Name card of a profile shot: header, rule, name (letters on 16ths), role, outlined number."""
    F = D['frame']['flat']
    ch = D['chars'][s['chars'][0]]
    acc = ch['accent']
    t0, t1 = s['t0'], s['t1']
    a0, a1 = t0 + 0.3, t1 - 0.3
    ov = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    ex = kf([a1 - 0.3, a1], [0, -70], t)

    def fade(start, mx=1.0):
        return kf([start, start + 0.3, a1 - 0.3, a1], [0, mx, mx, 0], t, False)
    hx = kf([a0, a0 + 0.5], [90, 150], t) + ex
    draw_text(ov, 'MEMBER  ' + ch['no'] + ' / 05', (hx, F['header']), 30, acc, fade(a0), 400)
    lw = kf([a0 + 0.1, a0 + 0.6], [0, 560], t)
    if lw > 1:
        ImageDraw.Draw(ov).rectangle(((150 + ex) * K, (F['header'] + 26) * K, (150 + ex + lw) * K, (F['header'] + 29) * K),
                                     fill=tuple(int(c * 255) for c in acc) + (int(255 * fade(a0 + 0.1)),))
    n0 = a0 + 0.25
    letters(ov, ch['label'], (140 + ex, F['name']), F['nameSize'], (1, 1, 1), fade(n0 - 0.3), 60,
            kf([n0, n0 + 0.12 * len(ch['label'])], [0, 1], t, False), 80)
    draw_text(ov, ch['sub'].upper(), (150 + ex, F['sub']), 32, (1, 1, 1), fade(a0 + 0.8, 0.85), 250)
    num = outline_text(ch['no'], F['noSize'], acc, 0.6 * fade(a0 + 0.4), 3)
    ny = kf([a0 + 0.4, a0 + 0.9], [80, 0], t)
    ov.alpha_composite(num, (int((120 + ex) * K), int((F['no'] + ny) * K - num.height)))
    glow = ov.filter(ImageFilter.GaussianBlur(9 * K))
    out = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(ov)
    return out


# ---------------------------------------------------------- pattern / hud
PAT = {}


def pattern_frame(ci, col, t, d):
    P = D['frame']['pattern']
    if ci not in PAT:
        r = P['ring'] * face_px(ci)
        fx, fy = face_anchor(ci)
        crop = FACE[ci].crop((int(fx - r), int(fy - r), int(fx + r), int(fy + r)))
        sz = int(P['icon'] * K)
        crop = crop.resize((sz, sz), Image.LANCZOS)
        m = Image.new('L', (sz, sz), 0)
        ImageDraw.Draw(m).ellipse((0, 0, sz - 1, sz - 1), fill=255)
        crop.putalpha(Image.fromarray(np.minimum(np.asarray(crop.getchannel('A')), np.asarray(m))))
        PAT[ci] = crop
    icon = PAT[ci]
    cell = P['cell']
    canvas = Image.new('RGBA', (PW, PH), tuple(int(v * 255) for v in col) + (255,))
    ox, oy = (t * P['speed']) % cell, (t * P['speed']) % (2 * cell)
    for row in range(-2, int(math.ceil(H / cell)) + 1):
        for c2 in range(-1, int(math.ceil(W / cell)) + 1):
            x = c2 * cell + (abs(row) % 2) * cell / 2 + cell / 2 + ox
            y = row * cell + cell / 2 + oy
            canvas.alpha_composite(icon, (int(x * K - icon.width / 2), int(y * K - icon.height / 2))) \
                if -icon.width < x * K - icon.width / 2 < PW and -icon.height < y * K - icon.height / 2 < PH else None
    # layer in main comp: rotated -8*dir, scaled 118%, around the centre
    big = canvas.rotate(8 * d, resample=Image.BILINEAR, fillcolor=tuple(int(v * 255) for v in col) + (255,))
    s = 1.18
    big = big.resize((int(PW * s), int(PH * s)), Image.BILINEAR)
    l, tp = (big.width - PW) // 2, (big.height - PH) // 2
    return np.asarray(big.crop((l, tp, l + PW, tp + PH)).convert('RGB'), dtype=np.float32) / 255.0


HUD_ICONS = {}


def hud_frame(s, t):
    t0, t1 = s['t0'], s['t1']
    mid = t0 + (t1 - t0) / 2
    FR = 1.0 / FPS
    img = Image.new('RGBA', (PW, PH), (20, 4, 8, 255))
    rings = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    dr = ImageDraw.Draw(rings)
    red = (255, 48, 72)
    for i, (dia, wd, dashed, speed) in enumerate([(520, 4, 0, 14), (700, 3, 1, -9), (900, 6, 0, 5), (1240, 2, 1, -4)]):
        a0 = t0 + i * 0.1
        sc = kf([a0, a0 + 0.8], [0.6, 1.0], t)
        op = kf([a0, a0 + 0.3], [0, 0.9], t, False)
        if op <= 0:
            continue
        r = dia / 2 * sc * K
        box = (PW / 2 - r, PH / 2 - r, PW / 2 + r, PH / 2 + r)
        col = red + (int(255 * op),)
        w = max(1, int(wd * K * sc + 0.5))
        if dashed:
            circ = 2 * math.pi * dia / 2
            n = int(circ / 84)
            rot = (t * speed) % 360
            for k in range(n):
                st = rot + k * 360 / n
                dr.arc(box, st, st + 360 / n * 60 / 84, fill=col, width=w)
        else:
            dr.ellipse(box, outline=col, width=w)
    glow = rings.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(glow)
    img.alpha_composite(glow)
    img.alpha_composite(rings)
    if t < mid:
        ta = t0 + 0.5
        al = kf([ta, ta + 2 * FR, ta + 4 * FR, ta + 6 * FR], [0, 1, 0.25, 1], t, False)
        ov = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
        draw_text(ov, D['title'], (W / 2, H / 2), 96, (1, 0.85, 0.87), al, 220, 'mm')
        img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(5)))
        img.alpha_composite(ov)
    else:
        al = kf([mid, mid + 2 * FR, mid + 4 * FR, mid + 6 * FR], [0, 1, 0.25, 1], t, False)
        ov = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
        lines = ['STARRING'] + [c['label'] for c in D['chars']]
        for k, ln in enumerate(lines):
            draw_text(ov, ln, (W / 2, 420 - 34 + k * 41), 34, (1, 0.8, 0.82), al, 320, 'mm')
        img.alpha_composite(ov)
        icons = [(W / 2, 215), (560, 430), (560, 790), (1360, 430), (1360, 790)]
        for i, ci in enumerate(s['chars']):
            a = kf([mid + i * 0.08, mid + i * 0.08 + 3 * FR], [0, 1], t, False)
            if a <= 0:
                continue
            if ci not in HUD_ICONS:
                fx, fy = face_anchor(ci)
                half = D['frame']['hud']['box'] * face_px(ci)
                cr = FACE[ci].crop((int(fx - half), int(fy - half), int(fx + half), int(fy + half)))
                sz = int(D['frame']['hud']['icon'] * K)
                cr = cr.resize((sz, sz), Image.LANCZOS)
                arr = np.asarray(cr, dtype=np.float32) / 255.0
                rgb = duotone(arr[..., :3], [[0.12, 0, 0.02], [1, 0.42, 0.46]])
                HUD_ICONS[ci] = Image.fromarray((np.dstack([rgb, arr[..., 3:4]]) * 255).astype(np.uint8), 'RGBA')
            ic = HUD_ICONS[ci].copy()
            ic.putalpha(ic.getchannel('A').point(lambda v: int(v * a)))
            x, y = icons[i][0] * K, icons[i][1] * K
            img.alpha_composite(ic, (int(x - ic.width / 2), int(y - ic.height / 2)))
            hf = 103 * K
            ImageDraw.Draw(img).rectangle((x - hf, y - hf, x + hf, y + hf), outline=red + (int(255 * a),), width=2)
    return np.asarray(img.convert('RGB'), dtype=np.float32) / 255.0


def word_frame(s, t):
    FR = 1.0 / FPS
    t0, t1 = s['t0'], s['t1']
    al = kf([t0, t0 + 2 * FR, t0 + 4 * FR, t0 + 6 * FR, t1 - 0.3, t1], [0, 1, 0.25, 1, 1, 0], t, False)
    sc = kf([t0, t1], [1.10, 1.0], t)
    ov = Image.new('RGBA', (PW, PH), (0, 0, 0, 255))
    tx = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    draw_text(tx, s['word'], (W / 2, H / 2), D['frame']['word']['size'] * sc, (1, 1, 1), al, D['frame']['word']['tracking'], 'mm')
    g = tx.filter(ImageFilter.GaussianBlur(12))
    ov.alpha_composite(g); ov.alpha_composite(g); ov.alpha_composite(tx)
    return np.asarray(ov.convert('RGB'), dtype=np.float32) / 255.0


def flash_at(t):
    v = 0.0
    for s in D['shots']:
        if s['flash'] > 0 and s['t0'] > 0.2 and s['t0'] <= t < s['t0'] + 0.3:
            v = max(v, s['flash'] * (1 - (t - s['t0']) / 0.3))
    return v


def glitch_at(t):
    v = 0.0
    FR = 1.0 / FPS
    for t0, amt, dur in D['glitch']:
        v = max(v, kf([t0 - FR, t0, t0 + dur, t0 + dur + 2 * FR], [0, amt, amt * 0.3, 0], t, False)
                if t0 - FR <= t <= t0 + dur + 2 * FR else 0)
    return v


def glitch_bands(fr, t):
    g = glitch_at(t)
    if g <= 0:
        return fr
    step = math.floor(t * 15)
    for i, bh in enumerate([24, 40, 70, 110, 16, 55, 90, 30]):
        r = np.random.default_rng((i + 1) * 7919 + step)
        y = r.uniform(0, H)
        if r.random() >= g:
            continue
        off = int(r.uniform(-90, 90) * K)
        y0, y1 = int((y - bh / 2) * K), int((y + bh / 2) * K)
        y0, y1 = max(0, y0), min(PH, y1)
        if y1 > y0:
            fr[y0:y1] = np.roll(fr[y0:y1], off, axis=1)
    return fr


def draw_text(ov, text, pos, size, color, alpha, tracking=0, anchor='ls'):
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(ov)
    f = font(size * K)
    col = tuple(int(c * 255) for c in color) + (int(255 * alpha),)
    x, y = pos[0] * K, pos[1] * K
    if tracking:
        sp = size * K * tracking / 1000.0
        widths = [d.textlength(ch, font=f) + sp for ch in text]
        total = sum(widths) - sp
        if anchor[0] == 'm':
            x -= total / 2
        for ch, wd in zip(text, widths):
            d.text((x, y), ch, font=f, fill=col, anchor='l' + anchor[1])
            x += wd
    else:
        d.text((x, y), text, font=f, fill=col, anchor=anchor)


def overlays(t):
    ov = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    used = False
    for s in D['shots']:
        if s['card'] and s['t0'] <= t < s['t1']:
            ov.alpha_composite(card_layer(s, t))
            used = True
    t0, t1 = D['sections'][-1]['t0'] + 3.0, D['duration'] - 0.3
    if t0 <= t < t1:
        al = kf([t0, t0 + 1.2, t1 - 1.0, t1], [0, 1, 1, 0], t, False)
        sc = kf([t0, t1], [1.12, 1.0], t)
        words = D['title'].split(' ')
        draw_text(ov, words[0], (W / 2, H / 2 - 40 - 70 * sc), 120 * sc, (1, 1, 1), al, 380, 'mm')
        draw_text(ov, ' '.join(words[1:]), (W / 2, H / 2 - 40 + 70 * sc), 120 * sc, (1, 1, 1), al, 380, 'mm')
        al2 = kf([t0 + 0.6, t0 + 1.8, t1 - 1.0, t1], [0, 1, 1, 0], t, False)
        draw_text(ov, D['titleSub'].upper(), (W / 2, H / 2 + 175), 30, (1, 0.8, 0.9), al2, 600, 'mm')
        used = True
    return ov if used else None


LEAKS = [(np.array([1, 0.48, 0.71]), 0.0, 0.0), (np.array([1, 0.81, 0.44]), 2.1, 1.3), (np.array([0.48, 0.66, 1]), 4.2, 2.6)]


def render(t):
    i = section_at(t)
    I = D['sections'][i]['intensity']
    s = shot_at(t)
    top, bot = bg_colors(t)
    fr = (top[None, None, :] * (1 - GRAD) + bot[None, None, :] * GRAD).astype(np.float32)
    for col, a, b in LEAKS:
        lx = (W / 2 + math.sin(t * 0.11 + a) * 700) * K
        ly = (H / 2 + math.cos(t * 0.09 + b) * 380) * K
        g = np.exp(-(((XX - lx) / (330 * K)) ** 2 + ((YY - ly) / (280 * K)) ** 2))[..., None] * (0.2 + 0.5 * I)
        fr = 1 - (1 - fr) * (1 - g * col)
    ro = max(0.0, (I - 0.5) / 0.5) * 0.16
    if ro > 0:
        r = rays.rotate(-t * 6, resample=Image.BILINEAR)
        rw = int(RS * K)
        r = r.resize((rw, rw), Image.BILINEAR)
        canvas = Image.new('L', (PW, PH), 0)
        canvas.paste(r, (int(W / 2 * K - rw / 2), int(H * 0.36 * K - rw / 2)))
        fr += (np.asarray(canvas, dtype=np.float32) / 255.0)[..., None] * ro
    particles(fr, t, (35 + 65 * I) / 100)
    # shot content
    typ = s['type']
    if typ == 'flat':
        fr = profile_bg(s, t)
    elif s.get('wind'):
        fr = wind(fr, t, 0.45)
    if typ == 'pattern':
        fr = pattern_frame(s['chars'][0], s['flat'], t, s['dir'])
    elif typ == 'hud':
        fr = hud_frame(s, t)
    elif typ == 'word':
        fr = word_frame(s, t)
    fr = ghost_layer(fr, t)
    for kw in char_layers(s, t):
        img = kw.pop('img')
        paste(fr, img, **kw)
    if typ == 'split' and t >= s['t0'] + 0.35:
        m = Image.new('L', (PW, PH), 0)
        dr = ImageDraw.Draw(m)
        F = D['frame']['split']; pw = W / F['panels']
        for k in range(1, F['panels']):
            dr.line([((k * pw + F['slant'] / 2) * K, -10), ((k * pw - F['slant'] / 2) * K, PH + 10)], fill=255, width=int(10 * K))
        mm = (np.asarray(m, dtype=np.float32) / 255.0)[..., None]
        fr = fr * (1 - mm) + mm
    if s['tint']:
        fr = duotone(np.clip(fr, 0, 1), s['tint'])
        fr[::3] *= 0.78   # scanlines
    if s.get('wind'):
        fr = wind(fr, t + 19, 0.3)
    particles(fr, t + 37, (15 + 55 * I) / 100, scale=1.7, blur_r=1.8)
    f = flash_at(t)
    if f:
        fr += f
    ov = overlays(t)
    if ov is not None:
        arr = np.asarray(ov, dtype=np.float32) / 255.0
        al = arr[..., 3:4]
        fr = fr * (1 - al) + arr[..., :3] * al
    ly = lyric_layer(t)
    if ly is not None:
        arr = np.asarray(ly, dtype=np.float32) / 255.0
        al = arr[..., 3:4]
        fr = np.clip(fr, 0, None) * (1 - al) + arr[..., :3] * al
    fr = lens_flare(fr, t)
    fr = np.clip(fr, 0, 1)
    fr = glitch_bands(fr, t)
    for ti in D['invert']:
        if ti <= t < ti + 2.0 / FPS:
            fr = 1 - fr
    small = Image.fromarray((fr * 255).astype(np.uint8)).resize((PW // 8, PH // 8), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(3)).resize((PW, PH), Image.BILINEAR)
    sm = np.asarray(small, dtype=np.float32) / 255.0
    fr = fr + np.clip(sm - 0.6, 0, 1) * 0.45
    fr *= VIG
    lb = int(90 * K)
    fr[:lb] = 0
    fr[-lb:] = 0
    return (np.clip(fr, 0, 1) * 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--from', dest='t0', type=float, default=0.0)
    ap.add_argument('--to', dest='t1', type=float, default=D['duration'])
    ap.add_argument('--stills', type=float, nargs='*')
    a = ap.parse_args()
    if a.stills:
        tiles = [Image.fromarray(render(t)) for t in a.stills]
        cols = 3
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * PW, rows * PH))
        for i, im in enumerate(tiles):
            ImageDraw.Draw(im).text((8, 50), f'{a.stills[i]:.1f}s', fill=(255, 255, 0), font=font(22))
            sheet.paste(im, ((i % cols) * PW, (i // cols) * PH))
        sheet.save(a.out)
        return
    song = os.path.join(ASSETS, 'song.mp3')
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{PW}x{PH}', '-r', str(FPS),
           '-i', '-', '-ss', str(a.t0), '-t', str(a.t1 - a.t0), '-i', song,
           '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-tune', 'animation',
           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n0, n1 = int(a.t0 * FPS), int(a.t1 * FPS)
    for n in range(n0, n1):
        p.stdin.write(render(n / FPS).tobytes())
        if (n - n0) % (FPS * 10) == 0:
            print(f'{n / FPS:6.1f}s / {a.t1:.1f}s', flush=True)
    p.stdin.close()
    p.wait()
    print('done', a.out)


if __name__ == '__main__':
    main()
