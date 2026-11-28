# Tarefas — SPEC-016 Escolha da Localidade Inicial

**Status:** todas pendentes; dependente da SPEC-015.

## Contrato e integração

- [ ] Aprovar CR-2026-038, ADR-0153 e SPEC-016.
- [ ] Confirmar os campos de histórico já existentes e evitar conflito com identidade de NPC.
- [ ] Consumir localidades e entradas START_READY do registry da SPEC-015.
- [ ] Definir política de campanha/GM para localidades permitidas.

## Experiência de seleção

- [ ] Criar lista/mapa de localidades disponíveis.
- [ ] Exibir recomendações justificadas pelo histórico, sem seleção automática.
- [ ] Diferenciar birthplace, upbringing, residence, travel_history e starting_location.
- [ ] Exibir restrições e pedir confirmação explícita do jogador.
- [ ] Bloquear localidades PLANNED, RESTRICTED e UNKNOWN.

## Persistência e posicionamento

- [ ] Definir registro versionado por campaign, branch, epoch, PC, atlas revision e build fingerprint.
- [ ] Testar elegibilidade START_READY para localidades ACTIVE e PARTIAL.
- [ ] Fazer POC single-player de início em área não padrão.
- [ ] Confirmar ponto de entrada, navegabilidade e transição.
- [ ] Testar save/load, falha, UNCERTAIN e reconciliação sem retry cego.

## Multiplayer e homologação

- [ ] Documentar início comum versus início individual como decisão explícita.
- [ ] Executar POC host + clientes somente após os gates da SPEC-002/ADR-0113.
- [ ] Obter homologação do mantenedor no jogo.
- [ ] Abrir PR de implementação separado, com CI e evidência real.