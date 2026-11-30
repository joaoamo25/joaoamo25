"""Gera src/dados.json para a camada do Jonny a partir do tempos.json e da narração de um reel.
uso: python3 dados.py <pasta do reel> lista
(lista: cada fala abre apontando pro cartão, aponta pra demo no meio e apresenta no fim; o pedido acena)"""
import json, math, sys, unicodedata
from pathlib import Path
import numpy as np, soundfile as sf
R = Path(sys.argv[1]); qual = sys.argv[2]; FPS = 30
T = json.load(open(R / "tempos.json")); F = T["falas"]; DUR = T["dur"]; N = int(math.ceil(DUR * FPS))
def n(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isalnum())
def p(i, alvo):
    for w, t in F[i]["palavras"]:
        if n(alvo) in n(w): return t
    return F[i]["ini"]
ini = lambda i: F[i]["ini"]
# batida por palavra: peso pelo tamanho da palavra (igual ao reel antigo)
onsets = [dict(t=t, peso=min(1, len("".join(c for c in w if c.isalnum())) / 7)) for fa in F for w, t in fa["palavras"]]
# boca: volume da voz em dB por quadro
nar, sr = sf.read(R / "build" / "narracao.wav", dtype="float32")
if nar.ndim > 1: nar = nar.mean(1)
boca = []
for q in range(N):
    x = nar[int(q / FPS * sr):int((q + 1) / FPS * sr)]
    boca.append(round(float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-6)), 1) if len(x) else -90.0)
CAM_, FIG, FIG_B = [0, 0], [-0.85, -0.45], [-0.8, 0.1]
if qual == "lista":
    # genérico: cada fala abre apontando pra cima (cartão), aponta pra demo no meio e apresenta no fim; pedido acena
    nf = len(F); g = [(0.0, "apresenta")]; rosto = [(0, "surpresa", CAM_)]
    for i in range(nf):
        a, b = F[i]["ini"], F[i]["fim"]
        if i == nf - 1:
            g += [(a, "apontaCimaEsq"), (a + (b - a) * 0.5, "apresenta"), (max(a, b - 0.6), "aceno")]
            rosto += [(a, "feliz", FIG), (b - 0.6, "feliz", CAM_)]
        elif i > 0:
            g += [(a, "apontaCimaEsq"), (a + (b - a) * 0.4, "apontaEsq"), (a + (b - a) * 0.8, "apresenta")]
            rosto += [(a, "focado", FIG), (a + (b - a) * 0.75, "feliz" if i % 2 else "surpresa", CAM_)]
        else:
            g += [(a + 0.4, "apontaCimaEsq"), (b - 0.3, "ombros")]
    g = sorted(g); g = [x for k, x in enumerate(g) if k == 0 or x[0] - g[k - 1][0] > 0.12]
    zoom = [(F[-1]["ini"], F[-1]["ini"] + 1.2, 0.45)]
    saltos = [F[0]["fim"] - 0.2, F[-1]["ini"] + 0.3]
else:
    raise SystemExit("roteiro desconhecido")
gestos = [dict(t=round(t, 3), pose=x) for t, x in sorted(g)]
rosto = [dict(t=round(t, 3), expr=e, olhar=o) for t, e, o in sorted(rosto, key=lambda r: r[0])]
# piscadas com intervalo natural
import random
rnd = random.Random(11); piscas = []; t = 1.2
while t < DUR:
    piscas.append(round(t, 2))
    if rnd.random() < 0.18: piscas.append(round(t + 0.25, 2))
    t += rnd.uniform(2.6, 4.8)
# câmera: posição do quadril e escala (zoom do reel antigo: escala 0,95 -> 0,95*(1+0,5z), quadril vai de (830,1969) a (560,2190))
def ee(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
cam = []
for q in range(N):
    t = q / FPS
    z = sum(s * (ee((t - a) / 0.25) - ee((t - b) / 0.3)) for a, b, s in zoom)
    esc = 0.95 * (1 + 0.5 * z)
    hx = 830 + (560 - 830) * z; hy = 1969 + (2190 - 1969) * z
    k = min(max(t / 0.55, 0), 1); entra = 0 if qual == "lista" else (1 - k) ** 3 * 700        # entrada: sobe do pé do quadro (no assin3 ele já está em cena no 1º quadro)
    for ts in saltos:
        x = (t - ts) / 0.4
        if 0 < x < 1: hy -= 60 * math.sin(math.pi * x)
    cam.append([round(hx, 1), round(hy + entra, 1), round(esc, 4)])
json.dump(dict(n=N, onsets=onsets, gestos=gestos, rosto=rosto, boca=boca, piscas=piscas, cam=cam), open(Path(__file__).parent / "src" / "dados.json", "w"))
print("quadros", N, "gestos", len(gestos), "expressões", len(rosto), "piscadas", len(piscas))
