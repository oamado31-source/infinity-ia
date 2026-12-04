# Tarefas — SPEC-015 Atlas Global de Faerûn

**Status:** P2.3a merged no PR #88; P2.3b concluída (coleta v2 com 429/429 áreas, gate fechado em 2026-12-01); P3 concluída (S2r, ADR-0155: atlas híbrido); P4.1 e P4.2 concluídas (vínculos BOUND das nove áreas de Athkatla; estado e regra de composição); P4 revisada pela ADR-0156 (três camadas: área, região e mapa-múndi de mesa); P4 concluída: P4.2r, P4.3r e P4.4 (modelo e tela do mapa-múndi, S2s; Athkatla homologada, S2t); P4.5 concluída (quatro exteriores novos de Amn, S2u); próximas: curadoria de mais regiões e a viagem entre regiões (P6).

## Governança e auditoria

- [x] Executar auditoria estática inicial do repositório.
- [x] Registrar achados em docs/audits/AUDIT-2026-11-28-atlas-global-baseline.md.
- [x] Registrar aprovação de CR-2026-038, SPEC-015 e SPEC-016 no PR #84 e ratificação de ADR-0152/0153 pela ADR-0154.
- [x] Confirmar SPEC-010 e SPEC-014 como contratos compatíveis, sem ampliar o escopo da SPEC-014.
- [ ] Confirmar baseline BG2:EE/EEex, build fingerprint e instalações locais legitimamente adquiridas.

## WMP e inventário read-only

- [x] Executar inventário atualizado da build BG2:EE via tools/windows-lab/build_area_inventory.py (2026-11-28: 429 áreas, 45 no mapa-múndi, 45 com nome; evidência de terminal do mantenedor).
- [x] Preservar o inventário gerado em ~/.infinity-ai/knowledge/install-<fingerprint>/, fora do repositório (caminho local confirmado pela saída do comando).
- [x] Obter/inspecionar WMP real da build em modo read-only e comparar campos brutos, contagens e hashes com leitor independente (9.796 comparações, zero divergências, 2026-11-28).
- [x] Confirmar execução do inventário geral e persistência local conforme saída do comando, com prefixo de fingerprint c05b2b973695b622 coincidente com o relatório WMP. O JSON integral de áreas e seu hash não foram inspecionados nesta etapa.
- [x] Documentar os campos WMP V1.0 em docs/gamedata/wmp-v1-readonly.md.
- [x] Ampliar parser WMP V1.0 com metadados de mapa/área/links, fixtures sintéticas e bounds checks.
- [x] Gerar relatório WMP por build/fingerprint com hashes e metadados derivados, sem copiar assets para o repositório.
- [x] Disponibilizar coleta read-only do relatório pelos comandos `build_area_inventory.py --worldmaps` e `--worldmaps-only`.
- [x] Fixar suporte estrito em WMP V1.0; versões/variantes diferentes (incluindo V2.0) exigem parser e fixtures próprios.
- [x] Não criar writer WMP nem alterar a instalação nesta fase.
- [x] Validar CI: compileall, 772 testes Python (42 skips), 922 testes de cronologia, proteção de ADRs históricos e arquivos protegidos.

## Registry geográfico

- [x] Implementar projeção inicial privada dos IDs canônicos, referências candidatas por resref, posições WMP locais e hashes dos inventários; sem criar subáreas ou bindings homologados.
- [x] Criar schema v1 inicial e CLI local, com testes sintéticos (CI do head de código e7d0645 aprovada).
- [x] Executar a projeção com os dois inventários reais (75 nós, 429 candidatos, 45 observações WMP, 14 candidatos com referência canônica, zero IDs não resolvidos e zero referências não observadas; evidência de terminal).
- [x] Repetir a execução em worktree limpa e conferir a revisão determinística, sem alterar as mudanças locais de quests (head bda88b2, revisão idêntica).
- [ ] Revisar integridade referencial detalhada e curadoria de vínculos; a saída agregada não é auditoria independente de todos os registros.

- [ ] Definir schema versionado para revisão do atlas, região, localidade, subárea e binding de área.
- [ ] Referenciar IDs de SPEC-010, SPEC-012 e knowledge/periods sem duplicar registros.
- [ ] Definir sistema de coordenadas, projeção, fonte, precisão e revisão cartográfica.
- [ ] Preservar UNKNOWN quando coordenadas ou associações não tiverem evidência.
- [ ] Definir estado visual derivado PLANNED/PARTIAL/ACTIVE/RESTRICTED/UNKNOWN, sem substituir estados da SPEC-010.
- [ ] Separar estado técnico de cobertura da descoberta por personagem/campanha.

