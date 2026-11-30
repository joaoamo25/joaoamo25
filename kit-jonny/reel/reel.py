"""ESCALA 1:1 · Reel do Jonny: 4 skills que bombaram no GitHub (versões A e B).
Base: reel NOVOS que explodiram no GitHub (Abyssal Garden, Pinky, Chimera, Lastbook).
Estrelas lidas em 23/11/2026 na busca do GitHub. Demos: Abyssal Garden filmado rodando aqui (WebGPU), GIF oficial do Pinky,
Chimera aberto no navegador + som renderizado pela CLI dele, prints do site oficial do Lastbook.
Uso: python3 reel.py <pasta> <saida.mp4> [q0 q1]"""
import json, math, random, subprocess, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

R = Path(sys.argv[1]).resolve(); SAIDA = Path(sys.argv[2]).resolve(); KIT = Path(__file__).resolve().parents[1]
W, H, FPS = 1080, 1920, 30
PAPEL, TINTA, BLUE, COTA, LINHA, BRANCO = (237, 236, 230), (22, 24, 28), (27, 58, 107), (228, 178, 0), (185, 188, 194), (251, 250, 246)
CLAUDE, VERM, VERDE = (217, 119, 87), (214, 64, 52), (60, 160, 90)
SEG = dict(lado=96, topo=276, legenda=372)
T = json.load(open(R / "tempos.json"))          # falas: [{ini, fim, palavras:[[w,t],...]}], dur
DUR = T["dur"]; NQ = int(math.ceil(DUR * FPS))
F = T["falas"]

# ------------------------------------------------------------------ fontes e utilidades
_fc = {}
def fonte(n, px):
    k = (n, px)
    if k not in _fc: _fc[k] = ImageFont.truetype(str(KIT / "ativos" / "fontes" / f"{n}.woff"), px)
    return _fc[k]
SANS = lambda px, w=900: fonte(f"inter-tight-latin-{w}-normal", px)
SERIF = lambda px: fonte("instrument-serif-latin-400-italic", px)
MONO = lambda px: fonte("geist-mono-latin-700-normal", px)
def larg(t, f, tr=0.0): return sum(f.getlength(c) for c in t) + tr * f.size * max(0, len(t) - 1)
def txt(d, xy, t, f, cor, tr=0.0, anchor="ls"):
    x, y = xy
    if anchor == "ms": x -= larg(t, f, tr) / 2
    if anchor == "rs": x -= larg(t, f, tr)
    for c in t: d.text((x, y), c, font=f, fill=cor, anchor="ls"); x += f.getlength(c) + tr * f.size
    return x
def cl(x, a=0.0, b=1.0): return min(max(x, a), b)
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return x * x * (3 - 2 * x)
def back(x, s=1.7): x = cl(x); x -= 1; return 1 + x * x * ((s + 1) * x + s)
def lerp(a, b, t): return a + (b - a) * t

def cola(dst, im, cx, cy, a=1.0, ang=0.0, s=1.0, blur=0.0):
    if s != 1.0: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
    if ang: im = im.rotate(ang, Image.BICUBIC, expand=True)
    if blur > 0.3: im = im.filter(ImageFilter.GaussianBlur(blur))
    if a < 0.999: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * cl(a))))
    dst.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def sombra(im, a=0.35, r=18, dy=14):
    sh = Image.new("RGBA", (im.width + 2 * r * 2, im.height + 2 * r * 2), (0, 0, 0, 0))
    m = Image.new("RGBA", im.size, (0, 0, 0, 255)); m.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    sh.alpha_composite(m, (2 * r, 2 * r + dy)); sh = sh.filter(ImageFilter.GaussianBlur(r))
    sh.alpha_composite(im, (2 * r, 2 * r)); return sh

def tempo(i, k=0.0):
    """instante (s) da fala i; k em [0,1] interpola entre início e fim"""
    return F[i]["ini"] + (F[i]["fim"] - F[i]["ini"]) * k
def palavra(i, alvo):
    """instante (s) em que a palavra começa dentro da fala i (busca sem acento e sem pontuação)"""
    import unicodedata
    n = lambda s: "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isalnum())
    for w, t in F[i]["palavras"]:
        if n(alvo) in n(w): return t
    return F[i]["ini"]

# ------------------------------------------------------------------ ícones desenhados
_gh = {}
def github_mark(s, cor=TINTA):
    k = (s, cor)
    if k not in _gh:
        im = Image.open(R / "img" / "gh.png").convert("RGBA").resize((s, s), Image.LANCZOS)
        if cor != TINTA:
            c = Image.new("RGBA", im.size, cor + (255,)); c.putalpha(im.getchannel("A")); im = c
        _gh[k] = im
    return _gh[k]

def claude_mark(s, cor=CLAUDE):
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s
    rnd = random.Random(5)
    for k in range(12):
        a = k * math.pi / 6 + rnd.uniform(-0.08, 0.08); L = s * rnd.uniform(0.78, 0.98); w = s * 0.13
        p = [(c + math.cos(a + 1.5708) * w / 2, c + math.sin(a + 1.5708) * w / 2), (c + math.cos(a) * L, c + math.sin(a) * L),
             (c + math.cos(a - 1.5708) * w / 2, c + math.sin(a - 1.5708) * w / 2)]
        d.polygon(p, fill=cor + (255,))
    d.ellipse([c - s * 0.16, c - s * 0.16, c + s * 0.16, c + s * 0.16], fill=cor + (255,))
    return im.resize((s, s), Image.LANCZOS)

def estrela(d, cx, cy, r, cor):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=cor)

