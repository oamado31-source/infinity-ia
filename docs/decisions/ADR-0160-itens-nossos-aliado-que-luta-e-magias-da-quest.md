# ADR-0160 — Itens nossos, um aliado que luta e magias lançadas pela quest

**Estado:** APROVADA (mantenedor, 2026-12-13), com as decisões:
- **D1:** o símbolo fica só como símbolo de Helm por enquanto. O símbolo real não é revelado ainda;
- **D2, D3 e D4:** na opção recomendada;
- **D5:** imunidade à cegueira.

**Origem:** as peças 3, 4 e 5 da quest "O Posto do Manto Vermelho", a primeira da campanha do Vale do Pôr do Sol. Na fase 2 da proposta (D9), elas são testadas com uma quest de teste antes de montar a quest v1:
- **peça 3:** a carta de Maurandyr e o símbolo de Helm com encaixe, como itens nossos;
- **peça 4:** Garret lutando do lado do grupo;
- **peça 5:** os assassinos lançando Darkness, e Lhorvak, as magias de clérigo.

**Relaciona-se com:**
- ADR-0136 (gateway e módulo, ações de modelo fixo);
- ADR-0137 e ADR-0141 (gerador de criaturas, fichas locais, `--carry`);
- ADR-0142 (combate com os scripts do próprio jogo; "nada de BAF nosso");
- ADR-0152 (protegidos e `ASSAULT`) e ADR-0153 (falas no `dialog.tlk`);
- CR-2026-030 (dados do jogo fora do repositório) e CR-2026-039 (nomes no `dialog.tlk`).

**Gate:** etapa 1, single player, save descartável, com uma quest de teste no posto (`IA0010`).

## O que a leitura da build mostrou (2026-12-13)

- **Os itens:**
  - "Carta" existe em vários itens do jogo (`OHNNOTE2` e os `SCRL2I` em diante);
  - "Símbolo Sagrado de Helm" existe como `BELT13`, um item que se equipa.
  - Nenhum deles serve como está: o nome, o texto e o efeito são do jogo.
- **As magias dos scripts genéricos:** a leitura dos números de magia dentro dos scripts dá isto (a conferir no jogo):
  - `PRIEST1` lança Comando, Constrição e Imobilizar Pessoa;
  - `PRIEST4` lança também Animar Mortos, Glifo de Proteção e Convocar Animais;
  - `PRIEST5` e `PRIEST6`, Golpe Flamejante;
  - os scripts de ladrão (`THIEF`, `THIEF3`, `THIEF4`) e o `WTASIGHT` não lançam magia;
  - **nenhum** lança Silêncio, Dissipar Magia, Oração ou Causar Ferimentos Graves, quatro das seis magias de Lhorvak.
- **A Darkness (`BSDARK01`):**
  - é uma habilidade inata do mod Balduran's Seatower, com alvo numa criatura e alcance 90;
  - no alvo, ela põe cegueira, a nuvem negra, -1 na CA e -1 no acerto, por 1 a 4 rodadas;
  - só o script de uma criatura do próprio mod (`BSTANAR`) a lança. Nenhum script genérico a lança.
- **Lutar no Escuro** (pergunta do mantenedor, 2026-12-13):
  - a perícia existe no AD&D 2ª edição: *Livro do Jogador*, capítulo 5 (p. 87 do PDF), nos grupos Ladino e Homem de Armas, com 2 pontos;
  - na escuridão total, a penalidade de ataque cai de -4 para -2, e sob a lua ou as estrelas fica em -1. O escuro não piora a CA no corpo a corpo, mas piora contra ataques à distância. Contra criaturas invisíveis, a penalidade também fica em -2;
  - o *Dungeon Master's Guide* revisado (p. 257, tabela 72) dá os graus de escuridão e diz que o escuro anula os bônus de dano que dependem da visão, como o ataque furtivo;
  - **o jogo não tem nada parecido:** nenhum texto do `dialog.tlk` (pt-BR nem inglês) fala de lutar no escuro ou às cegas.
