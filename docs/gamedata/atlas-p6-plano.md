# SPEC-015 — P6: viagem entre regiões

**Estado:** APROVADA pelo mantenedor em 2026-12-02, com D1 a D4 na opção recomendada (§3). P6.1 concluída em 2026-12-02 (S2v): o motor faz a ida e a volta, e cada mapa regional guarda o seu estado no save. P6.2 concluída em 2026-12-03 (S2w): entrada do Tethyr nas Montanhas Fronteiriças (AR5200); a chegada exige acender a área e corrigir a posição da tela do mapa regional. P6.3 e P6.4 concluídas em 2026-12-03 (S2x): a viagem é do próprio jogo, em dois trechos pela Torre do Vigia, sem escrita no motor (ADR-0157). P6 concluída.
**Baseline:** P4.5 concluída (S2u). Main `e2b4617`. CR-2026-044.
**Gate:** G6, a prova no motor com save/load (plano da SPEC-015, P6).
**Requisitos:** REQ-WORLD-017, 018, 021, 022 e 024.

## 1. Objetivo

O grupo sai de uma região e chega a outra pelo mapa-múndi.

- **Primeira viagem real:** Amn ↔ Tethyr, a ida e a volta.
- **Mapa regional do Tethyr:** é o do próprio jogo, o `WORLDM25` do ToB.
- **Como funciona:**
  1. No mapa-múndi, o jogador clica numa região colorida que não é a atual.
  2. O jogo pede confirmação, que mostra o destino e a duração.
  3. Passa o tempo da rota.
  4. O mapa regional passa a ser o da região de destino.
  5. O grupo chega à área de entrada homologada dessa região.

Fora da P6:
- outras regiões;
- encontros aleatórios na estrada;
- custo da viagem;
- multiplayer (REQ-WORLD-024, ADR-0113).

## 2. O que já existe

| Peça | Estado |
|---|---|
| Mapa-múndi | Uma tela própria (P4.3r). Amn está colorida e o Tethyr em cinza. O clique numa região colorida abre o mapa da região onde o grupo está; o clique em cinza é recusado. |
| Mapas regionais da build | `WORLDMAP` (Amn, 32 áreas) e `WORLDM25` (Tethyr do ToB, 13 áreas: AR3000, AR4000, AR5000, AR5200, AR5202, AR5203, AR5500, AR6000, AR6100, AR6300, AR6400, OH4200 e OH6400). |
| Cânone do Tethyr | `region:tethyr` existe no cânone e no mapa-múndi, como PLANNED. Nenhuma localidade do Tethyr está curada com área do jogo. |
| Passagem entre áreas | `LeaveAreaLUA` já leva o grupo no `M_INFAIA.lua`, mas a ADR-0146 só permite passagem de ou para área nossa. A passagem entre duas áreas do jogo precisa de decisão nova (§5). |
| Achado da P4.5 | O mapa regional aberto pelo botão do mapa da área só serve para olhar. Para viajar, é preciso abri-lo pela saída de uma área. |

## 3. Decisões do mantenedor (2026-12-02)

| | Decisão | Escolha |
|---|---|---|
| D1 | A segunda região | **O Tethyr do ToB**, com o mapa regional `WORLDM25` do jogo. A entrada é uma área que funcione fora da história do ToB. A prova do motor vem primeiro, num save descartável. |
| D2 | Duração da viagem | **Só com fonte.** Cada rota tem a duração tirada de uma fonte, como as distâncias de Lands of Intrigue. Sem fonte, a rota não fica disponível (REQ-WORLD-017). |
| D3 | Quando viajar | **Quando o jogo deixa.** Só com o mapa regional aberto pela saída de uma área, e assim a viagem herda as travas do jogo: capítulos, combate e cenas. Aberto pelo botão, o mapa-múndi só serve para consultar. |
| D4 | A primeira chegada a uma região (ADR-0156 §3) | **O modelo do jogo.** O atlas não mexe nos pontos do mapa regional. Os que o jogo já traz visíveis continuam visíveis, e a área de entrada acende quando o grupo a visita. |

## 4. Incrementos

### P6.1 — Prova no motor (laboratório, save descartável, sem homologação)

O probe de laboratório volta ao override só durante a prova e sai no fim, como na P3 e na P4.5. Cada teste tem pedido próprio e resposta no log.

| Teste | O que prova |
|---|---|
| T0 (só leitura) | Que a build tem as ações necessárias: trocar o mapa regional (`SetWorldmap`), passar o tempo (`AdvanceTime`) e levar o grupo (`LeaveAreaLUA`), lidas do `ACTION.IDS` da build. Que o módulo sabe qual mapa regional está ativo e se o mapa foi aberto para viajar ou só para olhar. |
| T1 | A troca do mapa regional de Amn para o do Tethyr e de volta, em memória. Em cada troca, a tela do mapa regional e o botão do mapa-múndi continuam certos. |
| T2 | A ida: troca de mapa, passagem de tempo e chegada a uma área do Tethyr. O grupo inteiro chega, sem erro no log. |
| T3 | Save e load depois da ida: o mapa regional ativo, a área, o tempo e os pontos do mapa de Amn continuam coerentes (REQ-WORLD-022). |
| T4 | A volta a Amn: os pontos que a campanha já tinha revelado em Amn (os 15 de Athkatla e das quatro áreas da P4.5) continuam como estavam. |

