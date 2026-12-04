# Evidência S2z — A Costa da Espada, Amn e o Tethyr homologados na build com o EET (2026-12-04)

**Gate:** P5.1d da SPEC-015 (CR-2026-045, plano em `docs/gamedata/atlas-p5-1-costa-da-espada.md`). Laboratório single-player, saves descartáveis.
**Resultado:** **aprovado.** Na build `sha256:8edd48e503a6…`:
- Beregost (BG3300) fica homologada como a primeira localidade da Costa da Espada, e a Costa fica colorida no mapa-múndi;
- Amn (13 áreas) e o Tethyr (AR5200) ficam homologados de novo, e as três regiões ficam coloridas;
- a viagem da Costa a Amn pelo mapa do próprio EET funciona;
- a volta do Tethyr para Amn pelo mapa-múndi (ADR-0157) funciona, depois de uma correção no módulo (nomes em minúsculas no mapa do EET).

**Executado por:**
- **O mantenedor:** jogou no laboratório, na cópia `BG2EE-P1`.
- **Claude Code:** conferiu pelos saves e pelo log.

**Saves:**
- base: `000000000-P51-LEAO`;
- chegada: `000000000-P51-BEREGOST`.

**Registro:** `knowledge/geography/1369-DR/sword-coast-homologacoes.v1.json`.

## O trajeto

Jogo novo pela campanha do BG1 no EET.

1. **Saída de Candlekeep.** Durante o prólogo, o jogo não deixa viajar pela borda de Candlekeep: todos os destinos aparecem inacessíveis. O grupo saiu pelo portão, com Gorion, e a emboscada o levou ao Caminho do Leão (BG2700).
2. **Viagem por vizinhos.** No mapa do BG1, as ligações de cada área são guardadas por direção (norte, oeste, sul e leste). A borda por onde o grupo sai libera só o vizinho naquela direção, e Beregost não é vizinha do Caminho do Leão. Lido no mapa gravado no save:
   - do Caminho do Leão, o sul leva a High Hedge (BG3200), 8 h;
   - de High Hedge, o leste leva a Beregost, 4 h.
3. **Chegada.** O grupo foi de High Hedge a Beregost pela viagem do próprio jogo. O atlas não escreveu nada e não usou ação nenhuma no trajeto.

**Achado para a documentação:** no prólogo, o mapa regional não mostra o grupo, e Candlekeep aparece como inalcançável. É o comportamento do próprio jogo. O módulo não agiu no mapa, como mostra o log.

## Verificação pelos saves

| Conferência | P51-LEAO | P51-BEREGOST |
|---|---|---|
| Posição no mapa regional (`BALDUR.GAM` 0x40) | BG2700 | BG3300 |
| Área mestra (0x58) | BG2700 | BG3300 |
| Áreas gravadas | BG2600, BG2616, BG2617, BG2700 | mais BG3200 e BG3300 |
| No mapa regional (`WORLDMAP`) | BG3200 em 2, BG3300 em 3 | BG3200 e BG3300 em 15 |
| Tempo de jogo | base | cerca de 12 h depois, o que bate com 8 h + 4 h |

**REQ-WORLD-021, as variáveis globais:** mudaram quatro, todas pelo próprio jogo:
- `ENTEREDBEREGOST`, de nada para 1: a marca do próprio jogo de que o grupo entrou em Beregost;
- `NEERAEXISTS`, de nada para 1: da personagem Neera, do próprio jogo;
- `BD_ACH_PARTY`, de nada para -1: das conquistas;
- `EEEX_NEXTUUID`, de 123 para 192: um contador interno do EEex.

Nenhuma variável de enredo mudou por ação do atlas.

**O recurso:** a área BG3300 da build tem SHA-256 `d772996a64f55a83…`, o mesmo dos vínculos (`atlas-bindings` `sha256:6cfb6382…`).

**O log:**
- a telemetria registra, na ordem, BG2600, BG2616, BG2617, BG2700, BG3200 e BG3300;
- na chegada, Imoen está no grupo;
- não há erro de script nem do nosso módulo; só avisos da interface do próprio jogo e dois arquivos de música ausentes.

## O que passou a valer

| Saída | Resultado | Revisão |
|---|---|---|
| Estado | Beregost ACTIVE (1 de 1). As localidades de Amn e do Tethyr continuam PLANNED nesta build. | `sha256:6932fe99…` |
| Vista do mapa-múndi | Costa da Espada ACTIVE (colorida); Amn, Tethyr, Norte e Cormyr PLANNED | `sha256:e632f516…` |
| Tela no laboratório | Instalada com o jogo fechado. SHA-256: `INFAIMUN.MOS` `e32820ee464d`, `INFAIMUN.lua` `56cc9576a57f`, `INFAIMUN.menu` `6cbd5663a8f9`, `INFAIMTT.MOS` `88448cce2935`. O pin foi atualizado. | — |

**No jogo:**
- O mantenedor carregou o P51-BEREGOST e abriu o mapa-múndi.
- A Costa da Espada apareceu colorida, e as outras regiões em cinza.
- O log da sessão não tem erro.

## Amn e o Tethyr, pelo atalho de laboratório

**Decisão do mantenedor:** usar um atalho de laboratório em vez de jogar o calabouço de Irenicus num jogo do SoA. O atalho foi o probe `M_INFAWM.lua`, instalado com o jogo fechado só para esta rodada. Depois ele saiu do override e foi guardado em `C:\InfinityLab\staging\probe-p51d`.

