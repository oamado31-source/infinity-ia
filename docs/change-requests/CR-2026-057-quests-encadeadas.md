# CR-2026-057: quests encadeadas (pré-requisito, diálogo juntado e presença que fica)

Estado: APROVADA pelo mantenedor, 2026-12-18 (antes da implementação). Pedida pela montagem da quest 2 do Vale do Pôr do Sol, "A Erva de Corm Orp", a primeira quest montada pelo orquestrador (SPEC-019, fase F1). O mantenedor pediu esta CR em 2026-12-18.

Baseline: SPEC-013, ADR-0152, ADR-0153 e CR-2026-055 no `main` (`86938d0`).

## Motivo

A quest 2 de uma campanha continua a quest 1: é o mesmo capitão quem a oferece, no mesmo posto, depois que a quest 1 termina. Hoje o formato da quest (`infinity-ai.narrative-quest.v1`) não sabe dizer isso, e há três lacunas.

1. **Não há pré-requisito.**
   - O `from` de uma presença e o `when` de um nó do diálogo só aceitam passos da própria quest.
   - Então a quest 2 aparece desde o começo do jogo: o capitão dela surge durante a quest 1, a oferta vale na hora, e o `offer_fact` entra na fala livre antes do tempo.
2. **Uma criatura só tem o diálogo de uma quest.**
   - O `build_quest_dialogs.py` grava um `<CRE>.DLG` por quest.
   - Instalar a quest 2 sobrescreve o `IAGARRET.DLG` da quest 1, e a árvore da quest 1 some.
3. **Toda presença sai no fim da quest.**
   - Sem `until`, o padrão é `RESOLVED`, e não existe "nunca sai".
   - Os moradores de uma vila, que deveriam continuar lá nas quests seguintes, somem quando a quest se resolve. O mesmo acontece com o capitão, que deveria continuar no posto para oferecer a próxima quest.

## Mudança

1. **O pré-requisito: `requires`.**
   - É um campo novo e opcional na quest: `"requires": ["quest:posto-manto-vermelho:RESOLVED"]`, com o marco (`milestone`) de outras quests.
   - Enquanto o pré-requisito não estiver cumprido no ramo, a quest fica fechada:
     - ela não oferece, e o `offer_fact` não entra na fala livre;
     - nenhuma presença dela surge, nem as de `START`;
     - nenhum passo dela é marcado.
   - No serviço, a conta usa o mesmo estado das quests que já existe (`state_of`), no mesmo ramo. A quest anterior precisa estar carregada; se não estiver, a quest com pré-requisito fica fechada e o verificador avisa.
   - **No jogo (ADR-0153):** os nós de entrada da árvore da quest ganham o gatilho `Global("INFAI_Q_<var da anterior>","GLOBAL",2)`, a mesma variável que a quest anterior já grava no save quando se resolve. É leitura de uma variável nossa, sem ação nova.
   - O verificador recusa:
     - um pré-requisito que aponte para a própria quest;
     - um ciclo entre quests;
     - um marco que não seja `quest:<id>:RESOLVED`.
2. **O diálogo juntado.**
   - O `build_quest_dialogs.py` passa a aceitar várias quests (`--quest` repetido, ou a pasta da campanha).
   - Ele junta numa só `<CRE>.DLG` as árvores que a mesma criatura tem nas várias quests.
   - **A ordem dos estados de entrada:** primeiro os da quest mais adiantada na cadeia (a que tem pré-requisito), depois os da anterior. Assim, quando a quest 1 está resolvida, o capitão abre a conversa da quest 2.
   - **As entradas não se sobrepõem.** Uma entrada da quest anterior que só espera o próprio fim (estado RESOLVED) ganha `!Global("INFAI_Q_<var da seguinte>","GLOBAL",n)` para cada estado em que a quest seguinte tem entrada para a mesma criatura. Assim, o resultado não depende da ordem em que o motor lê os gatilhos. A prova P1 confere isso no jogo.
   - As frases continuam no mesmo registro do `dialog.tlk`, e cada quest mantém as próprias variáveis (`INFAI_Q_*`, `INFAI_S_*`).
   - O verificador recusa duas quests que usem a mesma `var` de diálogo.
3. **A presença que fica: `until: NEVER`.**
   - É um valor novo para o `until`: a presença não sai quando a quest se resolve.
   - Ela continua saindo quando a quest falha, se for refém ou vigia (ADR-0152).
   - Serve para os moradores de uma vila e para quem precisa continuar no lugar para a quest seguinte.
4. **Quem fala numa quest pode ter sido posto lá por outra.**
   - O `giver` e os nós do diálogo podem usar uma pessoa cuja presença é de uma quest do `requires`, desde que ela fique em cena (`until: NEVER`).
   - Assim, na quest 2, o Garret é o mesmo Garret da quest 1, que fica no posto. Não surge um segundo Garret.
   - O verificador confere que a presença existe na quest anterior e que fica em cena.

Nenhum modelo de ação novo entra na ponte. O `Global(...)` dos nós de entrada já é usado pelo diálogo do jogo (ADR-0153).

## Na campanha do Vale

- **Quest 1, "O Posto do Manto Vermelho"** (local):
  - o `garret` ganha `until: NEVER`;
  - as sentinelas e os refugiados continuam como estão: saem no fim, como hoje.
  - É uma mudança na quest já aprovada. O mantenedor confere de novo no teste da quest 2.
- **Quest 2, "A Erva de Corm Orp"** (local):
  - ganha `requires: ["quest:posto-manto-vermelho:RESOLVED"]`;
  - perde a própria presença do `garret`;
  - a Alliya e os 12 moradores de Corm Orp ganham `until: NEVER`.

## Provas no laboratório

- **P1, a ordem dos estados de entrada:** num `IAGARRET.DLG` juntado, com a quest 1 resolvida no save, o Garret abre a conversa da quest 2. Com a quest 1 ainda aberta, ele abre a conversa da quest 1.
- **P2, o pré-requisito:** num save com a quest 1 aberta, ir a Corm Orp não põe ninguém da quest 2 em cena e não registra nenhum passo dela. Depois que a quest 1 se resolve, os moradores e a Alliya surgem na próxima entrada.
- **P3, a presença que fica:** depois que a quest 2 se resolve, a Alliya e os moradores continuam em Corm Orp, e o Garret continua no posto.
- **P4, o save antigo:** um save de antes do fim da quest 1, recarregado, volta a fechar a quest 2 (as variáveis vêm do save, ADR-0153).

## Testes

- `parse_quest` com `requires` válido, apontando para a própria quest, em ciclo e com marco mal formado;
- `wanted()` com o pré-requisito cumprido e não cumprido, e com `until: NEVER` antes e depois do fim;
- a oferta e o `offer_fact` fechados enquanto o pré-requisito não se cumpre;
- `compile_tree` com o gatilho do pré-requisito nos nós de entrada;
- a junção de duas árvores da mesma criatura: a ordem dos estados de entrada, as variáveis separadas e a recusa de duas quests com a mesma `var`;
- o `giver` posto por uma quest do `requires`.

## O que não muda

- As quests que não usam `requires` nem `until: NEVER` funcionam como hoje.
- O formato continua `infinity-ai.narrative-quest.v1`, porque os campos novos são opcionais.
- O material da campanha continua local; no repositório entram só o código, os testes e esta CR.