Evidência S2v. Se a troca de mapa perder os pontos de Amn (T3 ou T4), a P6 para e volta ao mantenedor com as alternativas.

### P6.2 — Curadoria do Tethyr

- **Cânone:** entradas para as localidades do Tethyr que têm área no `WORLDM25`, com fonte (Lands of Intrigue, Livro Três).
- **Manifesto:** `knowledge/geography/1369-DR/tethyr.v1.json`, como o de Amn, com o `WORLDM25` como mapa da região.
- **Área de entrada:**
  - Os scripts de cada candidata são auditados.
  - Fica só a que não inicia nem altera quests do ToB (REQ-WORLD-021) e que carrega fora da história do ToB.
  - Se nenhuma servir, a P6 volta ao mantenedor (ver §6).
- **Coleta e homologação:** coleta, vínculos e homologação no jogo da área de entrada (evidência S2w). Com isso, o Tethyr fica colorido no mapa-múndi.

### P6.3 — O contrato da viagem e o módulo

- **Manifesto de rotas** `knowledge/geography/1369-DR/rotas.v1.json` e schema `infinity-ai.world-routes.v1`. Cada rota declara:
  - origem e destino (regiões);
  - meio, por exemplo a estrada;
  - duração com a fonte;
  - a subárea e o ponto de chegada;
  - restrições.
- **Validação** (testada sem jogo):
  - o destino precisa estar ACTIVE ou PARTIAL;
  - a chegada precisa ser uma subárea homologada na build;
  - a duração precisa ter fonte;
  - a rota de volta precisa existir.
- **Estado do atlas:** passa a dizer, por região, qual mapa regional ela usa e quais rotas saem dela.
- **No `M_INFAIA.lua`, na tela do mapa-múndi:**
  1. o clique numa região colorida que não é a atual mostra a confirmação, com destino e duração;
  2. ao confirmar, roda a sequência provada na P6.1;
  3. o clique é recusado, com o motivo, quando o mapa foi aberto só para olhar, quando não há rota ou quando o jogo não deixa viajar.
- **Plano de rotas:** é instalado como os outros arquivos da tela e validado pelo gateway.

### P6.4 — A viagem homologada no jogo

- **Percurso:** o mantenedor faz Amn → Tethyr → Amn pelo mapa-múndi, com save e load nas duas pontas.
- **Conferência:** Claude Code confere pelo save e pelo log, como na S2t e na S2u.
- **Evidência:** S2x.

## 5. Decisão de arquitetura nova

**Revisto na P6.3 (2026-12-03).** A ideia inicial era uma ADR-0157 com exceção à ADR-0146, para levar o grupo entre duas áreas do jogo por `LeaveAreaLUA`. Os testes mostraram que, assim, o jogo não atualiza onde o grupo está no mapa regional (S2x).

A ADR-0157 aprovada usa a viagem do próprio jogo, em dois trechos, pela Torre do Vigia. Com isso:
- a ADR-0146 continua inteira;
- não há nenhuma escrita no motor.

## 6. Riscos

| Risco | Mitigação |
|---|---|
| As áreas do ToB têm scripts presos à história do ToB, como o cerco de Saradush e o templo de Bhaal. | A entrada é escolhida pela auditoria de scripts (P6.2). Se nenhuma servir, o caminho alternativo é uma área nossa como entrada, no modelo da ADR-0146, e volta ao mantenedor. |
| A troca do mapa regional pode recarregar o mapa de Amn do zero e perder os pontos revelados. | T3 e T4 da P6.1 provam isso antes de qualquer código de produto. |
| Viajar num momento em que a história não permite, como um capítulo preso ou uma cena. | D3: só viaja quando o jogo deixa, com o mapa aberto pela saída de uma área. |
| O tempo passa sem fonte. | D2: sem fonte, não há rota. |
| A build muda. | Rotas e homologações ficam presas à impressão da build. |

## 7. Aceite

- P6.1 a P6.4 com testes sintéticos e evidência no jogo (S2v, S2w e S2x).
- A ida e a volta Amn ↔ Tethyr funcionam com save e load.
- Os pontos de Amn ficam intactos.
- Nenhum dado do jogo vai para o repositório.

Esta CR não autoriza:
- escrever o WMP da instalação;
- importar mapas ou áreas de outros jogos;
- abrir viagem para região PLANNED;
- declarar multiplayer.
