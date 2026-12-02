# SPEC-015 — P4.2: estado do atlas e regra de composição com a campanha

> **Retirado em parte pela ADR-0156 (2026-12-02).** A regra de composição com o mapa da campanha e o arquivo `INFAIATL.lua` descritos abaixo saíram do código na P4.2r: o mapa nativo do jogo virou o mapa da região, e só a campanha revela os pontos dele. O estado técnico (subárea e localidade) continua, agora com a região acima de cada localidade (schema `infinity-ai.atlas-state.v2`). Ver `docs/gamedata/atlas-p4-2r-mapa-mundi.md`.

**Estado:** implementada em 2026-12-01; só código, sem jogo. O arquivo do jogo é instalado na P4.3, com o jogo fechado.
**Baseline:** P4.1 no main (PR #95). CR-2026-043, decisões D1(a) e D2(a).

## Duas coisas separadas

**1. O estado técnico, para o mestre** (SPEC-015 §6, REQ-WORLD-010):
- **Subárea:** ACTIVE quando o vínculo é `BOUND` e foi homologado no jogo; PLANNED quando não.
- **Localidade:** ACTIVE quando todas as subáreas declaradas são ACTIVE, PARTIAL quando algumas são, PLANNED quando nenhuma é.
- **Agregação:** cada subárea sobe pelos papéis curados da P2.2 até a sua LOCALITY. Os distritos e a Coroa de Cobre contam para Athkatla.
- **Homologação:** vem de um documento `infinity-ai.atlas-homologations.v1` (criado na P4.3). Uma homologação vale só para a build em que foi feita.

O estado técnico nunca muda o que o jogador alcança.

**2. A composição com o mapa da campanha** (ADR-0155, D1 e D2). O motor guarda uma cópia do mapa por campanha, no save (S2r). A regra, em `geography/atlas_state.py::compose`, recebe os bits que o save tem e a marca nossa e devolve os bits novos:

| Bits da campanha | Marca `INFAI_ATL_<área>` | Política cinza (padrão) | Política clássica ou atlas desligado |
|---|---|---|---|
| 0 ou 2 (oculta, não revelada) | não | **liga "visível"** (1 ou 3) e marca | sem mudança |
| 1 ou 3 (visível, sem rota) | não | sem mudança: é o cinza da própria campanha | sem mudança |
| 1 ou 3 | sim (o cinza é nosso) | mantém | **desliga "visível"** e tira a marca |
| com "alcançável" ou "visitada" | não | sem mudança (D1) | sem mudança |
| com "alcançável" ou "visitada" | sim | a campanha revelou: tira a marca, sem mudança nos bits | idem |
| qualquer bit acima de 0xF | — | sem mudança (não testado na S2r) | sem mudança |

**Garantias, testadas para os 16 valores, os dois modos e as duas marcas:**
- **Só o bit "visível" pode mudar.** "Alcançável" e "visitada" são da campanha: o atlas nunca abre nem fecha uma rota.
- **Área revelada não muda (D1).**
- **Desligar o atlas devolve os bits da campanha.**
- **Área oculta com "alcançável" fica oculta.** Mostrá-la abriria uma rota que a campanha não mostrou.

## O arquivo do jogo

`override\INFAIATL.lua`, gerado por `render_game_file`, traz só uma tabela de dados:
- a revisão do estado;
- a política;
- a lista de áreas dos mapas-múndi da build, com o modo `GREY` ou `KEEP`.

Ele não tem código. Pela D2, todas as áreas nativas recebem o modo da política; o estado técnico de cada uma não muda o modo. Os nomes passam por validação antes de entrar no arquivo.

## Execução local

Sem SSH e sem jogo:

```bash
DIR="$HOME/.infinity-ai/knowledge/install-<impressão>"
python tools/windows-lab/build_atlas_state.py --bindings "$DIR/atlas-bindings.<rev>.json" \
  --registry "$DIR/atlas-registry.1369.pt_BR.<rev>.json" --worldmaps "$DIR/worldmaps.pt_BR.json"
```

Resultado em 2026-12-01 (build `c16d44…`, vínculos `72a6b9e2…`):
- 9 subáreas, nenhuma ACTIVE;
- Athkatla PLANNED (0 de 9);
- 45 áreas nos dois mapas-múndi, todas `GREY`;
- revisão `sha256:39bc2346dae9777a…`.

O relatório e o `INFAIATL.<rev>.lua` ficam ao lado dos outros relatórios da build, fora do repositório.

## O que a P4.3 faz com isso

- **O módulo no `M_INFAIA.lua`:** lê o `INFAIATL.lua` na carga do jogo e depois de cada revelação, aplica `compose` em Lua e grava as marcas `INFAI_ATL_*`. Ele aceita só pedidos fechados.
- **Paridade:** um teste com `lupa` compara a versão em Lua com esta, caso a caso. Hoje o `lupa` não está em `requirements-test.txt`, e os testes com Lua pulam no CI (55 em 2026-12-01); para a paridade valer no CI, ele precisa entrar nas dependências de teste.
- **`INFAIATL.lua` volátil:** entra na lista de arquivos voláteis da impressão.
- **Homologação:** testes no jogo, homologação das nove áreas e evidência S2s.
