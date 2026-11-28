# Plano — SPEC-016 Escolha da Localidade Inicial

**Status:** proposta; bloqueada pela aprovação e implementação mínima da SPEC-015.  
**Dependência principal:** atlas, registry, estados START_READY e entradas homologadas da SPEC-015.

## 1. Estratégia

Implementar a seleção de localidade como camada de experiência e persistência sobre o atlas existente. Não criar catálogo paralelo nem presumir capacidade de spawn. Primeiro validar em single-player; somente depois definir comportamento multiplayer.

## 2. Fases e gates

| Fase | Trabalho | Saída | Gate |
|---|---|---|---|
| P0 — Contrato | Aprovar SPEC-016/ADR-0153 e resolver conceitos de histórico vs início | Contrato de dados e UX | G0: revisão |
| P1 — Elegibilidade | Consumir localidades da SPEC-015 e calcular START_READY por build/campanha | Lista validada de opções | G1: testes de elegibilidade |
| P2 — UX | Tela/lista/mapa de escolha, recomendações justificadas e confirmação | Fluxo de seleção sem spawn | G2: teste de agência e restrições |
| P3 — Persistência | Salvar escolha por campaign/branch/PC, atlas revision e build | Estado versionado | G3: save/load e idempotência |
| P4 — Posicionamento | POC de início em área não padrão, por método comprovado no BG2:EE | Início single-player confirmado | G4: evidência real no jogo |
| P5 — Multiplayer | Decidir início comum ou individual e testar host + clientes | Política multiplayer comprovada ou explicitamente limitada | G5: SPEC-002/ADR-0113 |

## 3. POCs obrigatórias

- **POC-START-01:** iniciar uma campanha single-player em uma localidade START_READY diferente do início padrão.
- **POC-START-02:** confirmar que a área e o ponto de entrada são carregados e navegáveis.
- **POC-START-03:** save/load preserva a escolha e o vínculo à revisão do atlas/build.
- **POC-START-04:** uma localidade cinza ou sem ponto de entrada é bloqueada.
- **POC-START-05:** teste multiplayer separado para início comum versus início individual; não assumir áreas distintas.

## 4. Riscos

- O motor pode não permitir mudar a área inicial por um método seguro e suportado.
- A seleção visual pode ser possível antes de o posicionamento mecânico estar disponível; nesses casos, não concluir a criação como se o spawn tivesse ocorrido.
- Um personagem pode ter nascido em uma cidade e iniciar em outra; os campos não podem ser confundidos.
- Em multiplayer, áreas distintas podem não ser compatíveis com a party nativa.

## 5. Fora deste plano

Importação de quests/campanhas, geração de personagem/ficha completa, mudanças de regras, multiplayer antes do gate e spawn por LLM.