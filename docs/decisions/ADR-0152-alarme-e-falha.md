# ADR-0152 — O vigia que dá o alarme e a quest que falha

**Estado:** APROVADA (mantenedor, 2026-11-28: "Aprovar como proposta", D1 a D5 na opção recomendada).
- Peças 4 e 5 da quest "Os Reféns da Estrela de Waukeen" (proposta aprovada em 2026-11-26).
- O mantenedor pediu esta ADR antes do primeiro teste da quest.

**Relaciona-se com:** ADR-0134 (marcos e confiança), ADR-0136 (gateway), ADR-0138 (presenças), ADR-0140 (contagem), ADR-0142 (hostis), ADR-0145 (chegada preparada), ADR-0146 (passagens e `WHERE`), ADR-0148 (andar até um ponto), SPEC-013, CR-2026-038.

**Gate:** etapa 1, laboratório, single player.

## Contexto

O mantenedor pediu em 2026-11-28, para a quest dos reféns:
- **Um pirata neutro em cada convés,** "com medo", que foge e muda de convés. Se isso acontecer, os reféns morrem e a quest falha.
- **Doran avisa que é infiltração:** a mensagem dos piratas ameaça matar os reféns se tentarem libertá-los. Ele não sabe dos vigias.
- **No barco a remo o grupo não é visto.** Só quando sobe a bordo os piratas o percebem e atacam, e o vigia tenta fugir.
- **No porão não há vigia,** porque a capitã está lá. Ao avistar o grupo, os piratas correm para a cela e atacam os reféns, e a capitã solta o efreeti. Se um refém morrer, a missão falha.

**O que o sistema não fazia:**
- uma quest só terminava bem;
- nenhuma criatura nossa andava até um ponto depois de criada;
- o serviço não lia onde estava uma criatura nossa;
- nenhum passo se cumpria pelo lugar exato do líder dentro de uma área.

## Decisão

### 1. Na quest (`narrative-quest.v1`)

**Presença com `lookout` (o vigia):**
```json
"lookout": {"watch": "piratas-conves", "to": {"x": 1292, "y": 992}, "radius": 60}
```
- **`watch`:** outra presença da mesma área, que não é vigia.
- **`to`:** o ponto aonde ele corre (o alçapão ou a cela).
- **`radius`:** a distância que conta como "chegou", de 30 a 120 px.
- **Regras:** o vigia nunca tem `hostile_from`, e uma quest com vigia precisa de `fail`.

**`fail`:**
- `{"fact", "journal", "hostages"}`: a fala de quem deu a quest depois da falha, a linha do diário e as presenças cuja morte faz a quest falhar.

**Presença com `assault`** (ajuste do mantenedor):
- `{"targets": [presenças]}`, de 1 a 4 presenças da mesma área.
- Quando a presença fica hostil, ela recebe uma vez a ordem de atacar esses alvos.
- Só presença com `hostile_from` pode ter `assault`.

**Presença com `spots`** (achado do teste, 2026-11-28):
- uma lista de `{"x", "y"}`, um ponto por cópia;
- as cópias continuam nascendo no mesmo instante (ADR-0143), cada uma no seu ponto, e as que faltam nascem nos últimos pontos;
- **motivo:** os piratas nasciam em fila, 40 px um do outro.
- Pontos de cada convés, andáveis e alcançáveis, escolhidos longe do barco, dos alçapões e da cela.

**Passo `reach`:**
- `{"area", "x", "y", "radius", "away"}`, com raio de 30 a 200 px.
- **Como se cumpre:** quando um membro **vivo e visível** do grupo está a até `radius` px do ponto, ou, com `away`, a mais do que isso (fora do barco).
- **Escondido ou invisível não conta** (STATE.IDS 0x10 e 0x400000): ninguém o vê, e a infiltração continua possível.
- **No navio:** o ponto é o barco (1463, 1142), com raio de 120 px e `away`. Quem aparece no convés, em qualquer lugar, é visto.
- **`seen`** (`{"area", "seen": true}`, teste 2026-11-30): um membro visível em qualquer lugar da área; é o meio do navio e o porão, onde não há barco de onde sair.
- **Achado do teste (2026-11-28):**
  - a primeira versão olhava só o líder, perto do alto da escada;
  - Imoen subiu escondida e saiu das sombras no convés, com o líder ainda no barco, e os piratas não reagiram.

**Marco:**
- `quest:<id>:FAILED`, que a curadoria pode ligar a uma confiança (ADR-0134).
- Doran passa a `DESCONFIADO` (D4).