# ------------------------------------------------------------------ peças
def etiqueta(d, x, y, t, fundo=TINTA, cor=PAPEL, px=28, tr=0.08, p=1.0, ancora="l"):
    if p <= 0: return
    f = MONO(px); lw = larg(t, f, tr); padx, h = 16, px + 22
    if ancora == "c": x -= (lw + 2 * padx) / 2
    if ancora == "r": x -= lw + 2 * padx
    d.rectangle([x, y, x + 2 * padx + lw * eo(p), y + h], fill=fundo)
    if p > 0.25: txt(d, (x + padx, y + h - 13), t[:max(1, int(len(t) * eo((p - 0.25) / 0.75)))], f, cor, tr)

# ------------------------------------------------------------------ legenda e topo (molde do reel do Jonny)
QUEBRA = set(T.get("quebras", []))
def blocos():
    out = []
    for i, fa in enumerate(F):
        cur = []
        for w, t in fa["palavras"]:
            em = w.startswith("*"); w2 = w.replace("*", "").replace("|", "")
            cur.append((w2, int(round(t * FPS)), em))
            if w.endswith("|") or len(cur) >= 4 or w2[-1:] in ".,!?:": out.append(cur); cur = []
        if cur: out.append(cur)
    return out
BL = blocos()

def legenda(dst, q, escuro):
    i = -1
    for k, b in enumerate(BL):
        if (k == 0 or q >= b[0][1] - 2) and (k == len(BL) - 1 or q < BL[k + 1][0][1] - 2): i = k
    if i < 0: return
    b = BL[i]; fim = 10 ** 6 if i == len(BL) - 1 else BL[i + 1][0][1] - 2
    if q > b[-1][1] + 45 and (i == len(BL) - 1 or BL[i + 1][0][1] - b[-1][1] > 60): return
    sai = cl((q - (fim - 3)) / 3)
    x0 = SEG["lado"]; maxw = W - 2 * SEG["lado"]; x, linha = x0, 0
    for w, fq, em in b:
        f = SERIF(100) if em else SANS(86); tr = -0.01 if em else -0.035
        lw = larg(w, f, tr)
        if x > x0 and x + lw > x0 + maxw: x, linha = x0, linha + 1
        s = 1.0 if i == 0 else eo((q - (fq - 2)) / 6)
        if s > 0:
            lay = Image.new("RGBA", (int(lw) + 40, 160), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            cor = (COTA if escuro else BLUE) if em else (PAPEL if escuro else TINTA)
            txt(dl, (20, 112), w, f, cor + (255,), tr)
            a = cl(s * 1.8) * (1 - sai); bl = (1 - s) * 5 + sai * 5
            if bl > 0.3: lay = lay.filter(ImageFilter.GaussianBlur(bl))
            if a < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
            dst.alpha_composite(lay, (int(x - 20), int(SEG["legenda"] - 26 + linha * 100 + (1 - s) * 30)))
        x += lw + 20


def fundo(tom):
    cor = {"papel": PAPEL, "tinta": TINTA, "azul": BLUE}[tom]
    im = Image.new("RGBA", (W, H), cor + (255,)); d = ImageDraw.Draw(im)
    g = (22, 24, 28, 14) if tom == "papel" else (237, 236, 230, 12)
    for x in range(0, W, 60): d.line([x, 0, x, H], fill=g)
    for y in range(0, H, 60): d.line([0, y, W, y], fill=g)
    return im

CAPS = T["caps"]

# ------------------------------------------------------------------ dados das skills (GitHub Trending semanal, lido em 25/11/2026)
CONF = json.load(open(R / "conf_reel.json"))
IMG = Path(CONF["img"]) if Path(CONF["img"]).is_absolute() else R / CONF["img"]
BASE = {
    "sti": dict(nome="Stitch Skills", repo="google-labs-code/stitch-skills", faz="do Google: o design do seu site, em um arquivo", semana="+311", logo="av_google-labs-code.png", tr="tr_sti.png", rank=1),
    "asc": dict(nome="App Store Compliance", repo="mjmirza/app-store-compliance", faz="confere seu app antes da Apple reprovar", semana="+531", logo="av_mjmirza.png", tr="tr_asc.png", rank=2),
    "dia": dict(nome="Diagram Design", repo="cathrynlavery/diagram-design", faz="diagramas bonitos, sem cara de IA", semana="+731", logo="av_cathrynlavery.png", tr="tr_dia.png", rank=3),
    "sup": dict(nome="Superpowers", repo="obra/superpowers", faz="o Claude planeja e testa antes de codar", semana="+916", logo="av_obra.png", tr="tr_sup.png", rank=4),
}
SK = []
for chave, fala in CONF["skills"]:
    s = dict(BASE[chave]); s["k"] = chave; s["fala"] = fala; SK.append(s)
ORD_RANK = sorted(range(4), key=lambda k: SK[k]["rank"])
PW, PH = 880, 560

LOGO = {}
def logo(nome, s):
    k = (nome, s)
    if k not in LOGO:
        im = Image.open(IMG / nome).convert("RGBA")
        b = Image.new("RGBA", im.size, (255, 255, 255, 255)); b.alpha_composite(im); im = b
        w, h = im.size; m = max(w, h); q = Image.new("RGBA", (m, m), (255, 255, 255, 255)); q.alpha_composite(im, ((m - w) // 2, (m - h) // 2))
        im = q.resize((s, s), Image.LANCZOS)
        mk = Image.new("L", (s * 4, s * 4), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, s * 4 - 1, s * 4 - 1], radius=int(s * 0.9), fill=255)
        im.putalpha(mk.resize((s, s), Image.LANCZOS)); LOGO[k] = im
    return LOGO[k]

_CARD = {}
def cartao(k, w=880, h=176, destaque=False):
    kk = (k, destaque)
    if kk in _CARD: return _CARD[kk]
    s = SK[k]; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=BRANCO + (255,), outline=(COTA if destaque else TINTA) + (255,), width=8 if destaque else 4)
    im.alpha_composite(logo(s["logo"], 112), (32, 32)); d.rounded_rectangle([32, 32, 144, 144], radius=24, outline=(22, 24, 28, 60), width=2)
    f = MONO(24); lb = s["semana"] + " hoje"; lw = larg(lb, f, 0.04)
    px = 66
    while px > 30 and larg(s["nome"], SANS(px), -0.04) > w - 172 - lw - 90: px -= 2
    txt(d, (172, 92), s["nome"], SANS(px), TINTA, -0.04)
    txt(d, (174, 140), s["faz"], SANS(28, 600), (22, 24, 28, 170), -0.01)
    txt(d, (w - 34, 50), f"#{s['rank']:02d}", MONO(26), (22, 24, 28, 110), 0.1, anchor="rs")
    f = MONO(24); lb = s["semana"] + " hoje"; lw = larg(lb, f, 0.04)
    d.rectangle([w - 34 - lw - 24, 66, w - 34, 102], fill=COTA + (255,)); txt(d, (w - 34 - lw - 12, 93), lb, f, TINTA, 0.04)
    _CARD[kk] = im; return im

_TR = {}
def faixa_trending(k, w=888):
    if k not in _TR:
        im = Image.open(IMG / SK[k]["tr"].replace(".png", "_c.png")).convert("RGBA"); im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
        mk = Image.new("L", im.size, 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=16, fill=255)
        b = Image.new("RGBA", im.size, (0, 0, 0, 0)); b.paste(im, (0, 0), mk); _TR[k] = b
    return _TR[k]

# ------------------------------------------------------------------ demos (saídas reais dos testes)
TERM = json.load(open(R / "term.json"))
def terminal(chave, dt, w=PW, h=PH, maxl=None):
    im = Image.new("RGBA", (w, h), (13, 15, 19, 255)); d = ImageDraw.Draw(im)
    linhas = TERM[chave]; y = 58; f = MONO(25); fb = MONO(30)
    for i, (pre, t) in enumerate(linhas):
        t0 = 0.15 + i * 0.32
        if dt < t0 or (maxl is not None and i >= maxl): break
        n = len(t) if i else max(1, int(len(t) * cl((dt - t0) / 0.6)))
        cor = {"$ ": COTA, "ok": (90, 200, 120), "!": (240, 150, 60)}.get(pre, (237, 236, 230))
        if pre in ("1", "2", "3", "•"): cor = (237, 236, 230)
        big = chave == "tr" and pre == "ok"
        x = 30
        if pre == "$ ": x = txt(d, (x, y), "$ ", f, COTA + (255,), 0.02)
        elif pre == "ok": x = txt(d, (x, y), "OK ", f, (90, 200, 120, 255), 0.02)
        elif pre == "!": x = txt(d, (x, y), "▲ ", f, (240, 150, 60, 255), 0.02)
        elif pre in ("1", "2", "3"): x = txt(d, (x, y), pre + ". ", f, COTA + (255,), 0.02)
        elif pre == "•": x = txt(d, (x, y), "• ", f, COTA + (255,), 0.02)
        tt = t[:n]
        while larg(tt, fb if big else f, 0.02) > w - x - 24 and len(tt) > 4: tt = tt[:-2]
        if tt != t[:n] and len(tt) < len(t[:n]): tt = tt[:-1] + "…"
        txt(d, (x, y), tt, fb if big else f, (cor if not big else COTA) + (255,), 0.02)
        y += 62 if big else 56
    if int(dt * 2.5) % 2 == 0: d.rectangle([30, y - 30, 44, y - 4], fill=(237, 236, 230, 200))
    return im

_FF = {}
def ff_quadro(pasta, i):
    k = (pasta, i)
    if k not in _FF:
        fs = sorted((IMG / pasta).glob("*.jpg")); _FF.clear(); _FF[k] = Image.open(fs[min(len(fs) - 1, i)]).convert("RGB")
    return _FF[k]
def celular_ff(pasta, i, w=230):
    fr = ff_quadro(pasta, i); fr = fr.resize((w, int(fr.height * w / fr.width)), Image.BILINEAR)
    b = 9; W2, H2 = fr.width + 2 * b, fr.height + 2 * b
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W2 - 1, H2 - 1], radius=34, fill=(12, 13, 16, 255), outline=(80, 84, 92, 255), width=2)
    mk = Image.new("L", fr.size, 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, fr.width - 1, fr.height - 1], radius=26, fill=255)
    im.paste(fr, (b, b), mk); return im

