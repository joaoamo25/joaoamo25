"""Apaga olhos e sobrancelhas desenhados na cabeça (para o rosto vivo vetorial do JoaoRig) e grava no
rig.json a posição das sobrancelhas e as cores. Uso: python3 apagar_olhos.py pecas/
Gera pecas/cabeca_lisa.png. Rode depois do montar_kit.py e copie o rig.json para remotion/joao-rig.json."""
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

d = sys.argv[1].rstrip("/")
r = json.load(open(f"{d}/rig.json"))
im = np.asarray(Image.open(f"{d}/cabeca.png").convert("RGBA")).astype(float)
H, W = im.shape[:2]; rgb = im[..., :3]; al = im[..., 3]
yy, xx = np.mgrid[0:H, 0:W]
skin = (rgb[..., 0] > 200) & (rgb[..., 1] > 150) & (rgb[..., 0] - rgb[..., 2] > 40) & (al > 200)
mask = np.zeros((H, W), bool)
for cx, cy in r["cabeca"]["olhos"]:
    mask |= ((((xx - cx) / 34.0) ** 2 + ((yy - cy) / 26.0) ** 2) <= 1) & ~skin & (al > 200)
eyey = np.mean([e[1] for e in r["cabeca"]["olhos"]])
brow = (yy > eyey - 80) & (yy < eyey - 35) & (xx > 55) & (xx < W - 55) & (rgb.sum(2) < 330) & (al > 200)
lab, n = ndi.label(brow); keep = np.zeros_like(brow)
for k in range(1, n + 1):
    if (lab == k).sum() > 200: keep |= lab == k
info = []
lab, n = ndi.label(keep)
for k in range(1, n + 1):
    ys, xs = np.where(lab == k)
    info.append(dict(x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(ys.max()), cx=float(xs.mean()), cy=float(ys.mean())))
browcol = [int(v) for v in rgb[keep].mean(0)] if keep.any() else [70, 50, 40]
dark = mask & (rgb.sum(2) < 150)
lidcol = [int(v) for v in rgb[dark].mean(0)] if dark.any() else [25, 20, 20]
mask = ndi.binary_dilation(mask | keep, iterations=3)
_, (iy, ix) = ndi.distance_transform_edt(~(skin & ~mask), return_indices=True)
out = im.copy(); out[mask, :3] = rgb[iy[mask], ix[mask]]
blur = np.stack([ndi.gaussian_filter(out[..., c], 3) for c in range(3)], -1)
m2 = ndi.gaussian_filter(mask.astype(float), 2)[..., None]
out[..., :3] = out[..., :3] * (1 - m2) + blur * m2
Image.fromarray(out.astype(np.uint8), "RGBA").save(f"{d}/cabeca_lisa.png")
r["cabeca"].update(sobrancelhas=sorted(info, key=lambda b: b["cx"]), cor_sobrancelha=browcol, cor_palpebra=lidcol)
json.dump(r, open(f"{d}/rig.json", "w"), indent=1)
print("ok: cabeca_lisa.png e rig.json atualizados")
