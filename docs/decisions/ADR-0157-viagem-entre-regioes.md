# ADR-0157 — A viagem entre regiões pelo mapa-múndi

**Estado:** APROVADA pelo mantenedor em 2026-12-03.
**Data:** 2026-12-03
**Relaciona-se com:** SPEC-015 (REQ-WORLD-017, 018, 021, 022 e 024), CR-2026-044, ADR-0156 (decisão 3 ampliada, ver decisão 2), evidências S2v e S2w.

## Contexto

A ADR-0156 deixou a viagem entre regiões para a P6.

**O que já estava provado:**
- **P6.1 (S2v):** o jogo troca o mapa regional (`SetWorldmap`), e cada mapa regional guarda o seu estado no save.
- **P6.2 (S2w):** levar o grupo por `LeaveAreaLUA` deixa a área de chegada oculta, e o mapa regional não sabe onde o grupo está.

**O que os testes da P6.3 mostraram (2026-12-03):**
- **Onde fica a posição:** o jogo guarda num campo interno onde o grupo está no mapa regional. É o campo que o save grava em `BALDUR.GAM` 0x40.
- **Quem atualiza esse campo:** só a viagem pelo próprio mapa regional e o carregamento de um save. O EEex não mostra esse campo, e nenhuma ação do jogo o muda (`SetMasterArea` não muda).
- **O que já foi tentado:** escrever na tela do mapa (o nome `m_cResCurrentArea` e o ponteiro `m_pCurrentArea`) corrigia só a primeira abertura do mapa. Na abertura seguinte, o jogo repunha a área de partida.
- **O efeito:** com a posição apontando para uma área fora do mapa ativo, a viagem pelo mapa regional derrubou o jogo (S2w).
- **O que funcionou:** a viagem do próprio jogo (`TravelToSelected`) a uma área que está nos dois mapas regionais, a Torre do Vigia (AR3000). Nela, a troca de mapa e uma segunda viagem do jogo deixaram tudo coerente, sem nenhuma escrita no motor.

## Decisão

1. **Quem viaja é o próprio jogo.**
   - A viagem entre regiões usa a viagem do mapa regional do jogo (`TravelToSelected`), em dois trechos, pela área de passagem que está nos dois mapas regionais: a Torre do Vigia.
   - O módulo escolhe a área como o clique do jogador (`OnMapMouseDown`, na posição da área menos a vista do mapa) e só depois chama a viagem.
   - O jogo atualiza a posição do grupo no mapa regional, conta o tempo pelas rotas dele e pode gerar encontros na estrada.
2. **Acender só a área de chegada.**
   - No mapa de destino, a área de chegada da rota fica visível, visível de adjacente e alcançável (1, 2 e 4), pela ação do próprio jogo `AddWorldmapAreaFlag`.
   - Nenhum outro ponto do mapa regional é tocado. A Torre do Vigia não é acesa: se a campanha ainda não a alcança, a viagem é recusada.
3. **Viajar sempre pela borda da área.**
   - O mapa regional aberto pelo botão do mapa da área é só consulta.
   - Os dois trechos exigem o mapa aberto pela borda, como o jogo exige para viajar.
   - O jogo não deixa abrir esse modo por função. Por isso o segundo trecho espera o jogador abrir o mapa de destino pela borda da Torre.
4. **Duração com a fonte do jogo.**
   - A duração mostrada na confirmação soma os tempos do próprio jogo (`game-data-local`): da partida até a Torre no mapa de origem, mais da Torre até a chegada no mapa de destino. De Trademeet às Montanhas Fronteiriças, por exemplo, são 20 h + 28 h.
   - Sem os dois trechos publicados, a rota não existe (D2 da CR-2026-044).
5. **Nenhuma escrita no motor.**
   - Os módulos continuam só executando ações e funções do próprio jogo.
   - A ADR-0146 continua inteira: as passagens entre áreas (`LeaveAreaLUA`) continuam só de ou para uma área nossa.

## A sequência da viagem

1. **A escolha.** O jogador abre o mapa regional pela borda da área, abre o mapa-múndi e clica numa região colorida que não é a atual. O módulo recusa, com o motivo, quando:
   - não há rota;
   - não há partida a partir da área onde o grupo está;
   - o mapa foi aberto pelo botão.
2. **A confirmação.** O jogador vê o destino e as horas e confirma com um segundo clique.
3. **O primeiro trecho.** No mapa de origem, o módulo escolhe a Torre do Vigia e chama a viagem do jogo. Se a Torre não estiver ao alcance, recusa. Se o grupo já está na Torre, este passo é pulado.
4. **A troca de mapa.** Na Torre, depois de a chegada assentar, vem o `SetWorldmap` do mapa de destino, com um aviso para abrir o mapa regional pela borda da área.
5. **O segundo trecho.** O jogador abre o mapa de destino pela borda. O módulo acende a área de chegada e a deixa selecionada, e o jogador clica em Viajar.

## Consequências

- **O caminho passa pela Torre do Vigia.** É assim que o próprio jogo liga os dois mapas regionais.
- **Torre fora do alcance:** se a campanha ainda não alcança a Torre no mapa de origem, a viagem entre regiões fica indisponível. O atlas não revela a Torre antes da hora.
- **Testes:** um teste estático garante que o módulo não escreve no motor e não usa `AdvanceTime` nem `LeaveAreaLUA` na viagem. A viagem completa é simulada no módulo.
- **Multiplayer:** continua fora (ADR-0113, REQ-WORLD-024).
