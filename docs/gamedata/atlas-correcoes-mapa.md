# As correções do mapa de Faerûn (ADR-0158, fatias 3a e 3b, mar e mão única)

**Arquivo curado:** `knowledge/geography/1369-DR/correcoes-mapa.v1.json`.

**Base:** o `worldmap.wmp` do BP-BGT na build única, com 298 áreas e 2577 ligações. O hash do arquivo fica registrado nas correções. O gerador recusa outro arquivo.

**Saída:** um `worldmap.wmp` gerado no laboratório, que só existe em `~/.infinity-ai/` e no `override` da VM. Nenhum dado do jogo entra no repositório.

## As correções

| Área | O que muda | Motivo | Decisão |
|---|---|---|---|
| PF0062 | Sai do mapa | É um Neverwinter duplicado do PoF, posto no Vale do Vento Gélido; o verdadeiro é o NW1000. Não tem ligações. | Análise do mapa (`atlas-mapa-bpbgt-analise.md`) e fatia 1 |
| PF0025, Docas de Targos do PoF | Sai de 401,796 (perto de Luskan) e vai para 265,225, o ponto das Docas de Targos do IWD2 (IW1000) | Targos fica no Vale do Vento Gélido | Análise do mapa e fatia 1; o ponto, mantenedor na S3f |
| PF0047, Easthaven do PoF | Sai de 55,630 (a oeste de Luskan) e vai para 1147,303, o ponto do Easthaven do IWD (ID1000) | Easthaven fica no Vale do Vento Gélido, a leste | Mantenedor, 2026-12-08 (S3f) |
| IW1000, Docas de Targos do IWD2 | Fica no arquivo, embaixo do PF0025, sempre escondida e sem legenda | É o mesmo lugar do PF0025, e só o PoF tem ligações | Mantenedor, 2026-12-08 (S3f) |
| ID1000, Easthaven do IWD | Fica no arquivo, embaixo do PF0047, sempre escondida e sem legenda | É o mesmo lugar do PF0047, e só o PoF tem ligações | Mantenedor, 2026-12-08 (S3f) |
| IW6000, IW6001, IW6100 e IW6300, do IWD2 | Ficam no arquivo, embaixo de ID2000 (Passo de Kuldahar), ID2100 (Kuldahar), ID4000 e ID5000, do IWD, sempre escondidas e sem legenda | São os mesmos lugares do IWD; fica o IWD. Na 3a, IW6000 e IW6001 tinham só sido deslocadas | Mantenedor, 2026-12-08 (fatia 3b) |
| AR4000, Floresta de Tethir do ToB | Fica no arquivo, embaixo do PF0077 (Floresta de Tethir do PoF), sempre escondida e sem legenda | É o mesmo lugar. O ToB começa nela por script, e o ARE dela não tem nenhuma entrada, então uma estrada até ela não teria onde chegar | Alternativa anotada no bloco aprovado, confirmada pelo mantenedor em 2026-12-08 |

As coordenadas novas foram conferidas contra os ícones do `BPBGTMAP.bam`: nenhum ícone fica sobre outro.

## As regras

- **Lugares de quest fechados:** todo lugar de quest da classificação começa sem o bit 4 (alcançável). O mapa da build deixava 20 deles abertos. Quem abre cada um é a sua quest (ADR-0158, itens 7 e 8).
- **A ordem das áreas:** de baixo para cima no mapa, pela coordenada y, da maior para a menor. O motor desenha as áreas na ordem do índice, primeiro o ícone e depois a legenda. Assim, a legenda de cada área é desenhada depois dos ícones que ficam abaixo dela (S3e).
- **Um lugar, um ícone (`same_place`):** quando duas áreas são o mesmo lugar, fica no mapa a que tem as ligações. A outra continua no arquivo, para o mapa funcionar quando o grupo estiver dentro dela. Ela fica no mesmo ponto, sem os bits de estado e sem legenda. O módulo não escreve nada nela, e a migração dos saves a deixa escondida. Na prova S3f, a primeira versão deixava os dois ícones lado a lado, e o mantenedor viu duas Docas de Targos e dois Easthaven.
- **As legendas de base:** cada localidade com nome leva no próprio arquivo a legenda pt-BR do `dialog.tlk` do laboratório. Sem o módulo, o mapa já mostra os nomes.

## A migração dos saves

Desde a 3b, um save conta como "no mapa novo" só se as áreas e as ligações forem iguais (`links_fingerprint`). Assim, um save no mapa da 3a recebe as estradas novas.

Um save com o mapa da build é migrado para uma cópia (ADR-0159). Passam para o mapa novo só os bits que a campanha mudou em relação ao mapa da build. Assim, um lugar de quest que a build deixava aberto não reabre, e um lugar que a campanha abriu continua aberto. As áreas escondidas sob outro ícone ficam com os bits do mapa gerado, mesmo que o save as tenha mostrado.

## As estradas (fatia 3b)

A 3a deixava as localidades de terra em 26 grupos sem caminho entre si. A 3b liga quase todas num grupo só, com 205 áreas. Ficam de fora as do mar, a BG1500 e a Targos do IWD2 (abaixo).

