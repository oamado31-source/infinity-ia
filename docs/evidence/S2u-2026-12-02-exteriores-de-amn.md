# Evidência S2u — Quatro exteriores novos de Amn homologados (2026-12-02)

**Gate:** P4.5 da SPEC-015 (curadoria de Amn, ADR-0156). Laboratório single-player.
**Resultado:** **aprovado.** Trademeet, Fortaleza de'Arnise, Colinas de Umar e Colinas Lança-de-vento ficam homologadas na build `sha256:c16d44dc341e99b3…`. As cinco localidades de Amn ficam ACTIVE, e Amn continua colorida no mapa-múndi com o escopo maior.

**Executado por:** o mantenedor, no jogo (cópia `BG2EE-P1`). Claude Code conferiu pelo save e pelo log.
**Registro:** `knowledge/geography/1369-DR/amn-homologacoes.v1.json`. Há um registro por subárea, com a impressão da build, a data, o hash do ARE, as conferências e esta evidência.

## O que mudou no cânone e na geografia

- Duas entradas novas no cânone, conferidas pelo mantenedor:
  - `region:umar-hills`: Lands of Intrigue (Livro Dois, p. 54), perfil de Mazzy no manual do BG2 e o jogo.
  - `region:windspear-hills`: só o jogo. Os livros consultados não descrevem as colinas, e o mantenedor decidiu que o jogo basta para SOURCE_CHECKED.
- `knowledge/geography/1369-DR/amn.v1.json` estende o piloto de Athkatla. Traz quatro localidades sob `region:amn`, cada uma com o exterior EXTERIOR: AR2000, AR1300, AR1100 e AR1200. Ao todo são 15 nós curados e 13 subáreas.
- O mapa-múndi ganhou as duas colinas (24 lugares). As Colinas de Umar ficam ao sul de Amn, conforme Lands of Intrigue. As Colinas Lança-de-vento ficam dentro de Amn, conforme o jogo.

## Coleta no laboratório

| Saída | Resultado |
|---|---|
| Registry | `ade4fc0f…`: 13 subáreas |
| Dependências | `1d064e2e…`: 13 vínculos candidatos |
| Páginas de textura | `a9a45dc3…`: 488 de 488. AR1100, AR1200 e AR1300 não têm versão noturna, o que é esperado. |
| Vínculos | `33a08725…`: 13 de 13 BOUND |

## Como foi feito

1. No save descartável P44-ATHKATLA, as quatro áreas estavam ocultas no mapa regional (valor 0). O probe de laboratório `M_INFAWM.lua` voltou ao override, instalado com o jogo fechado, só para esta rodada. Ele passou as quatro áreas para 7: visíveis e alcançáveis, sem marcar como visitadas. O log registrou `t45-rota END ok`.
2. O mantenedor viajou pelas saídas da área ao mapa regional, até cada uma das quatro. Em cada uma conferiu que ela carrega sem erro, que o cenário aparece inteiro e que uma transição de saída e volta funciona. Depois salvou no slot `000000000-P45-AMN`.
3. Claude Code leu o `BALDUR.SAV` desse save e do P44-ATHKATLA (as áreas guardadas e o `WORLDMAP.wmp`) e o `InfinityLoader.log`.
4. Com o jogo fechado, o probe saiu do override (`M_INFAWM.lua`, `INFAWM.menu` e `INFAWMRQ.lua`).

| Área | Subárea | No save P45 | Mapa regional (P44 → P45) |
|---|---|---|---|
| AR1100 | Colinas de Umar (exterior) | sim | 0 → 15 |
| AR1200 | Colinas Lança-de-vento (exterior) | sim | 0 → 15 |
| AR1300 | Fortaleza de'Arnise (exterior) | sim | 0 → 15 |
| AR2000 | Trademeet (exterior) | sim | 0 → 15 |

No `WORLDMAP.wmp`, 15 quer dizer visível, alcançável e visitada. As nove áreas de Athkatla continuam em 15.

A única outra mudança no mapa regional foi AR3000 (Torre do Vigia), de 7 para 15: o grupo passou por ela no caminho. Ela já estava revelada pelo próprio jogo antes desta rodada e não faz parte do atlas.

O log do jogo não registrou nenhum erro de script, de Lua ou de arquivo durante a rodada.

Achado: o mapa regional aberto pelo botão do mapa da área só serve para olhar. Para viajar, é preciso abri-lo pela saída de uma área. Esse é o comportamento normal do jogo, não do atlas.

## O que passou a valer

| Saída | Resultado | Revisão |
|---|---|---|
| Estado técnico | 13 de 13 subáreas ACTIVE; Athkatla, Trademeet, Fortaleza de'Arnise, Colinas de Umar e Colinas Lança-de-vento ACTIVE | `sha256:329d1a19…` |
| Vista do mapa-múndi | Amn ACTIVE (colorida); Tethyr, Costa da Espada, Norte e Cormyr PLANNED (cinza) | `sha256:f1ba3f9f…` |
| Arquivos da tela no laboratório | Trocados com o jogo fechado; o fundo ganhou as duas colinas. Os hashes SHA-256 abaixo estão abreviados. | — |

Arquivos trocados:

| Arquivo | SHA-256 |
|---|---|
| `INFAIMUN.MOS` | `a99005dfd9b5` |
| `INFAIMUN.lua` | `3d1bb78e22a1` |
| `INFAIMUN.menu` | `c3eacf91a194` |
| `INFAIMTT.MOS` | `88448cce2935` (não mudou) |

A ferramenta `build_atlas_state.py` aceita agora `--homologations` repetido, com um arquivo por curadoria. Os registros são lidos juntos, e uma mesma subárea homologada duas vezes é recusada.

## Verificação

- Testes novos:
  - as homologações de Amn trazem exatamente as quatro subáreas novas do manifesto de Amn;
  - os arquivos de homologação são lidos juntos e a duplicata é recusada.
- A suíte passa com Lua: 872 testes.
- Nenhum dado do jogo no repositório. O arquivo de homologações guarda só IDs, nomes de recurso e hashes; os saves ficam no laboratório.