### 2. O estado `FALHOU` (`quests/narrative.py`)

- **`NarrativeQuestFailed`:** gravado uma vez por ramo, com o motivo (`ALARM:<vigia>` ou `HOSTAGE_LOST:<presença>`), junto do marco `FAILED`.
- **A quest fecha:** nenhum passo anda e não há entrega.
- **Quem deu a quest** passa a ter o `fail.fact`, marcado "(agora)" para que a notícia apareça na fala.
- **O diário** recebe `fail.journal` na próxima fala pela caixa.
- **Carregar um save de antes** devolve a quest, como todo evento da campanha.

### 3. No diretor de presenças (`quests/presence.py`), sempre pelo código

| Regra | Quando | O que faz |
|---|---|---|
| `RUN` | a presença vigiada ficou hostil, ou perdeu um dos seus (D1, com o ajuste do mantenedor) | o vigia corre até o ponto, uma vez por criação |
| `LOOK` | enquanto o vigia corre e está vivo | pergunta onde ele está, a cada ~2 s de jogo |
| `ALARM` | o último ponto lido está a até `radius` do alvo (D2) | a quest falha |
| `HOSTAGE_WATCH` | com a quest aberta, a cada ~6 s | conta os reféns |
| `HOSTAGE_LOST` | um refém a menos, antes de serem libertados | a quest falha |
| `ASSAULT` | a presença com `assault` ficou hostil, e algum alvo já foi criado e está vivo | ordena o ataque aos alvos, uma vez por criação |

- **A falha vem antes de tudo.** Depois vêm a hostilidade e a corrida.
- **As contagens se revezam, a mais antiga primeiro.** Nos testes, a contagem dos piratas tomava todos os ciclos e os reféns nunca eram contados.
- **Depois da falha (D3):**
  - a quest não quer mais o vigia nem os reféns, e a remoção de sempre os tira, também no plano de chegada;
  - os piratas ficam, e as passagens continuam abertas para o grupo sair.
- **O passo `reach`:** o serviço pergunta onde estão os membros visíveis do grupo (`WHERE` do grupo, só leitura) a cada ~2 s, enquanto o passo está aberto na área do grupo. Faz uma ação por ciclo, como sempre.

### 4. No gateway e no módulo (modelo fixo, com recibo)

| Operação | O que faz | Recibo |
|---|---|---|
| `RUN` (nova) | `MoveToPoint()` nas nossas vivas com o nome | quantas receberam a ordem (0: nenhuma viva) |
| `WHERE` com nome | onde está a nossa viva com o nome | quantas há e o ponto da primeira |
| `WHERE` do grupo (`INFAI_PARTY_NEAR`/`_FAR`, com ponto) | o membro vivo e visível do grupo mais perto (ou mais longe) do ponto | quantos contam e o ponto dele |
| `ATTACK` (nova, ajuste) | `Attack()` das nossas com o nome contra nossas com os nomes-alvo; os atacantes se dividem entre os alvos vivos | quantos receberam a ordem (0: nenhum alvo vivo) |

- Só nomes nossos (`INFAI_*`) que o ramo conhece.
- O ponto é validado pelo código.
- A contagem do ramo passa a contar também com `RUN` e `WHERE`.

### 5. A quest dos reféns

- **No barco:** chegar ao convés superior (`a-bordo`) não deixa ninguém hostil.
- **Ao pisar no convés (`no-conves`):** os piratas atacam, e o vigia corre para o alçapão.
- **No convés do meio:** a chegada (`no-meio`) vira os piratas, e o vigia corre para o alçapão do porão.
- **No porão, sem vigia** (ajuste do mantenedor, que substitui a D5):
  - a chegada (`no-porao`) vira os 4 piratas, a capitã e o efreeti, que a capitã solta da garrafa;
  - os piratas recebem a ordem de atacar Ilvara e os marinheiros;
  - a conversa da garrafa saiu.
- **Roteiros de combate:**
  - piratas dos conveses, capitã e efreeti lutam com `GPSHOUT` e `WTASIGHT`;
  - os piratas do porão não têm roteiro, para não trocarem os reféns pelo grupo;
  - os vigias também não têm roteiro, porque só correm.
- **Quantidade:** 6, 6 e 4 piratas (os 6 incluem o vigia), mais a capitã e o efreeti.
- **Doran avisa da ameaça,** com a infiltração como missão. Ele não fala dos vigias.

### 6. O verificador (SPEC-013, §9)

