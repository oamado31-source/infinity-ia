# CR-2026-045 — A Costa da Espada pelo EET (SPEC-015 P5.1)

Estado: aprovada (2026-12-04); instalação concluída (S2y); coleta da build nova concluída (P5.1c); homologação concluída (P5.1d, S2z): Beregost, Amn e o Tethyr na build com o EET, e a viagem da Costa a Amn pelo mapa do jogo. Aceite cumprido. Decisões do mantenedor:
- a Costa da Espada é a próxima região, pelo EET;
- o EET vai sobre o BG2EE-P1, com cópia de segurança antes;
- o mantenedor instala o BG:EE e o SoD pela GOG na VM.

Baseline: P6 concluída (S2x), main `7bf1678`.

REQ-WORLD-015/016/021/022/023/024.

Motivo: a SPEC-015 integra os cenários da Infinity Engine num mundo só. A P5 traz os pacotes externos, um por vez, e o EET é o pacote que leva o BG1 e o SoD para dentro do motor do BG2:EE.

Diff: plano em docs/gamedata/atlas-p5-1-costa-da-espada.md. Depois da aprovação:
- preparação: jogos do mantenedor, cópia de segurança e downloads com permissão;
- instalação: DLC Merger, EET, EEex e o nosso módulo, com evidência S2y;
- coleta e curadoria da Costa da Espada;
- homologação da primeira localidade e de novo a de Amn e do Tethyr na build nova.

Riscos:
- o EET exige BG2:EE limpo;
- a build nova invalida as homologações anteriores;
- os saves antigos deixam de valer;
- é preciso provar que o EEex funciona depois do EET;
- o disco da VM fica apertado.

Mitigação: cópia de segurança do P1 e rollback (REQ-WORLD-023), P1 limpo antes do EET, reinstalação provada e coleta refeita.

Direitos: o EET é GPLv3. Os recursos do BG1 e do SoD vêm das cópias do mantenedor e ficam só na VM (CR-2026-030 e CR-2026-032). Nenhum dado do jogo entra no repositório.

Migração: jogo novo na build com o EET. As homologações de Amn e do Tethyr refeitas com a impressão da build nova.

Aceite:
- o jogo abre com o EET, o EEex e o nosso módulo;
- a primeira localidade da Costa da Espada é homologada;
- a Costa fica colorida no mapa-múndi;
- a viagem com Amn funciona no jogo.

Fora:
- quests e campanhas do BG1 e do SoD;
- IWD e outros pacotes;
- multiplayer.
