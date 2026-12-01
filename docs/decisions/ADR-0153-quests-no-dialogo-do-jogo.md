# ADR-0153 — As quests no diálogo do jogo

**Estado:** APROVADA (mantenedor, 2026-11-29: "Aprovar como proposta", D1 a D6 na opção recomendada).
- A D6 foi mudada pelo mantenedor no mesmo dia: o diálogo nativo entra **antes** do teste completo da quest dos reféns, para testar tudo de uma vez.

**Origem:** a ideia do mantenedor durante o teste da quest dos reféns.
- As quests passam a funcionar como as do jogo: botão esquerdo, diálogo com as frases prontas.
- A caixa (botão direito) fica para a interpretação.
- **O motivo:** com o diálogo livre, as falas críticas da quest falhavam e pediam ajuste o tempo todo.

**Relaciona-se com:** SPEC-011, SPEC-013, ADR-0134, ADR-0136, ADR-0138 a ADR-0152, CR-2026-033, CR-2026-036 a CR-2026-039.

## Contexto

Quase todo ajuste das últimas quests foi de fala livre num ponto crítico:
- a oferta de Doran repetia as instruções;
- Tobin negava conhecer Doran, falava do resgate e dos vigias, e caiu na reserva por eco;
- Saelra não abria a garrafa;
- Bernard dizia que o broche estava resolvido;
- Unger foi chamado de ladrão.

A mecânica, que é código, falhou pouco. O estado da quest no banco, com o save deduzido pelo tempo de jogo, causou a "memória entre saves" e passos de outra jogada no diário.

## Decisão

### 1. Um modelo híbrido (D1)

- **As falas da quest:** oferta, aceite, passos de conversa e entrega vão para o **diálogo nativo** do jogo, no botão esquerdo, com textos fixos e respostas para escolher.
- **A caixa** (botão direito) é só interpretação: o NPC sabe onde a quest está e pode comentá-la, mas **nenhuma palavra do jogador a avança** (D3).

### 2. O estado da quest no save (D2)

**As variáveis**, sempre nossas, `GLOBAL`:

| Variável | Valores |
|---|---|
| `INFAI_Q_<var>` | 0 nova, 1 aceita, 2 resolvida, 3 falhou |
| `INFAI_S_<var>_<n>` | 1 quando o passo n está feito |

**Quem grava:**
- **o diálogo nativo:** aceite, passos de conversa e entrega, pelas ações dele;
- **o código:** chegada, convés, derrota e falha, pela operação nova **`SET_VAR`**, só para nomes `INFAI_*`, com recibo.

**A sincronização** (`dispatch_sync`, a cada ~6 s de jogo):
- lê as variáveis (**`VARS`**, só leitura) e grava no ramo o que o diálogo fez;
- grava no save, de uma vez, o que o código fez, com a linha do diário do jogo.
- O banco vira espelho e registro.

### 3. O gerador de diálogos

- **`gamedata/dlg.py`:** escreve e lê de volta um `DLG` V1.0, no formato conferido no `BERNARD.DLG` do próprio jogo.
- **Só uma lista fechada de linhas de script:** `Global`, `SetGlobal` em `INFAI_*`, `GiveGoldForce` e `AddexperienceParty`. Qualquer outra linha é recusada.
- **`quests/dialogue.py`:** o bloco `dialogue` do JSON da quest. É uma árvore por pessoa, com nós de partida (`when`: estado e passos feitos ou abertos) e nós internos (`to`). As respostas podem ter um efeito: `accept`, `step:<id>` ou `resolve`.
- **Duas partidas nunca podem valer ao mesmo tempo:** o verificador recusa. Assim não dependemos da ordem em que o motor confere as condições.
- **`tools/windows-lab/build_quest_dialogs.py`**, com o jogo fechado:
  - as frases vão ao `dialog.tlk` (ferramenta da CR-2026-039);
  - um `DLG` por pessoa vai ao override, com o nome da criatura nossa;
  - o campo de diálogo da criatura passa a apontar para ele;
  - o registro dos strrefs fica em `~/.infinity-ai/quests/dialogs/`.

### 4. O diário e a recompensa (D4)

- **O aceite, os passos de conversa e a entrega** entram no diário do jogo pelo próprio diálogo. A entrega fica em "concluídas".
- **Os passos do código e a falha** entram pela operação nova **`JOURNAL`** (`AddJournalEntry`, modelo fixo).
- **A recompensa** é paga pela ação do diálogo, e a operação `REWARD` não é usada nessas quests.

**A aba Missões** (achado do teste, 2026-11-29): as entradas apareciam só na aba Diário.
- **Por quê:** o jogo agrupa as entradas em missões por uma tabela que `buildQuestsTable` monta ao carregar um jogo (`BGEE.lua`). Uma entrada fora dela vira entrada solta.
- **A correção:**
  - a ferramenta de diálogos põe o título da quest no `dialog.tlk`;
  - ela grava `override/INFAIJRL.lua`, só com números: o strref do título e os das linhas de diário, de todas as quests do registro;
  - o módulo envolve `buildQuestsTable`, e as nossas missões entram **depois** das do jogo.
- **Garantias:**
  - nenhuma entrada do jogo é mexida e nenhum arquivo do jogo muda;
  - é o único gancho numa função do jogo, e o teste estático recusa qualquer outro.

### 5. As quests antigas (D5)

O broche e o diário de Sarevok ficam no formato antigo, que continua funcionando, até a migração.

### 6. A impressão da instalação

- **Acrescentar frases ao `dialog.tlk` muda a impressão da instalação,** porque o arquivo é do jogo.
- **`rebind_caches.py`** leva os caches locais à impressão nova, trocando só esse campo. A ferramenta de diálogos o chama sozinha.
- **Fica para uma CR:** tirar o `dialog.tlk` da impressão e passá-lo ao hash dos mods.

## Piloto: a quest dos reféns

- **Doran:**
  - oferta em três falas ("O que aconteceu?", o caso, o pedido) e aceite;
  - espera enquanto Ilvara não for libertada;
  - entrega com a recompensa;
  - depois da entrega e da falha.
- **Tobin:** antes do aceite, recusa. Depois, o barco à noite, que cumpre o passo dele. Ao fim, comenta o desfecho.
- **Ilvara:** presa, pede ajuda. Livre, conta a verdade da garrafa, o que cumpre o passo dela.
- **Saelra** não conversa: fica hostil ao ver o grupo.

## Verificação

- **`tests/test_quest_dialogue.py`:**
  - o `DLG` escrito e lido de volta igual;
  - linhas fora da lista fechada recusadas;
  - a árvore compilada (condições, ações, diário, recompensa);
  - partidas que poderiam valer juntas recusadas;
  - a sincronização nos dois sentidos;
  - a caixa nunca avança a quest.
- **`tests/test_actions.py`:** `SET_VAR`, `VARS` e `JOURNAL` no módulo, só com nomes nossos.
- **`tests/test_rebind_caches.py`:** os caches seguem a impressão, e as pastas antigas ficam.
- **No jogo:** junto do teste completo da quest dos reféns.
