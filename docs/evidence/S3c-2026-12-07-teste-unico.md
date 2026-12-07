# Evidência S3c: coleta e teste único da build única (2026-12-07)

**Gate:** coleta da build única (S3b) e o teste único no jogo: Costa da Espada, Amn, Tethyr, Easthaven e Neverwinter. Também cobre as provas de laboratório da análise do mapa do BP-BGT (`docs/gamedata/atlas-mapa-bpbgt-analise.md`, seção 6). Laboratório single-player.

**Resultado:** **aprovado.** Os cinco lugares carregam nesta build e aparecem no lugar certo do mapa do BP-BGT.
- Seis das oito provas da seção 6 ficaram respondidas.
- Duas ficam para depois: a imagem maior que 8000×6800 e a troca para o mapa dos Planos.

**Executado por:**
- **Claude Code:** a coleta e a instalação do probe, por SSH, com o jogo fechado; os pedidos ao probe e a leitura do log, com o jogo aberto.
- **O mantenedor:** carregou os saves, viajou, conferiu as áreas e o mapa na tela, gravou e recarregou.

## A coleta

Build `cfd57019b64d20ec`. Os relatórios ficam fora do repositório, em `~/.infinity-ai/knowledge/install-cfd57019b64d20ec/`.

| Etapa | Resultado | Revisão |
|---|---|---|
| Inventário | 2.428 áreas (416 KEY_BIF, 2.012 OVERRIDE); 307 no mapa; 3 WMP (WORLDMAP, WORLDM25, BGMAP), 321 áreas e 2.827 ligações | — |
| Registro | 16 subáreas declaradas, nenhuma sem resolução | `f51c346e…` |
| Auditoria de recursos | 2.428 áreas | `2f7e9366…` |
| Auditoria de dependências | Entradas: 4.817 MATCH, 5 NOT_FOUND, 4 AMBIGUOUS, 49 UNKNOWN. Levou 51 min. | `20c9941a…` |
| Páginas | 16 áreas, 535 páginas PAGE_OK, incluindo Easthaven (ID1000, 13 páginas) | `e77373d1…` |
| Vínculos | 16 de 16 BOUND, 15 no mapa | `e6e77b32…` |
| Estado | 8 localidades PLANNED | `4c18c857…` |
| Vista e tela do mapa-múndi | 5 regiões em cinza, 0 rotas | `bc9671b0…` |

**Por que o estado ficou todo PLANNED:** as homologações da Costa da Espada, de Amn e do Tethyr são da build do EET (S2z) e não valem para esta. Homologar esta build é um passo à parte.

**A correção feita na coleta:** a leitura final do manifesto da auditoria de dependências passou dos 5 min de `run_ps` e perdeu uma hora de trabalho. `live_manifest`, em `tools/windows-lab/lab_ssh.py`, passou a esperar até 20 min (`LIVE_MANIFEST_TIMEOUT = 1200`).

## O probe

`M_INFAWM.lua` (`e8182296e6d4`), `INFAWM.menu` (`e026234b54fc`) e `INFAWMRQ.lua` (pedido vazio, `21cc91aebb74`), copiados de `C:\InfinityLab\staging\probe-p51d` com o jogo fechado.

## O save antigo e o mapa novo

**O problema:** no P51-BEREGOST, as cidades apareceram no mar.

**A causa:**
- O save guarda o próprio `WORLDMAP.wmp` dentro do `BALDUR.SAV`.
- O P51 foi gravado no EET antigo: o mapa dele tem 125 áreas, e Beregost fica em (946, 1838).
- As duas versões do mapa usam a mesma imagem, `WORLDMAP`, que nesta build é a do BP-BGT. No mapa da build, com 298 áreas, Beregost fica em (1820, 2975).
- Um jogo novo nesta build (Prologue Start) já começa com o mapa de 298 áreas.

**O save de laboratório S3C-BEREGOST:**
- É uma cópia do P51 com o `WORLDMAP.wmp` da build (`89f2d7848a17649d`).
- Os bits de estado das 125 áreas antigas foram copiados para as mesmas áreas do mapa novo.
- O P51 original não foi tocado.

Com ele, as localidades caíram em terra.

**Consequência para a ADR:** saves gravados antes da troca do mapa precisam ter o mapa migrado, senão o mesmo desalinhamento aparece. O módulo pode fazer essa migração ao carregar o save, do mesmo jeito que foi feita aqui.

## Costa da Espada → Amn → Tethyr

**O caminho:** no S3C-BEREGOST, os bits 1 (visível) e 4 (pode ser visitada) foram ligados com `AddWorldmapAreaFlag` nas 10 áreas do caminho: BG3800, BG4300, BG4800, AR0020, L#ND01, AR2000, AR2500, AR3000, OH4200 e AR5200.
- As ações só aparecem num pedido seguinte. Lidas no mesmo pedido, os bits ainda não tinham mudado.

**Horas na tela:** Trade Way North 4, Nashkel 16, Portões da Cidade 48. São iguais à soma das ligações no inventário (cada unidade vale 4 h).

**A viagem de Beregost às Montanhas Fronteiriças (AR5200):**
- O mapa previa 80 h, pelo caminho mais curto: BG3800, BG4300, BG4800, AR0020, AR2500, AR3000, OH4200, AR5200.
- O grupo parou em **AR2601** depois de 62 h de jogo. Lá encontrou Drizzt e Bruenor: é o encontro do SoA que acontece na saída do Subterrâneo.
  - Todas as ligações que saem de AR2500 levam AR2601 com probabilidade 101%, ou seja, o encontro é forçado.
