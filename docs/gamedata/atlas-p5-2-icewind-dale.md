# SPEC-015 — P5.2: Icewind Dale e Icewind Dale II pelo EET

**Estado:** APROVADA (2026-12-04). D1 a D4 decididas pelo mantenedor (seção 5); D5 e D6 ficam para a coleta. P5.2a concluída (seção 6); P5.2b concluída (S3a); P5.2c a seguir.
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
- **D5, o período (a decidir na coleta):** a sugestão é usar as áreas como a geografia do Norte em 1369 DR, com a curadoria anotando o que muda até lá. Por exemplo, o estado de Kuldahar e das cidades dos Dez Burgos.
- **D6, a primeira localidade (a decidir na coleta):** por exemplo, Easthaven (Icewind Dale) ou Targos (Icewind Dale II), escolhida depois de ver as áreas e os scripts.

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
