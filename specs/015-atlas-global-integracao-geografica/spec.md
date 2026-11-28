# SPEC-015 — Atlas Global de Faerûn e Integração Geográfica de Áreas

**Versão:** 0.1 — aprovada pelo mantenedor.  
**Data:** 2026-11-28.  
**Status:** APROVADA como especificação; não autoriza instalação/importação de assets externos nem escrita de WMP.  
**Rastreabilidade:** CR-2026-038; ADR-0152 (ratificada por ADR-0154); SPEC-005, SPEC-010, SPEC-012, SPEC-014; ADR-0094, ADR-0111, ADR-0113, ADR-0146, ADR-0149, ADR-0150, ADR-0151 e ADR-0154; CR-2026-012, CR-2026-030 e CR-2026-032.

## 1. Objetivo

Definir e implementar um único atlas geográfico de **Faerûn** para o Infinity AI, reutilizando o inventário local da build BG2:EE, os IDs geográficos canônicos e as evidências existentes. O primeiro vertical slice deve funcionar sobre a build BG2:EE já suportada, sem instalar ou importar novos pacotes.

O objetivo de produto é **integrar geografia e áreas, não campanhas**. O jogador deverá abrir uma única instância do jogo e navegar por um único mapa global. Localidades sem cobertura jogável homologada permanecem visíveis em cinza escuro, sem serem apresentadas como acessíveis.

BG1/SoD, IWD1/IWD2, NWN e conversões comunitárias são fontes candidatas para etapas posteriores. Esta SPEC define o contrato do atlas e os gates de integração, mas **não concede autorização geral para baixar, instalar, converter ou importar recursos desses projetos**. Cada pacote externo exige auditoria de conteúdo/direitos e CR/ADR própria, aceite explícito do mantenedor e build isolada. A criação de áreas novas continua pertencendo à SPEC-014. O baseline canônico inicial é 1369 DR; áreas de outras épocas exigem curadoria, sem presumir validade temporal.

## 2. Escopo

### 2.1 Fontes geográficas candidatas

- Baldur's Gate, Tales of the Sword Coast, Siege of Dragonspear, Baldur's Gate II e Throne of Bhaal.
- Icewind Dale, Heart of Winter, Trials of the Luremaster e Icewind Dale II.
- Neverwinter Nights e expansões/módulos cuja conversão de áreas para BG2:EE seja comprovada.
- Conversões e mods comunitários catalogados pela SPEC-010.
- Áreas novas produzidas pelo Infinity AI conforme SPEC-014.

Uma fonte candidata não é automaticamente uma área disponível nem uma autorização de instalação. A SPEC-010 está registrada como proposta de inventário; seus estados de evidência devem ser preservados, e cada projeto/pacote externo precisa de aprovação própria antes de qualquer download, extração, instalação ou integração.

### 2.2 Integração map-only

A integração **map-only** é o alvo funcional para pacotes externos, mas só pode ocorrer após CR/ADR e aceite do mantenedor para a fonte e versão específicas, em conformidade com SPEC-010 §11, SPEC-014, CR-2026-030/032 e ADR-0111. O pacote aprovado pode conter somente:
- geometria e desenho da área;
- tiles, texturas, overlays e mapas auxiliares necessários;
- dados de paredes, portas, regiões caminháveis, iluminação e entradas;
- transições e passagens estritamente necessárias para navegar entre áreas;
- dependências visuais/ambientais indispensáveis e explicitamente classificadas.

Não fazem parte da integração inicial:
- quests originais;
- diálogos e textos narrativos dos jogos-fonte;
- flags, variáveis e progressão de campanhas;
- scripts de quest, romance, campanha ou sequência narrativa;
- saves ou estado de campanha dos jogos-fonte;
- NPCs, criaturas, itens e fichas originais como conteúdo obrigatório.

Um script ambiental só poderá ser incluído se for indispensável ao funcionamento da área, estiver classificado como tal, tiver proveniência/direitos verificados e passar por revisão própria. A presença de um script em um pacote de conversão não o torna automaticamente elegível.

### 2.3 Resultado de produto

