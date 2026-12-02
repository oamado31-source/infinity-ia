# Evidência S2v — A prova da viagem entre regiões no motor (2026-12-02)

**Gate:** P6.1 da SPEC-015 (CR-2026-044, plano em `docs/gamedata/atlas-p6-plano.md`). Laboratório single-player, saves descartáveis.
**Resultado:** **aprovado.** O BG2:EE consegue fazer a viagem entre regiões com ações do próprio jogo. A ida e a volta entre Amn e o mapa regional do Tethyr funcionam com passagem de tempo e save/load, sem perder nenhum ponto revelado em Amn. Nada foi homologado: a P6.1 só prova o motor.

**Executado por:** o mantenedor, no jogo (cópia `BG2EE-P1`), com o probe de laboratório `M_INFAWM.lua`; Claude Code mandou os pedidos e conferiu pelo log e pelos saves.
**Saves:**
- base: `000000000-P45-AMN`;
- depois da ida: `000000047-P61-TETHYR`;
- depois da volta: `000000048-P64-VOLTA`.

**Destino de teste:** a Torre do Vigia (AR3000). Ela carrega no SoA e também está no mapa do Tethyr. A área de entrada real do Tethyr fica para a P6.2.

## Resultados

| Teste | O que foi feito | Resultado |
|---|---|---|
| T0 (leitura da build) | `ACTION.IDS` lido da build | Existem `SetWorldmap(S:Worldmap*)` (367), `AdvanceTime(I:Time*GTIMES)` (353) e `LeaveAreaLUA` (110). `SetWorldmap` e `LeaveAreaLUA` estão no `INSTANT.IDS`. |
| T0 (no jogo) | Leitura do mapa ativo e vigia das aberturas do mapa regional | O nome do mapa ativo está em `m_cWorldMap.m_cResRef` (`WORLDMAP`). Aberto pela saída da área, o mapa dá `IsTravelButtonVisible() = true`. Aberto pelo botão, dá `false`. |
| T1 (ida em memória) | `SetWorldmap("WORLDM25")` | A troca não é imediata. Ela vale quando o mapa regional abre, ou quando o grupo muda de área. O mapa do Tethyr apareceu com as 13 áreas do jogo; a Torre do Vigia e a Floresta de Tethir vieram em 7. |
| T1 (volta em memória) | `SetWorldmap("WORLDMAP")` | Os 33 pontos de Amn ficaram idênticos aos do save P45-AMN. |
| T2 (ida) | `AdvanceTime(2400)`, depois `SetWorldmap("WORLDM25")` e `LeaveAreaLUA` para AR3000 (entrada Exit3000b) | Passaram 8 horas (o relógio interno andou 36075, a 4500 por hora). O mapa ativo virou o do Tethyr, e a Torre passou de 7 para 15. **Achado:** o `LeaveAreaLUA` dado ao líder levou só o líder. Os outros dois foram levados um a um num segundo pedido, e os três ficaram em AR3000. |
| T3 (save e load) | Save P61-TETHYR e load | O save guarda os dois mapas como arquivos separados (`WORLDMAP.wmp` e `WORLDM25.wmp`). Depois do load, o mapa ativo continua o do Tethyr. Os 33 pontos de Amn no save estão idênticos aos do P45. |
| T4 (volta) | `AdvanceTime(2400)`, depois `SetWorldmap("WORLDMAP")` e `LeaveAreaLUA` em **cada** membro para Trademeet (AR2000, entrada ExitNW) | Passaram 8 horas (o relógio andou 36030). Os três chegaram juntos, e o mapa ativo voltou a ser o de Amn. Os 33 pontos de Amn ficaram idênticos ao P45, na memória e no save P64-VOLTA. No mapa do Tethyr, a Torre continua em 15. |

O log do jogo não registrou nenhum erro de script, de Lua ou de arquivo durante a rodada.

## O que isso decide para a P6.3

1. **O jogo guarda o estado de cada mapa regional separado,** na memória e no save. A viagem não precisa guardar nem restaurar pontos: o atlas continua sem mexer em nenhum ponto (ADR-0156 e D4).
2. **A sequência da viagem é:**
   - passar o tempo da rota;
   - trocar o mapa regional;
   - levar **cada membro do grupo** à entrada.
3. **A trava da D3 tem como ser lida:** `worldMapScreen:IsTravelButtonVisible()` diz se o mapa regional foi aberto para viajar.
4. **O módulo é recarregado a cada load:** o load recarrega os módulos de interface. O módulo de produto tem de refazer o seu estado ao carregar, o que o `M_INFAIA.lua` já faz.
5. **Áreas sem rota no mapa de destino:** o mapa do Tethyr mostrou a Torre como "Destino Inalcançável" e a Floresta de Tethir com 0 horas. O jogo trata a posição do grupo pelo mapa ativo. Para a volta pelo mapa regional do próprio jogo, a área de entrada precisa ter rotas nesse mapa. Isso conta na escolha da entrada na P6.2.

## Limpeza e laboratório

- **Probe:** removido com o jogo fechado (`M_INFAWM.lua`, `INFAWM.menu`, `INFAWMRQ.lua`).
- **Tela do mapa-múndi:** reinstalada com o ano da campanha, a pedido do mantenedor. O título passou a "Mapa-múndi de Faerûn, 1369 DR" e o botão a "Mapa-múndi 1369 DR". O `INFAIMUN.lua` novo tem SHA-256 `3afba2b04218`; o fundo e o menu não mudaram.
- **Pin do laboratório:** atualizado.

## Verificação

- Nenhum dado do jogo no repositório: esta evidência guarda só nomes de recurso, ações e números. Os saves ficam no laboratório.
- Os pedidos do probe são scripts de laboratório, fora do repositório, como na P3 e na P4.5.
