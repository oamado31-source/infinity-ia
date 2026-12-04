# SPEC-015 — P5.1: a Costa da Espada pelo EET

**Estado:** APROVADA (2026-12-04); P5.1a e P5.1b concluídas (S2y: o EET instalado no BG2EE-P1, jogo novo em Candlekeep). P5.1c concluída (seção 6). P5.1d concluída (S2z): Beregost, Amn e o Tethyr homologados na build com o EET; viagem da Costa a Amn pelo mapa do jogo. Decisões do mantenedor:
- a próxima região é a Costa da Espada, pelo EET;
- o EET vai sobre o laboratório atual (BG2EE-P1), com cópia de segurança antes;
- o mantenedor instala na VM o BG:EE e o SoD, pela GOG.

**Baseline:** a P6 está concluída (S2x). Main `7bf1678`. CR-2026-045.
**Gate:** G5, a aprovação do pacote (plano da SPEC-015, P5: um pacote externo por vez, cada um com CR/ADR, aceite, direitos, build isolada e adaptador).

## 1. Objetivo

Trazer a Costa da Espada para o atlas, com as áreas do BG:EE e do Siege of Dragonspear dentro do motor do BG2:EE, pelo EET (*Enhanced Edition Trilogy*).

**Primeiro passo:** a primeira localidade homologada, por exemplo Beregost ou Nashkel. Com isso, a Costa da Espada fica colorida no mapa-múndi, e o grupo pode viajar entre a Costa e Amn.

**Fora:**
- as quests e campanhas do BG1 e do SoD (REQ-WORLD-021: integrar a área não inicia nem altera quests originais);
- outros pacotes (IWD1_EET e os demais);
- multiplayer.

## 2. O que a pesquisa mostrou (readme oficial do EET, v15)

