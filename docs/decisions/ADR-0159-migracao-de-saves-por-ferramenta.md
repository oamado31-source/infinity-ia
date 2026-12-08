# ADR-0159 — A migração dos saves por ferramenta, e o aviso do módulo

**Estado:** APROVADA (mantenedor, 2026-12-08: "Aprovo, abrir o PR"; a decisão de fundo veio em 2026-12-07, no plano da fatia 2 da ADR-0158: "Ferramenta + aviso").
**Data:** 2026-12-07
**Relaciona-se com:** ADR-0158 (item 10 revisto; item 9 e D2 aplicados), SPEC-015, evidência S3c.

## Contexto

O item 10 da ADR-0158 diz que o módulo migra os saves anteriores à troca do mapa quando eles são carregados.

**O que a fatia 2 mostrou ao planejar:**
- Um save gravado antes da build única tem o mapa antigo do EET, com 125 áreas. O mapa da build tem 298.
- Em memória, o módulo só escreve os cinco campos provados de áreas que já existem (ADR-0158, item 9). Ele não cria as 173 áreas que faltam nem as ligações delas.
- A migração do S3C-BEREGOST, que funcionou, foi feita no arquivo: o `WORLDMAP.wmp` dentro do `BALDUR.SAV` foi trocado pelo da build, com os bits de estado de cada área copiados.
- As fatias 3 e 5 vão mudar o mapa de novo (ligações novas, correções, leste e sul). Cada save gravado antes de cada mudança vai precisar da mesma migração.

## Decisão

1. **A migração é uma ferramenta do laboratório,** rodada com o jogo fechado.
   - Ela grava uma **cópia** do save, com o mapa da build e os bits de estado (0x1, 0x2, 0x4 e 0x8) de cada área que existe nos dois mapas, ligados pela resref.
   - As áreas que só existem no mapa novo ficam como a build as traz.
   - O save original nunca é tocado.
   - Ela recusa um save que já tem o mapa da build.
2. **O módulo confere a impressão digital do mapa** ativo antes de escrever: o número de áreas e a resref e as coordenadas de cada área, como estão no arquivo de estado gerado da build.
   - Se não bater, o módulo não escreve nada nesse mapa. Ele avisa uma vez na tela e no log que o save precisa da ferramenta.
3. **Cada versão nova do mapa** (fatias 3 e 5) gera um arquivo de estado novo. Os saves anteriores passam pela mesma ferramenta.

## Relação com decisões anteriores

**ADR-0158:**
- **Item 10, revisto:** a migração ao carregar dá lugar à ferramenta com aviso.
- **Item 9, aplicado como estava:** o módulo escreve em memória só nos cinco campos. Os bits vão pela ação `AddWorldmapAreaFlag`, e cada escrita é conferida no pedido seguinte.
- O resto continua.

## Consequências

- **Saves antigos:** abrir um save antigo sem migrar mostra o aviso e o mapa como o save o guardou, com as cidades no mar.
- **Saves:** continuam fora do repositório. A ferramenta move os bytes pela VM e pela pasta local `~/.infinity-ai/`.
- **Testes:**
  - a migração e o formato do save são testados com arquivos sintéticos;
  - o aviso e a recusa de escrever são testados no motor falso, em Lua.