def demo_ff(dt):
    im = Image.new("RGBA", (PW, PH), (13, 15, 19, 255)); d = ImageDraw.Draw(im)
    i = int(dt * FPS) % 360
    a = celular_ff("ffin", i, 200); b = celular_ff("ff", i, 200)
    im.alpha_composite(a, (150 - a.width // 2 + 80, 70)); im.alpha_composite(b, (PW - 230 - b.width // 2 + 0, 70))
    txt(d, (230, 50), "ANTES", MONO(24), (237, 236, 230, 200), 0.1, anchor="ms"); txt(d, (650, 50), "DEPOIS", MONO(24), COTA + (255,), 0.1, anchor="ms")
    d.polygon([(470, 300), (410, 270), (410, 330)], fill=COTA + (255,)); d.rectangle([380, 292, 420, 308], fill=COTA + (255,))
    return im

_IM = {}
def demo_imagem(nome, dt, ini=1.6, dur=2.6, fundo=(13, 17, 23)):
    """print real do teste, ajustado à largura da janela; rola devagar se for mais alto que ela"""
    if nome not in _IM:
        im = Image.open(R / "img" / nome).convert("RGB"); h = int(im.height * PW / im.width)
        _IM[nome] = im.resize((PW, h), Image.LANCZOS)
    sc = _IM[nome]; base = Image.new("RGBA", (PW, PH), fundo + (255,))
    y = -int(eio((dt - ini) / dur) * max(0, sc.height - PH)) if sc.height > PH else (PH - sc.height) // 2
    base.paste(sc, (0, y)); return base
_RB = {}
def demo_diagrama(dt):
    """diagrama real da skill: mostra inteiro, aproxima, passeia da etapa 1 à 5 e abre de novo no fim da fala"""
    if "im" not in _RB: _RB["im"] = Image.open(R / "img" / "robo.png").convert("RGB")
    im = _RB["im"]; IW, IH = im.size; asp = PW / PH
    cheio = (0, (IH - IW / asp) / 2, IW, IW / asp)                        # x, y, w, h
    zh = 660; zw = zh * asp; cy = 830
    def zoom(cx): x = min(max(cx - zw / 2, 0), IW - zw); return (x, cy - zh / 2, zw, zh)
    ent = eio((dt - 1.3) / 0.8); pan = eio((dt - 2.1) / 3.4); sai = eio((dt - 5.6) / 0.7)
    z = zoom(504 + (2296 - 504) * pan)
    bx = [c + (zc - c) * ent for c, zc in zip(cheio, z)]
    bx = [zc + (c - zc) * sai for c, zc in zip(cheio, bx)]
    x, y, w, h = bx
    return im.crop((int(x), int(y), int(x + w), int(y + h))).resize((PW, PH), Image.BICUBIC).convert("RGBA")
def quadro_demo(k, t, t0):
    dt = t - t0; ch = SK[k]["k"]
    if ch == "sti": return demo_imagem("design.png", dt, 1.4, 3.2)
    if ch == "dia": return demo_diagrama(dt)
    if ch == "asc":   # comando digitado na entrada; o resultado sai quando ele fala "Rodei"
        d1 = t - palavra(9, "rodei")
        return terminal(ch, dt, maxl=1) if d1 < 0 else terminal(ch, 0.47 + d1)
    if ch == "sup": return demo_imagem("plano.png", dt, 2.4, 3.6)
    return terminal(ch, dt)
ROT = {"sti": ("RODEI NO MEU SITE", COTA, TINTA), "asc": ("TESTEI AQUI", COTA, TINTA), "dia": ("FEITO PELA SKILL", COTA, TINTA), "sup": ("PLANO REAL", COTA, TINTA)}
TIT = {"sti": "stitch::extract-design-md · DESIGN.md", "asc": "app-store-compliance-guard · Calculadora", "dia": "diagram-design · o robô dos comentários", "sup": "superpowers · writing-plans"}
TOM = {"sti": "tinta", "asc": "azul", "dia": "papel", "sup": "tinta"}

# ------------------------------------------------------------------ cenas
def pilha_cartoes(im, t, y0=720, passo=150, s=0.84, t0=0.0, sai=0.0, ordem=None):
    ordem = ordem or ORD_RANK
    for j, k in enumerate(ordem):
        p = 1.0 if t0 <= 0 else eo((t - t0 - j * 0.08) / 0.3)
        if p <= 0: continue
        c = cartao(k, destaque=(j == 0))
        cola(im, sombra(c, 0.5), W / 2 - (1 - p) * -120 - sai * 140 * (j % 2 * 2 - 1), y0 + j * passo, a=p * (1 - sai), s=s)

_MARCA = {}
def marca(nome, px=150):
    if nome not in _MARCA:
        f = IMG / f"si_{nome}.png"
        _MARCA[nome] = Image.open(f).convert("RGBA").resize((px, px), Image.LANCZOS) if f.exists() else None
    return _MARCA[nome]

def chip_empresa(nome, icone):
    f = SANS(46); lw = larg(nome, f, -0.03); w = int(lw + (120 if icone else 56)); h = 92
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=46, fill=BRANCO + (255,))
    x = 28
    if icone is not None: im.alpha_composite(icone.resize((56, 56), Image.LANCZOS), (24, 18)); x = 94
    txt(d, (x, 63), nome, f, TINTA, -0.03); return im

def cena_gancho_B(t):
    im = fundo("tinta"); d = ImageDraw.Draw(im)
    chips = [("Google", marca("googlechrome")), ("Microsoft", None), ("Mozilla", marca("firefoxbrowser"))]
    ts = [0.0, palavra(0, "microsoft"), palavra(0, "mozilla")]
    for j, (n, ic) in enumerate(chips):
        p = 1.0 if j == 0 else eo((t - ts[j] + 0.1) / 0.25)
        if p <= 0: continue
        c = chip_empresa(n, ic); cola(im, sombra(c, 0.4), [250, 560, 850][j] if j else 260, 640 + (0 if j != 1 else 0), a=p, s=0.86 + 0.14 * back(p))
    # os 4 cartões já no primeiro quadro, com a de Google/Microsoft/Mozilla em destaque
    km = next(k for k in range(4) if SK[k]["k"] == "mwg")
    ordem = [km] + [k for k in ORD_RANK if k != km]
    for j, k in enumerate(ordem):
        c = cartao(k, destaque=(j == 0)); cola(im, sombra(c, 0.5), W / 2, 830 + j * 150, a=1.0, s=0.84 if j == 0 else 0.78)
    return im

_TRF = {}
def trending_full():
    if "f" not in _TRF:
        rows = [faixa_trending(k, 888) for k in ORD_RANK]
        h = sum(r.height for r in rows) + 12 * 3; b = Image.new("RGBA", (888, h), (0, 0, 0, 0)); y = 0
        for r in rows: b.alpha_composite(r, (0, y)); y += r.height + 12
        _TRF["f"] = b
    return _TRF["f"]

def contador(d, t, t0, y, alvo=2489):
    p = eo((t - t0) / 1.0); v = int(alvo * p)
    s = "+" + f"{v:,}".replace(",", ".")
    txt(d, (W / 2, y), s, SANS(190), COTA + (255,), -0.04, anchor="ms")
    txt(d, (W / 2, y + 74), "estrelas em 24 horas", SERIF(70), (237, 236, 230, 255), -0.01, anchor="ms")

def cena_trending(t, i):
    im = fundo("tinta"); d = ImageDraw.Draw(im); t0 = tempo(i)
    contador(d, t, t0, 820)
    p = eo((t - t0) / 0.35)
    tf = trending_full(); cola(im, sombra(tf, 0.5), W / 2, 1160 + (1 - p) * 60, a=p, s=1.0)
    if CONF["gancho"] == "B":
        tn = palavra(i, "nem")
        if t >= tn - 0.05:
            if "nem" not in _CAR: _CAR["nem"] = carimbo("NEM É A Nº 1", 84, COTA, -6)
            pp = cl((t - tn + 0.05) / 0.16); cola(im, _CAR["nem"], W / 2 + 170, 590, a=cl(pp * 2), s=1.5 - 0.5 * back(pp))
    return im

def cena_gancho_A(t):
    im = fundo("tinta"); d = ImageDraw.Draw(im)
    contador(d, t, -2.0, 700)
    pilha_cartoes(im, t, y0=930, passo=150, s=0.8)
    return im


_GC = {}
def texto_gigante(t_, px, cor):
    k = (t_, px, cor)
    if k not in _GC:
        f = SANS(px); lw = larg(t_, f, -0.05); im = Image.new("RGBA", (int(lw) + 80, int(px * 1.3)), (0, 0, 0, 0))
        txt(ImageDraw.Draw(im), (40, int(px * 1.02)), t_, f, cor + (255,), -0.05); _GC[k] = im
    return _GC[k]

_LC = {}
def logo_claude(px):
    """símbolo oficial do Claude (Simple Icons, cor da marca #D97757)"""
    if px not in _LC: _LC[px] = Image.open(IMG / "claude_oficial.png").convert("RGBA").resize((px, px), Image.LANCZOS)
    return _LC[px]

def cena_gancho_C(t):
    im = fundo("tinta")
    tsk = palavra(0, "skills"); tcl = palavra(0, "claude"); tsem = palavra(0, "semana")
    # EXPLODIRAM: gigante no 1º quadro, treme e encolhe pro topo quando ele segue falando
    px = 270
    while larg("EXPLODIRAM", SANS(px), -0.05) > 960: px -= 6
    enc = eo((t - tsk + 0.05) / 0.35)
    tre = max(0.0, 1 - t / 0.45) * 22
    rnd = random.Random(int(t * 60)); dx, dy = rnd.uniform(-tre, tre), rnd.uniform(-tre, tre)
    esc = 1.0 - 0.38 * enc; yy = lerp(880, 660, enc)
    L = texto_gigante("EXPLODIRAM", px, COTA)
    if t < 0.14:   # falha de imagem (RGB deslocado) só nos primeiros quadros
        for cor, off in (((214, 64, 52), -14), ((60, 200, 220), 14)):
            g = texto_gigante("EXPLODIRAM", px, cor); cola(im, g, W / 2 + dx + off, yy + dy, a=0.55, s=esc)
    cola(im, L, W / 2 + dx, yy + dy, s=esc)
    # logo do Claude no "no Claude", sai quando os cartões entram
    if tcl - 0.1 <= t < tsem + 0.15:
        pc = back(cl((t - tcl + 0.1) / 0.3)); sai = cl((t - tsem + 0.05) / 0.2)
        cola(im, logo_claude(400), W / 2, 1000, a=1 - sai, s=0.4 + 0.6 * pc)
    # os 4 cartões estouram em sequência no "semana"
    for j, k in enumerate(ORD_RANK):
        tj = tsem + j * 0.11
        if t < tj - 0.04: continue
        p = cl((t - tj + 0.04) / 0.22)
        c = cartao(k, destaque=(j == 0)); cola(im, sombra(c, 0.5), W / 2, 820 + j * 150, a=cl(p * 3), s=0.84 * (1.35 - 0.35 * back(p)))
    return im


def cena_teaser_C(t):
    im = fundo("tinta"); d = ImageDraw.Draw(im); t0 = tempo(2)
    tc = palavra(2, "cara")
    for j, k in enumerate(ORD_RANK):
        c = cartao(k, destaque=(j == 3)); y = 720 + j * 160
        if j < 3:
            cola(im, sombra(c, 0.4), W / 2, y, a=0.35, s=0.84)
        else:
            pz = 1 + 0.06 * eo((t - t0) / 1.6)
            tapa = Image.new("RGBA", c.size, (0, 0, 0, 0)); dt = ImageDraw.Draw(tapa)
            dt.rounded_rectangle([0, 0, c.width - 1, c.height - 1], radius=26, fill=TINTA + (255,), outline=COTA + (255,), width=6)
            txt(dt, (c.width / 2, c.height / 2 + 30), "? ? ?", SANS(96), COTA + (255,), 0.1, anchor="ms")
            rev = 0.0
            cola(im, sombra(c, 0.5), W / 2, y, a=rev, s=0.92 * pz)
            cola(im, tapa, W / 2, y, a=1 - rev, s=0.92 * pz)
    if t >= tc:
        if "cara" not in _CAR: _CAR["cara"] = carimbo("A ÚLTIMA", 96, COTA, -6)
        pp = cl((t - tc) / 0.16); cola(im, _CAR["cara"], W / 2 + 170, 1110, a=cl(pp * 2), s=1.5 - 0.5 * back(pp))
    return im

def cena_contador_C(t):
    im = fundo("tinta"); d = ImageDraw.Draw(im); t0 = tempo(1)
    contador(d, t, t0 - 0.05, 700)
    pt = eo((t - t0 - 0.25) / 0.35)
    if pt > 0:
        tf = trending_full(); cola(im, sombra(tf, 0.5), W / 2, 1090 + (1 - pt) * 60, a=pt, s=0.96)
    return im

def cena_skill(t, k):
    s = SK[k]; i = s["fala"]; t0 = tempo(i); tom = TOM[s["k"]]; im = fundo(tom); d = ImageDraw.Draw(im)
    p = eo((t - t0 + 0.05) / 0.3)
    cola(im, sombra(cartao(k, destaque=True), 0.45), W / 2 + (1 - p) * 120, 650, a=p, s=0.92)
    pt = eo((t - t0 - 0.05) / 0.3)
    if pt > 0: cola(im, sombra(faixa_trending(k, 820), 0.4), W / 2, 785 + (1 - pt) * 30, a=pt)
    pd = eo((t - t0 - 0.2) / 0.35)
    if pd > 0:
        jan = moldura(quadro_demo(k, t, t0 + 0.3), ROT[s["k"]], TIT[s["k"]])
        cola(im, sombra(jan, 0.5, 24, 18), W / 2, 1145 + (1 - pd) * 80, a=pd, s=0.86 + 0.06 * pd)
    if s["k"] == "asc":
        tb = palavra(s["fala"] + 3, "dois")
        if t >= tb - 0.05:
            if "riscos" not in _CAR: _CAR["riscos"] = carimbo("2 RISCOS ALTOS", 80, (214, 64, 52), -6)
            pp = cl((t - tb + 0.05) / 0.16); cola(im, _CAR["riscos"], W / 2 + 120, 1030, a=cl(pp * 2), s=1.5 - 0.5 * back(pp))
    if s["k"] == "sup":
        tb = palavra(s["fala"] + 1, "328")
        if tempo(s["fala"] + 1) - 0.05 <= t < tempo(s["fala"] + 2) + 0.6 and t >= tb - 0.05:
            if "328" not in _CAR: _CAR["328"] = carimbo("328 MIL ESTRELAS", 84, COTA, -5)
            pp = cl((t - tb + 0.05) / 0.16); cola(im, _CAR["328"], W / 2 + 60, 1030, a=cl(pp * 2), s=1.5 - 0.5 * back(pp))
    if s["k"] == "l30" and CONF["gancho"] == "B":
        tc = palavra(i, "campea")
        if t >= tc - 0.05:
            if "camp" not in _CAR: _CAR["camp"] = carimbo("Nº 1 DA SEMANA", 80, COTA, 7)
            pp = cl((t - tc + 0.05) / 0.16); cola(im, _CAR["camp"], W - 300, 500, a=cl(pp * 2), s=1.5 - 0.5 * back(pp))
    return im

def cena_pedido(t):
    i = CONF["pedido"]; im = fundo("papel"); t0 = tempo(i)
    PAL = CONF["palavra"]; ta = palavra(i, PAL.lower()); n = int(cl((t - ta + 0.1) / 0.3) * len(PAL))
    p = eo((t - t0) / 0.3)
    cola(im, sombra(caixa_comentario(PAL[:n], int(t * 3) % 2 == 0 or n < len(PAL)), 0.3), W / 2, 680 + (1 - p) * 40, a=p)
    tm = palavra(i, "mando")
    for j, k in enumerate(ORD_RANK):
        pk = eo((t - tm - j * 0.1) / 0.3)
        if pk <= 0: continue
        y = 820 + j * 108; s = SK[k]
        lay = Image.new("RGBA", (888, 92), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.rounded_rectangle([0, 0, 887, 91], radius=20, fill=BRANCO + (255,), outline=(22, 24, 28, 90), width=2)
        lay.alpha_composite(logo(s["logo"], 64), (16, 14))
        txt(dl, (100, 60), s["nome"], SANS(44), TINTA, -0.03)
        txt(dl, (868, 58), "link + como instalar", MONO(22), (22, 24, 28, 150), 0.04, anchor="rs")
        cola(im, lay, W / 2 + (1 - pk) * 80, y + 46, a=pk)
    return im

_PF = {}
def foto_perfil(px):
    if px not in _PF:
        im = Image.open(R / "img" / "perfil.jpg").convert("RGBA").resize((px, px), Image.LANCZOS)
        mk = Image.new("L", (px * 4, px * 4), 0); ImageDraw.Draw(mk).ellipse([0, 0, px * 4 - 1, px * 4 - 1], fill=255)
        im.putalpha(mk.resize((px, px), Image.LANCZOS)); _PF[px] = im
    return _PF[px]
def cartao_perfil(seguindo, pressao=0.0):
    w, h = 888, 400; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=34, fill=BRANCO + (255,))
    fp = foto_perfil(170); d.ellipse([34, 34, 34 + 186, 34 + 186], outline=COTA + (255,), width=6); im.alpha_composite(fp, (42, 42))
    txt(d, (250, 98), "joao.escala1p1", SANS(54), TINTA, -0.03)
    txt(d, (252, 150), "Empreendedorismo e IA", SANS(32, 600), (22, 24, 28, 170), -0.01)
    for j, (n_, l_) in enumerate((("82", "posts"), ("1.932", "seguidores"))):
        x = 252 + j * 230; txt(d, (x, 210), n_, SANS(40), TINTA, -0.02); txt(d, (x, 244), l_, SANS(26, 600), (22, 24, 28, 150))
    bx0, by0, bx1, by1 = 34, 290, w - 34, 366
    cor = (239, 239, 239) if seguindo else (0, 149, 246)
    s_ = 1 - 0.04 * pressao; cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2; hw, hh = (bx1 - bx0) / 2 * s_, (by1 - by0) / 2 * s_
    d.rounded_rectangle([cx - hw, cy - hh, cx + hw, cy + hh], radius=18, fill=cor + (255,))
    txt(d, (cx, cy + 14), "Seguindo" if seguindo else "Seguir", SANS(38, 700), (TINTA if seguindo else BRANCO) + (255,), -0.01, anchor="ms")
    return im
def cena_mesegue(t):
    i = CONF["mesegue"]; im = fundo("tinta"); t0 = tempo(i)
    p = eo((t - t0 + 0.05) / 0.3)
    tsg = palavra(i, "segue"); toque = tsg + 0.15
    seg = t >= toque; pr = cl(1 - abs(t - toque) / 0.12)
    c = cartao_perfil(seg, pr); cola(im, sombra(c, 0.5), W / 2, 820 + (1 - p) * 60, a=p, s=0.96)
    # dedo (círculo) tocando o botão
    if t0 + 0.2 < t < toque + 0.5:
        d = ImageDraw.Draw(im); a_ = cl((t - t0 - 0.2) / 0.2) * (1 - cl((t - toque - 0.25) / 0.25))
        r = 46 - 10 * pr; x, y = W / 2 + 160, 820 + 128
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(110 * a_)), outline=(255, 255, 255, int(220 * a_)), width=4)
    if seg:
        if "seg" not in _CAR: _CAR["seg"] = carimbo("NÃO PERDE NENHUMA", 72, COTA, -5)
        pp = cl((t - toque) / 0.16); cola(im, _CAR["seg"], W / 2, 1160, a=cl(pp * 2), s=1.5 - 0.5 * back(pp))
    return im

