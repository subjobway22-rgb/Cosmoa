"""Cut the body / face images used by the MV out of the character sheets.

Each piece is cropped from a sheet (which already has a transparent background),
reduced to its largest connected piece (so neighbouring drawings do not leak in),
optionally faded out at the bottom (busts), then upscaled 2x (Lanczos + light sharpen).

usage: python3 extract_sheets.py   (reads ../assets/src, writes ../assets/chars)
"""
import os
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
    # Miyu has no transparent sheet: her bust comes from the lineup cut-out (already 3x)
    'miyu_face':  ('../chars/01_noir.png', (0, 0, 606, 660), (0.70, 1.0)),
}
NO_UPSCALE = {'miyu_face'}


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


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (sheet, box, fade) in PIECES.items():
        im = Image.open(os.path.join(SRC, sheet)).convert('RGBA').crop(box)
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
        if name in NO_UPSCALE:
            out.save(os.path.join(OUT, name + '.png'))
            print(name, out.size)
            continue
        out = out.resize((out.width * 2, out.height * 2), Image.LANCZOS)
        rgb = out.convert('RGB').filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
        rgb.putalpha(out.getchannel('A'))
        rgb.save(os.path.join(OUT, name + '.png'))
        print(name, rgb.size)


if __name__ == '__main__':
    main()
