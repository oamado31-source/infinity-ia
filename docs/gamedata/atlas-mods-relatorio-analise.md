# Análise do relatório "Mods do Infinity Engine" (2026-12-08)

**Origem:** relatório de pesquisa automática colado pelo mantenedor em 2026-12-08 (`deep-research-report.md`, fora do repositório). As citações do relatório são marcadores internos, sem link, e nenhuma afirmação dele foi conferida nas fontes. Tudo o que vem dele é **não verificado**, como em `atlas-pacotes-a-investigar.md`.

**Regra:** um pacote só entra pela P5 da SPEC-015. Isso quer dizer um pacote por vez, cada um com aceite, direitos, build e homologação. Estar nesta lista não aprova nada.

## Conclusão

- **Quase nada do relatório está na build única (S3b).** Ela já tem EET, IWD1_EET, IWD2_EET, IWD_EET_End, Balduran's Seatower, DSotSC, NTotSC, Drizzt Saga, BG Travel, Southern Edge, Call of the Lost Goddess, Tales of the Deep Gardens, Throne of the Mad God, Whin Hill, Eilistraee's Song, Paladins of Faerûn, NWNforBG, PlanescapeAreas, BP-BGT-Worldmap, EEex e LightingPack. O relatório cita deles só EET, Seatower, DSotSC, NTotSC, Deep Gardens, EEex e o Worldmap.
- **Valem investigação, nesta ordem:**
  1. **Enhanced Edition Fixpack:** correções de base. O relatório o põe antes de todos os mods, então só entra numa build refeita do zero.
  2. **Unfinished Business do BG1 e do BG2:** devolve conteúdo cortado do próprio jogo, inclusive áreas, sem trama nova.
  3. **Mods de área que o BP-BGT já suporta:** Region of Terror e Innershade. Eles completam o mapa de Faerûn.
  4. **Shades of the Sword Coast:** áreas e encontros no BG1.
- **Não recomendados agora:**
  - os NPCs novos, os romances e os pacotes de banter disputam a fala dos companheiros com a nossa camada;
  - as revisões de regras e de IA (SCS, Tweaks Anthology, Talents of Faerûn e outras) mudam scripts e criaturas fora do atlas;
  - os mods feitos para o IWDEE, o IWD2EE e o PSTEE são para outros jogos, não para a nossa build.
- **Nenhuma decisão é tomada aqui.** Cada item recomendado precisa de uma verificação como a de `atlas-pacotes-verificacao.md`: a fonte oficial, a versão, a lista do EET, a ordem e os conflitos.

## Item por item

**Legenda da coluna "Na build":** "sim" quer dizer instalado na S3b. "Fora (decidido)" quer dizer que já foi avaliado e recusado em `atlas-pacotes-verificacao.md`.

### Base e infraestrutura

| Pacote | Na build | Valeria a pena? | Por quê |
|---|---|---|---|
| EET | sim | — | é a base da build |
| DLC Merger | sim, no BG:EE copiado | — | a cópia `BGEE-P53` já veio com ele (S3b) |
| **Enhanced Edition Fixpack** | não | **sim, investigar primeiro** | São correções do jogo base, sem conteúdo novo. Pelo relatório, entra depois do DLC Merger e antes dos outros mods, ou seja, numa build refeita do zero. A conferir: se está na lista do EET e se conflita com as correções que o próprio EET já faz. |
| EEex | sim | — | já usado pelo módulo |
| BP-BGT-Worldmap | sim | — | é o mapa de Faerûn (ADR-0158). O relatório lembra que o termo "megamod BP-BGT" é antigo: aqui usamos só o mapa. |
| WeiDU, Near Infinity, IESDP | já usados | — | WeiDU na instalação; Near Infinity e IESDP já citados nos documentos |
| DLTCEP | não | não | editor; não acrescenta nada à lupa e às ferramentas do laboratório |
| Project Infinity, Infinity Express | não | talvez, depois | São gerenciadores de instalação. Poderiam tornar a build reproduzível, mas hoje ela é feita por script, por SSH, com registro. Avaliar só se a build crescer muito. |

