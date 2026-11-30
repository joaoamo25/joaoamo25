"""Probabilidade de inglês que o Whisper dá à palavra do nome, recortada sozinha (média de 3 recortes levemente diferentes)."""
import os, sys, subprocess, numpy as np
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
import tempfile; O = os.path.join(tempfile.gettempdir(), "_mede_ingles.wav")
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, language="pt", word_timestamps=True, beam_size=5)
    ws = [x for s in segs for x in s.words]
    w = ws[-1]
    ps = []
    for pad in (0.0, 0.04, 0.08):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(max(0, w.start - pad)), "-to", str(w.end + pad), "-i", f, o := O], check=True)
        a = decode_audio(O, 16000)
        lang, p, todas = m.detect_language(a)
        d = dict(todas); ps.append((d.get("en", 0), d.get("pt", 0)))
    en = np.mean([x[0] for x in ps]); pt = np.mean([x[1] for x in ps])
    print(f"{f.split('/')[-1]:14s} en={en:.2f} pt={pt:.2f} palavra={w.word.strip()}")