- **Erros novos:**
  - `REACH`: formato ou raio;
  - `LOOKOUT`: formato, `watch` inválido, de outra área ou outro vigia, e vigia com `hostile_from`;
  - `FAIL`: formato, refém que não é presença, quest com vigia sem `fail`;
  - `ASSAULT`: formato, alvo que não é presença ou está em outra área, `assault` sem `hostile_from`.
- **Aviso novo:** `fail` sem reféns.
- O carregador recusa as mesmas quests (REQ-QAUTH-002).

## Achados do teste no jogo (2026-11-28), corrigidos antes do merge

| Visto no jogo | Correção |
|---|---|
| Imoen subiu escondida, saiu das sombras no convés e os piratas não reagiram (o passo olhava só o líder) | `reach` por membro **visível** do grupo, com `away` (fora do barco); `WHERE` do grupo no módulo |
| Piratas em fila | `spots`, um ponto por cópia |
| Ataque ou magia lançados do barco não acordavam ninguém | a contagem diz quantos o jogo deixou hostis; pirata ferido ou morto **provoca** a presença: ela fica hostil antes do seu ponto e o vigia corre; os piratas do convés são contados já com o grupo no barco |
| O vigia corria calado | `lookout.shout`: ele grita uma frase do próprio jogo sobre a cabeça ("Intrusos! Às armas!", strref 67322) |
| A falha só aparecia na próxima conversa | **`NOTICE`** (nova): a linha da falha vai na hora para o registro de mensagens do jogo (`Infinity_DisplayString`), só texto da quest |
| Doran mostrou linhas do diário de passos de outra jogada | a caixa só mostra passos de uma quest aceita naquele ramo |
| Tobin se dizia "Pescador" e não sabia da missão | a curadoria das pessoas nossas tem `display_name`; o serviço usa esse nome no prompt e o manda à caixa, que o mostra no título |
| Tobin falava em levar o resgate e nos vigias | o fato dele passou a ser só o barco, à noite, sem ninguém saber |
| Emaranhar prendeu piratas e ninguém reagiu (o jogo só deixa hostil quem sofre dano) | a contagem também conta como provocado o pirata ferido, com estado de incapacidade (preso, dormindo, atordoado, em pânico, silenciado, lento, cego, envenenado) ou com mais efeitos ativos do que na primeira contagem |
| Grupo e piratas lutavam em cima do mar | o mar era o código 6 do mapa de busca (água por onde se anda); passou a 12, água intransponível, como nas Docas do próprio jogo (AR0300, AR0500); só o navio e o barco a remo são chão |
| (2026-11-30) Emaranhar lançado do barco ainda não acordava ninguém | o serviço gastava todos os ciclos perguntando onde o grupo estava (passo `reach`) e nunca contava os piratas; agora a pergunta e as presenças se alternam a cada ciclo |
| (2026-11-30) O vigia ficou parado 22 s enquanto o convés lutava, e não podia ser atacado | ele corre no instante em que o ponto vira o convés, antes do `HOSTILE` dos piratas; ao correr, fica hostil (`Enemy()`, o mesmo do `SET_HOSTILE`), e o grupo pode matá-lo antes da escotilha |
| (2026-11-30) Depois do alarme, o vigia ficava quase um minuto parado na escotilha | some na hora do alarme (`DESPAWN`), como quem desceu |
| (2026-11-30, 2ª rodada) Emaranhar ainda não provocou; os piratas só viraram quando um foi atacado | o módulo lê a cada 200 ms a ação atual de cada membro do grupo; uma magia com alvo numa criatura nossa, ou num ponto a até 250 de uma delas, a deixa provocada (vale com ou sem teste de resistência) |
| (2026-11-30, 2ª rodada) O grupo matou o convés e o vigia antes de pisar nele; o serviço tentou virar piratas mortos, travou a presença e recriou o vigia | virar ninguém (`NOT_FOUND`) vira uma contagem, e a queda é vista; quem luta ou foge nunca é recriado depois de completo |
| (2026-11-30, 3ª rodada) Emaranhar do barco foi visto na contagem (3 piratas provocados), mas só o vigia virou; os piratas viraram 2 min depois | o serviço mandava, um por ciclo, a fuga do vigia, o ponto do grupo e a sincronização do save antes do `HOSTILE`. Agora o que o grupo vê na hora (`ALARM`, `HOSTAGE_LOST`, `RUN`, `HOSTILE`, `ASSAULT`) sai antes do resto, em sequência no mesmo ciclo |
| (2026-11-30, 4ª rodada) Emaranhar provocou, o vigia correu e o `HOSTILE` saiu em sequência, mas só 4 dos 5 piratas viraram; o serviço não confirmou e travou o convés | o módulo repete `Enemy()` em quem ficou calmo, até 3 vezes, 1 s cada, antes de responder; o serviço aceita a hostilidade parcial (pelo menos uma), e quem sobrar o jogo vira quando atacado |
| (2026-11-30, 4ª rodada) Imoen desceu sozinha e visível ao meio e só foi vista 70 s depois | o batedor passou e as presenças do meio nasceram (criadas por ela); a demora era o serviço gravando o passo no save duas vezes antes de olhar o ponto. Agora o ponto (`reach`) vem antes da sincronização do save |
| (2026-11-30, 5ª rodada) Emaranhar do barco: os piratas viraram, mas 2 min depois, porque a provocação só era vista na contagem do serviço | decisão do mantenedor: o serviço grava `override/INFAIFGT.lua` com os grupos nossos que lutam (`hostile_from`, quest aberta; só nomes nossos); o módulo confere a cada 200 ms e, quando um deles é provocado (alvo de magia do grupo, preso, ferido ou enfeitiçado), vira o grupo todo na hora com `Enemy()`, como o jogo faz com um grupo atacado. O serviço confirma na contagem seguinte e manda o vigia correr. É a única ação que o módulo faz sem pedido. No mesmo teste os piratas viraram na hora, mas o vigia ficou parado à espera do serviço; a lista passou a levar o vigia de cada grupo e o ponto dele, e o módulo o manda correr (hostil) no mesmo instante, uma vez por área; o serviço confirma, grita a frase e vigia a corrida como antes |
| (2026-11-30, 6ª rodada) Imoen desceu escondida ao meio, a tela voltou ao convés (onde estava o grupo) e, quando ela saiu das sombras, os piratas do meio não reagiram | o serviço só olha a área da tela. A lista dos grupos que lutam marca os que viram ao ver alguém (`seen`, passo ainda não feito), e o módulo olha toda área com alguém do grupo: um membro vivo e visível ali vira o grupo e manda o vigia correr, mesmo fora da tela. No mesmo teste, no convés: Imoen subiu escondida, saiu das sombras fora do barco e ninguém reagiu (com o jogo pausado o relógio para, e o ponto do serviço espera); a lista passou a levar também o ponto do passo (o barco, raio 120, `away`), e o módulo vê do mesmo jeito: alguém visível fora do barco (visto no jogo: os piratas atacaram ao vê-la). A linha de diagnóstico passou a dizer o motivo (visto, ferida, estado, magia, efeitos), e os efeitos de quem acabou de nascer têm 3 s para chegar antes de contarem |
| (2026-11-30, 7ª rodada) Os piratas cercavam o grupo e ninguém alcançava o vigia, que só não chegou à escotilha porque ficou preso no Emaranhar | decisão do mantenedor: o vigia vira hostil na hora, **grita parado** a frase do `lookout.shout` e só corre 3 s depois (a lista dos grupos leva a frase). A corrida pedida pelo serviço espera o fim do grito, e o grito do serviço não se repete |
| (2026-11-30, 8ª rodada) As linhas do diário da chegada ao navio e do convés apareceram mais de um minuto depois; o grito do vigia não foi visto | a sincronização com o save esperava o relógio do jogo (parado na pausa) e os ciclos livres; agora um passo feito pelo código depois da última leitura a torna devida na hora, no mesmo ciclo do ponto. O grito: o módulo registra se a exibição falhar, e o grito do serviço volta a ser mostrado também |
| (2026-11-30, 9ª rodada) O grito apareceu e tudo funcionou; o diário ainda lento: cada passo eram dois pedidos ao jogo (variável e linha), uns 8 s cada | operação nova **`WRITE`**: as linhas do diário e as variáveis de uma vez, em ordem (a linha antes da variável), com os mesmos modelos fixos e as mesmas checagens (só `INFAI_*`, só frases do `dialog.tlk`, até 16); confirmada quando cada variável lida de volta é a pedida |
| (2026-11-30, 9ª rodada) No porão: o efreeti não apareceu (só foi criado depois de toda a luta) e o ataque aos reféns saiu 3 min depois, contra o último pirata; Ilvara seguia presa | a criação de quem luta, depois do seu ponto (o efreeti), passou a urgente; a lista dos grupos leva os alvos do `assault`, e o módulo manda o grupo atacar os reféns no instante em que vira, uma vez. No jogo, a primeira ordem saiu para ninguém (as recém-criadas ainda não estavam na área) e alguns piratas ficaram parados; a ordem só conta como dada quando alguém a recebe. O efreeti ainda veio uns 2 min depois do ponto: antes de criar, o serviço conta (`VERIFY`), e a contagem ia para o fim da fila; a contagem de quem luta e começa num passo passou a urgente também |
| (2026-12-01) Depois de um reinício, o serviço ficou mudo: a instalação não conferia com a fixada | o `INFAIFGT.lua` muda durante o jogo e faltava na lista de arquivos voláteis da impressão dos mods (como `INFAIARR` e `INFAIDOR`); entrou nela |
| (2026-12-01, pedido do mantenedor) O efreeti aparecia calmo e só virava depois; na entrega, Doran saía pela saída mais próxima | o grupo de quem luta continua vendo depois do seu ponto (qualquer membro visível na área), e o módulo vira quem aparece então, na hora; `leave` novo, **`DOOR`**: a presença anda de volta ao ponto onde apareceu e some ao chegar (ou no fim do prazo de 30 s) |
| (2026-11-30, pedido do mantenedor) Só o líder no ponto da passagem levava o grupo; um batedor furtivo não ia na frente | o líder parado no ponto leva o grupo todo, como antes; **outro membro passa sozinho** (mesma ação do jogo, só nele). Com o grupo dividido, quem cria as nossas criaturas é um membro do grupo naquela área (`CreateCreature` cria na área de quem age), e o plano de chegada espera qualquer membro na área, não só o líder |
| (2026-11-30, pedido do mantenedor) No meio e no porão os piratas viravam ao chegar, mesmo com o grupo escondido | passo `reach` com `seen` (`{"area", "seen": true}`): visto quando há um membro **visível** na área, e quem desce escondido ou invisível não conta. O vigia do meio fica na ponta oposta à escada e corre ao alçapão passando pelo grupo; no porão os piratas ficam além da escada, e o grupo chega entre eles e os reféns |

