"""Reel ÚTIL (4 skills do GitHub Trending). Narração + efeitos nos tempos das cenas (padrão Escala). Grava build/mix.wav a -14 LUFS."""
import json, subprocess, sys, unicodedata
from pathlib import Path
import numpy as np, soundfile as sf, pyloudnorm as pyln
R = Path(sys.argv[1]); SR = 48000; SFX = Path(__file__).resolve().parents[1] / "ativos" / "sfx"
T = json.load(open(R / "tempos.json")); F = T["falas"]
nar, _ = sf.read(R / "build" / "narracao.wav", dtype="float32"); N = len(nar)
def le(p, af="highpass=f=70"):
    return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), "-af", af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
fx = np.zeros(N, np.float32)
def put(nome, t, db, a=0.0, b=None):
    x = le(SFX / f"{nome}.mp3")[int(a * SR):int(b * SR) if b else None]; k = min(len(x), 1200); x[-k:] *= np.linspace(1, 0, k)
    x = x / (np.abs(x).max() + 1e-9) * 10 ** (db / 20); i = int(max(0, t) * SR); j = min(N, i + len(x))
    if i < N: fx[i:j] += x[:j - i]
def n(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isalnum())
def pal(i, alvo):
    for w, t in F[i]["palavras"]:
        if n(alvo) in n(w): return t
    return F[i]["ini"]
CR = json.load(open(R / "conf_reel.json")); PED = CR["pedido"]
# gancho: os cartões já em cena
if CR["gancho"] != "C":
    put("boom1", 0.0, -13, 0, .48)
    for k in range(4): put("bp2", 0.05 + 0.09 * k, -20, .17, .45)
if CR["gancho"] == "B":
    put("tap", pal(0, "microsoft"), -15, .26, .55); put("tap", pal(0, "mozilla"), -15, .26, .55)
    tr = CR["trend"][0]; l30 = [f for c, f in CR["skills"] if c == "l30"][0]
    put("wh4", F[tr]["ini"] - 0.2, -16, 0, .5); put("boom3", pal(tr, "nem"), -12, 0, .5); put("ct4", F[tr]["ini"] + 0.3, -21, 0, .42)
    put("boom1", pal(l30, "campea"), -13, 0, .48)
elif CR["gancho"] == "C":
    put("boom3", 0.0, -8, 0, .6); put("glitch", 0.0, -15); put("wh2", 0.02, -18, 0, .5)
    put("tap", pal(0, "claude"), -14, .26, .55)
    for k in range(4): put("boom1", pal(0, "semana") + k * 0.11, -15, 0, .4); put("bp2", pal(0, "semana") + k * 0.11, -18, .17, .45)
    for k in range(10): put("tap2", F[1]["ini"] + k * 0.1, -22 + k * 0.5)
    put("ct4", F[1]["ini"] + 1.05, -14, 0, .42)
    put("wh4", F[2]["ini"] - 0.15, -16, 0, .5); put("drone", F[2]["ini"], -24, 0, 1.4); put("boom3", pal(2, "cara"), -11, 0, .55)
else:
    put("boom3", pal(1, "12"), -13, 0, .5)
for chave, f in CR["skills"]:
    put("wh4", F[f]["ini"] - 0.2, -16, 0, .5); put("tap", F[f]["ini"] + 0.05, -14, .26, .55); put("ct4", F[f]["ini"] + 0.35, -23, 0, .42)
    for k in range(6): put("tap2", F[f]["ini"] + 0.5 + k * 0.08, -25)
ASC = [f for c, f in CR["skills"] if c == "asc"][0]; SUP = [f for c, f in CR["skills"] if c == "sup"][0]
put("boom3", pal(ASC + 3, "dois"), -12, 0, .55); put("glitch", pal(ASC + 3, "dois"), -21)
put("boom1", pal(SUP + 1, "328"), -12, 0, .45); put("ct4", pal(SUP + 1, "328") + 0.1, -16, 0, .42)
MS = CR["mesegue"]; put("wh4", F[MS]["ini"] - 0.2, -16, 0, .5); put("tap", pal(MS, "segue") + 0.15, -12, .26, .55); put("bp2", pal(MS, "segue") + 0.2, -16, .17, .45); put("boom1", pal(MS, "segue") + 0.3, -16, 0, .4)
put("wh4", F[PED]["ini"] - 0.2, -15, 0, .5)
PAL = CR["palavra"]
for k in range(len(PAL)): put("tap2", pal(PED, PAL.lower()) - 0.1 + k * 0.07, -20)
put("ct4", pal(PED, "mando"), -20, 0, .42)
for k in range(4): put("bp2", pal(PED, "mando") + 0.1 * k, -19, .17, .45)
mix = nar + fx; m = pyln.Meter(SR); mix *= 10 ** ((-14 - m.integrated_loudness(mix)) / 20)
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
mix *= 10 ** (-1.0 / 20) / np.abs(mix).max()
print("LUFS", round(m.integrated_loudness(mix), 2), "pico", round(20 * np.log10(np.abs(mix).max()), 2))
sf.write(R / "build" / "mix.wav", np.stack([mix, mix], 1), SR, subtype="FLOAT")
