# SPEC-016 — Escolha da Localidade Inicial do Personagem

**Versão:** 0.1 — aprovada como especificação.  
**Data:** 2026-11-28.  
**Status:** APROVADA como especificação; implementação dependente da SPEC-015 e de POCs de posicionamento no motor.  
**Rastreabilidade:** CR-2026-038; ADR-0153 (ratificada por ADR-0154); SPEC-002, SPEC-003, SPEC-005, SPEC-010, SPEC-015; ADR-0111, ADR-0113 e ADR-0154; CR-2026-004 e CR-2026-012.

## 1. Objetivo

Permitir que o jogador escolha em qual cidade, vila, região ou localidade homologada seu personagem começa a campanha, utilizando o atlas global da SPEC-015.

O histórico escrito pelo jogador poderá informar nascimento, criação, residência, viagens, cultura e vínculos. Esses dados podem gerar recomendações de início, mas **não são a mesma coisa que a localidade inicial** e não devem restringir a escolha sem uma regra explícita da campanha.

O objetivo é permitir que personagens com histórias diferentes comecem em localidades diferentes do mundo integrado, mantendo a autoridade do jogador e do GM e sem iniciar automaticamente as quests/campanhas dos jogos-fonte.

## 2. Dependência e escopo

Esta SPEC depende de:
- SPEC-015: atlas, registry, estados de cobertura, entradas e build homologada.
- SPEC-003: persistência por campanha/branch e save/load.
- SPEC-002 e ADR-0113: autoridade multiplayer e gates; a primeira prova é single-player.
- SPEC-005: contexto canônico e cronológico da campanha.

Esta SPEC não cria um catálogo geográfico próprio. Consome as localidades da SPEC-015.

## 3. Conceitos separados

| Campo conceitual | Significado | Regra |
|---|---|---|
| birthplace | Local onde nasceu | Não define automaticamente onde começa |
| upbringing | Local/cultura onde foi criado | Pode orientar recomendações |
| residence | Local onde vive atualmente | Não equivale ao ponto inicial |
| travel_history | Locais por onde passou | Só fatos curados/confirmados podem ser tratados como histórico |
| starting_location | Localidade escolhida para iniciar a campanha | Exige confirmação explícita do jogador |
| start_entry | Área e ponto exatos de entrada | Precisa estar homologado na build |

A origem/residência tratada por CR-2026-004 refere-se à identidade de NPCs e não deve ser reutilizada como regra automática de origem de PCs.

## 4. Fluxo proposto

1. O jogador cria a identidade e descreve o histórico do personagem.
2. O sistema extrai, com confirmação, os fatos estruturados relevantes ao histórico; dados ambíguos permanecem UNKNOWN.
3. O sistema consulta o atlas da SPEC-015 e apresenta somente localidades marcadas como START_READY para a campanha/build.
4. O sistema pode sugerir localidades compatíveis com o histórico e explicar por quê, sem escolher automaticamente.
5. O jogador escolhe uma localidade e um ponto de início disponível, se houver mais de um.
6. O GM/política da campanha valida restrições de época, grupo e cenário.
7. O host verifica que a área, a entrada, as dependências e o método de posicionamento são suportados.
8. O motor inicia o personagem/grupo no ponto aprovado; somente a confirmação do host/engine transforma a proposta em início confirmado.
9. A escolha e o resultado são persistidos com a revisão do atlas e fingerprint da build.

## 5. Elegibilidade da localidade

Uma localidade só pode ser START_READY quando:
- estiver ACTIVE ou PARTIAL na SPEC-015;
- possuir uma subárea de entrada explicitamente homologada;
- possuir ponto de entrada em célula navegável;
- possuir dependências e transições necessárias na build;
- tiver compatibilidade temporal curada para o período da campanha;
- não estiver RESTRICTED ou UNKNOWN;
- o método de iniciar/posicionar o personagem tiver sido comprovado para a build.

Uma localidade PARTIAL pode ser START_READY se a entrada escolhida estiver homologada, mesmo que outras partes da localidade permaneçam cinzentas.

A disponibilidade de uma área para exploração não implica automaticamente que seja segura ou adequada como ponto inicial.

## 6. Escolha e agência

- O jogador escolhe a localidade inicial dentre as opções habilitadas.
- O histórico pode recomendar, mas não forçar.
- O GM pode limitar localidades por política de campanha, nível, época ou premissa narrativa; a restrição deve ser explícita e visível antes da confirmação.
- Localidades cinzentas ou não homologadas não podem ser selecionadas.
- O sistema não deve inventar vínculos de nascimento, residência ou viagem para justificar uma escolha.
- A escolha não deve importar NPCs, diálogos, quests ou estado narrativo do módulo que forneceu o mapa.
- A escolha do jogador não implica que o personagem conheça automaticamente toda a região.

## 7. Multiplayer e modelo de início

A primeira prova é single-player, conforme ADR-0113.

A semântica multiplayer permanece em aberto e deve ser decidida antes da implementação multiplayer:

- **Início comum:** o grupo/host escolhe uma localidade e todos os PCs começam juntos.
- **Início individual:** cada PC escolhe uma localidade e pode começar separado dos demais, exigindo suporte comprovado para múltiplas áreas/instâncias e posterior encontro.

