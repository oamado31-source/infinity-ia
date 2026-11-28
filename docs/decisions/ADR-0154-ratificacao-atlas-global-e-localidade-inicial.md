# ADR-0154 — Ratificação do Atlas Global e da localidade inicial do personagem

**Estado:** APROVADA pelo mantenedor em 2026-11-28.  
**Data:** 2026-11-28  
**Relaciona-se com:** SPEC-015, SPEC-016, CR-2026-038, ADR-0152, ADR-0153, ADR-0111, ADR-0113, CR-2026-030 e CR-2026-032.

## Contexto

O PR #84 foi aprovado pelo mantenedor e incorporado à `main` em 2026-11-28. O PR consolidou a auditoria P0, a SPEC-015 (Atlas Global de Faerûn), a SPEC-016 (localidade inicial do personagem), a CR-2026-038 e as propostas ADR-0152/ADR-0153.

A governança do repositório determina que ADRs já incorporadas são append-only. Por isso, ADR-0152 e ADR-0153 permanecem preservadas exatamente como foram aprovadas/registradas no PR #84, com seus textos originais de proposta. Esta ADR registra a ratificação do mantenedor sem reescrever esses documentos históricos.

## Decisão

1. **Ratificar ADR-0152 e SPEC-015:** fica aprovada a direção de um único atlas global de Faerûn, com inventário/descoberta (SPEC-010), criação de áreas próprias (SPEC-014) e integração de áreas preexistentes em pipelines independentes. A SPEC-014 não será convertida em importador genérico.
2. **Primeiro vertical slice:** começar pela build BG2:EE já suportada, usando inventário e recursos locais existentes. A primeira etapa WMP é somente leitura. Não há autorização para writer WMP ou alteração da instalação.
3. **Fontes externas:** BG1/SoD, IWD1/IWD2, NWN e conversões comunitárias continuam sendo fontes candidatas. Cada projeto/pacote exige auditoria de conteúdo/direitos, CR/ADR própria e aceite explícito do mantenedor antes de download, instalação, conversão ou integração, além de build isolada e homologação.
4. **Integração map-only:** quando um pacote externo for aprovado, o escopo exclui quests, diálogos, flags de campanha, progressão, saves e scripts narrativos. Dependências ambientais estritamente necessárias devem ser classificadas e aprovadas.
5. **Ratificar ADR-0153 e SPEC-016:** birthplace, upbringing, residence, travel_history e starting_location são conceitos distintos. O jogador escolhe a localidade inicial entre as localidades START_READY; o histórico pode recomendar, mas não restringe sem regra explícita da campanha.
6. **Dependências de execução:** SPEC-016 permanece dependente da conclusão da fundação da SPEC-015 e de POCs no motor para posicionamento, entrada, save/load e autoridade host. A aprovação da especificação não declara a capacidade implementada.
7. **Direitos e armazenamento:** assets proprietários permanecem na instalação/laboratório local conforme CR-2026-030/032 e `docs/architecture/licensing.md`; nenhum binário de jogo/mod será adicionado ao repositório.
8. **Multiplayer:** nenhuma capacidade multiplayer de mapa/viagem será declarada sem os gates da ADR-0113 e SPEC-002.

## Consequências

- SPEC-015 e SPEC-016 ficam aprovadas como especificações; seus gates de implementação permanecem obrigatórios.
- CR-2026-038 fica aprovada no escopo documental e de governança descrito; não autoriza instalação/importação externa.
- ADR-0152 e ADR-0153 permanecem inalteradas e append-only. Esta ADR é o registro de ratificação do mantenedor.
- A execução de P1 pode prosseguir com parser/relatório WMP read-only, fixtures sintéticas e evidência real da build, sem escrita ou instalação.
- O PR #85 permanece sujeito a CI, revisão e aprovação próprias; esta ADR não autoriza seu merge automaticamente.
