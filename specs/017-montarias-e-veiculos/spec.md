# SPEC-017 — Montarias e veículos (cavalo, carroça)

**Projeto:** Infinity AI · **Versão:** 0.1 (proposta) · **Data:** 07/12/2026
**Estado:** PROPOSTA. Registrada a pedido do mantenedor em 2026-12-07 ("criar uma spec ou uma linha de desenvolvimento específica para isso"). As decisões D1 a D7 foram tomadas no mesmo dia (seção 7). Implementação só depois das provas da seção 4 e de uma CR ou ADR própria (ADR-0111).
**Depende de:**
- **O mapa único de Faerûn e o mundo aberto.** São as decisões 5, 6 e 7 de `docs/gamedata/atlas-mapa-bpbgt-analise.md`: horas pelo cânone, localidades sempre alcançáveis e lugares de quest abertos por quests. Essas decisões ainda serão formalizadas numa ADR nova.
- **O gateway de escrita da P3** (ADR-0136): toda mudança no jogo passa por ele, com confirmação do motor.

## 1. Objetivo

Hoje o grupo só anda a pé. Com o mundo aberto, as viagens ficam bem mais longas. Esta spec dá ao grupo **meios de locomoção**: primeiro o cavalo e a carroça, depois as travessias de barco e navio.

O meio de locomoção muda duas coisas:
1. **O tempo de viagem no mapa.** A cavalo ou de carroça, as horas de viagem entre localidades caem, segundo as regras oficiais.
2. **A velocidade dentro das áreas.** O grupo montado anda mais rápido também ao percorrer uma área.

**Referência de jogo:** a atualização 1.69 de Neverwinter Nights (2008) trouxe cavalos montáveis, que deixavam o deslocamento mais rápido. É só uma referência de ideia. Nada daquele jogo é copiado.

**Não objetivos:**
- Combate montado com regras próprias na primeira versão (ver D5).
- Montarias voadoras e meios mágicos, como teleporte.
- Copiar animações, scripts ou textos de outros jogos para o repositório.

## 2. Regras canônicas

As regras vêm dos livros do mantenedor. O primeiro passo da implementação é conferir cada página.

| Fonte | O que diz | Página |
|---|---|---|
| *Livro do Jogador* AD&D 2ª ed. (pt-BR), cap. 14, "Cruzando Grandes Distâncias" | O dia de marcha dura **10 horas**, já contando as paradas. Em terreno aberto, o personagem anda **3 × a sua taxa de movimentação em km**: um homem com carga normal, taxa 12, faz **36 km**. A marcha forçada faz 4× (48 km), com teste de Constituição e penalidades. Terreno, estradas, clima e fome alteram o ritmo, com o detalhe no *Livro do Mestre*. | impressa p. 158 (PDF 162) |
| *Livro do Jogador* AD&D 2ª ed. (pt-BR), cap. 5, perícia "Conduzir Carruagens" | Quem tem a perícia conduz o veículo **1/3 mais rápido** do que quem não tem. Nenhum veículo vai aonde não pode ir: "nem a melhor carruagem do mundo pode subir uma montanha". | PDF 84 |
| *Livro do Jogador* AD&D 2ª ed. (pt-BR), cap. 6, "Meios de Transporte" e "Animais" | Lista e preço de carroças, carruagens, barcos e animais. A taxa de movimentação dos veículos "é dada no Livro do Mestre". | PDF 94–96 |
| *Livro do Mestre* AD&D 2ª ed. (pt-BR), cap. 14 | São as mesmas regras do DMG revisado, em português e com as distâncias convertidas usando 1 milha ≈ 1,5 km. Por exemplo, um homem sem carga faz 36 km por dia e um cavalo pesado de batalha, 45 km. Contém as Tabelas 73 a 82: terreno, custos de viagem longa, modificadores, barcos, navios, clima e chance de se perder. O animal atrelado anda à metade da taxa. Carroças e carroções não passam por terreno de custo maior que 1, a não ser por estrada ou trilha. **É a fonte de citação desta spec**, pela mesma língua e conversão do *Livro do Jogador* pt-BR. | impressas pp. 164–171 (PDF = impressa + 6) |
| *Dungeon Master Guide* AD&D 2ª ed. revisada (TSR), cap. 14, "Time and Movement" | **Montado:** a montaria faz por dia **tantas milhas quanto a sua taxa de movimentação**, alterada pelo terreno. Pode forçar a 2× ou 3×, com teste de resistência contra morte e risco de mancar ou morrer. **Veículos:** o animal atrelado anda à **metade** da taxa e leva o triplo da carga. Um carroção com oito cavalos de tração faz só 12 milhas por dia em estrada plana. Carroças, carroções e bigas só andam em terreno plano ou aberto, ou por estrada. **Tabela 74:** custo em pontos de movimento por milha de cada terreno (floresta densa 4, montanha alta 8, pântano 8...). **Estradas:** em terreno plano ou ondulado, meio ponto por milha. **Tabelas 75 a 82:** obstáculos, barcos, navios, clima no mar, voo e chance de se perder. | PDF 263–276 (o texto do PDF não traz o número da página impressa) |
| *Dungeon Masters Guide* AD&D 1ª ed., "Outdoor Movement" | Milhas por dia em terreno normal, acidentado e muito acidentado: **a pé** 30/20/10, 20/10/5 ou 10/5/2, conforme a carga (leve, média, pesada). **Montado:** cavalo leve 60/25/5, médio 40/20/5, pesado 30/15/5, de tração 30/15/5. **Carroça** 25/15/–, **carroção** 25/10/–, só por estrada, trilha ou terreno aberto. A tabela de barcos fica na mesma página. | PDF 59 |