def cena(q):
    t = q / FPS
    if t >= tempo(CONF["pedido"]) - 0.05: return cena_pedido(t), False
    ks = sorted(range(4), key=lambda k: SK[k]["fala"], reverse=True)
    ms = CONF.get("mesegue")
    if ms is not None and t >= tempo(ms) - 0.05 and not any(t >= tempo(SK[k]["fala"]) - 0.05 and SK[k]["fala"] > ms for k in range(4)):
        return cena_mesegue(t), True
    for k in ks:
        if t >= tempo(SK[k]["fala"]) - 0.05: return cena_skill(t, k), TOM[SK[k]["k"]] != "papel"
    if CONF["gancho"] == "C":
        if t >= tempo(2) - 0.05: return cena_teaser_C(t), True
        if t >= tempo(1) - 0.05: return cena_contador_C(t), True
        return cena_gancho_C(t), True
    if CONF["gancho"] == "B":
        if t >= tempo(CONF["trend"][0]) - 0.05: return cena_trending(t, CONF["trend"][0]), True
        return cena_gancho_B(t), True
    return cena_gancho_A(t), True

def _batidas():
    b = [(0.0, 0.06, 0.0), (F[0]["fim"] - 0.3, 0.04, 0.0)]
    if CONF["gancho"] == "C":
        b = [(0.0, 0.10, 0.0), (palavra(0, "skills"), 0.04, 0.0), (palavra(0, "claude"), 0.05, 0.0)] + [(palavra(0, "semana") + j * 0.11, 0.05, 0.0) for j in range(4)] + [(tempo(1), 0.06, 0.18), (tempo(2), 0.05, 0.0), (palavra(2, "cara"), 0.08, 0.12)]
    b += [(tempo(s["fala"]), 0.05, 0.0) for s in SK]
    b += [(tempo(CONF["pedido"]), 0.05, 0.0), (palavra(CONF["pedido"], CONF["palavra"].lower()), 0.06, 0.0), (tempo(CONF["mesegue"]), 0.05, 0.0), (palavra(CONF["mesegue"], "segue"), 0.07, 0.10)]
    return b