- O grupo saiu pela borda e chegou a AR5200 18 h depois.
- **Total: 80 h**, como previsto. O log não tem erro.

**Posição:** as Montanhas Fronteiriças aparecem ao sul do nome "Tethyr", na divisa com Calimshan. Isso está de acordo com `region:marching-mountains` (*Lands of Intrigue*, Livro Um, p. 2), conferido pelo mantenedor em 2026-12-03.

## Easthaven e Neverwinter

As duas são ilhas no mapa do BP-BGT:
- Easthaven (ID1000) não tem nenhuma ligação.
- Neverwinter (NW1000) se liga só às outras 16 áreas do NWNforBG.

Por isso o grupo foi levado pelo atalho de laboratório (`LeaveAreaLUA`):

| Pedido | Destino | Resultado |
|---|---|---|
| `s3c-easthaven-1`, só de AR5200 | ID1000, entrada FR1001 (739, 690) | Carregou bem, com o mapa correto |
| `s3c-neverwinter-1`, só de ID1000 | NW1000, entrada Main (3469, 2483) | Carregou bem, com o mapa correto (Centro) |

## As provas da seção 6

| Prova | Resultado |
|---|---|
| De onde sai "inacessível" | O menu `WORLD_MAP` usa o controle nativo `worldmap`. "Unreachable" e "Hours:" saem do `dialog.tlk` por strref, não do Lua. Para trocar por "Desconhecida", o caminho é mudar a string na instalação, com o jogo fechado. |
| Imagem maior que 8000×6800 | **Não testada.** A imagem atual tem 8500×6300. |
| Troca para o mapa dos Planos | **Não testada:** falta o WMP dos Planos. O mecanismo, `SetWorldmap`, já foi provado na S2x (ADR-0157). |
| Horas para lugar não visitável | Não aparecem. O mapa mostra só o nome e "Unreachable". |
| Unidade da ligação | 4 h por unidade, e o motor soma ligação por ligação: 4, 16, 48 e 80 h, conferidas na tela e no tempo do jogo. |
| Lugares só pintados | Esmeltaran e Murann só existem na pintura; não têm área no jogo. |
| Trocar em memória o texto de uma área | **Funciona, e a troca vai para o save.** Detalhes abaixo. |
| Scripts fora de ordem | **Quebram:** o encontro forçado do SoA em AR2601 disparou num save do BG1. As trocas de capítulo do EET não foram testadas. |

**A troca do texto:**
- `CWorldMapArea` expõe para escrita `m_strLabel` (a legenda), `m_strAreaName`, `m_mapLocationX`, `m_mapLocationY` e `m_dwFlags`.
- Trademeet (AR2000) não tem legenda no mapa do BP-BGT. O probe pôs nela a strref 44980, que é a legenda de AR2000 no mapa do EET.
  - A legenda apareceu na tela como "Encontrocomercial": é o texto do TLK pt_BR, sem espaço.
- O mantenedor gravou como S3C-LEGENDA e recarregou. A strref 44980 continuou, tanto no jogo quanto no `WORLDMAP.wmp` do `BALDUR.SAV`.

## Achados para a ADR

1. **Migrar o mapa dos saves antigos** ao carregar.
2. **Os encontros forçados das ligações.** Uma ligação com encontro de 100% ou mais é um evento de história. Antes de abrir uma área, a classificação por área tem de listar esses encontros.
   - Lugares de quest como a saída do Subterrâneo ficam trancados (decisão 7), e o caminho não pode passar por eles.
3. **As ligações por milhas devem seguir as estradas.** Hoje o caminho mais curto ao Tethyr passa pela saída do Subterrâneo. E os Portões de Athkatla ficam a 32 h das Montanhas Fronteiriças, o que é curto demais para atravessar o Tethyr.
4. **Easthaven e Neverwinter precisam de ligações**, senão continuam inalcançáveis pelo mapa.
5. **A legenda nativa fica sobre o nome pintado.** O motor escreve a legenda logo abaixo do ícone, em cima do pergaminho que o BP-BGT pinta. Proposta: na imagem retocada, tirar os pergaminhos das localidades com ícone e deixar o nome por conta do motor. Os pergaminhos ficam só nos lugares que são só pintura.
6. **Os textos do mapa.**
   - As legendas do BP-BGT estão em inglês no TLK pt_BR.
   - Trademeet não tem legenda.
   - As legendas devem vir dos nomes curados, como strings novas criadas na instalação.
7. **Corrigir as coordenadas em memória:** `m_mapLocationX/Y` aceitam escrita. A correção de PF0062 e PF0025 pode ser feita pelo módulo, sem mexer no WMP instalado; falta ainda testar isso na tela.

## Os saves de laboratório

Estão na VM, na pasta de saves do EET:
- **S3C-BEREGOST:** o mapa migrado;
- **S3C-LEGENDA:** Neverwinter, com a legenda de Trademeet trocada.

Nenhum dado do jogo vai para o repositório. Este registro guarda só nomes de recurso, strrefs, coordenadas e hashes.

## Pendente

- Tirar o probe do override com o jogo fechado, como na S2z.
- Homologar esta build.
- A ADR nova.
- As duas provas restantes da seção 6.
