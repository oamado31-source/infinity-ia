# CR-2026-043 — As primeiras áreas do BG2:EE no atlas (SPEC-015 P4)

Estado: aprovada pelo mantenedor em 2026-12-01, com D1(a), D2(a), D3(a) e D4(a); P4.1 implementada (9/9 vínculos BOUND); P4.2 implementada (estado e regra de composição); P4.3 a seguir.
Baseline: P3 concluída (ADR-0155, S2r), main `eca6fb6`.
REQ-WORLD-002/003/004/006/007/008/010/014/018/022.
Motivo: vincular e homologar áreas da build a localidades do registry e mostrar o estado delas no mapa-múndi nativo, como decidido no G3.
Diff: plano em docs/gamedata/atlas-p4-plano.md. Depois da aprovação: nova coleta na build em uso, vínculos curados no registry, derivação de estado e regra de composição com testes, gerador de `INFAIATL.lua`, extensão do `M_INFAIA.lua` com pedidos fechados, evidência S2s.
Riscos: quebrar a progressão da campanha; bits de área com outro sentido; build mudada. Mitigação: o atlas não rebaixa área revelada (D1(a)), marcas `INFAI_ATL_*` para desfazer só o que é nosso, testes de revelação, save/load e desligamento, vínculos presos à impressão da build.
Migração: os saves ganham só variáveis nossas `INFAI_ATL_*`; desligar o atlas devolve os bits da campanha.
Aceite: testes sintéticos e no jogo, homologação das áreas escolhidas pelo mantenedor e evidência. Não autoriza escrever o WMP da instalação, importar pacotes externos nem criar viagem nova.
Revisão (2026-12-02): D1 e D2 substituídas pela ADR-0156 (três camadas: mapa da área, mapa da região e mapa-múndi de mesa). O atlas não altera os bits do mapa da região (o mapa-múndi nativo do jogo); a regra de composição e o gerador do INFAIATL.lua saíram na P4.2r (2026-12-02), que trouxe o modelo do mapa-múndi. P4.1 e o estado técnico da P4.2 continuam.
Conclusão (2026-12-02): P4.1, P4.2/P4.2r, P4.3r e P4.4 concluídas; as nove áreas de Athkatla homologadas (S2t), tela do mapa-múndi aprovada no jogo (S2s).
Extensão (2026-12-02): P4.5 levou o mesmo processo a quatro exteriores de Amn fora de Athkatla (AR2000, AR1300, AR1100, AR1200), homologados no jogo (S2u).
