# Análise do vídeo de referência

Arquivo: `d76ad5e9a8b943a1a6ff66a8bb28b190.mp4`

## 1. Dados técnicos medidos no arquivo

| Item | Valor informado no briefing | Valor medido (ffprobe) |
|---|---|---|
| Duração | 40,3 s | 40,300 s |
| Quadros | 1.209 | 1.209 |
| FPS | 30 | 30/1 |
| Resolução | 512 × 910 | **720 × 1280** (9:16) |
| Vídeo | H.264 | H.264 |
| Áudio | inexistente | **existe uma faixa AAC de 38,48 s** |

As duas divergências foram registradas. A reconstrução segue o briefing: 1080 × 1920, 30 FPS, 1.209 quadros. O briefing pedia vídeo sem áudio; depois foi pedido acrescentar efeitos sonoros, que são sintetizados por código (ver README). Também há uma versão sem áudio.

## 2. Método

1. Extraí os 1.209 quadros (`ffmpeg`, 180×320 para varredura e 720×1280 para leitura de detalhes).
2. Fiz folhas de contato com 1 quadro a cada 10 (121 miniaturas) e tiras de detalhe por cena.
3. Medi o brilho médio (YAVG) de **todos** os quadros. Isso revelou os cortes por clarão branco (picos acima de 80–220), os fades para preto (YAVG ≈ 16–18) e os fades de entrada.
4. Rodei detecção de cena (`select=gt(scene,0.25)`).
5. Medi o brilho da região dos balões para achar a entrada e a saída de cada texto.
6. Li cada texto em recortes de resolução total.

## 3. Estilo visual do original

- Personagens 2D minimalistas: cabeça redonda branca, rosto só com olhos/sobrancelha (vistos de perfil ou 3/4), membros finos articulados (ombro, cotovelo, quadril, joelho), mãos em bolinha.
- Contornos escuros finos e paleta dessaturada: marrons, sépia e vinho. Poucos pontos de cor: a roupa rosa da neta, as luzes quentes e o pôr do sol.
- Cenários em camadas planas com brilho radial (lâmpadas, velas, fogo), chuva ou neve em traços e vinheta escura nas bordas.
- A composição ocupa a faixa central da tela vertical, com o topo e a base escurecidos.
- Há marca-d'água e ícone de rede social do criador em todos os quadros. **Não foram reproduzidos.**

## 4. Personagens recorrentes

| Personagem | Original | Versão original criada |
|---|---|---|
| Avô (presente) | Cabelo/barba brancos, óculos, boina, camisa clara, cobertor xadrez vermelho | **Seu Artur**: cabelo e bigode brancos, óculos redondos, cardigã bege, calça marrom, manta xadrez mostarda sobre os joelhos |
| Neta | Rabo de cavalo castanho, blusa rosa, short escuro | **Lia**: rabo de cavalo castanho com elástico, blusa rosa-coral, calça jeans escura, tênis claros |
| Avô jovem (passado) | Boina, casaco marrom | **Artur jovem**: cabelo castanho, boina cinza-chumbo, casaco marrom-tabaco. Aparece na mesa, na mina, no protesto e na montagem |
| Esposa (passado) | Lenço na cabeça, roupa marrom | **Helena**: lenço vinho na cabeça, vestido marrom |
| Soldados | Capacete prato, farda oliva, mochila, fuzil | Capacete arredondado original, farda verde-musgo, cinto, mochila e fuzil estilizado; alturas e proporções variadas |
| Mineiro | Macacão cinza riscado, capacete com lanterna | Macacão azul-acinzentado com remendos e capacete com lâmpada |
| Manifestantes | Casacos marrons, bonés | Dezenas de variações de casaco, boné, chapéu, lenço, altura, cabeça e ritmo |
| Policiais | Uniforme escuro, capacete alto, cassetete | Farda azul-marinho, capacete alto original, cassetete |

## 5. Cenas, objetos e ações

### Cena 1: Sala (q. 0–136, 0,00–4,53 s)
- **Objetos:** poltrona verde-oliva, cadeira de madeira, luminária de mesa acesa, quadro e dois enfeites na parede, relógio de pêndulo, cortinas vermelhas, janela com chuva noturna, tapete vinho e piso de madeira.
- **Ação:** o avô está sentado na poltrona, à esquerda, e a neta está curvada na cadeira, à direita, com a cabeça baixa. Ela gesticula e ele vira a cabeça e mexe os braços.
- **Texto:** um balão sai da neta, do q. ≈18 ao ≈111: "GRANDPA, YOU'D NEVER UNDERSTAND THIS PAIN I FEEL".
- **Câmera:** fixa, com leve deriva lateral. Entre os q. ≈100 e 136 há uma aproximação (zoom-in) no avô. No q. 135–137 vem o clarão branco que leva à guerra.

