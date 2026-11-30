"""F1 da vogal tônica de "poderes" (é aberto: F1 alto; ê fechado: F1 baixo).
Acha a palavra pelo Whisper, divide em 3 sílabas pelo tempo e mede o F1 mediano nos trechos vozeados de cada terço."""
import sys
import numpy as np, parselmouth
from faster_whisper import WhisperModel
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, language="pt", word_timestamps=True, beam_size=5, initial_prompt="Comenta PODERES")
    ws = [x for s in segs for x in s.words]
    w = next((x for x in ws if "der" in x.word.lower() or "dêr" in x.word.lower() or "dér" in x.word.lower()), ws[1] if len(ws) > 1 else ws[0])
    snd = parselmouth.Sound(f).extract_part(w.start, w.end)
    fm = snd.to_formant_burg(max_number_of_formants=5, maximum_formant=5000)
    pit = snd.to_pitch()
    d = w.end - w.start; out = []
    for a, b in ((0, 0.33), (0.33, 0.66), (0.66, 1.0)):
        ts = np.linspace(a * d + 0.01, b * d - 0.01, 12)
        v = [fm.get_value_at_time(1, t) for t in ts if pit.get_value_at_time(t) == pit.get_value_at_time(t) and pit.get_value_at_time(t) > 0]
        v = [x for x in v if x == x]
        out.append(f"{np.median(v):4.0f}" if v else "  - ")
    print(f"{f.split('/')[-1]:14s} '{w.word.strip()}' {d:.2f}s  F1 po/DE/res = {' / '.join(out)}")
