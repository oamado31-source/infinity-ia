# WMP V1.0 — leitura somente de metadados do mapa-múndi

**Escopo:** P1 da SPEC-015.  
**Implementação:** `src/infinity_ai/gamedata/formats.py::parse_wmp`.  
**Estado:** parser sintético ampliado; inspeção de WMP real da instalação ainda pendente.  
**Política:** leitura somente; não existe writer e nenhum recurso de jogo é alterado.

## 1. Formato e versão

O arquivo usa a assinatura de oito bytes `WMAPV1.0`. O parser aceita somente WMP V1.0 e rejeita outras versões. Os registros têm tamanho fixo:

| Registro | Tamanho |
|---|---:|
| Header | `0x10` |
| Worldmap entry | `0xB8` |
| Area entry | `0xF0` |
| Area link entry | `0xD8` (216 bytes) |

Referência estrutural: [IESDP — WMAP file format](https://gibberlings3.github.io/iesdp/file_formats/ie_formats/wmap_v1.htm). A documentação cobre BG1, BG2, PST, IWD, IWD2 e BGEE; particularidades de engine/expansão devem ser tratadas por evidência.

## 2. Header

| Offset | Tipo | Campo |
|---|---|---|
| `0x00` | 8 bytes | assinatura/versão `WMAPV1.0` |
| `0x08` | u32 LE | quantidade de mapas |
| `0x0C` | u32 LE | offset da tabela de mapas |

## 3. Worldmap entry (`0xB8`)

| Offset | Tipo | Campo exposto |
|---|---|---|
| `0x00` | resref[8] | imagem de fundo MOS |
| `0x08` | u32 LE | largura |
| `0x0C` | u32 LE | altura |
| `0x10` | u32 LE | número do mapa |
| `0x14` | u32 LE | strref do nome do mapa |
| `0x18` | u32 LE | X inicial do centro |
| `0x1C` | u32 LE | Y inicial do centro |
| `0x20` | u32 LE | quantidade de áreas |
| `0x24` | u32 LE | offset da tabela de áreas |
| `0x28` | u32 LE | offset da tabela de links |
| `0x2C` | u32 LE | quantidade de links |
| `0x30` | resref[8] | BAM dos ícones |
| `0x38` | u32 LE | flags de mapa BGEE (bit 0: ícones coloridos; bit 1: ignorar paleta) |
| `0x3C` | 124 bytes | reservado/não interpretado |

No modelo Python, esses campos aparecem em `WorldMap`. O campo `name_strref` continua sendo resolvido separadamente via TLK, como no inventário atual.

## 4. Area entry (`0xF0`)

| Offset | Tipo | Campo exposto |
|---|---|---|
| `0x00` | resref[8] | resref da área |
| `0x08` | resref[8] | nome curto |
| `0x10` | char[32] | nome longo |
| `0x30` | u32 LE | flags: visível, visível de área adjacente, alcançável, visitada (bits 0–3) |
| `0x34` | u32 LE | sequência do ícone no BAM |
| `0x38` | u32 LE | coordenada X no mapa |
| `0x3C` | u32 LE | coordenada Y no mapa |
| `0x40` | u32 LE | strref da legenda/caption |
| `0x44` | u32 LE | strref do tooltip |
| `0x48` | resref[8] | MOS da tela de carregamento |
| `0x50` / `0x54` | u32 LE / u32 LE | índice inicial / quantidade de links ao norte |
| `0x58` / `0x5C` | u32 LE / u32 LE | índice inicial / quantidade de links a oeste |
| `0x60` / `0x64` | u32 LE / u32 LE | índice inicial / quantidade de links ao sul |
| `0x68` / `0x6C` | u32 LE / u32 LE | índice inicial / quantidade de links a leste |
| `0x70` | 128 bytes | reservado/não interpretado |

O modelo `WorldMapArea` preserva os quatro campos usados anteriormente pelo inventário (`resref`, `caption_strref`, `tooltip_strref`, `flags`) e adiciona os metadados cartográficos e os quatro intervalos direcionais de links.

**Importante:** X/Y são posições em pixels no mapa MOS associado àquela entrada WMP. Não são coordenadas de latitude/longitude, coordenadas de Faerûn, nem prova de uma projeção cartográfica. O atlas deverá manter coordenadas geográficas separadas e com proveniência própria.

## 5. Area link entry (`0xD8`)

| Offset | Tipo | Campo exposto |
|---|---|---|
| `0x00` | u32 LE | índice da área de destino na tabela daquele mapa |
| `0x04` | char[32] | nome do ponto de entrada no destino |
| `0x24` | u32 LE | valor bruto de travel time / 4 |
| `0x28` | u32 LE | localização padrão de entrada (flags 0x01 norte, 0x02 leste, 0x04 sul, 0x08 oeste) |
| `0x2C`–`0x50` | 5 × resref[8] | áreas de encontro aleatório |
| `0x54` | u32 LE | probabilidade de encontro aleatório |
| `0x58` | 128 bytes | reservado/não interpretado |

O modelo `WorldMapLink` preserva o valor do campo de viagem sem convertê-lo para horas, dias, distância ou custo. A unidade e a interpretação operacional devem ser confirmadas no motor e na build usada. Os links são armazenados em `WorldMap.links`; `WorldMapArea.link_ranges` aponta para intervalos nessa tupla.

## 6. Validações implementadas

- Assinatura e versão exatas.
- Limite de quantidade de mapas, áreas e links antes de percorrer as tabelas.
- Bounds checks para header, tabela de mapas, tabela de áreas e tabela de links.
- Cada intervalo direcional de links deve permanecer dentro da tabela do mapa.
- Cada link deve apontar para um índice de área existente no mesmo mapa.
- Strings fixas são decodificadas sem escrever ou normalizar os bytes de origem.
- Valores strref sentinela `0xFFFFFFFF` e `0xFFFFFFFE` são representados como `None`.
- Nenhuma função de escrita/alteração é introduzida.

Os limites de contagem são guardrails do parser, não uma afirmação sobre limites formais do engine. Os bytes reservados não são interpretados nem descartados de um arquivo de origem; o parser apenas não os expõe no modelo.

## 7. Testes sintéticos

`tests/test_gamedata.py` cobre:
- leitura básica compatível com o consumidor anterior;
- metadados do mapa, áreas, ícones, coordenadas locais e referências MOS/BAM;
- links, entradas, valor bruto de travel time, encontros aleatórios e ranges direcionais;
- rejeição de tabela de links fora do arquivo, ranges inválidos e destino fora da tabela de áreas;
- rejeição de assinatura/versão não suportada.

Esses testes usam bytes sintéticos criados no próprio teste. Eles não substituem a inspeção de um WMP extraído da instalação BG2:EE real.

## 8. Relatório local por instalação

O comando do laboratório `tools/windows-lab/build_area_inventory.py` aceita `--worldmaps` (junto do inventário) e `--worldmaps-only` (somente WMP):

```bash
export INFINITY_LAB_SSH='ssh -i ~/.ssh/<chave> -o IdentitiesOnly=yes -o BatchMode=yes -l "<usuario>" <ip-da-vm>'
python tools/windows-lab/build_area_inventory.py --language pt_BR --worldmaps-only
```

O modo `--worldmaps-only` não executa o parser de inventário de áreas; isso permite registrar recursos WMP não suportados sem mascarar o erro. O comando usa o fingerprint da cópia de laboratório e grava `worldmaps.pt_BR.json` em `~/.infinity-ai/knowledge/install-<fingerprint>/`, fora do repositório. O relatório contém:
- origem relativa do WMP (override ou BIF), offset/tamanho e SHA-256 do recurso;
- mapas, metadados de imagem, dimensões, centro inicial, BAM e flags;
- áreas, posições locais, ícones, nomes/strrefs, flags e intervalos de links;
- links de destino, entrada, valor bruto travel-time/4 e referências de encontros;
- resumo de quantidades e status por recurso (PARSED, MISSING ou UNSUPPORTED_OR_INVALID).

O relatório guarda metadados derivados; não copia MOS, BAM, WMP, BIF, TLK nem outros assets. O comando é somente leitura na instalação. Não publique o relatório: ele fica associado ao fingerprint da cópia local.

## 9. Limites e próximo gate

1. Obter o WMP efetivamente usado pela build BG2:EE/EEex selecionada.
2. Registrar fingerprint, versão, origem do recurso (KEY/BIF ou override) e SHA-256 local.
3. Executar o parser em modo read-only e comparar contagens/offsets com um leitor independente (por exemplo, Near Infinity).
4. Verificar os resrefs MOS/BAM e a resolução TLK no mesmo fingerprint.
5. Registrar campos desconhecidos, divergências e particularidades de engine.
6. Não criar writer, não editar WMP e não instalar/modificar a build neste gate.

A nota de IESDP sobre `XNEWAREA.2DA` em ToB indica uma via adicional de entradas de mapa por 2DA. Esse mecanismo não é interpretado por `parse_wmp` e deve ser avaliado separadamente somente se a build-alvo o utilizar.