- Um único mapa global de Faerûn.
- Um registro geográfico único, sem duplicar os catálogos da SPEC-010, SPEC-012 ou SPEC-005.
- Localidades e subáreas associadas a recursos efetivamente disponíveis na build.
- Estados visuais de cobertura e acesso.
- Navegação entre localidades e áreas homologadas.
- Um perfil-alvo de execução BG2:EE para a campanha integrada; compatibilidade cumulativa só será declarada após POC por combinação de mods/build.
- Possibilidade de acrescentar áreas e fontes sem reconstruir o atlas inteiro.

## 3. Não objetivos

- Integrar as quests, diálogos ou campanhas originais dos jogos-fonte.
- Reproduzir BG1, IWD ou NWN como campanhas dentro de BG2:EE.
- Importar automaticamente NPCs, criaturas, itens, magias, fichas ou sistemas de regras.
- Prometer compatibilidade cumulativa de EET, IWD1_EET, IWD2_EET e NWNForBG antes de POCs.
- Cobrir todo Toril nesta fase; o escopo geográfico inicial é Faerûn.
- Gerar proceduralmente todas as áreas ausentes.
- Tratar o mapa canônico, o estado de desenvolvimento e a descoberta individual do personagem como a mesma informação.
- Implementar início de personagem em qualquer localidade; isso pertence à SPEC-016.
- Declarar suporte multiplayer antes dos gates da ADR-0113 e SPEC-002.

## 4. Relação com o que já existe

| Artefato | Responsabilidade preservada | Uso nesta SPEC |
|---|---|---|
| SPEC-005 / pacote 1369 DR | Cânone, época e fontes | Validar contexto temporal e referências canônicas |
| SPEC-010 | Inventário de fontes, áreas, recursos, direitos e compatibilidade (estado atual: PROPOSTA) | Fonte de metadados/evidências a reutilizar; não duplica o inventário nem autoriza instalação/importação |
| SPEC-012, categoria 08 | Enciclopédia de regiões/localidades/áreas | Reutilizar IDs e relações; não criar enciclopédia paralela |
| SPEC-014 | Criação, reconstrução pontual e engenharia de áreas próprias | Pipeline separado de criação; reconstrução/importação é secundária e exige aprovação específica; não converter esta SPEC em importador genérico |
| SPEC-011 e SPEC-013 | Quests próprias do Infinity AI | Fora do escopo de importação de quests dos jogos |
| CR-2026-012 e documento 69 | Geografia de Faerûn e grafo candidato de itinerários de NPCs | Referências conceituais; viagem de PCs requer contrato próprio nesta SPEC |
| ADR-0146/0149/0150/0151 | Áreas próprias, arquivos, passagens e homologação | Reutilizar regras comprovadas para áreas novas, sem presumir que resolvam importação multijogo |

A SPEC-010 continua sendo inventário e não autoriza integração por si só; seu estado atual é PROPOSTA. A SPEC-014 permanece a oficina de criação de áreas próprias e não será ampliada para virar importador genérico. A trilha de integração de áreas preexistentes desta SPEC é independente e cada fonte/pacote externo depende de CR/ADR e aceite do mantenedor.

## 5. Modelo geográfico e referências

### 5.1 Hierarquia

O atlas deverá distinguir, no mínimo:

1. Mundo/continente: Faerûn.
2. Região ou reino: por exemplo, Amn, Costa da Espada, Norte e Icewind Dale.
3. Localidade: cidade, vila, porto, ilha, fortaleza, ruína ou complexo.
4. Subárea: distrito, exterior, interior, dungeon, andar ou pavimento efetivamente carregável.
5. Recurso de área: arquivos e dependências usados pela build.

A hierarquia é geográfica, não uma sequência de quests. Uma localidade pode existir no cânone sem possuir qualquer subárea jogável.

### 5.2 Identificadores e fontes de verdade

