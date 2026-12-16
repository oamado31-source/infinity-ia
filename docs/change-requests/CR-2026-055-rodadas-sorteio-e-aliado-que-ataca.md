# CR-2026-055: rodadas, sorteio dos alvos, aliado que ataca e as pessoas da campanha local

Estado: APROVADA pelo mantenedor, 2026-12-15, depois da prova no jogo (quinto teste). Pedida pelas decisões do mantenedor na montagem da quest 1 do Vale do Pôr do Sol, "O Posto do Manto Vermelho".

Baseline: SPEC-013 e ADR-0140, ADR-0152 e ADR-0153 no `main` (`336a324`).

## Motivo

Na montagem da quest, o mantenedor decidiu duas coisas em 2026-12-15.

**Os ogros (M3):** eles "se dividem aleatoriamente entre os refugiados, como um ataque bárbaro para destruir tudo pela frente". Hoje:
- o `assault` (ADR-0152) reparte os alvos em rodízio fixo, na ordem da quest;
- ele aceita no máximo 4 alvos, e o posto tem 5 refugiados.

**A patrulha (M5):** ela "aparece algumas rodadas depois do início do combate, como se chegasse ao posto naquele momento, já hostil aos inimigos e atacando". Hoje:
- nenhum passo da quest é feito pelo tempo; os tipos são conversa, chegada, derrota e ponto;
- o `assault` só vale para quem fica hostil ao grupo, não para um aliado nosso.

Há ainda uma lacuna da evidência S3u. As curadorias do Garret e do Helmuth saíram do repositório e foram para a pasta local da campanha, mas nada lia essa pasta. Sem curadoria, o verificador recusa a quest, e os nomes do jogo não saem.

## Mudança

1. **O passo `wait`:** `{"wait": {"rounds": N}}`, de 1 a 20 rodadas, com `after` obrigatório.
   - O serviço marca o passo feito quando se passaram N rodadas de tempo de jogo (90 tiques, 6 s cada) desde o último passo de `after`.
   - Isso só vale com a quest aceita, não resolvida e não falhada. Como a morte de um protegido faz a quest falhar, a ajuda só chega enquanto eles vivem.
   - É uma conta local, sem escrita no jogo. No diálogo do jogo (ADR-0153), o passo vai para o save como os outros passos feitos pelo código.
2. **O sorteio dos alvos:** `assault` aceita `"pick": "RANDOM"`, com até 8 alvos.
   - O serviço sorteia a ordem uma vez por ramo, com uma semente do ramo, da quest e da presença. O mesmo ramo dá sempre o mesmo sorteio, e um load que cria ramo novo sorteia de novo.
   - O serviço manda ao jogo no máximo 4 alvos vivos, e o jogo os reparte entre as cópias, uma para cada. O sorteio não muda o módulo do jogo (a mudança do item 5 é outra).
   - Sem `pick`, continua tudo como na ADR-0152.
3. **O aliado que ataca:** uma presença sem `hostile_from` pode ter `assault`.
   - Assim que surge, ela recebe uma vez a ordem de atacar os alvos vivos, como os piratas da ADR-0152.
   - Os alvos de um aliado precisam ser presenças que lutam (com `hostile_from`): um aliado nunca ataca um protegido.
4. **As pessoas da campanha local:** `load_with_campaigns` lê as curadorias do repositório e as de `~/.infinity-ai/campaigns/*/npcs/`.
   - A regra de conferência é a mesma, e as do repositório têm prioridade.
   - Só as ferramentas do laboratório usam esse leitor: o serviço, o verificador de quests e os nomes no `dialog.tlk`.
   - O leitor do repositório não muda. Assim, os testes não dependem do que está na máquina, e o material do mantenedor continua fora do repositório.
5. **Depois do primeiro teste no jogo (2026-12-15)**, com o mantenedor:
   - **A ordem de ataque vem primeiro:** antes do `Attack`, o módulo do jogo limpa a fila da criatura com `ClearActions(Myself)`, uma ação do próprio jogo (INSTANT.IDS). Na fila, o ataque esperava o que a criatura já fazia.
   - **O aliado que chega para lutar é urgente:** a presença com `assault` que surge depois de um passo (a patrulha) passa à frente das contagens. No teste, ela esperou 70 s atrás da contagem dos protegidos.
   - **A queda de quem luta é contada antes:** a contagem da queda de quem luta conta como duas rodadas mais antiga, e o protegido que nunca foi contado entra como recém-vencido. No teste, os seis protegidos foram contados antes da queda dos assassinos, e os ogros chegaram dois minutos atrasados. Os protegidos continuam tendo a sua vez durante a luta.
   - **`here` e `away` no `when` do diálogo (ADR-0153):** um nó pode pedir que uma presença da quest esteja na área (`here`) ou não (`away`), pelo nome de script. No jogo, vira o gatilho `Exists("INFAI_...")`, do próprio jogo, só leitura. Ele entra no conjunto fechado de linhas do DLG, só com nomes nossos. No teste, a sentinela disse que o capitão estava fora com ele ali.
   - **`when: NIGHT_UNTIL_ACCEPTED`:** a presença aparece só de noite até a quest ser aceita e, depois do aceite, fica de dia e de noite. É o comandante que sai com a patrulha de dia e não pode sumir ao amanhecer no meio da luta. `ANY` e `NIGHT` não mudam.
