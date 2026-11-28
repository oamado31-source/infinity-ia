# CR-2026-040 — Auditoria de recursos ARE (SPEC-015 P2.3a)

Estado: incremento em branch, revisão/CI e execução local pendentes. Continuidade autorizada pelo mantenedor; não autoriza instalação nem promoção.
Baseline: PR #87 merged. REQ-WORLD-003/004/009/013/014/015/018.
Motivo: distinguir referências WMP de recursos efetivamente lidos; registrar hashes e campos selecionados para investigação das associações geográficas.
Diff: parser de campos ARE V1.0, auditoria read-only KEY/BIF/override, CLI, testes e relatório local. Nenhuma alteração no registry anterior, cânone ou saves.
Risco: falsa equivalência entre parsing e jogabilidade, dados incompletos, build alterada, dependência de scripts. Mitigação: estados explícitos, fingerprint comparado, hashes, fail closed e zero homologação.
Aceite: CI, relatório real com total reconciliado e revisão do mantenedor. P2.3b e homologação no motor permanecem separadas.
