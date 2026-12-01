"""Tira o halo claro do recorte das peças do boneco (aparece em fundo escuro ou azul).
1) ilhas pequenas (< 60 px) claras e sem cor que encostam no fundo transparente viram transparentes
   (sobra do fundo branco da arte original, entre os cachos e no contorno do colete);
2) a faixa de 5 px da borda mais clara que o miolo herda a cor do miolo (borda clara da arte original);
3) pixel semitransparente mais claro que o vizinho opaco sai; o resto herda a cor do opaco mais próximo.
Uso: python3 limpar_borda.py peca.png [...]  (sobrescreve; o original fica no git)"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd

def limpar(fn):
    im = np.array(Image.open(fn).convert("RGBA")).astype(np.float64)
    rgb, a = im[..., :3], im[..., 3]
    tirados = 0
    for _ in range(3):
        transp = a < 8
        lum = rgb.mean(-1); sat = rgb.max(-1) - rgb.min(-1)
        claro = (~transp) & (lum > 140) & (sat < 35)
        rot, n = nd.label(claro)
        if n == 0: break
        tam = nd.sum(np.ones_like(lum), rot, index=np.arange(1, n + 1))
        toca = nd.maximum(nd.binary_dilation(transp, iterations=2).astype(float), rot, index=np.arange(1, n + 1))
        sai = np.zeros(n + 1, bool); sai[1:] = (tam < 60) & (toca > 0)
        m = sai[rot]
        if not m.any(): break
        a[m] = 0; tirados += int(m.sum())
    # 2) faixa da borda (até 5 px do fundo) mais clara que o miolo da peça: herda a cor do miolo
    d = nd.distance_transform_edt(a >= 8)
    miolo = d >= 5
    _, (my, mx) = nd.distance_transform_edt(~miolo, return_indices=True)
    cor_miolo = rgb[my, mx]
    faixa = (a >= 8) & (d <= 5) & (rgb.mean(-1) > cor_miolo.mean(-1) + 22)
    rgb[faixa] = cor_miolo[faixa]
    opaco = a >= 250
    _, (iy, ix) = nd.distance_transform_edt(~opaco, return_indices=True)
    viz = rgb[iy, ix]
    semi = (a > 0) & (a < 250)
    clarosemi = semi & (rgb.mean(-1) > viz.mean(-1) + 40)
    a[clarosemi] = 0
    semi = (a > 0) & (a < 250)
    rgb[semi] = viz[semi]
    rgb[a == 0] = viz[a == 0]
    Image.fromarray(np.dstack([rgb, a]).clip(0, 255).astype(np.uint8), "RGBA").save(fn)
    return tirados, int(faixa.sum()), int(clarosemi.sum())

for fn in sys.argv[1:]:
    print(fn, limpar(fn))