6. **O script dos aliados (terceiro teste, 2026-12-15):** os cavaleiros da patrulha surgiram e atacaram o grupo, o Garret e as sentinelas.
   - **A causa está nos scripts do próprio jogo.** O `WTASIGHT` tem o bloco `AttackedBy([GOODCUTOFF])` e `!Allegiance(Myself,ENEMY)`, que leva a `Enemy()`: um aliado atingido pelo grupo ou por outro aliado (no escuro, numa magia de área) vira inimigo. Os outros aliados então o atacam, e a cadeia vira o grupo inteiro.
   - O `GPSHOUT` também tem `Enemy()` quando a global `attackSpellcaster` está ligada.
   - **Os aliados das quests usam só o `FIGHTER3`.** É do próprio jogo: ataca o inimigo mais próximo, à distância ou corpo a corpo, responde a pedidos de ajuda e não tem nenhum `Enemy()`. Eles ficam sem o `GPSHOUT`.
   - A ADR-0160 não muda (o aliado continua nascendo com EA ALLY). Isto é a escolha do script na ficha, que é local.
7. **O alvo longe (quarto teste, 2026-12-15):** os ogros da segunda onda surgiram nos cantos, viraram e receberam a ordem de atacar, mas ficaram parados.
   - **A causa:** o `Attack` do jogo só acha o alvo no alcance da visão de quem ataca, e os refugiados estavam a mais de 1000 px. No laboratório, o mesmo ogro andou com um `MoveToPoint`.
   - **A correção:** quando o alvo está a mais de 300 px, quem ataca anda antes até o ponto onde ele está, com o `MoveToPoint` de modelo fixo da ADR-0148, e ataca de lá. Vale também para os aliados mandados contra as nossas que viraram.
   - Não entra nenhum modelo de ação novo.

## Na quest 1 do Vale

- **De dia:** o Garret está fora com a patrulha (`NIGHT_UNTIL_ACCEPTED`). As sentinelas contam dos refugiados de Hluthvar e, só quando ele não está no posto (`away`), dizem que o capitão volta ao cair da noite. Com ele lá (`here`), mandam o grupo à torre.
- **A volta do Garret:** à noite ele surge no portão e anda até a torre (`walk_to`). Não aparece já no meio das sentinelas.
- **À noite, a primeira conversa:** o Garret conta a situação de Hluthvar e manda o grupo ouvir os refugiados. A primeira conversa com qualquer um deles faz o passo `refugiados`.
- **A oferta:** o grupo volta ao Garret, que faz a oferta. Aceitar leva à vigília, o passo `vigilia`.
- **A 1ª onda:** o passo `ataque` vem 10 rodadas depois da vigília, e é nele que 4 assassinos surgem. Como o ataque depende do aceite e não da hora, quem chega tarde nunca o encontra em andamento.
- **A patrulha:** o passo `ajuda` vem 6 rodadas depois do ataque. A patrulha entra pelo portão norte e ataca os assassinos ou os ogros vivos, num grupo sorteado.
- **Os ogros do portão:** dois grupos entram pelo portão principal quando os assassinos caem. Eles chegam hostis e lutam com quem estiver lá. No segundo teste, os ogros sem o script de atacar à vista ficaram parados no portão, cercados e sem revidar.
- **O pedido do Garret:** uma rodada depois da queda dos dois grupos, ele pede que o grupo vá ver se os refugiados estão a salvo (o passo `verificar`).
- **A 2ª onda:** quando o líder chega à fogueira (o passo `socorro`, um `reach` de 200 px), surgem 4 ogros, 2 de cada lado do acampamento. Cada grupo sorteia os seus alvos entre os 5 refugiados. Com o script de atacar à vista, eles lutam com quem os enfrenta. Dos cantos, andam até os refugiados antes de atacar (item 7).
- **O reforço:** 5 rodadas (~30 s) depois de a 2ª onda virar (o passo `reforco`), 4 assassinos surgem no sul do mapa e também vão contra os refugiados. A calmaria (`calmaria`) espera a queda dos ogros e a deles.
- **Os refugiados:** contam o material do mantenedor antes do ataque, pedem socorro durante a luta e agradecem só depois da calmaria. A história de cada um continua disponível depois.

## Verificação

- **Testes novos** (`tests/test_cr055_rounds_and_draws.py`):
  - o formato estrito do `wait` e do `pick`;
  - as rodadas contadas, nada antes do ataque e nada depois da falha;
  - o mesmo sorteio no ramo, com no máximo 4 alvos mandados;
  - a patrulha atacando uma vez;
  - o verificador concordando com o leitor;
  - as curadorias de campanha lidas, com prioridade para as do repositório;
  - a patrulha urgente, a ordem das contagens e o `NIGHT_UNTIL_ACCEPTED`;
  - o `here`/`away` exclusivos, virando `Exists`, e só `Exists` de nomes nossos no DLG;
  - em `tests/test_actions.py`, a fila limpa antes do `Attack`.
- **A suíte inteira, `check_public_files` e `check_historical_adrs`.**
- **No jogo:** a prova da quest 1, com o mantenedor, em cinco testes no laboratório em 2026-12-15. O último foi aprovado: a oferta depois dos refugiados, a vigília, as duas ondas, o reforço pelo sul e os aliados que não viram contra o grupo.