- [x] P2.2: implementar papéis geográficos, subáreas estáveis, pais explícitos e evidências canônicas; schema v2 opcional e piloto Athkatla.
- [x] P2.2: validar CI e execução real (11 nós, 9 subáreas e 9 referências listadas; zero homologações).
- [x] P2.2: revisão/continuidade aprovada pelo mantenedor, PR #87 merged após CI verde.
- [x] P2.3a: implementar auditoria de presença, origem e hash de ARE, metadados selecionados e cruzamento de regiões de viagem/entradas, com testes sintéticos.
- [x] P2.3a: validar CI, executar coleta real e reconciliar os 429 candidatos (429 lidos e interpretados nos campos selecionados; 423 KEY/BIF, 6 override, 763 regiões estáticas de viagem; evidência agregada de terminal).
- [x] P2.3a: revisão e merge do PR #88 após CI final aprovada; inspeção detalhada das conexões permanece pendente.
- [x] P2.3b: implementar leitura WED/TIS selecionada, referências PVRZ/BMP/MOS/BCS catalogadas, grafo estático e vínculos candidatos das subáreas curadas, sem promoção.
- [x] P2.3b: CI e primeira coleta real (375 WED, 390 TIS, 2.365 nomes PVRZ catalogados, 427/429 referências visuais observadas, 649 pares direcionados, nove vínculos candidatos, 93 sugestões, zero homologações).
- [x] P2.3b: diagnosticar as duas exceções visuais e as duas entradas UNKNOWN; revisar sugestões, causas e eventuais correções antes de fechar o gate (falso positivo do WED AR0510 corrigido; coleta v2 com 429/429; AR0603 e AR2900 classificadas como indisponíveis).
- [x] P2.3b: gate fechado pelo mantenedor em 2026-12-01; a validação de páginas PVRZ, mapas auxiliares, dependências ambientais e novas associações SPEC-010/012 passa para a P4, por área promovida.

## Mapa e navegação

- [x] P4: para cada área promovida, coletar de novo na build em uso e validar páginas PVRZ, mapas auxiliares e dependências ambientais (P4.1, nove áreas de Athkatla).

