# Evidência S3g: as estradas do mapa de Faerûn (ADR-0158, fatia 3b) (2026-12-08)

**Gate:** a fatia 3b da ADR-0158 liga as localidades de terra num mundo só, com horas tiradas de milhas canônicas (D5), e reavalia as horas das ligações do PoF no Norte (CR-2026-047).

**Resultado: aprovado pelo mantenedor no jogo**, depois de dois ajustes feitos durante a prova:
- a volta Docas de Targos → Easthaven;
- as estradas do Norte saem das Docas de Targos do PoF, e não da Targos do IWD2.

**Executado por:**
- **Claude Code**, com o jogo fechado:
  - gerou e instalou o mapa e o `INFAIWMS.lua`;
  - migrou cópias do S3D-ESTADO;
  - instalou o atalho de laboratório;
  - leu o `InfinityLoader.log` a cada passo.
- **O mantenedor:** carregou as cópias, leu as horas no mapa e fez as viagens.

## A instalação final

| Arquivo | Onde | Hash |
|---|---|---|
| Correções | `correcoes-mapa.v1.json` | `02b20260fd44` |
| Mapa gerado | `override\worldmap.wmp` | `8c1190d81ee3` |
| Estado do módulo | `override\INFAIWMS.lua` | `83b11b3c4690` |

**O mapa gerado:**
- 297 áreas;
- 18 estradas novas;
- 4 horas revistas (CR-2026-047);
- 7 ligações passadas das áreas escondidas;
- 7 áreas escondidas sob outro ícone: AR4000, ID1000, IW1000, IW6000, IW6001, IW6100 e IW6300;
- 20 lugares de quest fechados.

**Os grupos de localidades:** 205 num grupo só. Ficam fora:
- as Moonshae (4 áreas);
- AR1600, BG2000 e BG1008, que são travessias por mar;
- a BG1500;
- a Targos do IWD2.

**A cópia migrada:** `000000057-S3D-ESTADO-MAPA1DC77E`, a partir do S3D-ESTADO original, que não foi tocado.
- Desde a 3b, o nome da cópia sai das áreas e das ligações do mapa.
- A cópia da primeira instalação da 3b, `000000057-S3D-ESTADO-MAPA1BF6E0`, ficou num mapa antigo.

**Conferido por fora do jogo, na primeira cópia:**
- as ligações do save iguais às do mapa gerado;
- as áreas escondidas sem bits e sem legenda;
- dos lugares de quest, só o BG2600 aberto, que foi aberto pela campanha.

## O atalho de laboratório

**Por que foi usado:** as viagens até o Norte passam por ligações antigas do PoF, com 50% de chance de encontro (PFRA06, PFRA08). Nessas ligações o grupo morria. Todas as estradas novas têm 0% de encontro.

**O que é:** o probe `M_INFAWM.lua` da S3c, guardado em `C:\InfinityLab\staging\probe-p51d\s3c-retirado`.
- Foi instalado com o jogo fechado.
- Leva o grupo a um ponto de partida com `LeaveAreaLUA`.
- Muda só a memória do jogo.

**O arquivo de pedidos tem de existir no override quando o jogo abre.** Um arquivo criado depois não é lido. Na primeira tentativa, o pedido não rodou por isso.

**O relógio:** 4.500 ticks de `host.game_time` valem 1 h de jogo.

## A prova no jogo

| Ponto | Resultado |
|---|---|
| Águas Profundas → Neverwinter | **76 h no mapa e no relógio** (341.998 ticks), sem encontro. O grupo chegou ao Lago Negro (NW1400), o ícone que o mantenedor clicou: Centro a 76 h, mais 0 h até o distrito |
| Distritos de Neverwinter | 0 h |
| Luskan | O grupo foi atacado na própria cidade, na entrada Main. Por isso as horas da estrada de Luskan foram lidas do outro lado |
| A partir de Targos (primeira instalação) | Luskan 108 h, Docas e Paliçada 0 h, Lonelywood 8 h. **Easthaven 1044 h: falha** |
| Targos → Lonelywood | Não conta: a viagem foi feita com o Ctrl+Espaço, um atalho de depuração do jogo que não passa tempo |
| A partir das Docas de Targos (instalação final) | Luskan 108 h, Lonelywood 8 h, **Easthaven 8 h**, Paliçada 0 h, Águas Profundas 212 h (108 + 16 + 12 + 76). A Targos do IWD2 aparece inacessível, como decidido |
| Viagem a partir das Docas | Não foi possível: inimigos do PoF perto das entradas |
| A partir de Easthaven | Passo de Kuldahar 12 h, Kuldahar 20 h, Docas 8 h, **Águas Profundas 220 h** (aceite da CR-2026-047) |
| Easthaven → Passo de Kuldahar | **12,0 h no relógio** (53.998 ticks), sem encontro. O grupo foi atacado no Passo, pelos inimigos do próprio IWD |
| Duplicatas do IWD2 no Vale do Vento Gélido | Um ícone só para o Passo de Kuldahar e um para Kuldahar |
| Horas a partir de Kuldahar | Olho do Dragão 72 h, Profundezas de Dorn 80 h, Mão Decepada 120 h, Dente do Wyrm 384 h. São do mapa da build (IWD1_EET), conferidas no original guardado em staging. A 3b não mexeu nelas |

## Os ajustes feitos durante a prova

**1. Easthaven a 1044 h de Targos.**
- **A causa:** a ligação do PoF Easthaven → Docas de Targos (8 h, 90% de encontro) é de mão única. Na curadoria, ela foi tratada como de mão dupla.
- **A correção:** entrou a volta, Docas → Easthaven, com 8 h e sem encontro. O gerador passou a aceitar acrescentar só o sentido que falta. O mapa da build tem 105 ligações de mão única entre localidades, quase todas do PoF, e elas ficam para uma revisão própria.

**2. A Targos do IWD2 sem saída para o mapa.**
- **O problema:** o ARE de IW1100 só tem saídas para as áreas internas, para as Docas do IWD2 (IW1000) e para a Paliçada (IW1200). Nenhuma delas abre o mapa-múndi.
- **A decisão do mantenedor:** as estradas de Luskan e de Lonelywood saem das Docas de Targos do PoF (PF0025).
- **A Paliçada:** passou a se ligar às Docas a 0 h, porque é por ela que a rede do IWD2 (10 localidades) encosta no resto do mapa.
- **A Targos do IWD2** ficou sem ligação pelo mapa.

**A AR4000** (a Floresta de Tethir onde o ToB começa) virou `same_place` sob o PF0077, com a confirmação do mantenedor. O ARE dela não tem nenhuma entrada.

## O que fica

- **O atalho de laboratório** saiu do override com o jogo fechado, em 2026-12-08, e ficou guardado em `C:\InfinityLab\staging\probe-p51d\s3g-retirado`.
- **As cópias** `MAPA1BF6E0`, `MAPA330D86` e `MAPACABE9E` ficam no laboratório até o mantenedor decidir.
- **Os nomes:** nenhum ícone se chama "Neverwinter"; o NW1000 aparece como "Centro". Fica um ajuste de nome a fazer.
- **A revisão das ligações de mão única** e uma saída para o mapa na Targos do IWD2.
- **Luskan e as Docas de Targos do PoF** têm inimigos na chegada. É conteúdo dos mods, mas pesa para a homologação dessas localidades.
- **A fatia do mar:** as Moonshae, as travessias soltas e o preço da passagem.
