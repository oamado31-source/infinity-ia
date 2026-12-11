# Evidência S3m: as pendências menores do atlas (2026-12-09)

**Gate:** cada pendência menor da ADR-0158 termina numa decisão do mantenedor. Quando o mapa muda, há uma conferência no jogo.

**Executado por:**
- **Claude Code:** levantou as ligações e os arquivos de área, gerou e instalou o mapa e o estado, e migrou as cópias do save, sempre com o jogo fechado.
- **O mantenedor:** decidiu cada item e conferiu no jogo.

## 1. Kuldahar → Dente do Wyrm

**Decisão do mantenedor: fica como está.**

- **O que o mapa faz:** a ligação direta tem 384 h, mas o mapa sai por 112 h, pelas Profundezas de Dorn (80 + 32), que são localidade aberta (LOCALITY, com o bit 4). Com a Mão Decepada acontece o mesmo: 288 h direto, 80 h pelas Profundezas.
- **Uma correção:** a CR-2026-048 tratava as Profundezas de Dorn como lugar de quest fechado. Elas não são.
- **As fontes:** os livros lidos (*The North*, *Volo's Guide to the Sword Coast*, *The Savage Frontier* e o guia do IWD) não dão distâncias. A escala do mapa nessa região vai de 0,11 a 2,19 h por ponto, então ele não serve de régua.

## 2. A Targos do IWD2 (IW1100)

**Decisão do mantenedor: escondida sob a Paliçada.** A conferência no jogo foi aprovada.

**O que os arquivos de área (ARE) mostram:**
- A IW1100 não tem região que leve ao mapa-múndi. A pé, ela vai para a Paliçada (IW1200), para as Docas do IWD2 (IW1000) e para as casas.
- A Paliçada tem a entrada `FRWMap`. A porta `AR1200_Door1_Gate` vem fechada e trancada, sem chave (flags 0x22).

**A primeira leitura no jogo, com a cópia `MAPAE33061`:**
- a viagem chegou à Paliçada no dia 17, hora 8;
- na Paliçada, o mapa abriu, com as Docas a 0 h, e o ícone "Targos" estava inacessível;
- o portão não abre (o cursor mostra o sinal de proibido);
- os NPCs de Targos falam no log, mas do outro lado do portão.

**A correção:** `same_place` IW1100 → IW1200.

| Arquivo | Hash |
|---|---|
| Correções | `8b84c7fd8d54` |
| Mapa | `7c22d1557812` |
| Cópia migrada | `000000057-S3D-ESTADO-MAPAC5032E` |

**O resultado no mapa gerado:**
- a IW1100 fica no ponto da Paliçada (80, 115), sem bits e sem legenda;
- os grupos só por terra caem de 3 para 2: as 189 localidades e a BG1500.

**A segunda leitura no jogo, com a cópia `MAPAC5032E`:** o ícone "Targos" sumiu. A Paliçada e as Docas continuam no mapa. O mantenedor confirmou: "Tudo ok, Targos sumiu do mapa".

## 3. A BG1500

**Decisão do mantenedor: escondida sob a Ilha de Balduran.** A conferência no jogo foi aprovada.

**O que o arquivo de área (ARE) mostra:** a BG1500 é o norte da Ilha de Balduran, do *Tales of the Sword Coast*.
- Ela tem 7 regiões `TravelSouth`, que levam à BG2000 pela entrada `fromnor`.
- A pé, também vai para o navio de Balduran (BG1501) e para duas casas (BG2012 e BG1505).
- O arquivo do jogo já a trazia escondida (flags 0x2).

**A correção:** `same_place` BG1500 → BG2000.

| Arquivo | Hash |
|---|---|
| Correções | `c675200932fb` |
| Mapa | `15aef22aa358` |
| Cópia migrada | `000000057-S3D-ESTADO-MAPA5A0D85` |

**O resultado no mapa gerado:**
- a BG1500 fica no ponto da ilha (700, 2465);
- as áreas com bits caem de 197 para 196;
- a rede só por terra é um grupo só, com as 189 localidades.

**No jogo:** o ícone da BG1500 sumiu, e a Ilha de Balduran continua no mapa. O mantenedor confirmou: "Tudo ok".

## 4. A versão certa no ícone

**Decisões do mantenedor:** a regra "a segunda versão manda" e as reclassificações abaixo ("Aprovo os dois", "Aprovo"). A conferência no jogo foi aprovada.

**O problema:** o PoF troca algumas áreas por uma segunda versão no mesmo ponto. Ele esconde a primeira (`HideAreaOnMap`) e revela a segunda (`RevealAreaOnMap`). O módulo só acrescenta bits, a cada 5 s, e reabria a primeira versão escondida.

| Primeira versão | Segundas versões | Quem troca |
|---|---|---|
| PF0017 (Torre de Gradaka) | PF0055 | os diálogos GFALCON1 e ELWIN1 |
| PF0081 (Montanhas do Pôr do Sol) | PF8100, PF0681, PF8500 | PFKAR2.bcs, ar0020.bcs e PF0384.bcs |
| PF0080 (Silwaned) | PF0A80 | PF0A80.bcs, ao entrar |

**A regra:**
- a chave `versions` das correções lista as segundas versões;
- o `INFAIWMS.lua` dá à primeira versão `gives_way = { ... }`;
- o módulo deixa de acrescentar bits à primeira versão assim que qualquer das segundas tem o bit 1. Nos lugares de quest, só os scripts do mod ligam esse bit.

**As outras correções do mesmo passo:**
- a PF0681 (Mosteiro dos Devotos de Torm) e a PF0084 (Planície Gelada) passam a lugar de quest. Só se chega a elas pela história do mod;
- a volta AR0020 → PF0681 sai, porque um lugar de quest não recebe estrada. Ficam 30 voltas;
- a PF0133 (segunda versão da Aldeia) fica escondida sob a PF0033 (`same_place`).

| Arquivo | Hash |
|---|---|
| Correções | `0ce28bb58309` |
| Classificação | `93d2861d5dbe` |
| Mapa | `f41e53693b34` |
| Estado (`INFAIWMS.lua`) | `16f2c5c6afdb` |
| Módulo (`M_INFAIA.lua`) | `2130b93bcc41` |
| Cópia migrada | `000000057-S3D-ESTADO-MAPA0021F2` |

**O resultado no mapa gerado:**
- 193 áreas com bits;
- a rede só por terra é um grupo só, de 186 localidades. Saíram o mosteiro e a Planície, e a PF0133 ficou escondida;
- no mapa gerado, as segundas versões começam com os bits 0.

**A prova no jogo.** O atalho de laboratório da S3i (`M_INFAWM.lua`, `INFAWM.menu` e `INFAWMRQ.lua`, só no override e só para esta prova) faz a troca de Silwaned uma vez, como o PF0A80.bcs faz, e anota os bits das duas versões a cada 10 s.

- **A primeira tentativa (`s3m-silwaned-1`) não vale.** A troca rodou no primeiro save carregado, que tinha o mapa antigo e no qual o módulo não escrevia nada. Depois veio a carga da cópia, com os bits do disco. O mantenedor viu um ícone só, mas as duas versões ficam no mesmo ponto (1802, 2104), e um ícone cobria o outro.
- **Um resto de estado na cópia:** a PF0A80 vinha com os bits 3. São bits que o módulo antigo deu a ela quando ainda era localidade, antes da S3i. O módulo nunca tira bits. O mapa gerado a traz com 0, então um jogo novo não tem esse resto.
- **A segunda tentativa (`s3m-silwaned-2`)** só roda quando o módulo já casou o mapa (`INFAI_WMS_State.matched`). Na cópia, com o jogo aberto:

```
INFAI-WM s3m-silwaned-2 antes | PF0080 | 7 | PF0A80 | 3
INFAI-WM s3m-silwaned-2 troca pedida
INFAI-WM s3m-silwaned-2 END ok
INFAI-WM bits | PF0080 4 | PF0A80 3      (5 leituras seguidas, uma a cada 10 s)
```

A PF0080 perde os bits 1 e 2 e fica assim: o módulo, que antes os devolvia, não escreve mais nada nela. O teste `test_the_mod_s_later_version_keeps_the_first_closed` falha com o módulo anterior e passa com o novo.

**O que fica de fora:** os saves de laboratório antigos podem ter segundas versões com bits de antes da S3i. Nesses saves, a primeira versão fica como está. Ela só não recebe bits novos.

**A limpeza:** o atalho saiu do override, com o jogo fechado, e foi guardado em `staging\probe-p51d\s3m-retirado` (2026-12-10).

## 5. O aviso do `rebind_caches.py`

**O problema:** a cada instalação, o `build_world_map.py` e o `tlk_world_labels.py` avisavam que "a impressão da instalação mudou" e pediam o `rebind_caches.py`.

**O que a leitura mostrou (2026-12-10):**
- **O que entra na impressão:** o executável, o `chitin.key`, as DLLs e os `dialog*.tlk`. O override não entra, só o hash do modpack.
- **O mapa:** fica no override, então instalá-lo não muda a impressão. O aviso do `build_world_map.py` era falso.
- **O `dialog.tlk`:** muda a impressão. A de agora é `1abff6192ca1`, contra `cfd57019b64d` da build curada, por causa das legendas acrescentadas ao `dialog.tlk` em pt-BR.
- **O que segue a build curada:** as ferramentas do atlas usam a `build_fingerprint` da classificação, e não a impressão ao vivo. Da build `cfd57019` só existe a pasta `knowledge` do atlas, e nenhum cache da enciclopédia, de recursos ou de criaturas. O rebind só criaria uma cópia que ninguém lê, e outra a cada reinstalação do `dialog.tlk`.

**A correção:**
- o `build_world_map.py` não avisa mais;
- o `rebind_caches.py` ganha a função `other_caches(fp)`, que lista os caches das outras ferramentas (enciclopédia, recursos e criaturas) que existem para a build;
- o `tlk_world_labels.py` só pede o rebind quando essa lista não está vazia. Senão, diz que o atlas segue a build curada;
- o teste `test_only_the_other_tools_caches_ask_for_a_rebind` cobre a regra.

Hoje a lista da build `cfd57019` está vazia, então nenhum rebind foi feito.
