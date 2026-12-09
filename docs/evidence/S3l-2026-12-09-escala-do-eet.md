# Evidência S3l: a escala do EET até Amn (CR-2026-049) (2026-12-09)

**Gate:** as horas de Baldur's Gate e de Beregost até Athkatla ficam na escala do cânone, sem mudar as viagens de dentro do BG1/EET e do SoD.

**Resultado: aprovado pelo mantenedor no jogo.**

**Quem executou:**
- **Claude Code**, com o jogo fechado:
  - levantou as horas;
  - buscou as distâncias nos livros;
  - escreveu a CR;
  - gerou e instalou o mapa;
  - migrou uma cópia do S3D-ESTADO.
- **O mantenedor** aprovou as 4 mudanças, carregou a cópia e conferiu as horas no mapa.

## O levantamento

- **As horas de hoje:**

  | Trecho | Horas | De onde |
  |---|---|---|
  | Baldur's Gate → Beregost | 20 a 24 h | EET |
  | Beregost → Nashkel | 16 h | EET |
  | Nashkel → Athkatla | 32 h | EET |
  | Baldur's Gate → Athkatla, pelo EET | 72 h | EET |
  | Baldur's Gate → Athkatla, direto | 152 h na ida, 140 h na volta | PoF |

- **O cânone:**
  - *Forgotten Realms Campaign Setting*, caixa de 1993, PDF p. 128: Amn fica 200 milhas ao sul de Beregost, pela Estrada do Comércio. A 0,365 h por milha, isso dá 73 h.
  - O pôster da mesma caixa, PDF p. 331–332, medido na escala da âncora (Águas Profundas → Baldur's Gate = 140 h):
    - Baldur's Gate → Athkatla: 89 h;
    - Beregost → Athkatla: 54 h;
    - Baldur's Gate → Castelo Lança-de-dragão: 71 h, contra as 80 h do SoD.

## A decisão do mantenedor (2026-12-08)

Aprovadas as 4 mudanças da CR-2026-049:
- Nashkel ↔ Athkatla: 56 h;
- Baldur's Gate do PoF ↔ Athkatla: 96 h;
- Easthaven ↔ Athkatla: 456 h;
- Docas de Targos ↔ Athkatla: 448 h.

As horas de dentro do BG1/EET e do SoD ficam como estão.

## A instalação

| Arquivo | Hash |
|---|---|
| Correções (`correcoes-mapa.v1.json`) | `286f48f51726` |
| Mapa gerado (`override\worldmap.wmp`) | `ae4a2da8a6df` |

- **O mapa gerado:** 297 áreas e 16 horas revistas (as 4 da CR-2026-047, das quais 2 foram recalculadas, mais as 10 da CR-2026-048 e as 2 novas desta CR). No arquivo, Nashkel ↔ Athkatla ficou com 56 h e Baldur's Gate do PoF ↔ Athkatla com 96 h, nos dois sentidos.
- **A cópia migrada:** `000000057-S3D-ESTADO-MAPAE33061`. O S3D-ESTADO original não foi tocado.

## A prova no jogo

Com a cópia `MAPAE33061`, o mantenedor viu todas as horas como o previsto:

| De | Para | Esperado |
|---|---|---|
| Beregost | Athkatla | 72 h (antes 48 h) |
| Beregost | Encontro Comercial | 88 h |
| Beregost | Baldur's Gate | 20 h, sem mudança |
| Águas Profundas | Athkatla | perto de 236 h (antes 300 h, na S3k) |
| Águas Profundas | Baldur's Gate | 140 h, sem mudança |
| Águas Profundas | Castelo das Colinas Esquecidas | 60 h, sem mudança |
