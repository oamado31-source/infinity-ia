# Evidência S3i: as ligações de mão única e a Estrada do Comércio (ADR-0158) (2026-12-08)

**Gate:** depois da revisão das ligações de mão única, toda localidade de terra alcança as outras nos dois sentidos. As horas a partir de Águas Profundas também ficam coerentes com o cânone.

**Resultado: aprovado pelo mantenedor no jogo**, com dois ajustes feitos durante a prova (abaixo).

**Executado por:**
- **Claude Code**, com o jogo fechado:
  - gerou e instalou o mapa;
  - migrou uma cópia do S3D-ESTADO;
  - instalou o atalho de laboratório e depois o retirou.
- **O mantenedor:** carregou a cópia, leu o mapa e fez a viagem de ida e volta.

## As decisões do mantenedor (2026-12-08)

As três decisões estão detalhadas em `docs/gamedata/atlas-correcoes-mapa.md`, na seção "As ligações de mão única":

| Bloco | Decisão |
|---|---|
| 1 | 15 áreas passam a lugar de quest, porque só um diálogo, um script ou a troca de versão do PoF leva o grupo até elas |
| 2 | Voltas para as estradas do jogo que só têm ida, ou cuja volta passa de 1,5 vez a ida. Cada volta copia as horas e os encontros da ida (`reverse` em `correcoes-mapa.v1.json`). Eram 32 e ficaram 31 depois da prova |
| 3 | Ficam como estão 47 ligações com volta curta, além de AR1600, BG1008, BG1500, BG2000 e IW1100 |

As decisões da SPEC-017 F5 foram registradas no mesmo ramo:
- a passagem vale para uma viagem só;
- quem a vende é um NPC do porto, ou um nosso se o porto não tiver.

## Os ajustes da prova (aprovados pelo mantenedor)

**O problema:** na primeira leitura, todo o leste de Águas Profundas passava de 300 h.

**A causa:** o Baldur's Gate do PoF (PF0020) não tinha estrada até o do EET. O motor dava a volta por Athkatla.

| Ajuste | Motivo |
|---|---|
| Sai a volta Pass (PF0066) → Águas Profundas | Ela abria Águas Profundas → Athkatla em 108 h, pela Priests City do PoF |
| PF0020 ↔ Baldur's Gate: Leste (BG0800), 0 h | É a mesma cidade (`part_of`) |
| Águas Profundas (PF0064) ↔ Castelo Lança-de-dragão (BD4000), 128 h | A Estrada do Comércio: 350 milhas × 0,365 h, pelo *The North* (*Cities & Civilization*, p. 9) e pelo *Volo's Guide to the Sword Coast* (p. 73) |

## A instalação

| Arquivo | Onde | Hash |
|---|---|---|
| Correções | `correcoes-mapa.v1.json` | `9504d50d8228` |
| Classificação | `classificacao-areas.v1.json` | `1fc75ed83a4c` |
| Mapa gerado | `override\worldmap.wmp` | `04635a5702b2` |

**O mapa gerado:**
- 22 estradas novas;
- 31 voltas de estradas do jogo;
- 4 horas revistas;
- 7 ligações passadas das áreas escondidas;
- 34 lugares de quest fechados;
- 4 travessias por mar fechadas: PF0014, PF0039, PF0040 e PF0041;
- só por terra, 189 localidades num grupo só, alcançáveis nos dois sentidos.

**O que fica de fora, como no jogo:**
- sem entrada nem saída: AR1600, BG1008, BG1500, BG2000 e IW1100;
- 48 ligações ainda de mão única, todas com volta por outro caminho.

**A cópia migrada:** `000000057-S3D-ESTADO-MAPAA71E12`, com 2657 ligações em memória. O S3D-ESTADO original não foi tocado.

A primeira leitura do mantenedor saiu de uma cópia antiga, `MAPAEFD333`, que tinha 2654 ligações. Cada save guarda o próprio `WORLDMAP.wmp`, por isso uma cópia migrada antes continua com as ligações antigas.

## O atalho de laboratório

É o probe `M_INFAWM.lua` da S3c, instalado com o jogo fechado.
- **O pedido só fica definido quando:**
  - o grupo está carregado,
  - está na BG3300,
  - e há `m_nLinks == 2657`.
- **Por que essa condição:** o primeiro pedido rodou no menu principal e falhou com `leader nil`. Cada id roda uma vez só, mesmo quando falha.
- **O que o atalho fez:** levou o grupo a Águas Profundas e mudou só a memória do jogo.

## A prova no jogo

**As horas no mapa, a partir de Águas Profundas:**

| Destino | Simulação | No jogo |
|---|---|---|
| Castelo Lança-de-dragão | 128 | **128** |
| Baldur's Gate | 140 | **140** |
| Silwaned (PF0080) | 60 | **60**, mostrado só como "(Desconhecida)" |
| Athkatla | 164 | **300** |

**A viagem:**

| Trecho | Relógio | Horas |
|---|---|---|
| Águas Profundas → Castelo Lança-de-dragão | Dia 1, 20 h → Dia 7, 4 h | **128 h** |
| Castelo Lança-de-dragão → Águas Profundas | Dia 7, 4 h → Dia 12, 13 h | **129 h** |

- **A ida bate exatamente.**
- **A volta dá 1 h a mais.** Provavelmente é o tempo andando no castelo até a borda da área. O relógio só mostra horas inteiras, e o tempo passa enquanto o grupo anda.

## O que a prova mostrou

- **Athkatla dá 300 h no motor, e não as 164 h da simulação.**
  - O PoF tem duas ligações da Priests City (PF0029) a Athkatla, de 24 h e de 160 h. O motor usou a de 160 h: 100 + 40 + 160 = 300.
  - A simulação escolhe a ligação mais curta e não reproduz em todos os casos como o motor escolhe entre ligações repetidas.
  - As 300 h ficam perto do cânone, umas 290 h. Fica para a revisão das horas do PoF.
- **22 localidades sem nome em pt-BR** aparecem só como "(Desconhecida)", entre elas Silwaned. Fica para uma curadoria de nomes.

## Limpeza

O atalho de laboratório (`M_INFAWM.lua`, `INFAWM.menu`, `INFAWMRQ.lua`) sai do override com o jogo fechado e fica guardado em `C:\InfinityLab\staging\probe-p51d\s3i-retirado`.
