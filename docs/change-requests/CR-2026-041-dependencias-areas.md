# CR-2026-041 — Auditoria de dependências e vínculos candidatos (SPEC-015 P2.3b)

Estado: implementada; CI e coleta real (schema v2, 429/429 áreas com referências observadas) concluídas; gate fechado pelo mantenedor em 2026-12-01, com a validação de páginas PVRZ e mapas auxiliares adiada para a P4, por área promovida.
Baseline: PR #88 merged, commit 15fd3742140c0781c6103dbca5022df33cf3aad5.
REQ-WORLD-003/004/009/012/013/014/015/018.
Motivo: identificar dependências de representação e evidência de associação dos AREs já auditados.
Diff: leitura WED/TIS selecionada, catálogo PVRZ/BMP/MOS/BCS, grafo de adjacência, vínculos candidatos explicitamente referenciados, relatório local, testes e CLI.
Riscos: formatos não suportados, páginas com nome compartilhado, catálogo sem arquivo válido, transição sem jogabilidade. Mitigação: estados conservadores, hashes com escopo explícito, limites de tamanho, verificação de entradas, zero homologações, nenhuma inferência automática de hierarquia.
Migração: relatório separado versionado, sem alteração de registry v2, saves ou dados do jogo.
Aceite: CI, coleta real e revisão dos resultados pelo mantenedor. Não autoriza importação, instalação, alteração do motor ou promoção.
