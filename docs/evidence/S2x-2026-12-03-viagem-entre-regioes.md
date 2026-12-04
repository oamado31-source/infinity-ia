# Evidência S2x — A viagem entre regiões pelo mapa-múndi (2026-12-03)

**Gate:** P6.3 e P6.4 da SPEC-015 (CR-2026-044, ADR-0157). Laboratório single-player, saves descartáveis.
**Resultado:** **aprovado.** O grupo vai de Amn ao Tethyr e volta pelo mapa-múndi.
- **Como:** a viagem é do próprio jogo, em dois trechos pela Torre do Vigia.
- **Depois da chegada:** o mapa regional situa o grupo certo, e a viagem pelo mapa regional continua funcionando.
- **No motor:** nenhuma escrita.

**Executado por:** o mantenedor, no jogo (cópia `BG2EE-P1`). Claude Code conferiu pelo log, pelos saves e, durante a investigação, pelo probe de laboratório `M_INFAWM.lua`, já removido.
**Saves:**
- base: `000000049-P66-TRADEMEET`;
- testes: `000000050-P67-TESTE`;
- final: `000000000-P66-VIAGEM`.

## O caminho até o desenho final

| Tentativa | O que aconteceu | Conclusão |
|---|---|---|
| `AdvanceTime` na fila do líder | Com a tela do mapa aberta, não rodou; a viagem cancelou, como previsto. | Rodar na hora resolveu o tempo, mas o problema seguinte apareceu. |
| Chegada por `LeaveAreaLUA` com a posição escrita (`m_cResCurrentArea`) | O mapa situava o grupo em Athkatla depois da volta a Amn. | O jogo desfez a escrita ao terminar de carregar a área. |
| Escrita depois de a chegada assentar, mais zerar o ponteiro `m_pCurrentArea` | A primeira abertura do mapa saía certa; a seguinte voltava para a área de partida. | Havia um terceiro lugar guardando a posição. |
| Comparação dos saves | O campo 0x40 do `BALDUR.GAM` guarda a área do mapa regional: era a área de partida, com o grupo já na chegada. | Só a viagem do próprio mapa e o load atualizam esse campo. O EEex não o mostra, e `SetMasterArea` não o muda (testado na hora e na fila). |
| Viagem do próprio jogo pela Torre do Vigia (`OnMapMouseDown` + `TravelToSelected`) | Trademeet → Torre; troca para o `WORLDM25`; Torre → Montanhas: o mapa situou o grupo certo em todas as aberturas. | Esse virou o desenho da ADR-0157. |
| `StartWorldMap(n)` chamado pelo módulo | O mapa abre só no modo de olhar, qualquer que seja `n`. | O segundo trecho espera o jogador abrir o mapa pela borda. A decisão do mantenedor foi viajar sempre pela borda. |

## A prova final (sem load no meio)

Log do módulo, na ordem:

```
viagem region:amn -> region:tethyr | 48 h | partida para AR3000
viagem -> region:tethyr | na passagem AR3000 | mapa WORLDM25
viagem -> region:tethyr | chegada AR5200 marcada
viagem region:tethyr -> region:amn | 48 h | partida para AR3000
viagem -> region:amn | na passagem AR3000 | mapa WORLDMAP
viagem -> region:amn | chegada AR2000 marcada
```

**Áreas por onde o grupo passou, na ordem:** AR2000, AR3000, AR5200, AR3000, AR2000. Depois, já pelo próprio mapa de Amn, vieram AR1200, AR1100, AR1300 e AR0700. Nenhuma queda.

**No mapa:** o mantenedor abriu o mapa pela borda mais de uma vez em cada chegada, e o grupo apareceu sempre no lugar certo, a 0 hora.

**O save P66-VIAGEM:**
- **Posição do grupo:** `BALDUR.GAM` 0x40 = AR0700, igual à área mestra (0x58 = AR0700, onde o grupo está).
- **Mapa do Tethyr:** AR3000 em 15, AR5200 em 15 (marcada como visitada pela viagem do próprio jogo) e AR4000 em 7.
- **Mapa de Amn:** todas as áreas homologadas em 15.

O log não registrou erro de script, de Lua ou de arquivo.

## O que foi entregue na P6.3

- **ADR-0157**, aprovada:
  - viagem do próprio jogo em dois trechos pela Torre do Vigia;
  - só a área de chegada é acesa;
  - viajar sempre pela borda;
  - duração com os tempos do jogo;
  - nenhuma escrita no motor; a ADR-0146 continua inteira.
- **Rotas:** `knowledge/geography/1369-DR/rotas.v1.json`, com o schema `world-routes.v1`. A validação está em `src/infinity_ai/geography/routes.py`. A rota é oferecida só entre regiões coloridas, para uma chegada homologada e a partir de partidas homologadas.
- **Vista e tela:** a vista do mapa-múndi traz as rotas. O `INFAIMUN.lua` leva o mapa regional de cada região e as rotas (mapa de destino, chegada, passagem e horas por partida).
- **`M_INFAIA.lua`:** a confirmação com as horas, os dois trechos, a troca de mapa, a área de chegada acesa e selecionada, e as recusas com motivo:
  - mapa aberto pelo botão;
  - região cinza;
  - sem partida a partir daqui;
  - passagem fora do alcance.
- **Mapa-múndi:** a mensagem saiu de cima dos nomes do Tethyr.

## Verificação

- **Suíte com Lua:** 884 testes, OK.
- **Testes novos:**
  - o manifesto de rotas e o schema;
  - as rotas oferecidas só entre regiões coloridas e homologadas;
  - os dados da tela;
  - a viagem simulada no módulo: dois trechos, só a chegada acesa, recusas, passagem fora do alcance e partida da própria passagem.
- **Testes estáticos de segurança:**
  - os únicos modelos novos de ação são `SetWorldmap` e `AddWorldmapAreaFlag`, um de cada;
  - nenhuma escrita no motor (`:set(` não aparece);
  - nenhum `AdvanceTime`;
  - o `LeaveAreaLUA` continua só o da ADR-0146.
- **Laboratório:**
  - instalados `M_INFAIA.lua` `6de7746d70dd` e `INFAIMUN.lua` `38b45d7c9f4b`;
  - o probe saiu do override;
  - o pin foi atualizado.
- Nenhum dado do jogo no repositório.
