# Evidência S2r — Os estados do atlas no mapa-múndi nativo (2026-12-01)

**Gate:** G3 da SPEC-015 (P3, POC-WORLD-03). Laboratório single-player, save descartável.
**Resultado:** **aprovado.** O mapa-múndi do BG2:EE mostra PLANNED, PARTIAL e ACTIVE com bits aplicados pelo EEex em tempo de jogo, e o estado volta igual depois de salvar e recarregar. Direção escolhida pelo mantenedor: atlas híbrido (ADR-0155).

**Executado por:** mantenedor, no jogo (cópia `BG2EE-P1`, save a partir de NAVIO-MIDDLE), e Claude Code.
**Build:** impressão `sha256:c16d44dc341e99b3…` mais o probe de laboratório no `override` (`M_INFAWM.lua` `e8182296e6d4`, `INFAWM.menu` `e026234b54fc`).
**Detalhe dos testes:** `docs/gamedata/atlas-visual-poc-p3.md`, §8 a §10.

## O que passou

| # | Teste | Resultado |
|---|---|---|
| T0 | Leitura, sem jogo | O EEex expõe `CWorldMap`, `CWorldMapArea` e `m_cWorldMap`. Cada save guarda o próprio `WORLDMAP.wmp`, com 33 áreas (o motor acrescenta AR3000) e 1.337 ligações. |
| T1 | Leitura pelo probe | 33 áreas lidas em memória, iguais ao save. Caminho: `m_pData`, `m_ppAreas` por `EEex_ReadPtr`, `CWorldMapArea` de 240 bytes. |
| T1 | Estados de teste | Visível sem "alcançável" e sem "visitada": ícone cinza, "Destino Inalcançável", clique ignorado. Alcançável: colorida, com rota. Visitada: colorida mesmo sem rota. Alcançável sem visitada: contorno azul. |
| T1 | Rota | A Fortaleza de'Arnise só ganhou rota (8 horas) quando os Portões da Cidade ficaram alcançáveis: o motor só traça rota por áreas alcançáveis. |
| T4 | Salvar e recarregar | Slot `000000045-T1-ATLAS`. A tela, a memória e o `WORLDMAP.wmp` do save dão os mesmos estados (AR1100 1, AR1300 5, AR1200 9, AR0020 7). |

## O que não foi coberto

- **T2 (ícones coloridos):** desnecessário, porque o cinza já existe sem esse bit.
- **T3 (tela própria):** adiado para a P5 pela ADR-0155.
- **Composição com a campanha:** a regra de como o estado do atlas se compõe com o da campanha fica para a P4. Os testes mudaram bits à mão num save descartável.
- **Mapa de ToB:** o mapa do Tethyr (`WORLDM25`) não foi aberto nesta rodada.

## Verificação

- O WMP da instalação não foi escrito; os estados de teste ficaram só no save descartável.
- As capturas ficam no laboratório (`~/.infinity-ai/lab-evidence/spec015-p3/`), fora do repositório, como os mapas extraídos dos saves.
- Nenhum dado do jogo no repositório (REQ-CANON-004, CR-2026-030).
