# SPEC-015 — P4.1: vínculos das nove áreas de Athkatla

**Estado:** implementada; coleta real feita em 2026-12-01. Nenhuma área homologada: isso é a P4.3.
**Baseline:** plano da P4 aprovado (CR-2026-043, `docs/gamedata/atlas-p4-plano.md`, D3(a)).
**Política:** só leitura do jogo. Relatórios e capturas ficam em `~/.infinity-ai/`, fora do repositório.

## O que entrou

| Peça | Arquivo | Papel |
|---|---|---|
| Páginas e mapas auxiliares | `src/infinity_ai/gamedata/area_pages.py`, `tools/windows-lab/validate_area_pages.py` | Para as áreas pedidas, lê e descomprime cada página PVRZ que os tilesets usam e confere se é uma textura PVR v3 (DXT1 ou DXT5) do tamanho que os tiles pedem. Inclui o WED noturno (`<wed>N`) e os tilesets dele, que a P2.3b não tinha lido. Lê os mapas de busca, altura, luz e luz noturna e o minimapa MOS; o mapa de busca tem de medir a área dividida por 16 x 12. Nada é corrigido. |
| Vínculos | `src/infinity_ai/geography/bindings.py`, `tools/windows-lab/build_atlas_bindings.py` | Junta, sem acessar o jogo, os relatórios de uma build (registry, ARE, dependências, páginas e WMP) e só aceita se eles formarem uma cadeia de revisões. Cada subárea curada recebe um vínculo `BOUND` quando toda a evidência está limpa, ou `REVIEW_REQUIRED` com o motivo. `BOUND` não é homologação. |

Testes sintéticos: `tests/test_area_pages.py` e `tests/test_atlas_bindings.py`.

## Execução local

VM ligada, jogo fechado. Na raiz do repositório:

```bash
export INFINITY_LAB_SSH='ssh -i ~/.ssh/<chave> -o IdentitiesOnly=yes -o BatchMode=yes -l "<usuario>" <ip-da-vm>'
DIR="$HOME/.infinity-ai/knowledge/install-<impressão>"
python tools/windows-lab/build_area_inventory.py --language pt_BR --worldmaps
python tools/windows-lab/build_geographic_registry.py --areas "$DIR/areas.pt_BR.json" \
  --worldmaps "$DIR/worldmaps.pt_BR.json" --year 1369 \
  --hierarchy knowledge/geography/1369-DR/athkatla-pilot.v1.json
python tools/windows-lab/audit_area_resources.py --areas "$DIR/areas.pt_BR.json"
python tools/windows-lab/audit_area_dependencies.py --audit "$DIR/area-resource-audit.<rev>.json" \
  --registry "$DIR/atlas-registry.1369.pt_BR.<rev>.json"
python tools/windows-lab/validate_area_pages.py --dependencies "$DIR/area-dependencies.<rev>.json" \
  --areas AR0020,AR0300,AR0400,AR0406,AR0500,AR0700,AR0800,AR0900,AR1000
python tools/windows-lab/build_atlas_bindings.py --registry "$DIR/atlas-registry.1369.pt_BR.<rev>.json" \
  --audit "$DIR/area-resource-audit.<rev>.json" --dependencies "$DIR/area-dependencies.<rev>.json" \
  --pages "$DIR/area-pages.<rev>.json" --worldmaps "$DIR/worldmaps.pt_BR.json"
```

## Evidência real (2026-12-01, build `sha256:c16d44dc341e99b3…`)

Executado por Claude Code no laboratório, com o jogo fechado.

**Nova coleta.** A build em uso mudou de impressão depois da P2.3b (o `dialog.tlk` das quests e um mod de shaders). A coleta confirma que as áreas não mudaram.

| Relatório | Resultado | Revisão |
|---|---|---|
| Inventário e WMP | 429 áreas, 45 no mapa-múndi, 2 WMP e 1.493 ligações; os SHA-256 dos dois WMP são os mesmos da build `c05b2b…` | — |
| Registry com o piloto | 75 nós, 9 subáreas declaradas, 9 candidatas listadas, nenhuma homologada | `sha256:aed751d5…` |
| ARE | 429 lidos e com hash, 423 em BIF e 6 no override; os 429 hashes são iguais aos da `c05b2b…` | `sha256:b0b401be…` |
| Dependências (schema v2) | 375 WED e 390 TIS lidos, 429 áreas com referências observadas, 9 vínculos candidatos; os hashes de WED e TIS são iguais aos da `c05b2b…` | `sha256:c9a3bf19…` |
| Páginas e mapas | 9 áreas limpas, 374 de 374 páginas DXT1 do tamanho certo (dia e noite), 9 de 9 mapas de busca do tamanho da área | `sha256:23c25e84…` |
| Vínculos | 9 de 9 `BOUND`, 8 no mapa-múndi (a Coroa de Cobre é interior), 0 homologados | `sha256:72a6b9e2…` |

Mapas auxiliares lidos: 35 BMP e MOS. O único ausente é o mapa de luz noturna da Coroa de Cobre (`AR0406LN`): é um interior sem versão noturna, então essa ausência é esperada.

## O que falta para homologar (P4.3)

- Entrar em cada uma das nove áreas no jogo e conferir carga, entradas, saídas e transições.
- Só depois disso o vínculo vira homologado e a área pode ficar ACTIVE no atlas.
- A P4.2 (estado do atlas, regra de composição e gerador) vem antes, só em código.
