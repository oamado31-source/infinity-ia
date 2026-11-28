# SPEC-015 — Atlas Global de Faerûn e Integração Geográfica de Áreas

**Versão:** 0.1 — proposta para revisão.  
**Data:** 2026-11-28.  
**Status:** PROPOSTA; não autoriza implementação, instalação ou importação de assets.  
**Rastreabilidade:** CR-2026-038; ADR-0152 (proposta); SPEC-005, SPEC-010, SPEC-012, SPEC-014; ADR-0094, ADR-0111, ADR-0113, ADR-0146, ADR-0149, ADR-0150 e ADR-0151; CR-2026-012, CR-2026-030 e CR-2026-032.

## 1. Objetivo

Construir um único atlas geográfico de **Faerûn** para o Infinity AI e integrar, em uma única build de BG2:EE, as áreas exploráveis que já existem em Baldur's Gate, Icewind Dale, Neverwinter Nights e conversões/mods aprovados.

O objetivo é **integrar geografia e áreas, não campanhas**. O jogador deverá abrir uma única instância do jogo e navegar por um único mapa global. Localidades com áreas homologadas serão acessíveis; localidades ainda não construídas ou sem cobertura suficiente permanecerão visíveis em cinza escuro, sem serem apresentadas como jogáveis.

O atlas deve crescer por adição incremental: fontes existentes primeiro, áreas novas produzidas pelo pipeline da SPEC-014 depois. A fase inicial usa 1369 DR como referência canônica, sem presumir que toda área originária de outra época represente automaticamente o estado de 1369 DR.

## 2. Escopo

### 2.1 Fontes geográficas candidatas

- Baldur's Gate, Tales of the Sword Coast, Siege of Dragonspear, Baldur's Gate II e Throne of Bhaal.
- Icewind Dale, Heart of Winter, Trials of the Luremaster e Icewind Dale II.
- Neverwinter Nights e expansões/módulos cuja conversão de áreas para BG2:EE seja comprovada.
- Conversões e mods comunitários catalogados pela SPEC-010.
- Áreas novas produzidas pelo Infinity AI conforme SPEC-014.

Uma fonte candidata não é automaticamente uma área disponível. Cada recurso deve avançar pelos estados de evidência, direitos, compatibilidade e homologação da SPEC-010.

### 2.2 Integração map-only

O pacote integrado pode conter somente:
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
- Um único perfil de execução BG2:EE para a campanha integrada, com build/modpack pinado.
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
| SPEC-010 | Inventário de fontes, áreas, recursos, direitos e compatibilidade | Fonte técnica de registros e evidências; não duplicar o inventário |
| SPEC-012, categoria 08 | Enciclopédia de regiões/localidades/áreas | Reutilizar IDs e relações; não criar enciclopédia paralela |
| SPEC-014 | Criação, reconstrução e engenharia de áreas novas | Consumir áreas próprias e suas receitas; não substituir seu pipeline |
| SPEC-011 e SPEC-013 | Quests próprias do Infinity AI | Fora do escopo de importação de quests dos jogos |
| CR-2026-012 e documento 69 | Geografia de Faerûn e grafo candidato de itinerários de NPCs | Referências conceituais; viagem de PCs requer contrato próprio nesta SPEC |
| ADR-0146/0149/0150/0151 | Áreas próprias, arquivos, passagens e homologação | Reutilizar regras comprovadas para áreas novas, sem presumir que resolvam importação multijogo |

A SPEC-010 continua sendo inventário e não passa a autorizar integração por si só. Esta SPEC, após aprovação própria, define o processo de integração geográfica. A SPEC-014 continua sendo a oficina de criação de áreas originais.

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

Uma localidade PARTIAL só poderá oferecer as subáreas individualmente homologadas. Uma área cinza não pode ser aberta por clique, viagem ou seleção de início.

## 7. Integração de áreas e dependências

### 7.1 Pipeline de admissão

1. Identificar fonte primária, versão, release/commit, licença e dependências.
2. Confirmar que os arquivos podem ser obtidos de uma instalação ou pacote legitimamente adquirido.
3. Extrair em ambiente local isolado e registrar hashes/proveniência.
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

- Cada combinação de BG2:EE, EEex, EET, IWD1_EET, IWD2_EET, NWNForBG e demais mods deve possuir fingerprint, ordem, versões e hashes.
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
- A solução deverá avaliar o uso de WMP e da infraestrutura de mapa-múndi existente, mas não presumir que WMP suporte sozinho a camada dinâmica de status cinza/parcial/ativo.
- Uma POC deverá verificar se o mapa visual, os ícones, as rotas e os estados podem ser representados na UI nativa. Se não, poderá ser proposta uma camada de interface própria, mantendo a fonte de verdade no registro geográfico.
- Cada ponto de viagem deve apontar para uma localidade e uma entrada/subárea homologada.
- As rotas devem registrar origem, destino, meio, evidência e restrições. Distância, duração e custo sem fonte ficam UNKNOWN.
- Não permitir viagem para localidade PLANNED, RESTRICTED ou UNKNOWN.
- A transição entre áreas deve usar mecanismo comprovado na build e respeitar as regras de autoridade do host.
- O grafo de viagem de PCs não deve ser confundido com o itinerário narrativo de NPCs do documento 69.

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

## 12. Critérios de aceite

A primeira entrega demonstrável desta SPEC exige:

1. Registro geográfico com pelo menos uma região, uma localidade e suas subáreas, referenciando os catálogos existentes.
2. Um mapa global de Faerûn com ao menos estados PLANNED, PARTIAL e ACTIVE demonstrados em dados de teste.
3. Uma POC real que prove como o mapa visual e os estados são exibidos na build escolhida.
4. Pelo menos um pacote de áreas-fonte integrado em cópia isolada, com dependências e resrefs auditados.
5. Demonstração no jogo de carregamento, movimentação, entrada/saída e save/load das áreas-piloto.
6. Evidência de que quests, diálogos e progressão do jogo-fonte não foram importados pela trilha map-only.
7. Relatório de direitos/proveniência e prova de que nenhum asset protegido entrou no repositório.
8. Manifesto de build reproduzível, ordem de instalação, hashes, testes e rollback.
9. Nenhuma afirmação de suporte multiplayer antes do gate correspondente.

A primeira entrega não exige que todos os jogos e todas as localidades estejam integrados. A cobertura deverá ser publicada por jogo, expansão, região, localidade, subárea, estado de direitos e estado de homologação.

## 13. Questões abertas para clarificação/POC

- WMP é suficiente para mapa global e estados dinâmicos ou será necessária uma camada de UI?
- Qual combinação de BG2:EE/EEex/EET será o primeiro perfil integrado aprovado?
- Quais componentes dos projetos IWD1_EET, IWD2_EET e NWNForBG podem ser instalados sem campanhas/quests?
- Qual política de nomes de destino evita colisões em todas as fontes?
- Quais localidades e subáreas dos jogos-fonte são válidas para 1369 DR?
- Qual será a primeira fonte-piloto? Balduran's Ship (AR1501–AR1504) é candidato para testar extração/conversão de áreas BG1, não uma dependência da SPEC.
- Como representar visualmente regiões grandes com cobertura parcial sem sugerir que a região inteira está completa?

## 14. Governança

Esta SPEC define comportamento e critérios, não autoriza instalação. Sua aprovação exige CR/ADR conforme ADR-0111. Cada fase de implementação, instalação ou mudança de build exige plano, tarefas, testes, evidências, revisão e PR. O repositório não recebe binários protegidos.