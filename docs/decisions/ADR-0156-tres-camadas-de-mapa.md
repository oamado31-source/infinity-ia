# ADR-0156 — Três camadas de mapa: área, região e mapa-múndi de mesa

**Estado:** APROVADA pelo mantenedor em 2026-12-02.
**Data:** 2026-12-02
**Relaciona-se com:** SPEC-015, ADR-0152, ADR-0154, ADR-0155 (substituída em parte, ver §Relação), CR-2026-043 (D1 e D2 substituídas), evidência S2r.

## Contexto

A ADR-0155 escolheu um atlas híbrido. O mapa-múndi nativo do BG2:EE serviria Amn e o Tethyr, com o estado do atlas aplicado aos bits das áreas. Uma tela própria ficava só para o resto de Faerûn, na P5. A CR-2026-043 (D1, D2) fez o atlas acinzentar, no mapa nativo, as áreas que a campanha ainda não revelou.

No primeiro teste da P4.3 (2026-12-02), o mapa nativo passou a mostrar em cinza todos os pontos ainda não revelados, inclusive covis, acampamentos e templos de quests de companheiros. O mantenedor esclareceu então a visão do produto: um jogo em camadas, como o próprio jogo já faz com o mapa da área e o mapa-múndi, mais uma camada nova por cima.

## Decisão

1. **Três camadas de mapa.**

| Camada | O que é | Quem a mostra |
|---|---|---|
| 1. Mapa da área | O lugar onde o grupo está, com o seu detalhe | O jogo, como hoje |
| 2. Mapa da região | O que o jogo chama hoje de mapa-múndi. Por exemplo, o `WORLDMAP` do BG2 é o mapa da região de Amn e o `WORLDM25` o do Tethyr de ToB. Outras regiões virão dos outros jogos da Infinity Engine ou serão criadas. | O jogo, com os seus pontos e rotas |
| 3. Mapa-múndi | Um mapa de toda Faerûn como o de um jogo de mesa: assentamentos, regiões geográficas (florestas, montanhas), estradas e ruínas e marcos conhecidos. Sem pontos de quest. | Uma tela própria do Infinity AI |

2. **No mapa-múndi, cada região tem um de dois estados.**
   - **Colorida (ACTIVE ou PARTIAL):** a região tem mapa da região com pelo menos uma área homologada. O clique abre o mapa da região, e o grupo pode viajar para ela.
   - **Cinza (PLANNED):** a região ainda não tem nada desenvolvido, como Cormyr. Ela aparece, mas o clique e a viagem são recusados.
   - **RESTRICTED e UNKNOWN:** também cinza; o motivo aparece ao mestre.
   - **Fonte:** o estado vem do registry da SPEC-015 (vínculos e homologações).
3. **O mapa da região mostra só o que o grupo descobriu.**
   - **Região ainda não explorada:** o grupo vê o mapa da região, sem nenhum ponto marcado.
   - **Exploração:** à medida que o grupo visita lugares e faz quests, os pontos acendem, como no jogo, e ficam acessíveis para voltar.
   - **O atlas não liga nem desliga pontos do mapa da região:** quem os revela é a campanha. Isso substitui a regra de composição da CR-2026-043 (D1, D2) e as decisões 2 a 4 da ADR-0155.
   - **Pontos que o modelo do jogo já traz visíveis:** fica para o contrato da viagem (P6) como tratar os pontos visíveis de início ao chegar numa região pela primeira vez por outro caminho, como os distritos de Athkatla no BG2.
4. **A viagem entre regiões é da P6.** Ela precisa de contrato próprio (REQ-WORLD-017 e 018): como sair de uma região e chegar a outra, e por qual área se entra. Até lá, o mapa-múndi serve para consultar e para abrir o mapa da região onde o grupo está.
5. **A arte do mapa-múndi é própria ou licenciada.** Nunca é cópia de mapas protegidos de Forgotten Realms ou dos jogos. Mapas protegidos podem servir só de referência de curadoria, com a fonte registrada. As posições e as estradas são curadas, com fonte e precisão (SPEC-015 §5.3).
6. **O mapa-múndi próprio passa a ser o centro do atlas.** Ele deixa de ser pendência da P5.

## Relação com decisões anteriores

- **ADR-0155:** continua como registro histórico (append-only).
  - A decisão 1 dela (o mapa nativo serve Amn) segue valendo, agora como mapa da região de Amn.
  - As decisões 2 a 4 (estados aplicados aos bits do mapa nativo) e a 5 (tela própria só na P5) ficam substituídas.
- **Evidência S2r:** continua válida como conhecimento do motor: o mapa nativo tem um cinza próprio, e o estado do mapa vive no save.
- **P4.1 (vínculos) e o estado técnico da P4.2:** continuam úteis. Dizem quais áreas de cada região estão homologadas.
- **Código que sai:** a regra de composição (`compose`) e o gerador do `INFAIATL.lua` da P4.2 saem no próximo incremento.
- **Módulo do atlas da P4.3:** nunca foi para o main. Fica guardado como referência, com o achado do teste: o `RevealAreaOnMap` do jogo muda o estado de 1 para 3, sem "alcançável".

## Consequências

- A P4 é replanejada em torno do mapa-múndi (plano da P4, §7).
- **Decisões abertas para o mantenedor:**
  - D5: a fonte da arte do mapa-múndi;
  - D6: a primeira região e as regiões cinza de exemplo;
  - D7: como o jogador abre o mapa-múndi a partir do mapa da região.
- O laboratório voltou ao módulo anterior à P4.3; o `INFAIATL.lua` e o probe saíram do `override`.
- Multiplayer continua fora, sob a ADR-0113.
