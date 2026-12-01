# Kit do Jonny

Tudo o que faz um reel do Jonny: o boneco animado com a voz clonada do João, em cima de cenas de lista ("4 skills que..."). O exemplo completo é o reel PODERES de 27/11/2026.

```
roteiro  →  voz clonada  →  narração montada  →  boneco  →  cenas + som  →  reel.mp4
ROTEIRO.md   voz/gera.py      voz/monta.py      boneco/     reel/reel.py    1080x1920
                              (tempos.json)                 reel/mix.py
```

## O que tem aqui

| pasta | o que faz |
|---|---|
| `REFERENCIAS.md` | o que dá certo, com os números de cada reel do Jonny |
| `personagem/` | como fazer o seu próprio boneco: base, kit de peças, recorte automático e juntas |
| `ROTEIRO.md` | regras de texto, grafias que o clone precisa e o modelo em branco |
| `voz/gera.py` | gera as tomadas da voz (OmniVoice), uma por seed |
| `voz/monta.py` | escolhe a melhor tomada por fala (erro de texto), monta a narração e grava `tempos.json` com o tempo de cada palavra |
| `voz/mede_ingles.py` | nota de "inglês" de um nome (ex.: GitHub), pra escolher a grafia por medida |
| `voz/vogal.py` | F1 das sílabas de uma palavra (vogal aberta ou fechada, ex.: "podÊres") |
| `boneco/` | camada do Jonny em Remotion: `dados.py` transforma a narração em gestos, boca, piscadas e câmera; o Remotion renderiza com fundo transparente |
| `reel/reel.py` | desenha as cenas (gancho, contador, cartões, demos, "me segue", pedido) e junta tudo |
| `reel/mix.py` | narração + efeitos nos tempos das cenas, a -14 LUFS, sem música |
| `reel/still.py` | quadros soltos pra conferir antes do render |
| `exemplo-poderes/` | configuração real do reel PODERES (roteiro, voz, cenas, terminal) |

## Imagens e referências

- `imagens/`: as 13 peças do boneco (cabeça, bocas, olhos, braços, tronco), `folha_pecas.jpg` e `folha_poses.jpg` (poses tiradas do reel PODERES). As mesmas peças ficam em `boneco/public/joao/`, que é de onde o Remotion lê.
- `REFERENCIAS.md`: os 17 reels do Jonny com views, retenção e salvos, e o que os 4 maiores têm em comum.
- `referencias/capas_jonny.jpg` e `referencias/capas/`: a capa de cada um, do maior pro menor.
- `ativos/fontes/`: Inter Tight, Geist Mono e Instrument Serif (licença OFL).

## O que NÃO está aqui (de propósito)

| arquivo | onde pôr | por quê fica fora |
|---|---|---|
| `ref.wav` + `ref.txt` | `ativos/voz/` | é a voz do João: o repositório é público e com ela qualquer um clona a voz dele |
| efeitos sonoros (`boom1.mp3`, `tap.mp3`, `wh4.mp3`...) | `ativos/sfx/` | a licença de cada arquivo é da fonte original |

`ref.txt` é o texto exato falado no `ref.wav`.

## Requisitos

- Python 3.11+ com `omnivoice`, `torch`, `faster-whisper`, `soundfile`, `numpy`, `pillow`, `pyloudnorm`, `praat-parselmouth`
- `ffmpeg`
- Node 18+ (`cd boneco && npm install`) e um Chromium (o Remotion usa)
- 4 núcleos dão conta. Uma tomada leva ~1,5 min. **Nunca rode duas gerações de voz ao mesmo tempo.**

## Passo a passo (um reel novo)

Crie a pasta do reel copiando o exemplo: `cp -r exemplo-poderes ../reels/minha-lista` e ponha as imagens das demos em `img/`.

1. **Roteiro.** Escreva seguindo o `ROTEIRO.md`:
   - `voz/legenda.json` com o texto que aparece na tela, uma fala por linha;
   - `voz/blocos.json` com a versão fonética que a voz lê (`f00`, `f01`...).
2. **Voz.** De dentro de `voz/`, rode `python ../../kit-jonny/voz/gera.py blocos.json 7,11`.
3. **Montagem.** Rode `python kit-jonny/voz/monta.py <reel>`. Fala com `<<< REVISAR` trocou palavra: reescreva o bloco e gere de novo, porque insistir no seed não resolve.
4. **Boneco.** Rode `python kit-jonny/boneco/dados.py <reel> lista` e depois, dentro de `boneco/`:
   ```
   npx remotion render src/index.tsx JonnyLayer out.webm --codec=vp8 --pixel-format=yuva420p --image-format=png --concurrency=3
   ```
   Mova `out.webm` para `<reel>/jonny_layer.webm`.
5. **Som.** Rode `python kit-jonny/reel/mix.py <reel>`.
6. **Conferir.** Rode `python kit-jonny/reel/still.py <reel> 0.1 2.5 12 30`, que gera `still.png` com esses instantes.
7. **Render.** Rode `python kit-jonny/reel/reel.py <reel> <reel>/reel.mp4`. Use caminhos absolutos: o concat do ffmpeg lê a lista relativa à pasta dela.
8. **Conferência final.**
   - Faça um tile a cada 1,5 s: `ffmpeg -i reel.mp4 -vf "fps=2/3,scale=270:480" q_%02d.jpg`.
   - Olhe:
     - o gancho no 1º quadro;
     - o contador;
     - cada demo e cada carimbo no tempo da palavra;
     - o "me segue" com os números atuais do perfil;
     - o pedido.

## Adaptar as cenas a outro tema

No `reel/reel.py` mudam por reel:
- `BASE`: nome, logo, estrelas de hoje de cada item;
- `quadro_demo`: o print ou o terminal real de cada teste;
- `ROT`, `TIT` e `TOM`: o rótulo, o título da janela e o fundo de cada item;
- os carimbos.

No `exemplo-poderes/conf_reel.json` ficam:
- as falas onde entra cada item;
- o "me segue";
- o pedido;
- a palavra do robô.

Regras que já viraram padrão:
- O resultado de um teste só aparece quando o Jonny fala "rodei/testei", nunca antes.
- Imagem larga (diagrama) não vai inteira e minúscula: a câmera aproxima e passeia (`demo_diagrama`).
- Os números do card "me segue" são conferidos no dia (`instagram.com/<perfil>/embed/` mostra seguidores e posts sem login).
- Nada de música: só voz e efeitos.

## Ver também

`.claude/skills/clonagem-voz/`: como montar e medir a voz clonada (referência, audição, nota por medida).
