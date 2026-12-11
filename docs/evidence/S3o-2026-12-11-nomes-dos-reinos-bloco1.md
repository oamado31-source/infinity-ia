# Evidência S3o: os nomes dos reinos, bloco 1 (2026-12-11)

**Gate:** os reinos do oeste do jogo ganham um nome grande no mapa-múndi, e as fronteiras ficam marcadas, sem cobrir ícones, legendas ou o mar. A faixa pequena de cada reino sai sem deixar marca.

**Executado por:**
- **Claude Code:** levantou as faixas e as fontes, traçou o rascunho, montou e instalou o fundo, sempre com o jogo fechado.
- **O mantenedor:** decidiu o estilo e os blocos, aprovou o bloco 1 e conferiu no jogo.

## 1. O levantamento

| Item | Valor |
|---|---|
| Faixas pintadas no mapa inteiro | 264 |
| Faixas de reino, em maiúsculas | 27 reinos |
| Reinos sem nome nenhum | Calimshan (só uma faixa pequena sobre o deserto, que o detector não vê), Sembia, Thay e outros |
| Nomes de região já pintados, que ficam | "The Sword Coast", "The Dalelands", "The Shaar", "Anauroch" e outros |

**As fontes das fronteiras:** o *Lands of Intrigue* (TSR, 1997, Livros Um, Dois e Três, "Country & Climate") e o *Empire of the Sands* ("General Description"), na pasta de livros do mantenedor. As citações e as estimativas estão na lista curada.

## 2. As decisões do mantenedor (2026-12-10)

- **O estilo:** letras direto no mapa. A amostra comparou Cinzel, IM Fell English e IM Fell English SC sobre Amn, e o mantenedor escolheu a IM Fell English SC.
- **A cor:** vermelho-escuro, como o "Anauroch".
- **O idioma:** inglês.
- **As fronteiras:** um tracejado discreto.
- **As faixas:** a faixa pequena do reino sai; os nomes de região pintados ficam.
- **Os blocos:** cinco, começando pelo oeste do jogo.
- **As fontes tipográficas:** baixadas com permissão do repositório do Google Fonts (OFL): Cinzel, IM Fell English e IM Fell English SC, cerca de 510 KB.

## 3. A conferência no jogo

**Save:** a cópia `000000057-S3D-ESTADO-MAPA0021F2`, com o mapa-múndi aberto.

**Primeira instalação** (fundo `d4c866b9db99…`, 232 ladrilhos repintados):
- os nomes "ficaram ótimos";
- a fronteira norte de Amn entrava no mar, porque o primeiro ponto da linha estava na água.

**A correção:** o tracejado deixou de ser desenhado sobre a água (mar, lagos e a faixa clara da costa). Os rios não contam como água, e a linha os cruza. A regra vale para todos os blocos.

**Segunda instalação** (fundo `ba2f70eb73d1…`, conferido no override pelo hash). O mantenedor conferiu no jogo: "Tudo ok".

## 4. Versões

| Arquivo | sha256 (12) |
|---|---|
| O fundo original | `06909096b685` |
| O fundo com o retoque (S3n) | `1aef4a950afb` |
| O fundo com o retoque e o bloco 1 dos reinos, instalado | `ba2f70eb73d1` |
| `reinos-mapa.v1.json` | `7e0cd43b07ee` |
| A fonte IM Fell English SC (`IMFeENsc28P.ttf`) | `102324fb5434` |

- **O que não mudou:** o save, o WMP e o estado.
- **Para desfazer:** `retouch_world_map.py --revert`, com o jogo fechado, devolve o fundo original.

## 5. Para depois

**Os blocos 2 a 5:**
- o Norte e as Terras Centrais Ocidentais;
- o Mar das Estrelas Cadentes: Cormyr, Sembia, os Vales, o Mar da Lua, Impiltur e o Grande Vale;
- o leste: Thay, Rashemen, Aglarond, Thesk, Mulhorand, Unther e Chessenta;
- o sul: Chondath, Sespech, Turmish, o Shaar, Halruaa, Luiren e Chult.
