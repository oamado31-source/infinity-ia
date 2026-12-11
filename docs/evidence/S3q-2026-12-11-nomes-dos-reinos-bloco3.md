# Evidência S3q: os nomes dos reinos, bloco 3 (2026-12-11)

**Gate:** o Mar das Estrelas Cadentes ganha os nomes grandes dos reinos e das regiões e as fronteiras de 1369. As faixas pequenas saem sem deixar marca.

**Executado por:**
- **Claude Code:** levantou as faixas, as fontes e os lugares livres, traçou as fronteiras, montou e instalou o fundo, sempre com o jogo fechado.
- **O mantenedor:** aprovou o bloco e conferiu no jogo duas vezes.

## 1. O que entra

| Tipo | Nomes |
|---|---|
| Reinos (vermelho, com tracejado) | Cormyr, Sembia, Impiltur, Damara |
| Regiões (azul, sem fronteira) | The Moonsea, The Vast, Vaasa, Thar, Narfell, Cormanthor |
| Faixas pequenas apagadas | as oito acima, menos The Moonsea e The Vast, que não tinham faixa |

**As fontes:**
- *Forgotten Realms Campaign Setting* (revisado): Impiltur, Damara (Gareth Dragonsbane desde 1359), Sembia e The Cold Lands;
- *Player's Guide to the Forgotten Realms*: Cormyr e "News of Impiltur".

As estimativas estão na lista curada. Darmshall fica fora de Damara por falta de fonte.

## 2. A conferência automática

- **A regra:** nenhum nome passa a menos de 40 px de um ícone (do jogo ou pintado), nem a menos de 12 px de uma faixa. Nenhum trecho de fronteira passa a menos de 34 px de um ícone, nem a menos de 8 px de uma faixa ou de um nome.
- **As faixas que faltavam:** "Thentia", "The Dalelands" e "The Great Dale" não estavam no levantamento. Entraram como obstáculos à mão, e "The Moonsea" foi afastado de Thentia e de Hillsfar.

## 3. A conferência no jogo

**O save:** a cópia `000000057-S3D-ESTADO-MAPA0021F2`, com o mapa-múndi aberto.

**Primeira instalação** (fundo `9fae4f061fb8…`):
- os nomes e as fronteiras foram aprovados;
- o mantenedor viu um retângulo mais escuro atrás de "Vaasa" e de "Damara", onde estavam as faixas.

**A causa e a correção:**
- **A causa:** em chão claro, a cor do chão passa por bege de faixa. A borda da área apagada ficava livre, e o preenchimento se ancorava só nos pixels escuros.
- **A medida:** a diferença entre a área preenchida e o chão em volta, sem as letras.

| Faixa | Antes | Depois |
|---|---|---|
| Vaasa | −26 | −5 |
| Damara | −21 | por volta de −7 (caixa e doador novos) |

- **A correção:** o modo novo `edges: "donor"` em Vaasa, Damara, Narfell e Sembia, e doadores novos para Damara, Narfell e Cormanthor (floresta inteira, `detail` 0).

**Segunda instalação** (fundo `5398e5629e9d…`, conferido no override pelo hash). O mantenedor conferiu no jogo: "Tudo Ok, aprovado".

## 4. Versões

| Arquivo | sha256 (12) |
|---|---|
| O fundo com o retoque e os blocos 1 a 3, instalado | `5398e5629e9d` |
| `reinos-mapa.v1.json` | `14d8bf332cbb` |

- **Os blocos 1 e 2 não mudam:** o modo novo só vale nos itens marcados. Montados sozinhos, eles ainda dão o fundo aprovado da S3p (`94e3c371d436`).
- **Para desfazer:** `retouch_world_map.py --revert`, com o jogo fechado.
