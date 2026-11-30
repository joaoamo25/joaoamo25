"""Escolhe a melhor tomada por fala (menor erro de texto, depois a mais natural no ritmo), apara silêncios, monta a narração,
transcreve com tempo por palavra e grava tempos.json, env.npy (volume por quadro) e build/narracao.wav."""
import glob, json, re, subprocess, sys, unicodedata, difflib
from pathlib import Path
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel

R = Path(sys.argv[1]); V = R / "voz"; SR = 48000; FPS = 30
falas = json.load(open(V / "legenda.json"))      # texto exibido (a voz leu a versão fonética de falas.json)
CONF = json.load(open(V / "conf.json"))
PAUSA = CONF["pausa"]; DEST = {int(k): v for k, v in CONF["dest"].items()}; QUEB = {int(k): v for k, v in CONF["queb"].items()}
def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    for a_, b_ in CONF["troca"]: s = s.replace(a_, b_)
    return re.sub(r"[^a-z0-9 ]", " ", s).split()
def wer(a, b):
    a, b = norm(a), norm(b); sm = difflib.SequenceMatcher(None, a, b); return 1 - sm.ratio()
RITMO = float(CONF.get("ritmo", 1.0))   # acelera a fala sem mudar o tom (atempo), pro ritmo do reel REPO
def le(p):
    af = ["-af", f"atempo={RITMO}"] if RITMO != 1.0 else []
    return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), *af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
def apara(x, lim=0.012):
    env = np.convolve(np.abs(x), np.ones(480) / 480, "same"); idx = np.nonzero(env > lim)[0]
    if not len(idx): return x
    a = max(0, idx[0] - int(0.03 * SR)); b = min(len(x), idx[-1] + int(0.06 * SR)); return x[a:b]

asr = WhisperModel("medium", device="cpu", compute_type="int8")
def ouvir(x):
    x16 = x[::3].astype(np.float32); s, _ = asr.transcribe(x16, language="pt", word_timestamps=True, initial_prompt=CONF["prompt"])
    s = list(s); return " ".join(w.text for w in s).strip(), [(w.word.strip(), w.start, w.end) for seg in s for w in seg.words]

FORCA = {int(k): v for k, v in CONF.get("forca", {}).items()}
esc = []
for i, t in enumerate(falas):
    cand = []
    for f in sorted(glob.glob(str(V / "takes" / f"f{i:02d}_s*.wav"))):
        x = apara(le(f)); h, _ = ouvir(x); n = len(norm(t)); dur = len(x) / SR
        cand.append(dict(f=f, wer=round(wer(t, h), 3), dur=round(dur, 2), ps=round(n / dur, 2), ouvido=h))
    cand.sort(key=lambda c: (round(c["wer"], 2), -c["ps"]))
    if i in FORCA:
        alvo = str((V / FORCA[i]).resolve())
        cand = [c for c in cand if str(Path(c["f"]).resolve()) == alvo] or cand
        if not any(str(Path(c["f"]).resolve()) == alvo for c in cand):
            x = apara(le(V / FORCA[i])); h, _ = ouvir(x); cand = [dict(f=str(V / FORCA[i]), wer=round(wer(t, h), 3), dur=round(len(x) / SR, 2), ps=round(len(norm(t)) / (len(x) / SR), 2), ouvido=h)]
    m = cand[0]; esc.append(m)
    print(f"f{i:02d} {Path(m['f']).name} wer={m['wer']} {m['ps']} pal/s | {m['ouvido']}" + ("   <<< REVISAR" if m["wer"] > 0.12 else ""))

partes, tempos, pos = [], [], 0.0
for i, m in enumerate(esc):
    x = apara(le(m["f"])); ini = pos
    partes.append(x); pos += len(x) / SR
    tempos.append(dict(ini=round(ini, 3), fim=round(pos, 3)))
    if PAUSA[i] > 0: partes.append(np.zeros(int(PAUSA[i] * SR), np.float32)); pos += PAUSA[i]
pos += 1.2; partes.append(np.zeros(int(1.2 * SR), np.float32))
nar = np.concatenate(partes); nar = nar / (np.abs(nar).max() + 1e-9) * 0.89
(R / "build").mkdir(exist_ok=True); sf.write(R / "build" / "narracao.wav", nar, SR, subtype="FLOAT")

# tempo por palavra: palavras do roteiro alinhadas às do ASR dentro de cada fala
for i, (t, tp) in enumerate(zip(falas, tempos)):
    x = nar[int(tp["ini"] * SR):int(tp["fim"] * SR)]; _, ws = ouvir(x)
    ref = t.split(); hn = [norm(w)[0] if norm(w) else "" for w, _, _ in ws]
    pal = []; j = 0
    for k, w in enumerate(ref):
        nw = norm(w); alvo = nw[0] if nw else ""
        best = None
        for jj in range(j, min(len(ws), j + 4)):
            if hn[jj] and (hn[jj] == alvo or difflib.SequenceMatcher(None, hn[jj], alvo).ratio() > 0.6): best = jj; break
        if best is None:
            tt = (pal[-1][1] + 0.18) if pal else tp["ini"]
        else:
            tt = tp["ini"] + ws[best][1]; j = best + 1
        wl = w
        if w in DEST.get(i, []): wl = "*" + w + "*"
        if w in QUEB.get(i, []): wl += "|"
        pal.append([wl, round(tt, 3)])
    for k in range(1, len(pal)):
        if pal[k][1] < pal[k - 1][1] + 0.08: pal[k][1] = round(pal[k - 1][1] + 0.08, 3)
    tp["palavras"] = pal

env = np.convolve(np.abs(nar), np.ones(1200) / 1200, "same"); por_q = np.array([env[int(q / FPS * SR):int((q + 1) / FPS * SR)].mean() for q in range(int(len(nar) / SR * FPS))])
por_q = por_q / (np.percentile(por_q, 97) + 1e-9); np.save(R / "env.npy", np.clip(por_q, 0, 1))
caps = [[0 if c[0] == 0 else tempos[c[0]]["ini"], c[1], c[2]] for c in CONF["caps"]]
json.dump(dict(dur=round(pos, 3), falas=tempos, caps=caps), open(R / "tempos.json", "w"), ensure_ascii=False, indent=1)
json.dump(esc, open(R / "voz" / "escolha.json", "w"), ensure_ascii=False, indent=1)
print("duração", round(pos, 2))
