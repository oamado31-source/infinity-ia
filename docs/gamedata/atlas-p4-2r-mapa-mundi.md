# SPEC-015 — P4.2r: o modelo do mapa-múndi

**Estado:** implementada em 2026-12-02; só código e curadoria, sem jogo.
**Baseline:** ADR-0156 (três camadas de mapa) e decisões D5 a D7 no main (PR #98 e #99).
**Decisão do mantenedor desta fase:** posições **esquemáticas com evidência**. Cada lugar entra no nosso desenho fora de escala, e a posição guarda as relações do cânone que a justificam.

## O que entrou

| Peça | Arquivo | Papel |
|---|---|---|
| Manifesto do mapa-múndi | `knowledge/geography/1369-DR/mapa-mundi.v1.json` | As regiões, os lugares e as estradas do mapa de mesa, com posição no quadro do nosso desenho (1000 × 700, norte para cima, projeção `SCHEMATIC`). Cada região aponta o seu mapa da região, quando existe. |
| Esquema | `src/infinity_ai/geography/schemas/world-map.v1.schema.json` | O formato do manifesto. |
| Validação e vista | `src/infinity_ai/geography/world_map.py` | `check_world_map` confere o manifesto contra o cânone e nomeia cada problema. `build_world_view` monta o que a tela mostra. |
| Ferramenta | `tools/windows-lab/build_world_map_view.py` | Sem jogo: confere o manifesto e, com o estado de uma build, grava a vista fora do repositório. |
| Estado técnico | `src/infinity_ai/geography/atlas_state.py` (schema v2) | Subárea, localidade e agora a região acima de cada localidade. A regra que acinzentava o mapa nativo e o gerador do `INFAIATL.lua` saíram (ADR-0156). |

## O que a validação exige

- **Lugares do cânone:** cada região e cada lugar existe no pacote de 1369 DR. O cânone coloca o lugar dentro da região indicada (cadeia de `region_id`).
- **Sem pontos de quest:** os tipos de lugar são só de mapa de mesa: `CITY`, `TOWN`, `LANDMARK`, `MOUNTAINS`, `FOREST` e `HILLS`.
- **Posição:** dentro do quadro, com precisão `SCHEMATIC`.
- **Evidência:** pelo menos uma por região, lugar e estrada. Cada evidência cita uma entrada do cânone e uma das fontes dessa entrada, com a relação: `COAST`, `RIVER`, `LAKE`, `NORTH_OF`, `SOUTH_OF`, `EAST_OF`, `WEST_OF`, `NEAR`, `ON_ROAD`, `SIDE_OF` (lado de uma região), `IN_REGION`, `IN_MOUNTAINS` ou `IN_FOREST`.
- **Direções conferidas contra as posições:** por exemplo, Beregost precisa estar ao sul de Baldur's Gate, e Keczulla no lado leste de Amn.
- **Estradas:** passam por pelo menos dois lugares do mapa.

## Quando uma região fica colorida

Uma região é colorida (PARTIAL ou ACTIVE) só quando as duas condições valem:
- ela tem um mapa da região (`area_maps`, por exemplo o `WORLDMAP` do BG2 para Amn);
- o estado técnico de uma build tem pelo menos uma área homologada numa localidade dela.

Sem isso, a região fica cinza (PLANNED). Uma região sem mapa da região, como Cormyr, continua cinza mesmo que algo nela seja homologado. Os lugares e as estradas acompanham a cor da região.

## A primeira curadoria (D6)

| Região | Mapa da região | Lugares |
|---|---|---|
| Amn | `WORLDMAP` do BG2 | Athkatla, Crimmor, Murann, Purskul, Esmeltaran, Keczulla, Eshpurta, Imnescar, Trademeet, Riatavin, Nashkel; os Picos das Nuvens, a floresta de Shilmista e a Fortaleza de'Arnise |
| Tethyr | `WORLDM25` do BG2 (ToB) | Zazesspur, Darromar |
| Costa da Espada | — | Baldur's Gate, Beregost, Candlekeep |
| Norte | — | Águas Profundas, Inverno Remoto |
| Cormyr | — | Suzail |

**Estradas:** a Estrada da Costa (Baldur's Gate–Beregost) e a Estrada das Gemas (Keczulla–Esmeltaran).

**Lugares só com `IN_REGION`:** Purskul, Trademeet, a Fortaleza de'Arnise, Cormyr e Suzail, porque o cânone do pacote não diz para que lado ficam. A posição deles é a mais fraca e a primeira a refinar quando o pacote ganhar a relação.

## Execução real (2026-12-02, build `c16d44…`)

| Saída | Resultado | Revisão |
|---|---|---|
| Estado técnico v2 | 9 subáreas, nenhuma homologada; Athkatla PLANNED (0 de 9), na região de Amn | `sha256:35314d22…` |
| Vista do mapa-múndi | 5 regiões, 22 lugares, 2 estradas; todas as regiões cinza até a homologação da P4.4 | `sha256:06c4d1a3…` |

## O que vem depois

- **P4.3r:** a tela do mapa-múndi no jogo, no estilo do guia, com o botão "Mapa-múndi" no mapa da região (D7). Usa esta vista.
- **P4.4:** a homologação das nove áreas de Athkatla, que deixa Amn colorida.
- **Curadoria:** mais lugares, estradas e regiões, refinando as posições fracas.
