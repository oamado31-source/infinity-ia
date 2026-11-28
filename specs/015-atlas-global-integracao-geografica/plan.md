# Plano — SPEC-015 Atlas Global de Faerûn

**Status:** plano proposto; bloqueado até aprovação de CR-2026-038, ADR-0152 e SPEC-015.  
**Baseline de referência:** main, commit 9e1aa548fb3679a8330a18dc6abc45ed86e8336f (2026-11-28).  
**Primeiro alvo:** BG2:EE em laboratório isolado; single-player. Nenhuma build cumulativa é presumida.

## 1. Estratégia

Executar um vertical slice antes de importar todos os jogos. O primeiro resultado deve provar: registro geográfico → mapa global → estado visual → vínculo com uma área BG2:EE → navegação/entrada → save/load. Depois adicionar fontes uma por vez.

## 2. Fases e gates

| Fase | Trabalho | Saída | Gate |
|---|---|---|---|
| P0 — Baseline | Ler SPEC-010/012/014, CR-030/032, ADR-0111/0113; inventariar instalações e builds locais; preservar baseline | Manifesto de build e inventário de fontes | G0: CR/ADR/SPEC aprovadas |
| P1 — Registry | Definir schemas/IDs para região, localidade, subárea, binding, estado e placement; referenciar SPEC-010/012/005 | Registro geográfico versionado | G1: schemas e integridade referencial |
| P2 — Atlas visual | POC WMP; testar mapa-base, marcadores e estados PLANNED/PARTIAL/ACTIVE; avaliar overlay próprio se necessário | Mapa navegável de teste | G2: POC visual real |
| P3 — Área-piloto | Escolher uma fonte com direitos/instalação disponíveis; extrair, classificar, remapear resrefs e dependências; excluir quests/campanha | Primeiro pacote map-only | G3: parse + instalação isolada |
| P4 — Integração incremental | Adicionar EET/BG1/SoD, IWD1_EET, IWD2_EET, NWNForBG e mods individualmente, conforme compatibilidade | Matriz por pacote/build e cobertura do atlas | G4: testes e rollback por incremento |
| P5 — Rotas | Construir edges com fontes, meios e restrições; ligar pontos a entradas homologadas | Viagem entre localidades disponíveis | G5: transições no jogo |
| P6 — Homologação | Testar load/save, colisões, ausência de conteúdo de quests, rollback, regressão e documentação | Release candidate do atlas | G6: revisão do mantenedor |

## 3. POCs obrigatórias

- **POC-WORLD-01:** ler/representar um WMP e determinar se o formato suporta o atlas e os marcadores necessários.
- **POC-WORLD-02:** renderizar estados cinza, parcial e ativo sem alterar a fonte de verdade geográfica.
- **POC-WORLD-03:** importar uma área-piloto, resolver dependências e resrefs em cópia isolada.
- **POC-WORLD-04:** comprovar que a área carrega e que portas, paredes, pathfinding, entradas e transições funcionam.
- **POC-WORLD-05:** demonstrar save/load e rollback do perfil integrado.
- **POC-WORLD-06:** verificar que nenhuma quest, diálogo ou progressão do jogo-fonte foi incorporada pela trilha map-only.

Os testes Python/CI são sintéticos e não substituem as POCs no jogo. Cada evidência real deve registrar data, build fingerprint, mod order, comandos, logs, capturas e SHA.

## 4. Dependências e limites

- SPEC-010 deve fornecer os registros de fonte/área e evidências.
- SPEC-012 e o pacote canônico fornecem referências de localidade, não prova de área jogável.
- SPEC-014 fornece o pipeline de áreas novas; não deve ser alterado para virar importador em massa.
- CR-2026-030/032 e licensing.md proíbem assets protegidos no repositório.
- ADR-0113 exige single-player primeiro e multiplayer em gate posterior.
- Compatibilidade de EET/IWD/NWN é por combinação e build, não por nome de projeto.

## 5. Riscos e mitigação

- **WMP insuficiente:** manter a camada de UI como alternativa, sem duplicar o registry.
- **Colisões de resref:** mapear origem/destino e validar todas as referências antes de instalar.
- **Dependências narrativas escondidas:** classificar scripts/recursos; bloquear desconhecidos.
- **Épocas incompatíveis:** curadoria por localidade/variante; UNKNOWN não vira ACTIVE.
- **Licenças incertas:** manter RESTRICTED e não distribuir.
- **Falha de instalação cumulativa:** manter baselines isolados e adicionar um projeto por vez.

## 6. Fora deste plano

Importação de quests/campanhas, início de personagem, multiplayer em localidades separadas e migração de saves de produção. Início de personagem pertence à SPEC-016; conteúdo narrativo original deverá ter SPEC/CR futura.