**A calibração** (aprovada pelo mantenedor em 2026-12-08):
- **A âncora:** a ligação do PoF entre Águas Profundas (PF0064) e Baldur's Gate (PF0020) tem 140 h. O *The Savage Frontier* (p. 7) dá 32 dias de carroça pela Estrada Alta. Daí, **4,375 h por dia de carroça**.
- **As milhas:** 12 milhas por dia de carroça numa estrada plana (*Dungeon Master Guide* revisado da 2ª edição). Daí, **0,365 h por milha**.
- **O EET** fazia Beregost aos Portões de Athkatla em 48 h, mais depressa que a Estrada Alta do PoF. A CR-2026-049 levou esse trecho a 72 h, na escala do cânone.
- **As horas** vão para o múltiplo de 4 mais próximo, porque o arquivo guarda horas/4.

**As estradas novas**, nos dois sentidos:

| Estrada | Horas | Base |
|---|---|---|
| NW1100, NW1200, NW1300, NW1400 → Neverwinter (NW1000); NW2E31 → Luskan (NW2E00) | 0 | Distritos da mesma cidade, como os de Athkatla |
| Águas Profundas (PF0064) ↔ Neverwinter (NW1000) | 76 | *The Savage Frontier*, p. 7: 17 dias de carroça |
| Port Llast (NW2000) ↔ Luskan (NW2E00) | 16 | *The Savage Frontier*, p. 7: 4 dias de carroça |
| Luskan (NW2E00) ↔ Docas de Targos (PF0025) | 108 | Estimativa: a rota de caravanas pela Espinha do Mundo, cerca de 300 milhas; os livros lidos não dão a distância |
| Paliçada de Targos (IW1200) ↔ Docas de Targos | 0 | Partes de Targos; a Paliçada é o centro de viagem do IWD2 |
| Docas de Targos → Easthaven (PF0047) | 8 | A volta da ligação do PoF Easthaven → Docas, que é de mão única |
| Docas de Targos ↔ Lonelywood (ID9100) | 8 | Estimativa: umas 20 milhas pela margem do Maer Dualdon |
| Easthaven (PF0047) ↔ Passo de Kuldahar (ID2000) | 12 | Manual do IWD:EE, p. 10: Kuldahar a umas 60 milhas de Easthaven (22 h), menos as 8 h do jogo entre o Passo e Kuldahar |
| Ponte do Shaengarne (IW2102) ↔ Passo Ocidental (IW4000) ↔ Templo de Gelo (IW4100) | 8 e 8 | Estimativa (IWD2) |
| BG5500 ↔ Nashkel (BG4800); OH1000 ↔ Nashkel | 16; 4 | A soma do jogo pelo lugar de quest BG5400, que fica fechado |
| Passagem do Homem Morto (BD7300) ↔ Ponte Boareskyr (BD2000); Bosque Casca-sangrenta (BD7400) ↔ BD7300 | 40; 20 | A soma do jogo pelo lugar de quest BD3000, que fica fechado |

**Targos fica pelas Docas** (decisão do mantenedor na S3g, 2026-12-08). A Targos do IWD2 (IW1100) não tem saída para o mapa-múndi: no IWD2, sai-se dela por script. Por isso as estradas do Norte saem das Docas de Targos do PoF (PF0025), e a Targos do IWD2 ficou sem ligação pelo mapa, para o mapa não levar o grupo a um lugar sem saída.

**A Targos do IWD2 fica escondida sob a Paliçada** (decisão do mantenedor, 2026-12-09). No jogo:
- a viagem chega à Paliçada (IW1200), e o mapa abre ali, com as Docas a 0 h;
- o portão da Paliçada (`AR1200_Door1_Gate`) vem fechado e trancado, sem chave, no próprio ARE, e só a história do IWD2 o abre;
- os NPCs de Targos falam no log do outro lado do portão.

A IW1100 entrou no `same_place`, sob a IW1200, como a IW1000 sob as Docas. Ela continua no arquivo para quando o portão abrir.

**As ligações de mão única:** o mapa da build tem 105 ligações de mão única entre localidades, quase todas do PoF. Uma delas, Easthaven → Docas, deixava Targos a 1044 h de Easthaven, e a volta entrou na 3b. As outras foram revistas depois (seção "As ligações de mão única", abaixo). O gerador aceita acrescentar só o sentido que falta (`two_way: false`).

**A direção e a chegada:** a direção da ligação sai da posição das duas áreas, pelo eixo que mais muda. A entrada no destino é a que as outras ligações até ele mais usam. Se nenhuma ligação chega, vale a primeira entrada do ARE dele.

**As ligações das escondidas:** as ligações das áreas escondidas por `same_place` passam para a área que fica, com as horas do jogo. Por exemplo, as do Kuldahar do IWD2 até os Campos do Massacre (IW6200, IW6201) passam para o Kuldahar do IWD.

**As horas do PoF no Norte** (CR-2026-047): o PoF punha Easthaven a 100 h de Águas Profundas. Pelas estradas, são 220 h. As quatro ligações longas de PF0025 e PF0047 passam a ser a soma do caminho por terra. A ligação PF0025 ↔ PF0059 fica com 400 h, porque o cânone não dá base para mudar.

**Fontes:** `the-savage-frontier-1988`, `add-2e-dmg-revised`, `iwdee-survival-guide-to-the-north` e, para as estimativas, `maintainer-curation`. Cada ligação traz a sua no arquivo de correções.

## O mar (fatia do mar, S3h)

Decisões do mantenedor de 2026-12-08, provadas no jogo (`docs/evidence/S3h-2026-12-08-mar.md`):

