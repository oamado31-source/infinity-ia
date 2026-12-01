# CR-2026-038 — A fala não repete as instruções do fato

**Estado:** APROVADA (mantenedor, 2026-11-28: "Aprovar como proposta", D1 e D2 na opção recomendada).

**Origem:** a montagem da quest "Os Reféns da Estrela de Waukeen" (SPEC-013, fase 3), e o achado já anotado na evidência S2o.
- Com um fato de quest longo, o modelo local repetia o fato palavra por palavra, com as instruções.
- **Exemplos:** Doran disse "Você quer que o grupo traga os reféns… Pergunte se o grupo aceita.", e Tobin disse "Diga que leva o grupo até lá…".
- Duas redações diferentes da oferta não resolveram.
- Na bateria anterior, nenhuma das 210 falas tinha o eco: ele é dos fatos longos.

**Relaciona-se com:** SPEC-011, SPEC-013 (§3, o fato como fala direta), ADR-0121 (checagens da fala), CR-2026-033 (fato "(agora)"), CR-2026-037.

## Mudança

**`instruction_echo`, em `src/infinity_ai/dialogue/validate.py`, chamada por `validate_reply`:**
- **Os sinais que contam como eco** (D1):
  - **"o grupo"** e variações ("ao grupo", "do grupo"…), quando o fato da quest usa essa forma: falando com o grupo, a pessoa diz "vocês";
  - **uma frase aberta por um verbo de instrução** que o fato da quest usa: "Diga", "Pergunte", "Conte", "Agradeça", "Avise", "Mostre", "Entregue"…
- **Sem fato de quest no turno,** nada é checado.
- **Com eco:** a fala volta ao modelo uma vez (`INSTRUCTION_ECHO:<sinais>`), com a dica "fale direto com o grupo, chamando-os de 'vocês', com as suas próprias palavras…".
- **Se a nova tentativa também ecoar** (D2), a fala sai pela reserva de sempre, como nas outras checagens.

## Verificação

- **`tests/test_instruction_echo.py`:**
  - a oferta copiada é pega, com a dica;
  - o verbo de instrução no começo da frase é pego;
  - a fala natural passa, e "um grupo de piratas" também;
  - sem fato de quest, nada é checado;
  - um verbo que o fato não usa passa.
- **Bateria, oferta de Doran** (20 rodadas, modelo local):
  - nenhuma fala final com eco;
  - a checagem corrigiu de 8 a 12 falas na segunda tentativa;
  - 2 falas saíram pela reserva.
- **Bateria inteira:** a checagem só disparou nas falas da quest dos reféns, sem nenhuma recusa nos outros 70 casos.
- **No jogo:** junto do teste da quest dos reféns.

**Limite conhecido:**
- a cópia em segunda pessoa sem esses sinais ("Você precisa de gente…") não é pega;
- por isso o fato da oferta mantém "o grupo" e "Pergunte se", que a checagem reconhece.

## Rollback

Reverter o PR: a fala com as instruções do fato volta a passar.
