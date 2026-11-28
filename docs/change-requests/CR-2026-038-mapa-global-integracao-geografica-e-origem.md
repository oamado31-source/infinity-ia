# CR-2026-038 — Mapa global de Faerûn, integração geográfica e localidade inicial

**Status:** PROPOSTA — aguardando revisão e aprovação do mantenedor.  
**Data:** 2026-11-28  
**Escopo:** documentação SDD; nenhuma alteração de código, instalação ou asset nesta CR.

## 1. Motivo

O objetivo aprovado em conversa é construir primeiro um único mapa global de Faerûn, reunindo localidades e áreas exploráveis. O primeiro vertical slice reutiliza o inventário e os recursos da build BG2:EE já suportada. BG1, IWD1/IWD2, NWN e conversões comunitárias são fontes candidatas para etapas posteriores; a menção dessas fontes não autoriza download, instalação ou importação. Cada pacote externo exigirá auditoria de conteúdo/direitos, CR/ADR própria e aceite explícito do mantenedor antes de qualquer ação. O conteúdo final deve aparecer em um único ambiente BG2:EE, sem exigir que o jogador execute as campanhas originais dos jogos-fonte.

A interface deve distinguir localidades com áreas integradas, parcialmente integradas e ainda não construídas. As localidades sem mapas jogáveis permanecem visíveis em cinza escuro, mas não podem ser acessadas como se estivessem implementadas.

Depois da fundação geográfica, o jogador deverá poder escolher uma localidade inicial para seu personagem, levando em conta o histórico que escreveu. A integração de quests/campanhas originais fica para uma etapa futura e independente.

## 2. Auditoria do baseline existente

A proposta parte dos documentos já existentes:

- **SPEC-005:** cânone e cronologia, com recorte inicial 1369 DR.
- **SPEC-010:** inventário geográfico multijogo; cataloga fontes, áreas, proveniência, direitos e compatibilidade, mas não autoriza integração.
- **SPEC-011:** quests narrativas criadas pelo Infinity AI; não é uma especificação de importação das quests originais.
- **SPEC-012:** enciclopédia multijogo; a categoria 08 já referencia áreas e localidades e determina consumo dos identificadores da SPEC-010.
- **SPEC-013:** autoria de quests próprias.
- **SPEC-014:** criação, reconstrução e engenharia de áreas novas; já possui pipeline de arquivos e receitas, mas não é o pipeline de integração geográfica em escala.
- **CR-2026-012:** estabelece region:faerun como raiz geográfica do cânone e trata conhecimento/viagens de NPCs.
- **Documento 69:** define um grafo candidato de rotas e itinerários de NPCs; não constitui ainda o sistema de viagem de PCs.
- **ADR-0146/0149/0150/0151:** definem áreas próprias, arquivos, renderização e transições no laboratório.
- **CR-2026-030/032 e política de licenças:** dados e assets extraídos de jogos ficam locais; o repositório guarda código, schemas, receitas e metadados permitidos.

## 3. Mudança proposta

Criar duas features sequenciais:

### Fase 1 — SPEC-015: Atlas global e integração geográfica map-only

- Um mapa global de Faerûn.
- Registro geográfico que consome identificadores e evidências da SPEC-010, SPEC-012 e do pacote canônico, sem duplicar esses catálogos.
- Registro geográfico que consome os IDs e evidências existentes, sem duplicar SPEC-010/SPEC-012.
- Primeiro vertical slice sobre os recursos já presentes na build BG2:EE; leitura do WMP real em modo read-only e POC da camada visual.
- Estados de desenvolvimento: planejada/cinza, parcial, ativa, restrita ou desconhecida, derivados das evidências da SPEC-010.
- Grafo de rotas de PCs, separado dos itinerários de NPCs, após prova de transição no motor.
- Integração map-only de pacotes externos em etapas posteriores, cada um com CR/ADR e aceite próprios.
- Um perfil-alvo de execução baseado em BG2:EE; compatibilidade cumulativa depende de testes por combinação de mods.

**Fora desta fase:** quests, diálogos, flags de campanha, progressão, scripts narrativos e campanhas originais de BG1, IWD ou NWN. Scripts ambientais indispensáveis à área são exceção controlada, não uma autorização geral de scripts.

### Fase 2 — SPEC-016: Escolha da localidade inicial do personagem

- Selecionar uma localidade disponível e marcada como apta a iniciar.
- Manter separadas a origem/birthplace, residência, histórico de viagens e localização inicial escolhida.
- Usar o histórico como fonte de recomendações, sem retirar do jogador a decisão final.
- Respeitar restrições de campanha/GM e a capacidade comprovada da build para posicionar o grupo.

A semântica de início individual de cada PC em multiplayer permanece uma questão aberta: a SPEC não deve presumir que uma única instância nativa de BG2:EE permita personagens simultaneamente em áreas distintas.

## 4. Decisões/artefatos propostos

- **ADR-0152:** mapa global de Faerûn e integração geográfica de áreas sem campanhas.
- **SPEC-015:** Atlas Global e Integração Geográfica de Áreas.
- **ADR-0153:** seleção de localidade inicial separada da origem do personagem.
- **SPEC-016:** Escolha da Localidade Inicial do Personagem.

Nenhum ADR histórico será reescrito. SPEC-010, SPEC-012 e SPEC-014 permanecem com suas responsabilidades próprias.

## 5. Impactos e riscos

| Risco | Tratamento exigido |
|---|---|
| Colisões de RESREF entre jogos/mods | Mapeamento de IDs de origem para IDs de destino, sem sobrescrita silenciosa |
| Combinações EET/IWD1/IWD2/NWN incompatíveis | Build isolada, ordem pinada, CR/ADR e aceite por pacote, validação incremental por combinação |
| Diferença cronológica entre os jogos | Registrar era/validade da área; não assumir que mapa de 1281, 1312 ou 1372 representa automaticamente 1369 DR |
| Quests/scripts importados por dependência | Classificar e excluir conteúdo narrativo; qualquer exceção requer autorização própria |
| Licenças e arte de terceiros | Assets protegidos apenas no laboratório local, com direitos e proveniência registrados |
| WMP parcialmente suportado no código atual | POC read-only com WMP real; não escrever/alterar WMP antes de mapear campos e obter aprovação específica |
| Importação externa sem direitos/escopo aprovados | CR/ADR e aceite do mantenedor por projeto/pacote; manter LAB_ONLY/RESTRICTED quando aplicável |
| Início em localidade não suportada pela build | Exigir ponto de entrada homologado e receipt/capability do host |
| Multiplayer em localidades distintas | Adiar até POC específica e gate da SPEC-002/ADR-0113 |

## 6. Migração e rollback

Esta CR é documental e não introduz migração de banco nem altera instalações. Caso aprovada, cada fase de código/instalação deverá ter CR/ADR e build isolada próprias, conforme ADR-0111.

Rollback documental: fechar/reverter esta proposta sem alterar o baseline de execução. Nenhum asset de jogo deve ser adicionado ao repositório.

## 7. Critério de aprovação

Aprovar esta CR significa aprovar a delimitação e permitir que SPEC-015 e SPEC-016 avancem para revisão formal. **Não significa autorizar download, instalação, importação de pacotes externos, escrita/alteração de WMP, modificação do BG2:EE ou implementação de viagem.** Cada pacote externo e cada etapa de instalação exige CR/ADR e aceite explícitos próprios, conforme SPEC-010 §11, SPEC-014, CR-2026-030/032 e ADR-0111.