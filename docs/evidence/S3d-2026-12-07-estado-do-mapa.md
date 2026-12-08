# Evidência S3d: o estado do mapa de Faerûn em memória e a migração dos saves (2026-12-07)

**Gate:** fatia 2 da ADR-0158 (itens 9 e 10, D2) e ADR-0159. O laboratório é single-player, na build única com o mapa do BP-BGT (`cfd57019b64d20ec` antes da instalação).

**Resultado: aprovado.**
- **Saves com o mapa da build:** o módulo escreveu o estado e conferiu cada escrita.
- **Save antigo:** o módulo avisou e não escreveu nada.
- **Cópia migrada:** carregou com as cidades em terra.
- **Gravar e recarregar:** o estado continuou.

**Executado por:**
- **Claude Code:**
  - com o jogo fechado, por SSH: as legendas no `dialog.tlk`, o `INFAIWMS.lua`, o módulo e a cópia migrada;
  - depois: o log e o save gravado.
- **O mantenedor:**
  - carregou os saves e abriu o mapa pela borda;
  - gravou S3D-ESTADO e recarregou.

## A instalação

| Peça | Ferramenta | Resultado |
|---|---|---|
| Legendas | `tlk_world_labels.py --apply` | 166 frases novas no `dialog.tlk`; a 5684 virou "Inacessível" e a 23084 virou "Horas". O mapa põe os dois-pontos. Antes, cópia em `dialog.tlk.infai-wm-before` |
| Estado | `build_world_state.py --install` | `INFAIWMS.lua` (`043122f7dac7`): 298 áreas na impressão digital, 221 escritas pelo módulo e 195 com legenda |
| Módulo | cópia para o override | `M_INFAIA.lua` (`2d6b6b0b1284`) |
| Migração | `migrate_save_worldmap.py --save 000000000-P51-BEREGOST --apply` | Cópia `000000000-P51-BEREGOST-MAPA689CB7`: 125 áreas antigas, todas no mapa da build, 7 com bits mudados e 173 com os bits da build. O P51 original não foi tocado. |

**A strref de "Hours":** no TLK do laboratório, "Hours:" não existe. A strref certa é a 23084, com o texto "Hours", e o próprio mapa põe os dois-pontos. A 223084 já estava em pt-BR ("Horas de Viagem") e ficou como estava.

**Localidades sem nome:** 22 delas não têm legenda no mapa da build:
- AR2000 (Trademeet) e BD0010;
- BG0100 a BG1500 (os distritos de Baldur's Gate);
- ID1000, ID2100, ID9100 e IW6001;
- NW2000, NW2E00, NW3000, NW3400, NW3500 e OH1000.

Elas ganham os bits, mas ficam sem a nossa legenda até o mantenedor dar os nomes.

## No jogo

| Save | Log | Na tela |
|---|---|---|
| S3C-BEREGOST | `INFAI-WMS ok \| bits 452 \| legendas 190` | Localidades não visitadas como "Nome (Desconhecida)"; as visitadas (Beregost, Candlekeep, Lion's Way, High Hedge) só com o nome; lugares de quest com "Inacessível"; "Horas:" |
| P51-BEREGOST-MAPA689CB7 (migrada) | `INFAI-WMS ok \| bits 472 \| legendas 192` | Cidades em terra, com o estado do P51 |
| P51-BEREGOST (antigo) | `INFAI-WMS mapa-antigo \| 125 areas \| esperado 298 \| nada escrito` | Aviso na tela ("Este save tem o mapa antigo de Faerûn…"). O mapa ficou como o save o guardou, com "Inacessível" e as cidades no mar. |
| S3D-ESTADO, gravado e recarregado | nenhuma linha nova: não havia nada a escrever | O mesmo estado |

**O save S3D-ESTADO, lido com o jogo fechado:**
- tem as 298 áreas do mapa da build;
- as 217 localidades estão com os bits 1, 2 e 4;
- as 195 localidades com nome estão com a nossa legenda;
- as escritas em memória foram para o save.

Não foi conferido no jogo nesta sessão: as 84 h de Beregost às Montanhas Fronteiriças.

## Achados

1. **Nomes em inglês (resolvido em 2026-12-08).** Muitas legendas do TLK pt_BR vinham em inglês, porque são as do BG1 no EET ("Friendly Arm Inn", "Lower Chionthar").
   - **A curadoria:** o mantenedor curou os 217 nomes em 4 blocos. São 195 nomes em pt-BR; as outras 22 localidades ficam sem legenda por decisão.
   - **A regra dos nomes:** os nomes próprios de uma palavra ficam em inglês (Cloakwood, Kuldahar). Os nomes descritivos são traduzidos. A ordem das fontes:
     1. o pt-BR oficial do jogo;
     2. a edição brasileira de Forgotten Realms;
     3. a tradução.
   - **No laboratório:** 239 frases foram acrescentadas ao `dialog.tlk`. No jogo, o mantenedor conferiu os nomes certos.
2. **Sobreposições no mapa (2026-12-08, prints do mantenedor).** Há quatro casos:
   - **Ícones juntos:** as legendas de três linhas (nome, "(Desconhecida)" e horas) se encavalam onde há muitos ícones próximos. É o caso de Baldur's Gate e dos seus distritos.
   - **Nome já impresso na imagem:** a legenda cobre o nome desenhado no mapa, como a faixa de Port Llast.
   - **Lugar já desenhado na imagem:** o ícone fica por cima do desenho da cidade, como em Águas Profundas.
   - **Sem problema:** onde os ícones estão espaçados, como nos recortes de Athkatla e de Neverwinter, as legendas ficam legíveis.

   **Decidido pelo mantenedor em 2026-12-08: cursor e retoque.**
   - **As legendas:** o nome e as horas aparecem só na localidade sob o cursor. Os bindings do EEex têm o campo para isso: `CScreenWorldMap.m_nHighlightArea`. A prova no jogo é a S3e.
   - **A imagem:** o ícone fica, porque é ele que se clica. No retoque da imagem, apaga-se o nome impresso ou o desenho que fica debaixo de um ícone. Os títulos dos recortes, como "Neverwinter" e "Athkatla", ficam.
   - **O plano B:** se a prova falhar, as posições são reorganizadas na fatia 3.
3. **Lugares de quest já alcançáveis.** 21 lugares de quest têm o bit 4 no save:
   - BG2600, NW3300 e AR9PBA;
   - IW5102;
   - F_9898, F_7779, F_0112, F_0115 e F_8888;
   - PF0001, PF0004, PF0801, PF0019, PF0050, PF0052, PF0056, PF0076, PF0078, PF0058, PFKAR2 e PF0780.

   O módulo não pôs esse bit: ele vem do mapa da build ou da campanha. A ADR-0158 (item 8) diz que o caminho nunca atravessa um lugar de quest fechado. O WMP gerado da fatia 3 tem de começar esses lugares sem o bit 4, a não ser os que a campanha já abriu.

## Dados do jogo

Nada do jogo nem dos saves foi para o repositório. Os relatórios locais ficam em:
- `~/.infinity-ai/knowledge/install-cfd57019b64d20ec/` (`world-labels.json` e `INFAIWMS.lua`);
- `~/.infinity-ai/save-migrations/`.

Este registro guarda só resrefs, strrefs, contagens e hashes.
