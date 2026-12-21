# CR-2026-060: a fé vigiada, e o cenário que muda no fim da quest

Estado: APROVADA pelo mantenedor em 2026-12-20, antes da implementação, junto com a montagem da quest 3 do Vale do Pôr do Sol, "A Vigília de Hluthvar". Decisões: C1 uma hora do jogo entre advertências; C2 os kits de Helm e também o Anomen; C3 só os vigilantes advertem; C4 a cidade troca no fim.

Baseline: CR-2026-058 e o cânone de Hluthvar no `main` (`ae964a7`).

## Motivo

Na quest 3, Hluthvar vive sob o dogma do lorde: só Helm é deus. O mantenedor pediu três coisas que o formato não permitia:

- **A abordagem desde a primeira visita.** Os milicianos vigilantes param o grupo uma vez cada e perguntam pela fé verdadeira, antes mesmo de a quest abrir. Pela CR-2026-057, toda raiz de diálogo pede as quests do `requires` resolvidas, então o vigilante iria até o grupo e não teria fala.
- **A advertência pela magia divina.** Quando alguém do grupo que não é de Helm lança magia divina à vista de um vigilante, o guarda vai até ele e o adverte: ali só se professa a fé de Helm, e quem desobedecer será preso por ordem do lorde. É como o guarda de Athkatla que proíbe dormir na rua. O mantenedor descartou a prisão: é só a advertência.
- **A cidade que muda no fim.** A conferência do cânone achou que moradores e mercadores ficariam até `NEVER` falando do dogma, que cai no fim da quest. Pela CR-2026-058, o cenário só podia ir até `NEVER`.

## Mudança

1. **O cenário pode sair num passo.** Uma presença `before_open` aceita como `until` um passo da quest ou `RESOLVED`, além de `NEVER`.
   - Com a quest fechada, nenhum passo foi feito, então o cenário fica.
   - Quando o passo é feito, ele sai, e a versão "depois" entra como presença comum (`from` nesse passo).
   - O resto da CR-2026-058 continua: `from: START`; sem `hostile_from`, `lookout`, `assault` nem `cast`; não é refém nem tem passo de derrota.
2. **A raiz do cenário (`"scenery": true`).**
   - Uma raiz com `when: {"state": "NEW", "scenery": true}` não pede o `requires`: ela fala com a quest ainda fechada.
   - Ela só vale com o estado `NEW`.
   - O verificador acusa `DIALOGUE` quando a raiz está na árvore de alguém cuja presença não é cenário.
   - Uma raiz de cenário e outra raiz comum do mesmo estado não são exclusivas e são recusadas, porque as duas valeriam com a quest aberta.
3. **A raiz da advertência (`"warned": true`).**
   - Ela abre só quando o script do próprio falante acabou de marcar uma advertência (`Global("INFAI_AVISO","LOCALS",1)`).
   - As respostas dela limpam a marca (`SetGlobal("INFAI_AVISO","LOCALS",0)`).
   - Numa árvore com essa raiz, as outras raízes pedem a marca limpa, então as raízes continuam exclusivas.
   - O DLG aceita só essas duas linhas novas, com esse nome e só no LOCALS do falante.
4. **O script do vigilante, escrito por nós.**
   - Fica em `src/infinity_ai/gamedata/bcs.py`. A descrição do script é só por nomes (`See`, `[PC]`, `Player1`, `GODHELM`), e os números vêm do IDS da própria build na hora de gravar. Nenhum dado do jogo vai para o repositório.
   - São 8 blocos:
     1. hostil se atacado, como o `INITDLG` do jogo;
     2. a advertência, um bloco para cada membro do grupo (`Player1` a `Player6`): `SpellCastPriest`, `See`, nem `GODHELM` nem `PL_HELM` no kit, nem o Anomen, o guarda não é inimigo, e o intervalo do guarda já passou. Então liga o intervalo (`ONE_HOUR`), marca a advertência e abre o diálogo com o personagem (`StartDialogueNoSet`);
     3. a abordagem única (`NumTimesTalkedTo(0)`), como o `INITDLG`.
   - `tools/windows-lab/build_quest_script.py` grava o `IAHLVIGI.BCS` no override, com o jogo fechado. Antes, prova o escritor contra o `INITDLG.BCS` do jogo, byte por byte, e recusa se não sair igual. Na build do laboratório, saiu igual em 2026-12-20.
   - Não se usa o WeiDU: ao abrir o jogo para compilar, ele reescreve o `dialogf.tlk` (laboratório, 2026-12-20).
5. **O `dialogf.tlk` em dia com o `dialog.tlk`.** É no `dialogf.tlk` que o jogo lê as falas quando a protagonista é mulher. Até aqui, nossas ferramentas só acrescentavam ao `dialog.tlk`, e com uma protagonista mulher nossas falas e nomes ficavam sem texto.
   - `mirror` (`src/infinity_ai/gamedata/tlk.py`) copia para o fim do `dialogf.tlk` as entradas que o `dialog.tlk` tem além da conta dele, com flags, som e texto, como fazem os mods. As falas femininas do próprio jogo ficam como estão.
   - As entradas trocadas pela ADR-0158 D2 ("Inacessível" e "Horas") também vão para o `dialogf.tlk`. Antes, o mapa de uma protagonista mulher mostrava "Unreachable" e "Hours".
   - `tlk_names.py`, e com ele os acréscimos de `build_quest_dialogs.py` e `build_quest_items.py`, e também `tlk_world_labels.py`:
     - guardam uma vez a cópia do `dialogf.tlk` (`.infai-orig` e `.infai-wm-before`);
     - conferem o resultado byte por byte;
     - devolvem a cópia no `--revert`.
   - `tlk_names.py --sync-female --check STRREF` faz só o acerto.

## O que não muda

- O motor, o módulo do jogo, o serviço de diálogo e a criação das presenças (ADR-0138).
- A fala livre do cenário continua vindo da curadoria do NPC.
- Quem é de Helm só por roleplay, sem kit, é advertido. O BG2 não tem escolha de deus na criação, e os kits são o sinal que o jogo tem.

## Hipóteses a confirmar no laboratório

- Que o `SpellCastPriest` chega ao guarda só quando ele vê o lançamento.
- Que uma hora do jogo entre advertências não vira ladainha.

## Teste no jogo

1. Um clérigo sem kit lança uma magia divina perto de um vigilante: o guarda vem e adverte.
2. Ele lança de novo logo em seguida: nada. Depois de uma hora do jogo, o guarda adverte de novo.
3. Um Sacerdote de Helm lança, ou o Anomen: nada.
4. Uma magia arcana: nada.
5. Antes de a quest abrir, o vigilante para o grupo e fala. No fim da quest, ele e o cenário saem e dão lugar à versão "depois".

## Verificação

- `tests/test_cr060_watched_faith.py`:
  - o formato do BCS;
  - os 8 blocos do vigilante;
  - as raízes `scenery` e `warned` no DLG;
  - o cenário que sai num passo;
  - a recusa da raiz de cenário fora do cenário.
- `tests/test_cr058_scenery_before_open.py`: o `until: RESOLVED` deixou de ser recusado.
- A suíte inteira, `scripts/check_public_files.py` e `scripts/check_historical_adrs.py`.