- Cada região/localidade deve usar um identificador estável e, quando disponível, referenciar os IDs canônicos já existentes, como region:* e place:*.
- Cada subárea deve referenciar o registro de área da SPEC-010 e preservar jogo-fonte, expansão, versão, commit/release, resref original e evidência.
- A SPEC-012 permanece responsável pelo catálogo enciclopédico e pela categoria 08; o atlas guarda apenas os dados espaciais e os vínculos necessários à navegação.
- O pacote anual 1369 DR continua sendo a fonte do contexto histórico. A presença de um registro em regions/ ou places/ não comprova mapa jogável.
- IDs internos do atlas não devem depender do nome exibido, idioma, resref ou posição na imagem.
- O parser existente parse_wmp em src/infinity_ai/gamedata/formats.py lê WMP V1.0 de forma parcial: número/nome do mapa, resref das áreas, flags e strrefs de caption/tooltip. O inventário local já usa esses dados para associar áreas a mapas e resolver nomes por TLK.
- O parser atual não expõe todos os dados cartográficos necessários para reconstruir/editar o mapa (por exemplo, posicionamento e demais referências visuais/de conexão) e não há writer/assembler WMP. A primeira etapa deve ser read-only, baseada em WMP real da build, sem modificar a instalação.

### 5.3 Posicionamento cartográfico

Cada região/localidade exibida no mapa deverá possuir:
- coordenadas no sistema de referência do atlas;
- identificação da projeção, escala/unidade e revisão cartográfica;
- fonte/evidência para o posicionamento;
- precisão ou incerteza explícita;
- relação com o mapa-base e com os limites regionais, quando conhecidos.

Não inventar coordenadas, fronteiras, rotas ou distâncias. Quando a fonte não permitir posicionamento confiável, manter UNKNOWN e encaminhar para curadoria.

O mapa-base visual deve ser próprio ou ter licença que permita o uso pretendido. Mapas, imagens ou artes protegidas de Forgotten Realms e dos jogos não podem ser copiados para o repositório público.

## 6. Estado de cobertura e apresentação

O estado de desenvolvimento é independente da descoberta do personagem.

| Estado | Significado | Apresentação mínima |
|---|---|---|
| PLANNED | Localidade catalogada, sem subárea jogável homologada | Cinza escuro; não acessível |
| PARTIAL | Uma parte declarada da localidade foi integrada e homologada; há lacunas | Áreas disponíveis destacadas; lacunas em cinza |
| ACTIVE | O escopo de subáreas declarado para a localidade está homologado | Colorida e acessível nos pontos validados |
| RESTRICTED | Direitos, segurança ou incompatibilidade impedem uso | Não acessível; motivo visível ao GM |
| UNKNOWN | Evidência insuficiente para classificar | Não acessível; não inferir disponibilidade |

ACTIVE exige que o escopo esperado da localidade esteja declarado; não significa que todas as construções ou áreas possíveis do local tenham sido inventariadas.

A descoberta in-world deve ser uma dimensão separada, por personagem/campanha, e não pode mudar o estado técnico de desenvolvimento. A visualização do GM poderá exibir todo o atlas e suas lacunas. A apresentação aos jogadores deverá respeitar a política de descoberta da campanha, sem ocultar ou falsificar o estado técnico.

Os estados de apresentação do atlas são derivados, não substituem os estados de evidência da SPEC-010. A cobertura COMPLETE/PARTIAL/UNMAPPED/UNVERIFIED e os estados DISCOVERED/SOURCE_VISIBLE/DOWNLOAD_VERIFIED/ASSET_PARSED/INSTALLED_TESTED/RIGHTS_CLEARED/INTEGRATION_APPROVED permanecem na fonte de inventário. O atlas pode derivar PLANNED/PARTIAL/ACTIVE/RESTRICTED/UNKNOWN para a UI, sem sobrescrever esses campos.

Uma localidade PARTIAL só poderá oferecer as subáreas individualmente homologadas. Uma área cinza não pode ser aberta por clique, viagem ou seleção de início.

## 7. Integração de áreas e dependências

### 7.1 Pipeline de admissão

1. Identificar fonte primária, versão, release/commit, licença, dependências e o que o pacote realmente converte.
2. Abrir CR/ADR para a fonte/pacote, registrar nome, origem e tamanho do download, direitos de código e assets e obter aceite explícito do mantenedor antes de baixar/instalar.
3. Confirmar a existência de uma cópia isolada da build de destino e um baseline/fingerprint pinado; só então extrair localmente e registrar hashes/proveniência.
4. Interpretar os arquivos e construir a relação entre região, localidade, subárea e recursos.
5. Classificar cada recurso como mapa/área, dependência visual, dependência ambiental, conteúdo narrativo, conteúdo de campanha ou desconhecido.
6. Excluir quests, diálogos, progressão e scripts narrativos da integração map-only.
7. Resolver colisões de resref e referências, preservando a identidade de origem e o mapeamento para o destino.
8. Instalar somente em cópia de laboratório, com o jogo fechado e build pinada.
9. Executar testes estáticos, de carregamento, transição, navegação, save/load e rollback.
10. Exigir inspeção e homologação no jogo antes de marcar a área como integrada.

