# ADR-0161 — Áreas exteriores novas por recortes da build

**Estado:** APROVADA (mantenedor, 2026-12-19: "Aprovar a ADR-0161", D1 a D4 na opção recomendada).

**Relaciona-se com:** SPEC-014, ADR-0149 (os arquivos de uma área nova), ADR-0150 e ADR-0151 (área renderizada no Blender), SPEC-019 (o subagente `quest-construtor`, REQ-QORCH-014), CR-2026-030 (dados do jogo fora do repositório).

**Gate:** etapa 1, laboratório, single player, save descartável.

## Contexto

O mantenedor pediu um jeito de criar áreas novas "como o Aurora do Neverwinter", aproveitando o que já existe no jogo, para quando nenhuma área da build serve ao lugar da quest. O primeiro caso é Hluthvar (quest 3 do Vale do Pôr do Sol): Candelária é a que mais se parece com o livro, mas é a abertura do BG1 e reconhecível demais.

**Por que o BG não é o Aurora:**
- o Neverwinter monta áreas com peças 3D encaixáveis;
- no BG, cada área é **um desenho único**, pré-renderizado e cortado em ladrilhos de 64 px. Os ladrilhos de uma área não casam com os de outra.

**O que dá para aproveitar:** o desenho de cada área como um todo. As áreas do BG1 e do BG2 usam a mesma câmera e uma luz parecida, então um prédio recortado de uma vila cabe ao lado de uma muralha recortada de outra área, se o chão em volta for costurado.

## Alternativas consideradas

- **A — Recortes da build:** escolhida. Dá a cara do BG de verdade e é rápida de compor e de mudar.
  - **Contra:** as emendas no chão podem aparecer, e não dá para espelhar, porque a luz vem sempre do mesmo lado.
- **B — Render no Blender com peças de cidade novas** (o caminho das ADR-0150/0151):
  - nada fica reconhecível;
  - mas é uma biblioteca grande de peças, e árvores e grama feitas só por script dificilmente ficam com a cara do BG;
  - continua valendo para os interiores e para o que a build não tem.
- **C — Híbrido** (o chão e a muralha no Blender, os prédios recortados): junta dois estilos de luz e é o mais trabalhoso de alinhar.

## Decisão

1. **D1 — Recortes da build como método principal dos exteriores,** com o render (B) onde faltar peça. Começa por uma prévia piloto, para o mantenedor julgar as emendas; se não ficarem boas, troca-se para B com a decisão dele.
2. **A receita do tipo `collage`** (`knowledge/areas/area-recipe.v1.schema.json`):
   - `picture: {kind: collage, base: {source, rect}, pieces: [{id, source, rect, at, feather?, mask?, walls?, wall_slack?, colour?, ground_match?, rough?, sharpen?, solid?}]}`;
   - **guarda só o nome da área de origem e os retângulos,** nunca pixels, e pode ir para o repositório como as outras receitas.
