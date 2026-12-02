# Evidência S2s — O mapa-múndi de mesa e o mapa regional no jogo (2026-12-02)

**Gate:** P4.3r da SPEC-015 (ADR-0156, decisões D5 a D7). Laboratório single-player.
**Resultado:** **aprovado pelo mantenedor no jogo**, em quatro rodadas.
- O mapa-múndi de prova abre a partir de um botão no mapa regional.
- A região colorida volta ao mapa regional.
- A região cinza recusa o clique com uma mensagem.
- O mapa do jogo e o botão do mapa da área passam a se chamar "Mapa regional".

**Executado por:** mantenedor, no jogo (cópia `BG2EE-P1`), e Claude Code.
**Build:** impressão `sha256:c16d44dc341e99b3…`. Arquivos no `override`:

| Arquivo | SHA-256 (início) |
|---|---|
| `M_INFAIA.lua` | `83d85bb123ab` |
| `INFAIMUN.MOS` | `b6d580897f0d` |
| `INFAIMTT.MOS` | `88448cce2935` |
| `INFAIMUN.menu` | `e1d9af025e16` |
| `INFAIMUN.lua` | `b8cfe6a0c327` |

**Dado de teste:** Amn aparece colorida por um estado de teste (Athkatla PARTIAL), só para provar os dois cliques. Isso **não é homologação**; a cor real de Amn vem da P4.4.

## O que passou

| # | Teste | No jogo |
|---|---|---|
| 1 | Botão "Mapa-múndi" no mapa regional | Aparece no canto de baixo à esquerda do mapa do jogo, entra quando o mapa abre e sai quando fecha. |
| 2 | Tela do mapa-múndi | Título "Mapa-múndi de Faerûn", fundo de prova em pergaminho, manchas das regiões (verde-oliva para a colorida, cinza para as outras), ícones por tipo de lugar, estradas, cartelas das regiões e rosa dos ventos. Os nomes saem com as fontes do próprio jogo. |
| 3 | Região colorida (Amn) | O clique fecha a tela e volta ao mapa regional. |
| 4 | Região cinza (Cormyr, Tethyr) | O clique é recusado, com a linha "Cormyr: região ainda não desenvolvida."; a dica da cartela diz "Região ainda não desenvolvida". |
| 5 | Título do mapa do jogo | "Mapa regional", sem nada do texto antigo por baixo. |
| 6 | Botão do mapa da área | "Mapa regional"; o clique abre o mapa regional, como o botão original. |

## O que apareceu no caminho, e a correção

1. **O botão centralizado.** Sozinho num menu, o botão foi centralizado pelo jogo e saiu no meio, embaixo.
   - Dois rótulos invisíveis de 1 pixel nos cantos dão ao menu o tamanho do mapa do jogo (1024 × 768), e o botão foi para o canto.
2. **Nomes sobrepostos.** A fonte do jogo é maior do que a estimada.
   - O nome passa a seguir o próprio tamanho e sai mais à direita ao lado de montanhas e florestas.
   - A direção "lado da região" passou a ser conferida contra o centro dos lugares da região, e a cartela ficou livre para ir a um espaço vazio.
   - Alguns lugares de Amn foram afastados, ainda esquemáticos e com as mesmas relações do cânone.
3. **O título que não mudava.** O jogo lê o título do mapa e o texto do botão do mapa da área uma vez, quando carrega a interface. Trocar a string do jogo (`uiStrings.WORLD_MAP_TITLE`), ao abrir o mapa ou antes de a interface carregar, não mudou nada.
   - Os nossos textos passaram a ficar por cima: uma faixa preta cobre o título original, e um botão idêntico, com a mesma ação do jogo, cobre o do mapa da área.
   - Nenhum arquivo do jogo é alterado.

## Verificação

- A suíte passa com Lua (868 testes).
- As listas fechadas de funções do motor e de modelos de ação do módulo foram atualizadas, cada entrada com o seu motivo.
- As capturas ficam no laboratório (`~/.infinity-ai/lab-evidence/spec015-p4/`), fora do repositório.
- Nenhum dado do jogo entrou no repositório; os arquivos gerados também ficam fora dele.

## Pendente

- Trocar, no laboratório, os arquivos com o dado de teste pelos do estado real, em que tudo fica cinza até a P4.4.
- P4.4: homologar as nove áreas de Athkatla.
