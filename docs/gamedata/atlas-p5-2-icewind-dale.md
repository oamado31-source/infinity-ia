# SPEC-015 — P5.2: Icewind Dale e Icewind Dale II pelo EET

**Estado:** APROVADA (2026-12-04). D1 a D6 decididas pelo mantenedor (seção 5). P5.2a concluída (seção 6); P5.2b concluída (S3a); P5.2c concluída (seção 7). P5.2d suspensa em 2026-12-06: o mantenedor pediu uma build única com os pacotes verificados e um teste só (`atlas-pacotes-verificacao.md`).
**Baseline:** a P5.1 está concluída (S2z). Main `d850885`. CR-2026-046.
**Gate:** G5, a aprovação do pacote (plano da SPEC-015, P5: um pacote externo por vez, cada um com CR/ADR, aceite, direitos, build isolada e adaptador).

## 1. Objetivo

Trazer para o atlas as áreas do Icewind Dale (com Heart of Winter e Trials of the Luremaster) e do Icewind Dale II, dentro da build com o EET. Com isso, o Norte deixa de ser só cinza no mapa-múndi.

**Por que antes das quests:**
- Os mods do Icewind Dale entram antes do `EET_end`. Para encaixá-los, o WeiDU desfaz o que veio depois, e com isso o `dialog.tlk` volta às cópias dele.
- O nosso instalador de quests escreve no `dialog.tlk` por fora do WeiDU.
- Decisão do mantenedor (2026-12-04): primeiro o Icewind Dale, e as quests reinstaladas uma vez só, no fim.

**Primeiro passo:** uma localidade do Icewind Dale homologada, colorindo o Norte, e a Costa da Espada, Amn e o Tethyr homologados de novo na build nova.

**Fora:**
- as campanhas e quests do Icewind Dale e do Icewind Dale II (REQ-WORLD-021);
- o NWN (NWNforBG) e os mods opcionais da lista (banter, integração de campanhas), até decisão própria;
- multiplayer.

## 2. O que a pesquisa mostrou (2026-12-04)