3. **Como se compõe** (`src/infinity_ai/areas/collage.py`):
   - **a base** é chão de uma área: um retângulo repetido ou, de preferência, vários do mesmo tamanho sorteados com uma semente (`rects`, `seed`), cada linha deslocada meio bloco e as costuras fundidas numa faixa (`feather`), para a repetição não aparecer em grade. Com `scatter`, as linhas se deslocam ao acaso e mais blocos, esmaecidos em elipse, caem em lugares sorteados por cima, para os tufos de um retângulo pequeno não se alinharem em fileiras;
   - **cada recorte** é copiado em `at`, por cima do que está embaixo, na ordem da receita;
     - a borda se funde com o chão numa faixa de `feather` px, de 0 a 96, menos o lado que cai na borda da própria área. Num recorte sem `mask`, a faixa pode ser uma por lado (`[esquerda, topo, direita, base]`): um lado encostado num muro fica duro, e o lado aberto para o campo esmaece;
     - um `mask` opcional, um polígono nos pixels do próprio recorte, dá a forma;
     - **a cor** (`colour`) leva o recorte à luz da base. Com `auto`, cada canal é escalado (de 0,7 a 1,4) para o chão em volta do recorte ter a média do que está embaixo. O chão em volta é a faixa esmaecida, o que o `mask` deixa de fora ou, num recorte duro, uma faixa de 16 px. A alternativa é um `{gain, offset}` explícito. A ferramenta imprime o ganho aplicado, para o construtor fixar à mão o que o automático errar. Num recorte com `mask`, o `auto` mede só o chão que o `mask` deixa de fora, nunca o prédio;
     - **o casamento do chão** (`ground_match`, só com `mask`) tira o halo. Na faixa de até `ground_match` px da borda do `mask`, cada pixel vira o chão que está embaixo, com o detalhe do próprio recorte atenuado pela razão entre os contrastes por cima. O efeito é inteiro nos dois primeiros terços e volta ao recorte no último, para não deixar linha. A faixa fica com as pedras e os tufos da base. Os mapas não mudam. A profundidade boa é a folga do `mask` em volta do prédio, mais uns 8 px;
     - **a borda irregular** (`rough`, num recorte ou na base) troca a fusão larga por uma borda estreita. O recorte acaba onde o esmaecimento linear encontra um ruído suave, numa faixa de `rough` px em vez do `feather` inteiro. Uma fusão larga é média de duas texturas e parece borrada; a borda irregular deixa os dois lados com o contraste cheio e corre como mancha de chão. Os mapas continuam seguindo o esmaecimento linear;
     - **as partes sólidas** (`solid`, polígonos nos pixels do recorte) nunca esmaecem nem entram no casamento do chão. Só o chão em volta se funde. A borda de um polígono sólido precisa ficar no contorno do objeto ou dentro da parte opaca do recorte; se atravessar o chão, vira um corte reto;
     - **a nitidez** (`sharpen`, num recorte ou na base) é uma máscara de nitidez para uma origem renderizada mais macia que as outras;
   - **os mapas de busca, de altura e de luz:** cada célula em que o recorte está quase opaco (230 de 255 ou mais) leva o valor da origem. Um prédio continua bloqueando, a soleira continua chão, e a borda esmaecida não traz obstáculo invisível;
   - **as paredes da origem** que caem inteiras dentro do recorte (e do `mask`, com uma folga de `wall_slack` px, 16 por padrão) vão junto, deslocadas. Quem passa atrás do prédio some. As que a borda corta ficam de fora, com o aviso `WALL_CUT` e a caixa de cada uma na origem;
   - **o alinhamento:** retângulos, posições e a própria área ficam na grade do mapa de busca (16 × 12 px; a altura em tiles, múltipla de 3), então as células de um recorte batem exatamente com as da origem. Fora da grade é recusado (`OFF_GRID`, `AREA_GRID`);
   - **nada é espelhado.**
4. **No laboratório:**
   - `build_new_area.py` lê as áreas de origem na VM, compõe os recortes e confere a área;
   - grava as prévias (`picture.png` e `picture-mapa.png`, com o mapa de busca e as paredes marcados) em `~/.infinity-ai/areas/<ÁREA>/`;
   - o manifesto guarda o `sha256` do ARE, do WED e dos mapas de cada origem;
   - cada origem lida fica num cache local (`~/.infinity-ai/cache/collage-sources/`), com a chave no hash desses arquivos pequenos; a montagem seguinte lê por SSH só eles (`--refresh` relê tudo).

   O desenho composto é dado do jogo: vive só em `~/.infinity-ai` e no override da VM (CR-2026-030).
5. **A noite:** cada recorte deve vir da versão noturna da origem. A primeira versão compõe só o dia. A noite entra quando uma quest pedir um exterior noturno feito por recortes, com a mesma receita.
6. **D2 — Prédios muito conhecidos** (o Palácio Ducal, o templo de Candelária, a Torre de Ulcaster) ficam de fora dos recortes. Servem prédios comuns de vilas e cidades.
7. **D3 — O recorte de Hluthvar:** uma área só, com o mercado no centro, a fachada da Casa do Guardião ao norte, o Olho Vigilante ao sul, os estábulos do Trist e um trecho da muralha com o portão por onde o grupo chega.
8. **D4 — Mapas de referência** (oficiais ou de fãs) dão só a planta. Nenhum pixel deles entra na área, e eles ficam locais (REQ-QORCH-014). O mapa de Hluthvar que o mantenedor achou, sem origem nem licença claras, fica local:
   - **bate com o livro em:** a cidade em roda e os três portões;
   - **diverge em:** o forte murado ao sul. O livro põe o templo ao norte do mercado, e aí vale o livro.

## Consequências

- O subagente `quest-construtor` (SPEC-019) usa esta receita quando o `quest-areas` disser "sem área adequada".
- Um exterior novo fica pronto em minutos de composição, em vez de dias de peças no Blender; o trabalho vai para a escolha dos recortes e das costuras.
- Quem conhece bem o BG pode reconhecer um prédio. A D2 reduz isso, mas não zera.

