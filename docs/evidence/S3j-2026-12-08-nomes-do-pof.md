# Evidência S3j: os nomes das localidades do PoF (ADR-0158, bloco 5 dos nomes) (2026-12-08)

**Gate:** as localidades sem nome em pt-BR ganham legenda no mapa-múndi. Elas apareciam só como "(Desconhecida)".

**Resultado: aprovado pelo mantenedor no jogo**, depois do ajuste do bloco 5b.

**Executado por:**
- **Claude Code**, com o jogo fechado:
  - levantou os nomes no mod de origem;
  - gravou os nomes aprovados no arquivo local;
  - acrescentou as legendas ao `dialog.tlk`;
  - reinstalou o estado do mapa.
- **O mantenedor:** aprovou o bloco 5 e conferiu as legendas no jogo.

## De onde vêm os nomes

As áreas `PF*` são do **PoFQuestPack**, um mod russo traduzido para o inglês por máquina. A tabela de áreas do mod (`Worldmap\areas.tbl`) liga cada área a uma frase da tradução (`worldmap.tra`). A tradução separa as linhas do nome com `###`.

- **Os nomes cortados no mapa** ("Council of", "The") vieram só da primeira linha. Os nomes completos são "Council of Mages" e "The frozen plain".
- **A tradução para o pt-BR** partiu do russo original, seguindo a regra dos nomes da S3d: nome próprio de uma palavra fica como está, e nome descritivo é traduzido. Nenhum desses lugares tem nome nos livros de Faerûn, porque são criações do mod.
- **Os arquivos do mod** ficaram no laboratório e foram lidos em memória (REQ-CANON-004). A evidência cita só os nomes dos lugares, como referência da tradução.

## As decisões do mantenedor (2026-12-08)

**A mudança de decisão:** na curadoria de 2026-12-07, os nomes genéricos ("Village", "Farm") tinham ficado sem legenda. O bloco 5 muda isso: eles recebem o nome do mod, porque sem nome o jogador não tinha pista do que era cada ícone.

| Área | No mod (inglês / russo) | Nome pt-BR |
|---|---|---|
| PF0080 | Silwaned / Силуванед | Silwaned |
| PF0034 | Council of Mages / Совет магов | Conselho dos Magos |
| PF0084 | The frozen plain / Замерзшая равнина | Planície Gelada |
| PF0029 | Priests City / Город священников | Cidade dos Sacerdotes |
| PF0007 | Witch's Strength / Сила ведьмы | Poder da Bruxa |
| PF0016 | Pass / Проход | Passagem |
| PF0066 | Pass / Перевал | Desfiladeiro |
| PF0054 | Shelter / Укрытие | Abrigo |
| PF0053 | Cult / Культ | Culto |
| PF0060 | Mountains / Горы | Montanhas |
| PF0061 | Forest / Лес | Floresta |
| PF0033, PF0133, PF0059, PF0065 | Village / Деревня | Aldeia |
| PF0070, PF0079 | Farm / Ферма | Fazenda |

- **Ficam sem legenda:** a BG1500 e a OH1000, que não têm nome nem no jogo nem no mod.
- **Os nomes repetidos ficam:** a legenda só aparece com o cursor, então não confunde.
- **Três áreas não recebem legenda:** PF0018, PF0680 e PF0A80 passaram a lugar de quest na S3i, e lugar de quest não leva legenda.

## O bloco 5b: dois nomes repetidos da curadoria de 2026-12-07

Na primeira conferência, o mantenedor achou dois pares de ícones vizinhos com o mesmo nome. Os dois pares vinham da curadoria de 2026-12-07. O bloco 5b foi aprovado no mesmo dia.

| Área | Antes | Depois | Por quê |
|---|---|---|---|
| PF0072 | Porto Calim | **Deserto de Calim: Oeste** | No mod, "Kalim" é o deserto ao norte de Calimshan, onde acontece a quest do artefato. Não é Porto Calim, como fora inferido. O nome "Deserto de Calim" é o da edição brasileira do *Forgotten Realms d20, Cenário de Campanha* |
| PF0073 | Porto Calim | **Deserto de Calim: Leste** | A outra área do mesmo deserto, 2 h a leste. Segue o padrão de "Baldur's Gate: Leste" |
| PF0077 | Floresta de Tethir | **Floresta de Tethir do Sul** | É o mesmo lugar da AR4000 (`same_place`), que já tinha esse nome. A AR2600, a floresta do BG2, continua "Floresta de Tethir". "Tethir", com *i*, é a grafia oficial do jogo e a do cânone para a floresta |

## A instalação

| Arquivo | Hash |
|---|---|
| `dialog.tlk` antes | `4e9b08f058f5` |
| `dialog.tlk` depois do bloco 5 (28 frases novas, conferido) | `242215b5902d` |
| `dialog.tlk` depois do bloco 5b (4 frases novas, conferido) | `a264f2768e94` |
| `override\INFAIWMS.lua` | `b9330edc9878` |

- **O resultado:** 204 localidades e travessias com legenda e 2 sem legenda por decisão. Nenhuma ficou sem nome por falta de curadoria.
- **Os nomes:** ficam no arquivo local `world-label-names.json`, como os outros. O repositório guarda só a decisão.

## A prova no jogo

O mantenedor carregou a cópia `000000057-S3D-ESTADO-MAPAA71E12` e passou o cursor sobre os ícones.

| Ponto | Resultado |
|---|---|
| Silwaned, a leste de Secomber | "Silwaned (Desconhecida)" (print) |
| A Aldeia junto da Ponte Boareskyr | "Aldeia (Desconhecida)" (print) |
| Primeira conferência | Dois pares de ícones vizinhos com o mesmo nome: "Porto Calim" e "Floresta de Tethir" (prints). Corrigidos no bloco 5b |
| Depois do bloco 5b | Os dois desertos, a Floresta de Tethir do Sul e as outras localidades do bloco 5 conferidos: **todos certos** |
