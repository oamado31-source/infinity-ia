# Evidência S3s: os nomes dos reinos, bloco 5 (2026-12-11)

**Gate:** o sul ganha os nomes grandes dos reinos e das regiões de 1369, e as faixas pequenas saem sem deixar marca. É o último bloco dos reinos no fundo do BP-BGT.

**Executado por:**
- **Claude Code:** levantou as faixas, as fontes e os lugares livres, montou e instalou o fundo, sempre com o jogo fechado.
- **O mantenedor:** aprovou o bloco e conferiu no jogo.

## 1. O que entra

| Tipo | Nomes |
|---|---|
| Reinos (vermelho) | Turmish, Chondath, Sespech, Halruaa, Luiren, Thindol, Samarach |
| Regiões (azul) | The Akanul, Ilighôn, Tharsult, The Border Kingdoms |
| Fronteiras | nenhuma |
| Faixas pequenas apagadas | as dez com nome de reino ou região; "Akanal" vira "The Akanul" |

**As fontes:**
- *Forgotten Realms Campaign Setting* (revisado): o Vilhon, Chondath, Sespech, Halruaa, Luiren, o Lago do Vapor e o Shaar;
- *Vilhon Reach*: Sespech e Ilighôn;
- *Old Empires*: o Akanul;
- *Grand History of the Realms*: Samarach se separa de Thindol em 606 DR;
- *Forgotten Realms d20, Cenário de Campanha*: Tashalar, Samarach e Thindol na península de Chult.

**As estimativas** estão na lista curada:
- o mapa termina em y = 6800, então Halruaa, Thindol e Samarach ficam colados à borda de baixo, e Luiren perto da borda direita;
- não há fronteiras: as cidades-estado do Vilhon mudam de mãos, e os reinos da borda já ficam cercados pelas montanhas e costas do mapa;
- Tharsult fica como região, porque os livros que temos não dizem quem a governa em 1369.

## 2. A conferência automática

- **A regra:** a mesma dos blocos 3 e 4.
- **Obstáculos à mão:** os nomes pintados do Shaar e do Lago do Vapor, a imagem de Hlondeth e o "Jungles of Chult".
- **Os ajustes:**
  - A busca de lugar não respeita a borda de baixo, então Halruaa, Thindol e Samarach foram postos à mão dentro do mapa.
  - Tharsult, Ilighôn e Luiren foram afastados dos ícones vizinhos.
- **As faixas apagadas,** conferidas em zoom, antes e depois:
  - **Akanal:** o recorte achado pela cor deixava a ponta esquerda do pergaminho, então vale a caixa do levantamento.
  - **Sespech:** a faixa ficava sobre a ponta norte de um lago, e nenhum remendo refaz a margem. O nome "Sespech" foi pintado em cima.
  - **As outras oito** saíram limpas.

## 3. A conferência no jogo

**Instalação:** fundo `7b87c0e10d4c…`, conferido no override pelo hash. O mantenedor conferiu no jogo: "Tudo aprovado".

## 4. Versões

| Arquivo | sha256 (12) |
|---|---|
| O fundo com o retoque e os blocos 1 a 5, instalado | `7b87c0e10d4c` |
| `reinos-mapa.v1.json` | `7b2760cad87b` |

- **Os blocos 1 a 4 não mudam:** montados sozinhos, ainda dão o fundo aprovado da S3r (`1593a2278741`).
- **O código não muda neste bloco.**
- **A suíte:** 970 testes passam (77 pulados), mais `check_historical_adrs` e `check_public_files`.
- **Para desfazer:** `retouch_world_map.py --revert`, com o jogo fechado.
