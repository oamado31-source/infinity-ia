# ADR-0152 — Mapa global de Faerûn e integração geográfica map-only

**Estado:** PROPOSTA — aguardando aprovação do mantenedor.  
**Data:** 2026-11-28  
**Relaciona-se com:** SPEC-005, SPEC-010, SPEC-012, SPEC-014; CR-2026-012, CR-2026-030, CR-2026-032, CR-2026-038; ADR-0094, ADR-0111, ADR-0113, ADR-0146, ADR-0149, ADR-0150 e ADR-0151.

## Contexto

O repositório já possui um inventário de áreas multijogo proposto (SPEC-010), uma enciclopédia com referências geográficas (SPEC-012), leitura parcial de WMP e um pipeline próprio de criação de áreas (SPEC-014). Ainda não existe uma feature que reúna as localidades em um atlas global, nem um importador genérico de pacotes externos.

O objetivo do mantenedor é um único mapa de Faerûn, com áreas disponíveis acessíveis e regiões ainda não construídas visualmente cinzentas. O jogador não precisa executar a campanha original de cada jogo-fonte. O primeiro vertical slice deve reutilizar a build BG2:EE já suportada e seus dados locais, sem instalação/importação externa.

## Decisão proposta

1. **Um atlas global:** o produto terá um único mapa geográfico de Faerûn como ponto de navegação. O escopo inicial é Faerûn; Toril inteiro não é pressuposto.
2. **Fontes externas como candidatas:** BG1/SoD, IWD1/IWD2, NWN e conversões/mods podem ser avaliados como fontes de áreas para uma build BG2:EE, mas a lista de candidatos não autoriza download, instalação, conversão ou integração. Cada projeto/pacote exige auditoria de conteúdo e direitos, CR/ADR própria, aceite explícito do mantenedor e homologação em cópia isolada. A compatibilidade de conversões comunitárias não é presumida.
3. **Campanhas desacopladas:** quando um pacote map-only for aprovado, importar uma área não importa sua quest, diálogo, progressão, flags, save ou campanha original. Scripts ambientais indispensáveis à área são exceção controlada, não uma autorização geral de scripts.
4. **Catálogos sem duplicação:**
   - SPEC-010 continua sendo o inventário proposto de fontes, arquivos, proveniência, direitos e evidências; seu estado atual não concede autorização de integração;
   - SPEC-012 continua sendo a enciclopédia e a referência de entidades/localidades;
   - SPEC-005 e os diretórios anuais continuam sendo a fonte do contexto canônico/cronológico;
   - SPEC-014 continua sendo a oficina de criação de áreas próprias e não vira importador genérico.
   A feature de atlas manterá somente relações geográficas, posicionamento cartográfico, estado de cobertura e bindings de áreas necessários à navegação.
5. **Estados independentes:** cobertura de desenvolvimento não é descoberta do personagem. Uma localidade pode estar implementada e ainda não ter sido descoberta in-world. A visualização de desenvolvimento do GM e a apresentação aos jogadores podem aplicar políticas diferentes, sem falsificar o estado técnico.
6. **Estados de cobertura:** PLANNED (cinza, sem área jogável homologada), PARTIAL (subáreas homologadas e lacunas visíveis), ACTIVE (escopo de subáreas declarado homologado), RESTRICTED (direitos ou segurança impedem uso) e UNKNOWN (evidência insuficiente). ACTIVE não significa que todas as áreas possíveis da localidade foram descobertas; exige um escopo declarado.
7. **Geografia e cronologia separadas:** cada área conserva origem e intervalo/era conhecida. O baseline canônico inicial continua 1369 DR, mas áreas de fontes ambientadas em outras épocas não são automaticamente válidas em 1369 DR. A compatibilidade temporal deve ser curada ou permanecer UNKNOWN.
8. **Builds por evidência:** EET, IWD1_EET, IWD2_EET, NWNForBG e outros mods são candidatos, não uma promessa de instalação cumulativa nem uma ordem de instalação autorizada. Cada pacote exige aprovação por fonte, fingerprint, ordem, dependências, direitos, testes e rollback em instalação isolada.
9. **Direitos:** arquivos binários originais/convertidos, mapas, texturas, áudio e demais assets protegidos ficam fora do repositório público. O repositório guarda código, schemas, metadados permitidos e receitas próprias, conforme CR-2026-030/032 e docs/architecture/licensing.md.
10. **Single-player primeiro:** a primeira prova de mapa/áreas ocorre em single player. Multiplayer e personagens em localidades simultâneas dependem dos gates da ADR-0113 e SPEC-002.
11. **Três pipelines independentes:** (a) inventário/descoberta da SPEC-010; (b) criação de áreas próprias da SPEC-014; (c) integração de áreas preexistentes sob esta SPEC, por adaptadores separados e aprovação por pacote. Nenhum pipeline herda automaticamente a autorização dos outros.

## Consequências

- A SPEC-015 define o registro geográfico, a integração de áreas, o mapa visual, a navegação e os critérios de homologação.
- A presença de um nome em knowledge/periods/1369-DR/regions/ ou places/ não prova que existe área jogável.
- A presença de um arquivo ARE não prova que a localidade está completa, acessível ou com direitos liberados.
- O parser atual já lê WMP V1.0 parcialmente: número/nome do mapa, resref das áreas, flags e strrefs de caption/tooltip. O inventário da build atual usa isso para enumerar áreas e resolver nomes, mas não há writer WMP nem suporte completo aos dados de posicionamento, imagens, ícones e conexões. A primeira POC é read-only com WMP real.
- A viabilidade de usar WMP para o mapa global e de representar dinamicamente estados cinza/parcial/ativo precisa de POC. Se WMP não oferecer a apresentação necessária, a SPEC poderá propor uma camada de interface própria, sem mudar a fonte de verdade geográfica.
- O mecanismo TRAVEL do ADR-0146 é limitado a passagens de/para áreas próprias; não comprova navegação genérica entre áreas nativas. O grafo de NPCs do documento 69 não é o grafo mecânico de viagem dos PCs.
- A conversão de áreas de NWN/IWD exige tratar dependências e formatos; não se presume compatibilidade direta dos arquivos nativos.
- Nenhum código, modpack ou instalação é autorizado por esta proposta. Cada pacote externo e cada etapa de instalação requer CR/ADR, aceite do mantenedor e aprovação próprias, conforme ADR-0111.

## Fora de escopo

Quests originais, diálogos, campanhas, progressão, flags, estado narrativo dos jogos-fonte, NPCs e criaturas originais como conteúdo obrigatório. A integração narrativa futura será especificada separadamente, reutilizando ou estendendo SPEC-011/SPEC-013 quando aprovada.