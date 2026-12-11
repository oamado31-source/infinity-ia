# Evidência S3r: os nomes dos reinos, bloco 4 (2026-12-11)

**Gate:** o leste ganha os nomes grandes dos reinos e das regiões e as fronteiras de 1369. As faixas pequenas saem sem deixar marca.

**Executado por:**
- **Claude Code:** levantou as faixas, as fontes e os lugares livres, traçou as fronteiras, montou e instalou o fundo, sempre com o jogo fechado.
- **O mantenedor:** aprovou o bloco e conferiu no jogo duas vezes.

## 1. O que entra

| Tipo | Nomes |
|---|---|
| Reinos (vermelho) | Thay, Rashemen, Aglarond, Unther, Mulhorand |
| Regiões (azul, sem fronteira) | Thesk, Ashanath, Altumbel, Chessenta, Threskel |
| Fronteiras (tracejado) | Thay a oeste e ao norte; Aglarond com Altumbel; Aglarond ao sul; Unther com Chessenta; Unther ao sul; Unther com Mulhorand |
| Faixas pequenas apagadas | as dez acima; a de Ashanath dizia "ASHANAT" |

**As fontes:**
- *Spellbound*: a Primeira Escarpa, o rio Sur, a Escarpa de Surague, Aglarond (Tannath, pântanos de Umber, Yuirwood), Rashemen, o tharch do Priador e Escalant;
- *Old Empires*: as fronteiras de Unther, de Chessenta e de Mulhorand.

As estimativas estão na lista curada:
- o Priador fica sem linha, porque o mapa não pinta a escarpa ao sul de Amruthar;
- Rashemen fica sem linha, porque o lago e as montanhas já a limitam no mapa;
- ficam como estão os nomes pintados "The Green Lands", "The Eastern Shaar" e "The Priador".

## 2. A conferência automática

- **A regra:** a mesma do bloco 3. Nenhum nome a menos de 40 px de um ícone nem a menos de 12 px de uma faixa. Nenhum trecho de fronteira a menos de 34 px de um ícone nem a menos de 8 px de uma faixa ou de um nome.
- **Os ajustes:**
  - "The Green Lands" e "The Great Dale" entraram como obstáculos à mão.
  - As linhas de Unther passam pelo lago ao sul de Threskel e por fora das Green Lands.
  - Aglarond, Rashemen, Unther, Chessenta e Ashanath foram deslocados até passar.
- **As faixas apagadas:** cada doador foi escolhido pela diferença de tom com o anel em volta, que ficou entre −8 e +10. Cada faixa foi conferida em zoom, antes e depois. Em Thesk, a primeira tentativa levou o azul do rio para dentro do remendo; a máscara passou a descer só 5 px.

## 3. A conferência no jogo

**Primeira instalação** (fundo `3e3c4daf0ff3…`, conferido no override pelo hash):
- os nomes e as fronteiras foram aprovados;
- o mantenedor viu um borrão, mais claro e liso, atrás de "Thesk".

**A causa e a correção:**
- **A causa:** a faixa ficava sobre um capim claro. O capim passa no teste de "bege de faixa", e 80 dos 330 pixels da borda, quase toda a linha de cima, ficavam soltos. O remendo não seguia o tom do chão e saía como um retângulo.
- **A correção:**
  - o modo novo `edges: "fixed"`, em que todo pixel da borda é chão;
  - `grow` por item (`[10, 5, 10, 6]`), para cobrir a faixa inteira sem chegar ao rio;
  - o doador (220, 148), com `detail` 4.
- **Os testes:** `test_a_fixed_edge_holds_pale_ground_whatever_the_donor` e `test_an_erase_item_can_grow_less_than_the_recipe`. Os dois falham sem a mudança.

**Segunda instalação** (fundo `1593a2278741…`, conferido no override pelo hash). O mantenedor conferiu no jogo: "Tudo aprovado".

## 4. Versões

| Arquivo | sha256 (12) |
|---|---|
| O fundo com o retoque e os blocos 1 a 4, instalado | `1593a2278741` |
| `reinos-mapa.v1.json` | `e39dd722cb24` |

- **Os blocos 1 a 3 não mudam:** os modos novos só valem nos itens marcados. Montados sozinhos, eles ainda dão o fundo aprovado da S3q (`5398e5629e9d`).
- **A suíte:** 970 testes passam (77 pulados), mais `check_historical_adrs` e `check_public_files`.
- **Para desfazer:** `retouch_world_map.py --revert`, com o jogo fechado.