- **Operações e campos novos desta seção:** `NOTICE`; o campo `hostile` no recibo da `COUNT`; `name` na resposta da caixa (`INFAIRSP`).
- **Duas regras dos registros:** o grito e o aviso registram como causa só a quest, nunca a presença. Um aviso sem confirmação nunca trava o vigia, o que os testes acharam.

## Consequências

- Uma quest pode falhar por regra de código, com marco, diário e fala próprios.
- **O agente de quests passa a ter:**
  - vigias;
  - reféns;
  - passos por ponto (subir a bordo, cruzar uma ponte);
  - criaturas que correm para um lugar.
- **Fora desta ADR:**
  - piratas comuns que fogem pela moral do jogo não levam o alarme;
  - o efreeti hostil a todos;
  - a furtividade do jogo ainda não é lida: "visto" é pisar no convés, a hostilidade e a primeira baixa.

## Verificação

- **`tests/test_lookout_and_failure.py`:**
  - formato de `lookout`, `fail` e `reach`;
  - o vigia corre na primeira baixa, e só então;
  - ele corre quando os seus piratas ficam hostis;
  - morto no caminho, nada falha;
  - chegando ao ponto, a quest falha: o vigia e os reféns saem, os piratas ficam;
  - refém morto faz falhar;
  - depois da falha, a fala de quem deu a quest e o diário;
  - o passo `reach` por um membro visível fora do barco, e não por quem sobe escondido;
  - os piratas do porão atacam os reféns depois de ficarem hostis, uma vez;
  - o formato do `assault`.
- **`tests/test_actions.py`:**
  - `RUN` e `WHERE` com nome no módulo (Lua): a ordem de andar, o ponto lido, nenhuma viva;
  - `ATTACK` no módulo: os atacantes vão para o alvo vivo, nunca contra si mesmos;
  - `WHERE` do grupo no módulo: quem está escondido não conta, e ao sair das sombras passa a contar;
  - as cópias nascem cada uma no seu ponto (`spots`), e menos pontos que cópias é recusado;
  - pedidos estritos.
- **`tests/test_quest_authoring.py`:** os erros novos nomeados, e o carregador concorda.
- **Bateria:** `doran-fala-da-falha` passa 8 de 10.
- **No jogo:** junto do teste da quest dos reféns.
  - uma passada limpa, eliminando os vigias primeiro;
  - outra deixando um vigia chegar ao alçapão;
  - uma terceira com um refém morto.