- **Os grupos que lutam:** só uma presença com `hostile_from` entra neles. Uma magia do grupo sobre uma presença sem `hostile_from` não a provoca.

## Decisão

### 1. Itens nossos (peça 3)

- **Um bloco `items` no arquivo local da quest**, com:
  - `resref` nosso (`IA` e até 6 letras, como as criaturas);
  - `like`: um item do jogo usado só como molde, para os ícones e o tipo;
  - o nome e a descrição, identificados e não identificados;
  - `lore`: o conhecimento que identifica o item.
- **A cópia** (`build_quest_items.py`, nova):
  - leva os ícones e o tipo do molde, com o nosso nome e o nosso texto;
  - fica sem habilidades, sem efeitos (equipar não faz nada) e sem preço;
  - os textos vão ao `dialog.tlk` pelo mesmo caminho das falas (ADR-0153);
  - o arquivo vai só para `override\IA*.ITM`, com o jogo fechado, e para um registro local. Nada do item vai para o repositório, porque ele nasce de um arquivo do jogo (CR-2026-030).
- **O `--carry` aceita um item nosso** no override. Como o diário de Sarevok (ADR-0141), o item cai no chão quando quem o carrega cai.
- **Os textos são do mantenedor** e ficam no arquivo local da quest, como o resto do material da campanha.

### 2. Um aliado que luta (peça 4)

- **`build_templates.py --ally`** grava a criatura como aliada (EA 4, o círculo verde).
  - Com `WTASIGHT` na ficha, ela ataca os inimigos que vê.
  - Não entra no grupo, não é controlada pelo jogador e não divide o XP.
- **Ela nunca entra num grupo que luta:** não tem `hostile_from`, então as magias do grupo sobre ela não a provocam. Um teste garante isso.
- **Garret é protegido** (`fail.hostages`): se ele morrer, a quest falha (D7 da proposta).

### 3. Magias lançadas pela quest (peça 5)

- **Uma operação nova, `CAST`:** a presença ganha:
  - `casts`: até 3 pares de magia e alvo, sendo o alvo `NEAREST_ENEMY` ou `SELF`;
  - `cast_at`: `ACCEPTED` ou um passo.

  Quando o ponto é atingido e todas as cópias estão no mapa, o diretor pede `CAST`, uma vez por criação (regra `CAST`).
- **No módulo:**
  - para cada viva com o nome, enfileira, em ordem, `SpellRES("<SPL>",NearestEnemyOf(Myself))` ou `SpellRES("<SPL>",Myself)`, uma ação do próprio jogo, de modelo fixo;
  - o `SpellRES` exige a magia memorizada, então não há magia de graça.
- **No arquivo da quest:** `"cast": {"at": "<ACCEPTED ou passo>", "spells": [{"spell": "<SPL>", "target": "NEAREST_ENEMY" ou "SELF"}]}`.
- **A validação:**
  - **no verificador da quest** (`check_quest.py`): a magia tem de estar entre as da ficha da criatura, lidas no registro dos templates do laboratório;
  - **no gateway e no módulo:** o alvo tem de ser um dos dois, a magia tem o formato de um resref, e o nome tem de ser nosso (`INFAI_*`) e conhecido do ramo;
  - **no jogo:** o `SpellRES` não lança o que a criatura não tem memorizado.
- **A confirmação** (ajustada na implementação, como o `ATTACK`): o módulo responde `DONE`, com quantas vivas receberam a ordem.
  - O diretor pede uma vez por criação: depois de um `CAST` confirmado, não pede de novo.
  - Se a magia não sair no jogo, nada a repete.
  - A prova no jogo confere se ela sai.
