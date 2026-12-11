# Atlas: a classificação das áreas do mapa de Faerûn (ADR-0158, fatia 1)

**Estado:** curada pelo mantenedor em 2026-12-07.
**Arquivo:** `knowledge/geography/1369-DR/classificacao-areas.v1.json`. Guarda só códigos de área, classes e códigos de regra; nenhum texto do jogo.
**Build:** `cfd57019` (S3b). O mapa é o `WORLDMAP` do BP-BGT, com 298 áreas e 71 grupos sem ligação entre si.

## Como foi feita

**1. Proposta por regras** (`tools/windows-lab/build_area_classes.py`, `src/infinity_ai/geography/area_classes.py`), sobre os relatórios locais da build. As regras valem nesta ordem:

| Ordem | Regra (código) | Proposta | Confiança |
|---|---|---|---|
| 1 | Área já curada como subárea do atlas (`CURATED`) | localidade | alta |
| 2 | Cidade sem nenhuma ligação (`ISOLATED_CITY`) | localidade, à espera de ligação | média |
| 3 | Área sem nenhuma ligação (`ISOLATED`) | lugar de quest | baixa |
| 4 | Nome com "ilha", "island" ou "isle" (`SEA_WORD`) | travessia por mar | média |
| 5 | Masmorra ou área interna, pelo tipo da área (`DUNGEON`, `INTERIOR`) | lugar de quest | alta |
| 6 | Nome com acampamento, covil, caverna, mina, ruína, subterrâneo… (`QUEST_WORD`) | lugar de quest | média |
| 7 | Cidade (`CITY`) | localidade | alta |
| 8 | Outra área externa (`OUTDOOR`) | localidade | média |

**Conflito:** uma localidade de onde sai um encontro com chance de 100% ou mais (ADR-0158, item 8). O mapa tem 56 ligações assim, saindo de 10 áreas.

**2. Revisão do mantenedor** em 4 blocos, cobrindo as 71 áreas que precisavam de decisão: os 8 conflitos e as 63 áreas isoladas. As outras 227 seguem a proposta.

## As decisões

| Bloco | Áreas | Decisão |
|---|---|---|
| 1. Conflitos | Distritos de Athkatla (AR0020, AR0300, AR0400, AR0800), PF0020, PF0025 | Localidade. Os encontros ficam **a conferir no jogo**: os de rua de Athkatla (AR0041 a AR0046) parecem ter condição no script, ao contrário do AR2601. PF0025 também tem a coordenada a corrigir. |
| | PF0004, PF0058 | Lugar de quest, até conferir. |
| 2. Mar | Brynnlaw (AR1600), Ilha de Balduran (BG2000), Ilha de Gelo (BG1008) | Travessia por mar. |
| | O Asilo (AR1500) | Lugar de quest, com acesso por Brynnlaw. |
| | Ilha do Sepultamento (ID9300) | Lugar de quest, com acesso por mar. |
| | Mar de Gelo Móvel (ID9600), Navio Gradaka (PF0019) | Lugar de quest. |
| 3. Sem estrada | Ulgoth's Beard, Easthaven, Targos, os passos Ocidental e de Kuldahar, a Floresta de Tethir, quatro distritos de Neverwinter, dois de Luskan | Localidade. As ligações vêm na fatia D5. |
| | PF0062 | **Sai do mapa:** é um Neverwinter duplicado; o verdadeiro é o NW1000. |
| 4. Trama | 42 áreas: Subterrâneo, Cidade Submarina, Suldanessellar, Saradush do cerco, a rota do SoD, áreas de capítulo de IWD, HoW, IWD2 e NWN, e áreas de mods | Lugar de quest. |

**Avisos registrados:**
- **Conteúdo de outra época:** as áreas de IWD2 e de NWN foram feitas para outras datas, não para 1369 DR. Classificá-las como localidade só abre o caminho. O conteúdo delas precisa de curadoria própria antes de entrar numa campanha.
- **Saradush:** a área do jogo é a do cerco do ToB. Uma Saradush sempre alcançável, como diz o cânone, vai precisar de uma área nossa.

