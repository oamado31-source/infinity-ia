# CR-2026-044 — Viagem entre regiões (SPEC-015 P6)

Estado: aprovada pelo mantenedor em 2026-12-02, com D1 a D4 na opção recomendada: Tethyr do ToB como segunda região, duração só com fonte, viajar só quando o jogo deixa, primeira chegada no modelo do jogo. P6.1 concluída (S2v); P6.2 concluída (S2w); P6.3 e P6.4 concluídas (S2x, ADR-0157: viagem do próprio jogo pela Torre do Vigia).
Baseline: P4.5 concluída (S2u), main `e2b4617`.
REQ-WORLD-017/018/021/022/024.
Motivo: o mapa-múndi (ADR-0156) mostra as regiões, mas ainda não leva o grupo de uma a outra. A ADR-0156 (decisão 4) deixou a viagem para a P6, com contrato próprio.
Diff: plano em docs/gamedata/atlas-p6-plano.md. Depois da aprovação:
- P6.1: prova no motor com o probe de laboratório (S2v);
- P6.2: curadoria do Tethyr e homologação de uma entrada (S2w);
- P6.3: manifesto de rotas, schema, validação, estado por região e viagem no `M_INFAIA.lua`, com a ADR-0157 proposta;
- P6.4: a viagem homologada no jogo (S2x).
Riscos e mitigação:
- scripts do ToB nas áreas do Tethyr: entrada escolhida por auditoria de scripts;
- perda dos pontos de Amn ao trocar o mapa regional: provado na P6.1 antes do código de produto;
- viagem fora de hora: só com o mapa aberto pela saída de uma área;
- tempo sem fonte: sem fonte, a rota não existe.
Migração: os saves ganham só o mapa regional ativo e a posição que o próprio jogo grava. Desligar o atlas deixa o grupo onde estiver.
Aceite: testes sintéticos e evidência no jogo das quatro etapas. A ida e a volta Amn ↔ Tethyr devem funcionar com save e load, e os pontos de Amn devem ficar intactos.
Fora: escrever o WMP da instalação, importar áreas ou mapas de outros jogos, viagem para região PLANNED, encontros de estrada, custo e multiplayer.
