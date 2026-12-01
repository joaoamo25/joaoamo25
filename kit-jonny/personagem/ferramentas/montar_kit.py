"""Recorta um kit de peças do boneco (imagem com as peças separadas sobre fundo liso) e calcula
as juntas do rig. Uso: python3 montar_kit.py kit.png pasta_saida
Saída: PNGs com transparência + rig.json (tamanhos, pivôs e âncoras) lido por remotion/JoaoRig.tsx.
Classifica as peças pela cor (pele, jaqueta, pelos) e pela forma; confira a folha_conferencia.png.
"""
import sys, json, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

kit, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
im = Image.open(kit).convert("RGB"); a = np.asarray(im).astype(float)
H, W, _ = a.shape
borda = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
bg = np.median(borda, axis=0)
d = np.sqrt(((a - bg) ** 2).sum(2))
lab, _ = ndi.label(d < 20)
edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
fundo = np.isin(lab, list(edge))
fg = ndi.binary_opening(~fundo, iterations=1)
L, n = ndi.label(ndi.binary_closing(fg, iterations=4))

def feats(m):
    px = a[m]
    skin = ((px[:, 0] > 200) & (px[:, 1] > 140) & (px[:, 2] > 100) & (px[:, 0] - px[:, 2] > 40)).mean()
    navy = ((px[:, 2] > px[:, 0] + 12) & (px.sum(1) < 330)).mean()
    dark = (px.sum(1) < 260).mean()
    return skin, navy, dark

comps = []
for i, s in enumerate(ndi.find_objects(L)):
    m = (L == i + 1) & fg
    ar = int(m.sum())
    if ar < 250: continue
    y0, y1, x0, x1 = s[0].start, s[0].stop, s[1].start, s[1].stop
    sk, nv, dk = feats(m)
    comps.append(dict(id=i + 1, area=ar, x0=x0, x1=x1, y0=y0, y1=y1, w=x1 - x0, h=y1 - y0, skin=sk, navy=nv, dark=dk))

def pop(cond, key, rev=True):
    cs = sorted([c for c in comps if cond(c)], key=key, reverse=rev)
    return cs

tronco = max([c for c in comps if c["navy"] > 0.4], key=lambda c: c["area"])
cabeca = max([c for c in comps if c["skin"] > 0.35 and c["dark"] > 0.08 and c is not tronco and c["h"] > 150], key=lambda c: c["area"])
resto = [c for c in comps if c not in (tronco, cabeca)]
bracos = sorted([c for c in resto if c["navy"] > 0.85 and c["h"] > 2.2 * c["w"]], key=lambda c: c["x0"])[:2]
antebracos = sorted([c for c in resto if c["navy"] > 0.25 and c["skin"] > 0.2 and c["h"] > 2.2 * c["w"]], key=lambda c: c["x0"])[:2]
usados = bracos + antebracos
bocas = sorted([c for c in resto if c not in usados and c["skin"] > 0.3 and c["area"] > 3000 and c["h"] < 260], key=lambda c: (c["y0"], c["x0"]))[:3]
olhos = sorted([c for c in resto if c not in usados + bocas and c["dark"] > 0.5 and c["h"] < 60], key=lambda c: (c["y0"], c["x0"]))[:2]
nomes = {"tronco": tronco, "cabeca": cabeca, "braco_a": bracos[0], "braco_b": bracos[1],
         "antebraco_a": antebracos[0], "antebraco_b": antebracos[1],
         "boca_fala": bocas[0], "boca_sorriso": bocas[1], "boca_o": bocas[2]}
for i, c in enumerate(olhos): nomes[f"olho_fech_{'ab'[i]}"] = c

def exportar(nm, c, feather=False):
    pad = 6
    y0, y1, x0, x1 = max(0, c["y0"] - pad), min(H, c["y1"] + pad), max(0, c["x0"] - pad), min(W, c["x1"] + pad)
    m = ndi.binary_fill_holes(ndi.binary_closing(L[y0:y1, x0:x1] == c["id"], iterations=2))
    m = ndi.binary_fill_holes(m & ndi.binary_dilation(~fundo[y0:y1, x0:x1], iterations=1))
    rgb = a[y0:y1, x0:x1].copy()
    if feather:
        al = ndi.gaussian_filter(ndi.binary_erosion(m, iterations=7).astype(float), 4.5)
    else:
        # sem fio claro: a borda herda a cor do interior
        inner = ndi.binary_erosion(m, iterations=2)
        if inner.sum() == 0: inner = m
        _, (iy, ix) = ndi.distance_transform_edt(~inner, return_indices=True)
        e = ~inner
        rgb[e] = rgb[iy[e], ix[e]]
        al = np.clip((ndi.gaussian_filter(m.astype(float), 0.9) * 255 - 50) / 205, 0, 1)
    Image.fromarray(np.dstack([rgb, al * 255]).astype(np.uint8), "RGBA").save(f"{out}/{nm}.png")
    return dict(w=int(x1 - x0), h=int(y1 - y0))

meta = {nm: exportar(nm, c, feather=nm.startswith("boca")) for nm, c in nomes.items()}

def rgba(nm): return np.asarray(Image.open(f"{out}/{nm}.png").convert("RGBA")).astype(float)
def maior_blob(mask):
    lb, k = ndi.label(mask)
    if k == 0: return None
    sizes = ndi.sum(mask, lb, range(1, k + 1)); i = int(np.argmax(sizes)) + 1
    yy, xx = np.where(lb == i)
    return dict(x0=int(xx.min()), x1=int(xx.max()), y0=int(yy.min()), y1=int(yy.max()), cx=float(xx.mean()), cy=float(yy.mean()))