**Fonte principal:** o *Livro do Mestre* da 2ª edição em português (`add-2e-livro-do-mestre.pdf`), que o *Livro do Jogador* cita para veículos e terreno. O *Dungeon Master Guide* em inglês (`add-2e-dungeon-masters-guide-revised.pdf`) serve para conferir os valores originais em milhas. O DMG da 1ª edição fica só como comparação. Os dois livros da 2ª edição entraram na biblioteca em 2026-12-07.

**Cuidado com os PDFs:** o DMG em inglês é uma transcrição em texto. Nos dois, algumas frações se perdem na extração (a linha "Clear, farmland" da Tabela 74 sai sem o número, e no livro em português a linha "Campos limpos, terra de plantio" também), então cada valor deve ser conferido na página antes de ser usado.

## 3. Requisitos (rascunho)

- **REQ-MOUNT-001.** O meio de locomoção é um **estado do grupo na campanha**, guardado por ramo como o resto da memória (SPEC-003). Os valores possíveis são a pé, a cavalo e de carroça. Barco e navio vêm na fatia 5.
- **REQ-MOUNT-002.** O tempo de cada ligação do mapa é calculado **por meio de locomoção**, a partir:
  - da distância canônica em milhas ou km (decisão 5 do atlas);
  - do terreno da ligação (normal, acidentado ou muito acidentado);
  - do ritmo diário da seção 2.

  O tempo é arredondado para a unidade do mapa do motor, que pelo formato é de 4 horas.
- **REQ-MOUNT-003.** **O grupo inteiro precisa estar montado (D2).** Se alguém vai a pé, o grupo inteiro viaja como a pé.
- **REQ-MOUNT-004.** **A carroça é transporte do grupo (D4)** e só passa por estrada, trilha ou terreno de custo 1. Numa ligação sem caminho, o grupo deixa a carroça e segue a pé ou a cavalo.
- **REQ-MOUNT-005.** O mapa do jogo mostra as **horas do meio de locomoção atual**, junto com "Desconhecida" quando for o caso (decisão 6 do atlas).
- **REQ-MOUNT-006.** **Dentro das áreas,** o grupo montado anda mais rápido. A mudança de velocidade é aplicada e retirada pelo gateway, com confirmação do motor, e nunca fica presa num save.
- **REQ-MOUNT-007.** **Montarias e carroças passam a ser vendidas no jogo.** Com a implementação desta spec, cavalos, carroças e, na F5, passagens de barco e navio entram no comércio do mundo: estábulos, mercadores e portos. O grupo também pode ganhar um desses meios por quest. Nenhum meio de locomoção aparece sem uma causa registrada (compra ou quest).
  - **Preços:** seguem o *Livro do Jogador* 2ª ed., cap. 6 ("Meios de Transporte" e "Animais"), calibrados com a economia do jogo.
  - **Passagens por mar (F5, mantenedor, 2026-12-08):** nenhum livro lido traz preço de passagem, nem o *Aurora's Whole Realms Catalogue* nem o *Of Ships and the Sea*.
    - **A regra:** um dia de mar custa o mesmo que um dia em terra no mesmo padrão, contando estalagem e refeições do *Livro do Jogador* (Tabela 44, p. 90).
    - **As duas classes:**
      - **convés:** 1,5 pp por dia (estalagem e refeições simples);
      - **cabine:** 8 pp por dia (estalagem e refeições comuns).
    - **Os dias:** são as horas da rota no mapa divididas por 24. Cada dia começado conta inteiro.
    - **A regra e as rotas** estão em `knowledge/geography/1369-DR/passagens-por-mar.v1.json`.
  - **Vendedores:** a ADR-0132 vale para eles. Quem vende uma montaria nunca nega que vende.
  - **Lojas novas ou alteradas:** criar ou mudar uma loja é uma escrita no jogo. Passa pelo gateway da P3 e por uma ADR própria.
- **REQ-MOUNT-009.** **A montaria cansa como os personagens (D6)** e pode ser forçada pela marcha forçada do *Livro do Mestre*. Comida não entra enquanto o jogo não tiver regra de comida para pessoas.
- **REQ-MOUNT-010.** **Combate montado (D5, segunda versão):** o combate segue as regras do jogo, com o personagem lutando de cima do cavalo, sem desmontar.
- **REQ-MOUNT-008.** **Nada do jogo entra no repositório:** CRE, BAM, animações, preços lidos do jogo (REQ-CANON-004, CR-2026-030). No repositório ficam só as regras, os schemas e o código.