### Conteúdo da Costa da Espada (BG1, SoD)

| Pacote | Na build | Valeria a pena? | Por quê |
|---|---|---|---|
| Balduran's Seatower, DSotSC, NTotSC | sim | — | — |
| **BG1 Unfinished Business** | não | **sim, investigar** | Devolve áreas e encontros cortados (o relatório cita o segundo nível da Ilha de Gelo). É conteúdo do próprio jogo, o que pesa a favor no cânone. A conferir: a versão EET e a ordem (antes ou depois da importação). |
| **Shades of the Sword Coast** | não | **sim, investigar** | Quests, encontros e áreas no BG:EE e no SoD. A conferir: a versão EET e se mexe em áreas já homologadas na S2z. |
| Secret of Bone Hill | não | fora (decidido) | sem versão para o EET (verificação, seção 3) |
| The Calling, Chronicles of the Sword Coast, Ascalon's Questpack, The Vanishing of Skie Silvershield, Framed, Bank of Baldur's Gate | não | talvez, depois | Quests menores, a ver uma a uma: interessam só as que trazem áreas novas, e não as que mudam a trama do BG1. |
| BG1 NPC Project | não | **não agora** | Banters, romances e interjeições dos companheiros: é justamente o que a nossa camada gera, com a regra de conhecimento do grupo. Os dois juntos falariam por cima um do outro. |
| Nostalgia Pack, retratos (PPE, Isandir, PaintBG), 1PP | não | não | só visual; fora do atlas |
| SoD to BG2EE Item Upgrade | não | não | itens; fora do atlas |

### Conteúdo de Amn e do ToB (BG2)

| Pacote | Na build | Valeria a pena? | Por quê |
|---|---|---|---|
| Southern Edge, Call of the Lost Goddess, Tales of the Deep Gardens, Throne of the Mad God, Whin Hill, Eilistraee's Song, Paladins of Faerûn | sim | — | — |
| **BG2 Unfinished Business** | não | **sim, investigar** | Restaura encontros, quests e itens cortados do próprio jogo. A conferir: se mexe em áreas de Amn homologadas e na Coroa de Cobre (`AR0406`). |
| Quest Pack | não | fora (decidido) | D-P6: muda a Coroa de Cobre, onde vivem as nossas quests |
| **Region of Terror** | não | **sim, investigar** | O BP-BGT já declara suporte a ele. São áreas novas, que completariam o mapa. A conferir: a região, o ano e a versão EET. |
| **Innershade** (Colours of Infinity) | não | **sim, investigar** | Também tem suporte do BP-BGT, e é da Weasel, como o Deep Gardens. Os outros Colours of Infinity (The White Queen, I Shall Never Forget, Foundling) devem ser vistos um a um. |
| Check the Bodies, Shadows over Soubar | não | talvez, depois | São megamods. O próprio relatório não os recomenda numa primeira instalação, pela quantidade de recursos que compartilham. Entrariam só pela geografia, numa rodada própria. |
| The Darkest Day, Tortured Souls, Never Ending Journey, The Big Picture | não | não | históricos, para BGT; o relatório pede cautela em instalações modernas |
| Assassinations, Back to Brynnlaw, The Sellswords, Dungeon Crawl, Fading Promises, Cowled Menace | não | talvez, depois | Quests. Primeiro ver se mudam áreas de Amn já homologadas. |
| Ascension, Wheels of Prophecy, Turnabout, Redemption, The Longer Road | não | **não agora** | Reescrevem o final do ToB e o destino de personagens, uma decisão de trama que cabe à nossa camada |
| Almateria's Restoration Project | não | talvez | pequenas restaurações de diálogo; a ver com o BG2 UB |
| NPCs novos (Kelsey, Keto, Xan, Valen e outros), Banter Pack, IEP Extended Banter, Crossmod Banter | não | **não agora** | mesmo motivo do BG1 NPC Project |
| Spell/Item Revisions, Rogue Rebalancing, aTweaks, Refinements, Talents of Faerûn, Faiths & Powers, Might & Guile, Scales of Balance, IWDification | não | **não agora** | Mudam regras, magias, itens e classes. Não acrescentam geografia, e mudariam os números que a camada narrativa e os testes de combate assumem. |
| Sword Coast Stratagems | não | **não agora** | Muda os scripts de IA das criaturas, inclusive as das nossas quests (que nunca copiam CRE do jogo, mas convivem com elas). Avaliar só numa rodada de dificuldade. |
| Tweaks Anthology, Dungeon-Be-Gone, NPC_EE | não | talvez, por componente | Conveniência. Cada componente muda uma coisa diferente; escolher só os que não tocam o mapa, os saves e os diálogos. |

