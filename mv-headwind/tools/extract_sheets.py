"""Cut the body / face images used by the MV out of the character sheets.

Each piece is cropped from a sheet (which already has a transparent background),
reduced to its largest connected piece (so neighbouring drawings do not leak in),
optionally faded out at the bottom (busts), then upscaled 4x with Real-ESRGAN (anime model,
see upscale.py). Miyu has no sheet: she is keyed out of the original lineup image.

usage: python3 extract_sheets.py MODEL_DIR   (reads ../assets/src, writes ../assets/chars)
       python3 extract_sheets.py MODEL_DIR library [names...]   (library.py pieces -> ../assets/lib)
       MODEL_DIR = folder with realesrgan-x4plus-anime.param/.bin; without it Lanczos 2x is used.
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'assets', 'src')
OUT = os.path.join(HERE, '..', 'assets', 'chars')

# name: (sheet, crop box, bottom fade (start, end) as fractions of the crop height or None)
PIECES = {
    'azure_body': ('sheet_b.webp', (20, 30, 195, 600), None),
    'azure_face': ('sheet_a.webp', (320, 8, 500, 290), (0.78, 1.0)),
    'ruri_body':  ('sheet_b.webp', (515, 20, 770, 600), None),
    'ruri_face':  ('sheet_b.webp', (522, 596, 792, 842), (0.62, 1.0)),
    'sera_body':  ('sheet_a.webp', (8, 500, 214, 996), None),
    'sera_face':  ('sheet_a.webp', (330, 500, 600, 772), (0.80, 1.0)),
    'hana_body':  ('sheet_a.webp', (756, 508, 936, 994), None),
    'hana_face':  ('sheet_a.webp', (1052, 512, 1322, 794), (0.80, 1.0)),
    # Miyu: cut out of lineup.jpg (first panel) by cut_lineup_panel()
    'miyu_body':  ('LINEUP', None, None),
    'miyu_face':  ('LINEUP', (0, 0, 202, 220), (0.70, 1.0)),
}


def cut_lineup_panel(x0=0, x1=204):
    """Key the white background out of one panel of the lineup image (flood fill from the border)."""
    A = np.asarray(Image.open(os.path.join(SRC, 'lineup.jpg')).convert('RGB')).astype(np.int16)[:, x0:x1]
    mn, mx = A.min(2), A.max(2)
    cand = (mn >= 228) & ((mx - mn) <= 18)
    bg = np.zeros_like(cand)
    bg[0, :] = cand[0, :]; bg[-1, :] = cand[-1, :]; bg[:, 0] = cand[:, 0]; bg[:, -1] = cand[:, -1]
    while True:
        g = bg.copy()
        g[1:] |= bg[:-1]; g[:-1] |= bg[1:]; g[:, 1:] |= bg[:, :-1]; g[:, :-1] |= bg[:, 1:]
        g &= cand
        if (g == bg).all():
            break
        bg = g
    a = Image.fromarray((~bg).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    al = np.asarray(a).astype(np.float32) / 255
    w = al.shape[1]; ramp = np.ones(w, np.float32); r = 34     # the panel cuts through her arms and hair
    u = np.linspace(0, 1, r) ** 1.6                              # soft start so no straight line shows
    ramp[:r] = u; ramp[-r:] = u[::-1]
    al *= ramp[None, :]
    img = Image.fromarray(np.dstack([A.astype(np.uint8), (al * 255).astype(np.uint8)]), 'RGBA')
    return img.crop(img.getbbox())


def largest_component(alpha, thr=24):
    """Mask of the largest 4-connected region of alpha > thr (computed at half resolution)."""
    a = alpha[::2, ::2] > thr
    H, W = a.shape
    lab = np.zeros((H, W), np.int32)
    best, best_n, n = 0, 0, 0
    for y in range(H):
        for x in range(W):
            if a[y, x] and not lab[y, x]:
                n += 1
                stack = [(y, x)]
                lab[y, x] = n
                cnt = 0
                while stack:
                    cy, cx = stack.pop()
                    cnt += 1
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < H and 0 <= nx < W and a[ny, nx] and not lab[ny, nx]:
                            lab[ny, nx] = n
                            stack.append((ny, nx))
                if cnt > best_n:
                    best, best_n = n, cnt
    keep = (lab == best)
    keep = np.repeat(np.repeat(keep, 2, 0), 2, 1)[:alpha.shape[0], :alpha.shape[1]]
    # grow by a few px so soft edges of the kept piece survive
    k = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
    return np.asarray(k) > 0


def cut(im, box, fade, isolate=True):
    """Crop, keep the largest piece, soften cut edges, optional bottom fade. Returns RGBA or None."""
    if box:
        im = im.crop(box)
    arr = np.asarray(im.convert('RGBA')).astype(np.float32)
    if isolate:
        keep = largest_component(arr[..., 3].astype(np.uint8))
        arr[..., 3] *= keep
        arr[..., 3][arr[..., 3] < 40] = 0      # the sheets have a faint haze around each drawing
    al = arr[..., 3]
    r = 24
    for side in ('l', 'r', 't'):
        edge = {'l': al[:, :2], 'r': al[:, -2:], 't': al[:2, :]}[side]
        if (edge > 40).mean() > 0.02 and isolate:
            ramp = np.clip(np.arange(r) / r, 0, 1)
            if side == 'l':
                al[:, :r] *= ramp[None, :]
            elif side == 'r':
                al[:, -r:] *= ramp[::-1][None, :]
            else:
                al[:r, :] *= ramp[:, None]
    if fade:
        y = np.arange(arr.shape[0]) / arr.shape[0]
        arr[..., 3] *= np.clip((fade[1] - y) / (fade[1] - fade[0]), 0, 1)[:, None]
    out = Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA')
    return out.crop(out.getbbox())


def save(out, path, net):
    if net is not None:
        import upscale
        big = upscale.upscale(net, out)
        big.save(path, optimize=True)
        print(os.path.basename(path), out.size, '->', big.size, flush=True)
        return
    out = out.resize((out.width * 2, out.height * 2), Image.LANCZOS)
    out.save(path)
    print(os.path.basename(path), out.size, flush=True)


def library(net, only):
    """Extra expressions / poses / close-ups listed in library.py -> ../assets/lib"""
    from library import LIBRARY
    lib = os.path.join(HERE, '..', 'assets', 'lib')
    os.makedirs(lib, exist_ok=True)
    for name, (ch, kind, mood, sheet, box) in LIBRARY.items():
        if only and name not in only:
            continue
        im = Image.open(os.path.join(SRC, sheet))
        if kind == 'panel':        # framed picture with its own background: keep the rectangle
            out = cut(im.convert('RGB'), box, None, isolate=False)
        else:
            out = cut(im, box, (0.80, 1.0) if kind == 'bust' else None)
        save(out, os.path.join(lib, name + '.png'), net)


def main():
    if len(sys.argv) > 2 and sys.argv[2] == 'library':
        sys.path.insert(0, HERE)
        net = None
        if sys.argv[1] != '-':
            import upscale
            net = upscale.load(sys.argv[1])
        library(net, sys.argv[3:])
        return
    os.makedirs(OUT, exist_ok=True)
    net = None
    if len(sys.argv) > 1:
        sys.path.insert(0, HERE)
        import upscale
        net = upscale.load(sys.argv[1])
    lineup = cut_lineup_panel()
    only = sys.argv[2:]          # optional piece names
    for name, (sheet, box, fade) in PIECES.items():
        if only and name not in only:
            continue
        im = lineup if sheet == 'LINEUP' else Image.open(os.path.join(SRC, sheet)).convert('RGBA')
        if box:
            im = im.crop(box)
        arr = np.asarray(im).astype(np.float32)
        keep = largest_component(arr[..., 3].astype(np.uint8))
        arr[..., 3] *= keep
        arr[..., 3][arr[..., 3] < 16] = 0      # drop the faint haze the sheets have around each drawing
        # soften any side where the drawing was cut by the crop box
        al = arr[..., 3]
        h, w = al.shape
        r = 24
        for side in ('l', 'r', 't'):
            edge = {'l': al[:, :2], 'r': al[:, -2:], 't': al[:2, :]}[side]
            if (edge > 40).mean() > 0.02:
                ramp = np.clip(np.arange(r) / r, 0, 1)
                if side == 'l':
                    al[:, :r] *= ramp[None, :]
                elif side == 'r':
                    al[:, -r:] *= ramp[::-1][None, :]
                else:
                    al[:r, :] *= ramp[:, None]
        if fade:
            h = arr.shape[0]
            y = np.arange(h) / h
            ramp = np.clip((fade[1] - y) / (fade[1] - fade[0]), 0, 1)
            arr[..., 3] *= ramp[:, None]
        out = Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA')
        out = out.crop(out.getbbox())
        if net is not None:
            big = upscale.upscale(net, out)
            big.save(os.path.join(OUT, name + '.png'), optimize=True)
            print(name, out.size, '->', big.size)
            continue
        out = out.resize((out.width * 2, out.height * 2), Image.LANCZOS)
        rgb = out.convert('RGB').filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
        rgb.putalpha(out.getchannel('A'))
        rgb.save(os.path.join(OUT, name + '.png'))
        print(name, rgb.size)


if __name__ == '__main__':
    main()
