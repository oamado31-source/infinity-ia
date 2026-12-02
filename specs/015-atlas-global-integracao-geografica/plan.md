# Plano — SPEC-015 Atlas Global de Faerûn

**Status:** escopo P0 aprovado pelo mantenedor em 2026-11-28; P1 concluída; P2.1 validada em worktree limpa e merged; P2.2 concluída e merged no PR #87; P2.3a concluída e merged no PR #88; P2.3b concluída: coleta v2 com 429/429 áreas e gate fechado em 2026-12-01, com páginas PVRZ e mapas auxiliares adiados para a P4. P3 concluída em 2026-12-01: o mapa-múndi nativo mostra PLANNED, PARTIAL e ACTIVE com bits aplicados pelo EEex (S2r); G3 fechado com o atlas híbrido (ADR-0155). P4 em andamento: plano aprovado (CR-2026-043); P4.1 concluída em 2026-12-01 com 9/9 vínculos BOUND e nenhuma homologação (docs/gamedata/atlas-p4-1-vinculos.md). P4.2 concluída: estado do atlas e regra de composição com a campanha, testados sem jogo (docs/gamedata/atlas-p4-2-estado.md). Revisada pela ADR-0156 (três camadas de mapa); P4.2r concluída em 2026-12-02: modelo do mapa-múndi com posições esquemáticas e evidência (docs/gamedata/atlas-p4-2r-mapa-mundi.md). P4.3r concluída em 2026-12-02: a tela do mapa-múndi no jogo, aprovada pelo mantenedor (S2s, docs/gamedata/atlas-p4-3r-tela.md). P4.4 concluída em 2026-12-02: as nove áreas de Athkatla homologadas no jogo (S2t); Athkatla ACTIVE e Amn colorida no mapa-múndi com dados reais. Gate G4 atendido para o primeiro vertical slice (critério de aceite 5: área da build vinculada a uma localidade e inspecionada no jogo). P4.5 concluída em 2026-12-02: Trademeet, Fortaleza de'Arnise, Colinas de Umar e Colinas Lança-de-vento curadas e homologadas (S2u); Amn ACTIVE com cinco localidades.  
**Baseline main:** `40e1495a560c1ea2cb42b1e7cfc1528e19ea63b6` (merge do PR #84).  
**Branch P1:** `feat/spec-015-wmp-readonly-p1`, criada a partir do merge aprovado do PR #84.  
**Primeiro alvo:** BG2:EE em laboratório isolado; single-player. Nenhuma build cumulativa é presumida.

## 1. Estratégia

Construir primeiro o atlas sobre dados geográficos existentes e a build BG2:EE atual. O repositório já contém parser WMP V1.0 parcial e inventário local; o trabalho inicial é completar a leitura e provar a camada visual, não escrever WMP nem importar pacotes externos.

Manter pipelines separados:
1. Inventário/descoberta (SPEC-010).
2. Criação de áreas próprias (SPEC-014).
3. Integração de áreas preexistentes (SPEC-015, adaptadores por pacote e CR/ADR próprios).
4. Atlas geográfico (SPEC-015), consumindo os catálogos e evidências sem duplicá-los.

## 2. Fases e gates

| Fase | Trabalho | Saída | Gate |
|---|---|---|---|
| P0 — Auditoria e contratos | Auditoria estática concluída; SPEC-015, SPEC-016 e CR-038 aprovadas pelo PR #84; ADR-0152/0153 ratificadas sem reescrita pela ADR-0154 | Baseline e contratos consistentes | G0: APROVADO em 2026-11-28 |
| P1 — WMP read-only | Parser WMP V1.0 ampliado com metadados nomeados, links e bounds checks; testes sintéticos, documentação e comando `--worldmaps` para relatório local por fingerprint adicionados. Coleta real, comparação independente dos campos binários/hashes e execução do inventário geral aprovadas; 429 áreas, 45 no mapa-múndi e 45 com nome | Parser documentado + relatório local por build | G1: fixtures CI + evidência real da build |
| P2 — Registry geográfico | Schema versionado de atlas, referenciando region/place e inventário local; coordenadas com fonte, projeção e incerteza | Registry sem catálogo duplicado | G2: integridade referencial e proveniência |
| P3 — POC visual | Testar WMP/UI nativa; provar mapa-base, marcadores e estados PLANNED/PARTIAL/ACTIVE; se necessário, protótipo de UI própria | POC visual em ambiente controlado | G3: mantenedor aprova direção visual |
| P4 — Integração de áreas existentes na build | Vincular áreas BG2:EE já presentes a localidades e entradas; usar preview/load e transições já comprovadas | Primeiro atlas com áreas nativas da build | G4: testes e evidência no jogo |
| P5 — Pacotes externos map-only | Avaliar um pacote por vez (BG1/EET, IWD1_EET, IWD2_EET, NWNForBG); cada fonte exige CR/ADR, aceite, direitos, build isolada e adaptador | Pacote aprovado e homologado por fonte | G5: aprovação por pacote |
| P6 — Viagem mecânica de PCs | Especificar rotas e provar transições; não reutilizar automaticamente itinerários de NPCs nem TRAVEL de áreas próprias | Navegação single-player | G6: POC de motor e save/load |
| P7 — Homologação | Regressão, colisões, dependências, cronologia, direitos, rollback e evidência | Release candidate do atlas | G7: revisão do mantenedor |



**Estado de execução P1 (2026-11-28):** coleta WMP real realizada pelo mantenedor via SSH e auditoria estrutural do relatório local concluída. O verificador independente, sem importar o parser do projeto, foi executado pelo mantenedor: 9.796 comparações de campos binários e hashes, zero divergências, dois recursos aprovados. Fingerprint informado pelo relatório: sha256:c05b2b973695b622de21a4ada502e862f1ec079c09f53c184cfe7dc2de10d94e. O verificador não recalcula o fingerprint integral da build, não valida tradução TLK nem navegação no motor. O mantenedor também executou `build_area_inventory.py --language pt_BR`: 429 áreas, 45 no mapa-múndi, 45 com nome, saída local fora do repositório e prefixo de fingerprint c05b2b973695b622 coincidente com a coleta WMP. Os 384 registros restantes não estão marcados no mapa-múndi; não se infere sua classificação nem jogabilidade. O inventário JSON integral não foi inspecionado nesta etapa. Execução local prevista para P1 concluída, CI final aprovada e PR #85 merged (c12d00a6c585febdfd04d770e2d69b0121cd127d). Nenhum asset foi publicado nem houve alteração da instalação.

**P2.1:** primeira projeção geográfica privada implementada em `src/infinity_ai/geography/registry.py`, com schema v1, CLI local e testes sintéticos. Reutiliza os IDs canônicos e correlaciona os inventários por fingerprint completo; referências por resref são candidatas, não vínculos homologados. Papéis geográficos, subáreas, bindings curados, coordenadas globais e estados de promoção ainda pendentes. Ver `docs/gamedata/geographic-registry-p2.md`.

Execução local informada pelo mantenedor em 2026-11-28: 75 nós canônicos, 429 registros candidatos, 45 observações WMP, 14 candidatos com referências canônicas, 415 sem vínculo canônico direto, zero IDs canônicos não resolvidos, zero referências canônicas de área não observadas e zero subáreas homologadas (esperado). Revisão do registro: `sha256:685dc1dc802b506318d25d79b6fc5fc78f0a9295574d74f4a9533a45fb1898c1`. O comando concluiu e gravou o relatório fora do Git. Evidência baseada na saída do terminal, não em auditoria independente do JSON. O primeiro checkout local apresentava alterações não commitadas em outros módulos. Confirmação em worktree isolada (detached HEAD `bda88b2`, `git status --short` sem saída): a execução local repetiu integralmente os totais anteriores e a revisão `sha256:685dc1dc802b506318d25d79b6fc5fc78f0a9295574d74f4a9533a45fb1898c1`. CI do mesmo head aprovada (run 46192668752). Evidência de terminal do mantenedor; não constitui auditoria independente do JSON ou homologação de áreas no motor. Os arquivos de quests do checkout original não foram alterados nesta operação.

Próximo incremento P2.2: contrato de subáreas com IDs estáveis independentes de resref, vínculos explícitos por build, evidência de presença de ARE separada de WMP, papéis e variantes curados. Não inferir associações por nome ou proximidade. A promoção e coordenadas globais permanecem bloqueadas até evidência.

**P2.2:** CR-2026-039, hierarquia v2 opcional, manifesto Athkatla com 11 papéis e 9 subáreas candidatas; sem bindings ou áreas homologadas. CI e execução local aprovadas. Ver docs/gamedata/geographic-hierarchy-p2-2.md.

Evidência local fornecida pelo mantenedor em 2026-11-28: execução do CLI com manifesto Athkatla na worktree exclusiva do Atlas. Resultado: 75 nós canônicos, 429 candidatos, 45 observações WMP, 14 candidatos com referências canônicas, 11 nós curados, 9 subáreas declaradas, 9 referências de subárea e 9 candidatas listadas; zero IDs canônicos não resolvidos, zero referências canônicas não observadas e zero subáreas homologadas. Revisão: `sha256:fbb95500e5a02a51a1b55ccbf9ebf9e172ad749b0ba5ab6fa27c734d9c429c4e`. Relatório gravado localmente. CI do head `8a4bd30be60a363de08fc7096e112a96da2da98f` aprovada (run 46193456470). A saída confirma os totais esperados e a execução real; não inclui inspeção independente do JSON, nova prova de determinismo na build real ou inspeção dos AREs no motor. Curadoria do piloto e merge sujeitos à aprovação do mantenedor.

**P2.3a — CR-2026-040:** auditoria read-only dos AREs por build (origem KEY/BIF/override, leitura, hash, campos selecionados, WED referenciado, entradas e regiões estáticas de viagem). CI e coleta real aprovadas. P2.3b tratará as dependências visuais/ambientais e bindings com evidência, sem inferir disponibilidade. Ver docs/gamedata/area-resource-audit-p2-3.md.

Evidência de terminal do mantenedor (2026-11-28, worktree Atlas no head d967872): auditoria real concluída com 429/429 candidatos lidos e com SHA-256 calculado, 429 SELECTED_FIELDS_PARSED, 423 KEY_BIF, 6 OVERRIDE, 0 NONE e 763 regiões estáticas de viagem. Zero homologações, conforme escopo. Revisão do relatório: `sha256:18f2064965039de322c55f88bab976bbdc543abc1e73cb5df4ef309e3fc353af`. O CLI concluiu os controles de fingerprint do manifesto antes/depois e gravou relatório local fora do Git. CI do head de código `d967872e295ddd9f041819baa419befded1f2504` aprovada (run 46194338164). Evidência agregada fornecida pelo mantenedor; o JSON integral, os hashes individuais, a semântica de cada região e os destinos/entradas não foram auditados independentemente nesta etapa. Não se infere que os seis overrides sejam seis áreas novas, nem que as 763 regiões sejam rotas distintas ou utilizáveis. Dependências, scripts, bindings e gameplay permanecem pendentes.

**P2.3b — CR-2026-041:** primeiro passe de dependências WED/TIS, referências PVRZ e candidatos BMP/MOS/BCS no catálogo, pares estáticos e sugestões de adjacência, vínculos candidatos das subáreas curadas. Sem promoção. CI/coleta real do primeiro passe aprovadas; inspeção completa de páginas, mapas auxiliares e curadoria de novas associações continuam abertas. Ver docs/gamedata/area-dependencies-p2-3b.md.

Evidência de terminal do mantenedor (2026-11-29, worktree Atlas no head 6023ac6): 429 áreas, 375/375 WED e 390/390 TIS interpretados nos campos selecionados; 2.365/2.365 nomes candidatos PVRZ listados no catálogo, 427 áreas REFERENCES_OBSERVED (duas restantes exigem inspeção), 649 pares direcionados distintos de transições estáticas, 761 entradas MATCH e duas UNKNOWN (763 registros), nove vínculos candidatos e 93 sugestões de adjacência, zero homologações. Revisão `sha256:05dc8fea2cf8734db7499f086c2480f72814785d5b0c14b9212128303e1aadb3`. Relatório local preservado fora do Git; CI do head de código aprovada (run 46224333351). Evidência agregada, sem inspeção independente dos registros: faltam identificar as duas exceções visuais e as duas entradas UNKNOWN, verificar se há sobreposição e investigar causas. PVRZ apenas catalogadas, não lidas/descomprimidas; adjacência não comprova contenção; não inferir que todas as 93 sugestões sejam novas em relação ao cânone. Nenhuma promoção. O primeiro passe pode ser revisado separadamente, mas G2/P2.3b integral permanece aberto até revisão das dependências, exceções e associações.

**Fechamento P2.3b (2026-12-01):** a coleta após a correção do WED (schema v2, revisão `sha256:320288ef9cd7b96dbac1ea0279024a570f401b331ab3e89b687fa3834f8de815`) tem 429/429 áreas com referências observadas e nenhuma com alerta; as demais contagens não mudaram. As duas entradas UNKNOWN ficam indisponíveis no Atlas. O mantenedor fechou o gate e passou a validação de páginas PVRZ, mapas auxiliares e dependências ambientais para a P4, por área promovida. Ver a seção de fechamento em docs/gamedata/area-dependencies-p2-3b.md.

## 3. POCs obrigatórias

- **POC-WORLD-01:** ler WMP real da build atual em modo read-only; registrar fingerprint e estrutura.
- **POC-WORLD-02:** mapear imagem, coordenadas, ícones, ligações e campos de transição do WMP antes de qualquer writer.
- **POC-WORLD-03:** renderizar mapa global de prova com estados cinza, parcial e ativo sem alterar a fonte de verdade.
- **POC-WORLD-04:** vincular uma área BG2:EE existente a uma localidade canônica e inspecionar preview/load.
- **POC-WORLD-05:** provar transição entre áreas para PCs, distinguindo-a das passagens próprias do ADR-0146 e dos itinerários de NPCs.
- **POC-WORLD-06:** para cada pacote externo aprovado, provar dependências, colisões, exclusão de quests/campanhas, instalação isolada e rollback.

Os testes Python/CI são sintéticos e não substituem POCs no jogo. Cada evidência real deve registrar data, build fingerprint, mod order, comandos, logs, capturas e SHA.

## 4. Dependências e limites

- SPEC-010 fornece inventário/evidências, mas seu estado atual é PROPOSTA e ela não autoriza integração.
- SPEC-012 e o pacote canônico fornecem IDs e referências de localidade, não prova de área jogável nem coordenadas cartográficas.
- SPEC-014 fornece criação de áreas próprias; não deve ser alterada para virar importador genérico.
- CR-2026-030/032 e licensing.md mantêm assets protegidos fora do repositório; recursos convertidos externos exigem aceite por projeto/pacote.
- ADR-0113 exige single-player primeiro e multiplayer em gate posterior.
- Compatibilidade de EET/IWD/NWN é por pacote/build, não por nome do projeto.
- O parser WMP atual lê apenas um subconjunto de campos e não possui writer.
- O TRAVEL atual do ADR-0146 conecta áreas próprias; não é navegação geral entre áreas nativas.

## 5. Riscos e mitigação

- **WMP insuficiente:** manter a camada de UI como alternativa, sem duplicar o registry.
- **Coordenadas ausentes:** manter UNKNOWN até curadoria com fonte/projeção/precisão.
- **Colisões de resref:** mapear origem/destino e validar referências antes de instalar.
- **Dependências narrativas escondidas:** classificar scripts/recursos; bloquear desconhecidos.
- **Épocas incompatíveis:** curadoria por localidade/variante; UNKNOWN não vira ACTIVE.
- **Licenças incertas:** manter RESTRICTED/UNKNOWN; sem download/instalação até aceite.
- **Falha de instalação cumulativa:** manter baselines isolados e adicionar um pacote por vez.
- **Confusão entre viagem NPC/PC:** contratos e evidências separados.

## 6. Fora deste plano

Importação de quests/campanhas, início de personagem, multiplayer em localidades separadas e migração de saves de produção. Início de personagem pertence à SPEC-016; conteúdo narrativo original deverá ter SPEC/CR futura.