def carrega(): pass

def carimbo(texto_, px, cor, ang, borda=10):
    f = SANS(px); lw = larg(texto_, f, -0.02); w, h = int(lw + 80), int(px * 1.25)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([borda // 2, borda // 2, w - borda // 2, h - borda // 2], radius=18, outline=cor + (255,), width=borda)
    txt(d, (40, int(px * 0.98)), texto_, f, cor + (255,), -0.02); return im.rotate(ang, Image.BICUBIC, expand=True)
_CAR = {}

_MOLD = {}
def moldura(img, rot=None, titulo=None):
    """demo dentro de uma janela de bordas arredondadas, com barra de título e etiqueta opcional"""
    pw, ph = img.size; w, h = pw + 8, ph + 8 + 44; k = (pw, ph)
    if k not in _MOLD:
        b = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=24, fill=TINTA + (255,))
        for i, c in enumerate([(214, 64, 52), COTA, (60, 160, 90)]): d.ellipse([22 + i * 26, 15, 38 + i * 26, 31], fill=c + (255,))
        mk = Image.new("L", (pw, ph), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=18, fill=255)
        _MOLD[k] = (b, mk)
    b, mk = _MOLD[k]; im = b.copy(); im.paste(img, (4, 48), mk); d = ImageDraw.Draw(im)
    if titulo: txt(d, (108, 33), titulo, MONO(20), (237, 236, 230, 170), 0.06)
    if rot:
        f = MONO(22); lw = larg(rot[0], f, 0.08)
        d.rectangle([w - 24 - lw - 28, 8, w - 24, 38], fill=rot[1] + (255,)); txt(d, (w - 24 - lw - 14, 31), rot[0], f, rot[2], 0.08)
    return im


def topo(im, q, escuro):
    t = q / FPS; k = max(i for i, c in enumerate(CAPS) if t >= c[0] - 0.1)
    d = ImageDraw.Draw(im); cor = (PAPEL + (190,)) if escuro else (BLUE + (255,))
    txt(d, (SEG["lado"], SEG["topo"] + 30), "// " + CAPS[k][1], MONO(24), cor, 0.12)
    txt(d, (W - SEG["lado"], SEG["topo"] + 18), "STATUS", MONO(18), cor, 0.16, anchor="rs")
    pv = eo((t - CAPS[k][0] + 0.1) / 0.25) if k else 1
    txt(d, (W - SEG["lado"], SEG["topo"] + 50 + (1 - pv) * 18), CAPS[k][2], MONO(26), ((COTA if escuro else TINTA) + (int(255 * cl(pv * 1.6)),)), 0.08, anchor="rs")
    y = SEG["topo"] + 70
    for k2 in range(89):
        x = SEG["lado"] + k2 * 10; d.line([x, y, x, y + (14 if k2 % 5 == 0 else 7)], fill=(PAPEL + (64,)) if escuro else (LINHA + (255,)), width=2)
    n = sum(1 for s in SK if t >= F[s["fala"]]["ini"] - 0.05)
    lw_ = (888 - 3 * 8) / 4
    for k in range(4):
        x0 = SEG["lado"] + k * (lw_ + 8)
        c = (COTA + (255,)) if k < n else ((PAPEL + (60,)) if escuro else (LINHA + (255,)))
        d.rectangle([x0, y + 20, x0 + lw_, y + 30], fill=c)


def caixa_comentario(texto_, cursor):
    w, h = 888, 116; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=58, fill=BRANCO + (255,), outline=TINTA + (255,), width=4)
    d.ellipse([22, 22, 94, 94], fill=COTA + (255,)); txt(d, (44, 76), "J", SANS(46), TINTA)
    x = txt(d, (120, 78), texto_, MONO(48), TINTA, 0.04)
    if cursor: d.rectangle([x + 6, 34, x + 11, 84], fill=TINTA + (255,))
    txt(d, (w - 40, 74), "Publicar", SANS(34, 700), BLUE + (255,) if texto_ else (150, 160, 180, 255), -0.01, anchor="rs")
    return im