## 4. Viabilidade no motor (a provar no laboratório)

| Prova | Pergunta |
|---|---|
| **M0.1 Tempo no mapa** | O módulo consegue trocar em memória o tempo das ligações do mapa (o "distance scale" do WMP)? O jogo usa o valor novo na viagem e no texto do mapa? A troca sobrevive a salvar e carregar? |
| **M0.2 Velocidade nas áreas** | Um efeito de velocidade de movimento pode ser aplicado e retirado em todos do grupo, com confirmação? Como ele convive com botas de velocidade e magias de pressa? |
| **M0.3 Visual montado** | Existe alguma animação de personagem montado utilizável na build (o SoD tem cavalos em cenas)? Ou a primeira versão fica sem visual e mostra a montaria só como estado? |
| **M0.4 Carroça** | A carroça é só transporte (D4). Ela é um estado do grupo ou uma criatura que o segue nas áreas? |
| **M0.5 Cansaço** | Dá para ler e mudar o cansaço do motor? Uma montaria pode carregar o seu próprio cansaço, separado do dos personagens? |

## 5. Fatias propostas

1. **F0, provas M0.1 a M0.4.**
2. **F1, o tempo no mapa.** O estado "a cavalo" ou "de carroça" muda as horas de viagem. Ainda sem visual e sem compra: é um estado de laboratório.
3. **F2, a velocidade dentro das áreas.**
4. **F3, o comércio, o estábulo, a carroça e o cansaço da montaria:** quem vende e onde, quanto custa, o que acontece com o cavalo numa masmorra ou num interior.
5. **F4 (segunda versão), o visual montado e o combate de cima do cavalo** (D3, D5).
6. **F5, as travessias por mar,** com barcos e navios nos portos (D7, decisão 6 do atlas). As tabelas de barcos e navios estão no *Livro do Mestre*, Tabelas 76 a 79.
   - **O mapa já está pronto** (fatia do mar da ADR-0158, S3h). As rotas porto↔ilha estão no mapa gerado, e a ilha começa fechada, sem o bit 4.
   - **A compra abre a travessia** escrevendo o bit 4 pelo gateway, nunca com `LeaveAreaLUA` para uma área que não é nossa (ADR-0146). Nas Moonshae, abre as três áreas mostradas.
   - **O preço** segue a regra de passagens acima.
   - **A passagem vale para uma viagem só,** de ida ou de volta (mantenedor, 2026-12-08). A travessia abre na compra e fecha de novo na chegada. A volta é outra passagem.
   - **Quem vende** é um NPC do próprio porto. Quando o porto não tiver um, um NPC nosso entra no porto para vender: um barqueiro, um marinheiro ou um comerciante (mantenedor, 2026-12-08; ADR-0132).

## 6. Relação com outras specs

- **SPEC-015 (atlas):** as ligações e as distâncias canônicas vêm do atlas. Esta spec só muda o ritmo.
- **SPEC-011 e SPEC-013 (quests):** uma quest pode dar uma montaria ou exigir uma viagem a cavalo.
- **SPEC-003 (memória):** guarda o meio de locomoção e as causas de cada mudança.

## 7. Decisões do mantenedor (2026-12-07)

- **D1, a tabela base: o *Livro do Mestre* da 2ª ed.,** citado em português e conferido no DMG em inglês.
  - A montaria anda por dia tantas milhas quanto a sua taxa.
  - Os veículos andam à metade da taxa do animal.
  - O terreno custa os pontos da Tabela 74, e a estrada, meio ponto por milha.
  - O resultado é calibrado com os tempos que o jogo já usa (decisão 5 do atlas).
- **D2, o grupo inteiro precisa estar montado.** Se alguém do grupo não tem montaria, o grupo viaja como a pé (REQ-MOUNT-003).
- **D3, o visual montado fica para a segunda versão.** A primeira tem só o estado, o tempo no mapa e a velocidade.
- **D4, a carroça é transporte:** leva o grupo, não serve de carga ou inventário extra. A regra de terreno continua valendo: fora de estrada ou trilha, a carroça não passa por terreno de custo maior que 1.
- **D5, o combate é o normal do jogo, mas feito de cima do cavalo,** como em Neverwinter Nights. O grupo não desmonta para lutar.
  - Como o personagem montado na tela vem na segunda versão (D3), o combate montado também entra nela.
  - Na primeira versão, o grupo luta como hoje.
  - Os efeitos de regra do combate montado vêm do *Livro do Mestre*, cap. 9 (Combate), na parte sobre montarias (PDF ~111–112). As páginas ainda precisam ser conferidas.
- **D6, ração e cansaço: a montaria segue a mesma regra que o jogo aplica às pessoas.**
  - **Cansaço:** o motor do BG já cansa os personagens depois de muitas horas sem descanso. A montaria usa a mesma regra. A marcha forçada (2× e 3× a taxa, com teste de resistência contra morte) segue as tabelas do *Livro do Mestre*.
  - **Comida:** o BG não tem regra de comida para pessoas, então a montaria também não tem, enquanto o jogo não tiver.
- **D7, os barcos ficam nesta spec,** na fatia F5.
