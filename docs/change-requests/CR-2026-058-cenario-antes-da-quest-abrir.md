# CR-2026-058: o cenário antes de a quest abrir (`before_open`)

Estado: APROVADA pelo mantenedor, 2026-12-19, antes da implementação. A conferência da quest 2 do Vale do Pôr do Sol, "A Erva de Corm Orp", pediu esta CR.

Baseline: CR-2026-057 no `main` (`81c1772`).

## Motivo

A CR-2026-057 fecha a quest que tem pré-requisito: até o pré-requisito se cumprir, nenhuma presença dela surge. Na quest 2, isso esvazia Corm Orp antes de a quest 1 terminar, por dois motivos:

- a cópia da área (`make_area`) apaga os atores da Gullykin original, então a IA0103 nasce sem ninguém;
- os 11 moradores e o mercador da vila são presenças da quest 2 (`from: START`, `until: NEVER`), e a trava os esconde junto com a Alliya, o Oswin e os inimigos.

O mantenedor decidiu que a vila tem os moradores desde o início. Antes de a quest abrir, só a matriarca e o ancião ficam escondidos.

## Mudança

1. **O campo `before_open`.**
   - Fica na presença: `"before_open": true`. É opcional, e o padrão é `false`.
   - Uma presença assim surge mesmo com a quest fechada. Todas as outras regras dela continuam: a área, a hora (`when`), as cópias e os pontos.
2. **Só para o cenário.** O carregador recusa a quest, e o verificador acusa `BEFORE_OPEN`, quando uma presença com `before_open`:
   - não vai de `START` a `NEVER`;
   - tem `hostile_from`, `lookout`, `assault` ou `cast`;
   - é refém (`fail.hostages`) ou tem passo de derrota. Este caso só o verificador acusa.
3. **O aviso.** Uma quest sem `requires` nunca fica fechada, então o `before_open` não muda nada nela, e o verificador avisa.
4. **O resto continua fechado.** Com a quest fechada, a oferta, os fatos, os passos, as passagens e o diálogo compilado seguem a CR-2026-057. O cenário não tem árvore da quest. A fala livre dele vem da curadoria do NPC, como antes.

## O que não muda

- Nenhuma ação nova no jogo: o cenário é criado pelo mesmo pedido de presença (ADR-0138).
- As quests sem `before_open` se comportam exatamente como antes.

## Provas

- `tests/test_cr058_scenery_before_open.py`:
  - o formato: o campo é opcional e só vale para o cenário;
  - o verificador: recusa o cenário refém ou com derrota, e avisa quando a quest não tem `requires`;
  - a trava: com a quest fechada, `decide` cria só o cenário, e a presença comum espera a quest abrir.
- No jogo, com a quest 2: Corm Orp com os moradores antes de a quest 1 terminar, sem a Alliya e sem o Oswin.