CAMADA = R / "jonny_layer.webm"      # Jonny original (rig do Escala 1:1 renderizado no Remotion, fundo transparente)
_jq = {"q": None, "pr": None}
def jonny_original(q):
    """lê em sequência os quadros RGBA da camada do Jonny (um decodificador por bloco)"""
    if _jq["pr"] is None or _jq["q"] != q:
        if _jq["pr"]: _jq["pr"].kill()
        _jq["pr"] = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-c:v", "libvpx", "-i", str(CAMADA), "-vf", f"select=gte(n\\,{q})", "-vsync", "0",
                                      "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE)
        _jq["q"] = q
    buf = _jq["pr"].stdout.read(W * H * 4); _jq["q"] += 1
    if len(buf) < W * H * 4: return None
    return Image.frombuffer("RGBA", (W, H), buf, "raw", "RGBA", 0, 1)


BATIDAS = None
def quadro(q):
    global BATIDAS
    if BATIDAS is None: BATIDAS = _batidas()
    im, escuro = cena(q)
    j = jonny_original(q)
    if j is not None: im.alpha_composite(j)
    topo(im, q, escuro)
    if not (CONF["gancho"] == "C" and q / FPS < palavra(0, "skills") - 0.05): legenda(im, q, escuro)
    t = q / FPS; z = 1.0; fl = 0.0
    for tb, amp, fa in BATIDAS:
        x = (t - tb) / 0.28
        if 0 <= x < 1: z += amp * (1 - x) ** 2
        if fa and 0 <= x < 0.6: fl = max(fl, fa * (1 - x / 0.6))
    if z > 1.001:
        w, h = int(W * z), int(H * z); im = im.resize((w, h), Image.BILINEAR).crop(((w - W) // 2, (h - H) // 2, (w - W) // 2 + W, (h - H) // 2 + H))
    if fl > 0.01: im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * fl))))
    return im

def bloco(args):
    q0, q1, out = args
    carrega()
    pr = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for q in range(q0, q1): pr.stdin.write(quadro(q).convert("RGB").tobytes())
    pr.stdin.close(); assert pr.wait() == 0; return out

def main():
    q0, q1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, NQ)
    tmp = R / "build"; tmp.mkdir(exist_ok=True); n = 8; passo = (q1 - q0 + n - 1) // n
    partes = [(a, min(q1, a + passo), tmp / f"b_{a:05d}.mp4") for a in range(q0, q1, passo)]
    with Pool(n) as pool: outs = pool.map(bloco, partes)
    (tmp / "lista.txt").write_text("".join(f"file '{o}'\n" for o in outs))
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt")]
    if (q0, q1) == (0, NQ): cmd += ["-i", str(R / "build" / "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-shortest"]
    subprocess.run(cmd + ["-c:v", "copy", "-movflags", "+faststart", str(SAIDA)], check=True)

if __name__ == "__main__":
    main()
