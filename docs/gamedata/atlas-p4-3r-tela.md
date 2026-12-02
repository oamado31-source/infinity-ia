# SPEC-015 — P4.3r: a tela do mapa-múndi no jogo

**Estado:** implementada e aprovada no jogo em 2026-12-02 (evidência S2s).
**Baseline:** P4.2r no main (PR #100). ADR-0156; decisões D5 (desenho próprio no estilo do guia), D6 (Amn colorida, vizinhas cinza) e D7 (botão no mapa regional).

## As peças

| Peça | Arquivo | Papel |
|---|---|---|
| Gerador | `src/infinity_ai/geography/world_map_screen.py`, `tools/windows-lab/build_world_map_screen.py` | A partir da vista do mapa-múndi (P4.2r), gera os arquivos da tela, só dados, fora do repositório, mais uma prévia em PNG. |
| Fundo | `INFAIMUN.MOS` | Fundo de prova de 1024 × 768 no estilo do guia: pergaminho, manchas das regiões, ícones por tipo de lugar, estradas, cartelas e rosa dos ventos. É um MOS V1 com a paleta do próprio desenho (16 cores), sem perda de cor. Ainda não há costa nem relevo, porque não temos esses dados. |
| Faixa do título | `INFAIMTT.MOS` | A faixa preta que cobre o título original do mapa regional. |
| Menus | `INFAIMUN.menu` | `INFAI_MUNDI`: a tela, com os nomes, as cartelas clicáveis e a linha de mensagem. `INFAI_MUNDI_BOTAO`: o botão "Mapa-múndi" e o título "Mapa regional" sobre o mapa do jogo. `INFAI_MUNDI_AREA`: o botão "Mapa regional" sobre o do mapa da área. |
| Dados | `INFAIMUN.lua` | Os nomes (do cânone), os estados das regiões e os textos da tela em pt_BR. Não tem código. |
| Módulo | `tools/eeex-probe/M_INFAIA.lua` | Funções `INFAI_MUNDI_*`, descritas abaixo. |

### O que o módulo faz

- **Lê** o `INFAIMUN.lua` ao abrir a tela.
- **Clique na cartela de uma região:**
  - **colorida:** fecha a tela e volta ao mapa regional;
  - **cinza:** mostra "<região>: região ainda não desenvolvida.".
- **Pendura os nossos menus nos menus do jogo,** pelo `onOpen`/`onClose` do `WORLD_MAP` e do `AREA_MAP_TITLE`, chamando as funções originais. É o mesmo padrão do mod B3 já instalado.
- **Botão "Mapa regional" do mapa da área:** faz a mesma ação do botão do jogo, `worldMapScreen:StartWorldMap(0)`.

O módulo nunca altera o mapa regional.

## Execução local

Sem jogo, a partir da vista de uma build:

```bash
python tools/windows-lab/build_world_map_screen.py --view "$DIR/world-map-view.<rev>.json"
```

A instalação no `override` é feita com o jogo fechado, junto com o `M_INFAIA.lua`, seguida do pin do manifesto.

## Limites desta prova

- **Fundo esquemático:** é de prova; o desenho de mesa completo (costa, relevo, estradas pintadas) é trabalho de curadoria e arte à parte.
- **A cor vem do estado de uma build:** depois de cada homologação, os arquivos são gerados de novo e instalados.
- **Região colorida e mapa atual:** o clique numa região colorida volta ao mapa regional que já estava aberto. Abrir o mapa regional de outra região (por exemplo, o Tethyr a partir de Amn) é viagem entre regiões, da P6.
