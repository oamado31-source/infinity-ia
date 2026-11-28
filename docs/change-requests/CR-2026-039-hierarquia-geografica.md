# CR-2026-039 — Hierarquia geográfica explícita (SPEC-015 P2.2)

**Estado:** implementação em branch autorizada pela continuidade aprovada pelo mantenedor em conversa de 2026-11-28; curadoria e merge sujeitos à revisão do PR.
**Motivo:** permitir cidade, distrito, sítio e subárea sem alterar a semântica REGION/PLACE usada pelo cânone.
**Baseline:** PR #86 merged; ADR-0152/0154, REQ-WORLD-002/003/004/005/009/010.
**Diff:** manifesto de curadoria v1, registry v2 opcional, CLI, schemas e testes. Sem reescrever ADR aprovado. Sem novas fontes externas, alteração de motor ou assets.
**Migração:** v1 continua padrão; v2 usa revisão própria, sem sobrescrever relatórios anteriores. Nenhuma mudança em saves, NPCs ou quests.
**Riscos:** classificar uma referência como área jogável, inferir contenção por nome, duplicar identidade ou alterar cânone. Mitigação: papéis/IDs explícitos, evidência do cânone, checagem de hierarquia e unicidade, candidatos não homologados e teste local. Coroa de Cobre usa pai geográfico Favelas com evidência já presente no cânone, sem mudar o pai canônico.
**Aceite:** CI verde, execução local determinística, revisão do piloto pelo mantenedor. Não autoriza merge automático nem instalação externa.
