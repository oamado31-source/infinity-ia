# Evidência S3k: as horas do PoF, a regra da maior hora (CR-2026-048) (2026-12-08)

**Gate:** sem ligações repetidas do PoF no mapa gerado e sem atalhos do PoF mais curtos que a outra direção do mesmo par.

**Resultado: aprovado pelo mantenedor no jogo**, na segunda leitura. A primeira saiu de uma cópia anterior do save (abaixo).

**Executado por:**
- **Claude Code**, com o jogo fechado:
  - levantou as ligações;
  - escreveu a CR;
  - gerou e instalou o mapa;
  - migrou uma cópia do S3D-ESTADO;
  - conferiu o mapa dentro dos saves.
- **O mantenedor:** aprovou a regra, carregou a cópia, viajou de Beregost a Águas Profundas e leu as horas.

## O levantamento

- **Ligações repetidas do PoF**, com horas diferentes para o mesmo destino: Cidade dos Sacerdotes → Athkatla (24 h e 160 h), Floresta (PF0061) → Athkatla (160 h e 180 h) e Montanhas do Pôr do Sol (PF8100) → Baldur's Gate (8 h e 180 h).
  - Na S3i, o motor mostrou Águas Profundas a Athkatla em 300 h, pelo registro de 160 h.
  - Testei três modelos de escolha: o menor registro, o primeiro e o último, nas 24 ordens possíveis das quatro direções. Nenhum reproduz as 300 h.
- **Pares assimétricos:** 34 dos 148 pares do PoF têm horas diferentes na ida e na volta. Em 9 deles, uma é 1,5 vez a outra ou mais.
- **A escala do mapa não serve:** a proporção entre horas e pontos do mapa vai de 0,04 a 0,26, porque o mapa do BP-BGT não é em escala e tem recortes. Os lugares do PoF não têm milhas no cânone.
- **Kuldahar:** as horas vêm do mapa do IWD1 no BP-BGT (`map_mods_links.tbl`, que guarda horas/4). Os livros lidos não dão milhas para elas. Ficam como estão.

## A decisão do mantenedor (2026-12-08)

**A regra da maior hora:** quando um par do PoF tem duas horas diferentes, seja por registro repetido ou por ida e volta, e uma é 1,5 vez a outra ou mais, as duas direções ficam com a maior. São 10 pares, contando o Desfiladeiro (PF0066) → Águas Profundas, que vai de 24 h a 100 h. A tabela está na CR-2026-048.

## A instalação

| Arquivo | Hash |
|---|---|
| Correções (`correcoes-mapa.v1.json`) | `abe225a24a2a` |
| Mapa gerado (`override\worldmap.wmp`) | `02ef92d3ad2f` |

- **O mapa gerado:** 297 áreas, 2657 ligações e 14 horas revistas (as 4 da CR-2026-047 mais as 10 desta CR). As únicas ligações repetidas com horas diferentes que sobram são do BG1 e do SoD.
- **A cópia migrada:** `000000057-S3D-ESTADO-MAPAA45804`. O S3D-ESTADO original não foi tocado.
- **A conferência dentro do save:** baixei o save da cópia e li as ligações dele. Águas Profundas → Castelo das Colinas Esquecidas dá 60 h, e as duas ligações da Cidade dos Sacerdotes a Athkatla dão 160 h.

## A prova no jogo

| Leitura | Resultado |
|---|---|
| Primeira, em Águas Profundas | Castelo das Colinas Esquecidas a 12 h, Desfiladeiro a 100 h, Athkatla (Templo) a 300 h e Baldur's Gate a 140 h (prints). São as horas do mapa antigo |
| A causa | A gravação automática feita na prova (22h12) tinha o mapa antigo, com o Castelo a 12 h. O jogo estava rodando uma cópia anterior do save, e não a `MAPAA45804` |
| Segunda, com a `MAPAA45804` | As horas bateram com as previstas: Castelo das Colinas Esquecidas a 60 h, Desfiladeiro a 100 h, Baldur's Gate a 140 h e Athkatla dentro do previsto, entre 212 e 300 h |
| Beregost | Águas Profundas, Athkatla, Encontro Comercial e Cidade dos Sacerdotes como previsto |

**A lição:** cada save guarda o próprio mapa. A leitura só vale com a cópia migrada na hora, e baixar a gravação automática mostra qual mapa o jogo estava rodando.
