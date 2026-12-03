# Evidência S2w — A entrada do Tethyr: Montanhas Fronteiriças (2026-12-03)

**Gate:** P6.2 da SPEC-015 (CR-2026-044). Laboratório single-player, saves descartáveis.
**Resultado:** **aprovado, com dois achados para a P6.3.**
- **Homologação:** as Montanhas Fronteiriças (AR5200) ficam homologadas como entrada do Tethyr na build `sha256:c16d44dc341e99b3…`.
- **Tethyr:** passa a ACTIVE e fica colorido no mapa-múndi.
- **Achado 1:** a chegada só deixa o mapa regional coerente se a área de chegada for acesa no mapa.
- **Achado 2:** além disso, a posição do grupo na tela do mapa regional tem de ser corrigida. Sem isso, a primeira viagem pelo mapa regional derruba o jogo.

**Executado por:** o mantenedor, no jogo (cópia `BG2EE-P1`), com o probe de laboratório `M_INFAWM.lua`. Claude Code mandou os pedidos e conferiu pelo log e pelos saves.
**Saves:** base `000000048-P64-VOLTA`; depois da chegada, `000000000- P65-TETHYR`.
**Registro:** `knowledge/geography/1369-DR/tethyr-homologacoes.v1.json`.

## Escolha da entrada (auditoria de rotas e scripts)

Nenhuma das 13 áreas do mapa regional do Tethyr (`WORLDM25`) está livre do ToB. A auditoria leu, de cada uma:
- as rotas do mapa;
- o script da área, com os gatilhos e as ações pelos nomes do `TRIGGER.IDS` e do `ACTION.IDS` da build;
- as entradas;
- as criaturas e os diálogos.

| Área | Motivo |
|---|---|
| AR4000 Floresta de Tethir, AR5000 Saradush | Recusadas: sem rotas; abertura do ToB e cerco, com cenas, save automático e filme. |
| AR5500 Amkethran, AR5203 Acampamento do Cerco, AR6000 Covil de Abazigal, AR6100 Enclave de Sendai, OH4200, OH6400 | Recusadas: cenas, diário, telas de texto e variáveis de enredo. |
| AR5202 Templo da Floresta de Mir, AR6400 Floresta do Norte, AR6300 O Oásis | Recusadas: missões do ToB (Nyalee, a caravana e soldados de Yaga-Shura, o exército do Tethyr). O Oásis fica no deserto de Calimshan. |
| **AR5200 Montanhas Fronteiriças** | **Escolhida pelo mantenedor.** O script só lê o nível do grupo e desliga pontos de surgimento, com uma variável da própria área. Não há diálogo. Há um gigante de fogo hostil e quatro gnomos sem diálogo. Tem rotas para seis áreas. |

**Cânone:** `region:marching-mountains` (Lands of Intrigue, Livro Um, p. 2 e p. 90), conferida pelo mantenedor, sob `region:tethyr`. O nome em inglês no jogo confirma: "Marching Mountains".

**Fora do teste:** a passagem interna de AR5200 leva a AR5201, um templo com 14 gigantes de fogo. Ela não foi usada. A transição foi conferida pela borda da área.

## O que aconteceu na chegada

1. **Primeira chegada.** A sequência da P6.1 (`SetWorldmap`, `AdvanceTime` e `LeaveAreaLUA` em cada membro) levou o grupo a AR5200. Mas AR5200 continuou em **0** no mapa do Tethyr, e o mapa pôs o grupo na Floresta de Tethir, com "0 horas" e sem rotas.
   - O jogo só marca como visitada, ao chegar, uma área que já está visível. Na T2, a Torre do Vigia já estava em 7.
