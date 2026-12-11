# Evidência S3n: o retoque da imagem do mapa (2026-12-10)

**Gate:** as faixas pintadas que repetem o nome de uma localidade com ícone saem do fundo do mapa-múndi sem deixar marca. O resto da imagem fica igual. A legenda do motor em pt-BR é a única que nomeia esses lugares.

**Executado por:**
- **Claude Code:** levantou as faixas, escolheu os doadores, montou e instalou o fundo, sempre com o jogo fechado.
- **O mantenedor:** aprovou a lista e conferiu no jogo.

## 1. O levantamento

| Item | Valor |
|---|---|
| A imagem | o `WORLDMAP.MOS` do override, MOS V1, 8000×6800, ladrilhos de 64 px |
| sha256 | `06909096b685…` |
| Faixas pintadas na região dos ícones (x ≤ 3700, y ≤ 6200) | 82 |
| A menos de 200 px de uma localidade | 48 |
| Repetem o nome de uma localidade | 6 |

**As seis faixas:** Kuldahar, The Coldwood, The Moonwood, Sunset Mountains, The Cloudpeaks e Trademeet. A tabela está em `docs/gamedata/atlas-correcoes-mapa.md`, na seção "O retoque da imagem".

**O piloto virou a lista inteira.** A Costa da Espada do BG1 quase não tem faixas: na caixa do piloto planejado, só havia a de Elturel.

## 2. As decisões do mantenedor

- **As seis faixas saem, com os remendos da folha de antes e depois.**
- **A faixa "Elturel" fica.** O ícone da PF0029 ("Cidade dos Sacerdotes", do PoF) está sobre o símbolo pintado de Elturel, mas não há fonte que diga que a cidade do mod é Elturel.

## 3. A conferência no jogo

**Save:** a cópia `000000057-S3D-ESTADO-MAPA0021F2`, com o mapa-múndi aberto.

**Primeira instalação** (fundo `6e1efb9cf753…`, 29 ladrilhos mudados):
- as seis faixas sumiram;
- Kuldahar, The Coldwood, The Moonwood, Sunset Mountains e The Cloudpeaks ficaram bons;
- em Trademeet, o chão em volta ficou "um pouco borrado": um remendo mais claro, com uma linha vertical.

**O que causava o borrado:**
- a trama do papel passava intacta pelo preenchimento e pela paleta;
- o remendo saía uns 15 pontos de luminância mais claro que o chão em volta, porque o clone conserva a luz e a sombra do doador;
- o chão perto de Trademeet tem sombras de estrada e de relevo, e nenhum doador inteiro servia.

**A correção:**
- o modo "trama" (`detail` 4): do doador vem só a trama fina, e o tom vem todo da borda;
- o doador de Trademeet passou a (160, −68);
- os outros cinco remendos não mudaram.

**Segunda instalação** (fundo `1aef4a950afb…`, conferido no override pelo hash). O mantenedor conferiu Trademeet no jogo e aprovou.

## 4. Versões

| Arquivo | sha256 (12) |
|---|---|
| O fundo original (no override e em `C:\InfinityLab\staging\worldmap-original`) | `06909096b685` |
| O fundo retocado instalado | `1aef4a950afb` |
| `retoque-mapa.v1.json` | `d62af76d6e3b` |

- **O que não mudou:** o save, o WMP e o estado. O save guarda só o WMP, e o fundo é lido do override.
- **Para desfazer:** `retouch_world_map.py --revert`, com o jogo fechado.

## 5. Para depois

**Os nomes dos reinos e das regiões** (pedido do mantenedor, 2026-12-10): nomes grandes e em destaque, com as fronteiras demarcadas. Isso vai para uma fatia própria. Antes, o mantenedor decide:
- o estilo: letras direto no mapa ou faixas maiores;
- a lista de reinos e regiões;
- o traço das fronteiras;
- a fonte, que precisa ter uma licença livre.
