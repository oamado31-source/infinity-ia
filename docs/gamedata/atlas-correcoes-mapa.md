# As correções do mapa de Faerûn (ADR-0158, fatia 3a)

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
| IW6000, Passo de Kuldahar do IWD2 | Sai de 1460,300 e vai para 1460,385, abaixo do ID2000 | Os dois ícones ficavam no mesmo ponto | Mantenedor, 2026-12-08 |
| IW6001, Kuldahar do IWD2 | Sai de 1600,255 e vai para 1500,180, a noroeste do ID2100 | Os dois ícones ficavam no mesmo ponto | Mantenedor, 2026-12-08 |

As coordenadas novas foram conferidas contra os ícones do `BPBGTMAP.bam`: nenhum ícone fica sobre outro.

## As regras

- **Lugares de quest fechados:** todo lugar de quest da classificação começa sem o bit 4 (alcançável). O mapa da build deixava 20 deles abertos. Quem abre cada um é a sua quest (ADR-0158, itens 7 e 8).
- **A ordem das áreas:** de baixo para cima no mapa, pela coordenada y, da maior para a menor. O motor desenha as áreas na ordem do índice, primeiro o ícone e depois a legenda. Assim, a legenda de cada área é desenhada depois dos ícones que ficam abaixo dela (S3e).
- **Um lugar, um ícone (`same_place`):** quando duas áreas são o mesmo lugar, fica no mapa a que tem as ligações. A outra continua no arquivo, para o mapa funcionar quando o grupo estiver dentro dela. Ela fica no mesmo ponto, sem os bits de estado e sem legenda. O módulo não escreve nada nela, e a migração dos saves a deixa escondida. Na prova S3f, a primeira versão deixava os dois ícones lado a lado, e o mantenedor viu duas Docas de Targos e dois Easthaven.
- **As legendas de base:** cada localidade com nome leva no próprio arquivo a legenda pt-BR do `dialog.tlk` do laboratório. Sem o módulo, o mapa já mostra os nomes.

## A migração dos saves

Um save com o mapa da build é migrado para uma cópia (ADR-0159). Passam para o mapa novo só os bits que a campanha mudou em relação ao mapa da build. Assim, um lugar de quest que a build deixava aberto não reabre, e um lugar que a campanha abriu continua aberto. As áreas escondidas sob outro ícone ficam com os bits do mapa gerado, mesmo que o save as tenha mostrado.

## O que fica para a fatia 3b

- **As ligações das 24 ilhas sem estrada:**
  - o Norte de Neverwinter, Luskan, Targos e Easthaven;
  - as áreas do Vale do Vento Gélido do IWD e do IWD2 (IW1000 e ID1000 não, porque ficam escondidas sob o PoF);
  - as Moonshae e as outras ilhas.

  As horas saem de milhas canônicas, com fonte e curadoria do mantenedor (D5).
- **As horas das ligações do PoF:** PF0025 e PF0047 continuam com as ligações do PoF até a Costa da Espada e Amn, e as horas delas precisam ser reavaliadas com as posições novas.