- **Uma ilha é travessia por mar.** Ela fica visível e com nome, mas começa sem o bit 4 (`close_sea_crossings`). O módulo nunca escreve esse bit. Abre por compra (SPEC-017 F5) ou por quest, e só então a viagem do próprio jogo leva até ela.
- **As horas de mar:** caravela a 4 milhas por hora (*Dungeon Master Guide* revisado, Tabela 77), navegando dia e noite: 96 milhas por dia. Estão no bloco `calibration.sea`.
- **Um porto só por grupo de ilhas,** para que uma ilha aberta não vire atalho entre dois portos.

| Rota | Horas | Fonte |
|---|---|---|
| Águas Profundas (PF0064) ↔ Ilhas Moonshae (PF0041) | 120 | Estimativa: 466 milhas de Caer Callidyrr a Águas Profundas no pôster da caixa de 1993 (PDF p. 327 e 331; 1 polegada = 90 milhas), 5 dias de caravela. Conferências: *The Savage Frontier* p. 35-36 (5 dias de caravela até Ruathym) e o mapa do jogo (102 h) |
| Vila (PF0033) → Ilha dos Piratas (PF0014) | 12 | A volta da ligação do PoF, que é de mão única, com as horas do próprio jogo; chega pela ExitPF0013 |

- **As Moonshae:** as quatro áreas viraram travessia por mar. A PF4001, no mesmo ponto da PF0041, fica escondida sob ela. As ligações de 8 h entre as ilhas continuam.
- **Brynnlaw, a Ilha de Balduran e a Ilha de Gelo** ficam sem rota, como o próprio jogo faz: Saemon, a quest do TotSC e o mago, que leva o grupo por magia. Uma rota aberta pela visita deixaria sair de Brynnlaw antes de Spellhold.

## As ligações de mão única (revisão de 2026-12-08)

Aprovada pelo mantenedor em 2026-12-08. A prova no jogo está em `docs/evidence/S3i-2026-12-08-mao-unica.md`.

**O ponto de partida:** o mapa gerado depois da fatia do mar tinha 102 ligações de mão única entre áreas mostradas onde se anda.
- Em 14, não havia volta nenhuma. Em 36, a volta passava de 1,5 vez a ida.
- Sete grupos de áreas ficavam sem entrada ou sem saída. Exemplos: o grupo do IWD2 da Ponte do Shaengarne, as segundas versões das Montanhas do Pôr do Sol, a Aldeia Abandonada e o Vale do Vento Gélido.

**Bloco 1: 15 áreas viram lugar de quest.** São áreas onde o grupo só chega pela história:
- **As segundas versões que o PoF troca por script** (`HideAreaOnMap` e `RevealAreaOnMap`): Silwaned (PF0A80), Aldeia Abandonada (PF1319), Montanhas do Pôr do Sol (PF8100, PF8200, PF8300), Mosteiro dos Devotos (PF8500) e Torre de Gradaka (PF0055).
- **As áreas aonde um diálogo ou script leva o grupo,** sem estrada que chegue: PF0067, PF0082, PF0083, PF0018, PF0009, PF0319 e PF0680.
- **O Palácio Ducal do SoD (BD0010).**

As primeiras versões continuam localidades: Silwaned (PF0080), Montanhas (PF0081) e Torre (PF0017). O Mosteiro (PF0681) também ficou localidade, até a S3m o passar a lugar de quest (abaixo). A evidência de cada área está na nota dela, em `classificacao-areas.v1.json`.

**Bloco 2: 31 voltas de estradas do jogo (`reverse`).** Eram 32. A da Pass saiu na prova (abaixo), e a AR0020 → PF0681 saiu na S3m, porque um lugar de quest não recebe estrada. Ficam 30.
- A volta é a mesma estrada: tem as horas e os encontros da ida, copiados do registro do jogo.
- A chegada é pela entrada que as ligações do jogo até a área já usam.
- Entram as estradas cuja volta não existia ou passava de 1,5 vez a ida.
- A Ponte do Shaengarne (IW2102) ganha a chegada pela Paliçada de Targos, pela entrada `FRWMap`. Sem ela, o grupo de sete áreas do IWD2 não tinha entrada.

**Bloco 3: o que fica como está.**
- **47 ligações** com volta de no máximo 1,5 vez a ida, a maioria igual ou mais curta. O jogo já escolhe o caminho mais curto.
- **AR1600, BG1008 e BG2000** continuam como no jogo. A IW1100 e a BG1500 ficaram escondidas na S3m (2026-12-09).

**Os ajustes da prova S3i** (aprovados pelo mantenedor em 2026-12-08). Na prova, todo o leste de Águas Profundas passava de 300 h: o Castelo Lança-de-dragão dava 328 h.
- **A causa:** o Baldur's Gate do PoF (PF0020) não tinha estrada até o do EET. De Águas Profundas ao SoD, o motor dava a volta por Athkatla.
- **Uma volta saiu,** Pass (PF0066) → Águas Profundas, que fica de mão única como no jogo. Testada sozinha, cada volta só muda as horas entre os grandes centros nesse caso. Ela abria Águas Profundas → Athkatla em 108 h, contra 184 h antes, pela Priests City do PoF, que fica a 24 h de Athkatla.
- **Duas estradas novas:**

