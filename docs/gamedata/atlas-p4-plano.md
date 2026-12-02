# SPEC-015 — P4: as primeiras áreas do BG2:EE no atlas

**Estado:** APROVADA pelo mantenedor em 2026-12-01, com D1(a), D2(a), D3(a) e D4(a) (§3). P4.1 e P4.2 concluídas; **revisado em 2026-12-02 pela ADR-0156, três camadas de mapa (§7)**: D1 e D2 substituídas, incrementos refeitos.
**Baseline:** P3 concluída (ADR-0155, evidência S2r), main `eca6fb6`. CR-2026-043.
**Gate:** G4, testes e evidência no jogo.

## 1. Objetivo

Sair dos dados de teste da P3 para dados reais:
- áreas do BG2:EE vinculadas a localidades do registry e homologadas no jogo;
- o mapa-múndi nativo mostrando o estado de cada uma, a partir do registry;
- o critério de aceite 5 da SPEC-015: uma área da build vinculada a uma localidade e inspecionada no jogo.

## 2. O que já existe

| Peça | Estado |
|---|---|
| Registry | 75 nós canônicos e o piloto de Athkatla: 9 subáreas candidatas (oito exteriores, AR0020, AR0300, AR0400, AR0500, AR0700, AR0800, AR0900 e AR1000, e a Coroa de Cobre, AR0406). Nenhum vínculo homologado. Posições de atlas: UNKNOWN. |
| Amn no cânone | Athkatla, Fortaleza de'Arnise e Trademeet têm área no jogo; Crimmor, Eshpurta, Esmeltaran, Imnescar, Keczulla, Murann, Purskul, Riatavin, Shilmista e os Picos das Nuvens não têm (PLANNED). |
| Auditorias | ARE, WED e TIS lidos na build `c05b2b…` (P2.3a e P2.3b). A build em uso agora é `c16d44…`. |
| Mapa nativo | O mapa da campanha tem 33 áreas, todas com posição; o EEex muda os bits em memória e o estado vai para o save (S2r). |
| Regra da ADR-0155 | O atlas não libera o que a campanha não liberou. |

## 3. Decisões que a P4 precisa do mantenedor

**D1. As áreas nativas que a campanha já revelou.**
- **(a) Recomendado:** o atlas nunca rebaixa uma área nativa que a campanha revelou. Uma área do BG2:EE ainda não homologada continua jogável quando o jogo a libera; no relatório do mestre ela aparece como não homologada.
- **(b) Estrito:** área nativa não homologada fica cinza mesmo depois de revelada. Isso trava a campanha do BG2 e só serviria a campanhas de desenvolvimento.

**D2. As áreas nativas que a campanha ainda não revelou.** Valor padrão de uma opção por campanha (SPEC-015 §6: a descoberta é por campanha).
- **(a) Recomendado:** aparecem em cinza (estado 1): o mundo fica visível, mas sem rota nem clique. Quando o jogo revelar a área, ela vira normal.
- **(b) Clássico:** continuam ocultas até o jogo revelar.

**D3. As primeiras áreas a homologar.**
- **(a) Recomendado:** as nove do piloto de Athkatla. Entre elas estão as Docas e a Coroa de Cobre, já usadas nas quests.
- **(b) Menor:** só uma, por exemplo as Docas, para fechar o critério 5 mais depressa.

**D4. Localidades sem área no jogo (Crimmor, Murann, Esmeltaran e as outras).**
- **(a) Recomendado:** ficam para a tela própria da P5. Pôr um marcador no mapa nativo exige uma posição curada, com fonte e precisão, num mapa artístico que nem sempre mostra a cidade.
- **(b)** Um marcador piloto no mapa nativo nesta fase, com posição curada e precisão declarada.

**Decisões do mantenedor (2026-12-01):**
- **D1(a):** o atlas nunca rebaixa área nativa revelada pela campanha.
- **D2(a):** áreas ainda não reveladas aparecem em cinza; é o padrão da opção por campanha.
- **D3(a):** as nove subáreas do piloto de Athkatla são as primeiras a homologar.
- **D4(a):** cidades sem área no jogo ficam para a tela própria da P5.

