# CR-2026-051: a traição sem atraso (ADR-0153, ADR-0160)

Estado: aprovada pelo mantenedor em 2026-12-14 ("As duas"); provada no jogo em 2026-12-15, junto com a CR-2026-053 ("Testado e aprovado").

Baseline: ADR-0160 no ramo `spec013-pecas-3-a-5` (PR #134, `da01ce5`).

## Motivo

**No teste do posto, em 2026-12-14, a traição do Helmuth demorou a virar luta:**
- o mantenedor escolheu "Às Armas", e o Helmuth continuou neutro por um tempo;
- os assassinos só chegaram uns 30 s depois que o serviço leu a escolha.

**O log do serviço mostra por quê:**

| Hora (UTC) | O serviço |
|---|---|
| 16:56:42 | lê a variável da traição no save |
| 16:56:46 → 16:56:52 | Helmuth hostil (`SET_HOSTILE`, confirmado) |
| 16:56:57 → 16:56:59 | Helmuth lança as magias (`CAST`) |
| 16:57:10 → 16:57:12 | conta os assassinos (`COUNT`) |
| 16:57:12 → 16:57:18 | cria os assassinos (`SPAWN_CREATURE`) |
| 16:57:19 → 16:57:25 | assassinos hostis (`SET_HOSTILE`) |
| 16:57:30 → 16:57:32 | assassinos lançam a Escuridão (`CAST`) |

- **A causa:** o serviço só vê a escolha na volta seguinte do ciclo, e cada ordem é uma viagem separada à VM, de 3 a 6 s com a confirmação.

## Diff

### 1. O diálogo torna o próprio falante hostil (ADR-0153)

- **O que muda:** a resposta que cumpre o passo em que a presença do falante fica hostil (`hostile_from`) grava a variável do passo e executa `Enemy()`. O efeito vale na hora, pelo próprio jogo.
- **A lista fechada de linhas do DLG ganha só `Enemy()`, sem alvo:**
  - a ação vale para o dono do diálogo;
  - os nossos DLG só são ligados às nossas criaturas (IA\*), então ela nunca alcança uma criatura do jogo;
  - `Enemy(Player1)` e qualquer outra forma continuam recusadas.
- **Quando vale:** só quando a presença do falante tem uma cópia e o mesmo arquivo de criatura (`build_quest_dialogs.py`).
- **O serviço:** o `SET_HOSTILE` dele continua e confirma a hostilidade (ADR-0142), sem nada a mudar.

### 2. A presença que entra no seu ponto hostil já nasce hostil e lança (ADR-0160)

- **O que muda:** o `SPAWN_CREATURE` pode levar, no mesmo pedido, duas coisas:
  - `value = 1`: `Enemy()` nas nossas com o nome;
  - `text`: as magias, no formato do `CAST`.
- **Quando o módulo executa:** na conta que confirma a criação, depois que as criaturas existem, primeiro o `Enemy()` e depois as magias.
- **Quando o planejador pede:** só quando a presença entra depois do seu ponto hostil, e as magias só quando o ponto delas também passou. Assim, os assassinos chegam numa viagem, em vez de três.
- **O registro:**
  - a confirmação da criação grava `made_hostile` e `cast`;
  - `status_of` e `_cast_done` contam com elas;
  - assim nada se repete depois.
- **Um aliado que lança desde o aceite** (`cast.at = ACCEPTED`), como o Garret, também recebe a magia na própria criação.
- **O que não muda:** uma presença que entra antes do seu ponto continua como antes, neutra até o ponto e com `SET_HOSTILE` e `CAST` separados.

## Verificação

- **Testes:**
  - `Enemy()` sai só na resposta do passo hostil, e `Enemy(Player1)` é recusada;
  - uma presença que entra no seu ponto pede só `COUNT` e `SPAWN_CREATURE` (com `value` 1 e as magias), e nada depois;
  - a que entra antes segue com `SET_HOSTILE` e `CAST`;
  - o módulo, com motor simulado, torna hostis as criadas e enfileira as magias na conta;
  - `value` e `text` continuam recusados em outras operações.
- **No jogo, no posto:**
  1. ao escolher "Às Armas", o Helmuth fica hostil na hora;
  2. os assassinos chegam já hostis e lançam a Escuridão logo ao nascer, poucos segundos depois.
