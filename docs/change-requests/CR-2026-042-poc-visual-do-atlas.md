# CR-2026-042 — POC visual do atlas (SPEC-015 P3)

Estado: implementada; T0, T1 e T4 executados (evidência S2r); G3 fechado pelo mantenedor em 2026-12-01 com o atlas híbrido (ADR-0155).
Baseline: P2.3b fechada no PR #89 (CR-2026-041).
REQ-WORLD-001/006/007/008/010/019/022/026.
Motivo: decidir se o mapa-múndi nativo mostra os estados PLANNED, PARTIAL e ACTIVE ou se o atlas precisa de uma tela própria, antes de vincular áreas (P4).
Diff: plano da POC em docs/gamedata/atlas-visual-poc-p3.md; depois da aprovação, ferramentas de prova em tools/ e uma evidência. Nenhuma mudança no registry, no cânone ou nas quests.
Riscos: o motor não distinguir "visível e não alcançável"; o EEex não expor os bits do mapa; o fundo de Faerûn exigir arte própria. Mitigação: testes T0 a T4 em save descartável, mudança só em tempo de jogo, caminho B como alternativa, nenhuma coordenada inventada.
Migração: nenhuma. O estado de teste vive só no save descartável.
Aceite: testes executados, evidência registrada e direção escolhida pelo mantenedor no gate G3, registrada em ADR. Não autoriza escrever WMP na instalação, importar pacotes externos nem promover áreas.
