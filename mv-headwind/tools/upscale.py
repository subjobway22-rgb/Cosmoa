"""Real-ESRGAN (anime) 4x upscaling on CPU via ncnn, with alpha preserved.

usage: python tools/upscale.py MODEL_DIR in.png out.png [--scale 4] [--tile 192]

MODEL_DIR holds realesrgan-x4plus-anime.param/.bin from the
realesrgan-ncnn-vulkan release (github.com/xinntao/Real-ESRGAN/releases).
pip install ncnn numpy pillow
"""
import argparse, os, sys
import numpy as np
from PIL import Image
import ncnn

PAD = 12


def load(model_dir, name='realesrgan-x4plus-anime'):
    net = ncnn.Net()
    net.opt.use_vulkan_compute = False
    net.opt.num_threads = os.cpu_count() or 4
    net.load_param(os.path.join(model_dir, name + '.param'))
    net.load_model(os.path.join(model_dir, name + '.bin'))
    return net


def run_tile(net, rgb):
    """rgb: HxWx3 float32 0..1 -> (4H)x(4W)x3."""
    chw = np.ascontiguousarray(rgb.transpose(2, 0, 1))
    ex = net.create_extractor()
    ex.input('data', ncnn.Mat(chw))
    _, out = ex.extract('output')
    return np.array(out).transpose(1, 2, 0)


def upscale_rgb(net, rgb, tile, s=4):
    h, w, _ = rgb.shape
    out = np.zeros((h * s, w * s, 3), np.float32)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            y0, x0 = max(0, y - PAD), max(0, x - PAD)
            y1, x1 = min(h, y + tile + PAD), min(w, x + tile + PAD)
            r = run_tile(net, rgb[y0:y1, x0:x1])
            ty1, tx1 = min(h, y + tile), min(w, x + tile)
            out[y * s:ty1 * s, x * s:tx1 * s] = r[(y - y0) * s:(ty1 - y0) * s,
                                                (x - x0) * s:(tx1 - x0) * s]
    return np.clip(out, 0, 1)


def upscale(net, img, tile=192, scale=4):
    img = img.convert('RGBA')
    a = np.asarray(img).astype(np.float32) / 255
    alpha = a[..., 3:]
    # bleed colour into transparent pixels so edges do not halo dark
    rgb = a[..., :3] * alpha + (1 - alpha) * _bleed(a[..., :3], alpha[..., 0])
    big = upscale_rgb(net, rgb, tile)
    # alpha: run through the net as grey for crisp edges
    ab = upscale_rgb(net, np.repeat(alpha, 3, 2), tile).mean(2, keepdims=True)
    out = np.concatenate([big, ab], 2)
    im = Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
    if scale != 4:
        im = im.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    return im


def _bleed(rgb, alpha):
    """Average colour of opaque pixels spread into the empty area."""
    m = alpha > 0.5
    col = rgb[m].mean(0) if m.any() else np.zeros(3)
    return np.broadcast_to(col, rgb.shape)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('model_dir'); ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--scale', type=int, default=4)
    ap.add_argument('--tile', type=int, default=192)
    o = ap.parse_args()
    net = load(o.model_dir)
    upscale(net, Image.open(o.src), o.tile, o.scale).save(o.dst)
    print('wrote', o.dst)
