"""Biblioteca de efeitos sonoros do Escala 1:1, sintetizada (sem licença de terceiros).
Uso: python3 sintetizar.py pasta_saida   -> WAVs 48 kHz mono, normalizados a -1 dBFS de pico."""
import sys, os, wave
import numpy as np
SR = 48000
out = sys.argv[1] if len(sys.argv) > 1 else "sfx"; os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(7)
def t(d): return np.arange(int(SR * d)) / SR
def env(n, a=0.002, r=0.1, shape=4.0):
    x = np.arange(n) / SR; e = np.minimum(1, x / max(a, 1e-4)) * np.exp(-shape * x / r); return e
def lp(x, a):  # passa-baixa de 1 polo
    y = np.zeros_like(x); s = 0.0
    for i, v in enumerate(x): s += a * (v - s); y[i] = s
    return y
def hp(x, a): return x - lp(x, a)
def salvar(nome, x, ganho=1.0):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.89 * ganho
    with wave.open(f"{out}/{nome}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())

# pop: bolha (seno com queda rápida de tom)
for nome, f0, f1, d in (("pop", 900, 260, 0.11), ("pop_alto", 1300, 420, 0.09), ("pop_grave", 520, 150, 0.14)):
    x = t(d); f = f1 + (f0 - f1) * np.exp(-x * 45); ph = 2 * np.pi * np.cumsum(f) / SR
    salvar(nome, np.sin(ph) * env(len(x), 0.001, d, 5) + 0.15 * rng.standard_normal(len(x)) * env(len(x), 0.0005, 0.01))
# whoosh: ruído com filtro varrendo
for nome, d, a0, a1 in (("whoosh", 0.42, 0.02, 0.35), ("whoosh_curto", 0.22, 0.04, 0.4), ("aviao", 0.9, 0.015, 0.25)):
    x = t(d); n = rng.standard_normal(len(x)); y = np.zeros_like(n); s = 0.0
    alfa = a0 + (a1 - a0) * np.sin(np.pi * x / d) ** 2
    for i in range(len(n)): s += alfa[i] * (n[i] - s); y[i] = s
    salvar(nome, y * np.sin(np.pi * x / d) ** 1.5, 0.8)
# tecla: clique curto de teclado (duas batidas: descida e volta)
for k in range(4):
    x = t(0.06); n = rng.standard_normal(len(x))
    b = hp(n, 0.25) * env(len(x), 0.0003, 0.012, 6) + 0.6 * np.sin(2 * np.pi * (1800 + 300 * k) * x) * env(len(x), 0.0003, 0.006, 6)
    b2 = np.roll(hp(n, 0.3) * env(len(x), 0.0003, 0.008, 6) * 0.45, int(0.028 * SR)); salvar(f"tecla{k}", b + b2, 0.55)
# tique da legenda: madeira bem leve
x = t(0.05); salvar("tique", np.sin(2 * np.pi * 1450 * x) * env(len(x), 0.0004, 0.018, 6) + 0.4 * np.sin(2 * np.pi * 2900 * x) * env(len(x), 0.0004, 0.01, 6), 0.45)
# ding: sino (parciais inarmônicos)
x = t(1.2); y = sum(a * np.sin(2 * np.pi * f * x) * np.exp(-x * dmp) for f, a, dmp in ((1046, 1, 3), (2093, 0.45, 4.5), (2637, 0.3, 6), (3520, 0.18, 8)))
salvar("ding", y * env(len(x), 0.002, 2, 1), 0.8)
# risco: caneta riscando (ruído filtrado com tremulação)
x = t(0.35); n = hp(rng.standard_normal(len(x)), 0.4); trem = 0.6 + 0.4 * np.sin(2 * np.pi * 38 * x)
salvar("risco", n * trem * np.sin(np.pi * x / 0.35) ** 0.6, 0.6)
# carimbo/baque: thump grave
x = t(0.25); f = 60 + 120 * np.exp(-x * 30)
salvar("baque", np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(x), 0.001, 0.2, 5) + 0.3 * hp(rng.standard_normal(len(x)), 0.3) * env(len(x), 0.0005, 0.02, 6))
# boing de surpresa: mola
x = t(0.45); f = 300 + 180 * np.sin(2 * np.pi * 9 * x) * np.exp(-x * 5)
salvar("boing", np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(x), 0.002, 0.4, 3), 0.55)
# brilho: arpejo subindo (aparece algo bom)
y = np.zeros(int(SR * 0.6))
for i, f in enumerate((1318, 1568, 2093, 2637)):
    x = t(0.3); s = int(i * 0.06 * SR); y[s:s + len(x)] += np.sin(2 * np.pi * f * x) * env(len(x), 0.001, 0.25, 5) * 0.6
salvar("brilho", y, 0.6)
print(sorted(os.listdir(out)))
