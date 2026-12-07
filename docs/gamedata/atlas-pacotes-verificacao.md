# Atlas — verificação dos pacotes para uma build única

**Estado:** pesquisa feita em 2026-12-06, a pedido do mantenedor. As decisões da seção 5 foram tomadas no mesmo dia. **Build única instalada em 2026-12-07:** o jogo abre com todos os pacotes da seção 2, o módulo e a telemetria (evidência S3b, `docs/evidence/S3b-2026-12-07-build-unica.md`). Próximo: a coleta e o teste único no jogo.
**Pedido do mantenedor:**
- não homologar build por build;
- verificar quais pacotes da lista existem, funcionam e são compatíveis com a nossa build;
- incluir na verificação o NWNforBG (o Neverwinter Nights convertido para a Infinity Engine) e o Planescape: Torment;
- instalar tudo o que der numa build só e fazer um teste único.

**Base:** a lista de entrada é `atlas-pacotes-a-investigar.md`. A referência de compatibilidade é a [lista oficial de compatibilidade do EET](https://cdn.jsdelivr.net/gh/K4thos/EET-Compatibility-List@master/EET-Compatibility-List.html), lida inteira em 2026-12-06, mais as páginas de cada pacote citadas abaixo.

## 1. Conclusão

- **Entram na build única dez pacotes novos,** além dos que já estão instalados (EET, IWD1_EET, IWD2_EET e IWD_EET_End), desde que as decisões da seção 5 sejam aprovadas:
  - Balduran's Seatower, DSotSC, NTotSC, The Drizzt Saga e BG Travel, na Costa da Espada;
  - Southern Edge, Call of the Lost Goddess e Tales of the Deep Gardens, em Amn;
  - o NWNforBG, no Norte;
  - as áreas do Planescape (só os mapas).
- **A build tem de ser refeita do zero.** Não dá para acrescentar os pacotes à build atual (`acacbc6f`):
  - o **NWNforBG** precisa entrar **antes do `EET_end`**, e o seu terceiro componente depois dos mods que criam campanhas, como o IWD_EET_End;
  - o **Drizzt Saga** entra no **BG:EE antes do EET**;
  - a build atual já tem o `EET_end`, e por isso nenhum dos dois cabe nela.
- **Ficam de fora oito pacotes:**
  - Epic Endeavours, After The End, Secret of Bone Hill e Baldur's Gate World Expanded;
  - os quatro mods do IWDEE (Below & Below Inn, Rediscovery, Xikâsz's Grove of Chaos e IWDEE Reborn).
  - Os motivos estão na seção 3.
- **Planescape: Torment:** não existe mod que leve o grupo do BG a Sigil. Existe um pacote com **todas as áreas do PST**, reescaladas para as EE, sem criaturas, itens nem scripts. Com ele, a viagem aos Planos seria **trabalho nosso**: um portal, uma rota e uma região fora de Toril no atlas. Ver a seção 4.
- **A P5.2d fica suspensa.** O atalho até Easthaven continua pronto, fora do override, e passa para o teste único da build nova.

## 2. Os que entram

| Pacote | Fonte | Versão | Na lista do EET | Ordem | O que dá ao atlas | Atenção |
|---|---|---|---|---|---|---|
| **EET, IWD1_EET, IWD2_EET, IWD_EET_End** | já instalados (S2y, S3a) | as da S3a | sim, depois do EET | como na D4 da P5.2 | Costa da Espada, Amn, Tethyr, o Norte | — |
| **The Drizzt Saga** | SHS | v3 ou mais | **sim, no BG:EE antes do EET** | no BG:EE, antes de importar | Áreas e conteúdo ligados ao Drizzt, no BG1 | Na instalação, escolher a opção padrão do mapa. Usa áreas do Icewind Dale: checar se dobra com o IWD1_EET. |
| **Balduran's Seatower** | [G3](https://www.gibberlings3.net/mods/quests/baldurans-seatower/), repositório Gibberlings3/BS_Baldurans_Seatower | vEAOB.7 | sim, vEAOB ou mais | depois do EET | Um distrito novo em Baldur's Gate, pelo canto sudoeste das Docas | Só a versão da BS Company é autorizada; existe uma cópia de outro grupo com arte sem permissão. |
| **Dark Side of the Sword Coast** | [Spellhold Studios no GitHub](https://github.com/Spellhold-Studios/DSotSC/releases) | edição BGT/EET (não a do BG:EE) | sim, vBETA ou mais | depois do EET, antes do NTotSC | Áreas e quests novas na Costa da Espada | Reaproveita recursos de outros jogos (direitos: seção 5). Fóruns pedem cuidado com os componentes de magia no EET. |
| **Northern Tales of the Sword Coast** | SHS, [11jo/NTotSC](https://github.com/11jo/NTotSC) | v2.1 ou mais | sim | depois do DSotSC | Áreas no norte da Costa da Espada | No EET não precisa de mod de mapa, mas as áreas só aparecem num jogo novo. |
| **BG Travel Mod** | [zed-nocear](https://github.com/zed-nocear/BG_Travel-MOD-for-BG1-BGEE-BGT-Tutu-EET) | 2.1, com correção para o EET (por K4thos) | provavelmente o item "New travel system between Baldur's Gate City areas", v2.1 | depois do EET | Libera duas áreas da cidade de Baldur's Gate que hoje não se alcançam | Na versão completa, a viagem dentro da cidade e na Ilha de Balduran deixa de passar pelo mapa e vira de borda em borda. Há uma versão mínima. Licença não declarada. Decisão na seção 5. |
| **Southern Edge** (Athkatlan Grounds) | fórum da Beamdog, Weasel Mods | v1.0 ou mais | sim | depois do EET | Um distrito novo em Athkatla | Muda Amn: as áreas de Amn precisam de nova homologação, já prevista no teste único. |
| **Call of the Lost Goddess** | [AciferBG no GitHub](https://github.com/AciferBG/Call-of-the-Lost-Goddess) | v1.0 ou mais; os relatos variam entre 1.2 e 2.5 | sim | depois do EET | Quests e áreas a partir do Distrito do Governo, inspiradas na aventura *For Duty and Deity* | Tem pt_BR. Conferir conflito com as nossas quests no Distrito do Governo. |
| **Tales of the Deep Gardens** | [Weasel Mods](https://downloads.weaselmods.net/?p=68) | v12 ou mais | sim | depois do EET | Um reino subterrâneo novo | O registry ainda não tem lugar para regiões subterrâneas. |
| **NWNforBG** | [abalabokhin/NWNForBG](https://github.com/abalabokhin/NWNForBG/releases) | 1.00, de 31/12/2025 | sim, v0.96 ou mais | **depois dos mods de campanha (IWD_EET_End) e antes do `EET_end`**; o autor recomenda o `generalized_biffing` depois dele | A campanha original do Neverwinter Nights: Neverwinter e arredores, no Norte | Detalhes logo abaixo. |

**NWNforBG, em detalhe:**
- **Como se chega:** depois de 1.350.000 de XP, um mensageiro de Neverwinter aparece em qualquer distrito de Athkatla. O componente 3 também põe o NWN na lista de campanhas do EET, começando com 1,5 milhão de XP.
- **O mapa:** o componente 2 oferece um mapa próprio para o conteúdo do NWN. Ele troca o mapa durante o NWN e volta ao de Amn na saída. É a mesma ideia da passagem da ADR-0157.
- **Direitos:** o próprio README diz que alguns mapas e outros recursos visuais vieram de *Pillars of Eternity* e de *The Witcher 3*. A licença não é declarada.
- **Problemas conhecidos:** relatos de travamento na área NW1040, na aparição da rainha aranha, na época da 0.94. Também nomes trocados no BP-BGT-Worldmap.
- **Cronologia:** a campanha original do NWN se passa em 1372 DR. Pela D5 da P5.2, ela entra como geografia, e os fatos do jogo não viram fatos de 1369 DR.

## 3. Os que ficam de fora

| Pacote | Motivo |
|---|---|
| **Epic Endeavours** | Conversão parcial do BG2 clássico, com instalador próprio. Não há versão para as EE e não está na lista do EET. |
| **After The End** | Existiu como projeto. A [lista de mods do WeiDU](https://weidu.org/weidumods.html), parada em 2004 e marcada como desatualizada, descreve o mod como passado depois do Throne of Bhaal, quando o protagonista recusa a divindade, com áreas no Norte, em Águas Profundas, Shadowdale e Thay. O único link é um fórum antigo da Spellhold que não existe mais. Não achamos download, versão para as EE nem menção na lista do EET. Ou nunca saiu, ou se perdeu. A página `weidu.org/asc.html` citada junto é a do Ascension, outro mod, que muda o fim do ToB. Volta à verificação se aparecer um arquivo. (Conferido de novo em 2026-12-06.) |
| **Secret of Bone Hill** | Não está na lista do EET. A última versão é a 2.75c, de 2013, para BGT e Tutu. Há relatos de problemas com o mapa do EET (a ilha de Bone Hill). |
| **Baldur's Gate World Expanded** | O tópico da G3 recusou a leitura automática (HTTP 403), e não achamos lançamento em outro lugar. Parece estar só em vitrine. |
| **Below & Below Inn, Rediscovery, Xikâsz's Grove of Chaos, IWDEE Reborn** | Foram feitos para o IWDEE, outro jogo, e não achamos port para o IWD1_EET. O Reborn ainda se declara fora do cânone. |

~~Também fica de fora o BP-BGT-Worldmap.~~ **Revisto pela D-P5 (2026-12-07):** o BP-BGT-Worldmap entra, por causa do Paladins of Faerûn. A v13.1.1 (2024-04-15) tem um mapa "huge" estendido para o norte do continente, com suporte declarado ao IWD1_EET, ao IWD2_EET, ao Paladins of Faerûn, ao Drizzt Saga e ao Region of Terror, e com ícones para os distritos de Neverwinter do NWNforBG. Pode resolver a viagem entre o Norte e as outras regiões, que no mapa do EET não existe. Isso será conferido na coleta.

## 4. Planescape: Torment

**O que existe:** o pacote [PlanescapeAreas](https://github.com/aquadrizzt/PlanescapeAreas), de Aquadrizzt, publicado em 2025 ([tópico na Beamdog](https://forums.beamdog.com/discussion/89156/resource-rescaled-areas-from-planescape-torment)).
- **O conteúdo:** todas as áreas do PST, reescaladas para 75% para combinar com o tamanho dos personagens do BG. Instala pelo WeiDU.
- **O que fica e o que sai:** ficam as portas, as entradas, as regiões de gatilho e a ligação entre as áreas. Saem as criaturas, os itens e os scripts.
- **Os jogos:** o autor diz que serve para as EE: BGEE, SoD, BG2EE, EET e IWDEE.
- **Os termos de uso:** o pacote não traz arquivo de licença. O autor libera o uso para outros modders, com crédito ao repositório e com outro prefixo nos arquivos de área. A página não fala de permissão da Beamdog para os recursos do PST.

**O que não existe:** nenhum mod leva o grupo do BG a Sigil. Um tópico da Beamdog de dezembro de 2025 perguntou exatamente isso e ficou sem resposta.

**Integração ao Infinity AI:**
- **Dá, como geografia.** Sigil e os Planos entrariam como áreas jogáveis, vazias de gente do PST.
- **Seria nosso:**
  - a viagem: um portal, uma rota e um mapa, como a ADR-0157;
  - quem vive lá: NPCs e criaturas próprios, nunca cópias dos CREs do jogo;
  - o modelo do atlas: hoje ele só tem Faerûn, e Sigil fica fora de Toril. Precisaria de uma ADR para um nível acima de `region:faerun`, os Planos.
- **O cânone:** os livros de *Planescape* da 2ª edição são da mesma época de regras do nosso 1369 DR. Precisam entrar nas fontes, com curadoria.
- **Os direitos:** pela D1 da P5.2, o mantenedor precisaria ter o PST:EE para usar os recursos na VM.
- **As limitações:** os personagens, diálogos e itens do PST não vêm, porque o PST usa formatos e interface próprios. O pacote já tira tudo isso. Alguns mapas têm limitações: a iluminação de algumas áreas finais e as portas do Labirinto Modron.

## 5. Decisões do mantenedor

**Decididas em 2026-12-06:**
- **D-P1, build do zero:** sim. As cópias `BG2EE-P1-eet` e `BG2EE-P1-pre-eet` podem ser apagadas depois que a build nova abrir no jogo, e não antes.
- **D-P2, direitos:** o NWNforBG, o DSotSC e o NTotSC entram, com os recursos de outros jogos só na VM (D1 e CR-2026-032). A evidência registra a origem desses recursos.
- **D-P3, BG Travel:** só a versão mínima, que libera as duas áreas da cidade. A viagem pelo mapa do EET continua como está.
- **D-P4, Planescape:** o mantenedor tem o PST:EE. As áreas entram na build única só como recurso. A viagem e o lugar no atlas ficam para uma ADR depois do teste.
- **D-P5, Paladins of Faerûn e mapa (2026-12-07):** o Paladins of Faerûn Quest Pack entra já, com o **BP-BGT-Worldmap** no lugar do mapa do EET. Isso desfaz a exclusão do BP-BGT na seção 3. Como os vínculos, o atalho de laboratório e a viagem da ADR-0157 dependem do mapa, eles serão revistos na coleta da build nova. Se a ADR-0157 não valer para o mapa novo, uma ADR nova a substitui.
- **D-P6, Quest Pack:** fica fora desta build, porque muda a Coroa de Cobre (`AR0406`) das nossas quests.
- **Downloads:** cada um será pedido com nome, fonte e tamanho.

**Como as perguntas foram feitas:**

1. **Refazer a build do zero,** com tudo na ordem da seção 6, num P1 novo a partir do P0. Isso pede espaço: o vol2 tem cerca de 12,7 GB livres, e as cópias `BG2EE-P1-eet` e `BG2EE-P1-pre-eet` só podem sair com permissão.
2. **Direitos dos recursos de outros jogos:**
   - o NWNforBG traz mapas de *Pillars of Eternity* e *The Witcher 3*;
   - o DSotSC e o NTotSC reaproveitam recursos de outros jogos da Infinity Engine;
   - pela D1 e pela CR-2026-032, esses recursos só ficam na VM;
   - o mantenedor decide se aceita os pacotes nessa condição.
3. **BG Travel:** a versão completa (a viagem na cidade de borda em borda) ou a mínima (só as duas áreas liberadas).
4. **Planescape:**
   - o mantenedor tem o PST:EE?
   - se tiver, as áreas entram na build única só como recurso;
   - a viagem e o lugar no atlas ficam para uma ADR depois do teste.
5. **Downloads:** cada pacote será pedido com nome, fonte e tamanho antes de baixar.

## 6. Ordem de instalação proposta (rascunho, a confirmar nos READMEs na hora)

1. **No BG:EE:** The Drizzt Saga, opção padrão do mapa.
2. **No BG2:EE:**
   1. EET (importa o BG:EE);
   2. IWD1_EET, IWD2_EET e IWD_EET_End;
   3. Balduran's Seatower, DSotSC (edição BGT/EET), NTotSC e BG Travel;
   4. Southern Edge, Call of the Lost Goddess e Tales of the Deep Gardens;
   5. Throne of the Mad God, The Journey to the Whin Hill e Eilistraee's Song;
   6. Paladins of Faerûn Quest Pack;
   7. NWNforBG, com os ícones do BP-BGT no componente 2 em vez do mapa próprio, e o componente 3 depois do IWD_EET_End;
   8. PlanescapeAreas;
   9. **BP-BGT-Worldmap**, mapa "huge", depois de todos os mods de área (o README do NWNforBG pede que ele venha depois);
   10. `EET_end`;
   11. EEex, LightingPack, `EET_gui` e, por último, o nosso módulo.
3. **Coleta e teste único:**
   - a coleta como na P5.2c;
   - depois, numa sessão só no jogo, a homologação de Easthaven, de Neverwinter, da Costa da Espada, de Amn e do Tethyr, com o atalho de laboratório onde não houver caminho pelo mapa.

## 7. Downloads a pedir (levantados em 2026-12-06)

As versões atuais são mais novas que os mínimos da lista do EET. Nada foi baixado.

| Pacote | Fonte | Arquivo | Tamanho |
|---|---|---|---|
| Balduran's Seatower | GitHub, Gibberlings3/BS_Baldurans_Seatower, release `v1_Beta260923` (2026-09-23) | `bs-baldurans-seatower-v1.0_beta260923.zip` | 186,3 MB |
| DSotSC (edição BGT/EET) | GitHub, Spellhold-Studios/DSotSC, release `v4.2` (2024-12-15) | `dark-side-of-the-sword-coast-v4.2.zip` | 32,8 MB |
| NTotSC | GitHub, Spellhold-Studios/NTotSC, release `v5.0.0` (2022-06-21) | `northern-tales-of-the-sword-coast-5.0.0.zip` | 137,5 MB |
| The Drizzt Saga v3 | GitHub, Black-Wyrm-Lair/Drizzt-Saga (sem release; arquivo do repositório) | zip do ramo principal | cerca de 110 MB (tamanho do repositório) |
| BG Travel Mod (versão mínima na instalação) | GitHub, zed-nocear/BG_Travel…, release `v2.1` (2016) | `BG_Travel.for.BG1.BGEE.BGT.Tutu.EET.v2.1.exe`, um autoextrator | 1,0 MB |
| Southern Edge 6.0 | Weasel Mods, página `downloads.weaselmods.net/download/southern-edge/` (2026-01-30) | arquivo do site | 37,8 MB |
| Tales of the Deep Gardens 12.97 | Weasel Mods, página `downloads.weaselmods.net/download/tales-of-the-deep-gardens/` (2026-09-12) | arquivo do site | 28,5 MB |
| Call of the Lost Goddess | GitHub, AciferBG/Call-of-the-Lost-Goddess, release `v3.4` (2026-12-03) | `Call_of_the_lost_goddess_V_3.4.zip` | 334,2 MB |
| NWNforBG 1.00 | GitHub, abalabokhin/NWNForBG, tag `1.00` (2025-12-31; a release não tem anexos, vai o arquivo da tag) | zip da tag | menos de 1 GB, segundo o README |
| PlanescapeAreas | GitHub, aquadrizzt/PlanescapeAreas, tag `v0.11` (2025-02-26; arquivo da tag) | zip da tag | cerca de 115 MB (tamanho do repositório) |

| Throne of the Mad God | GitHub, AciferBG/Throne-of-the-Mad-God, release `v2.6` (2026-10-17) | `Throne_of_the_Mad_God_v2.6.zip` | 212,0 MB |
| The Journey to the Whin Hill | Weasel Mods, `downloads.weaselmods.net/?p=600` | arquivo do site | a conferir na página |
| Eilistraee's Song | fonte atual a confirmar (tópico da Beamdog / Weasel Mods) | — | a conferir |
| Paladins of Faerûn Quest Pack | GitHub, 11jo/Paladins-of-Faerun-Quest-Pack, release `V3.3` (2022-11-24) | `PoFqp.v3.3.7z` | 348,6 MB |
| BP-BGT-Worldmap | GitHub, SpellholdStudios/BP-BGT-Worldmap, release `v13.1.1` (2024-04-15) | `worldmap-v13.1.1.zip` | 292,6 MB |

**Total:** cerca de 2,9 GB.

**Para o Paladins:** o arquivo é `.7z`, e a VM não tem como extrair 7z, porque o `tar.exe` do Windows não abre esse formato. Será preciso o 7-Zip oficial (7-zip.org), que também é um download a pedir.

**Observações:**
- **Weasel Mods:** as páginas não mostram o link direto do arquivo, só um botão. Pode ser preciso baixar pelo navegador da VM.
- **BG Travel:** é um `.exe` autoextrator, como o do EET. Ele roda só na VM, e o instalador WeiDU dele precisa de parâmetros. A lição do EET vale aqui: vigiar o processo desde o início.
- **Espaço:**
  - a build nova, montada a partir do P0, pede cerca de 6,4 GB, mais o temporário do EET e os mods;
  - o vol2 tem cerca de 12,7 GB livres, e o C:, cerca de 5,6 GB;
  - antes de instalar, é preciso ver onde a build atual (`acacbc6f`) e as cópias antigas ocupam espaço;
  - e pedir permissão para o que tiver de sair antes da build nova, por exemplo os zips da P5.2 em `vol2\downloads`.

## 8. Links enviados pelo mantenedor (verificados em 2026-12-06)

| Link | O que é | Veredito |
|---|---|---|
| [Throne of the Mad God (resenha)](https://smolderingmodsbar.com/throne-of-the-mad-god-bg2ee/) | Mod de quest de Acifer, o autor do Call of the Lost Goddess. São 16 áreas novas sob as Montanhas dos Trolls, no norte de Amn: a estátua do Anão que Chora e a cidade anã abandonada de Korolnor. Começa na taverna Den of the Seven Vales. Fonte oficial: [AciferBG/Throne-of-the-Mad-God](https://github.com/AciferBG/Throne-of-the-Mad-God), release `v2.6` (2026-10-17). Na lista do EET (v1 ou mais) e compatível com BG2EE e EET. Usa parte da trilha do Icewind Dale, que o mantenedor tem. | **Entra.** Download `Throne_of_the_Mad_God_v2.6.zip`, 212,0 MB. Precisa de jogo novo. |
| [Call of the Lost Goddess (resenha)](https://smolderingmodsbar.com/call-of-the-lost-goddess-bg2ee/) | O mesmo pacote da seção 2. A resenha acrescenta: 46 áreas novas; a abadia Goldspires em Athkatla; a Escadaria Infinita, com portas para outros planos que não se abrem; e Samora, uma cidade do Abismo do tamanho de Trademeet. | **Já entra.** Ele também é a primeira fonte de **áreas planares**, junto com o Planescape: vale para a ADR dos Planos (seção 4). |
| [Quest Pack (readme v2)](https://mods.pocketplane.net/d0questpack_v2readme.htm) | Pacote de quests da Pocket Plane. O readme é antigo (v2.3); a lista do EET pede a v3.3 ou mais, e o repositório oficial [Pocket-Plane-Group/QuestPack](https://github.com/Pocket-Plane-Group/QuestPack) tem a tag `v35`, sem release. Quase tudo **muda áreas que já existem**: a Coroa de Cobre, as Docas, as Favelas, a Ponte, o Cemitério, Trademeet, Umar, Windspear e De'Arnise. A única área nova fica na Umbreterna. Não tem pt_BR. | **Recomendado deixar de fora desta build.** Dá pouco ao atlas e mexe na Coroa de Cobre (`AR0406`), onde vivem as nossas quests (CR-2026-037, ADR-0152). Decisão do mantenedor. |
| [Big World Project, manual v20.1](https://mods.shsforums.net/readmes/big-world/BiG-World-Project-v20.1-English.pdf) | O mantenedor baixou o PDF: 428 páginas, de Leonardo Watson, de 28/11/2023. É o guia de instalação de uma megamod de mais de 500 mods, **só para o BG1 e o BG2 clássicos (BGT)**. O próprio manual diz que não serve para as Enhanced Editions e que, no EET, a ordem é outra. Para cada mod traz a descrição, a versão e a ordem de instalação. | **Útil como catálogo, não como guia de instalação.** Serve para descobrir mods de áreas e conferir depois se têm versão EE ou EET. Pode ir para a pasta de livros como referência de comunidade (`S3_COMMUNITY`), e não como fonte de cânone. Foi nele que apareceu o Paladins of Faerûn (linha abaixo). |
| ↳ **Paladins of Faerûn Quest Pack** ([11jo/Paladins-of-Faerun-Quest-Pack](https://github.com/11jo/Paladins-of-Faerun-Quest-Pack)) | Versão WeiDU de uma conversão total tcheca. Traz quests em **Neverwinter, Águas Profundas (Waterdeep), Targos, Siluvaned (cidade élfica) e Har Al-Dur**, e o histórico cita as Ilhas Moonshae e a Floresta de Tethyr. O README diz que serve para BG2EE e EET, mas a adaptação às EE foi marcada como em andamento (2022–2023). Última release `V3.3` (2022-11-24): `PoFqp.v3.3.7z`, 348,6 MB. Não achamos o mod na lista do EET. **Exige o BP-BGT-Worldmap v13 ou mais** para chegar às áreas novas. | **É provavelmente o "mod de Waterdeep" que o mantenedor procurava,** e o que mais dá ao atlas: o Norte e Águas Profundas. Mas exigiria trocar o mapa do EET pelo BP-BGT-Worldmap, de que dependem os vínculos, o atalho de laboratório e a ADR-0157. **Decisão do mantenedor:** deixar para uma segunda rodada, com uma ADR sobre o mapa, ou incluir já com o BP-BGT-Worldmap. |
| [Weasel Mods, mods lançados](https://www.weaselmods.net/forumdisplay.php?fid=4) | Índice dos mods lançados da Weasel Mods, quase todos companheiros e romances. Os que trazem áreas novas estão nas linhas abaixo. | Ver as duas linhas seguintes. |
| ↳ **The Journey to the Whin Hill** ([página](https://downloads.weaselmods.net/?p=600)) | Quest curta, no estilo do IWD, de Lava Del'Vortel. Uma área nova, a colina de Whin, com serpes. Começa perto do templo de Waukeen, no Distrito do Governo. Para BG2EE e EET, v1.2 de 2023. | **Entra.** O tamanho ainda não foi conferido, e o download é pelo site da Weasel. |
| ↳ **Eilistraee's Song** ([tópico na Beamdog](https://forums.beamdog.com/discussion/39119/mod-eilistraees-song)) | 6 áreas novas, abertas depois da fuga da Umbreterna, mais quests e itens. O registro de mudanças inclui compatibilidade com o EET (posição do ícone no mapa). | **Entra,** com o mesmo cuidado de região subterrânea do Tales of the Deep Gardens. Fonte atual e tamanho ainda não conferidos. |

**O site smolderingmodsbar.com** é um blog de resenhas de mods, sem vínculo oficial com os autores, com a Beamdog ou com a G3. Serve para descobrir mods; o download vem sempre da fonte oficial.

**Outros da mesma família, para uma próxima rodada:** a lista do EET tem mais quatro partes do Athkatlan Grounds (Alabaster Sands, Bridge's Block, Ooze's Lounge e Tangled Oak Isle). Ainda não verificamos se trazem áreas novas.

**Com isso, a build única fica com 15 pacotes novos:** os dez da seção 2, mais o Throne of the Mad God, o Whin Hill, o Eilistraee's Song, o Paladins of Faerûn e o BP-BGT-Worldmap (D-P5). A ordem está na seção 6.

**Baixados em 2026-12-07,** com autorização do mantenedor, para `C:\InfinityLab\vol2\downloads\p53` na VM. Nada foi para o repositório.

| Arquivo | Tamanho | SHA-256 (início) | Teste |
|---|---|---|---|
| `seatower.zip` (v1.0_beta260923) | 177,7 MiB | `e32200274dcb` (bate com o GitHub) | 1.961 entradas, ok |
| `dsotsc-v4.2.zip` | 31,3 MiB | `2dfa5d82d494` | ok |
| `ntotsc-5.0.0.zip` | 131,2 MiB | `d98279da1379` | ok |
| `bg_travel-v2.1.exe` | 0,9 MiB | `3c648761ff9a` | autoextrator, ainda não rodado |
| `cotlg-v3.4.zip` | 318,7 MiB | `cff2132c1c55` (bate com o GitHub) | ok |
| `tomg-v2.6.zip` | 202,1 MiB | `ea51e25ecc3d` (bate com o GitHub) | ok |
| `pofqp-v3.3.7z` | 332,4 MiB | `ddd92e566a51` | `7zr t`: "Everything is Ok", 6.411 arquivos |
| `bp-bgt-worldmap-v13.1.1.zip` | 279,1 MiB | `727cc44ecda9` | ok |
| `drizzt-saga-9d818440e9f1.zip` | 72,5 MiB | `65547e11915a` | ok |
| `planescapeareas-a22482eea95b.zip` | 112,0 MiB | `0706741c272e` | ok |
| `nwnforbg-f01fd3dd4dad.zip` (tag 1.00) | 1.490,9 MiB | `60a9d670d136` | 19.544 entradas pelo .NET. O `tar.exe` pula 4 rascunhos de diálogo com nome em cirílico, em `dlg/`, que não são instalados, como no caso do IWD (S3a). |
| `SouthernEdge-v6.0.zip` | 38,1 MiB | `9fe060abad6c` | ok |
| `Tales-of-the-Deep-Gardens-v12.97.zip` | 28,6 MiB | `a9f6c31efd7b` | ok |
| `WhinHill-v1.4.zip` | 9,9 MiB | `3113e0011eb8` | ok |
| `Eilistraee-Song-v-7.5.2.zip` | 18,2 MiB | `63c4e6562c6d` | ok |
| `7zr.exe` (7-zip.org) | 589 KiB | `256feca8e274` | sem assinatura digital, como os binários do 7-Zip |

O NWNforBG veio maior que o "menos de 1 GB" do README, que se refere ao mod instalado, com os TIS gerados na instalação. Depois dos downloads, o vol2 ficou com 9,5 GB livres.