### Cena 2: Campo de batalha (q. 137–318, 4,57–10,60 s)
- **Cenário:** lama escura, chuva, fumaça, árvores secas, arame farpado, sinalizador (luz branca) no céu, clarões laranja no horizonte, destroços e estojos de munição em primeiro plano.
- **Ação, parte 1 (q. 137–242):** pelotão de 4–6 soldados correndo para a direita com fuzis. O soldado principal (avô jovem) está no centro e a câmera acompanha lateralmente. Há clarões de disparo (picos de brilho nos q. 164, 196) e capacetes voando.
- **Ação, parte 2 (q. 243–318):** uma explosão perto do soldado principal (clarão no q. 243) o derruba numa cratera. A câmera se afasta e o mostra caído e ferido no primeiro plano, enquanto outros soldados correm ao fundo (q. 280–317).
- **Saída:** desfoque e fade para preto (q. 317–325).

### Cena 3: Refeição à mesa (q. 326–426, 10,87–14,20 s)
- **Entrada e saída:** fade de entrada (q. 326–330) e fade de saída (q. 422–426).
- **Cenário:** parede de reboco descascado com tijolos aparentes, janela com neve, prateleira, mesa de madeira com vela, pratos e caneca, dois banquinhos e piso de tábuas.
- **Ação:** o avô jovem (de boina, à esquerda) e a esposa (de lenço, à direita) sentam frente a frente. Ele estende o braço sobre a mesa e ela responde estendendo o dela. As mãos se encontram perto da vela. *(Na reconstrução, por pedido posterior, ele parte o pão ao meio e entrega a metade para ela.)*

### Cena 4: Mina (q. 432–528, 14,40–17,60 s)
- **Entrada e saída:** fade de entrada e fade de saída para preto (q. 529–537).
- **Cenário:** galeria com escoramento de madeira (moldura trapezoidal), trilhos, lampião pendurado, gaiola com canário, parede rochosa, pedras de carvão no chão e poeira.
- **Ação:** o mineiro, com lanterna no capacete, caminha para a direita, ergue a picareta acima da cabeça, golpeia a parede (lascas voam; na reconstrução, uma frente de rocha com veio de minério que se solta), se agacha e golpeia baixo, levanta e segue caminhando.

### Cena 5: Manifestação (q. 538–745, 17,93–24,83 s)
- **Entrada:** desfoque de movimento.
- **Cenário:** fachada de fábrica de tijolos com arcos, letreiro "IRON WORKS", portão de grade, poste de luz, céu noturno enfumaçado.
- **Ação:** uma multidão densa caminha para a direita. O avô jovem está no centro, segurando o cartaz "WORKERS' RIGHTS". Por volta do q. 650 policiais entram pela direita, os papéis voam, um manifestante cai ferido (a partir do q. ≈690) e os cartazes tombam.
- **Câmera:** acompanha lateralmente.

### Montagem de passagens temporais (q. 746–904, 24,87–30,13 s)
São 12 planos de cerca de 13 quadros cada. Cada um começa com um clarão branco que decai em cerca de 3 quadros (picos de YAVG nos q. 747, 760, 773, 787, 800, 813, 826, 840, 853, 866, 879, 893).

