# Reconstrução da animação no Blender (PT-BR)

Esta é uma reconstrução 2D, quadro a quadro, do vídeo de referência `d76ad5e9a8b943a1a6ff66a8bb28b190.mp4`. Ela mantém a sequência narrativa, os cortes, as passagens de tempo, os enquadramentos e o ritmo do original. Os personagens, figurinos, cenários e elementos gráficos são **originais**, e todos os textos estão traduzidos para o português brasileiro.

## Entregáveis

| Arquivo | Conteúdo |
|---|---|
| `saida/video_reconstruido_ptbr.mp4` | Vídeo final: 1080×1920, 30 FPS, 1.209 quadros (40,3 s), H.264, com **efeitos sonoros** (AAC estéreo) |
| `saida/video_reconstruido_ptbr_sem_audio.mp4` | Mesma imagem, sem faixa de áudio (versão do briefing original) |
| `saida/efeitos_sonoros.wav` | Trilha de efeitos isolada (48 kHz estéreo, 40,3 s) |
| `projeto_reconstrucao.blend` | Projeto Blender com as 19 cenas (uma por plano) e a cena `MONTAGEM_FINAL` (Video Sequencer com os planos na ordem, clarões e fades) |
| `previas/previa_baixa_resolucao.mp4` | Prévia completa em baixa resolução (368×652) |
| `scripts/` | Scripts Python modulares que geram tudo |
| `docs/ANALISE_VIDEO.md` | Análise do vídeo: dados técnicos, personagens, objetos, ações, câmera e textos |
| `docs/LINHA_DO_TEMPO.md` | Linha do tempo com os quadros exatos de cada plano e transição |

## Divergências encontradas em relação ao briefing

1. **Dados técnicos.** O arquivo tem 720×1280 (não 512×910) e **contém uma faixa de áudio AAC**. O resultado usa 1080×1920. A pedido posterior, o vídeo principal recebeu efeitos sonoros originais; a versão sem áudio também é entregue.
2. **Montagem de 25 a 31 s.** São **12 planos**, não 11, cada um iniciado por um clarão branco:
   - O plano que o briefing chama de "votação" é, no vídeo, um **despejo**. Mostra uma porta tapada com tábuas em X, o aviso "EVICTED" ("DESPEJADOS") e a família sentada sobre um baú. Reconstruí o que está no vídeo, sem inventar uma cena de votação.
   - Há um plano que não está no briefing: um **operário caminhando numa viga de aço** de prédio em construção (27,53–27,97 s). Ele foi incluído.
3. **Cena 3.** A refeição à mesa mostra um casal jovem (o avô no passado e a esposa), e não dois personagens quaisquer.

### Ajustes pedidos depois da primeira versão

- **Pose sentada:** os canais do braço e da perna de trás não chegavam ao rig, então essa perna ficava esticada e o personagem parecia de pé na frente da cadeira. Isso foi corrigido em `personagem.py`, e os assentos (poltrona, cadeira, banquinhos e baú) foram ajustados à altura do quadril.
- **Objetos ocultos:** esconder um objeto agora esconde também o contorno e as peças filhas (`Keys._propagate_vis` em `core.py`).
- **Mina:** o mineiro golpeia uma frente de rocha com veio de minério, com dois golpes no alto e dois embaixo. A cada golpe surge uma rachadura e pedaços de minério caem e ficam no chão.
- **Guerra:** o objeto oval que caía foi trocado por uma granada de cabo que vem girando em arco, quica na lama e explode. O capacete do Artur agora tem cúpula, aba e jugular e sai da cabeça dele na explosão.
- **Mesa:** o Artur pega o pão, parte ao meio e entrega a metade para a Helena. Ela recebe e os dois terminam aliviados. Esse final foi pedido e não está no vídeo de referência, onde as mãos apenas se encontram.

## Como o projeto é organizado

```
scripts/
  core.py          cena, câmera ortográfica 9:16, materiais planos (emissão), formas 2D, textos, gravação de keyframes
  personagem.py    rig 2D articulado (tronco, cabeça, ombro/cotovelo, quadril/joelho/tornozelo), figurinos e expressões
  movimentos.py    ciclos de caminhada e corrida, sentar, ajoelhar, respiração, mistura de poses
  elenco.py        figurinos fixos por personagem e gerador de civis e soldados variados
  cenarios.py      câmera com rig de tela, vinheta, chuva, neve, fumaça, poeira, chamas, balões, placas, janelas
  roteiro.py       lista de planos com intervalos globais de quadros
  cenas/           sala.py, guerra.py, mesa.py, mina.py, protesto.py, montagem.py (12 planos), encerramento.py
  render.py        constrói e renderiza um plano: blender -b -P render.py -- <PLANO> [--pct] [--samples]
  render_tudo.sh   renderiza todos os planos em paralelo
  montar.py        junta os quadros na ordem e aplica clarões, fades e desfoque de entrada
  montar_blend.py  gera o .blend com todas as cenas e a montagem no Video Sequencer
```

