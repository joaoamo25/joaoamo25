# Como fazer o seu boneco (o caminho do Jonny)

O Jonny nasceu em 07/10/2026, em 5 passos. O estilo pedido foi "bobo e chapado": cabeça grande, pele lisa, olhos meio sonolentos, sobrancelhas como dois traços grossos e quase nenhuma sombra. Tem que parecer o dono: no caso, bigode, cavanhaque, cabelo bagunçado e jaqueta azul-marinho.

1. **Base.** Uma IA de imagem gera o boneco a partir de uma foto real do rosto. O Jonny saiu do `gpt_image_2_5`, no Higgsfield (pago por crédito), mas qualquer gerador que aceite foto de referência serve. Resultado: `base-escolhida-teste.png`.
2. **Kit de peças.** Na mesma IA, a partir da base aprovada, peça o boneco desmontado sobre fundo liso:
   - cabeça com pescoço;
   - tronco sem braços;
   - 2 braços e 2 antebraços com mão;
   - 3 bocas (fala, sorriso, "o");
   - sobrancelhas e olhos fechados.

   Resultado: `kit-original.png`.
3. **Recorte e juntas.** Rode `python3 ferramentas/montar_kit.py kit.png pecas/`. Ele separa as peças pela cor e pela forma, limpa as bordas e acha pescoço, olhos, bigode, gola e ombros. Grava `pecas/rig.json` e uma folha de conferência. Copie as peças para `boneco/public/joao/` e o `rig.json` para `boneco/src/joao-rig.json`.
4. **Rig.** O `boneco/src/JoaoRig.tsx` monta o corpo no Remotion. Cada junta (quadril, pescoço, ombros, cotovelos) é uma mola amortecida com inércia, então o antebraço chicoteia atrás do ombro e a cabeça atrasa em relação ao tronco. Os olhos e as sobrancelhas são desenhados por código, com expressões prontas.
5. **Voz e movimento.** A voz clonada vem do passo a passo do `README.md` do kit. O `boneco/dados.py` lê a narração:
   - a boca abre conforme o volume de cada quadro;
   - os gestos entram nos tempos de cada frase.

`ferramentas/apagar_olhos.py` tira os olhos da imagem da cabeça (pra desenhá-los por código) e `ferramentas/limpar_borda.py` limpa a franja do recorte. `../som/sintetizar.py` gera efeitos sonoros por síntese, sem licença de terceiros.