| Ponto | O que o readme diz | Fonte |
|---|---|---|
| Licença | Código sob GPL versão 3, autor K4thos (Gibberlings Three). Os recursos do jogo vêm das cópias do mantenedor e ficam só na VM. | [readme do EET](https://gibberlings3.github.io/Documentation/readmes/readme-EET.html) |
| Requisitos | BG2:EE "limpo" na v2.7.3.0 (o laboratório já está nela). BG:EE + SoD também na v2.7.3.0. Nas versões da Steam e da GOG, o DLC Merger (Argent77) entra antes, na pasta do BG:EE + SoD. | idem |
| Instalação | Extrair na pasta do BG2:EE (a do `chitin.key`), rodar `setup-EET.exe` e, depois dos outros mods, `setup-EET_end.exe`. Pede 4,8 GB livres durante e cerca de 2,65 GB depois. Fora de "Program Files". | idem |
| Mapa regional | "Whole game is also using a new Worldmap": BG1, SoD e BG2 ficam num mapa só. "All areas accessible from the same worldmap." | idem; [referência das áreas do mapa no EET](https://www.gibberlings3.net/forums/topic/27749-eet-worldmap-areas-reference/) |
| Nomes das áreas | As áreas do BG1 trocam o prefixo AR por BG (AR1000 vira BG1000). | [IESDP, lista de áreas do BG1](https://iesdp.bgforge.net/appendices/area_lists/bg1aref) |
| Campanha | O jogo começa no BG1 por padrão. "Select Campaign" pula para o SoA. As áreas do BG1 voltam a ficar acessíveis no SoA depois do calabouço de Irenicus. | readme do EET |
| Saves | Os saves do BG:EE, do SoD e do BG2:EE não servem: é preciso começar um jogo novo. | idem |
| EEex | O readme não fala do EEex. | — |

## 3. Riscos e o que se faz com cada um

| Risco | Mitigação |
|---|---|
| O EET exige BG2:EE limpo, e o P1 tem o EEex, o nosso módulo e as áreas das quests. | **Cópia de segurança do P1** antes de tudo (REQ-WORLD-023). Depois o EEex sai pelo instalador dele (WeiDU) e os nossos arquivos saem do override. Por fim, EET, EET_end, e de volta o EEex e o nosso módulo. Se o EET falhar, volta-se à cópia. |
| O EEex depois do EET | É coisa a provar no laboratório. O EEex entra depois do EET_end, na fase dos componentes de interface. |
| A impressão da build muda | Tudo o que está homologado fica preso à build anterior (S2t, S2u, S2w, S2x). A coleta, os vínculos e as homologações de Amn e do Tethyr precisam ser refeitos na build nova. |
| Um mapa regional só | Costa da Espada, Amn e Tethyr passam a usar o mesmo mapa do EET. A viagem entre elas é a do próprio jogo, e as rotas pela Torre do Vigia (ADR-0157) deixam de ser necessárias nessa build. As rotas e a vista precisam ser revistas: decisão D1 abaixo. |
| As quests e os saves de teste do P1 | Os saves antigos deixam de valer, e é preciso um jogo novo. As quests do Infinity AI precisam ser reinstaladas e provadas de novo. |
| Disco da VM (16,2 GB livres) | Cópia de segurança do P1 (cerca de 3,7 GB, sem os dumps), BG:EE + SoD (cerca de 3,5 GB) e o temporário do EET (4,8 GB). Os dumps do crash da P6.2 (2 GB) só saem com permissão do mantenedor. |
| Downloads | O DLC Merger e o EET só são baixados com permissão, informando nome, origem e tamanho. |

## 4. Incrementos

1. **P5.1a, preparação.**
   - O mantenedor instala o BG:EE e o SoD (GOG) na VM, na v2.7.3.0.
   - Cópia de segurança do P1.
   - Download do DLC Merger e do EET, com permissão.
2. **P5.1b, instalação.**
   - O P1 fica limpo: o EEex sai e os nossos arquivos saem do override.
   - DLC Merger no BG:EE, depois o EET.
   - O EEex e o nosso módulo voltam.
   - Prova de que o jogo abre, de que um jogo novo começa (BG1 ou SoA) e de que o EEex e o módulo carregam.
   - Evidência S2y.
3. **P5.1c, coleta.**
   - Inventário da build nova e leitura do mapa regional do EET.
   - Curadoria da primeira localidade da Costa da Espada, com cânone e fontes (Volo's Guide to the Sword Coast, BG1).
   - Novo registry e vínculos.
4. **P5.1d, homologação.**
   - A primeira localidade homologada no jogo.
   - Amn e o Tethyr homologados de novo na build nova.
   - A Costa da Espada colorida no mapa-múndi.
   - A viagem entre a Costa e Amn, pelo mapa do próprio jogo.

## 5. Decisões que ficam para depois da instalação

- **D1, mapa compartilhado (DECIDIDO em 2026-12-04):** na build com o EET, um mapa regional só cobre a Costa da Espada, a região de Dragonspear (SoD), Amn e o Tethyr.
  - **No mapa-múndi:** cada região continua com a cor própria, conforme as homologações. O clique em qualquer região colorida abre o mesmo mapa do EET.
  - **A viagem entre essas regiões:** é a do próprio jogo.
  - **As rotas pela Torre do Vigia (ADR-0157):** ficam só para builds com mapas separados.
  - **Dragonspear e Boareskyr:** são situados pelo cânone, entre Baldur's Gate e Águas Profundas, e não no Norte.
- **D2, a primeira localidade (DECIDIDO em 2026-12-04):** Beregost (BG3300).
- **D3, a campanha de teste:** começar pelo BG1, ou pular para o SoA e voltar à Costa depois do calabouço de Irenicus.

## 6. P5.1c, a coleta da build com o EET (2026-12-04)

**Build:** impressão `sha256:8edd48e503a6…`. Os relatórios ficam fora do repositório, em `~/.infinity-ai/knowledge/install-8edd48e503a6c756/`.

| Passo | Resultado |
|---|---|
| Inventário e mapas regionais | O `WORLDMAP` do EET junta as áreas do BG1 (prefixo BG), do SoD (BD), de Amn e parte do Tethyr. O cabeçalho continua com 1470x700, mas a imagem é maior. Algumas áreas ficam fora do retângulo declarado, e a BD0120 está em -20,-20. |
| Registry | Aceita posições fora do retângulo declarado, com a marca `in_declared_bounds`. Também aceita posições negativas gravadas sem sinal, com a marca `off_map` e sem coordenadas. Os schemas e os testes acompanham. 15 subáreas. |
| Cânone | Beregost: a área BG3300 no cânone (`regions/beregost.json`), conferida pelo mantenedor. O manifesto `sword-coast.v1.json` põe a Costa da Espada sob Faerûn e Beregost sob a Costa. O mapa-múndi aponta a Costa para o `WORLDMAP`. |
| Auditorias | Recursos: 1016 lidos (421 dos BIFs, 595 do override). Dependências e páginas: 522 de 522 páginas ok. |
| Vínculos | 15 de 15 vinculadas, 14 no mapa regional (a AR0406 é interior). |
| Estado do atlas | Nenhuma localidade ACTIVE: as homologações anteriores são da build antiga e não valem nesta. As 5 regiões estão cinza. |
| Mapa compartilhado (D1) | A vista e a tela levam as áreas homologadas de cada região. O módulo descobre a região atual pela área do líder do grupo. Um clique numa região que usa o mesmo mapa regional só volta ao mapa, e a viagem fica com o próprio jogo. |
| Laboratório | Instalados `M_INFAIA.lua` `88492461539c` e a tela do mapa-múndi (`INFAIMUN.lua` `802e38e2cd86`), com o jogo fechado. O pin foi atualizado. |

**Próximo (P5.1d):**
- homologar Beregost no jogo;
- homologar de novo Amn (Athkatla e mais quatro localidades) e o Tethyr (AR5200) nesta build;
- conferir a Costa colorida e a viagem entre a Costa e Amn pelo mapa do EET.

## 7. P5.1d, a homologação (concluída em 2026-12-04, S2z)

- **Beregost: homologada em 2026-12-04 (S2z).**
  - O trajeto foi num jogo novo do BG1: Candlekeep, Caminho do Leão, High Hedge e Beregost, pela viagem do próprio jogo.
  - A Costa da Espada ficou colorida no mapa-múndi.
  - No mapa do BG1, a borda por onde o grupo sai libera só o vizinho naquela direção.
- **D3 (DECIDIDO pelo mantenedor):** atalho de laboratório em vez do calabouço de Irenicus. O probe acendeu Amn e a Torre do Vigia no mapa, e a viagem foi a do próprio jogo.
- **A viagem da Costa a Amn:**
  - a ligação é uma só: Nashkel ↔ Portões da Cidade, 32 h;
  - pelo mapa do jogo, de borda em borda pelo sul.
- **Amn:** as 13 áreas foram homologadas de novo. Os scripts do SoA mudaram o enredo num jogo do BG1, e isso fica registrado.
- **O Tethyr:** AR5200 homologada de novo, pela Torre, com os passos da ADR-0157.
- **A volta do Tethyr para Amn pelo mapa-múndi:**
  - funciona;
  - foi corrigido o caso dos nomes em minúsculas no mapa do EET.