| Passo | O que o probe fez | Resultado no log |
|---|---|---|
| `p51d-amn`, em Beregost | Passou para 7 as 12 áreas externas de Amn do atlas e a Torre do Vigia, no `WORLDMAP`. Recusa fora de BG3300. | 13 áreas acesas de 125. Antes: Athkatla e a Torre em 3, os Portões em 1, Umar, Windspear, Arnise e Trademeet em 0. |
| `p53-tethyr-mapa`, na Torre | `SetWorldmap("WORLDM25")`, como a ADR-0157 faz na passagem | ok |
| `p53-tethyr-chegada`, na Torre | `AddWorldmapAreaFlag` 1, 2 e 4 só em AR5200 | AR5200 em 7 (lido de novo depois da ação) |

**A viagem da Costa a Amn (aceite da CR-2026-045):**
- A ligação entre as regiões é uma só no mapa do EET: **Nashkel (BG4800) ↔ Portões da Cidade (AR0020)**, 32 h.
- O jogo só calcula a viagem passando por áreas liberadas. O grupo seguiu de borda em borda pelo sul: de Beregost a Trade Way North, de lá a Trade Way South (que liberou Nashkel) e então direto aos Portões, passando por Nashkel.
- No save P52-PORTOES:
  - o grupo e a posição no mapa regional estão em AR0020;
  - o tempo andou cerca de 49 h;
  - AR0020, BG3800 e BG4300 estão em 15, e Nashkel em 7.

**Amn:**
- No save P53-AMN2 estão as 13 áreas do atlas: os Portões, as Docas, as Favelas, a Coroa de Cobre (AR0406), a Ponte, o Passeio de Waukeen, o Cemitério, os Templos, o Governo, as Colinas de Umar, as Colinas de Windspear, o Forte de Arnise e Trademeet.
- No mapa regional, as externas estão em 15, e o log registra a entrada em cada uma.
- Registro: `amn-eet-homologacoes.v1.json`.

**O enredo em Amn (REQ-WORLD-021):** num jogo do BG1, os scripts das próprias áreas do SoA mudaram variáveis de enredo:
- `CHAPTER` passou de 1 para 2;
- começaram eventos de Athkatla: Gaelan, a guerra dos ladrões das sombras com os vampiros, os paladinos, Brus, Valen, o sonho da Imoen, o romance de Dorn e uma marca do templo de Lathander;
- ficaram registradas mortes do protagonista e da Imoen nos combates.

Nada disso veio do atlas, que só acendeu pontos do mapa. Por isso essas homologações registram `no_plot_globals_changed: false` e ficam num arquivo próprio, separado das da build anterior.

**O Tethyr:**
- O mantenedor abriu o mapa pela borda da Torre e viajou para AR5200.
- No save P54-TETHYR:
  - o grupo e a posição no mapa regional estão em AR5200;
  - no `WORLDM25`, AR5200 está em 15, e a Torre e a Floresta de Tethir em 7;
  - só mudaram contadores internos (o do EEex e os relógios do EET).
- Registro: `tethyr-eet-homologacoes.v1.json`, com `no_plot_globals_changed: true`.

## A volta do Tethyr para Amn pelo mapa-múndi e a correção

**O defeito:** na primeira tentativa, os dois trechos rodaram, mas o log terminou em `chegada AR2000 nao ficou marcada`.
- **Causa:** o `WORLDMAP` do EET grava os nomes das áreas em minúsculas (`ar2000`, `bg3300`); o `WORLDM25` grava em maiúsculas. O módulo comparava os nomes sem ignorar maiúsculas e não achava a chegada.
- O mantenedor só conseguiu viajar porque Trademeet já estava liberada. Na chegada, os encontros do próprio SoA mataram o grupo do BG1, e não houve save.

**A correção, em `M_INFAIA.lua` `cfd807a51ab1`:** a área de chegada, o mapa ativo e a área do grupo são comparados sem diferenciar maiúsculas.
- Um teste novo simula o mapa do EET com nomes em minúsculas e a volta do Tethyr para Amn. Ele falha sem a correção.
- O módulo corrigido foi instalado com o jogo fechado, e o pin foi atualizado.

**A prova, no P54-TETHYR de novo:**

```
viagem region:tethyr -> region:amn | 48 h | partida para AR3000
viagem -> region:amn | na passagem AR3000 | mapa WORLDMAP
viagem -> region:amn | chegada AR2000 marcada
```

O mantenedor viu Trademeet já selecionada e clicou em Viajar. Pelo log, o grupo passou por AR5200, AR3000 e AR2000, sem erro.

## O estado final

| Saída | Resultado | Revisão |
|---|---|---|
| Estado | 15 de 15 subáreas ACTIVE; 7 localidades ACTIVE | `sha256:3b712593…` |
| Vista | Costa da Espada, Amn e Tethyr coloridos; Norte e Cormyr PLANNED; rotas Amn ↔ Tethyr | `sha256:b7cabd14…` |
| Tela no laboratório | `INFAIMUN.MOS` `988d83101201`, `INFAIMUN.lua` `d4e37bdc70e4`, `INFAIMUN.menu` `6cbd5663a8f9`, `INFAIMTT.MOS` `88448cce2935` | — |
| Módulo no laboratório | `M_INFAIA.lua` `cfd807a51ab1`; o probe saiu do override | — |

## Verificação

- **Suíte com Lua:** 887 testes, OK.
- **Repositório:** os arquivos de homologação guardam só IDs, nomes de recurso e hashes. Os saves ficam no laboratório, e nenhum dado do jogo vai para o repositório.
