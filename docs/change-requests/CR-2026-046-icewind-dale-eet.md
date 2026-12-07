# CR-2026-046 — Icewind Dale e Icewind Dale II pelo EET (SPEC-015 P5.2)

Estado: aprovada (2026-12-04). Pedido do mantenedor:
- planejar o Icewind Dale e o Icewind Dale II, com expansões, no EET;
- trazê-los antes de reinstalar as quests, para reinstalar as quests uma vez só.

Baseline: P5.1 concluída (S2z), main `d850885`.

REQ-WORLD-015/016/021/022/023/024.

Motivo: a SPEC-015 integra os cenários da Infinity Engine num mundo só. Na P5, os pacotes externos entram um por vez. O IWD1_EET e o IWD2_EET levam o Icewind Dale e o Icewind Dale II para dentro da build com o EET, e o Norte passa a ter áreas no atlas.

Diff: plano em `docs/gamedata/atlas-p5-2-icewind-dale.md`. Depois da aprovação:
- preparação: decisões D1 a D4, disco da VM e downloads com permissão;
- instalação na ordem dos mods, com evidência S3a;
- coleta e curadoria do Norte;
- homologação da primeira localidade do Icewind Dale e de novo da Costa da Espada, de Amn e do Tethyr.

Riscos:
- os mods redistribuem recursos dos jogos sem licença declarada;
- o disco da VM tem 4,3 GB livres;
- os mods entram antes do `EET_end`;
- a build nova invalida as homologações da S2z;
- não há português;
- as áreas mostram 1281 e 1312 DR, e o atlas está em 1369 DR.

Mitigação:
- cópia de segurança do P1 e rollback (REQ-WORLD-023);
- reconstrução na ordem certa;
- coleta e homologações refeitas com o roteiro da S2z.

Direitos (D1, decidido pelo mantenedor):
- os mods trazem os recursos dos jogos já convertidos, sem licença declarada;
- eles são usados só no laboratório, porque o mantenedor tem o Icewind Dale: Enhanced Edition e o Icewind Dale II;
- os recursos ficam só na VM (CR-2026-030 e CR-2026-032), e nenhum dado do jogo entra no repositório.

Outras decisões:
- D2: os dois jogos entram;
- D3: o disco da VM cresce só o necessário (cerca de 22 GB), porque o projeto vai para um desktop depois;
- D4: o P1 é reconstruído a partir do P0.

Migração: jogo novo na build nova. Homologações refeitas com a impressão da build nova. As quests são reinstaladas depois da P5.2.

Aceite:
- o jogo abre com o EET, os mods do Icewind Dale, o EEex e o nosso módulo; **cumprido em 2026-12-06 (S3a)**;
- a primeira localidade do Icewind Dale é homologada, e o Norte fica colorido no mapa-múndi;
- a Costa da Espada, Amn e o Tethyr são homologados de novo;
- a viagem entre o Norte e as outras regiões funciona no jogo.

Fora:
- quests e campanhas do Icewind Dale;
- NWN e outros pacotes;
- multiplayer.
