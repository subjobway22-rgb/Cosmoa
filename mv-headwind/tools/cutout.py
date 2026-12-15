import numpy as np, sys, os
from PIL import Image, ImageFilter
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
A = np.asarray(im).astype(np.int16)
panels = [(0,204),(206,410),(412,614),(616,819),(822,1024)]
names = ['01_noir','02_glasses','03_twintail','04_fox','05_ribbon']
for (x0,x1),nm in zip(panels,names):
    p = A[:, x0:x1]
    mn, mx = p.min(2), p.max(2)
    cand = (mn >= 228) & ((mx - mn) <= 18)
    bg = np.zeros_like(cand)
    bg[0,:]=cand[0,:]; bg[-1,:]=cand[-1,:]; bg[:,0]=cand[:,0]; bg[:,-1]=cand[:,-1]
    while True:
        g = bg.copy()
        g[1:]|=bg[:-1]; g[:-1]|=bg[1:]; g[:,1:]|=bg[:,:-1]; g[:,:-1]|=bg[:,1:]
        g &= cand
        if (g==bg).all(): break
        bg = g
    alpha = (~bg).astype(np.uint8)*255
    a = Image.fromarray(alpha).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    al = np.asarray(a).astype(np.float32)/255
    # feather panel-cut edges
    w = al.shape[1]; ramp = np.ones(w,np.float32); r=22
    ramp[:r]=np.linspace(0,1,r); ramp[-r:]=np.linspace(1,0,r)
    al *= ramp[None,:]
    rgba = np.dstack([p.astype(np.uint8), (al*255).astype(np.uint8)])
    img = Image.fromarray(rgba,'RGBA')
    bbox = img.getbbox(); img = img.crop(bbox)
    img = img.resize((img.width*3, img.height*3), Image.LANCZOS)
    img.save(os.path.join(out, nm+'.png'))
    print(nm, img.size)