## Prévia piloto (2026-12-19)

O `quest-construtor` montou a IA0190 (30 × 24 tiles) com a muralha e o portão do Forte Ilkard (NW3100) e casas dos Subúrbios (NW4000), do NWNforBG; a BG1 não tem muralha vista de fora com portão aberto longe de um prédio famoso. As emendas do topo do muro e das casas ficaram aceitáveis; a grama repetida em grade não. O mantenedor mandou seguir com os recortes ("Sim, siga com recortes"), e a ferramenta ganhou a base sorteada, a borda da área sem esmaecer, o limiar de opacidade dos mapas, a folga das paredes, os mapas de altura e de luz da origem e o cache local.

## Segunda rodada (2026-12-19)

A cidade inteira (IA0102, 60 × 45 tiles) passou no verificador, mas leu como colcha de retalhos. Cada casa ficou num retângulo de chão mais verde que a grama seca da base, porque as áreas de origem têm luz e cor diferentes. O mantenedor escolheu ajustar a cor e fazer uma segunda rodada ("Ajuste de cor e 2ª rodada"), e a ferramenta ganhou a cor por recorte (`colour`) e o esmaecimento por lado. A segunda rodada tirou a emenda da muralha e o corte do lado de fora, mas cada casa ainda tinha um anel de chão da origem, mais claro. O `auto` errava quando a borda era pedra ou caía dentro do prédio. O mantenedor pediu uma terceira rodada contra os halos ("3ª rodada nos halos"), A primeira tentativa foi uma chave de cor, que deixaria transparente o que parecesse o chão da origem. Não serve: o chão dessas áreas tem desvio médio de cerca de 90 (soma dos três canais), tanto quanto a distância até um telhado. Medindo o anel contra a base embaixo, a média quase bate; o que difere é o contraste. O desvio do chão da origem fica perto de 45, e o da grama seca da base perto de 8. A ferramenta ganhou então o casamento do chão (média e contraste na faixa) e o `auto` medido fora do `mask`. Na IA0102 v3, os anéis das casas do norte, do Olho Vigilante e da casa leste sumiram. No mercado e na torre o casamento piorou: eles viram adesivos de borda lisa, e ficaram sem ele.

Em tamanho real, a base apareceu como o novo limite. Os blocos de 320 × 156 px se sobrepunham em 96 px, então quase todo o chão era média de duas texturas, e ficava borrado. Com menos fusão, os blocos apareciam em grade, porque cada retângulo tinha uma mancha escura. O mantenedor pediu para refazer a base ("Refazer a base"). Ela passou a usar cinco retângulos de 288 × 144 px escolhidos pela menor mancha e pela cor mais próxima, com fusão de 32 px e 260 blocos espalhados (`scatter`). Com uma base texturizada, a faixa casada ficava lisa demais em volta das casas. Por isso o casamento passou a reaproveitar a textura da base embaixo.

## Teste no jogo da v5 (2026-12-20)

Com a v5 instalada no laboratório e o grupo levado ao portão pelo atalho de laboratório, o mantenedor achou o resultado geral muito bom, com três ressalvas: trechos borrados nas junções, um canhão numa torre e um pedaço de muralha que parecia solto junto de uma casa. Medida a nitidez das origens (média do módulo do laplaciano da luminância), o NW4000 (casas e ruas) dá cerca de 45, e o NW3000 e o NW3100 (base, mercado, fortaleza, muralha) dão de 11 a 16. Em volta de cada casa, o chão nítido se fundia num chão macio. As fusões largas pioravam isso: numa rua de 96 px, com 40 px de fusão em cima e embaixo, só 16 linhas ficavam inteiras. Trocar a base pelo chão do NW4000 deixou o chão nítido, mas verde e com repetição em diagonal; a nitidez sozinha ajudou pouco. A ferramenta ganhou então a borda irregular (`rough`) e a nitidez (`sharpen`). O canhão era a torre tirada do NW3000: armas de pólvora existem nos Reinos depois de 1359 DR, mas são raras, caras e quase só dos sacerdotes de Gond em Lantan, e um canhão numa vila de fronteira perto de Darkhold é improvável. A torre saiu. A "muralha solta" era o alto de uma torre da muralha leste, coberta pela casa leste; a casa subiu 120 px. O mantenedor aprovou a v6 ("Sim, monte a v6").

## Teste no jogo da v6 (2026-12-20)