| Estrada | Horas | Fonte |
|---|---|---|
| Baldur's Gate do PoF (PF0020) ↔ Baldur's Gate: Leste (BG0800) | 0 | A mesma cidade (`part_of`). O próprio PoF liga o Distrito Comercial dele (PF0068) aos distritos de Athkatla em 0 h |
| Águas Profundas (PF0064) ↔ Castelo Lança-de-dragão (BD4000) | 128 | Estrada do Comércio: 150 milhas até Daggerford (*The North*, livreto *Cities & Civilization*, p. 9) e umas 200 milhas até o castelo (*Volo's Guide to the Sword Coast*, p. 73). 350 milhas × 0,365 h dá 127,75 h, arredondado para 128 h |

**Como fica a partir de Águas Profundas:**

| Destino | Simulação | No jogo (S3i) |
|---|---|---|
| Castelo Lança-de-dragão | 128 (antes 328) | 128 |
| Ponte Boareskyr | 172 | — |
| Baldur's Gate do EET | 140 (antes 248) | 140 |
| Silwaned (PF0080) | 60 | 60 |
| Beregost | 164 | — |
| Athkatla | 164 | 300 |
| Neverwinter | 76, sem mudança | — |

- **Athkatla dá 300 h no jogo, e não 164.** O PoF tem duas ligações da Priests City (PF0029) a Athkatla, uma de 24 h e outra de 160 h. O motor usou a de 160 h: Village (PF0065) 100 h, mais 40 h até a Priests City, mais 160 h, dá exatamente 300. A simulação escolhe a ligação mais curta e não reproduz em todos os casos como o motor escolhe entre ligações repetidas. Para as horas, vale o que o jogo mostra.

**Resultado:** as 189 localidades de terra se alcançam umas às outras nos dois sentidos. Fora delas, só ficam isoladas a BG1500 e a IW1100, as duas já conhecidas. Depois, a IW1100 ficou escondida sob a Paliçada (2026-12-09), e a BG1500, que é o norte da Ilha de Balduran e se alcança a pé pela BG2000, ficou escondida sob a ilha (2026-12-09).

## As horas do PoF (CR-2026-048)

**A regra da maior hora** (aprovada pelo mantenedor em 2026-12-08): quando um par do PoF tem duas horas diferentes, seja por registro repetido ou por ida e volta, e uma é 1,5 vez a outra ou mais, as duas direções ficam com a maior. Assim o PoF nunca vira atalho.

- **O que muda:** 10 pares, em `retime`. A tabela está na CR-2026-048.
- **As ligações repetidas do PoF:** somem. O motor deixa de escolher entre dois registros, como fez nas 300 h de Athkatla da S3i.
- **O atalho do Desfiladeiro:** o Desfiladeiro (PF0066) → Águas Profundas passa de 24 h a 100 h.
- **Por que não pelas milhas:** o mapa não é em escala, e os lugares do PoF são criações do mod.
- **Kuldahar fica como está:** as horas são do próprio IWD1.

## A escala do EET até Amn (CR-2026-049)

**Aprovada pelo mantenedor em 2026-12-08 e conferida no jogo na S3l.** Na escala do cânone, Baldur's Gate fica a umas 90 a 110 h de Athkatla:
- a caixa de 1993 põe Amn a 200 milhas de Beregost;
- o pôster da mesma caixa dá 89 h de Baldur's Gate a Athkatla.

| O que | Antes | Depois |
|---|---|---|
| Nashkel ↔ Athkatla | 32 h | 56 h |
| Baldur's Gate do PoF ↔ Athkatla | 152 h na ida, 140 h na volta | 96 h |
| As somas da CR-2026-047 que passam por Athkatla | 512 e 504 h | 456 e 448 h |

**Os efeitos:**
- Beregost → Athkatla: 72 h;
- Baldur's Gate → Athkatla: 96 h;
- Águas Profundas → Athkatla: 236 h.

**Ficam como estão:** as horas de dentro do BG1/EET, que são a compressão do próprio jogo, e as do SoD, que batem com o pôster.

## A versão certa no ícone (S3m)

**Aprovada pelo mantenedor em 2026-12-09 e conferida no jogo na S3m.** O PoF troca algumas áreas por uma segunda versão no mesmo ponto: esconde a primeira com `HideAreaOnMap` e revela a segunda com `RevealAreaOnMap`. O módulo só acrescenta bits e reabria a primeira versão.

**A regra "a segunda versão manda":**
- a chave `versions` das correções lista, para cada primeira versão, as segundas;
- o `INFAIWMS.lua` dá à primeira versão `gives_way = { ... }`;
- o módulo deixa de acrescentar bits à primeira versão assim que qualquer das segundas tem o bit 1. Nos lugares de quest, só os scripts do mod ligam esse bit.

| Primeira versão | Segundas versões | Quem troca |
|---|---|---|
| Torre de Gradaka (PF0017) | PF0055 | os diálogos GFALCON1 e ELWIN1 |
| Montanhas do Pôr do Sol (PF0081) | PF8100, PF0681, PF8500 | PFKAR2.bcs revela a PF8100; ar0020.bcs esconde a PF0081 e a PF8100 e revela o mosteiro (PF0681 ou PF8500, conforme PF0384.bcs) |
| Silwaned (PF0080) | PF0A80 | PF0A80.bcs, ao entrar |

**As outras correções do mesmo passo:**
- **A PF0681 (Mosteiro dos Devotos de Torm) vira lugar de quest.** Só se chega a ela pela história do mod. Com isso, sai o problema dos dois lugares no mesmo ponto das Montanhas.
- **A PF0084 (Planície Gelada) vira lugar de quest.** Ela só se liga aos dois mosteiros, e os diálogos CLC4MOD e PRTC2MOD a revelam.
- **A PF0133 (segunda versão da Aldeia) fica escondida sob a PF0033** (`same_place`).

**O resultado:** 193 áreas com bits. A rede só por terra é um grupo só, de 186 localidades.

## O retoque da imagem (fatia 4, D3, S3n)

**Aprovado pelo mantenedor em 2026-12-10 e conferido no jogo na S3n.** O fundo do mapa (`WORLDMAP.MOS` do BP-BGT) tem nomes pintados em faixas de pergaminho. Onde a faixa repete o nome de uma localidade com ícone, a legenda do motor em pt-BR sai em cima dela, e o nome aparece duas vezes. Essas faixas saem.

**O levantamento:** são 82 faixas pintadas na região dos ícones, 48 delas a menos de 200 px de uma localidade. Só seis repetem o nome de uma localidade:

| Faixa | Localidade | Doador | Modo |
|---|---|---|---|
| Kuldahar | ID2100 | (−104, 106) | inteiro |
| The Coldwood | NW3400 Bosque Frio | (160, −8) | inteiro |
| The Moonwood | NW3500 A Floresta da Lua | (28, 76) | inteiro |
| Sunset Mountains | PF0081 Montanhas do Pôr do Sol | (130, −50) | inteiro |
| The Cloudpeaks | OH3000 Picos das Nuvens | (−20, 106) | inteiro |
| Trademeet | AR2000 Encontro Comercial | (160, −68) | trama (detail 4) |

**O que fica:**
- os títulos dos quadros das cidades (D4);
- os nomes de regiões;
- os lugares que são só pintura, como Esmeltaran, Murann e Darromar;
- os nomes dos lugares de quest, que não levam legenda.

A faixa "Elturel" também fica (mantenedor, 2026-12-10): a PF0029 continua "Cidade dos Sacerdotes", porque não há fonte que diga que ela é Elturel.

**O método** está em `src/infinity_ai/geography/map_retouch.py`:
- a faixa é o bege com letras pretas, e a máscara é a caixa curada com uma folga para os rolos;
- cada faixa é coberta por um pedaço de chão vizinho, o "doador", que é deslocado e curado à mão;
- o preenchimento é um clone sem emenda (Poisson): o tom vem da borda do buraco, e a trama vem do doador;
- **o modo "trama"** (`detail`) é para chão plano. Do doador vem só a trama fina, sem a luz e a sombra do lugar de onde ele vem. Em Trademeet, o doador inteiro deixava uma mancha clara, que o mantenedor viu no jogo;
- a cor de cada pixel volta para a paleta do próprio ladrilho, que não muda. Os ladrilhos que não são tocados saem byte a byte iguais.

**Onde fica cada coisa:**
- **A lista** (`knowledge/geography/1369-DR/retoque-mapa.v1.json`) tem só coordenadas e decisões.
- **A ferramenta** (`tools/windows-lab/retouch_world_map.py`):
  - guarda o fundo da build em `C:\InfinityLab\staging\worldmap-original`;
  - monta o fundo novo em memória;
  - instala no override só com o jogo fechado e a lista aprovada;
  - `--revert` devolve o original;
  - `--candidates NOME` faz uma folha com cinco doadores.
- **As folhas** ficam fora do repositório, em `~/.infinity-ai/lab-evidence/spec015-retoque/`.

## Os nomes dos reinos (blocos 1 a 5, S3o a S3s)

**Pedido do mantenedor em 2026-12-10. O bloco 1 foi aprovado e conferido no jogo na S3o.** O fundo do BP-BGT cobre Faerûn inteira. Os reinos têm só uma faixa pequena, em maiúsculas, que se confunde com os nomes das cidades. Calimshan, Sembia e Thay não têm nome nenhum. Agora cada reino ganha um nome grande, pintado direto no mapa, e as fronteiras ficam marcadas.

**As decisões do mantenedor (2026-12-10):**
- **O estilo:** letras direto no mapa, sem faixa, como o "Anauroch" já pintado. A faixa pequena do reino sai.
- **A fonte:** IM Fell English SC, sob a SIL Open Font License. O arquivo fica em `~/.infinity-ai/fonts`, fora do repositório, e a lista guarda o hash dele.
- **A cor e o idioma:** tinta vermelho-escura, com um halo claro leve, e os nomes em inglês.
- **As fronteiras:** um tracejado fino, escuro e meio transparente. Ele não é desenhado sobre o mar nem sobre os lagos, então termina sozinho na costa.
- **Os nomes de região já pintados** ("The Sword Coast", "The Dalelands", "The Shaar") ficam como estão.
- **Cinco blocos:**
  1. o oeste do jogo;
  2. o Norte e as Terras Centrais Ocidentais;
  3. o Mar das Estrelas Cadentes;
  4. o leste;
  5. o sul.
  - Cada bloco passa pela aprovação do mantenedor e pela conferência no jogo.

**O bloco 1:** Amn, Tethyr, Calimshan, Erlkazar e Ruathym, com as fronteiras na situação de 1369:

| Fronteira | Fonte |
|---|---|
| Amn, ao norte: as encostas norte dos Picos das Nuvens e as fazendas de Nashkel. A linha passa entre as fileiras de ícones do BG1 | *Lands of Intrigue*, Livro Dois |
| Amn e Tethyr: a Estrada de Tethir, pela borda norte da Floresta de Tethir. Riatavin fica em Amn até 1370 | *Lands of Intrigue*, Livros Um e Dois |
| Amn, a leste: Shilmista. *Estimada* como a floresta a sudoeste das Montanhas Flocos de Neve | *Lands of Intrigue*, Livro Dois |
| Tethyr e Erlkazar: as encostas oeste das Iltkazar. *A linha de Erlkazar é estimada*, em volta das terras altas a oeste do lago Impresk | *Lands of Intrigue*, Livros Um e Três |
| Tethyr e Calimshan: o Memnon, as encostas norte das Montanhas Marchantes e o meio da Floresta de Mir, contornando Kzelter. Mir é disputada | *Lands of Intrigue*, Livro Um; *Empire of the Sands* |
| Calimshan, a leste: ao sul de Kzelter, a leste de Almraiven, até o Mar Brilhante. A península de Suldolphor fica fora | *Empire of the Sands* |

**Como é feito:**
- **O módulo** `src/infinity_ai/geography/map_lettering.py`, em Python puro:
  - lê a fonte TrueType (`glyf`, `cmap` 4 e 12, `hmtx`, `kern`) e desenha cada letra com amostragem sub-pixel;
  - pinta a tinta, o halo e o tracejado;
  - refaz, por corte mediano, a paleta de 256 cores de cada ladrilho em que as letras ou a linha caem, para a tinta ter as próprias cores.
- **A lista** `knowledge/geography/1369-DR/reinos-mapa.v1.json`, por bloco, guarda:
  - as faixas pequenas que saem, com o doador de cada uma;
  - os nomes, com centro, tamanho e espaçamento;
  - as fronteiras como listas de pontos, com interrupções sobre faixas de nome quando não há espaço para desviar (a foz do Memnon, entre Myratma e Memnon);
  - as fontes, as estimativas e o `checked_by`.
- **A ferramenta** `retouch_world_map.py` aplica o retoque e depois os blocos aprovados. Um bloco sem `checked_by` fica de fora.
- **A conferência automática:** nenhum nome e nenhum trecho de fronteira passa a menos de 22 px de um ícone, nem por cima de uma faixa de nome.

### O bloco 2: o Norte e as Terras Centrais Ocidentais (S3p)

**Aprovado pelo mantenedor e conferido no jogo em 2026-12-11.** Em 1369 essa parte do mapa não tem reino com fronteira, só cidades-estado e regiões. A Liga das Marcas Prateadas só é formada em 1371 (*Silver Marches*, "The Lay of the Land").

**A decisão do mantenedor:**
- **"Moonshae"** sai em vermelho, como reino. Os reis dos Ffolk devem lealdade ao Grande Rei em Caer Callidyrr (*Player's Guide to the Forgotten Realms*), e a rainha Alicia foi coroada em 1365 (*The North: Guide to the Savage Frontier*). A fronteira do reino é o mar, então ele não tem tracejado. A faixa pequena "Moonshae Isles" fica, porque é um nome de região.
- **"The North" e "The Western Heartlands"** saem grandes, na mesma fonte, mas em azul-escuro, a cor dos nomes de região já pintados ("The High Ice", "The Shaar"). Não têm fronteira. No mapa, vermelho passa a ser reino, e azul, região.
- **"The Western Heartlands"** vai em duas linhas, entre o Chionthar e as Montanhas do Pôr do Sol. A faixa entre Baldur's Gate e Elturel é a mais cheia de ícones do mapa, e uma linha só não cabia em nenhum lugar livre.

**Na lista e no módulo:** um nome com `kind: "region"` usa `style.region_ink`. As faixas de "Evermoor" e "The Crags" não estavam no levantamento automático, por isso "The North" foi afastado delas à mão.

### O bloco 3: o Mar das Estrelas Cadentes (S3q)

**Aprovado pelo mantenedor e conferido no jogo em 2026-12-11.**

**Os reinos de 1369, em vermelho e com tracejado:**

| Reino | Fronteira traçada |
|---|---|
| Cormyr | as Storm Horns a oeste, com High Horn dentro; a borda de Anauroch ao norte, com Tilverton dentro (protetorado); a crista dos Thunder Peaks a leste. Fonte: *Player's Guide*, entre o Dragonmere e Anauroch |
| Sembia | os Thunder Peaks a oeste; ao norte, Deepingdale (Highmoon) e Archendale (Archenbridge) ficam de fora, como vales, e Ordulin e Yhaunn ficam dentro. Fonte: *FR Campaign Setting* revisado |
| Impiltur | ao sul de Damara, entre os Earthfast e o Easting Reach. A linha oeste passa a leste dos Earthspur (The Vast), com os Earthfast, a Gray Forest e Lyrabar dentro. Fonte: *FR Campaign Setting* revisado |
| Damara | governada por Gareth Dragonsbane desde 1359. Os Galena a oeste e ao norte (com Vaasa), com o Bloodstone Pass dentro; os Giantspire a leste; ao sul, a cordilheira que a separa de Impiltur. Darmshall fica de fora, sem fonte |

**As regiões, em azul e sem fronteira:** The Moonsea (cidades-estado), The Vast, Vaasa (sem lei depois do Witch-King), Thar, Narfell e Cormanthor.

**Ficam como estão:** "The Dalelands" e "The Great Dale", já pintados.

**Saem as oito faixas pequenas:** Cormyr, Sembia, Impiltur, Damara, Vaasa, Thar, Narfell e Cormanthor.

**O desenho é estilizado.** As fronteiras seguem os rios, as montanhas e as costas do próprio mapa, e a lista registra as estimativas de cada uma.

**As marcas das faixas apagadas:**
- **O que o mantenedor viu na primeira instalação:** um retângulo mais escuro atrás de "Vaasa" e de "Damara".
- **A causa:** em chão claro, a cor do chão passa no teste de "bege de faixa". A borda da área apagada virava borda livre, e o preenchimento se ancorava só nos poucos pixels escuros. Saía de 15 a 40 pontos mais escuro.
- **A correção:** `fill` ganhou `edges='donor'`. Um pixel com cara de faixa na borda continua fixo quando é parecido com o pixel do doador no mesmo lugar, porque é chão.
  - **Na lista:** um item de `erase` com `"edges": "donor"` usa esse modo; os outros não mudam. Ele vale para Vaasa, Damara, Narfell e Sembia.
  - **Ajustes à mão:** a caixa de Damara diminuiu para não encostar no rio, e Damara e Narfell trocaram de doador. Cormanthor, no meio da floresta, passou a clonar a floresta inteira de logo abaixo (`detail` 0).
  - **O teste:** `PaleGroundTests` reproduz o caso, com neve clara e grão escuro esparso.

### O bloco 4: o leste (S3r)

**Aprovado pelo mantenedor e conferido no jogo em 2026-12-11.**

**Os reinos de 1369, em vermelho:**

| Reino | Fronteira traçada |
|---|---|
| Thay | a oeste, por fora do Tannath e dos pântanos de Umber, depois a Primeira Escarpa e o rio Sur, na divisa com Thesk. Nethentir e Nathjal ficam dentro; Tammar e Two Stars, fora. O mapa não pinta a escarpa ao sul de Amruthar, então o Priador fica sem linha. Fonte: *Spellbound* |
| Aglarond | a Yuirwood e a costa norte da península. Uma linha a separa de Altumbel (Ingdal's Arm), e outra segue a borda sul da Yuirwood. Laothkund, que Thay reivindica, fica fora. Fonte: *Spellbound* |
| Rashemen | sem linha: o Lago das Lágrimas, as Sunrise Mountains e Thay já a limitam no próprio mapa. Fonte: *Spellbound* |
| Unther | com Chessenta, desce pelo lago ao sul de Threskel e segue o Winding River, com Methwood dentro. Ao sul, as Smoking e as Unthangol Mountains. Com Mulhorand, o River of Swords, contornando as Green Lands. Fonte: *Old Empires* |
| Mulhorand | só o nome, a leste do River of Swords. Saiu menor (tamanho 62) porque o espaço entre o mar e a borda do mapa é curto. Fonte: *Old Empires* |

**As regiões, em azul e sem fronteira:** Thesk (cidades mercantes), Ashanath, Altumbel, Chessenta (cidades-estado, "um reino que quase não existe") e Threskel (que se diz independente).

**Ficam como estão:** os nomes já pintados "The Green Lands", "The Eastern Shaar" e "The Priador".

**Saem as dez faixas pequenas:** Thay, Rashemen, Ashanat, Thesk, Aglarond, Altumbel, Threskel, Chessenta, Unther e Mulhorand. "Thay" era uma faixa pequena, não texto pintado.

**O borrão atrás de Thesk:**
- **O que o mantenedor viu no jogo:** um retângulo mais claro e liso atrás de "Thesk".
- **A causa:** a faixa ficava sobre um capim claro, entre duas matas e logo acima de um rio. O capim passa no teste de "bege de faixa" e a comparação com o doador não o salvava, então a borda de cima ficava solta. Eram 80 dos 330 pixels da borda.
- **A correção:**
  - `fill` ganhou `edges='fixed'`, em que todo pixel da borda é chão. Só serve quando a máscara já cobre a faixa inteira.
  - O item de `erase` pode ter o próprio `grow`. O de Thesk é `[10, 5, 10, 6]`: cobre as pontas da faixa e para antes do rio.
  - O doador passou a ser (220, 148), com `detail` 4.
  - **Os testes:** um modo de borda desconhecido é recusado; com a borda fixa, o remendo fica no tom do chão em volta mesmo com um doador de outro tom; o `grow` por item deixa intacto um rio logo abaixo da faixa.

### O bloco 5: o sul (S3s)

**Aprovado pelo mantenedor e conferido no jogo em 2026-12-11.** O fundo termina em y = 6800, logo abaixo do Shaar. Halruaa, Luiren, Thindol e Samarach aparecem só como uma faixa na borda, e os nomes deles ficam colados a ela.

**Os reinos de 1369, em vermelho:**

| Reino | Fonte |
|---|---|
| Turmish | *FR Campaign Setting* revisado: uma das três nações importantes do Vilhon |
| Chondath | *FR Campaign Setting* revisado: uma faixa de cidades aliadas sob o senhor de Arrabar, de Arrabar ao norte até Hlath |
| Sespech | *FR Campaign Setting* revisado: um baronato que se separou de Chondath; *Vilhon Reach*: dos campos ao Vilhon, ao norte, até o Nagaflow, ao sul |
| Halruaa | *FR Campaign Setting* revisado: uma nação governada por magos |
| Luiren | *FR Campaign Setting* revisado: o reino dos halflings, sem governante central |
| Thindol e Samarach | *Grand History*: em 606 DR o oeste de Thindol passa a se chamar Samarach; o leste guarda o nome, governado por um conselho de cidades |

**As regiões, em azul:**
- **The Akanul:** o mapa diz "Akanal", mas Akanûl é um reino de depois. Em 1369 é a região agrícola de Chessenta, na margem do Akanamere (*Old Empires*).
- **Ilighôn:** a ilha na boca do Vilhon, quase desabitada, sede do Emerald Enclave (*Vilhon Reach*).
- **Tharsult:** os livros que temos não dizem quem a governa em 1369.
- **The Border Kingdoms:** as cidades em volta do Lago do Vapor (*FR Campaign Setting* revisado). É o único nome sem faixa no mapa.

**Sem fronteiras neste bloco.** O Vilhon é terra de cidades-estado que mudam de mãos, e os reinos da borda já ficam cercados pelas montanhas e costas do próprio mapa.

**Ficam como estão:** os nomes pintados "The Shaar" (duas vezes), "The Eastern Shaar", "The Lake of Steam", "Shining Sea" e o "Jungles of Chult" amarelo, além da imagem da cidade de Hlondeth.

**Saem as dez faixas pequenas:** Turmish, Ilighôn, Chondath, Sespech, Akanal, Tharsult, Luiren, Thindol, Halruaa e Samarach.
- **A de Akanal:** o recorte achado pela cor perdia a ponta esquerda do pergaminho, então vale a caixa do levantamento.
- **A de Sespech:** ficava sobre a ponta norte do Nagawater, e nenhum remendo refaz a margem direito. O nome "Sespech" é pintado em cima do lugar.

## Lugares novos (CR-2026-050)

A seção `add` põe lugares nossos no mapa, cada um com resref `IA####`, nome, posição, `access` e `icon_like`.

- **O registro:** cópia do registro da área do `icon_like`, sem os vínculos dela, com o nosso resref, a legenda pt-BR e a posição.
- **`OPEN`:** uma localidade, com as estradas da própria entrada, sempre de mão dupla.
- **`CLOSED`:** só o ícone e a legenda, sem estrada e sem o bit 4. O módulo do estado (ADR-0159) dá a ele só o bit de visível, com "Nome (Desconhecida)" até o grupo conhecer o lugar. Pode usar um resref ainda sem arquivos, porque o motor só carrega a área ao viajar.
- **A ordem das ferramentas,** com o jogo fechado:
  1. `tlk_world_labels.py --apply` (as legendas novas);
  2. `build_world_map.py --install`;
  3. `build_world_state.py --install`;
  4. a migração dos saves.

**Primeiro uso:** os lugares da campanha do Vale do Pôr do Sol (o posto aberto; Asbravn, Hluthvar, Corm Orp, o Darkhold e a Floresta Reaching fechados), com o posto ligado à Ponte Boareskyr em 192 h.

## O que fica para depois

- **SPEC-017 F5:**
  - A compra abre a travessia escrevendo o bit 4 pelo gateway. Nunca com `LeaveAreaLUA` para uma área que não é nossa (ADR-0146).
  - Nas Moonshae, abre as três áreas mostradas.
  - A passagem vale para uma viagem só, de ida ou de volta, e quem vende é um NPC do porto ou um nosso, se o porto não tiver (mantenedor, 2026-12-08; `passagens-por-mar.v1.json`).
- **Kuldahar → Dente do Wyrm:** a ligação direta tem 384 h, mas o mapa sai por 112 h, pelas Profundezas de Dorn (80 + 32), que são localidade aberta. A CR-2026-048 as tratava por engano como lugar de quest fechado. O mesmo acontece com a Mão Decepada → Dente do Wyrm: 288 h direto, 80 h pelas Profundezas. As horas são do próprio IWD1, e os livros não dão milhas. O mantenedor decidiu deixar como está (2026-12-09). Se o jogo um dia mostrar outro número que não 112 h, as diretas passam a valer a soma.
- **As localidades sem nome em pt-BR:** resolvidas no bloco 5 da curadoria dos nomes (S3j, 2026-12-08). Só a OH1000 continua sem legenda; a BG1500 ficou escondida sob a Ilha de Balduran (2026-12-09).
- **A volta das travessias da história** (Brynnlaw, Ilha de Balduran) fica com a condição da história, na F5 ou na quest.
- **O preço da passagem de barco** foi resolvido em 2026-12-08 na SPEC-017, com a regra de convés e cabine em `passagens-por-mar.v1.json`: 7,5 pp no convés ou 4 po na cabine de Águas Profundas às Moonshae. O que segue é o histórico da busca.
- **A busca do preço** (pedido do mantenedor, 2026-12-08), para a F5. Cada travessia vai ter preço, tirado dos livros de AD&D e de Forgotten Realms, com fonte e página, e curado como as milhas. A preferência é o *Aurora's Whole Realms Catalogue* ou o *Of Ships and the Sea*; nenhum dos dois está na pasta de livros do mantenedor.
  - **Uma primeira busca** nos livros do mantenedor ainda não achou uma tabela de passagens. Por enquanto só há taxas de porto e de atracação:
    - *Forgotten Realms Adventures*: atracação em Marsember e Suzail;
    - *Lands of Intrigue*: taxas de porto em Zazesspur e Myratma.
  - **Os tempos de viagem por mar** estão no *The Savage Frontier*: a rota costeira de Águas Profundas a Luskan, com tempos diferentes na ida e na volta.
  - **O *Livro do Mestre*** dá as velocidades dos navios (Tabela 77), mas não o preço da passagem.
  - **Falta procurar** no *Elminster's Forgotten Realms*, no *Player's Guide to the Forgotten Realms*, no *City of Splendors* e no *Livro do Jogador* da 2ª edição.
