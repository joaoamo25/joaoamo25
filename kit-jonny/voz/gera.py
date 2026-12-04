"""Gera as tomadas da voz clonada (OmniVoice), uma por seed, sem refazer as que já existem.
uso (de dentro da pasta voz/ do reel): python gera.py blocos.json 7,11
A referência fica em kit-jonny/ativos/voz/ref.wav, fora do git (é a sua voz)."""
import torch, json, sys, os
from pathlib import Path
torch.set_num_threads(4)
from omnivoice.models.omnivoice import OmniVoice
from omnivoice.utils.audio import save_audio
REF = Path(__file__).resolve().parents[1] / "ativos" / "voz" / "ref.wav"
REF_TXT = (REF.parent / "ref.txt").read_text(encoding="utf-8").strip()
m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
import re
def ia_acento(t):
    """REGRA FIXA do João: IA na voz é sempre "Í-Á" (acento agudo no A). Sem isso o clone fala "ia"/"ir"."""
    return re.sub(r"\bIAs\b", "Í-Ás", re.sub(r"\bIA\b", "Í-Á", t))
B = json.load(open(sys.argv[1])); SEEDS = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [7]
os.makedirs("takes", exist_ok=True)
for k, t in B.items():
    for s in SEEDS:
        out = f"takes/{k}_s{s}.wav"
        if os.path.exists(out): continue
        torch.manual_seed(s); a = m.generate(text=ia_acento(t), language="pt", ref_audio=str(REF), ref_text=REF_TXT, num_step=32)
        save_audio(out, a[0], m.sampling_rate); print(k, s, flush=True)
