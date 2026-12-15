# CR-2026-053: a traição, os aliados e quem chega lutando (ADR-0160, CR-2026-051)

Estado: aprovada pelo mantenedor em 2026-12-14 ("As duas"); provada no jogo em 2026-12-15 ("Testado e aprovado"): a traição lida às 01:04:02, os assassinos contados às :05 e criados às :08, sem `SET_HOSTILE` do Helmuth; aliados contra o Helmuth, carta e símbolo de Helm aprovados.

Baseline: ADR-0160 e CR-2026-051 no ramo `spec013-pecas-3-a-5` (PR #134).

## Motivo

**No teste do posto de 2026-12-14 (ramo `br-370c51e14cdc`, já com a CR-2026-051 e a CR-2026-052):**
- o Helmuth ficou hostil na hora, pelo `Enemy()` da própria resposta;
- os assassinos chegaram já hostis, mas uns 30 s depois da escolha;
- o Garret e uma sentinela ficaram parados até os assassinos chegarem.

**Os 30 s, pelo log do serviço:**

| Hora (UTC) | O que o serviço fez |
|---|---|
| 23:49:34 | leu a traição |
| 23:49:38 a :44 | pediu `SET_HOSTILE` do Helmuth, que já estava hostil |
| 23:49:49 a :51 | pediu as magias do Helmuth |
| 23:49:57 a :59 | contou o Helmuth (vigia da derrota) |
| 23:50:02 a :11 | contou e criou os assassinos |

**Os aliados parados:** o Garret e as sentinelas são aliados nossos (EA 4) com `WTASIGHT`, e esse script só ataca o inimigo mais próximo que estiver vendo, quando não tem outra ação na fila. O Helmuth estava a uns 440 px do Garret e a uns 570 px da sentinela da esquerda. Só a sentinela mais próxima, a uns 360 px, lutou. Isso é inferência pelas distâncias e pelo script, não foi observado no jogo.

## Mudança

**1. O serviço não repete o que o diálogo já fez** (`src/infinity_ai/quests/presence.py`)
- `turned_by_its_dialogue`: a presença tem uma cópia só, o ponto de hostilidade é um passo, e todas as respostas que fazem esse passo estão na árvore dela. Nesse caso, a CR-2026-051 já compilou o `Enemy()` nessa resposta.
- Com o passo feito, a presença conta como hostil, e o serviço não pede `SET_HOSTILE`. Se outra árvore também faz o passo, o pedido continua.

**2. Quem chega lutando passa na frente** (`decide`)
- Depois das falhas, da corrida do vigia e de `HOSTILE`, vem a contagem e a entrada de quem aparece no seu ponto lutando (`is_urgent`).
- Só depois vêm as magias, o vigia e o ataque aos reféns de quem já está na área.

**3. Os aliados vão contra quem virou** (`tools/eeex-probe/M_INFAIA.lua`)
- Na vigia dos grupos que lutam, quando um do grupo está hostil, cada aliado nosso da área recebe `Attack("<nome do grupo>")`, uma vez por grupo, por load ou por entrada na área. Isso vale tanto para quem virou provocado quanto pelo diálogo ou pelo serviço.
- "Aliado nosso" é uma criatura viva, com nome de script `INFAI_*` e EA 4 (ALLY). As do jogo nunca recebem a ordem.
- A ordem usa o mesmo modelo fixo de `Attack` da ADR-0152, e o teste estático continua com um só. Depois da ordem, o `WTASIGHT` deles segue.

Isso amplia a D2 da ADR-0160 (o aliado lutando sozinho com `WTASIGHT`): ele recebe uma ordem só, quando um grupo nosso vira, e o resto continua com o script dele.

## Testes

- `tests/test_combat.py`:
  - quem virou pelo próprio diálogo recebe só `CAST`, sem `HOSTILE`;
  - com outra árvore que faz o passo, ou com duas cópias, o `HOSTILE` continua;
  - quem chega lutando é contado antes das magias de quem já está lá.
- `tests/test_actions.py`: o aliado nosso recebe `Attack` uma vez. O aliado do jogo e o neutro nosso não recebem.

## Verificação

- a suíte completa, `check_public_files` e `check_historical_adrs`;
- **no jogo:** na traição, o Garret e as duas sentinelas vão contra o Helmuth na hora. Os assassinos chegam em uns 10 s, já hostis e lançando a Escuridão.
