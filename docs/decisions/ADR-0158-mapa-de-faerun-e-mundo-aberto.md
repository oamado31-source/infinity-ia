# ADR-0158 — O mapa do BP-BGT como mapa de Faerûn, e o mundo aberto

**Estado:** APROVADA (mantenedor, 2026-12-07: "Aprovar como proposta", D1 a D6 na opção recomendada).
**Data:** 2026-12-07
**Relaciona-se com:** SPEC-015, ADR-0156 (substituída em parte, ver §Relação), ADR-0157 (revista em parte, ver §Relação), ADR-0146, análise `docs/gamedata/atlas-mapa-bpbgt-analise.md` (decisões do mantenedor, seção 6), evidências S3b e S3c.

## Contexto

**A build única (S3b) trouxe o mapa do BP-BGT-Worldmap.** Ele junta num só `worldmap.wmp` 298 áreas: a Costa da Espada, Amn, o Tethyr, o Norte, Neverwinter e o Vale do Vento Gélido.

**A análise do mapa** (2026-12-07) concluiu três coisas:
- a forma segue o cânone anterior à Praga Mágica;
- a escala não é uniforme;
- dois pontos estão errados: PF0062, um Neverwinter duplicado, e PF0025, as Docas de Targos, posta perto de Luskan.

**O mantenedor decidiu** usar esse mapa como o mapa de Faerûn do Infinity AI e abrir o mundo (análise, seção 6, decisões 1 a 7).

**O teste único (S3c) provou no jogo:**
- Os cinco lugares do teste carregam e aparecem no lugar certo.
- O motor soma o tempo ligação por ligação, a 4 h por unidade. De Beregost às Montanhas Fronteiriças foram 80 h.
- Só aparecem horas para áreas com a marca de visitável. As outras mostram só "Unreachable".
- "Unreachable" e "Hours:" vêm do `dialog.tlk`, por strref. A tela do mapa é o controle nativo `worldmap`.
- Estes campos de `CWorldMapArea` aceitam escrita em memória: `m_strLabel`, `m_strAreaName`, `m_mapLocationX`, `m_mapLocationY` e `m_dwFlags`. A troca vai para o save.
- Cada save guarda o próprio `WORLDMAP.wmp`. Um save anterior à troca do mapa desenha as coordenadas antigas sobre a imagem nova.
- Abrir caminhos fora da ordem da campanha dispara eventos dela. Ao passar pela saída do Subterrâneo (AR2500), o encontro forçado AR2601, com probabilidade de 101%, disparou num save do BG1.
- Easthaven e Neverwinter não têm ligação com o resto do mapa.

## Decisão

Os itens 1 a 7 são as decisões do mantenedor (análise, seção 6), aqui formalizadas. Os itens 8 a 10 vêm da S3c.

1. **O mapa do BP-BGT é o mapa de Faerûn e o mapa-múndi.** Não haverá mapa desenhado do zero.
   - Corrigimos o que está errado, a começar por PF0062 e PF0025.
   - Completamos o leste e o extremo sul no mesmo estilo, como se o mesmo mapa fosse terminado.
2. **Uma camada acima: o mapa dos Planos,** com arte própria. A passagem entre os dois mapas usa a troca de mapa do jogo (`SetWorldmap`), já provada na S2x.
3. **Uso pessoal e sem fins comerciais.**
   - A arte, original ou editada, fica fora do repositório público, como manda a regra de dados de jogo (REQ-CANON-004, CR-2026-030).
   - No repositório entram só as instruções e os scripts que aplicam as edições.
4. **Todas as regiões coloridas.**
   - O estado de cada lugar aparece no próprio texto da localidade. Enquanto o grupo não conhece o lugar, aparece "Desconhecida", com uma legenda no mapa explicando o termo.
   - O grupo descobre o lugar por missão, conversa, pesquisa ou visita, pela regra de conhecimento do grupo.