### 7.2 Namespacing e colisões

- O resref original deve ser preservado como metadado de origem.
- Cada recurso instalado deve possuir resref de destino único na build.
- Áreas próprias da SPEC-014 continuam usando o namespace IA####.
- Áreas importadas não podem sobrescrever silenciosamente áreas do BG2:EE ou de outros mods.
- O mecanismo de remapeamento deve atualizar todas as referências relacionadas e gerar relatório de colisões.
- A estratégia final de prefixos/nomes será definida após a POC de cada fonte; esta SPEC não fixa um prefixo sem evidência.

### 7.3 Build e compatibilidade

- Cada pacote externo exige aprovação individual e uma combinação BG2:EE/EEex/mods com fingerprint, ordem, versões e hashes; a lista de candidatos da SPEC-010 não é uma ordem de instalação autorizada.
- A compatibilidade de um componente isolado não prova compatibilidade da combinação.
- A ordem de instalação documentada pelos projetos é referência, não garantia.
- Falhas bloqueiam a promoção do pacote; preservar o último baseline aprovado.
- A integração inicial é single-player. O gate multiplayer permanece separado.

## 8. Cronologia e variantes

Os mapas são recursos geográficos, mas podem representar épocas ou estados históricos diferentes.

- Registrar jogo-fonte, época/intervalo conhecido e fonte de evidência.
- O baseline de campanha é 1369 DR, configurável por campanha conforme as decisões existentes.
- Não presumir que mapas de IWD1 (1281 DR), IWD2 (1312 DR) ou NWN (1372 DR) representem automaticamente a condição física de uma localidade em 1369 DR.
- Uma área poderá ser aprovada como geograficamente reutilizável, exigir variante, ser apenas referência ou permanecer UNKNOWN.
- A validação temporal não deve importar quests, eventos ou estado narrativo do jogo-fonte.

## 9. Mapa-múndi e navegação

- O jogador deve acessar um único mapa global, sem iniciar BG1, IWD ou NWN separadamente.
- O inventário da build atual já lê WMP V1.0 e enumera áreas em mapas-múndi; isso não equivale a um mapa global editável. O parser atual é parcial e não há writer WMP.
- POC-WMP-01 deve ler WMP real e identificar campos de mapa, imagem, posições, ícones, ligações e transições antes de qualquer proposta de escrita.
- Uma POC deverá verificar se WMP/UI nativa consegue representar estados cinza/parcial/ativo. Se não, poderá ser proposta uma camada de interface própria, mantendo o registry como fonte da verdade.
- Cada ponto de viagem deve apontar para uma localidade e uma entrada/subárea homologada.
- As rotas de PCs devem registrar origem, destino, meio, evidência e restrições. Distância, duração e custo sem fonte ficam UNKNOWN.
- Não permitir viagem para localidade PLANNED, RESTRICTED ou UNKNOWN.
- O mecanismo de transição precisa ser comprovado. O TRAVEL atual do ADR-0146 conecta áreas próprias e não é uma solução geral para transitar entre duas áreas nativas do jogo.
- O grafo de itinerários do documento 69 é para NPCs e não deve ser reutilizado automaticamente como sistema de viagem mecânica de PCs.

## 10. Proveniência, direitos e armazenamento

- Assets de jogos e mods permanecem na instalação local/laboratório, conforme CR-2026-030/032.
- Não incluir ARE, WED, TIS, PVRZ, MOS, BMP, áudio, modelos, imagens, saves ou outros binários proprietários no repositório público.
- O repositório poderá conter schemas, ferramentas próprias, metadados permitidos, IDs, hashes, relatórios não protegidos e receitas de áreas originais.
- Código, licença de código, licença de arte e permissão de uso/distribuição são dimensões separadas.
- Fonte sem direitos claros permanece RESTRICTED ou UNKNOWN; não se promove a ACTIVE.
- A extração local deve ser idempotente e associada ao fingerprint da instalação.