## 4. Incrementos

Um PR por incremento, como nas fases anteriores.

### P4.1 — Vínculos homologáveis (só leitura do jogo)

- Coletar de novo na build em uso, em sequência: inventário e WMP, registry, auditoria ARE e dependências. Cada coleta entra numa revisão nova; as antigas ficam.
- Validar as páginas PVRZ e os mapas auxiliares só das áreas escolhidas em D3 (adiado da P2.3b).
- Registry: um vínculo curado por subárea, com resref da build, impressão, evidências (ARE presente, WMP, dependências) e estado `BOUND`, ainda não homologado.
- Testes sintéticos; nenhum vínculo inferido por nome.

### P4.2 — Estado do atlas e arquivo do jogo (código Python, sem jogo)

- Derivar o estado de cada subárea e localidade (PLANNED, PARTIAL, ACTIVE, RESTRICTED, UNKNOWN) dos vínculos e homologações, sem sobrescrever os estados da SPEC-010.
- A regra de composição com o estado da campanha (D1 e D2), como função pura e testada, por exemplo:

| Estado da campanha | Atlas: ACTIVE | Atlas: não homologada, D1(a) e D2(a) |
|---|---|---|
| 0 (oculta) | 0 | 1 (cinza) |
| revelada (1, 3, 5, 7, 9, 15) | sem mudança | sem mudança |

- Gerador de `override\INFAIATL.lua`: só a tabela de áreas e o modo de cada uma (`KEEP`, `GREY`, `HIDE`), sem código.
- O que o atlas mudou no save fica marcado em variáveis nossas (`INFAI_ATL_*`), para desfazer exatamente o que é nosso quando o atlas mudar ou for desligado.

### P4.3 — Módulo do jogo e homologação (com jogo)

- O módulo do produto entra no `M_INFAIA.lua`, com pedidos fechados: na carga do jogo e depois de uma revelação, ele lê o `INFAIATL.lua`, aplica a composição e grava as marcas. Ele não executa código vindo de arquivo, ao contrário do probe da P3.
- `INFAIATL.lua` entra na lista de arquivos voláteis da impressão, como o `INFAIFGT.lua`.
- Testes no jogo, em save descartável:
  1. Carga: as áreas ocultas ficam cinza (se D2(a)) e as reveladas não mudam.
  2. Revelação pelo jogo: uma área cinza revelada pela ação do próprio jogo (`RevealAreaOnMap`) fica normal, com rota.
  3. Salvar e recarregar: o estado e as marcas voltam iguais.
  4. Atlas desligado: as áreas voltam exatamente aos bits da campanha.
  5. Progressão: uma área revelada pela campanha continua com rota.
- Homologação: o mantenedor entra em cada área de D3, confere carga, entrada, saída e transição, e a área passa a homologada no registry. Athkatla fica PARTIAL ou ACTIVE conforme o escopo declarado.
- Evidência S2s.

## 5. Fora desta fase

- A tela própria e os marcadores de cidades sem área (P5, salvo D4(b)).
- Pacotes externos (P5).
- Viagem mecânica nova (P6). A viagem continua a do jogo.
- Escrever o WMP da instalação (REQ-WORLD-026).
- O mapa de ToB (`WORLDM25`), que entra quando houver área do Tethyr a homologar.
- Multiplayer.

## 6. Riscos

- **Quebrar a progressão:** coberto por D1(a), pelas marcas `INFAI_ATL_*` e pelos testes 2, 4 e 5.
- **Bits de área que o jogo usa com outro sentido:** o T1 cobriu 0, 1, 3, 5, 7, 9 e 15. Qualquer outro valor visto na coleta fica fora da composição até ser testado.
- **Build mudada de novo:** cada coleta e cada vínculo carrega a impressão; vínculo de outra impressão não é aplicado.
- **Revelação no meio do jogo:** o módulo precisa reagir sem esperar uma nova carga. O teste 2 cobre isso.