Cada plano é uma cena do Blender com as coleções `1_Personagens`, `2_Cenarios`, `3_Objetos`, `4_Textos`, `5_Efeitos`, `6_Cameras`, `7_Iluminacao` e `8_Graficos`.

### Técnica

- **Renderização:** Cycles na CPU, com materiais de emissão chapada (estética 2D) e câmera ortográfica.
- **Personagens:** malhas 2D hierárquicas com pivôs nas juntas, contorno escuro e rosto com olhos, sobrancelhas e quatro bocas. As expressões são interpoladas (tristeza, preocupação, cansaço, surpresa, reflexão, alegria, alívio, dor) e há piscadas automáticas.
- **Animação:** procedural e gravada quadro a quadro em F-curves (caminhada com joelho e pé, corrida, trabalho com ferramentas, quedas, mãos dadas, partir e entregar o pão).
- **Efeitos:** chuva e neve em ciclo, recortadas nas janelas por máscara de posição. Brilhos radiais (lâmpadas, velas, fogo, sinalizador), fumaça, poeira, terra da explosão, lascas, faíscas e panfletos.

## Efeitos sonoros

Todos os sons são **sintetizados por código** em `scripts/sons.py` (ruído filtrado, osciladores e envelopes em numpy). Não há amostras de terceiros, vozes, diálogos, narração nem música. Cada efeito está no quadro exato da ação na imagem:

| Trecho | Efeitos |
|---|---|
| Sala (início e fim) | chuva abafada na janela, tique-taque do relógio, rangido da poltrona; subida de transição antes do clarão |
| Guerra | chuva forte, vento, artilharia ao longe, tiros (quadros 164/180/196/211), passos na lama, granada girando no ar (219) e caindo na lama (238), explosão principal (243) com destroços e zumbido no ouvido, queda na cratera, explosões distantes |
| Mesa | tom de sala, vento, vela, colher na tigela, pão sendo pego (359) e partido (369), banco rangendo |
| Mina | ronco grave do túnel, gotejamento, passos no cascalho, golpes da picareta na frente de minério (462/471/481/490) com pedaços caindo, canário |
| Protesto | multidão sem palavras, marcha, apitos policiais (637/648), tumulto crescente, golpes de cassetete, panfletos, queda do manifestante (687) |
| Montagem | "whoosh" em cada clarão e ambiência própria de cada plano: chuva, fornalha, vento, neve, pássaros, trovão, vento na viga, martelada nos trilhos, passos, vapor do trem, sino do cemitério, relógio |
| Encerramento | sino suave quando o ícone aparece |

Os fades pretos da imagem também abaixam o som.

## Como reproduzir

```bash
cd scripts
./render_tudo.sh 100 8 ../saida/render 2 2                    # todos os planos em 1080x1920
python3 montar.py ../saida/render ../saida/quadros            # transições
python3 sons.py ../saida/efeitos_sonoros.wav                  # efeitos sonoros sintetizados
ffmpeg -framerate 30 -i ../saida/quadros/%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -an ../saida/video_reconstruido_ptbr_sem_audio.mp4
ffmpeg -i ../saida/video_reconstruido_ptbr_sem_audio.mp4 -i ../saida/efeitos_sonoros.wav -c:v copy -c:a aac -b:a 192k -shortest ../saida/video_reconstruido_ptbr.mp4
blender -b --factory-startup -P montar_blend.py -- ../projeto_reconstrucao.blend
```

Também é possível abrir `projeto_reconstrucao.blend`, selecionar a cena `MONTAGEM_FINAL` e renderizar a animação direto pelo Video Sequencer. A saída já está configurada para H.264 + AAC, com a trilha `EFEITOS_SONOROS` no canal 6 do sequenciador.

## Textos traduzidos

| Original | PT-BR |
|---|---|
| GRANDPA, YOU'D NEVER UNDERSTAND THIS PAIN I FEEL | VÔ, VOCÊ NUNCA ENTENDERIA ESSA DOR QUE EU SINTO |
| OF COURSE, I DON'T UNDERSTAND. TELL ME WHAT'S WRONG. | É CLARO, EU NÃO ENTENDO. ME CONTA O QUE ACONTECEU. |
| IRON WORKS | SIDERÚRGICA |
| WORKERS' RIGHTS / WE ARE NOT SLAVES / BREAD / UNION / STRIKE / 8 HOURS / FAIR PAY / LOCKED OUT / JUSTICE | DIREITOS DOS TRABALHADORES / NÃO SOMOS ESCRAVOS / PÃO / SINDICATO / GREVE / 8 HORAS / SALÁRIO JUSTO / PORTÕES FECHADOS / JUSTIÇA |
| SOUP KITCHEN | SOPA COMUNITÁRIA |
| EVICTED | DESPEJADOS |
| NO WORK | SEM TRABALHO |

O encerramento usa um ícone original (uma ampulheta) e a frase "SIGA PARA MAIS HISTÓRIAS". Não aparece nenhum nome de perfil, marca-d'água ou identificador do criador original.