| # | Quadros | Tempo | Conteúdo observado |
|---|---|---|---|
| A | 746–759 | 24,87–25,30 | Homem carrega um saco enorme no ombro, sob chuva noturna, caminhando para a direita. Silhuetas e luzes de rua ao fundo |
| B | 760–772 | 25,33–25,73 | Foguista joga carvão com pá numa fornalha (porta em arco incandescente) e o carvão voa. Luz laranja |
| C | 773–786 | 25,77–26,20 | Quarto à noite: pessoa doente na cama, outra ajoelhada ao lado com uma tigela, a cabeça baixa. Vela, janela com neve |
| D | 787–799 | 26,23–26,63 | Fila de 5 pessoas na neve avançando para uma porta iluminada. Placa "SOUP KITCHEN" |
| E | 800–812 | 26,67–27,07 | Pôr do sol laranja, sol, árvore isolada, aves. Homem cava o solo com enxada/picareta |
| F | 813–825 | 27,10–27,50 | Porta tapada com tábuas em X e aviso "EVICTED". Homem sentado num baú, mulher o abraça, criança ao lado, lata de lixo, chuva. **No briefing está como "votação", mas é um despejo** |
| G | 826–839 | 27,53–27,97 | **Plano ausente do briefing:** operário caminha numa viga de aço de arranha-céu em construção, com balde na mão. Contraluz de fim de tarde e cidade embaixo |
| H | 840–852 | 28,00–28,40 | Trilhos à noite: homem golpeia um prego de trilho com marreta (faíscas), outro segura um lampião atrás |
| I | 853–865 | 28,43–28,83 | Muro de fábrica com placa "NO WORK". Homem passa cabisbaixo com o boné na mão, outros ao redor |
| J | 866–878 | 28,87–29,27 | Estação: abraço diante de um vagão iluminado, caixote/mala no chão |
| K | 879–892 | 29,30–29,73 | Cemitério à noite: homem ajoelhado diante de uma cruz de madeira com flores e vela. Árvore seca, igreja em silhueta, chuva |
| L | 893–904 | 29,77–30,13 | Homem sozinho à mesa, com vela, janela com neve (mesmo cômodo da Cena 3, vazio) |

### Cena 6: Retorno à sala (q. 905–1083, 30,17–36,10 s)
- **Entrada:** clarão branco no q. 905–906. A câmera começa próxima (q. ≈910–930) e recua até o plano geral (q. ≈960).
- **Texto:** um balão sai do avô, do q. 961 ao 1061: "OF COURSE, I DON'T UNDERSTAND. TELL ME WHAT'S WRONG."
- **Ação:** o avô se inclina, estende os braços e segura as mãos da neta. Ela ergue a cabeça e se aproxima.
- **Saída:** fade para preto (q. 1067–1083).

### Cena 7: Encerramento (q. 1084–1208, 36,13–40,30 s)
- **Original:** fundo preto com ícone de rede social que aparece por fade (q. ≈1090), alterna entre branco e gradiente colorido e fica com o @ do criador embaixo.
- **Reconstrução:** ícone original (um "play" num quadrado arredondado) com o texto "SIGA PARA MAIS HISTÓRIAS". Não há nome de perfil.

## 6. Textos em inglês e tradução PT-BR

| Local | Original | PT-BR |
|---|---|---|
| Sala 1, balão da neta | GRANDPA, YOU'D NEVER UNDERSTAND THIS PAIN I FEEL | VÔ, VOCÊ NUNCA ENTENDERIA ESSA DOR QUE EU SINTO |
| Sala 2, balão do avô | OF COURSE, I DON'T UNDERSTAND. TELL ME WHAT'S WRONG. | É CLARO, EU NÃO ENTENDO. ME CONTA O QUE ACONTECEU. |
| Protesto, fachada | IRON WORKS | SIDERÚRGICA |
| Protesto, cartaz | WORKERS' RIGHTS | DIREITOS DOS TRABALHADORES |
| Protesto, cartaz | WE ARE NOT SLAVES | NÃO SOMOS ESCRAVOS |
| Protesto, cartaz | BREAD | PÃO |
| Protesto, cartaz | UNION | SINDICATO |
| Protesto, cartaz | STRIKE | GREVE |
| Protesto, cartaz | 8 HOURS | 8 HORAS |
| Protesto, cartaz | FAIR PAY | SALÁRIO JUSTO |
| Protesto, cartaz | LOCKED OUT | PORTÕES FECHADOS |
| Protesto, cartaz (parcial, "…TICE") | JUSTICE (leitura provável) | JUSTIÇA |
| Montagem D | SOUP KITCHEN | SOPA COMUNITÁRIA |
| Montagem F | EVICTED | DESPEJADOS |
| Montagem I | NO WORK | SEM TRABALHO |

Não há texto na cena de "votação" porque essa cena não existe no vídeo (ver plano F).

## 7. Câmera

O original usa câmera ortográfica 2D com pans laterais suaves, push-in nas salas, recuo no começo da Sala 2 e trepidação leve na guerra. Não há rotação de câmera. Todos os cortes são secos, por clarão branco ou por fade para preto.
