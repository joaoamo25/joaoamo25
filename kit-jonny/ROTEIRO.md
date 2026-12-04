# Roteiro do Jonny

Regras medidas em reels reais (transcrição palavra por palavra) e aprovadas de ouvido pelo João.

## REGRA FIXA: "IA" se fala Í-Á

Toda fala com "IA" ou "IAs" vai pra voz como **"Í-Á"** e **"Í-Ás"** (acento agudo no A). Escrito "IA", o clone fala "ia" ou "ir" e fica ruim. Pedido do João em 04/12/2026, vale pra todo vídeo do Jonny.

- O `voz/gera.py` já troca sozinho antes de gerar (`ia_acento`), então mesmo um roteiro escrito "IA" sai certo.
- Na legenda e na tela continua "IA"; a troca é só no texto que vai pro clone.
- Na conferência, ouça a palavra: se sair "ia" sem o Á aberto, regrave a tomada.

## Ritmo

O clone perde a entonação em frase comprida e soa lido. Em bloco curto ele soa falado.

1. **Bloco de 4 a 10 palavras.** Uma ideia por bloco. Com mais de 10, quebre em dois.
2. **Gancho em 2 blocos:** o fato que surpreende ("Essas skills explodiram no Claude essa semana!") e o número ("Só nas últimas 24 horas, ganharam mais de 2.400 estrelas no GitHub!"). Os cartões aparecem já no primeiro quadro.
3. **Item com conector de conversa:** "A primeira é...", "Depois vem...", "Sabe quando...?", "E tem a...". Não use "número um, número dois".
4. **Prova em bloco próprio, com número:** "Rodei num aplicativo de verdade, e ela achou dois riscos."
5. **"Me segue" antes do último item** (fixo): "Ah, e me segue pra não perder nenhuma dica de IA!"
6. **Aparte pessoal perto do fim:** "Aliás, usei ela pra planejar a próxima melhoria do meu site."
7. **Fecho fixo:** "Comenta PALAVRA, que eu te mando as 4 e como instalar."
8. **Pausas na montagem, não no texto** (`pausa` no `conf.json`): 0,20 a 0,25 s dentro do item, 0,40 s ao trocar de item, zero no fim.
9. **Velocidade:** `"ritmo": 1.1` no `conf.json`. O clone fala a 3,3 a 3,6 palavras/s e o reel REPO, o mais fluido, tem 4,2.

## Grafias pra voz (`blocos.json`)

Nome em inglês escrito do jeito normal o clone lê como português ("GitHub" sai "GitRAB"). **Todo nome estrangeiro vai com grafia fonética**, e número vai por extenso.

| na tela | escreva pra voz | medida |
|---|---|---|
| GitHub | **GuitHub** (ou "Guit Hãb") | nota de inglês 0,63 contra 0,12 de "GitHub" puro (`mede_ingles.py`, 30/11) |
| Data (ex.: Data Brokers) | **Dêira** | nota de inglês 0,57 contra 0,07 de "Dêita" (30/11) |
| Sprite Stacking / Deslop Please | Spráit Stéquin / Díslop Plíz | 0,84 e 0,57 de inglês na palavra mais forte (30/11) |
| PODERES (palavra do robô) | **podêres**, em minúscula | em caixa alta saiu "PÔDÉRES", com vogais abertas (`vogal.py`) |
| skill / skills | squiu / Isquíus | "skills" sai "squires" |
| Claude | Clód | |
| Google | Gúgou | |
| IA | Í-Á | "pra IA" sai "pra ir" |
| Apple | Épou | |
| App Store Compliance | Ép Stór Complaiâns | |
| Stitch Skills | Stítch Isquíus | |
| Diagram Design | Dáiagram Dizáin | |
| Superpowers | Súper Páuers | |
| Anthropic | Ântropic | |
| Cloudflare | Cláudflér | |
| Vercel | Vérsel | |
| Agent Browser | Êidjent Bráuzer | |
| Microsoft | Máicrossoft | |
| last30days | Last thirty days | |
| ffmpeg | éfi éfi émpég | |
| números | por extenso ("duas mil e quatrocentas") | |

**Grafia ruim que já foi medida:** "Guít Hâb" sai "guirrabo". Não use.

## Como escolher uma grafia nova (por medida, não de ouvido)

O transcritor "corrige" pelo contexto: até a pronúncia errada sai escrita certa na frase. Por isso:

1. Gere a frase curta com 3 ou 4 grafias, 2 seeds cada.
2. `python voz/mede_ingles.py takes/*.wav`: recorta só o nome e dá a probabilidade de inglês. Fica a grafia com nota alta **e** que ainda é transcrita como o nome certo na frase (`monta.py`).
3. Para vogal aberta e fechada em português, use `python voz/vogal.py takes/*.wav`. Ele dá o F1 de cada terço da palavra: aberto é alto (~550 Hz ou mais), fechado é baixo (~400 Hz).
4. A decisão final é do João, de ouvido. O número só filtra o que está errado.

## Modelo em branco (lista de 4)

```
GANCHO 1 (fato):     Essas [coisas] explodiram no [lugar] essa semana!
GANCHO 2 (número):   Só nas últimas 24 horas, [o número].
TEASER:              E a última... você vai ficar de cara.
ITEM 1:              A primeira é do [dono]: [Nome].
                     [o que faz, até 10 palavras]
                     [prova: testei no meu e ...]
ITEM 2:              Depois vem [Nome]. / Sabe quando [dor]? / [como resolve] / [prova]
ITEM 3:              E tem [Nome]. / [o que faz] / [prova]
ME SEGUE:            Ah, e me segue pra não perder nenhuma dica de IA!
ITEM 4 (o melhor):   Agora, a última: [Nome]. / [número forte] / [o que faz] / Aliás, [uso pessoal].
FECHO:               Comenta [PALAVRA], que eu te mando as 4 e como instalar.
```

O exemplo inteiro está em `exemplo-poderes/voz/`: `legenda.json` (tela) e `blocos.json` (voz).
