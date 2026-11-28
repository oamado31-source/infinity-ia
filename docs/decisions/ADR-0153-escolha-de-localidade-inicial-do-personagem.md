# ADR-0153 — Escolha da localidade inicial do personagem

**Estado:** APROVADA como decisão de arquitetura em 2026-11-28; implementação depende da SPEC-015 e de POCs no motor.  
**Data:** 2026-11-28  
**Relaciona-se com:** SPEC-005, SPEC-002, SPEC-003, SPEC-010, SPEC-015, CR-2026-004, CR-2026-012, CR-2026-038, ADR-0111 e ADR-0113.

## Contexto

Após a criação do atlas geográfico, o jogador deverá poder escolher onde seu personagem começa. O histórico pode indicar nascimento, cultura, residência, viagens e vínculos com diferentes localidades. Esses dados não são necessariamente iguais ao ponto em que a campanha começa.

A escolha também não deve ser confundida com a origem e residência de NPCs tratadas por CR-2026-004, nem com o conhecimento regional de NPCs.

## Decisão

1. **Separar conceitos:** birthplace, upbringing, residence, travel_history e starting_location são atributos distintos. A localidade inicial não é inferida automaticamente a partir do local de nascimento ou de uma fala gerada por LLM.
2. **Escolha do jogador:** o jogador seleciona a localidade inicial entre as localidades START_READY do atlas. O histórico pode gerar recomendações justificadas, mas não restringe a escolha sem regra explícita da campanha.
3. **Elegibilidade:** uma localidade só é START_READY quando possui ao menos uma área de entrada homologada, um ponto de surgimento válido, dependências disponíveis e compatibilidade temporal aprovada para a campanha/build.
4. **Regiões cinzentas:** localidades PLANNED, RESTRICTED ou UNKNOWN não podem ser escolhidas para iniciar. Uma localidade PARTIAL só pode ser escolhida se o ponto inicial e a área de entrada estiverem homologados.
5. **Autoridade:** a escolha é confirmada pelo jogador e validada pela política da campanha/GM. Posicionamento mecânico só ocorre por operação tipada, capability comprovada e confirmação do host; LLM não escolhe nem executa spawn.
6. **Persistência:** a escolha deve ser vinculada a campaign_id, branch_id, pc_id, revisão do atlas, build fingerprint e área/ponto de entrada. Mudanças futuras no mapa não alteram silenciosamente uma campanha já iniciada.
7. **Multiplayer:** a primeira prova é single-player, conforme ADR-0113. A semântica de início comum do grupo versus início individual de PCs em localidades diferentes permanece decisão aberta, sujeita a POC com a SPEC-002. Não se presume que uma sessão nativa BG2:EE mantenha membros da party em áreas distintas.

## Consequências

- A SPEC-016 define a experiência de seleção e o contrato de persistência.
- A SPEC-016 depende da SPEC-015 e não deve criar um segundo catálogo de localidades.
- A seleção de localidade não inicia quests ou campanhas dos jogos-fonte.
- Se a build não oferecer posicionamento seguro em determinada área, ela não pode ser marcada START_READY.

## Fora de escopo

Criação de personagem/ficha completa, mudança de regras, importação de quests, progressão original dos jogos, entrada automática de novos jogadores em multiplayer e spawn sem capability/receipt comprovados.