Não presumir que o multiplayer nativo de BG2:EE permite que membros de uma mesma party estejam simultaneamente em áreas distintas. Se isso não for comprovado, o primeiro corte multiplayer deverá usar início comum ou outro fallback explicitamente aprovado; nunca simular presença mecânica que não existe.

## 8. Persistência e migração

A escolha confirmada deverá ser vinculada, no mínimo, a:
- campaign_id;
- branch_id e epoch;
- pc_id;
- atlas_revision;
- build_fingerprint/modpack;
- locality_id;
- subarea_id/target_resref;
- entry_id e coordenadas;
- player confirmation e GM policy, quando aplicável;
- host/engine receipt ou estado explícito de não confirmação.

Uma campanha já iniciada permanece vinculada à revisão do atlas e à build usadas no início. Alterações posteriores no mapa não movem personagens silenciosamente. Migração para uma revisão/build nova exige procedimento próprio, backup e reconciliação.

Se a operação de início falhar ou ficar UNCERTAIN, não declarar o personagem como iniciado nem repetir cegamente um spawn. O fluxo deve parar em estado recuperável e solicitar reconciliação.

## 9. Requisitos verificáveis (EARS)

- **REQ-START-001 — Separação de histórico:** QUANDO o histórico do personagem for registrado, o sistema DEVERÁ manter nascimento, criação, residência, viagens e localidade inicial como conceitos distintos.
- **REQ-START-002 — Catálogo único:** QUANDO opções de início forem apresentadas, o sistema DEVERÁ consumi-las da SPEC-015, sem duplicar regiões/localidades.
- **REQ-START-003 — Elegibilidade:** QUANDO uma localidade for apresentada como opção, ela DEVERÁ estar START_READY para a campanha/build.
- **REQ-START-004 — Estado parcial:** QUANDO uma localidade for PARTIAL, o sistema DEVERÁ oferecer somente entradas explicitamente homologadas.
- **REQ-START-005 — Bloqueio de lacunas:** QUANDO uma localidade estiver PLANNED, RESTRICTED ou UNKNOWN, ela NÃO DEVERÁ ser selecionável.
- **REQ-START-006 — Escolha do jogador:** QUANDO o jogador selecionar uma localidade elegível, o sistema DEVERÁ pedir confirmação explícita antes de iniciar.
- **REQ-START-007 — Recomendações:** QUANDO o histórico sugerir localidades, o sistema DEVERÁ apresentar razões e manter a escolha final com o jogador.
- **REQ-START-008 — Política do GM:** QUANDO a campanha restringir opções, o sistema DEVERÁ exibir a restrição antes da confirmação.
- **REQ-START-009 — Posicionamento comprovado:** QUANDO a campanha iniciar, o motor DEVERÁ posicionar o PC/grupo por método comprovado na build e confirmar o resultado; sem capability, o início mecânico fica bloqueado.
- **REQ-START-010 — Persistência:** QUANDO a localidade inicial for confirmada, o sistema DEVERÁ persistir a escolha com campanha, branch, PC, revisão do atlas, build e ponto de entrada.
- **REQ-START-011 — Save/load:** QUANDO um save for recarregado, o sistema DEVERÁ preservar a localidade inicial histórica e reconciliar a posição atual sem sobrescrever fatos.
- **REQ-START-012 — Multiplayer:** QUANDO multiplayer for habilitado, o modo de início comum ou individual DEVERÁ ter POC específica e aprovação; não inferir suporte a áreas distintas.
- **REQ-START-013 — Quests fora de escopo:** QUANDO um personagem iniciar em uma área oriunda de outro jogo, o sistema NÃO DEVERÁ iniciar automaticamente quests ou campanhas desse jogo.
- **REQ-START-014 — Incerteza:** QUANDO posicionamento/receipt estiver UNCERTAIN, o sistema NÃO DEVERÁ declarar início confirmado nem repetir a operação sem reconciliação.

## 10. Critérios de aceite

1. Um jogador consegue selecionar uma localidade START_READY no fluxo de criação/início.
2. Localidades PLANNED, RESTRICTED e UNKNOWN não aparecem como opções selecionáveis.
3. Uma localidade PARTIAL oferece apenas entradas homologadas.
4. Birthplace/residence não são sobrescritos pela localidade inicial.
5. O personagem aparece no ponto correto em jogo, com evidência de host/engine para a build testada.
6. A escolha sobrevive a save/load e permanece vinculada à revisão do atlas/build.
7. Nenhuma quest/campanha do jogo-fonte é iniciada automaticamente.
8. A primeira POC é single-player; multiplayer fica bloqueado até gate próprio.

## 11. Questões abertas

- O jogador escolhe uma localidade ou também uma subárea/ponto inicial?
- A campanha permite início individual em multiplayer ou todos começam juntos?
- Quais pontos de início são adequados por localidade e nível?
- Como a UI apresenta recomendações baseadas no histórico sem revelar dados privados ou impor uma escolha?
- Qual capability do motor permite iniciar uma nova campanha diretamente em uma área não padrão? A resposta exige POC, não suposição.

## 12. Governança

A SPEC-016 não autoriza spawn, alteração de save ou mudança de build. A implementação depende da aprovação desta SPEC, da SPEC-015, de ADR/CR de execução e dos gates da ADR-0111/ADR-0113.