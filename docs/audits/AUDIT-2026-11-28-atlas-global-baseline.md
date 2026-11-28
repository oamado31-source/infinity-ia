# Auditoria P0 — Baseline geográfico e de áreas do Infinity AI

**Data:** 2026-11-28  
**Repositório:** `oamado31-source/infinity-ia`  
**Branch de trabalho:** `work/spec-015-global-atlas`  
**Baseline analisado:** `388b4b0de5330c4fbd89eb6953e0d574dfc74ebd` (head do PR #83; contém as propostas iniciais SPEC-015/016)  
**Main de referência:** `9e1aa548fb3679a8330a18dc6abc45ed86e8336f`  
**Natureza:** auditoria estática de código, documentação e testes do repositório. Não houve acesso à instalação local de jogos nem execução no BG2:EE nesta auditoria.

## 1. Resumo executivo

O Infinity AI já possui uma base técnica relevante, mas ela está dividida em três capacidades diferentes:

1. **Inventário local da build BG2:EE:** lê KEY/BIF/WMP/TLK e enumera as áreas e nomes disponíveis na instalação atualmente conectada.
2. **Leitura e pré-visualização de áreas existentes:** interpreta ARE/WED/TIS/PVRZ e alguns mapas BMP para renderizar uma prévia local.
3. **Criação de áreas próprias:** produz ARE/WED/TIS/PVRZ/MOS/BMP a partir de receitas JSON, com cenas Blender, verificadores e instalação controlada no override do laboratório.

Ainda não existe um **Atlas Global de Faerûn** com posicionamento cartográfico, cobertura por localidade, UI de mapa global e navegação de PCs. Também não existe um importador genérico map-only para pacotes de BG1/IWD/NWN.

Há uma implementação parcial de leitura WMP que é importante reaproveitar: ela identifica mapas e áreas listadas no world map, mas não expõe ainda todos os dados necessários para editar/gerar um mapa global e representar posições/rotas/estados.

**Conclusão:** o próximo trabalho deve começar pela consolidação documental e por um vertical slice sobre os dados da build BG2:EE existente. A importação de recursos de outros jogos deve ser uma trilha separada, habilitada por aprovação por fonte/pacote e testes próprios. Não se deve transformar a SPEC-014 em importador genérico.

## 2. Documentos existentes e governança

### 2.1 SPECs relacionadas

| Documento | Estado registrado | Responsabilidade atual | Relação com o atlas |
|---|---|---|---|
| SPEC-005 | Baseline/cânone BG2:EE | Cânone e cronologia de referência | Contexto temporal; não é mapa visual |
| SPEC-010 | PROPOSTA | Inventário multijogo de fontes, áreas, arquivos, evidências, compatibilidade e direitos | Catálogo de candidatos; não autoriza integração |
| SPEC-011 | Existente | Quests narrativas próprias | Fora da integração geográfica inicial |
| SPEC-012 | Existente | Enciclopédia multijogo; categoria 08 referencia regiões/localidades/áreas | Reutilizar IDs; não duplicar catálogo |
| SPEC-013 | Existente | Autoria de quests próprias | Consumirá áreas próprias futuramente |
| SPEC-014 | APROVADA COMO PROPOSTA | Criação, reconstrução e engenharia de áreas próprias | Pipeline de criação; não é importador genérico |

### 2.2 Decisões e políticas vinculantes

- **ADR-0111:** toda feature exige SPEC/plan/tasks/requisitos/testes; mudanças materiais exigem CR/ADR; branches e PRs; nenhuma capability pode ser presumida sem evidência.
- **CR-2026-030:** conteúdo binário e dados extraídos dos jogos ficam locais; o repositório guarda schemas, ferramentas e registros curados permitidos.
- **CR-2026-032:** recursos convertidos ficam no laboratório; projetos sem licença ou com arte de terceiros são LAB_ONLY, com aceite do mantenedor por projeto; o download deve ser identificado por nome, origem e tamanho.
- **docs/architecture/licensing.md / ADR-0112:** mapas, imagens, áudio, código e demais materiais de terceiros não entram no repositório; em dúvida, não incluir/distribuir.
- **SPEC-010, §11:** inventário e auditoria não autorizam instalação/importação; só após compatibilidade e direitos deve ser avaliada proposta separada de integração.
- **SPEC-014:** o agente cria mapas novos com receitas e modelos próprios/licenciados. A reconstrução de área existente é secundária e pontual, mediante aprovação específica. Recursos de outros jogos ficam apenas no laboratório.
- **ADR-0146:** cópia de área do BG2 para namespace IA#### remove conteúdo ativo do jogo; as passagens TRAVEL atuais são de/para áreas próprias, não uma solução geral de viagem entre áreas nativas.
- **ADR-0149/0150/0151:** comprovam escrita de áreas próprias, cena Blender, pisos elevados, áreas externas e quatro áreas conectadas da Estrela de Waukeen. Não comprovam importação genérica de áreas externas.
- **Documento 69:** descreve grafo/itinerários de NPCs e deslocamento narrativo; não é o sistema de viagem mecânica dos PCs.

### 2.3 Correção necessária na proposta SPEC-015

A primeira versão da SPEC-015 tratava a integração de áreas de todos os jogos como uma trilha geral já definida. Isso excede a autorização atual da SPEC-010/SPEC-014 e não respeita integralmente CR-2026-032.

A SPEC-015 deve:
- definir o atlas e os contratos geográficos;
- consumir o inventário da SPEC-010 e os IDs da SPEC-012;
- iniciar o primeiro vertical slice com a build BG2:EE já suportada;
- tratar cada conversão de outro jogo como pacote candidato independente;
- exigir CR/ADR e aceite do mantenedor por fonte/pacote antes de download, instalação, conversão ou integração;
- manter os assets somente no laboratório;
- não modificar o papel da SPEC-014.

## 3. Capacidades técnicas já existentes

### 3.1 Inventário local da build

Arquivos principais:
- `src/infinity_ai/gamedata/formats.py`
- `src/infinity_ai/gamedata/source.py`
- `src/infinity_ai/gamedata/inventory.py`
- `tools/windows-lab/build_area_inventory.py`

Capacidades confirmadas por leitura de código:
- parser KEY V1 e BIFF V1 não comprimido;
- parser TLK V1;
- parser WMP V1.0;
- leitura de ARE e recursos por resref/tipo;
- leitura de TIS a partir da tabela de tilesets do BIF;
- resolução de nomes do world map via `dialog.tlk`;
- enumeração de áreas presentes em KEY e override;
- marcação `on_worldmap`, número do mapa, caption strref e presença em override;
- origem de dados read-only por filesystem/SSH;
- escrita do inventário derivado somente em `~/.infinity-ai/knowledge/install-<fingerprint>/`, fora do repositório.

O registro `AreaRecord` atual contém `resref`, `display_name`, `on_worldmap`, `worldmap_number`, `caption_strref` e `in_override`. Não contém coordenadas geográficas, projeção, parent locality, estado de cobertura, ligação a ponto de entrada ou rota de PC.

Evidência histórica S1c (2026-11-09): a instalação de laboratório inventariada tinha 423 recursos ARE e 45 áreas listadas em dois mapas WMP (números 0 e 2), todas com nome resolvido. Esse resultado é específico daquela build/fingerprint e não representa cobertura global de Faerûn nem inventário atualizado de todas as instalações.

### 3.2 Limites do parser WMP atual

`parse_wmp` em `gamedata/formats.py` reconhece WMP V1.0 e expõe:
- número do mapa;
- strref do nome do mapa;
- resref de cada área;
- flags da área;
- strrefs de caption e tooltip.

O parser não expõe ainda os demais campos de mapa/área necessários para posicionamento cartográfico, recursos de imagem, ícones, conexões e edição/reconstrução do world map. Os testes existentes constroem WMPs sintéticos e verificam a leitura básica; a evidência S1c demonstra leitura real do inventário da build histórica, não edição de WMP.

Não existe writer/assembler WMP no pacote atual. O primeiro gate do atlas deve ampliar a leitura por etapas e provar a estrutura com WMP real do laboratório, sem escrever na instalação.

### 3.3 Leitura e pré-visualização de áreas existentes

Arquivos:
- `src/infinity_ai/areas/are.py`
- `src/infinity_ai/areas/wed.py`
- `src/infinity_ai/areas/tis.py`
- `src/infinity_ai/areas/maps.py`
- `src/infinity_ai/areas/mos.py`
- `src/infinity_ai/areas/preview.py`

`render_area` consegue buscar ARE → WED → TIS → páginas PVRZ e gerar uma prévia RGB; opcionalmente sobrepõe mapa de busca e paredes. Isso é uma base útil para inspeção local de áreas, mas não é um importador nem um instalador de pacote.

A leitura atual é voltada aos formatos Infinity Engine/Enhanced Edition conhecidos pelo projeto. O parser de recursos documenta suporte a BIFF V1 não comprimido; arquivos nativos de NWN e IWD2 não podem ser tratados como se fossem recursos BG2:EE. Uma conversão comunitária que produza recursos BG2 compatíveis ainda precisa ser auditada por pacote.

### 3.4 Criação de áreas próprias

Arquivos:
- `src/infinity_ai/areas/build.py`
- `src/infinity_ai/areas/check.py`
- `src/infinity_ai/areas/recipe.py`
- `src/infinity_ai/areas/scene.py`
- `src/infinity_ai/areas/camera.py`
- `tools/area-author/render_area.py`
- `tools/windows-lab/build_new_area.py`

Capacidades:
- receita JSON versionada;
- render headless via Blender;
- escrita de ARE/WED/TIS/PVRZ/MOS e mapas SR/HT/LM;
- mapa de busca, paredes, entradas e passagens;
- manifesto com SHA-256 da receita, cena, imagem e arquivos;
- verificador de arquivos, colisão de nomes, caminho caminhável e referências;
- instalação no override do laboratório via SSH, somente com `--apply` e jogo fechado.

Limites importantes:
- nomes de áreas próprias usam IA####;
- o WED writer atual declara cinco overlays e não escreve portas;
- o checker é voltado às receitas/áreas próprias;
- `build_new_area.py` verifica nomes da build, não resolve o grafo completo de dependências de um pacote importado;
- não há conversor genérico que remapeie ARE/WED/TIS/PVRZ e todas as referências de uma área externa.

As quatro áreas da Estrela de Waukeen demonstram áreas novas e transições próprias; não são mapas importados de BG1.

### 3.5 Cópia de área existente

`src/infinity_ai/actions/areas.py` copia uma sala da build BG2:EE atual para IA####:
- altera o WED resref;
- remove atores, regiões, spawns, containers, itens e script do ARE;
- preserva o desenho referenciado pelo TIS original;
- é limitada a uma cópia de área da build de destino e não converte recursos de IWD/NWN.

## 4. Base geográfica existente

Contagem estática no branch analisado:
- 57 arquivos JSON em `knowledge/periods/1369-DR/regions/`;
- 18 arquivos JSON em `knowledge/periods/1369-DR/places/`;
- 5 receitas JSON de áreas em `knowledge/areas/` (quatro pavimentos da Estrela de Waukeen e a sala de teste; excluindo cenas, schema e arquivo auxiliar);
- 4 cenas JSON em `knowledge/areas/scenes/`.

Os registros canônicos de região/localidade já têm IDs estáveis, parent region, resumo, período, fontes e `area_resrefs`. Exemplos:
- `region:faerun` é a raiz;
- `region:amn` lista resrefs de áreas BG2;
- `place:docks` aponta para `AR0300`;
- `place:candlekeep` ainda não tem resrefs associados.

Os registros examinados não possuem coordenadas cartográficas, sistema de projeção, precisão, geometria, mapa-base ou conexões de viagem para PCs. A existência de uma região ou localidade no pacote canônico não significa que haja mapa jogável.

O documento 69 propõe `WorldRouteGraph` para itinerários de NPCs, com nós, arestas, datas e evidências. A camada de viagem mecânica dos PCs permanece por especificar e não deve reutilizar automaticamente as regras de deslocamento narrativo de NPCs.

## 5. Testes e evidências disponíveis

- `tests/test_gamedata.py`: testes sintéticos de KEY/BIF/TLK/WMP e inventário; o parser recusa WMP V2.0.
- `tests/test_area_files.py`, `test_area_recipe.py`, `test_area_scene.py`, `test_area_camera.py`: testes sintéticos de criação, leitura e validação de áreas.
- `tests/test_world_root.py`: valida hierarquia canônica e conhecimento regional, não desenho do mapa nem viagem mecânica de PCs.
- `.github/workflows/checks.yml`: compileall, unittest e verificações de ADRs históricos/arquivos protegidos.
- `docs/architecture/testing.md`: CI Python é sintético; P0/P1/P2 aprovados em VM ARM64 em 2026-11-08, sem homologação Windows x86-64 nativa; P4 multiplayer adiado.
- `tools/windows-lab/README.md`: laboratório BG2:EE P0/P1/P2 e inventário local; ainda não descreve um pipeline de importação de mapas externos.

Nenhum desses testes prova, por si só, que um WMP global modificado, uma combinação EET/IWD/NWN ou uma viagem de PCs funciona no jogo.

## 6. Gaps técnicos prioritários

| ID | Gap | Evidência/risco | Próxima ação |
|---|---|---|---|
| GAP-01 | Não existe registry/atlas de regiões e localidades com coordenadas | JSONs canônicos não têm coordenadas cartográficas | Definir schema de atlas que referencia IDs existentes |
| GAP-02 | WMP é apenas parcialmente lido | Parser expõe apenas subconjunto de campos; sem writer | POC read-only com WMP real; mapear campos e limites |
| GAP-03 | Não existe apresentação visual do atlas | Nenhum módulo de UI/mapa global no pacote atual | Decidir WMP nativo vs overlay próprio após POC |
| GAP-04 | Não há grafo mecânico de viagem para PCs | Documento 69 é de NPCs; ADR-0146 TRAVEL só conecta áreas próprias | Especificar e provar navegação PC separadamente |
| GAP-05 | Não há importador genérico map-only | Preview lê; criação escreve; cópia só BG2 local | Projetar pipeline separado, com adaptadores por fonte |
| GAP-06 | Portas e dependências de pacote não são cobertas pelo writer atual | WED writer não escreve portas; checker não valida pacote importado completo | Não reutilizar checker de criação como import validator |
| GAP-07 | Fontes externas têm compatibilidade/direitos distintos | IWD2/NWN usam engines/formats distintos; conversões e releases variam | Uma CR e uma matriz por projeto/pacote |
| GAP-08 | Cobertura e descoberta podem ser confundidas | Estados de SPEC-010 e estado visual de atlas são dimensões diferentes | Derivar estado visual de evidências; manter descoberta por PC separada |
| GAP-09 | Cronologias divergentes | Mapas-fonte podem refletir outras épocas | Registrar era e curar variante/compatibilidade por campanha |
| GAP-10 | Ambiente de homologação limitado | Evidência de engine em ARM64 VM; x86-64 nativo não executado | Manter laboratório isolado e evidência por build |

## 7. Arquitetura recomendada

Manter três pipelines independentes:

1. **Inventário e descoberta (SPEC-010):** identifica fontes, arquivos, áreas, proveniência, direitos, cronologia e compatibilidade. Nunca instala.
2. **Criação de áreas próprias (SPEC-014):** produz mapas novos a partir de receitas, cenas e assets permitidos; mantém IA#### e os gates atuais.
3. **Integração de áreas preexistentes (nova trilha da SPEC-015):** somente após CR/ADR e aceite por fonte/pacote; lê recursos locais, classifica dependências, remapeia referências quando autorizado, instala em cópia de laboratório e homologa. Não deve reutilizar a SPEC-014 como importador geral.

O atlas é uma quarta camada de produto/dados:
- referencia `region:*` e `place:*`;
- referencia o registro da SPEC-010 e o build fingerprint;
- associa subáreas e entradas homologadas;
- guarda posição cartográfica e evidência;
- deriva o estado visual de cobertura;
- mantém descoberta por personagem/campanha separada.

## 8. Plano de execução sugerido

### P0 — Consolidar contratos (documentação)

- Corrigir SPEC-015/ADR-0152/CR-2026-038 para refletir as políticas aprovadas.
- Diferenciar inventário, atlas, criação própria e integração de pacotes externos.
- Não afirmar que NWN/IWD são importáveis até prova.
- Preservar SPEC-014 sem ampliar seu escopo.

### P1 — Atlas de leitura da build atual (sem instalação/escrita)

- Consumir o inventário local existente.
- Definir schema do atlas que referencia regiões/localidades canônicas.
- Estender o parser WMP apenas após mapear campos com WMP real.
- Relacionar resrefs atuais a `place:*` com evidência; ambiguidades ficam UNKNOWN.
- Produzir relatório local, fora do GitHub, com build fingerprint.

### P2 — POC visual do mapa global

- Provar leitura de imagem/ícones/posições/rotas do WMP.
- Verificar se o WMP nativo permite a visualização desejada.
- Se os estados dinâmicos não forem possíveis no WMP, prototipar overlay separado que consome o mesmo registry.
- Não gravar WMP nem modificar a instalação até aprovação específica.

### P3 — Primeira integração de áreas

- Selecionar um único pacote de área BG2-compatible.
- Exigir source/version/hash, rights status, download aprovado e build isolada.
- Separar dependências de mapa, visual, mecânica ambiental e narrativa.
- Não importar quests/diálogos/progressão.
- Provar carregamento, transições, save/load e rollback.

### P4 — Adaptadores por fonte

- Avaliar EET/BG1, IWD1_EET, IWD2_EET e NWNForBG separadamente.
- Cada projeto/pacote recebe CR/ADR e aprovação própria.
- Uma conversão já instalada em BG2:EE pode ser inventariada como saída BG2-compatible, mas não presumida map-only nem com direitos liberados.
- Nunca baixar/instalar tudo de uma vez.

### P5 — Navegação de PCs e homologação

- Definir rotas, origem/destino, meio, custos e tempos com evidência.
- Distinguir travel graph de NPCs e viagem mecânica de PCs.
- Provar navegação e save/load em single-player antes de multiplayer.

### P6 — SPEC-016

- Consumir somente localidades START_READY do atlas.
- Separar birthplace, upbringing, residence, travel_history e starting_location.
- POC de início em área não padrão antes de declarar a capacidade.

## 9. Gates e condições de bloqueio

- Sem PR/CR/ADR aprovado, não instalar nem importar recursos externos.
- Sem direitos claros, status RESTRICTED/UNKNOWN.
- Sem WMP real inspecionado, não escrever/editar WMP.
- Sem mapeamento geográfico sustentado por evidência, não inventar coordenadas.
- Sem build fingerprint e cópia isolada, não instalar.
- Sem POC no jogo, não declarar área ativa/homologada.
- Sem POC multiplayer, não declarar PCs em localidades distintas.
- Nenhum asset binário de jogo/mod entra no repositório público.

## 10. Resultado desta auditoria

**A auditoria estática inicial está concluída.** Ela identifica as fundações reutilizáveis e os gaps, mas não substitui:
- leitura do WMP real da instalação atual;
- inventário atualizado da build que será usada;
- auditoria dos instaladores/releases e direitos de cada conversão;
- POCs no BG2:EE.

**Próxima entrega recomendada:** revisar SPEC-015/ADR-0152/CR-2026-038 com estas descobertas e iniciar P1 com leitura read-only do inventário/WMP atual, sem escrever na instalação.
