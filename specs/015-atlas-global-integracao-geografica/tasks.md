# Tarefas — SPEC-015 Atlas Global de Faerûn

**Status:** todas pendentes, exceto auditoria estática P0 já registrada; implementação bloqueada até aprovação da CR/ADR/SPEC.

## Governança e auditoria

- [x] Executar auditoria estática inicial do repositório.
- [x] Registrar achados em docs/audits/AUDIT-2026-11-28-atlas-global-baseline.md.
- [ ] Aprovar CR-2026-038, ADR-0152 e SPEC-015.
- [ ] Confirmar SPEC-010 e SPEC-014 como contratos compatíveis, sem ampliar o escopo da SPEC-014.
- [ ] Confirmar baseline BG2:EE/EEex, build fingerprint e instalações locais legitimamente adquiridas.

## WMP e inventário read-only

- [ ] Executar inventário atualizado da build BG2:EE via tools/windows-lab/build_area_inventory.py.
- [ ] Preservar o inventário gerado em ~/.infinity-ai/knowledge/install-<fingerprint>/, fora do repositório.
- [ ] Obter/inspecionar WMP real da build em modo read-only no laboratório.
- [ ] Documentar os campos WMP ainda não expostos por parse_wmp.
- [ ] Ampliar parser WMP V1.0 somente com fixtures e bounds checks.
- [ ] Avaliar variantes de WMP e compatibilidade de versão; não aceitar WMP V2.0 sem parser próprio.
- [ ] Não criar writer WMP nem alterar a instalação nesta fase.

## Registry geográfico

- [ ] Definir schema versionado para revisão do atlas, região, localidade, subárea e binding de área.
- [ ] Referenciar IDs de SPEC-010, SPEC-012 e knowledge/periods sem duplicar registros.
- [ ] Definir sistema de coordenadas, projeção, fonte, precisão e revisão cartográfica.
- [ ] Preservar UNKNOWN quando coordenadas ou associações não tiverem evidência.
- [ ] Definir estado visual derivado PLANNED/PARTIAL/ACTIVE/RESTRICTED/UNKNOWN, sem substituir estados da SPEC-010.
- [ ] Separar estado técnico de cobertura da descoberta por personagem/campanha.

## Mapa e navegação

- [ ] Executar POC WMP/UI nativa para mapa-base, imagem, marcadores, ícones e posições.
- [ ] Implementar POC de estados cinza/parcial/ativo.
- [ ] Avaliar camada UI própria se WMP não suportar os estados exigidos.
- [ ] Vincular uma área BG2:EE existente a uma localidade canônica com evidência.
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