# ---- cabeça: pescoço, olhos, bigode ----
h = rgba("cabeca"); hh, hw = h.shape[:2]
op = h[..., 3] > 200
skin = op & (h[..., 0] > 200) & (h[..., 1] > 140) & (h[..., 0] - h[..., 2] > 40)
base_rows = np.where(op.any(1))[0]; ybot = base_rows.max()
cols = np.where(skin[ybot - 12:ybot - 2].any(0))[0]
neck = [float((cols.min() + cols.max()) / 2), float(ybot - 0.075 * hh)]
neck_w = float(cols.max() - cols.min())
dark = op & (h[..., :3].sum(2) < 230)
bigode = maior_blob(dark[int(hh * 0.55):int(hh * 0.82), :])
bigode = {k: (v + int(hh * 0.55) if k in ("y0", "y1", "cy") else v) for k, v in bigode.items()}
white = op & (h[..., :3].min(2) > 215)
lb, k = ndi.label(white[int(hh * 0.3):int(hh * 0.6), :])
eyes = []
for i in range(1, k + 1):
    yy, xx = np.where(lb == i)
    if len(yy) > 60: eyes.append([float(xx.mean()), float(yy.mean() + int(hh * 0.3)), float(xx.max() - xx.min())])
eyes = sorted(eyes, key=lambda e: -e[2])[:2]; eyes = sorted(eyes, key=lambda e: e[0])
pele = [int(v) for v in h[skin][:, :3].mean(0)]

# ---- bocas: escala e posição pelo bigode ----
bocas_at = {}
for nm in ("boca_fala", "boca_sorriso", "boca_o"):
    p = rgba(nm); ph = p.shape[0]
    bb = maior_blob((p[..., 3] > 60) & (p[..., :3].sum(2) < 230) & (np.arange(ph)[:, None] < ph * 0.55))
    s = (bigode["x1"] - bigode["x0"]) / max(1, bb["x1"] - bb["x0"])
    bocas_at[nm] = dict(s=round(float(s), 4), x=round(float(bigode["cx"] - bb["cx"] * s), 1), y=round(float(bigode["cy"] - bb["cy"] * s), 1))

# ---- tronco: gola e ombros ----
t = rgba("tronco"); th_, tw = t.shape[:2]
top = op_t = t[..., 3] > 200
gray = op_t & (np.abs(t[..., 0] - t[..., 1]) < 14) & (np.abs(t[..., 1] - t[..., 2]) < 18) & (t[..., :3].mean(2) > 95) & (t[..., :3].mean(2) < 190)
gx = np.where(gray[: int(th_ * 0.35)].any(0))[0]
gtop = int(np.where(gray[:, int(tw / 2)])[0].min()) if gray[:, int(tw / 2)].any() else int(th_ * 0.12)
neck_t = [float(tw / 2), float(gtop + 0.02 * th_)]
# gola por cima do pescoço: a camiseta e a jaqueta na faixa de cima, com um decote em U
yy, xx = np.mgrid[0:th_, 0:tw]
rx = max(neck_w * 0.5 * 1.02, tw * 0.15); ry = th_ * 0.055
g = (yy < gtop + th_ * 0.18) & (np.abs(xx - tw / 2) < tw * 0.27)
cut = ((np.abs(xx - tw / 2) <= rx) & (yy < gtop)) | ((((xx - tw / 2) / rx) ** 2 + ((yy - gtop) / ry) ** 2) <= 1)
gola = t.copy(); gola[..., 3] = np.clip(ndi.gaussian_filter(t[..., 3] * (g & ~cut), 0.8), 0, 255)
Image.fromarray(gola.astype(np.uint8), "RGBA").save(f"{out}/tronco_gola.png")
rows_sh = op_t[int(th_ * 0.2)]
xs = np.where(rows_sh)[0]
sh_a = [float(xs.min() + 0.06 * tw), float(th_ * 0.22)]
sh_b = [float(xs.max() - 0.06 * tw), float(th_ * 0.22)]

ua = meta["braco_a"]; fa = meta["antebraco_a"]
arm = dict(shoulder=[ua["w"] / 2, ua["h"] * 0.09], elbow=[ua["w"] / 2, ua["h"] * 0.915])
fore = dict(pivot=[fa["w"] / 2, fa["h"] * 0.073])
arm_len = (arm["elbow"][1] - arm["shoulder"][1]) + (fa["h"] - fore["pivot"][1])
arm_scale = 0.87 * th_ / arm_len

rig = dict(
    partes=meta,
    torso=dict(w=tw, h=th_, hip=[tw / 2, th_ * 0.97], neck=neck_t, ombro_a=sh_a, ombro_b=sh_b),
    cabeca=dict(w=hw, h=hh, neck=neck, olhos=[[e[0], e[1]] for e in eyes], olho_w=[e[2] for e in eyes], pele=pele),
    braco=arm, antebraco=fore, arm_scale=round(float(arm_scale), 4), bocas=bocas_at,
)
json.dump(rig, open(f"{out}/rig.json", "w"), indent=1)

# folha de conferência
sheet = Image.new("RGBA", (W, H), (60, 60, 70, 255))
for nm, c in nomes.items():
    sheet.alpha_composite(Image.open(f"{out}/{nm}.png"), (max(0, c["x0"] - 6), max(0, c["y0"] - 6)))
sheet.convert("RGB").save(f"{out}/folha_conferencia.png")
print(json.dumps({k: v for k, v in rig.items() if k != "partes"}, indent=1))
print("peças:", list(meta))
