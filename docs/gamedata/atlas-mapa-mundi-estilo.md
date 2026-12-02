# SPEC-015 — Guia de estilo do mapa-múndi (D5)

**Data:** 2026-12-02.
**Decisão:** desenho próprio (ADR-0156 §5, D5), no estilo de um mapa de Amn feito por fã e publicado no r/dndmaps ("A detailed map of Amn from the Forgotten Realms"), que o mantenedor indicou.

**Regras:**
- **O mapa de referência é só referência de estilo.** Nada dele é copiado, traçado ou recortado.
- **Fora do repositório:** a imagem de referência é arte de terceiros e fica só no laboratório (`~/.infinity-ai/lab-evidence/spec015-p4/referencia-estilo/`).
- **Posições:** a posição dos lugares vem da curadoria do registry, com fonte e precisão (SPEC-015 §5.3), não deste mapa.

As cores abaixo são aproximadas, lidas da imagem; servem de ponto de partida, não de medida.

## Aparência geral

- **Mapa de mesa, visto de cima, com o norte para cima.** Não há grade nem coordenadas. A arte vai até a borda, sem moldura.
- **Desenho à mão a tinta sépia sobre pergaminho,** com pouca cor: terra em bege, água em cinza-azulado, e só um toque de verde-oliva nas colinas.
- **Leitura em camadas:** regiões grandes com letras grandes e espaçadas; cidades em versalete escuro; estradas e rios com letras pequenas que acompanham a linha.

## Paleta (aproximada)

| Uso | Cor |
|---|---|
| Pergaminho (terra) | `#E6D5AE`, com textura leve e manchas suaves |
| Tinta (contornos, ícones, letras de cidades) | `#2E2118` |
| Sombra do relevo | `#8A6A48` |
| Colinas | `#9FA27A`, verde-oliva desbotado |
| Água (mar, rios, lagos) | `#B7BDC4`, cinza-azulado sem brilho |
| Halo das letras | `#F3EBD8` |

## Elementos

| Elemento | Como aparece |
|---|---|
| Montanhas | Picos desenhados a tinta, em cadeias densas. Cada pico tem o lado da luz claro e o lado da sombra hachurado em sépia, com a luz vindo de oeste. Serras grandes viram massas de picos sobrepostos. |
| Colinas | Montículos baixos e arredondados, com contorno fino e preenchimento verde-oliva, em grupos. |
| Florestas | Massas densas de árvores pequenas e redondas, ícones repetidos em sépia, com a borda irregular. Árvores soltas em pequenos grupos marcam bosques. |
| Rios e lagos | Faixas cinza-azuladas que serpenteiam, mais largas na foz, sem contorno escuro. Lagos na mesma cor. |
| Costa e mar | Mar cinza-azulado chapado, com a costa marcada só pela mudança de cor e um leve escurecimento junto à terra. |
| Estradas | Estrada principal em linha contínua escura e fina. Trilha em linha tracejada. Rota marítima em linha pontilhada clara. |
| Assentamentos | Pequenas figuras desenhadas: castelo ou muralha com torres para cidades grandes, casario com torre para cidades médias, uma ou duas casas para vilas. O tamanho do ícone indica a importância. |
| Letreiros | Serifa clássica em versalete, com halo claro. Regiões e serras em letras grandes, espaçadas e curvas, seguindo o acidente. Cidades em versalete escuro, menor e reto. Rios e estradas em letras pequenas acompanhando a linha. Mares em letras grandes, giradas ao longo da costa. |
| Ornamentos | Rosa dos ventos de oito pontas em sépia, com "N". Cartela em forma de faixa de pergaminho com o nome da região ou reino. Pequenos navios e uma criatura marinha no mar, com moderação. |

## Como isso entra no mapa-múndi

- **Estados do ADR-0156:**
  - **Região colorida:** desenhada como acima.
  - **Região cinza:** o mesmo desenho dessaturado e escurecido, com os letreiros em cinza. Ela continua legível, mas claramente indisponível.
  - **Marcador de região explorável:** a cartela do nome da região, que abre o mapa da região.
- **Escala do mundo:** o mapa-múndi cobre Faerûn inteira. Numa escala tão grande, os elementos são mais simples que no mapa de Amn: menos ícones por serra e floresta, só as estradas principais e só as cidades e marcos curados.
- **Ícones e texturas:**
  - **Origem:** ícones de montanha, árvore, colina e assentamento e a textura de pergaminho precisam ser nossos, desenhados para o projeto, ou ter licença que permita o uso no projeto, como CC0. A origem e a licença de cada conjunto ficam registradas antes do uso.
  - **Ferramenta:** o Azgaar Fantasy Map Generator (MIT; os mapas criados são livres) aceita ícones de relevo e estilos próprios e é candidato para montar o desenho.
- **Tipografia:** uma fonte serifada com licença livre (por exemplo, da família IM Fell ou Cinzel, ambas na SIL Open Font License), a confirmar quando o desenho começar.
