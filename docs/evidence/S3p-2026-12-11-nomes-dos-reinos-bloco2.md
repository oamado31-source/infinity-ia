# Evidência S3p: os nomes dos reinos, bloco 2 (2026-12-11)

**Gate:** o Norte e as Terras Centrais Ocidentais ganham nomes grandes no mapa-múndi, sem cobrir ícones nem legendas.

**Executado por:**
- **Claude Code:** levantou as fontes, procurou os lugares livres, montou e instalou o fundo, com o jogo fechado.
- **O mantenedor:** decidiu o tratamento das regiões, aprovou o bloco e conferiu no jogo.

## 1. O que as fontes dizem sobre 1369

- **O Norte:** cidades-estado, sem reino. A Liga das Marcas Prateadas é de 1371 (*Silver Marches*, "The Lay of the Land").
- **As Moonshae:** um reino. Os reis dos Ffolk devem lealdade ao Grande Rei em Caer Callidyrr (*Player's Guide to the Forgotten Realms*), e a rainha Alicia foi coroada em 1365 (*The North: Guide to the Savage Frontier*).
- **"Western Heartlands":** o nome da região, como o *The North* o usa.

## 2. A decisão do mantenedor (2026-12-11)

- **"Moonshae":** em vermelho, como reino, sem tracejado, porque a fronteira é o mar.
- **"The North" e "The Western Heartlands":** em azul-escuro, como região, sem fronteira.
- **Ficam como estão:** a faixa pequena "Moonshae Isles" e os nomes de região já pintados.

## 3. Os nomes

| Nome | Tipo | Centro | Tamanho |
|---|---|---|---|
| Moonshae | reino | (300, 2460) | 80 |
| The North | região | (1750, 1170) | 120 |
| The Western / Heartlands | região | (2600, 2655) e (2600, 2730) | 64 |

**A conferência automática:** nenhum nome passa a menos de 60 px do centro de um ícone, nem por cima de uma faixa de nome conhecida. Na folha de conferência, "The North" encostava nas faixas de "Evermoor" e de "The Crags", que o levantamento não tinha, e foi afastado delas à mão.

## 4. A conferência no jogo

- **O save:** a cópia `000000057-S3D-ESTADO-MAPA0021F2`, com o mapa-múndi aberto.
- **O fundo instalado:** `94e3c371d436…`, com o retoque e os blocos 1 e 2, conferido no override pelo hash.
- **O resultado:** o mantenedor conferiu no jogo: "Tudo aprovado".

## 5. Versões

| Arquivo | sha256 (12) |
|---|---|
| O fundo com o retoque e os blocos 1 e 2, instalado | `94e3c371d436` |
| `reinos-mapa.v1.json` | `f8b1fe10f764` |

- **O que não mudou:** o save, o WMP e o estado.
- **Para desfazer:** `retouch_world_map.py --revert`, com o jogo fechado.