- [x] Executar POC WMP/UI nativa para mapa-base, imagem, marcadores, ícones e posições (S2r).
- [x] Implementar POC de estados cinza/parcial/ativo (S2r: bits aplicados pelo EEex em tempo de jogo, persistem no save).
- [x] Avaliar camada UI própria se WMP não suportar os estados exigidos (ADR-0155: só para fora de Amn, na P5).
- [x] P4: plano aprovado (CR-2026-043, docs/gamedata/atlas-p4-plano.md; D1(a) nunca rebaixar área revelada, D2(a) cinza para não reveladas, D3(a) as nove de Athkatla, D4(a) cidades sem área na P5).
- [x] P4.1: nova coleta na build em uso (áreas iguais às da c05b2b), 374/374 páginas PVRZ e os mapas auxiliares das nove áreas, 9/9 vínculos BOUND; ver docs/gamedata/atlas-p4-1-vinculos.md.
- [x] P4.2: derivação de estado (subárea e localidade), regra de composição testada nos 16 valores, gerador de INFAIATL.lua só com dados e marcas INFAI_ATL_*; ver docs/gamedata/atlas-p4-2-estado.md.
- [x] ~~P4.3: módulo no M_INFAIA.lua aplicando o atlas ao mapa nativo~~: substituída pela ADR-0156 (2026-12-02, três camadas de mapa); o atlas não altera o mapa da região.
- [x] P4.2r: modelo do mapa-múndi (manifesto knowledge/geography/1369-DR/mapa-mundi.v1.json, posições esquemáticas com evidência do cânone, região → mapa da região, cor pelas homologações); compose e o gerador do INFAIATL.lua retirados; ver docs/gamedata/atlas-p4-2r-mapa-mundi.md.
- [x] P4.3r: POC da tela do mapa-múndi no jogo (fundo de prova, regiões coloridas e cinza, clique em cinza recusado, região colorida volta ao mapa da região, botão no mapa regional, "Mapa regional" no título e no botão do mapa da área); aprovada no jogo, evidência S2s; ver docs/gamedata/atlas-p4-3r-tela.md.
- [x] P4.4: homologação das nove áreas de Athkatla (knowledge/geography/1369-DR/athkatla-homologacoes.v1.json, evidência S2t); arquivos da tela do laboratório trocados pelos do estado real (Amn ACTIVE).
- [x] P4.5: curadoria de Amn com cânone novo (region:umar-hills, region:windspear-hills), manifesto knowledge/geography/1369-DR/amn.v1.json (Trademeet AR2000, Fortaleza de'Arnise AR1300, Colinas de Umar AR1100, Colinas Lança-de-vento AR1200) e as duas colinas no mapa-múndi; 13/13 BOUND; as quatro homologadas no jogo (amn-homologacoes.v1.json, evidência S2u).
- [x] Decisões D5 (mapa licenciado no estilo dos jogos; sem licença adequada, desenho próprio), D6 (Amn colorida; Costa da Espada, Norte e Cormyr em cinza) e D7 (botão no mapa da região), 2026-12-02.
- [x] D5: pesquisar mapas de Faerûn existentes, licenças e compatibilidade de estilo antes da P4.2r (docs/gamedata/atlas-mapa-mundi-fontes.md: nenhum com licença adequada; caminho de desenho próprio).
- [ ] P4: gerador do arquivo de estados a partir do registry e módulo EEex de pedidos fechados (o probe M_INFAWM.lua da P3 já saiu do override).
- [ ] P5: tela própria do atlas para localidades fora de Amn, com fundo próprio ou licenciado.
- [x] P5.1a/b: Costa da Espada pelo EET — BG:EE + SoD (GOG 2.7.3.0) na VM, DLC Merger, EET v15.0, EET_end e EET_gui no BG2EE-P1 (cópia de segurança em BG2EE-P1-pre-eet), EEex e o nosso módulo de volta; M_INFAIA só carrega menus existentes (evidência S2y).
- [ ] P5.1c/d: coleta da build com EET, curadoria da primeira localidade da Costa e homologações refeitas.
- [x] Vincular uma área BG2:EE existente a uma localidade canônica com evidência (P4.1 e P4.4: nove áreas de Athkatla, S2t).
- [ ] P6: plano proposto (CR-2026-044, docs/gamedata/atlas-p6-plano.md; D1 Tethyr do ToB, D2 duração só com fonte, D3 viajar só quando o jogo deixa, D4 primeira chegada no modelo do jogo); aprovado em 2026-12-02.
- [x] P6.1: prova no motor (T0 a T4, save descartável, evidência S2v): SetWorldmap, AdvanceTime e LeaveAreaLUA por membro; cada mapa regional guarda o seu estado no save; ida e volta Amn ↔ Tethyr sem perda de pontos.
- [x] Mapa-múndi com o ano da campanha no título e no botão ("Mapa-múndi 1369 DR"), pedido do mantenedor em 2026-12-02.
- [x] P6.2: curadoria do Tethyr (region:marching-mountains, knowledge/geography/1369-DR/tethyr.v1.json, registry com várias curadorias) e homologação da entrada AR5200, Montanhas Fronteiriças (tethyr-homologacoes.v1.json, evidência S2w); Tethyr ACTIVE.
- [x] P6.3: ADR-0157 (viagem do próprio jogo em dois trechos pela Torre do Vigia, só a chegada acesa, viajar sempre pela borda, sem escrita no motor), rotas.v1.json com schema e validação, viagem no M_INFAIA.lua.
- [x] P6.4: ida e volta Amn ↔ Tethyr homologada no jogo, sem load no meio, e viagens nativas sem queda depois (evidência S2x).
- [ ] Definir viagem mecânica de PCs separada do grafo de NPCs do documento 69.
- [ ] Provar transição entre áreas no motor; não presumir que TRAVEL do ADR-0146 cubra áreas nativas.
- [ ] Testar save/load e retorno.

## Integração externa map-only — gates por pacote

- [ ] Abrir CR/ADR e obter aceite explícito antes de baixar/instalar cada projeto/pacote externo.
- [ ] Registrar projeto, release/commit, origem, tamanho, licença de código e licença/proveniência dos assets.
- [ ] Definir manifesto de pacote e mapeamento resref de origem/destino.
- [ ] Implementar detecção de colisões e validação de referências.
- [ ] Classificar dependências visuais/ambientais versus scripts e conteúdo narrativo.
- [ ] Garantir exclusão de quests, diálogos, flags, saves e progressão dos jogos-fonte.
- [ ] Avaliar BG1/EET, IWD1_EET, IWD2_EET e NWNForBG individualmente, sem instalar todos de uma vez.
- [ ] Integrar e homologar uma área-piloto somente após aprovação do pacote e build isolada.

## Validação e publicação

- [ ] Testar carregamento, navegação, paredes, portas, entradas, transições e dependências.
- [ ] Testar save/load e rollback para cada perfil de build.
- [ ] Auditar direitos e garantir que assets protegidos não entrem no repositório.
- [ ] Gerar relatório de cobertura por jogo, expansão, região, localidade e subárea.
- [ ] Obter homologação manual do mantenedor no jogo.
- [ ] Abrir PR separado para cada incremento funcional, com CI e evidência real.