## 11. Requisitos verificáveis (EARS)

- **REQ-WORLD-001 — Atlas único:** QUANDO o jogador abrir o mapa-múndi, o sistema DEVERÁ apresentar um único atlas global de Faerûn para a build/campanha selecionada.
- **REQ-WORLD-002 — Registro geográfico:** QUANDO uma região/localidade/subárea for registrada, o sistema DEVERÁ atribuir IDs estáveis e relações explícitas entre os níveis.
- **REQ-WORLD-003 — Reuso de catálogos:** QUANDO uma área for vinculada ao atlas, o sistema DEVERÁ referenciar a SPEC-010 e os IDs canônicos/enciclopédicos disponíveis, sem criar inventário conflitante.
- **REQ-WORLD-004 — Evidência de mapa:** QUANDO uma localidade for exibida, o sistema DEVERÁ distinguir existência canônica, recurso encontrado, recurso extraído, recurso instalado e área homologada.
- **REQ-WORLD-005 — Posicionamento:** QUANDO uma localidade receber coordenadas, o sistema DEVERÁ guardar sistema de referência, revisão, fonte e precisão; sem evidência, o valor DEVERÁ permanecer UNKNOWN.
- **REQ-WORLD-006 — Estado planejado:** QUANDO não houver subárea homologada, a localidade DEVERÁ aparecer como PLANNED/cinza e não poderá ser acessada.
- **REQ-WORLD-007 — Estado parcial:** QUANDO somente parte das subáreas estiver homologada, o sistema DEVERÁ expor apenas essas subáreas e indicar as lacunas.
- **REQ-WORLD-008 — Estado ativo:** QUANDO o escopo declarado de uma localidade estiver homologado, ela PODERÁ ser marcada ACTIVE e oferecer apenas entradas testadas.
- **REQ-WORLD-009 — Direitos:** QUANDO direitos ou proveniência forem desconhecidos/restritos, o recurso NÃO DEVERÁ ser promovido para integração utilizável.
- **REQ-WORLD-010 — Separação de descoberta:** QUANDO a descoberta de uma localidade mudar para um personagem, o estado técnico PLANNED/PARTIAL/ACTIVE NÃO DEVERÁ mudar.
- **REQ-WORLD-011 — Integração map-only:** QUANDO uma área-fonte for integrada, quests, diálogos, flags, progressão e scripts narrativos NÃO DEVERÃO ser importados.
- **REQ-WORLD-012 — Dependências ambientais:** QUANDO uma dependência não narrativa for necessária para carregar/desenhar/navegar na área, ela DEVERÁ ser classificada, justificada, licenciada e validada.
- **REQ-WORLD-013 — Colisões:** QUANDO houver colisão de resref ou referência, a integração DEVERÁ bloquear a promoção até que o remapeamento seja completo e verificado.
- **REQ-WORLD-014 — Compatibilidade por build:** QUANDO um pacote for instalado, o sistema DEVERÁ registrar fingerprint, versões, ordem, dependências e resultado dos testes.
- **REQ-WORLD-015 — Isolamento:** QUANDO recursos de jogos/mods forem extraídos ou instalados, a operação DEVERÁ ocorrer em laboratório/cópia isolada, sem modificar originais ou main.
- **REQ-WORLD-016 — Cronologia:** QUANDO uma área vier de outra época, a validade para o período da campanha DEVERÁ ser curada ou marcada UNKNOWN; não presumir compatibilidade temporal.
- **REQ-WORLD-017 — Rotas:** QUANDO uma rota for publicada, DEVERÁ possuir origem, destino, modo e evidência; distância/tempo/custo sem evidência ficam UNKNOWN.
- **REQ-WORLD-018 — Viagem:** QUANDO o jogador tentar viajar, o destino DEVERÁ ter uma entrada homologada e a transição deverá ser suportada pela build.
- **REQ-WORLD-019 — WMP/UI:** ANTES de declarar o mapa global dinâmico concluído, DEVERÁ existir POC que prove mapa, ícones, estados de cobertura e acesso.
- **REQ-WORLD-020 — Um runtime:** QUANDO uma campanha integrada for iniciada, ela DEVERÁ usar uma única build/instância BG2:EE aprovada, sem exigir iniciar o jogo-fonte.
- **REQ-WORLD-021 — Quests fora de escopo:** A integração de uma área NÃO DEVERÁ iniciar nem alterar quests/campanhas originais dos jogos-fonte.
- **REQ-WORLD-022 — Save/load:** QUANDO uma campanha salvar e recarregar após viagem, localidade, área, build e revisão do atlas DEVERÃO permanecer coerentes ou entrar em reconciliação explícita.
- **REQ-WORLD-023 — Rollback:** QUANDO um pacote causar falha, o laboratório DEVERÁ permitir retornar ao baseline anterior sem promover a build defeituosa.
- **REQ-WORLD-024 — Multiplayer:** NENHUMA capacidade multiplayer de mapa/viagem será declarada sem POC host + clientes conforme ADR-0113/SPEC-002.
- **REQ-WORLD-025 — Aprovação por pacote:** QUANDO uma fonte externa for considerada para importação, o sistema DEVERÁ exigir CR/ADR e aceite explícito do mantenedor para projeto, versão, conteúdo e direitos antes de download, instalação ou conversão.
- **REQ-WORLD-026 — WMP read-only:** ANTES de qualquer escrita/alteração de WMP, DEVERÁ existir POC de leitura do arquivo real, mapeamento documentado dos campos, writer validado em fixture e aprovação específica de instalação.
- **REQ-WORLD-027 — Separação de pipelines:** QUANDO uma área for criada por receita própria, DEVERÁ usar SPEC-014; QUANDO uma área preexistente for importada, DEVERÁ usar pipeline/adaptador separado e aprovado, sem ampliar implicitamente o escopo da SPEC-014.

