# Atlas — pacotes externos a investigar

**Estado:** lista de entrada, registrada em 2026-12-06 a pedido do mantenedor. **Verificada em 2026-12-06:** o resultado, com o NWNforBG e o Planescape: Torment, está em `atlas-pacotes-verificacao.md`.
**Regra:** um pacote entra no atlas só pela P5 da SPEC-015. Isso significa um pacote por vez, cada um com CR/ADR, aceite, direitos, build isolada e adaptador. Estar nesta lista não aprova nada.

## Como cada item é investigado

1. **Existe?** Achar a fonte oficial (repositório, fórum do autor, página de release), a versão atual, o autor, a licença e a data da última atualização.
2. **Funciona?** Verificar se roda no BG2:EE 2.6/2.7 e no EET, e onde fica na ordem de instalação. Verificar também conflitos conhecidos com o EET, o IWD1_EET, o IWD2_EET, o NWNforBG, o EEex e os nossos módulos.
3. **Aproveitamos?** Avaliar:
   - quais regiões do mapa-múndi ele cobre;
   - em que ano DR se passa, comparado com o nosso 1369 DR;
   - se as áreas servem como geografia, independentemente da história do mod;
   - se a história choca com o cânone curado;
   - se os recursos podem ser usados só na VM (CR-2026-032; D1 da P5.2).

## Itens

| Pacote | O que se diz dele (não verificado) | O que interessa ao atlas | Pontos a checar |
|---|---|---|---|
| **After The End** | Mod antigo de WeiDU, passado depois do Throne of Bhaal, quando o protagonista recusa a divindade. Adiciona áreas do Norte, Águas Profundas (Waterdeep), Shadowdale e Thay, além de NPCs, monstros, magias e classes novos. | Cobriria regiões que hoje ficam cinza no mapa-múndi: o Norte, a Costa da Espada ao norte, os Vales e Thay. | Se existe e onde está. Se tem versão para o EE e para o EET. Se o ano pós-ToB fica depois de 1369 DR. Se as áreas são próprias ou reaproveitadas de outros jogos (direitos). Se ele se sobrepõe ao IWD1_EET e ao NWNforBG no Norte e em Águas Profundas. |
| **Southern Edge** (BG2 e BG2:EE) | Mod de Lava Del'V0rtel. Adiciona um distrito novo a Athkatla, aberto cedo, depois da oferta de Gaelan. Cada prédio tem ao menos uma quest. Traz lojas, vendedores e quests secundárias, e uma trama principal contra um metamorfo parasita. | Um distrito novo de Athkatla, dentro de Amn, que já é região ativa e homologada. Seriam mais áreas e lugares para a cidade. | Fonte e versão atual. Se é compatível com o EET. Se mexe nas transições e no mapa de Athkatla, o que exigiria homologar Amn de novo. Se a trama choca com o cânone curado da cidade. Se cria variáveis globais que o nosso `no_plot_globals_changed` precisa conhecer. |
| **Call of the Lost Goddess** | Mod de quest em WeiDU, inspirado na aventura de mesa *For Duty and Deity*. Começa no Distrito do Governo de Athkatla e traz áreas, monstros, itens e quests novos. Recomendado a partir do nível 10. | Mais áreas a partir de Athkatla. A aventura de mesa é material oficial e poderia entrar como fonte de cânone. | Fonte e versão. Se é compatível com o EE e com o EET. Para onde levam as áreas novas e se cabem na geografia de 1369 DR. Se o mod segue ou muda a aventura original (cânone). Conflitos com as nossas quests no Distrito do Governo. |
| **Tales of the Deep Gardens** | Adiciona um reino subterrâneo estranho, os Jardins Profundos (Deep Gardens), com áreas, personagens, música, magias e itens novos. | Um lugar novo, provavelmente fora do mapa de superfície. Ver como o atlas trataria uma região subterrânea, como a Umbreterna (Underdark) do próprio SoA. | Se existe, qual a fonte e se tem versão EE e EET. Onde fica a entrada. Se o reino é invenção do mod ou tem base no cânone de Faerûn. Como ficaria no registry, que hoje só tem regiões de superfície. |
| **Epic Endeavours** | Mod de aventura e hack 'n' slash para o Shadows of Amn. Khelben "Blackstaff", arquimago de Águas Profundas, convoca o grupo para investigar o Templo de Darkmoon. Mais de 60 áreas novas, 13 missões, itens e monstros novos. | Áreas novas ligadas a Águas Profundas e ao Templo de Darkmoon. Khelben como figura de cânone. | Se existe, qual a fonte, se tem versão EE e se é compatível com o EET. Onde ficam as áreas no mapa (Águas Profundas, Montanhas do Pico Nublado?). Qualidade e licença. Se a trama choca com o cânone curado de Khelben. |