5. **Horas para todas as localidades.**
   - As ligações novas têm horas tiradas das milhas canônicas. O ritmo é calibrado com ligações do próprio jogo cujas milhas o cânone dá.
   - As horas que o BP-BGT já define continuam, com uma exceção: as ligações que o cânone mostrar muito erradas viram CR. É o caso dos Portões de Athkatla às Montanhas Fronteiriças, 32 h para atravessar o Tethyr.
6. **Mundo aberto.**
   - As localidades de terra ficam alcançáveis desde o início, e todas as áreas de terra ganham a marca de visitáveis (bit 4).
   - Localidades do outro lado do mar exigem uma travessia num porto.
   - "Desconhecida" é estado de conhecimento, não de acesso.
7. **Dois tipos de área.**
   - **Localidades:** sempre alcançáveis.
   - **Lugares de quest:** inacessíveis até uma quest abrir o lugar. Várias quests podem abrir o mesmo lugar.
   - Cada área recebe uma classificação curada pelo mantenedor: localidade, lugar de quest ou travessia por mar.
   - Abrir um lugar a partir de uma quest nossa é uma escrita no jogo e passa pelo gateway da P3.
8. **O caminho da viagem nunca atravessa um lugar de quest fechado.**
   - O motor só traça caminhos por áreas visitáveis. Um lugar de quest só ganha o bit 4 quando é aberto, e nunca para servir de passagem.
   - As ligações com encontro de probabilidade 100% ou mais são eventos de história. Elas entram na classificação de cada área, e as áreas nas pontas dessas ligações começam como lugares de quest até a curadoria dizer o contrário.
9. **O módulo do atlas passa a escrever no mapa em memória.** Isso revê a ADR-0157, decisão 5.
   - Escreve só os cinco campos provados: `m_strLabel`, `m_strAreaName`, `m_mapLocationX`, `m_mapLocationY` e `m_dwFlags`.
   - Os bits de `m_dwFlags` passam pela ação do jogo `AddWorldmapAreaFlag` sempre que ela servir.
   - Toda escrita é idempotente: aplicar de novo não muda nada. E cada uma é conferida por uma leitura no pedido seguinte, porque as ações do jogo só aparecem depois.
10. **Saves anteriores à troca do mapa são migrados ao carregar.**
    - O módulo reconhece o mapa antigo pelo número de áreas e pelas coordenadas.
    - Ele passa os bits de estado de cada área para a mesma área do mapa novo, como foi feito à mão no S3C-BEREGOST.
    - Sem a migração, as cidades caem no mar.

## Decisões D1 a D6

Aprovadas na opção recomendada, a (a) de cada uma. As alternativas ficam registradas.

- **D1: onde ficam as correções estruturais.**
  - **(a) Recomendado: num `worldmap.wmp` gerado por script na instalação.** Isso cobre coordenadas, legendas de base, ligações novas e áreas novas. O módulo fica só com o estado (conhecida ou "Desconhecida", aberto ou fechado), escrito em memória. As ligações não têm campo gravável provado, então só podem nascer no arquivo.
  - (b) Tudo em memória, a cada carga: não cobre ligações nem áreas novas.
- **D2: o texto "Desconhecida".**
  - **(a) Recomendado: duas strings nossas por localidade**, criadas na instalação: o nome, e o nome com "Desconhecida". O módulo troca `m_strLabel` entre as duas. A strref 5684 ("Unreachable") passa a "Inacessível", para os lugares de quest fechados, e "Hours:" passa a "Horas:".
  - (b) Trocar só a 5684 por "Desconhecida": perde a diferença entre lugar desconhecido e lugar fechado.
- **D3: os pergaminhos com nomes pintados na imagem.** Hoje a legenda do motor fica por cima deles.
  - **(a) Recomendado: na imagem retocada, apagar os pergaminhos das localidades que têm ícone.** O nome fica por conta do motor, em pt-BR e com o estado. Os pergaminhos ficam só nos lugares que são só pintura, como Esmeltaran e Murann.
  - (b) Manter os pergaminhos e deixar a legenda nativa vazia: perde o estado e as horas.
