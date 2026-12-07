# Atlas — o mapa BP-BGT comparado com o cânone (2026-12-07)

**Estado:** análise pedida pelo mantenedor antes da coleta da build única (S3b). A decisão está em aberto.
**Pergunta:** o mapa do BP-BGT-Worldmap, que entrou na build única, cobre quase toda Faerûn. As localidades e o desenho batem com o cânone? Se baterem, ele pode ser o único mapa, em vez de um mapa da região mais um mapa-múndi (ADR-0156)?

**Material usado (fora do repositório):**
- Do laboratório, em `~/.infinity-ai/lab-evidence/spec015-mapa-bpbgt/`:
  - o fundo do mapa que o jogo usa (`worldmap.mos`, MOS V1, 8000×6800);
  - as 298 áreas do `worldmap.wmp`;
  - a imagem de referência do mod (v7.0).
- O mapa oficial de Faerûn de 2008 (Wizards of the Coast), do acervo do mantenedor. É de 1479 DR. Serve de referência no oeste, que mudou pouco desde 1369 DR, e não serve para o leste.
- As relações já curadas em `knowledge/geography/1369-DR/`.

**Nenhuma imagem de terceiros entra no repositório.**

## 1. Conclusão

| Pergunta | Resposta |
|---|---|
| Cobre toda Faerûn? | **Não.** Cobre o oeste e o centro, cerca de dois terços do continente. Ver a seção 2. |
| As localidades batem? | **Sim, na ordem e na direção.** As 14 âncoras conferidas mantêm as relações do cânone (norte, sul, leste, oeste). Há **dois pontos errados**, os dois do PoF. Ver a seção 3. |
| O desenho está correto? | **Na forma, sim:** a costa, os mares, os desertos e as cadeias de montanhas seguem o mapa oficial anterior à Praga Mágica. **Na escala, não:** as regiões jogáveis estão esticadas e o resto, comprimido. Serve como mapa esquemático; não serve para medir distâncias. |
| Pode ser o único mapa? | **No jogo, sim, para tudo o que ele cobre.** Como mapa-múndi do Infinity AI, não: a arte não é nossa nem licenciada (ADR-0156, decisão 5); ele não mostra o estado das regiões; e não alcança o leste, o extremo sul nem os Planos. Ver a seção 5. |

## 2. Cobertura

- **Dentro do mapa:**
  - o Norte: o Vale do Vento Gélido, a Espinha do Mundo, o Gelo Alto e a Grande Geleira;
  - a Costa da Espada, Amn, o Tethyr e o Calimshan;
  - o Lago do Vapor, o Mar Brilhante e o norte de Chult;
  - Anauroch, Cormyr, os Vales, Sembia e o Mar da Lua;
  - o Mar das Estrelas Caídas até perto de Impiltur e da Grande Vale;
  - o Shaar, inclusive o Shaar Oriental;
  - as Moonshaes, acrescentadas na v13.
- **Fora do mapa:**
  - Thay e Rashemen;
  - as Velhas Terras (Mulhorand e Unther);
  - as Terras da Horda;
  - o extremo sul: Halruaa, Dambrath, Luiren e a Grande Fenda;
  - o sul de Chult;
  - os Planos (Sigil).
- **Áreas de jogo:** os 298 pontos ficam todos no terço oeste (x até 3.399 de 8.000). Cormyr, os Vales e o resto do centro aparecem só como pintura.

## 3. Localidades