2. **`RevealAreaOnMap("AR5200")`** passou a área para 3. Ela apareceu no mapa, mas como "Destino Inalcançável".
3. **`AddWorldmapAreaFlag("AR5200", 4)`** passou a área para 7, e o ícone ficou colorido. Mesmo assim, o grupo continuou situado na Floresta de Tethir.
4. **A causa, lida no motor.** A tela do mapa regional guarda a posição do grupo em `CScreenWorldMap.m_cResCurrentArea`. Esse campo só muda quando o grupo viaja pelo próprio mapa, e o save o guarda: depois do load do P64-VOLTA, ele valia AR3000, da T2. Depois da ida por `LeaveAreaLUA`, continuou AR2000, que não existe no mapa do Tethyr.
5. **O crash.** Com o mapa aberto pela borda, para viajar, o jogo caiu na viagem nativa (`TravelToSelected`, `0xC0000005`, com dumps em `InfinityLoader_Crash`). O mantenedor reabriu o jogo no P64-VOLTA.
6. **O teste t66 funcionou.** Ele refez a chegada e, na chegada:
   - acendeu AR5200 com `AddWorldmapAreaFlag` 1, 2 e 4, deixando-a em 7;
   - escreveu `m_cResCurrentArea = AR5200`, uma escrita de laboratório.

   O mantenedor abriu o mapa pela borda e viu o grupo nas Montanhas, com as rotas e as horas, e fechou o mapa sem viajar.

**Passagem de tempo no t66:** desta vez o `AdvanceTime` na fila do líder não rodou, e o relógio não andou. A passagem de tempo não pode depender da fila do líder.

## Verificação pelo save P65-TETHYR

- AR5200 está no save, com o grupo inteiro.
- No mapa do Tethyr, AR5200 está em 7, a Torre do Vigia em 15 e a Floresta de Tethir em 7. O mapa de Amn não mudou.
- **REQ-WORLD-021:** das 70 variáveis globais, só mudou `EEEX_NEXTUUID`, um contador interno do EEex. Nenhuma variável de enredo do ToB mudou. A variável `CheckLevel` do script é da área e fica no ARE.
- O log da sessão do t66 não tem erro de script, de Lua ou de arquivo. O crash da sessão anterior está descrito acima.

## O que passou a valer

| Saída | Resultado | Revisão |
|---|---|---|
| Registry | Amn e Tethyr lidos juntos (`--hierarchy` repetido; `curation_id` `amn-tethyr`); 14 subáreas | `sha256:c3de1394…` |
| Vínculos | 14 de 14 BOUND; AR5200 no `WORLDM25` | `sha256:f5d65a9b…` |
| Estado | 14 de 14 subáreas ACTIVE; as Montanhas Fronteiriças ACTIVE (1 de 1) | `sha256:c28205f1…` |
| Vista do mapa-múndi | Amn e Tethyr ACTIVE (coloridos); Costa da Espada, Norte e Cormyr PLANNED | `sha256:c4eb8572…` |
| Tela no laboratório | Instalada com o jogo fechado. SHA-256: `INFAIMUN.MOS` `395ea80baaa8`, `INFAIMUN.lua` `7ad64f2b8aa8`, `INFAIMUN.menu` `d8465ec5650e`. O probe saiu do override. | — |

**Até a P6.3:** o clique no Tethyr colorido só volta ao mapa da região onde o grupo está. A viagem pelo mapa-múndi ainda não existe.

## O que a P6.3 precisa decidir (ADR-0157)

1. **Acender a área de chegada.** Na chegada, marcar a área de entrada como visível e alcançável no mapa regional de destino, com a ação do próprio jogo `AddWorldmapAreaFlag`. Isso mexe num ponto do mapa regional, o que a D4 e a ADR-0156 não previam.
2. **Corrigir a posição da tela do mapa regional.** Nenhuma ação do jogo faz isso; só a escrita de `m_cResCurrentArea` resolve. Isso contraria a regra de que os módulos de produto só executam ações do jogo. Sem essa correção, a primeira viagem do jogador pelo mapa regional depois da chegada pode derrubar o jogo.
3. **Passagem de tempo.** Ela precisa de um caminho que não se perca na fila de ações do líder.
