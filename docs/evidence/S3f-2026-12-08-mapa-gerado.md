# Evidência S3f: o mapa de Faerûn gerado (ADR-0158, fatia 3a) (2026-12-08)

**Gate:** a fatia 3a da ADR-0158 (D1). As correções estruturais do mapa vão para um `worldmap.wmp` gerado por script, a partir do mapa da build e das correções curadas em `knowledge/geography/1369-DR/correcoes-mapa.v1.json`. O mantenedor dividiu a fatia 3 em 2026-12-08: a 3a leva o gerador e as correções mecânicas, e a 3b leva as ligações das ilhas sem estrada.

**Resultado: aprovado pelo mantenedor no jogo**, depois de um ajuste: um ícone só para as Docas de Targos e para Easthaven.

**Executado por:**
- **Claude Code**, com o jogo fechado:
  - gerou e instalou o mapa;
  - gerou e instalou o `INFAIWMS.lua` para o mapa novo;
  - migrou uma cópia do S3D-ESTADO;
  - conferiu a cópia e leu o `InfinityLoader.log`.
- **O mantenedor:** carregou os saves, abriu o mapa da região e conferiu cada ponto.

## A instalação

**O mapa original:** guardado uma vez em `C:\InfinityLab\staging\worldmap-original\worldmap.wmp`, conferido pelo hash (`89f2d7848a17`, 298 áreas e 2577 ligações). `build_world_map.py --revert` o põe de volta no override.

| Arquivo | Onde | Hash |
|---|---|---|
| Correções | `correcoes-mapa.v1.json` | `6d9a70867aa5` |
| Mapa gerado | `override\worldmap.wmp` | `9afe10bb15c9` |
| Estado do módulo | `override\INFAIWMS.lua` | `ce97bb31b52e` |

**O mapa gerado:**
- 297 áreas e as mesmas 2577 ligações;
- o PF0062 saiu;
- PF0025, PF0047, IW6000 e IW6001 mudaram de lugar;
- IW1000 e ID1000 ficam escondidas sob outro ícone;
- os 20 lugares de quest começam sem o bit 4;
- as áreas estão de baixo para cima no mapa;
- 193 localidades levam no arquivo a legenda pt-BR.

**O estado do módulo:** 297 áreas na impressão digital e 219 com bits. A legenda com o cursor cobre 215 localidades e 56 outras áreas.

**A cópia migrada:** `000000057-S3D-ESTADO-MAPACABE9E`, com a regra de diferença. O save estava no mapa original da build, então só passaram os bits que a campanha mudou. Na cópia:
- nenhum dos 20 lugares de quest está aberto;
- o BG2600, aberto pela campanha, continua aberto (`0xf`);
- IW1000 e ID1000 estão sem bits e sem legenda, embaixo do PF0025 e do PF0047;
- o PF0062 ficou de fora.

O S3D-ESTADO original não foi tocado.

## A primeira prova e o ajuste

**A primeira versão** (mapa `750add4c736b`, cópia `S3D-ESTADO-MAPA330D86`) passou em todos os pontos. Mas o mantenedor viu duas Docas de Targos e dois Easthaven no mapa. Cada um desses lugares tem duas áreas:
- a do PoF (PF0025, PF0047), que tem as ligações de viagem;
- a do IWD/IWD2 (IW1000, ID1000), que não tem nenhuma ligação.

**A decisão do mantenedor:** um ícone só.
- A área do PoF vai para o ponto da do IWD.
- A do IWD fica no arquivo, para o mapa funcionar quando o grupo estiver dentro dela. Fica embaixo, sem os bits de estado e sem legenda.

**A correção nova:** `same_place`, no gerador, no estado do módulo e na migração.

A cópia `S3D-ESTADO-MAPA330D86` agora está num mapa antigo. Ela ficou no laboratório até o mantenedor decidir.

## A prova no jogo

| Ponto | Resultado |
|---|---|
| A cópia migrada carrega, e as cidades ficam em terra | certo |
| O PF0062 (o Neverwinter duplicado) sumiu | certo |
| Uma Docas de Targos, junto de Targos, e um Easthaven | certo (segunda versão) |
| Os dois Kuldahar e os dois Passos de Kuldahar aparecem separados | certo |
| O Navio Gradaka (PF0019), lugar de quest, não se abre | certo |
| A legenda do Oeste (BG0600) aparece inteira | certo |
| As Montanhas Fronteiriças (AR5200) a cerca de 84 h | certo |
| O S3D-ESTADO original mostra o aviso do mapa antigo | certo |

**O log:**
- `INFAI-WMS mapa-antigo | 298 areas | esperado 297 | nada escrito`
- `INFAI-WMS ok | bits 0 | legendas 211`

O "bits 0" é o esperado: a cópia migrada já traz os bits.

## O que fica

- **A fatia 3b:** as ligações das ilhas sem estrada, com milhas canônicas curadas (D5). IW1000 e ID1000 não entram, porque ficam sob o PoF. Também fica para a 3b reavaliar as horas das ligações do PoF com as posições novas.
- **A cópia `S3D-ESTADO-MAPA330D86`:** só sai do laboratório com a autorização do mantenedor.

## Dados do jogo

Nada do jogo foi para o repositório. O mapa gerado, o original e o estado do módulo ficam em `~/.infinity-ai/` e na VM.