Para cidades com quadro (Luskan, Neverwinter, Águas Profundas, Baldur's Gate, Athkatla), a posição usada é a da ponta da linha que liga o quadro à costa. Os pontos das áreas da cidade ficam dentro do quadro, que é desenhado sobre o mar.

**Ordem e direção, conferidas uma a uma:**
- **Do norte para o sul, pela costa:** Easthaven e Kuldahar, Luskan, Neverwinter, Águas Profundas, Ulgoth's Beard, Baldur's Gate, Candlekeep, Athkatla e Brynnlaw (ilha a oeste de Amn).
- **No interior:**
  - a Fortaleza de Helm fica a leste de Neverwinter;
  - a Estalagem do Braço Amigo, Beregost e Nashkel ficam em ordem, ao sul de Baldur's Gate;
  - Gullykin fica a leste de Beregost;
  - Trademeet fica a leste de Athkatla;
  - Suldanessellar fica na floresta de Tethir;
  - as Colinas de Umar e de Windspear ficam a leste;
  - as Montanhas Marchantes e Amkethran ficam ao sul.

Todas batem com o cânone.

**Problemas encontrados:**
- **Neverwinter aparece duas vezes.**
  - A do NWNforBG (`NW1000`) está certa, no quadro da cidade.
  - A do PoF (`PF0062`) está no Vale do Vento Gélido.
- **As "Docas de Targos" do PoF (`PF0025`)** estão na costa perto de Luskan. Targos fica no Vale do Vento Gélido.
- **Provável causa:** as posições do PoF ainda seguem o desenho anterior à extensão do Norte da v13.
- **Encaminhamento:** conferir os dois pontos na coleta e no teste único.

## 4. Escala

Distâncias normalizadas pelo trecho de Neverwinter a Baldur's Gate (= 1):

| Trecho | Cânone (mapa de 2008) | BP-BGT |
|---|---|---|
| Luskan → Neverwinter | 0,18 | 0,55 |
| Neverwinter → Águas Profundas | 0,34 | 0,45 |
| Águas Profundas → Baldur's Gate | 0,66 | 0,57 |
| Baldur's Gate → Candlekeep | 0,25 | 0,44 |
| Baldur's Gate → Athkatla | 0,48 | 0,89 |

**Leitura:**
- O mapa estica as regiões onde há muitas áreas de jogo: o entorno de Neverwinter, triplicado, e a Costa da Espada do BG1, quase dobrada.
- Comprime os trechos sem áreas, como o de Águas Profundas a Baldur's Gate.
- Por isso o sul fica empurrado: o Lago do Vapor está a sudeste de Athkatla, quando no cânone fica a leste-sudeste.

As direções gerais se mantêm. Como no nosso `mapa-mundi.v1.json` (`SCHEMATIC`), as posições deste mapa não são medidas do cânone.

## 5. Pode ser o único mapa?

**O que pesa a favor:**
- Ele já é o mapa da build. Põe a Costa da Espada, o Norte, Amn e o Tethyr no mesmo `worldmap.wmp` (mapa 0, com 298 áreas).
  - Isso pode tornar desnecessária a viagem em dois trechos da ADR-0157. A confirmar na coleta.
- A forma é fiel ao cânone, e as localidades estão na ordem certa.
- Evita desenhar a nossa própria versão do oeste, que repetiria o que o jogo já mostra.

**O que pesa contra usá-lo como mapa-múndi:**
- **Direitos:** a licença não é declarada, e a arte segue o mapa oficial. A ADR-0156 (decisão 5) proíbe cópia de mapas protegidos como arte do mapa-múndi.
  - Usá-lo dentro do jogo instalado pelo jogador é outra coisa: nós não o distribuímos.
  - Mas o Infinity AI passaria a depender de um mod de terceiros instalado.
- **Estado das regiões:** o mapa do motor mostra só os ícones das áreas. Ele não pinta regiões de colorido ou cinza (ADR-0156, decisão 2; evidência S2r).
- **Cobertura:** faltam o leste, o extremo sul e os Planos (D-P4).
- **Idioma:** os nomes estão pintados em inglês na arte.

**Recomendação:**
- **Um mapa só no jogo:** o BP-BGT vira o mapa de todo o oeste, e deixa de haver mapas separados por região para a Costa da Espada, Amn, o Tethyr e o Norte.
- **Um mapa-múndi próprio, mas enxuto,** só para o que o jogo não faz:
  - as regiões fora do BP-BGT;
  - os Planos;
  - a consulta do estado das regiões.

  Não desenhamos de novo o oeste em detalhe.
- **Formalização:** isso pede uma ADR nova, que substitua em parte as decisões 1 e 6 da ADR-0156 e reveja a ADR-0157. A decisão 5 da ADR-0156 continua valendo: a arte do BP-BGT não entra no repositório nem é distribuída por nós.

**Alternativa:** um mapa só, sem mapa-múndi próprio. É mais simples, mas fica sem os Planos e sem as regiões de fora, e prende o produto ao BP-BGT. Não recomendada.

## 6. Decisões do mantenedor (2026-12-07)

A seção 5 fica superada por estas decisões, que a ADR nova vai formalizar:

1. **O mapa do BP-BGT passa a ser o nosso mapa de Faerûn,** que também é o mapa-múndi. Não haverá mapa desenhado do zero.
   - Corrigimos o que estiver errado, como as coordenadas do PoF.
   - Completamos o que falta, como o leste e o extremo sul, no mesmo estilo, nas mesmas cores e no mesmo traço, como se o mesmo mapa fosse terminado.
2. **Uma camada acima, o mapa dos Planos,** com arte própria.
3. **Uso:** o Infinity AI é um projeto pessoal, sem fins comerciais, jogado pelo mantenedor e por amigos. Não há distribuição pública do produto.
   - O repositório no GitHub é público. Por isso a arte (a original e a editada) continua fora dele, como manda a regra de dados de jogo (REQ-CANON-004, CR-2026-030).
   - No repositório entram só as instruções e os scripts que aplicam as edições.
4. **As regiões ficam todas coloridas.** O mapa não ganha cinza.
   - O estado aparece no texto da localidade, onde o jogo hoje escreve que o lugar é inacessível. Ali passa a aparecer **"Desconhecida"**: o grupo ainda não foi lá nem sabe como chegar.
   - O estado deixa de ser "Desconhecida" quando o grupo descobre o lugar: por uma missão, por uma conversa ou por pesquisa. Isso segue a regra de conhecimento do grupo.
   - Uma legenda no mapa explica o termo.
5. **Tempo de viagem para todas as localidades.** Os lugares novos ganham horas de viagem como os do jogo. O jogador vê "Desconhecida" junto com o tempo, para saber quanto levaria até lá.
   - **Medida:** a distância sai da escala de fontes canônicas (milhas nos mapas oficiais e nos livros), não do desenho do BP-BGT. A escala do BP-BGT não é uniforme (seção 4).
   - **Conversão em horas:** usamos o ritmo que o próprio jogo já usa. Primeiro calibramos com ligações existentes cujas milhas canônicas conhecemos (por exemplo, Athkatla–Trademeet). Depois aplicamos esse ritmo às rotas novas.
   - **No motor:** o tempo não é calculado em linha reta. Ele vem das ligações entre áreas do `worldmap.wmp`, e o motor soma os trechos pelo caminho. Cada lugar novo precisa de ligações com os vizinhos, cada uma com o seu tempo.
   - **As horas já definidas pelo BP-BGT** nas ligações que ele tem continuam como estão.
6. **Mundo aberto: o acesso deixa de depender da campanha.** O Infinity AI terá várias campanhas juntas (BG1, BG2, Icewind Dale e as nossas quests), e o grupo não precisa seguir nenhuma delas.
   - **Por terra** (estrada ou trilha, a pé ou a cavalo), as localidades ficam alcançáveis desde o início.
   - **Por mar,** como em ilhas e do outro lado do mar, a localidade só é alcançável quando o grupo consegue uma travessia (barco ou navio) num porto.
   - **"Desconhecida" é estado de conhecimento, não de acesso.** A localidade fica desconhecida enquanto o grupo não ouviu falar dela, não estudou sobre ela e não a visitou.
   - **No motor:** o jogo só calcula a viagem por áreas marcadas como visitáveis (evidência S2z). Por isso, todas as áreas de terra ganham a marca de visitáveis. O rótulo "Desconhecida" sai então do texto da área, que o nosso módulo troca em memória, e não do "Unreachable" do motor. Assim o jogo mostra as horas e o rótulo ao mesmo tempo.
   - **Ligações faltando.** O mapa atual tem 71 grupos de áreas sem ligação entre si. São eles:
     - um grupo grande de 185 áreas: a Costa da Espada, Amn, o Tethyr, o PoF e o SoD;
     - Neverwinter (17 áreas);
     - cinco grupos do Vale do Vento Gélido;
     - 63 áreas isoladas.

     Para viajar por terra entre esses grupos, são precisas ligações novas, com horas tiradas do cânone (decisão 5). Cada área isolada precisa de uma classificação: terra, mar, ou lugar só de trama (que a história leva o grupo para lá, como o subterrâneo ou um plano).
7. **Dois tipos de área no mapa.**
   - **Localidades:** cidades, vilas, fortalezas, estradas e regiões abertas, tudo o que se alcança viajando até lá. Ficam sempre alcançáveis, conhecidas ou desconhecidas. O grupo pode viajar mesmo para uma localidade que ainda está "Desconhecida".
   - **Lugares de quest:** a masmorra, o acampamento, a caverna, o que só existe por causa de uma história. Ficam inacessíveis até uma quest abrir o lugar.
     - O mesmo lugar pode ser aberto por várias quests, da campanha oficial ou nossas. Por exemplo, a masmorra do início do BG2 pode ser aberta pela campanha oficial ou por uma quest nossa que leve o grupo até lá.
   - **Consequências:**
     - Cada área do mapa precisa ser classificada (localidade, lugar de quest ou travessia por mar), com a lista das quests que abrem cada lugar de quest. Isso é curadoria do mantenedor.
     - Abrir um lugar a partir de uma quest nossa é uma escrita no jogo. Ela precisa passar pelo gateway da P3 como uma operação nova, com confirmação do motor.

**Resultado das provas (S3c, 2026-12-07, `docs/evidence/S3c-2026-12-07-teste-unico.md`):**
- **Texto "inacessível":** vem do `dialog.tlk`, por strref, pelo controle nativo `worldmap`. Troca na instalação.
- **Horas para lugar não visitável:** não aparecem; o mapa mostra só "Unreachable".
- **Unidade da ligação:** 4 h por unidade, somadas por ligação (80 h de Beregost ao Tethyr, conferidas no jogo).
- **Lugares só pintados:** Esmeltaran e Murann não têm área no jogo.
- **Texto da área em memória:** `m_strLabel` aceita escrita, e a troca vai para o save.
- **Scripts fora de ordem:** quebram. O encontro forçado do SoA em AR2601 disparou num save do BG1.
- **Ainda não testadas:** a imagem maior que 8000×6800 e a troca para o mapa dos Planos.

**A provar no laboratório antes da ADR:**
- de onde sai o texto do jogo para "inacessível" (string do `dialog.tlk` ou tela em Lua) e como trocá-lo por "Desconhecida";
- se o motor aceita uma imagem do mapa maior do que 8000×6800;
- como o motor troca o mapa de Faerûn pelo mapa dos Planos.
- se o mapa mostra o tempo de viagem para um lugar que ainda não pode ser visitado, ou só o nome;
- em que unidade a ligação guarda o tempo. Já lido no `worldmap.wmp` da build: são 2.577 ligações com valores inteiros pequenos, a maioria entre 0 e 8. De Athkatla (AR0020) a Trademeet (AR2000) o valor é 5. Pelo formato, isso dá 20 horas (cada unidade vale 4 horas). Falta conferir as horas na tela do jogo.
- como representar lugares que são só pintura (Thay, por exemplo) e não têm área de jogo para onde a ligação aponte.
- se o módulo consegue trocar em memória o texto de uma área do mapa, e se essa troca é gravada no save;
- se abrir as áreas da campanha fora de ordem quebra os scripts originais (capítulos do BG1/BG2, trocas de mapa do EET).
