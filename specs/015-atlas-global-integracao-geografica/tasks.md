# Tarefas — SPEC-015 Atlas Global de Faerûn

**Status:** todas pendentes; nenhuma implementação autorizada por este arquivo.

## Governança e descoberta

- [ ] Aprovar CR-2026-038, ADR-0152 e SPEC-015.
- [ ] Conferir o baseline BG2:EE/EEex e as instalações locais legitimamente adquiridas.
- [ ] Revalidar releases, commits, dependências, licenças e disponibilidade dos projetos candidatos.
- [ ] Atualizar o inventário da SPEC-010 com evidências por fonte, sem contar arquivos brutos como localidades novas.

## Registro geográfico

- [ ] Definir schema versionado para revisão do atlas, região, localidade, subárea e binding de área.
- [ ] Referenciar IDs de SPEC-010, SPEC-012 e knowledge/periods sem duplicar registros.
- [ ] Definir sistema de coordenadas, projeção, fonte, precisão e revisão cartográfica.
- [ ] Definir estados PLANNED, PARTIAL, ACTIVE, RESTRICTED e UNKNOWN.
- [ ] Separar estado técnico de cobertura da descoberta por personagem/campanha.

## Mapa e navegação

- [ ] Inspecionar WMP e a infraestrutura de worldmap da build escolhida.
- [ ] Implementar POC de mapa global e estados cinza/parcial/ativo.
- [ ] Validar seleção de localidade e vínculo com entradas homologadas.
- [ ] Definir e validar rotas com evidência; manter tempo/distância desconhecidos quando não sustentados.
- [ ] Testar transições entre áreas, save/load e retorno.

## Importação map-only

- [ ] Definir manifesto de pacote e mapeamento resref de origem/destino.
- [ ] Implementar detecção de colisões e validação de referências.
- [ ] Classificar dependências visuais/ambientais versus scripts e conteúdo narrativo.
- [ ] Garantir exclusão de quests, diálogos, flags, saves e progressão dos jogos-fonte.
- [ ] Selecionar uma fonte-piloto; avaliar Balduran's Ship (AR1501–AR1504) como caso opcional.
- [ ] Integrar e homologar a primeira área-piloto em instalação isolada.
- [ ] Adicionar BG1/SoD/EET, IWD1, IWD2, NWNForBG e demais fontes individualmente, somente após gates próprios.

## Validação e publicação

- [ ] Testar carregamento, navegação, paredes, portas, entradas, transições e dependências.
- [ ] Testar save/load e rollback para cada perfil de build.
- [ ] Auditar direitos e garantir que assets protegidos não entrem no repositório.
- [ ] Gerar relatório de cobertura por jogo, expansão, região, localidade e subárea.
- [ ] Obter homologação manual do mantenedor no jogo.
- [ ] Abrir PR separado para cada incremento funcional, com CI e evidência real.