### Costa da Espada (BG1, BG:EE e trilogias como o EET)

Esta lista veio de um resumo colado pelo mantenedor em 2026-12-06. Os links são os que vieram nele. Nenhum foi aberto nem verificado.

| Pacote | O que se diz dele (não verificado) | O que interessa ao atlas | Pontos a checar |
|---|---|---|---|
| **Balduran's Seatower** | Adiciona um distrito novo à cidade de Baldur's Gate, com quests. Distribuído pela Gibberlings Three ([página](https://www.gibberlings3.net/mods/quests/baldurans-seatower/)). | Um distrito novo para Baldur's Gate, a próxima cidade a homologar na Costa da Espada. | Versão atual. Se é compatível com o EET. Licença da G3. Se mexe no mapa da cidade e nas transições. |
| **Dark Side of the Sword Coast** (DSotSC) | Mod clássico, no estilo de expansão, com áreas e quests novas. Costuma reaproveitar ou adaptar recursos de outros jogos da Infinity Engine. | Mais áreas na Costa da Espada. | Se tem versão EE e EET. De onde vêm os recursos (direitos, CR-2026-032). Peso e estabilidade. |
| **Northern Tales of the Sword Coast** (NTotSC) | O mesmo estilo do DSotSC: áreas e quests novas, com recursos reaproveitados. | Áreas no norte da Costa da Espada. | Igual ao DSotSC. Se as áreas se sobrepõem às da campanha oficial. |
| **The Drizzt Saga** | Adiciona ao BG1 áreas, algumas importadas do Icewind Dale, e conteúdo ligado ao Drizzt. | Geografia do Norte vista do BG1. | Sobreposição com o IWD1_EET (as mesmas áreas importadas duas vezes?). Se o Drizzt e a cronologia batem com o cânone de 1369 DR. Versão EET. |
| **Secret of Bone Hill** | Na maior parte, áreas e quests novas. A arte das áreas varia de qualidade em relação aos mapas originais. | Áreas novas na Costa da Espada. | Versão EE e EET. Qualidade visual: se é aceitável no atlas. |
| **Baldur's Gate World Expanded** | Projeto em vitrine ([tópico na G3](https://www.gibberlings3.net/forums/topic/40612-baldurs-gate-world-expanded-mod-showcase/)): masmorras e cavernas novas dentro dos mapas do BG1, com mapas reaproveitados do Planescape: Torment. | Áreas subterrâneas da Costa da Espada. É o mesmo tema da região subterrânea dos Jardins Profundos. | Se já foi lançado ou ainda é só vitrine. Direitos dos mapas do Planescape: Torment (o mantenedor teria que ter o jogo, como na D1 da P5.2). Versão EET. |
| **BG Travel Mod** | Mini-mod que ajusta a viagem dentro da cidade de Baldur's Gate e na Ilha de Balduran, e libera áreas do BG que hoje não se alcançam ([GitHub](https://github.com/zed-nocear/BG_Travel-MOD-for-BG1-BGEE-BGT-Tutu-EET)). | Mexe exatamente no que nos travou na S2z: áreas do BG1 inalcançáveis e viagem por borda e vizinho. Poderia simplificar a homologação da Costa da Espada. | Se mexe no WORLDMAP do EET (o nosso atalho e a ADR-0157 dependem dele). Compatibilidade com o EET (o nome do repositório cita o EET). Licença. |

### Vale do Vento Gélido (mods feitos para o IWDEE)

Esta lista veio de um segundo resumo colado pelo mantenedor em 2026-12-06. Os links são os do resumo, e nenhum foi aberto nem verificado.

**Ponto central:** estes mods foram feitos para o **Icewind Dale: Enhanced Edition**, que é outro jogo. A nossa build usa o **IWD1_EET**, que converte o conteúdo do IWD para dentro do EET, com outros nomes de recurso, scripts e mapa. Um mod do IWDEE não instala no IWD1_EET sem ser portado. A primeira pergunta, para cada um, é se existe versão ou port para o IWD1_EET.

| Pacote | O que se diz dele (não verificado) | O que interessa ao atlas | Pontos a checar |
|---|---|---|---|
| **Below & Below Inn** (Weasel Mods) | Um lugar novo no IWDEE, com quests e personagens. | Um lugar novo no Vale do Vento Gélido. | Se existe port para o IWD1_EET. Onde fica no mapa. Licença dos Weasel Mods. |
| **Rediscovery** (Weasel Mods) | Três áreas novas em torno de Kuldahar, feitas para se misturar à região e ao mapa existentes. | Mais geografia em volta de Kuldahar, uma localidade candidata do Norte (D6 da P5.2). | Port para o IWD1_EET. Como as áreas entram no mapa regional. Se cabem no estado de Kuldahar em 1369 DR (D5). |
| **Xikâsz's Grove of Chaos** | Área nova perto de Kuldahar, a partir de cerca de 10.000 de XP, com um possível companheiro. | Mais uma área perto de Kuldahar. | Port para o IWD1_EET. O companheiro não pode entrar em conflito com os nossos NPCs nem com a regra de conhecimento do grupo. |
| **Icewind Dale EE Reborn** (G3) | Reformulação que declaradamente rompe o cânone ("lore-breaking"): áreas, quests, NPCs, recompensas por caça e equipamento novos. Pensada para um grupo novo de nível 1 no Heart of Fury ([tópico na G3](https://www.gibberlings3.net/forums/topic/41010-icewind-dale-ee-reborn-lore-breaking-mod-with-new-content/)). | Áreas novas no Norte. | Ele mesmo se declara fora do cânone, o que pesa contra pelo nosso REQ-CANON. Port para o IWD1_EET. É uma reformulação inteira, provavelmente sem como separar só as áreas. |

**Onde procurar (do resumo):**
- o [fórum de mods do IWDEE nos Weasel Mods](https://www.weaselmods.net/forumdisplay.php?fid=37), onde publica o Lava Del'V0rtel, o mesmo autor do Southern Edge;
- o [Nexus Mods do IWDEE](https://www.nexusmods.com/games/icewinddaleenhancededition/mods);
- o [arquivo de Alaundo sobre mods do IWDEE](https://alaundosarchive.wordpress.com/2024/01/01/icewind-dale-ee-mods/);
- o [guia de arquivos de mod do IWDEE 2.6.6.0 no fórum da Beamdog](https://forums.beamdog.com/discussion/87836/iwdee-2-6-6-0-modfiles-with-extra-areas-quests-and-npcs), sobre empacotamento e `dialog.tlk`. É voltado ao Android, mas é útil para entender as dependências;
- o [tópico no r/baldursgate](https://www.reddit.com/r/baldursgate/comments/1u0jh6p/any_interesting_mods_for_icewind_dale_ee_i_should/), que não abre para leitura automática.

### Onde procurar mais

- Os hubs citados no resumo colado: a [Gibberlings Three](https://www.gibberlings3.net/), o [Nexus Mods do BG](https://www.nexusmods.com/baldursgate), o [Awesome BGMods](https://ahungry.github.io/awesome-bgmods/) e a [categoria de mods da wiki](https://baldursgate.fandom.com/wiki/Category:Mods).
- Os tópicos de onde o resumo tirou a lista: o do [fórum da Beamdog](https://forums.beamdog.com/discussion/41752/what-mods-add-new-original-areas-to-baldur-039-s-gate) e o do [r/baldursgate](https://www.reddit.com/r/baldursgate/comments/rsoc7k/any_mods_that_add_a_new_campaign_or_map_for_bgee/). O Reddit não abre para leitura automática.

## Relação com o que já está no plano

- O **NWNforBG** já está no mapa de decisões (DEC-013) e na ordem de instalação dos mods do Icewind Dale. Ele também cobre Águas Profundas e entra na comparação.
- **Southern Edge** e **Call of the Lost Goddess** mexem em Athkatla. Qualquer um deles muda as áreas de Amn, que hoje está homologada no EET (S2z), e por isso pede uma nova rodada de homologação de Amn.
- Vários mods do BG1 **reaproveitam recursos de outros jogos**: Icewind Dale, Planescape: Torment e outros da Infinity Engine. Vale a regra da D1 da P5.2: só na VM, e só se o mantenedor tiver o jogo de origem.
- O **BG Travel Mod** é o primeiro a investigar, se a Costa da Espada voltar a travar na viagem, porque toca diretamente no WORLDMAP do EET.
- Os mods do **IWDEE** só servem se houver port para o IWD1_EET. Antes de investigar cada um, vale perguntar ao The Gate Project, ou procurar nas discussões dele, se existe algum port.
- A P5.2 (Icewind Dale I e II) vem antes. Qualquer item desta lista fica para depois dela, e sempre antes da reinstalação única das quests, se for aprovado.