O mantenedor aprovou o trabalho em geral e apontou só as emendas, olhando com zoom. Partes de árvores e de uma torre ficavam translúcidas: o casamento do chão mexia em tudo o que estava a até `ground_match` px da borda do `mask`, inclusive prédio e árvore. Isso virou `solid`. Manchas de lama e de terra terminavam em linha reta ou em degrau. A borda irregular corria só dentro da faixa de fusão (32 px na base), o ruído era guardado a cada 4 px sem interpolação, e as pontas das ruas e do mercado eram cortes verticais. O ruído passou a ser interpolado e mais largo que alto (as manchas do chão correm na horizontal), a fusão da base subiu para 72 px, e as pontas das ruas e do mercado ganharam `mask` afinando. O mantenedor pediu bordas irregulares, mais horizontais que verticais, que afinem até sumir em vez de cortar. Os recortes azulados no alto da muralha eram barracas que, na área de origem, ficam logo atrás das ameias; a muralha agora é cortada nas ameias, com a torre do canto contornada.

## Teste no jogo da v7 (2026-12-20)

O mantenedor ainda viu emendas. Um quadrado de chão aparecia acima de cada torre do portão, porque a parte sólida da muralha era um retângulo e não seguia a coroa das torres. A estalagem trazia da área de origem as sombras de rochas que não estão na vila. Um barril do mercado e a placa de uma casa ficavam na faixa de fusão e pareciam enterrados ou apagados. Pedras azuladas ao lado de uma casa entravam cortadas. A v8 contorna as coroas e as ameias, estreita as máscaras até a parede das casas e põe partes sólidas no palco, no barril e na placa. O mantenedor também viu uma linha vertical em x = 3072, a divisa entre duas páginas PVRZ: um bloco de 16 ladrilhos enche a página de 1024 px e não deixa margem, e o motor, ao ampliar, mistura a borda com o outro lado da página. Os blocos passaram a ter 15 ladrilhos, e a margem da página guarda os pixels seguintes da figura (`areas/tis.py`).

## Teste no jogo da v8 (2026-12-20)

Restavam objetos que a borda do recorte ou da própria área de origem cortava: o telhado da banca do mercado passava da borda direita do recorte, as raízes da árvore seca passavam da borda de baixo, as chaminés perdiam a tampa num polígono retangular, e a torre da muralha leste fica na borda esquerda da área de origem, de onde só sai inteira a metade direita. A v9 aumenta os recortes até o fim desses objetos, desenha as partes sólidas pelo contorno deles e, na junção dos dois trechos da muralha leste, põe a torre do portão da mesma muralha da área de origem, inteira, por cima da meia torre. Regra aprendida: antes de cortar, conferir se o objeto termina dentro da área de origem; se não terminar, trocar o objeto, não remendar.

## Aprovação no jogo (2026-12-20)

O mantenedor aprovou a v9 no jogo, com uma única ressalva: a trapeira da banca do mercado ainda saía cortada, com calçamento ao lado. A v10 desenha a parte sólida pelo telhado da trapeira e leva a borda de cima do recorte do mercado até a cumeeira. O mantenedor aprovou a v10 no jogo em 2026-12-20.

## Evidências, riscos e hipóteses não verificadas

- **Testes sintéticos** (`tests/test_area_collage.py`):
  - o recorte duro sai idêntico à origem;
  - a base se repete;
  - as paredes se deslocam;
  - as paredes cortadas são contadas;
  - a costura fica na faixa;
  - o `mask` preserva o chão fora dele;
  - fora da grade e fora da borda são recusados;
  - a base sorteada repete com a mesma semente e muda com outra;
  - o lado na borda da área não esmaece, a borda esmaecida não traz obstáculo;
  - a folga das paredes, os mapas de altura e de luz e o cache;
  - o esmaecimento por lado;
  - a cor automática (limitada) e a explícita, que não mexem nos mapas;
  - o casamento do chão leva o anel à média e ao contraste de baixo e reaproveita a textura de baixo, deixa o prédio fundo e os mapas, e exige `mask`;
  - o espalhamento da base é determinístico pela semente e não muda os mapas;
  - a área composta passa no verificador.
- **Hipótese:** as emendas no chão ficam aceitáveis com uma faixa de 16 a 48 px. Isso se confere na prévia piloto.
- **Risco:** luzes diferentes entre áreas do BG1 e do BG2 podem destoar. Para evitar, recortes da mesma família de áreas.