**Resultado:** 217 localidades, 76 lugares de quest, 4 travessias por mar e 1 área a retirar.

**Revisão da fatia do mar (2026-12-08, mantenedor):** as quatro áreas das Ilhas Moonshae (PF0039, PF0040, PF0041, PF4001) passam de localidade a travessia por mar. Ficam 213 localidades, 76 lugares de quest, 8 travessias por mar e 1 área a retirar.

**Revisão das ligações de mão única (2026-12-08, mantenedor):** 15 áreas onde o grupo só chega pela história passam de localidade a lugar de quest: as segundas versões que o PoF troca por script, as áreas aonde um diálogo leva o grupo e o Palácio Ducal do SoD (`atlas-correcoes-mapa.md`). Ficam 198 localidades, 91 lugares de quest, 8 travessias por mar e 1 área a retirar.

**Revisão das pendências menores (2026-12-09, mantenedor, S3m):** o Mosteiro dos Devotos de Torm (PF0681) e a Planície Gelada (PF0084) passam de localidade a lugar de quest, porque só se chega a eles pela história do mod (`atlas-correcoes-mapa.md`, "A versão certa no ícone"). Ficam 196 localidades, 93 lugares de quest, 8 travessias por mar e 1 área a retirar.

## O efeito no caminho

Com só as localidades abertas, de Beregost às Montanhas Fronteiriças são 84 h: Beregost, BG3800, BG4300, Nashkel, Portões de Athkatla, Torre do Vigia, OH4200 e AR5200.
- O caminho não passa mais pela saída do Subterrâneo (AR2500), que virou lugar de quest. Assim não dispara o encontro forçado AR2601 (S3c).
- Neverwinter ganhou caminho por terra na fatia 3b, pela Estrada Alta (`atlas-correcoes-mapa.md`).

## O que fica para depois

- **No jogo:** conferir os encontros marcados com `check_in_game`.
- **Nomes a conferir:** NW2E00, NW2E31, AR9PBA e TU0015.
- **As quests que abrem cada lugar de quest:** curadoria por quest, quando cada uma for escrita (ADR-0158, item 7).
- **Fatia 2 (S3d, S3e):** o módulo escreve o estado das localidades e das travessias por mar, com os nomes em pt-BR e a legenda só com o cursor.
- **Fatia 3a (S3f):** o mapa gerado, com as correções em `atlas-correcoes-mapa.md`.
  - Os 20 lugares de quest que a build deixava alcançáveis começam sem o bit 4. O BG2600 era o 21º, mas foi aberto pela campanha do S3D-ESTADO.
  - IW1000 e ID1000 ficam escondidas sob as áreas do PoF (PF0025 e PF0047), que são o mesmo lugar.
- **Fatia 3b:** as estradas das ilhas, com milhas canônicas curadas (D5), e as horas do PoF no Norte (CR-2026-047), em `atlas-correcoes-mapa.md`.
  - As duplicatas do IWD2 no Vale do Vento Gélido e a AR4000 ficam escondidas sob as áreas que têm as ligações.
  - Ficam de fora a BG1500, sem nome, sem ligações e fora do mapa, e a Targos do IWD2 (IW1100), que não tem saída para o mapa-múndi; as estradas do Norte saem das Docas de Targos do PoF (S3g).
- **A fatia do mar (S3h):** a rota Águas Profundas ↔ Moonshae (120 h) e a volta da Ilha dos Piratas, com as travessias fechadas até a compra ou a quest, em `atlas-correcoes-mapa.md`. As travessias da história (AR1600, BG2000, BG1008) ficam sem rota, e a compra e o preço da passagem ficam com a SPEC-017 F5.
- **A revisão das ligações de mão única (S3i):** as 15 áreas a lugar de quest, as 31 voltas de estradas do jogo e as duas estradas da prova (as duas Baldur's Gates e a Estrada do Comércio até o Castelo Lança-de-dragão), em `atlas-correcoes-mapa.md`.