| Ponto | O que se viu | Fonte |
|---|---|---|
| Os mods | **IWD1_EET** v1.2 (Icewind Dale, com Heart of Winter e Trials of the Luremaster) e **IWD2_EET** v1.1, do autor Tipun, mantidos pelo The Gate Project. O IWD2_EET exige o IWD1_EET instalado. | [IWD1_EET](https://github.com/The-Gate-Project/IWD1_EET), [IWD2_EET](https://github.com/The-Gate-Project/IWD2_EET), instaladores `.tp2` lidos |
| Ordem | EET, outros mods, **IWD1_EET**, **IWD2_EET**, outros mods, IWD_EET_End, a integração (opcional) e por fim o `EET_end`. "Worldmap_IWD_EET" não é mais preciso: o mapa vem nos dois mods. | READMEs dos mods; [IWD_EET_End](https://github.com/The-Gate-Project/IWD_EET_End); [discussão da ordem](https://github.com/orgs/The-Gate-Project/discussions/3) |
| **Recursos do jogo** | Os dois repositórios **trazem os recursos já convertidos** (áreas, texturas PVRZ, criaturas, filmes), com cerca de 1,4 GB cada. O instalador não lê uma cópia do Icewind Dale do jogador; ele empacota os recursos (`MAKE_BIFF`). | conteúdo de `iwd1_eet/biffs` e do `.tp2` |
| Licença | Nenhum dos três repositórios declara licença. | API do GitHub (`license: null`) |
| Releases | Nenhuma release publicada; os instaladores ficam na raiz de cada repositório. | API do GitHub |
| Idiomas | Inglês, francês, alemão, polonês, russo, chinês e espanhol. **Sem português:** as falas e os nomes do Icewind Dale vão entrar em inglês, como os do BG1 no EET. | READMEs |
| Período | O Icewind Dale se passa em 1281 DR, e o Icewind Dale II em 1312 DR. O atlas está em 1369 DR. | cânone dos jogos |

## 3. Riscos e o que se faz com cada um

| Risco | Mitigação |
|---|---|
| **Direitos.** Os mods redistribuem recursos dos jogos sem licença declarada, e a regra do projeto (CR-2026-030, CR-2026-032) é que os recursos venham das cópias do mantenedor. | D1: só no laboratório, porque o mantenedor tem as cópias dos dois jogos. Nada entra no repositório. |
| **Disco da VM:** 4,3 GB livres de 63 GB. Os dois mods baixados somam cerca de 2,9 GB; instalados, mais; e a cópia de segurança do P1 tem 6,35 GB. | D3: o disco cresce só o necessário, cerca de 22 GB. |
| **A ordem de instalação.** Os mods entram antes do `EET_end`, e o P1 já tem o `EET_end`, o EEex, o LightingPack e a interface do EET. | D4: o P1 é reconstruído a partir do P0, na ordem certa. |
| **A build muda de novo.** As homologações da P5.1 (S2z) ficam presas à build atual. | Refazer a coleta e as homologações na build nova, com o mesmo roteiro da S2z: os saves P51 a P54 deixam de valer, e o atalho de laboratório pode ser reusado. |
| **O EEex e o nosso módulo depois dos mods.** | Prova no laboratório, como na S2y: o jogo abre, um jogo novo começa e os módulos carregam. |
| **O mapa.** Ainda não se sabe se o Icewind Dale vem num mapa regional próprio ou junto do `WORLDMAP`, nem como se chega lá. | Leitura do mapa na coleta (P5.2c). Se for um mapa próprio, a viagem do Norte segue a ADR-0157, por uma área de passagem. |
| **O período.** As áreas mostram o Vale do Vento Gélido de 1281 e de 1312 DR, e não o de 1369. | Decisão D5. |
| **Downloads.** | Só com permissão, informando nome, origem e tamanho. |

## 4. Incrementos

1. **P5.2a, preparação.**
   - Decisões D1 a D4.
   - Disco da VM.
   - Download dos mods, com permissão.
2. **P5.2b, instalação.**
   - A build nova na ordem: EET, IWD1_EET, IWD2_EET, IWD_EET_End, `EET_end`, EEex, LightingPack, interface do EET e o nosso módulo.
   - Prova de que o jogo abre, de que o EEex e o módulo carregam e de como se começa ou se chega ao Icewind Dale.
   - Evidência S3a.
3. **P5.2c, coleta.**
   - Inventário da build nova, os mapas regionais e os prefixos das áreas do Icewind Dale.
   - Curadoria da primeira localidade do Norte, com cânone e fontes (*The North*, de 1996, já está nas fontes do mapa-múndi).
   - Novo registry e vínculos.
4. **P5.2d, homologação.**
   - A primeira localidade do Icewind Dale homologada no jogo, e o Norte colorido.
   - A Costa da Espada, Amn e o Tethyr homologados de novo.
   - A viagem entre o Norte e as outras regiões, pelo próprio jogo ou pela ADR-0157.
5. **Depois da P5.2:** as quests do Infinity AI, reinstaladas e provadas uma vez só.

## 5. Decisões

- **D1, direitos (DECIDIDO em 2026-12-04):** os mods trazem os recursos já convertidos. Eles serão usados só no laboratório, porque o mantenedor tem as cópias do Icewind Dale: Enhanced Edition e do Icewind Dale II. Nada disso vai para o repositório.
- **D2, o Icewind Dale II (DECIDIDO):** o mantenedor tem o Icewind Dale II, e a P5.2 cobre os dois jogos.
- **D3, o disco da VM (DECIDIDO):** o disco virtual cresce só o necessário, porque o Infinity AI vai para um desktop quando estiver implementado.
  - **A estimativa:** P1 novo a partir do P0, cerca de 6,4 GB com o EET; temporário do EET, 4,8 GB; downloads dos mods, cerca de 2,9 GB; mods extraídos e empacotados na instalação, cerca de 6 GB; e uma folga.
  - **O pedido:** cerca de 22 GB a mais, de 63 GB para 85 GB.
  - Depois da instalação, os downloads e o temporário podem sair.
- **D4, a instalação (DECIDIDO):** o P1 é reconstruído a partir do P0, na ordem certa. O P1 atual fica guardado como `BG2EE-P1-eet`.
- **D5, o período (DECIDIDO em 2026-12-06):** as áreas valem como a geografia do Norte em 1369 DR. A curadoria anota o que muda até lá, e os acontecimentos dos jogos (IWD1 em 1281 DR, IWD2 em 1312 DR) não entram como fatos de 1369.
- **D6, a primeira localidade (DECIDIDO em 2026-12-06):** Easthaven (`ID1000`), com cânone no *The North* (1996, p. 129). A área não tem ligações no mapa regional, e o caminho de laboratório até ela é um teleporte direto (seção 7).

## 6. Registro da P5.2a (2026-12-06)

- **Disco da VM:** o disco virtual passou de 63 GB para 90 GB. Os cerca de 26 GB novos viraram a partição 5 (NTFS, rótulo `InfinityLab2`), montada como pasta em `C:\InfinityLab\vol2`, sem letra de unidade. A partição de recuperação ficou intacta. No Mac, a cópia de segurança da VM de antes da mudança fica ao lado do pacote dela, até o mantenedor decidir apagá-la.
- **Rede:** depois de retomada, a VM ganhou outro IP, 192.168.150.132. As chaves do host são as mesmas do 192.168.150.130.
- **Builds:**
  - O P1 com o EET foi renomeado para `C:\InfinityLab\BG2EE-P1-eet`, que fica guardado (D4).
  - O P1 novo é uma cópia do P0 em `C:\InfinityLab\vol2\BG2EE-P1`: 2.324 arquivos, 3.888.110.389 bytes, o mesmo `chitin.key` do P0.
  - `C:\InfinityLab\BG2EE-P1` agora é uma junção para essa pasta. Assim as ferramentas do laboratório seguem com o mesmo caminho.
- **Downloads** (autorizados pelo mantenedor em 2026-12-06): o zip do commit fixado de cada repositório, em `C:\InfinityLab\vol2\downloads`. Os repositórios não usam Git LFS, e os três zips abrem com os `.tp2` esperados.

  | Mod | Commit | Tamanho | SHA-256 do zip |
  |---|---|---|---|
  | IWD1_EET | `58d69b283f26f174da85c2f06a21cdb143362ead` | 1.294,7 MB | `3bfc99468dd03a5f1aa318c45d5abd90ba840d08af3690162b3376a8960fead7` |
  | IWD2_EET | `e3edc8be2b80f721e77daa70e302dd3053bcb99a` | 1.215,3 MB | `a48c34a14ea072ca781d7a8451452bce5375e689085cff2a4729710910fd9aeb` |
  | IWD_EET_End | `ae5728f9c1da5705468ef81452fd477af96750da` | 7,9 MB | `8e4f2bf7ee67dc48208dd52315f675fd3759b40fe5e2d91dc8ccd2b7818c448c` |

- **Espaço depois da P5.2a:** 19,9 GB livres no `vol2` e 5,6 GB no C:.
- **P5.2b concluída em 2026-12-06:** a build nova foi instalada na ordem da D4, e o jogo abre com o módulo e a telemetria (evidência S3a, `docs/evidence/S3a-2026-12-06-instalacao-icewind-dale-eet.md`). O Icewind Dale entra pela história do BG1 (IWD_EET_End), não como campanha separada. Próximo: a P5.2c, a coleta.

## 7. P5.2c, a coleta da build com o Icewind Dale (concluída, 2026-12-06)

**Build:** impressão `sha256:acacbc6fc211…`. Os relatórios ficam fora do repositório, em `~/.infinity-ai/knowledge/install-acacbc6fc21145b5/`. São 1.306 áreas, 184 no mapa e 3 recursos de mapa.

| Ponto | O que a coleta mostrou |
|---|---|
| **Mapa regional** | O Norte entra no mesmo `WORLDMAP` do EET (mapa 2), como na D1 da P5.1. São 175 áreas: 55 BG, 21 BD, 36 AR, 12 OH, 1 TU, mais 19 do IWD1 (`ID`) e 31 do IWD2 (`IW`). As posições das áreas que já existiam não mudaram. |
| **Nomes** | As legendas das áreas do IWD vêm em inglês (Easthaven, Kuldahar, Targos…), porque os mods não têm pt_BR. |
| **Ligações no mapa** | Nenhuma ligação do mapa liga a Costa da Espada, Amn ou o Tethyr ao Norte, em nenhum sentido. Dentro do Norte, Kuldahar (`ID2100`) é o centro, com 7 ligações. **Easthaven (`ID1000`) não tem nenhuma ligação**: entra-se e sai-se dela por script. Lonelywood (`ID9100`) liga-se ao acampamento bárbaro e a Gloomfrost. Targos (`IW1200`) liga-se ao vau do Shaengarne e à fortaleza da horda. |
| **Viagem entre a Costa e o Norte** | É toda feita por cenas do IWD_EET_End (`FCSHCUT1`, `IDTOEET1`…), não pelo mapa. As cenas mexem em variáveis de trama (`PARTY_IN_ICEWIND_DALE`, `SHERRY_PLOT`, `IWD_PARTY_GOLD`) e guardam o equipamento num contêiner, porque a ida ao Norte funciona como uma campanha à parte. O mod também traz scripts de "test_mode" com atalhos (`IDSHCUT1`, `IWSHCUT1`). |
| **Cânone (*The North*, 1996, p. 129, "Ten Towns")** | Easthaven, Targos, Lonelywood, Bryn Shander, Termalaine, Bremen, Caer-Dineval e Caer-Konig estão descritas no livro, ambientado por volta de 1369 DR. Kuldahar não aparece nas fontes de 1369 que temos. |

**Consequências:**
- O caminho de laboratório até o Norte deve ser um teleporte direto, como o atalho da P5.1d, e não as cenas do mod, para não mexer nas variáveis de trama nem no equipamento.
- A viagem entre o Norte e as outras regiões (aceite do CR-2026-046) não tem trajeto no mapa do jogo. Isso precisa de uma decisão própria na P5.2d: usar as cenas do mod, criar uma rota pelo atlas como na ADR-0157, ou registrar que essa viagem é só da história.

**Fontes para Kuldahar (pesquisa de 2026-12-06, a pedido do mantenedor):**
- ***Icewind Dale: Rime of the Frostmaiden*** (WotC, 2020, 5ª edição): é oficial e cobre as Dez Cidades, mas se passa por volta de 1489 DR, 120 anos depois do nosso 1369 DR. Não achamos sinal de que trate de Kuldahar. Existe um suplemento de fã no Dungeon Masters Guild que "expande" o livro com Kuldahar, o que sugere o contrário. Esse suplemento é `S3_COMMUNITY` e não fixa cânone. O livro não está entre os PDFs do mantenedor, e a página da Forgotten Realms Wiki recusou a leitura automática (HTTP 402).
- **Manual do jogo (`iwdee-survival-guide-to-the-north`, `S0_PRIMARY`):** o mantenedor baixou o PDF oficial da Beamdog em 2026-12-06, e ele ficou registrado como fonte. É um relato de Everard em Easthaven, datado de Eleint de 1281 DR. O manual confirma Kuldahar:
  - a cidade se enrola em volta de um grande carvalho cujo calor derrete a neve, à sombra da Espinha do Mundo (p. 14–15);
  - fica a uns 60 milhas de Easthaven, pelo Passo de Kuldahar, que liga Easthaven, o vale de Kuldahar e a cidade (p. 8–13).

  Com isso, Kuldahar (`ID2100`) passa a ter uma fonte forte e pode ser a próxima localidade do Norte depois de Easthaven, com a nota da D5 sobre 1281 → 1369.

**Curadoria e resultados da coleta (2026-12-06):**
- **Curadoria nova:** Easthaven (`region:easthaven`, `ID1000`) entrou como localidade das Dez Cidades, com fonte *The North*, p. 129. O mantenedor conferiu o texto em 2026-12-06 (`SOURCE_CHECKED`). A hierarquia está em `knowledge/geography/1369-DR/the-north.v1.json`: o Norte sob Faerûn, as Dez Cidades sob o Norte, Easthaven sob as Dez Cidades. No mapa-múndi de mesa, o Norte passa a apontar para o `WORLDMAP`, e Easthaven é uma cidade com posição esquemática.
- **Registro do atlas:** 16 subáreas, nenhuma sem resolver.
- **Auditorias:** 1.306 áreas com recursos conferidos. Nas dependências, 2.575 entradas batem, 2 não foram achadas e 14 ficaram indeterminadas, como nas builds anteriores. As páginas ficaram 535/535 corretas, e Easthaven (`ID1000`) tem 13/13.
- **Vínculos:** 16/16 ligados à build nova, 15 deles no mapa. `AR0406` é um interior.
- **Estado do atlas:** todas as regiões ficam `PLANNED` (cinza). As homologações da P4.4, da P4.5, da P6 e da P5.1d valem para a build `8edd48e5`, não para esta, e precisam ser refeitas.
- **Tela do mapa-múndi:** gerada para a build nova, com 5 regiões e 26 lugares, nenhuma colorida. Fica fora do repositório, em `world-map-screen.fd8d5be692c62503/`.

**Próximo, P5.2d:** um atalho de laboratório até Easthaven e a homologação dela, para o Norte ganhar cor; refazer as homologações da Costa da Espada (`BG3300`), de Amn e do Tethyr (`AR5200`) nesta build; e decidir como fica a viagem entre o Norte e as outras regiões.
