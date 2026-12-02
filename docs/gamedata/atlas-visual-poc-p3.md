# SPEC-015 — P3: POC visual do atlas (POC-WORLD-03)

**Estado:** APROVADA pelo mantenedor em 2026-12-01; T0, T1 e T4 concluídos (§8–§10); G3 fechado pelo mantenedor: atlas híbrido (ADR-0155, evidência S2r). O probe de laboratório (§9) foi removido do override em 2026-12-01, com o jogo fechado; o WMP da instalação não foi alterado.
**Baseline:** P2.3b fechada (PR #89). CR-2026-042.
**Gate:** G3, o mantenedor aprova a direção visual.

## 1. Pergunta da fase

O mapa-múndi do próprio jogo consegue mostrar uma localidade em três estados, cinza e inacessível (PLANNED), parcial (PARTIAL) e ativa (ACTIVE), com o estado vindo do registry? Se não conseguir, a P3 prova uma tela nossa por cima, com o registry como fonte da verdade (SPEC-015 §9, REQ-WORLD-019).

## 2. O que já se sabe

Dados do relatório WMP local (build `c05b2b…`, P1) e da IESDP:

| Fato | Fonte |
|---|---|
| A build tem dois WMP. `WORLDMAP` tem um mapa (fundo `WORLDMAP`, 1470x700, 32 áreas, 1.315 ligações, ícones `MAPICONS`). `WORLDM25` tem um mapa (fundo `TOBMAP72`, 675x491, 13 áreas, 178 ligações, ícones `25MAPIC`). | relatório WMP local |
| Os dois fundos mostram Amn e o Tethyr de ToB, não Faerûn. Uma localidade fora deles não tem posição nesses mapas. | relatório WMP local; SPEC-015 §5.3 |
| Cada área do WMP tem quatro bits de estado: visível, visível de área adjacente, alcançável e já visitada. No início, 24 das 32 áreas do `WORLDMAP` estão ocultas (0), 7 visíveis (3) e 1 com todos os bits (15). No `WORLDM25`, 11 ocultas e 2 com valor 7. | relatório WMP local; IESDP WMAP V1.0 |
| O mapa tem um bit de EE, "ícones coloridos". A IESDP não diz como ele muda o desenho por estado. Os dois mapas da build estão com esse bit desligado. | IESDP WMAP V1.0; relatório WMP local |
| As ações de script documentadas só mostram ou escondem uma área: `RevealAreaOnMap` (170, "permite viajar") e `HideAreaOnMap` (251). Não há ação documentada para "alcançável" ou "visitada". | IESDP, ações de BG2 |
| O estado do mapa-múndi de uma campanha fica no save: o `BALDUR.SAV` traz uma cópia de `WORLDMAP.wmp`. O WMP da instalação é só o modelo inicial. | leitura de um save do laboratório (2026-12-01) |
| O EEex conhece o tipo de recurso WMP (`CResWorldMap`). Não se sabe ainda se ele expõe os bits de estado em Lua. | `EEex_Resource.lua` da instalação |
| Já temos uma tela nossa no jogo: a aba Missões vem de um Lua gerado pelo serviço (`INFAIJRL.lua`, ADR-0153). | S2q |

**Conclusão provisória:** o nativo garante "aparece ou não aparece" e "dá ou não dá para viajar". Uma localidade cinza, visível e não acessível não está documentada, e só um teste no jogo responde.

## 3. Os dois caminhos

| | A. Mapa nativo | B. Tela própria |
|---|---|---|
| O que é | O mapa-múndi do jogo, com os bits de estado de cada área ajustados a partir do registry | Um menu nosso (Lua do EEex) com fundo, marcadores e estados lidos de um arquivo gerado do registry, como o `INFAIJRL.lua` |
| Cinza | Só se o motor desenhar "visível e não alcançável" de forma distinta | Controle total |
| Parcial | Não existe no WMP; seria aproximado por ícones | Controle total, com as lacunas listadas |
| Faerûn inteira | Não: os fundos cobrem Amn e o Tethyr de ToB, e só há posição para áreas já no WMP | Sim, com um fundo próprio ou licenciado (SPEC-015 §5.3) |
| Viagem | Já funciona entre áreas do WMP | Clique em ACTIVE abre o mapa nativo ou, depois, a viagem da P6 |
| Escrita | Mudança de bits em tempo de jogo, que vai para o save; escrever o arquivo WMP exige o gate da REQ-WORLD-026 | Nenhuma escrita em WMP |
| Custo | Baixo, se o motor colaborar | Maior: menu, desenho e cliques |

Um híbrido é provável: tela própria para o atlas de Faerûn e o mapa nativo para viajar dentro de Amn.

## 4. Testes propostos

Todos em laboratório, single-player, com save descartável. Instalar algo só com o jogo fechado.

| # | Teste | Como | O que responde |
|---|---|---|---|
| T0 | Leitura | Sem jogo aberto: procurar no EEex o acesso aos bits de área do mapa em memória; comparar o `WORLDMAP.wmp` de dois saves (antes e depois de revelar uma área) com o parser da P1 | Se o caminho A pode mudar bits sem escrever arquivo, e onde a mudança fica |
| T1 | Mapa nativo, estados | Num save descartável: uma área visível e não alcançável, uma visível e alcançável, uma oculta. Pelo EEex, se o T0 achar o acesso; senão, só com `RevealAreaOnMap` e `HideAreaOnMap` | Como o motor desenha e se o clique é recusado no estado "cinza" |
| T2 | Ícones coloridos | Repetir o T1 com o bit "ícones coloridos" ligado, só se o T0 mostrar que dá para ligá-lo em memória | Se o EE tinge o ícone por estado |
| T3 | Tela própria mínima | Menu com um fundo, três marcadores (um por estado), tooltip com o motivo e clique recusado no cinza; estado lido de um Lua gerado | Se o caminho B funciona no motor e quanto custa |
| T4 | Save e reload | Salvar e recarregar depois de T1 e T3 | Se o estado volta igual (REQ-WORLD-022) |

**Dados de teste:** uma localidade por estado, escolhida entre os nós do registry, marcadas como dado de teste. Nenhuma vira homologação (SPEC-015 §12.3). Posições: no caminho A, as do próprio WMP; no caminho B, o fundo de prova é a imagem do mapa já instalada no jogo ou um fundo esquemático sem pretensão geográfica. Nenhuma coordenada de Faerûn é inventada.

## 5. Decisão no gate G3

- **A** se o T1 mostrar um cinza distinto, com clique recusado, e o T4 mantiver o estado.
- **B** se o nativo não distinguir o cinza, ou se o mantenedor quiser Faerûn inteira já na tela do atlas.
- **Híbrido** se o nativo servir para Amn e a tela própria para o resto.

A escolha de B ou do híbrido abre uma questão de arte: o fundo de Faerûn precisa ser próprio ou licenciado, e nunca entra no repositório se for protegido.

## 6. Fora desta fase

- Escrever o arquivo WMP na instalação (REQ-WORLD-026).
- Pacotes externos (P5).
- Viagem mecânica de PCs (P6).
- Promoção de qualquer área (P4).
- Multiplayer.

## 7. Saídas

- Uma evidência com data, impressão da build, comandos, capturas e resultado de cada teste.
- A decisão do G3, registrada em ADR.
- Código só de prova, em `tools/`, sem dados do jogo no repositório. Arquivos gerados e capturas ficam no laboratório.

## 8. Resultado do T0 — leitura, sem jogo aberto (2026-12-01)

Feito por Claude Code no laboratório, só leitura: nenhum arquivo da instalação ou dos saves foi alterado. Os mapas extraídos dos saves ficaram numa pasta temporária fora do repositório.

**EEex.** A instalação usa os bindings do EEex v2.6.6.0 (`LuaBindings.dll`). Eles expõem as classes do mapa-múndi do motor: `CWorldMap`, `CWorldMapHeader`, `CWorldMapData`, `CWorldMapArea` e `CWorldMapLinks`, o campo `m_cWorldMap` do jogo e `m_pEngineWorldMap` da tela do mapa (`CScreenWorldMap`, `EEex_CScreenWorldMap`). Os scripts Lua do EEex não usam essas classes; só citam o tipo de recurso WMP. O caminho exato até os bits de cada área (`m_dwFlags`) ainda precisa ser confirmado com o jogo aberto, no T1.

**Saves.** O `WORLDMAP.wmp` dentro do `BALDUR.SAV` foi lido com o parser da P1 em quatro saves: Iniciar Capítulo 1, Iniciar Capítulo 2, CONTAGEM-INICIO e NAVIO-MIDDLE.

| | WMP da instalação | WMP dos saves |
|---|---|---|
| Mapas | 1 (`WORLDMAP`) | 1 (`WORLDMAP`) |
| Áreas | 32 | 33: o motor acrescenta AR3000, com estado 7 |
| Ligações | 1.315 | 1.337 |

| Área | Instalação | Cap. 1 | Cap. 2 | CONTAGEM | NAVIO |
|---|---|---|---|---|---|
| AR0400 | 3 | 3 | 15 | 15 | 15 |
| AR0300 | 3 | 3 | 3 | 3 | 15 |

As demais 31 áreas não mudaram entre os saves.

**O que isso mostra:**
- O mapa de cada campanha é uma cópia própria, que o motor monta a partir da instalação e muda durante o jogo. Ela fica no save, então um estado de teste não vaza para outra campanha.
- Visitar uma área liga os bits "alcançável" e "visitada" (3 vira 15).
- Áreas com estado 3 (visível e visível de área adjacente, sem "alcançável") aparecem no mapa no início do Capítulo 1. O bit "alcançável" sozinho talvez não seja o que libera a viagem. O T1 precisa ver como o motor desenha e trata os estados 3, 7 e 15, além do 0.

**Próximo passo (T1):** um probe Lua no override, instalado com o jogo fechado, que, num save descartável, lê os bits de cada área pelo EEex e grava um relatório. Depois, aplica estados de teste em três áreas e mostra o resultado no mapa. Nada é escrito no WMP da instalação.

## 9. T1 — o probe de laboratório (instalado em 2026-12-01)

Instalado com o jogo fechado na cópia `BG2EE-P1`, só no `override`:

| Arquivo | SHA-256 (início) | Papel |
|---|---|---|
| `M_INFAWM.lua` | `e8182296e6d4` | Módulo de laboratório: a cada meio segundo relê o pedido e executa uma vez cada `id` novo, com `pcall`; responde no `InfinityLoader.log` com linhas `INFAI-WM` |
| `INFAWM.menu` | `e026234b54fc` | Menu oculto que chama o módulo a cada frame |
| `INFAWMRQ.lua` | `116754fdd73a` | O pedido; começa vazio, e o laboratório o troca a cada passo |

O código de cada passo vem no pedido, para o T1 avançar sem reiniciar o jogo. É só para o laboratório e para saves descartáveis, não faz parte do produto e sai do `override` quando o T1 terminar. Enquanto estiver instalado, a impressão dos mods difere do manifesto fixado, e o serviço das quests pode recusar ações; não se joga quest durante o T1.

Passos:
1. Só leitura: como os bindings mostram o mapa, quantas áreas há e o caminho até os bits de cada uma.
2. Só leitura: os bits de todas as áreas do save carregado.
3. Estados de teste em três áreas (cinza candidato, visível e alcançável, oculta); o mantenedor abre o mapa-múndi e descreve o desenho e o clique.
4. Salvar no slot descartável e recarregar (T4).

## 10. Resultado do T1 e do T4 (2026-12-01)

Save descartável a partir de NAVIO-MIDDLE, na cópia `BG2EE-P1`, com o mantenedor no jogo. As capturas ficam no laboratório (`~/.infinity-ai/lab-evidence/spec015-p3/`), fora do repositório.

**Leitura pelo EEex.** O caminho até as áreas funciona:
- `m_cWorldMap.m_pData` dá o mapa (33 áreas, 1.337 ligações, fundo `WORLDMAP`, id 2);
- `m_ppAreas` é um ponteiro cru; `EEex_ReadPtr` dá a lista do mapa 0;
- cada área é `EEex_PtrToUD(base + i * CWorldMapArea.sizeof, "CWorldMapArea")`, com `sizeof` 240;
- os campos usados são `m_resCurrentArea`, `m_dwFlags` e `m_strLabel`;
- `m_dwFlags` aceita atribuição direta.

Os 33 estados lidos batem com o save lido no T0.

**Estados de teste**, só na memória do jogo:

| Área | Estado | Aparência | Clique / viagem |
|---|---|---|---|
| Colinas de Umar (AR1100) | 1: só visível | ícone cinza, "Destino Inalcançável" | nada acontece |
| Cemitério, Templo, Governo, Ponte (já estavam) | 3: visível | ícone cinza, "Destino Inalcançável" | nada acontece |
| Colinas Lança-de-vento (AR1200) | 9: visível e visitada | colorida, sem contorno, "Destino Inalcançável" | sem rota |
| Fortaleza de'Arnise (AR1300) | 5: alcançável, não visitada | colorida, contorno azul | "Destino Inalcançável" com os Portões em 3; 8 horas com os Portões em 7 |
| Portões da Cidade (AR0020) | 3 → 7 | de cinza para colorida, contorno azul | 0 horas |
| Torre do Vigia (AR3000, do jogo) | 7 | colorida, contorno azul | 20 horas |
| Docas, Favelas, Passeio (do jogo) | 15 | colorida, sem contorno | 0 horas |

O clique em área cinza não faz nada, nem no quadro de Athkatla nem no mapa-múndi.

**Regras observadas:**
- **Cinza:** visível, sem "alcançável" e sem "visitada". O ícone fica desbotado e o motor ignora o clique.
- **"Visitada" dá cor:** com ela, a área fica colorida mesmo sem "alcançável". **"Alcançável" sem "visitada"** dá o contorno azul.
- **A rota só passa por áreas alcançáveis:** a Fortaleza só ganhou rota quando a saída da cidade ficou alcançável.
- **"Destino Inalcançável"** aparece em toda área sem rota.

**T4.** Gravado no slot descartável `000000045-T1-ATLAS` e recarregado. O mapa voltou igual na tela; a memória (probe) e o `WORLDMAP.wmp` dentro do `BALDUR.SAV` (lido com o parser da P1) dão os mesmos estados: AR1100 1, AR1300 5, AR1200 9, AR0020 7, AR0800 3, AR0300 15. O estado de teste vive no save, como a SPEC pede para a descoberta por campanha.

**T2 (ícones coloridos)** ficou desnecessário: o cinza já existe sem ele. **T3 (tela própria)** não foi feito; ver a decisão abaixo.

## 11. O que isso decide e o que fica para o G3

Para os mapas que o jogo já tem (Amn e o Tethyr de ToB), o caminho A está provado:
- **PLANNED:** visível, sem "alcançável" e sem "visitada" (cinza, sem clique).
- **ACTIVE:** subárea homologada e alcançável.
- **PARTIAL:** uma localidade com subáreas nos dois estados, como Athkatla nas capturas.

O estado é aplicado em tempo de jogo pelo EEex, a partir do registry, e vive no save, sem escrever o WMP da instalação.

O que o caminho A não resolve: localidades fora desses dois fundos, ou seja, o resto de Faerûn. Para elas continua valendo o caminho B (tela própria) ou um WMP novo, este sob o gate da REQ-WORLD-026. Isso só é necessário quando a primeira área de fora de Amn entrar (P5).

Cuidado para a P4: mudar "alcançável" mexe nas rotas do jogo; aplicar o estado do atlas sobre o do jogo precisa de uma regra explícita (por exemplo, o atlas só esconde ou acinzenta, nunca libera uma área que o jogo ainda não liberou), para não quebrar a progressão da campanha.

**Decisão do G3 (2026-12-01):** o mantenedor escolheu o atlas híbrido: mapa nativo para Amn e o Tethyr de ToB a partir da P4, tela própria para o resto de Faerûn na P5. Registrada na ADR-0155.