- **Quem luta só lança depois de hostil:** com `hostile_from`, o `CAST` espera o `SET_HOSTILE` confirmado. Como neutro, a criatura não teria inimigo para mirar.
- **A segurança:** um teste estático garante o `SpellRES` só nesse modelo, e nenhum `ForceSpell` nem `ReallyForceSpell` no módulo.
- **A luta continua com os scripts do jogo:**
  - os assassinos com `THIEF`, `GPSHOUT` e `WTASIGHT`;
  - Lhorvak com `PRIEST1` (Comando e Imobilizar Pessoa), `GPSHOUT` e `WTASIGHT`.

### 4. Lutar no Escuro (D5)

- **Na ficha local:** a perícia entra como `blind_fighting: true`, com a fonte.
- **No motor:** vira imunidade à cegueira, gravada na própria criatura como um efeito permanente: o efeito 101, imunidade ao efeito, sobre o efeito 74, cegueira.
- **O que isso muda:** os assassinos não ficam cegos, nem pela Darkness nem pela Cegueira do grupo. Os outros efeitos da Darkness, como a nuvem, -1 na CA e -1 no acerto, continuam valendo.
- **Fica mais forte que a regra do livro,** que só reduz a penalidade a -2. A escolha foi do mantenedor.

### 5. O símbolo (D1)

- O item é o "Símbolo Sagrado de Helm", identificado, com um texto de símbolo de Helm.
- O símbolo de Iyachtu Xvim não aparece nesta quest. Uma quest futura pode revelá-lo.

## As decisões do mantenedor (2026-12-13)

- **D1, o segredo do símbolo:** fica só como símbolo de Helm, sem revelar o símbolo real nesta quest.
- **D2, o aliado:** aliado (EA 4), com o círculo verde, lutando sozinho com `WTASIGHT`.
- **D3, as magias que os scripts não lançam:** a operação `CAST`.
- **D4, Lhorvak na traição:** Oração em si mesmo e Imobilizar Pessoa no inimigo mais próximo. Depois, o `PRIEST1` segue com Comando e Imobilizar Pessoa.
- **D5, Lutar no Escuro:** imunidade à cegueira.

## Consequências

- Uma quest pode dar ao grupo um item com texto próprio: uma carta, uma prova, uma pista.
- Uma criatura nossa pode lutar do lado do grupo.
- Uma quest pode mandar uma criatura nossa lançar uma magia num ponto marcado da história. A inteligência de combate continua a dos scripts do jogo.
- A magia lançada não muda a regra de segurança do módulo: ele continua executando só ações do próprio jogo, de modelo fixo, em criaturas nossas.

## Verificação

- **Testes:**
  - o item copiado leva os ícones e o tipo do molde, com os nossos textos, sem efeitos e sem habilidades;
  - o molde ausente e o resref fora do padrão são recusados;
  - o `--carry` aceita um item nosso;
  - o aliado nasce com EA 4 e nunca entra num grupo que luta;
  - `blind_fighting` grava a imunidade à cegueira na criatura;
  - o `CAST` recusa um alvo fora do enum, um resref fora do formato e um nome do jogo;
  - o pedido sai uma vez por criação, só no ponto marcado;
  - o módulo, com motor simulado, enfileira o `SpellRES` só nas nossas vivas, na ordem pedida, e responde quantas receberam a ordem;
  - o verificador da quest recusa uma magia fora da ficha da criatura;
  - o teste estático garante que não há `ForceSpell` no módulo.
- **No jogo, com uma quest de teste no posto:**
  1. a carta e o símbolo estão no corpo de quem os carrega, caem quando ele cai, e o texto aparece ao examinar;
  2. o símbolo aparece como símbolo de Helm (D1);
  3. Garret tem o círculo verde e ataca os inimigos sozinho;
  4. uma Bênção do grupo sobre Garret não o torna hostil;
  5. os assassinos lançam a Darkness no ponto marcado, e a nuvem aparece sobre o alvo;
  6. uma Darkness ou Cegueira lançada sobre um assassino não o cega (D5);
  7. Lhorvak lança as magias da D4 na traição;
  8. uma magia que a criatura não tem memorizada não é lançada.