- **D4: os quadros de detalhe das cidades** (Athkatla, Baldur's Gate, Waterdeep, com os distritos dentro e uma linha até o ponto real).
  - **(a) Recomendado: manter.** É o estilo do mapa, e os distritos não cabem no ponto real.
  - (b) Levar os distritos para o ponto real.
- **D5: as ligações de Easthaven e de Neverwinter.**
  - **(a) Recomendado: na fatia das ligações novas (D1),** com horas por milhas canônicas: Neverwinter pela Estrada Alta (High Road) até Águas Profundas e a Costa da Espada; Easthaven pela rota de caravanas que atravessa a Espinha do Mundo até Luskan. Os dois traçados ainda precisam de curadoria com fonte.
  - Até lá, as duas continuam ilhas, e o atalho continua só de laboratório (ADR-0146).
- **D6: o botão "Mapa-múndi" e a tela própria `INFAI_MUNDI`** da ADR-0156.
  - **(a) Recomendado: aposentar a tela de regiões coloridas ou cinza.** O botão passa a abrir o mapa dos Planos quando ele existir.
  - (b) Manter a tela como índice de regiões.

## Provas que ainda faltam (antes da fatia correspondente)

- **Se o motor aceita uma imagem maior que a atual,** para completar o leste e o sul. Se não aceitar, a alternativa é redesenhar na mesma área, com escala menor.
- **A troca para o mapa dos Planos,** com um WMP de teste.
- **As trocas de capítulo do EET** com o mundo aberto. Só o encontro AR2601 foi provado.
- **A correção de coordenadas em memória vista na tela,** em PF0062 e PF0025.

## Relação com decisões anteriores

**ADR-0156** continua como registro histórico (append-only).
- **Substituídos:**
  - a decisão 1 (três camadas), para o que o mapa do BP-BGT cobre: ele junta o mapa da região e o mapa-múndi;
  - a decisão 2 (regiões cinza);
  - a decisão 3 (o mapa da região mostra só o que a campanha revelou), substituída pelo mundo aberto;
  - a decisão 5 (arte própria ou licenciada), substituída pelo item 3;
  - a decisão 6 (a tela própria como centro do atlas).
- **Continua:** o mapa da área (camada 1) segue como é.

**ADR-0157** continua para a troca entre mapas diferentes, como os Planos e o `WORLDM25`.
- **Revistos:**
  - a decisão 5 ("nenhuma escrita no motor"), pelo item 9;
  - as decisões 1 e 4, para o que fica num mapa só: dentro do mapa de Faerûn não há passagem pela Torre do Vigia, e o próprio jogo viaja e soma as horas.

**ADR-0146** continua inteira: `LeaveAreaLUA` só de ou para uma área nossa. Os atalhos da S3c foram só de laboratório.

**Estado do atlas (P4.2):** os estados PLANNED e ACTIVE continuam úteis como homologação técnica das áreas. Deixam de pintar o mapa.

## Consequências

- **Curadoria nova, do mantenedor:**
  - a classificação das 298 áreas (localidade, lugar de quest ou travessia);
  - as quests que abrem cada lugar de quest;
  - as milhas das ligações novas.
- **Fatias, em ordem:**
  1. classificação e catálogo dos encontros forçados;
  2. migração dos saves e estado em memória (itens 9 e 10, D2);
  3. WMP gerado com correções e ligações (D1, D5);
  4. retoque da imagem (D3), fora do repositório;
  5. leste e sul;
  6. Planos.
- **Testes:**
  - um teste estático limita as escritas do módulo aos cinco campos do item 9;
  - a migração e a troca de legenda são simuladas com o motor falso, em Lua.
- **Multiplayer:** continua fora (ADR-0113).
