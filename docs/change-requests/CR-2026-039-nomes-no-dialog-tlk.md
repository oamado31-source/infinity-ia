# CR-2026-039 — Os nomes das nossas pessoas no `dialog.tlk` do laboratório

**Estado:** APROVADA (mantenedor, 2026-11-29: "Só essas 4 pessoas e só pt_BR", D1 e D2 na opção recomendada).

**Origem:** o teste da quest dos reféns.
- No balão que aparece ao passar o mouse, Doran era "Comerciante", Tobin "Pescador" e Saelra "Pirata".
- O nome de uma criatura é uma frase do `dialog.tlk`, e o jogo não tinha nenhuma com esses nomes.

**Relaciona-se com:** ADR-0136 e ADR-0137 (nossas criaturas e fichas), CR-2026-030 (dados do jogo fora do repositório), CR-2026-032 (recursos só no laboratório), ADR-0152 (o `display_name` das curadorias).

## Mudança

1. **`src/infinity_ai/gamedata/tlk.py`:**
   - acrescenta frases a um TLK V1, como fazem os mods;
   - as entradas novas vão no fim da tabela e os textos no fim dos dados;
   - toda frase do jogo continua byte a byte igual, porque os offsets são relativos aos dados;
   - um texto que já existe é reaproveitado, então rodar duas vezes não acrescenta nada.
2. **`tools/windows-lab/tlk_names.py`**, sempre com o jogo fechado:
   - lê o `display_name` das nossas pessoas (D1: Doran Vell, Tobin, Saelra Maré-Rubra, Ilvara Argrim);
   - guarda uma vez a cópia `dialog.tlk.infai-orig` na VM;
   - acrescenta os nomes no próprio Windows, só no `pt_BR` (D2);
   - lê o resultado em memória e confere byte a byte com a função testada;
   - grava os strrefs num registro local (`~/.infinity-ai/templates/tlk-names.json`).
   - `--revert` devolve o original, conferido pelo hash.
3. **As fichas** de Doran, Tobin, Saelra e Ilvara passam a ter esses nomes. O `build_templates.py` acha o texto exato no `dialog.tlk`, e as criaturas são refeitas.

**O que não muda:**
- nenhuma frase do jogo é alterada ou apagada;
- o `dialog.tlk` e a cópia ficam só na VM, e o registro só no Mac, ambos fora do repositório;
- piratas, marinheiros e o efreeti continuam com os nomes genéricos do jogo.

## Riscos

- **Um patch ou reinstalação do jogo** sobrescreve o `dialog.tlk`, e os nomes somem até rodar a ferramenta de novo.
- **Um mod que acrescente frases depois** não invalida os nossos strrefs: nada é apagado do meio do arquivo.

**No laboratório (2026-11-29), um efeito a mais:**
- **A impressão da instalação mudou:** ela inclui os arquivos do jogo, e o `dialog.tlk` mudou (`install-c05b…` → `install-d476…`).
- **Os caches locais conferem a impressão e seriam recusados:** a enciclopédia, o conhecimento, os recursos, o registro das criaturas e o catálogo de quests.
- **Eles foram migrados:** cópia das pastas, só com o campo da impressão trocado, e o registro das criaturas mesclado com as 4 refeitas.
- **Por que vale:** os nomes entraram no fim, e nenhuma frase do jogo mudou de número, então o conteúdo derivado continua o mesmo.
- **As pastas antigas e uma cópia do catálogo ficaram intactas,** para o rollback.
- O serviço subiu com tudo carregado: 309 habitantes, 34 identidades e as 18 criaturas.

## Verificação

- **`tests/test_tlk_names.py`:**
  - os nomes entram no fim, e as frases antigas continuam idênticas;
  - o texto existente é reaproveitado, e rodar duas vezes não duplica;
  - um arquivo que não é TLK, ou com tabela inconsistente, é recusado.
- **No jogo:** o balão e o registro de combate mostram "Doran Vell", "Tobin", "Saelra Maré-Rubra" e "Ilvara Argrim".

## Rollback

`tlk_names.py --revert` devolve o original, e a impressão volta à antiga (`install-c05b…`, com as pastas intactas). Depois, refazer as quatro criaturas com os nomes genéricos e reverter o PR.
