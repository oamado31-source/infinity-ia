# Evidência S3u: o posto do Manto Vermelho com as peças 3 a 5 (2026-12-14 e 2026-12-15)

**Gate:** a ADR-0160 (itens nossos, um aliado que luta e magias lançadas pela quest), com as correções das CR-2026-051, CR-2026-052 e CR-2026-053, que a prova pediu.

**Executado por:**
- **Claude Code:**
  - instalou os itens, as criaturas, os diálogos e o módulo do jogo, sempre com o jogo fechado;
  - fixou os manifestos e rodou o serviço do laboratório em segundo plano;
  - leu os logs do serviço e do jogo.
- **O mantenedor:** jogou a quest de teste no posto e deu o veredito.

**A quest de teste** é `teste-pecas-3-a-5`. Ela é local, com o material da campanha do mantenedor, e fica fora do repositório. Tem o Garret, aliado e refém protegido, duas sentinelas aliadas, o Helmuth, que trai, e dois assassinos que chegam na traição. O Garret e o Helmuth falam pelo próprio diálogo do jogo.

## 1. A instalação

| O que | Onde |
|---|---|
| Itens nossos | `IACARTA` (a carta), `IASIMBH` (o símbolo de Helm), `IACOURO` e `IACOTA` (as roupas vermelhas), `IAESCUDO` (o escudo cinza do Garret) |
| Criaturas | `IAGARRET` e `IASENTIN` (aliados, EA 4), `IAHELMUT` e `IAASSASS` (neutros até a traição) |
| Diálogos | `IAGARRET.DLG` (7 estados) e `IAHELMUT.DLG` (3 estados, com `Enemy()` na resposta da traição); 28 frases no `dialog.tlk` |
| Módulo | `M_INFAIA.lua` com as CR-2026-051 e CR-2026-053 |
| Manifesto final | `s3u-manifest-2026-12-14g-pinned.json`: build `sha256:2855873602f62…`, modpack `sha256:95efc38b15a85…` |

As fichas das criaturas e os bytes dos itens ficam no override da VM e nas fichas locais, nunca no repositório.

## 2. O que a prova achou, e as correções

| Teste | O que se viu | Causa | Correção |
|---|---|---|---|
| 2026-12-14, 1º | o Helmuth ficou neutro um tempo depois de "Às Armas"; os assassinos chegaram depois | a hostilidade e a entrada dependiam de várias viagens do serviço | CR-2026-051 |
| 2026-12-14, 2º | todos os NPCs sumiram depois de carregar a cópia | a época do probe não mudou no load, e o serviço seguiu no ramo antigo | CR-2026-052 |
| 2026-12-14, 3º | os assassinos ainda levaram uns 30 s; o Garret e uma sentinela ficaram parados | `SET_HOSTILE` repetido e magias na frente; o `WTASIGHT` só ataca quem vê | CR-2026-053 |
| 2026-12-15 | "Testado e aprovado" | — | — |

O visual tinha sido aprovado antes, em 2026-12-14 ("Tudo certo, agora está aprovado"): capuz e roupa vermelhos no Garret e nas sentinelas, e o escudo do Garret cinza.

## 3. A rodada aprovada (2026-12-15, ramo `br-887ab7f51045`)

**Pelo log do serviço** (horas em UTC):

| Hora | O que aconteceu |
|---|---|
| 01:02:16 | o load da cópia abre o ramo novo (o load anterior tinha aberto o `br-60c739f20ffb`) |
| 01:02:19 | o plano de chegada traz Garret, Helmuth e as duas sentinelas |
| 01:02:35 | o aceite, lido nas variáveis do jogo |
| 01:04:02 | a traição, lida nas variáveis do jogo |
| 01:04:05 | os assassinos contados |
| 01:04:08 | os assassinos criados, já hostis e com a Escuridão na mesma ordem |
| 01:04:19 | as magias do Helmuth (`SPPR203` em si mesmo e `SPPR208` no inimigo mais próximo) |
| 01:07:56 | o Helmuth cai, e o passo `helmuth-caiu` é gravado na cópia |
| 01:08:37 | os assassinos caem, e o passo `assassinos-cairam` é gravado na cópia |
| 01:11:24 | a entrega, lida nas variáveis do jogo |
| 01:11:28 e :39 | o Garret e as sentinelas saem da área, com a quest encerrada |

O serviço não pediu `SET_HOSTILE` ao Helmuth: a própria resposta dele já o tinha tornado hostil. O Garret foi vigiado como refém durante toda a luta e ficou vivo até o fim.

**Pelo log do jogo** (`INFAI-DIAG`):
- `aliados contra: INFAI_HELMUTH (3)`: o Garret e as duas sentinelas receberam a ordem de ataque;
- `grupo provocado: INFAI_ASSASSINO (2 virados, visto)` e `aliados contra: INFAI_ASSASSINO (3)`: os aliados também foram contra os assassinos;
- `magia do grupo (acao 95) provocou INFAI_SENTINELA` (duas vezes) e `… INFAI_GARRET`: magias do grupo sobre os aliados. Os aliados não estão nos grupos que lutam, então isso não os torna hostis.

## 4. Os pontos da ADR-0160 no jogo

| Ponto | Resultado |
|---|---|
| 1. A carta e o símbolo caem de quem os carrega, e o texto aparece ao examinar | aprovado pelo mantenedor ("muito bons") |
| 2. O símbolo aparece como símbolo de Helm (D1) | aprovado pelo mantenedor |
| 3. O Garret tem o círculo verde e luta | aprovado; com a CR-2026-053, ele também recebe a ordem de ataque quando um grupo nosso vira |
| 4. Uma magia do grupo sobre o Garret não o torna hostil | o log do jogo mostra magias do grupo sobre o Garret e as sentinelas, e eles lutaram do lado do grupo até o fim |
| 5. Os assassinos lançam a Escuridão no ponto marcado | aprovado ("chegam já hostis"); a ordem de criação levou a Escuridão |
| 6. Escuridão ou Cegueira sobre um assassino não o cega (D5) | sem observação separada nos logs; coberto só pelo veredito geral |
| 7. O Helmuth lança as magias da D4 na traição | `CAST` confirmado às 01:04:19 |
| 8. Uma magia não memorizada não é lançada | sem observação separada; coberto pelo teste do módulo |

**O veredito do mantenedor:** "Testado e aprovado (símbolo de Helm e carta ficaram muito bons, tudo deu certo)".

## 5. A conferência automática

- **A suíte:** 996 testes. As 2 falhas são das curadorias locais do Vale (`knowledge/npcs/vale-*.json`, ignoradas pelo git), que não existem no CI.
- `check_public_files`, `check_historical_adrs` e o verificador da quest passaram.
- **No GitHub:** o código entrou no `main` pelos PRs #134 (`e20a96f`) e #135 (`8c2ed37`), com o CI passando.

## 6. O que fica pendente

- ~~**A D4 diz Oração, mas a quest usa `SPPR203`, a Louvação.**~~ Resolvida pela [CR-2026-054](../change-requests/CR-2026-054-louvacao-no-lugar-da-oracao.md), aprovada em 2026-12-15: o BG2 não tem a Oração.
- ~~**As curadorias locais `knowledge/npcs/vale-garret` e `vale-helmuth`.**~~ Movidas em 2026-12-15, com a permissão do mantenedor, para a pasta local da campanha, fora do repositório; a suíte local volta a passar inteira.