### Vale do Vento Gélido (IWD e IWD2)

| Pacote | Na build | Valeria a pena? | Por quê |
|---|---|---|---|
| IWD1_EET, IWD2_EET, IWD_EET_End | sim | — | — |
| IWD Fixpack, IWD Unfinished Business, IWD NPC Project, Crossmod Banter do IWD, IWDGO | não | não, sem port | Foram feitos para o IWD clássico ou o IWDEE. A nossa build usa o IWD1_EET, com outros nomes de recurso, como já registrado em `atlas-pacotes-a-investigar.md`. Só entram com um port para o IWD1_EET. |
| Mods da Weasel para o IWDEE (Below & Below Inn, The Rediscovery of Kuldahar, Xikâsz's Grove of Chaos e os outros) | não | fora (decidido) | IWDEE, sem port (verificação, seção 3) |
| IWD2EE, IWD2 NPC Project, Ease of Use, Almateria's IWD2 Fixpack, Undead Targos, Light of Selûne | não | não | São do IWD2 em executável próprio. A nossa build usa o IWD2_EET dentro do BG2:EE. |

### Planescape: Torment

| Pacote | Na build | Valeria a pena? | Por quê |
|---|---|---|---|
| PlanescapeAreas | sim | — | só as áreas, como recurso (D-P4) |
| EE Fixpack (PST), PST Unfinished Business Reloaded, Book of Torment, Journal Portrait Conversations, Undivided | não | não | são do PSTEE, outro jogo |
| **Blizzard in Baator** | não | **como referência, não como instalação** | É do PSTEE e não instala no BG2:EE. Mas é conteúdo planar novo (Baator) e pode servir de referência para a fatia dos Planos da ADR-0158. Os recursos só valeriam na VM, pela regra de recursos de outros jogos. |

### Traduções

O relatório confirma o que já vimos: a cobertura pt-BR varia de mod para mod. Na build, só o Call of the Lost Goddess, o Throne of the Mad God e o NWNforBG entraram em português. Para cada candidato acima, conferir os `.tra` da versão atual.

## Próximos passos (só com decisão do mantenedor)

1. **Verificar, como na `atlas-pacotes-verificacao.md`:** o EE Fixpack, o BG1 UB, o BG2 UB, Region of Terror, Innershade e Shades of the Sword Coast. Para cada um: a fonte oficial, a versão, a lista do EET, a ordem, os conflitos com as áreas homologadas e com a Coroa de Cobre, e o pt-BR.
2. **Se algum entrar,** a build é refeita do zero, porque o EE Fixpack e os UB ficam antes ou logo depois do EET. A ordem da S3b é refeita, e a coleta e a homologação, também.
3. **A camada narrativa:** os mods de NPC, banter e romance, e os de regras e IA, ficam fora até haver uma decisão própria sobre como convivem com os companheiros e as quests do Infinity AI.
