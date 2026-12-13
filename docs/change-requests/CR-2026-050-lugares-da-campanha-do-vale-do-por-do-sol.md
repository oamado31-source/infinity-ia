# CR-2026-050: os lugares da campanha do Vale do Pôr do Sol (ADR-0146, ADR-0158)

Estado: APROVADA pelo mantenedor em 2026-12-11 ("Aprovar a CR"), com D1 a D4 na opção recomendada. Prova S3t aprovada no jogo em 2026-12-13 (`docs/evidence/S3t-2026-12-13-lugares-do-vale-do-por-do-sol.md`).

Baseline: CR-2026-049 e o main em `ca9707d` (#132).

Origem: a proposta da quest "O Posto do Manto Vermelho", aprovada em 2026-12-11 (peças 1 e 2, D1, D5 e D10). Também entra o pedido do mantenedor do mesmo dia, para que os lugares da campanha já tenham ícone no mapa.

REQ-WORLD-015/016/021; SPEC-013, SPEC-015.

## Motivo

A primeira quest da campanha do mantenedor acontece no Vale do Pôr do Sol, nos Western Heartlands, que hoje não têm nenhum lugar no nosso mapa. A quest pede:
- **três áreas nossas:**
  - o posto, cópia do Acampamento da Coalizão do SoD (`BD3000`);
  - a trilha nas colinas, cópia do Vale das Tumbas do BG1 (`BG5000`);
  - o covil, cópia de uma caverna do BG1 (`BG3601`);
- **o posto no mapa-múndi,** com rota até o resto do mapa.

Num segundo pedido, o mantenedor quer que os outros lugares da campanha já fiquem no mapa, mas inacessíveis: Asbravn, Hluthvar, Corm Orp e o Darkhold. Num terceiro (2026-12-11), entra também a Floresta Reaching, fechada.

## Mudança 1: a cópia de área aceita áreas abertas do SoD e do BG1 (`tools/windows-lab/build_area.py`, ADR-0146)

**O que já serve:**
- a cópia não renomeia o TIS, porque o WED copiado continua apontando para o TIS da sala original;
- as páginas PVRZ, que levam o nome do TIS, continuam as da build, e nada delas é copiado;
- o SoD e o BG1 estão na mesma instalação do EET (override e BIF), então valem as regras da CR-2026-032: só o override do laboratório, e nada no repositório.

**O que falta, conferido na build `cfd57019` em 2026-12-11:**

| Área | Tipo (ARE 0x48) | Minimapa (MOS) | WED e luz da noite |
|---|---|---|---|
| `BD3000`, Acampamento da Coalizão | aberta, com noite própria (`0x40`) | **não existe** | `BD3000N.WED` e `BD3000LN.BMP` existem |
| `BG5000`, Vale das Tumbas | aberta, sem noite própria | existe | não há |
| `BG3601`, caverna | subterrânea | existe | não há |

**As mudanças:**
1. **A noite própria.** Quando o ARE de origem tem a marca `0x40`, a cópia leva também o WED da noite (`<origem>N.WED` → `<nossa>N.WED`) e o mapa de luz da noite (`LN.BMP`). Sem eles, o motor procura o WED da noite da nossa área e não acha.
2. **O minimapa gerado.** Quando a build não tem o MOS da sala, a ferramenta desenha a área pelo TIS e pelas páginas PVRZ (`areas.preview.render_area`) e grava o minimapa na escala do motor (`areas.mos.build_mos`), como no porão renderizado (ADR-0150). Não vem pintura de fora.
3. **Nada mais muda na regra da cópia.** O ARE nosso continua sem criaturas, sem pontos de surgimento, sem script, sem baús e sem as passagens do jogo. As entradas das tumbas na `BG5000` ficam só na pintura.
4. **As notas do mapa** (achado da prova S3t): o ARE nosso também perde as notas do mapa da sala original. O acampamento do SoD trazia 8 notas, entre elas os nomes dos mercadores do SoD.

**Os nomes:**

| Nossa área | Origem | Papel |
|---|---|---|
| `IA0010` | `BD3000` | o Posto do Manto Vermelho |
| `IA0011` | `BG5000` | a trilha nas colinas |
| `IA0012` | `BG3601` | o covil dos ogros |

## Mudança 2: lugares novos no mapa de Faerûn (`correcoes-mapa.v1.json`, ADR-0158)

Hoje as correções do mapa só tiram, movem, ligam e retemporizam áreas que já existem no WMP. Esta CR acrescenta uma seção `add`: lugares novos, cada um com ícone e legenda pt-BR.

**O formato:**

```json
{
  "resref": "IA0010",
  "name": "Posto do Manto Vermelho",
  "x": 0, "y": 0,
  "class": "LOCALITY",
  "access": "OPEN",
  "icon_like": "BD3000",
  "links": [{"to": "BD2000", "hours": 192, "entrance_to": "ExitE", "entrance_from": "ExitN",
             "evidence": {"kind": "estimate", "source_id": "bp-bgt-painting"}}],
  "evidence": {"kind": "campaign", "source_id": "maintainer-campaign"}
}
```

- **`access`:**
  - `OPEN`: o lugar abre como as localidades de hoje;
  - `CLOSED`: o ícone aparece com a legenda, mas não se viaja até ele.
- **`resref`:** a área do lugar. Um lugar fechado ainda sem área recebe um nome nosso reservado (`IA01xx`), sem arquivos. O motor só carrega a área ao viajar, e um lugar fechado não se viaja. A prova confere que isso vale no jogo.
- **`icon_like`:** a área do mapa cujo registro o lugar copia, com o ícone e a tela de carregamento. Os vínculos dela não vêm junto.
- **A legenda** sai pelo `tlk_world_labels`, como os nomes de hoje, com o `name` do próprio lugar.
- **O estado em memória** (ADR-0159): um lugar `CLOSED` recebe só o bit de visível, com as duas legendas (o nome e "Nome (Desconhecida)"). Um `OPEN` recebe os bits das localidades.

**Os seis lugares:**

| Lugar | resref | access | Posição (x, y) | Ícone de | De onde vem |
|---|---|---|---|---|---|
| Posto do Manto Vermelho | `IA0010` | `OPEN` | 2690, 2715 | `BD3000`, o acampamento | campanha do mantenedor |
| Asbravn | `IA0101` | `CLOSED` | 2785, 2765 | `BG3300`, Beregost | FRCS 1993, Western Heartlands: cidade de feira onde a Estrada do Crepúsculo encontra a Trilha de Uldoon, ao norte de Iriaebor; sede dos Mantos Vermelhos |
| Hluthvar | `IA0102` | `CLOSED` | 2525, 2615 | `BG4800`, Nashkel | FRCS 1993: ao pé das Colinas Distantes, à vista do Darkhold |
| Corm Orp | `IA0103` | `CLOSED` | 2420, 2570 | `PF0033`, uma aldeia | FRCS 1993: na Estrada do Crepúsculo, entre Hluthvar e Hills Edge |
| Darkhold | `IA0104` | `CLOSED` | 2560, 2545 | `BD4000`, o Castelo Lança-de-dragão | FRCS 1993: num esporão da montanha do Vigia Cinzento, nas Colinas Distantes |
| Floresta Reaching | `IA0105` | `CLOSED` | 2590, 2790 | `BD7200`, a Floresta dos Wyrms | FRCS 1993, p. 97: floresta jovem e densa às margens do Chionthar, cortada pelo Rio Reaching; o Vale do Pôr do Sol fica entre ela e as Montanhas do Pôr do Sol |

**A trilha e a caverna ficam sem ícone (D2).** Elas se alcançam a pé, a partir do posto, pelas passagens da quest (ADR-0146), como os conveses da quest dos reféns.

**As posições:**
- Eu proponho cada ponto sobre a pintura do mapa, conferido nos mapas da caixa de 1993.
- Na pintura do BP-BGT, Scornubel, Berdusk e Iriaebor já aparecem, e a área dos Western Heartlands fica entre eles e os Storm Horns.
- O posto fica entre Hluthvar e Asbravn, nas colinas, como diz a carta da campanha do mantenedor.
- Você aprova por uma folha de recortes, como nos blocos dos reinos.
- **A leitura das posições** (revista pelo mantenedor em 2026-12-11, com o mapa de Faerûn; as posições finais são as que ele marcou na folha v2):
  - **A ordem, de norte a sul no mapa canônico:** Darkhold e Corm Orp, depois Hluthvar, o posto, Asbravn e Iriaebor. O Vale do Pôr do Sol fica entre a Floresta Reaching (a oeste) e as Montanhas do Pôr do Sol (a leste).
  - **Na pintura,** as montanhas estão ao norte, com as colinas amarelas ao pé delas, e a floresta grande fica ao sul das colinas. O vale vira a faixa entre as duas, que desce pelas colinas e segue pelo rio até Iriaebor.
  - **Corm Orp** fica no alto, à esquerda, e **o Darkhold** fica a leste dele, ao pé das montanhas, fora da fronteira de Cormyr pintada no mapa.
  - **Hluthvar** fica entre "The" e "Western", ao pé das colinas; **o posto**, nas colinas, sobre "Heartlands";
  - **A Floresta Reaching** é a floresta grande ao sul das colinas, e o ícone fica dentro dela, abaixo de "Heartlands";
  - **Asbravn** fica na borda leste da floresta, perto do rio que desce para Iriaebor, com as encostas a leste onde os Mantos Vermelhos patrulham.
- **As horas:** 192 h, com `kind: estimate`.
  - O pôster da caixa de 1993 não está digitalizado aqui. Por isso, a distância foi medida na própria pintura do mapa: 742 px.
  - A escala é a da âncora da calibração (PF0064 a PF0020: 384 milhas em 544 px). Dá 524 milhas, que a 0,365 h por milha fazem 191,4 h, arredondadas para 192 h.
- **As entradas:** a do posto é a `ExitN`, a única do acampamento. Na Ponte Boareskyr, quem chega do posto entra pela `ExitE`.
- Os lugares fechados não têm rota até abrirem.

## O que foi implementado

- **A cópia de área:**
  - `actions/areas.py`: `has_own_night` e `copied_files(…, source)`, que acrescenta `N.WED` e `LN.BMP` quando o ARE tem a marca `0x40`;
  - `areas/preview.py`: `render_minimap`;
  - `tools/windows-lab/build_area.py`: lê do override primeiro, depois do BIF, e desenha o minimapa que falta.
- **O teste das três cópias,** sem gravar nada (2026-12-11):
  - `BD3000 → IA0010` leva 8 arquivos, com o WED e a luz da noite, e o minimapa desenhado, de 400×300;
  - `BG5000 → IA0011` e `BG3601 → IA0012` levam 6 arquivos cada, com o minimapa da build.
- **O mapa:**
  - `geography/world_map_build.py`: `added_places`, `with_added` e a seção `add` em `build_world_map`;
  - `geography/world_state.py`: um lugar fechado recebe só o bit 1;
  - `tlk_world_labels.py`, `build_world_map.py` e `build_world_state.py` leem a seção `add`.
- **Gerado em local,** sobre o mapa-base:
  - 303 áreas, 6 a mais que o mapa instalado hoje;
  - as outras 297 áreas saem iguais às de hoje (posição, bits e legenda);
  - o posto liga à Ponte Boareskyr nos dois sentidos, em 192 h.

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Um ícone fechado com resref sem arquivo derruba o jogo | A prova clica nele. Se o motor tentar carregar, o lugar fechado recebe uma cópia mínima de área nossa |
| O minimapa gerado não bate com a área | Ele sai da mesma pintura que o jogo desenha. A prova abre o minimapa e confere a posição do grupo |
| O WED da noite aponta para o TIS da noite original | O TIS fica na build, como o do dia. A prova vê o posto de noite |
| O mapa muda de impressão digital | Os saves passam pela ferramenta da ADR-0159, como em cada versão do mapa |
| O lugar novo é cânone da campanha, não dos livros | `evidence.kind: campaign`, separado do cânone publicado |

## Testes

- **A cópia:**
  - com marca `0x40`, a cópia leva o WED e o `LN` da noite;
  - sem MOS na origem, a cópia gera um minimapa do tamanho da escala do motor;
  - o ARE nosso continua vazio.
- **O mapa:**
  - o `add` valida resref nossa, legenda, posição dentro da pintura, `access` e rotas só para lugares abertos;
  - um lugar `CLOSED` entra no WMP sem rota e sem ser alcançável;
  - os testes de hoje continuam passando.

## Aceite: prova S3t no jogo

1. As três áreas abrem: o posto de dia e de noite, a trilha e a caverna, com minimapa e com o grupo andando.
2. No mapa-múndi aparecem os seis ícones com as legendas pt-BR. Só o posto é alcançável, a partir da Ponte Boareskyr, nas horas da CR.
3. Clicar num ícone fechado não faz nada nem derruba o jogo.
4. Nada mudou fora do Vale do Pôr do Sol.

## Decisões para o mantenedor

- **D1, os nomes no mapa:**
  - [ ] Asbravn, Hluthvar, Corm Orp, Darkhold e Posto do Manto Vermelho (recomendado: os nomes dos livros, como nos reinos)
  - [ ] traduzir o Darkhold como "Forte Negro", como no cenário d20 em português
- **D2, a trilha e a caverna:**
  - [ ] sem ícone, alcançadas a pé a partir do posto (recomendado)
  - [ ] com ícone próprio no mapa
- **D3, a rota do posto:**
  - [ ] só a Ponte Boareskyr (recomendado: é a localidade aberta mais próxima)
  - [ ] a Ponte Boareskyr e o Castelo Lança-de-dragão
- **D4, como se vê um lugar fechado:**
  - [ ] o ícone com a legenda, sem rota, no mesmo estilo das localidades que o grupo ainda não descobriu (recomendado)
  - [ ] o ícone sem legenda, até a campanha revelar o nome
