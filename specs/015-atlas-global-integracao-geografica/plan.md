# Plano — SPEC-015 Atlas Global de Faerûn

**Status:** plano proposto; bloqueado até aprovação de CR-2026-038, ADR-0152 e SPEC-015.  
**Baseline main:** `9e1aa548fb3679a8330a18dc6abc45ed86e8336f`.  
**Branch de trabalho:** `work/spec-015-global-atlas`, iniciada no head do PR #83 e atualizada com a auditoria P0.  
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
| P0 — Auditoria e contratos | Auditoria estática concluída em `docs/audits/AUDIT-2026-11-28-atlas-global-baseline.md`; reconciliar SPEC-015/ADR-0152/CR-038 com SPEC-010/014 e CR-030/032 | Baseline e contratos consistentes | G0: aprovação documental |
| P1 — WMP read-only | Ler WMP real da build; mapear todos os campos relevantes; ampliar parser e testes sintéticos sem escrever no jogo | Relatório local por build + parser documentado | G1: evidência real e fixtures |
| P2 — Registry geográfico | Schema versionado de atlas, referenciando region/place e inventário local; coordenadas com fonte, projeção e incerteza | Registry sem catálogo duplicado | G2: integridade referencial e proveniência |
| P3 — POC visual | Testar WMP/UI nativa; provar mapa-base, marcadores e estados PLANNED/PARTIAL/ACTIVE; se necessário, protótipo de UI própria | POC visual em ambiente controlado | G3: mantenedor aprova direção visual |
| P4 — Integração de áreas existentes na build | Vincular áreas BG2:EE já presentes a localidades e entradas; usar preview/load e transições já comprovadas | Primeiro atlas com áreas nativas da build | G4: testes e evidência no jogo |
| P5 — Pacotes externos map-only | Avaliar um pacote por vez (BG1/EET, IWD1_EET, IWD2_EET, NWNForBG); cada fonte exige CR/ADR, aceite, direitos, build isolada e adaptador | Pacote aprovado e homologado por fonte | G5: aprovação por pacote |
| P6 — Viagem mecânica de PCs | Especificar rotas e provar transições; não reutilizar automaticamente itinerários de NPCs nem TRAVEL de áreas próprias | Navegação single-player | G6: POC de motor e save/load |
| P7 — Homologação | Regressão, colisões, dependências, cronologia, direitos, rollback e evidência | Release candidate do atlas | G7: revisão do mantenedor |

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