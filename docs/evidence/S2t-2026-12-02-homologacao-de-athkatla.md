# Evidência S2t — A homologação das nove áreas de Athkatla (2026-12-02)

**Gate:** P4.4 da SPEC-015 (CR-2026-043, D3; ADR-0156). Laboratório single-player.
**Resultado:** **aprovado.** As nove subáreas do piloto de Athkatla ficam homologadas na build `sha256:c16d44dc341e99b3…`. Athkatla passa a ACTIVE (9 de 9), e Amn fica colorida no mapa-múndi com dados reais.

**Executado por:** mantenedor, no jogo (cópia `BG2EE-P1`), e Claude Code, que conferiu pelo save e pelo log.
**Registro:** `knowledge/geography/1369-DR/athkatla-homologacoes.v1.json`, com um registro por subárea: impressão da build, data, hash do ARE, conferências e esta evidência.

## Como foi feito

1. O mantenedor percorreu a pé as nove áreas, pelas saídas entre os distritos. Em cada uma conferiu que ela carrega sem erro, que o cenário aparece inteiro e que uma transição de saída e volta funciona. Depois salvou no slot `000000046-P44-ATHKATLA`.
2. Claude Code leu o `BALDUR.SAV` desse save e do save anterior (`000000045-T1-ATLAS`), as áreas guardadas e o `WORLDMAP.wmp`. Leu também o `InfinityLoader.log`.

| Área | Subárea | No save P44 | Entrou nesta sessão | Mapa regional (antes → depois) |
|---|---|---|---|---|
| AR0020 | Portões da Cidade | sim | sim | 7 → 15 |
| AR0300 | Docas | sim | já estava | 15 → 15 |
| AR0400 | Favelas | sim | já estava | 15 → 15 |
| AR0406 | Coroa de Cobre (interior) | sim | já estava | fora do mapa |
| AR0500 | Distrito da Ponte | sim | sim | 3 → 15 |
| AR0700 | Passeio de Waukeen | sim | sim | 15 → 15 |
| AR0800 | Cemitério | sim | sim | 3 → 15 |
| AR0900 | Distrito do Templo | sim | sim | 3 → 15 |
| AR1000 | Distrito do Governo | sim | sim | 3 → 15 |

No `WORLDMAP.wmp`, 15 quer dizer visível, alcançável e visitada. O 7 de AR0020 no save anterior veio de um teste da P3, feito nesse save descartável.

O log do jogo não registrou nenhum erro de script, de Lua ou de arquivo durante a rodada, fora a música ausente de sempre.

## O que passou a valer

| Saída | Resultado | Revisão |
|---|---|---|
| Estado técnico (schema v2) | 9 de 9 subáreas ACTIVE; Athkatla ACTIVE | `sha256:241619bb…` |
| Vista do mapa-múndi | Amn ACTIVE (colorida); Tethyr, Costa da Espada, Norte e Cormyr PLANNED (cinza) | `sha256:36040e95…` |
| Arquivos da tela no laboratório | Trocados com o jogo fechado: os dados de teste (Amn PARTIAL) saíram e entraram os reais (Amn ACTIVE). O `INFAIMUN.lua` real tem SHA-256 `14abb890355c`; o fundo e o menu não mudaram. | — |

**Amn é ACTIVE em relação ao escopo declarado.** Por enquanto, o escopo de Amn é só Athkatla, com as nove subáreas do piloto (SPEC-015 §6). Trademeet, as Colinas de Umar e as outras áreas de Amn ainda não foram declaradas nem vinculadas. Quando entrarem, Amn volta a ser PARTIAL até a homologação delas.

## Verificação

- Teste novo: o arquivo de homologações traz exatamente as nove subáreas do piloto, cada uma com a impressão da build e esta evidência.
- A suíte passa com Lua.
- Nenhum dado do jogo no repositório: o arquivo de homologações guarda só IDs, nomes de recurso e hashes. Os saves e as capturas ficam no laboratório.