## 7. Revisão de 2026-12-02: três camadas de mapa (ADR-0156)

**O que mudou.** O mantenedor definiu três camadas:
- **Mapa da área:** como o jogo já faz.
- **Mapa da região:** o que o jogo chama hoje de mapa-múndi. O `WORLDMAP` do BG2 é o mapa da região de Amn. Ele mostra só os pontos que o grupo descobriu: numa região ainda não explorada, nenhum.
- **Mapa-múndi:** uma tela própria, de mesa, de toda Faerûn, com assentamentos, regiões, estradas e marcos. Região desenvolvida fica colorida e abre o mapa da região; região sem nada, como Cormyr, fica cinza e não abre.

**D1 e D2 ficam substituídas:** o atlas não mexe mais nos bits do mapa da região; quem acende os pontos é a campanha. D3 (as nove áreas de Athkatla) e D4 (cidades sem área ficam fora do mapa nativo) continuam.

**O que fica:**
- P4.1, os vínculos;
- o estado técnico da P4.2 (subárea e localidade);
- a evidência S2r.

**O que sai:**
- a regra `compose` e o gerador do `INFAIATL.lua` da P4.2;
- o módulo do atlas da P4.3, que nunca foi para o main e fica guardado como referência, com o achado de que o `RevealAreaOnMap` muda 1 para 3.

**Incrementos revisados:**

| Incremento | Trabalho | Saída |
|---|---|---|
| P4.2r — Modelo do mapa-múndi | Nós do mapa-múndi no registry: assentamentos, regiões, marcos e estradas, com posição curada no sistema de coordenadas do mapa-múndi, fonte e precisão. Cada região ligada ao seu mapa da região (`WORLDMAP` para Amn, `WORLDM25` para o Tethyr). Estado de cada região derivado das homologações. A regra de composição e o gerador do `INFAIATL.lua` saem. | Registry e testes, sem jogo |
| P4.3r — POC da tela do mapa-múndi | Tela EEex própria com fundo de prova, regiões coloridas e cinza, tooltip, clique em cinza recusado e clique em região colorida abrindo o mapa da região nativo. | Teste no jogo, evidência |
| P4.4 — Homologação de Athkatla | O mantenedor entra nas nove áreas; Amn fica colorida (PARTIAL ou ACTIVE) no mapa-múndi. | Homologações, evidência S2s |

**Decisões do mantenedor (2026-12-02):**
- **D5, a arte do mapa-múndi:** usar um mapa de Faerûn já existente, com licença que permita o uso e no estilo dos mapas dos jogos. Se não houver nenhum com licença adequada, o mapa é desenhado por nós a partir dos dados curados. A pesquisa de candidatos e licenças vem antes da P4.2r, porque as posições dos lugares dependem do mapa-base escolhido.
  - **Resultado (2026-12-02):** nenhum mapa com licença adequada (docs/gamedata/atlas-mapa-mundi-fontes.md). O mantenedor escolheu o **desenho próprio**, no estilo de um mapa de Amn feito por fã e publicado no r/dndmaps. Esse mapa é só referência visual: paleta, relevo e letreiros; nada dele é copiado nem traçado. As posições vêm da curadoria, com fonte e precisão, no sistema de coordenadas do nosso desenho. O estilo está descrito em docs/gamedata/atlas-mapa-mundi-estilo.md.
- **D6, a primeira região:** Amn (e o Tethyr de ToB) colorida. A Costa da Espada com Baldur's Gate, o Norte e Cormyr aparecem em cinza, como exemplos do que ainda não foi desenvolvido.
- **D7, como abrir o mapa-múndi:** um botão "Mapa-múndi" na tela do mapa da região do jogo, seguindo as camadas área, região e mundo. A P4.3r prova que dá para acrescentar o botão.