## 12. Critérios de aceite

A primeira entrega demonstrável desta SPEC (vertical slice do atlas sobre a build atual) exige:

1. Registry geográfico com pelo menos uma região, uma localidade e subáreas referenciando IDs existentes e o inventário local da build.
2. Ingestão read-only de WMP real da build atual, com fingerprint e relatório local fora do repositório.
3. Um mapa global de prova com estados PLANNED, PARTIAL e ACTIVE demonstrados por dados de teste e sem coordenadas inventadas.
4. POC real de apresentação do mapa e estados na build escolhida, ou decisão fundamentada de camada UI própria.
5. Pelo menos uma área já existente na build BG2:EE vinculada a uma localidade e inspecionada por preview/load, sem importar outro jogo.
6. Manifesto de build, hashes, testes e evidência; nenhum asset protegido no repositório.
7. Nenhuma afirmação de suporte multiplayer antes do gate correspondente.

A importação de uma área de BG1/IWD/NWN não é requisito do primeiro vertical slice. Cada pacote externo entra em etapa posterior, somente com CR/ADR e aceite do mantenedor próprios, instalação isolada, auditoria de direitos e homologação no jogo.

A primeira entrega não exige que todos os jogos e todas as localidades estejam integrados. A cobertura deverá ser publicada por jogo, expansão, região, localidade, subárea, estado de direitos e estado de homologação.

## 13. Questões abertas para clarificação/POC

- Quais campos WMP ainda precisam ser lidos para reconstruir imagem, posição, ícones, ligações e transições?
- WMP é suficiente para mapa global e estados dinâmicos ou será necessária uma camada de UI?
- Qual combinação de BG2:EE/EEex/EET será o primeiro perfil integrado aprovado?
- Quais componentes dos projetos IWD1_EET, IWD2_EET e NWNForBG podem ser instalados sem campanhas/quests?
- Qual política de nomes de destino evita colisões em todas as fontes?
- Quais localidades e subáreas dos jogos-fonte são válidas para 1369 DR?
- Qual pacote externo, se houver, será o primeiro piloto após aprovação específica? Balduran's Ship pode ser investigado como área-fonte BG1 quando a instalação e os direitos de uso local forem confirmados; os resrefs e dependências devem ser validados no inventário real, não presumidos.
- Como representar visualmente regiões grandes com cobertura parcial sem sugerir que a região inteira está completa?

## 14. Governança

Esta SPEC define comportamento e critérios, não autoriza instalação. Sua aprovação exige CR/ADR conforme ADR-0111. Cada fase de implementação, instalação ou mudança de build exige plano, tarefas, testes, evidências, revisão e PR. O repositório não recebe binários protegidos.