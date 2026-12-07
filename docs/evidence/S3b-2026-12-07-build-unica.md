# Evidência S3b — a build única com os pacotes verificados (2026-12-07)

**Gate:** a build única pedida pelo mantenedor em 2026-12-06. Ela substitui a homologação build por build (a P5.2d está suspensa). Pacotes, decisões e ordem estão em `docs/gamedata/atlas-pacotes-verificacao.md`. Laboratório single-player.

**Resultado:** **aprovado.**
- O jogo abre e carrega o EEex e os módulos do Infinity AI.
- Um jogo novo começa em Candlekeep (BG2600), com a telemetria ativa.

**Ainda não testado:** a coleta e o teste único no jogo (Easthaven, Neverwinter, Costa da Espada, Amn e Tethyr).

**Executado por:**
- **Claude Code:** a instalação, por SSH, com o jogo fechado.
- **O mantenedor:**
  - autorizou os downloads e o crescimento do disco;
  - confirmou a remoção das builds `BG2EE-P1-eet` e `BG2EE-P1-pre-eet`;
  - fez a prova no jogo.

## A preparação

**O disco virtual cresceu de 90 para 120 GB.**
- Antes de mexer no disco, foi feita uma cópia APFS da VM inteira (`Windows 11 64-bit Arm.pre-p53.vmwarevm.bak`, no Mac).
- **A VM precisa estar desligada, não suspensa.** Fechar a janela do Fusion suspende a VM. Com a VM suspensa, ou com o Fusion aberto, o `vmware-vdiskmanager` recusa o disco com "Failed to analyze snapshot chain".
- **O `.vmx` é criptografado; o disco, não.** Por isso o crescimento é feito numa cópia só dos `.vmdk`, numa pasta à parte. Depois voltam para a VM só o descritor e os 8 extents novos (`s025` a `s032`). Os 24 extents antigos não mudaram.
- No Windows, a partição 5 (`vol2`, InfinityLab2) foi estendida de 26 para 56 GB.

**A VM mudou de IP:** agora é 192.168.150.131. Antes de confiar no IP novo, a chave do host foi conferida: é a mesma dos IPs antigos.

**O BG:EE com o Drizzt Saga:**
- O BG:EE da GOG foi copiado para `vol2\BGEE-P53`. O `chitin.key` tem o mesmo hash do original (`72cd788c1c1e`), e a cópia já tem o DLCMERGER.
- O Drizzt Saga (commit `9d818440`) foi instalado nessa cópia.
  - **Componente:** 0, a versão padrão, com as áreas ligadas por gatilhos de viagem.
  - **Idioma:** English, gravado no `dialog.tlk` pt_BR (72.068 textos).
- O BG:EE original da GOG não foi tocado.

**O P1 novo:**
- `vol2\BG2EE-P53` é uma cópia do P0.
- A junção `C:\InfinityLab\BG2EE-P1` foi trocada para apontar para ele.
- A build anterior (EET com Icewind Dale, da S3a) continua intacta em `vol2\BG2EE-P1`, como reserva.

## A instalação

Todos os pacotes saíram com "SUCCESSFULLY INSTALLED".
- **Argumentos comuns:** `--use-lang pt_BR --no-exit-pause --skip-at-view --noautoupdate`.
- **WeiDU:** os pacotes do passo 5 em diante usaram o WeiDU 251 (o do Seatower), passando o `.tp2` explicitamente. O EET, os mods do IWD e os da finalização usaram o próprio instalador.

| Ordem | Pacote | Idioma e componentes | Horário (VM) | Textos no `dialog.tlk` |
|---|---|---|---|---|
| 1 | EET v15.0, importando o `BGEE-P53` | `--language 0 --force-install 0`, `--args-list p` | 05:36 → 05:58 | — |
| 2 | IWD1_EET 1.2 | `--language 1`, #1 | 05:58 → 06:01 | — |
| 3 | IWD2_EET 1.1 | `--language 1`, #0 | 06:01 → 06:05 | — |
| 4 | IWD_EET_End 1.0 | `--language 1`, #0 | 06:05 → 06:06 | — |
| 5 | Balduran's Seatower v1.0_beta260923 | English, #0 | 06:06 → 06:08 | — |
| 6 | DSotSC v4.2 | #0 (sem os componentes de magia) | 06:08 | — |
| 7 | NTotSC 5.0.0 | #0 | 06:08 → 06:09 | — |
| 8 | BG Travel v2.1 | English, #661 (versão mínima) | 06:09 | — |
| 9 | Southern Edge v6.0 | English, #0 (sem mexer nos saves) | 06:09 | — |
| 10 | Call of the Lost Goddess v3.4 | **pt-BR (#6)**, só o #0 (sem retratos nem voz por IA) | 06:09 → 06:10 | 311.508 |
| 11 | Tales of the Deep Gardens 12.97 | English, #0 (sem mexer nos saves) | 06:10 | 312.750 |
| 12 | Throne of the Mad God 2.6 | **pt-BR (#5)**, #0 | 06:10 → 06:11 | 314.415 |
| 13 | The Journey to the Whin Hill v1.4 | English, #0 (sem mexer nos saves; sem Afu-Zuuvi) | 06:11 → 06:12 | 314.565 |
| 14 | Eilistraee's Song v7.5.2 | English, #0 (sem mexer nos saves) | 06:12 | 315.344 |
| 15 | Paladins of Faerûn Quest Pack v3.3 | English (#1), #0 | 06:12 → 08:31 (ver abaixo) | 318.775 |
| 16 | NWNforBG 1.00 (`f01fd3dd`) | **português (#8)**, #0, #10 (locais no mapa BP-BGT), #20 (campanha dedicada) | 08:35 → 08:42 | — |
| 17 | PlanescapeAreas 0.01 (`a22482ee`) | English, #0 | 08:42 | 338.480 |
| 18 | BP-BGT-Worldmap v13.1.1 | English, #0. O próprio mod impôs o mapa huge. | 08:42 → 08:46 | 338.582 |
| 19 | EET_end | instalação padrão | 08:46 → 08:51 | — |
| 20 | EEex v1.3.1 | #0 e #1 | 08:51 | — |
| 21 | LightingPack | #2 | 08:51 | — |
| 22 | EET_gui | #0 (Siege of Dragonspear) | 08:51 | — |
| 23 | Os nossos arquivos | os 17 arquivos INFAI, vindos do override da build S3a; `LogFile=InfinityLoader.log` religado | 08:51 | — |

**Sobre os saves:** quatro mods oferecem a opção de corrigir os saves existentes. Ela grava direto no `worldmap.wmp` de todos os saves, inclusive nos da P5.1d, que a build de reserva também usa. Além disso, o BP-BGT troca o mapa logo depois. Por isso a escolha foi não corrigir. Se o teste usar saves antigos, a conversão (BP-BGT #3) se faz numa cópia.

**Sobre o mapa:**
- O `worldmap.wmp` final tem um mapa de 8500×6300 com 298 áreas.
- O BP-BGT avisou: "Huge worldmap 8500x6300 is required and will be installed". Isso se deve às áreas do extremo norte (Drizzt e IWD).

## O que deu errado e como se resolveu

- **O autoextraível do EET abriu o instalador sozinho, de novo.**
  - **O que aconteceu:**
    - É o mesmo caso registrado na S3a. A lição estava escrita e não foi aplicada.
    - O `setup-EET.exe` sem argumentos ficou parado na pergunta de idioma, de 01:15 a 05:34. Nada foi instalado nesse tempo.
    - A checagem seguinte do script falhou com o `weidu.log` ausente.
  - **O que se fez:**
    - Encerrar o processo sem argumentos.
    - Rodar o `setup-EET` direto, com os argumentos, numa cadeia que segue até o fim da build.
- **A conexão SSH caiu no meio da cadeia** ("No route to host", durante o PoF Quest Pack).
  - A cadeia continuou rodando na VM.
  - **Erro da retomada:** ao encerrar os PowerShell antigos para desligá-los da conexão morta, fechou-se o console do instalador do PoF.
  - **O estrago:**
    - O WeiDU do PoF já tinha terminado com sucesso. O que parou foi o `PoFQuestPack_Inst.bat` que o mod roda depois: ele estava descompactando os `.tiz` e já tinha feito 254 de 289.
    - A retomada também começou o NWNforBG sem perceber a falha. Ele foi parado ainda na cópia da pasta, sem nenhuma linha no `weidu.log` e sem backup.
  - **O conserto:**
    - Descompactar os 36 `.tiz` que faltavam (com `-f`, refazendo o `pf0780` interrompido) e conferir que os 289 têm `.tis`.
    - Converter os 7 `.ogg` de áudio, como faz o `.bat` do mod.
  - **Daqui em diante:** as etapas longas rodam num processo criado por WMI (`Win32_Process.Create`), com o log em arquivo. A queda do SSH não as afeta, e um vigia no Mac lê o log a cada 3 minutos.
- **O NWNforBG estava extraído pela metade.**
  - **O que aconteceu:**
    - O `tar.exe` do Windows abortou num nome de arquivo em cirílico, com erro fatal, e não extraiu o que vinha depois (`lib`, `tra`, `tis` e outras pastas).
    - O WeiDU parou em `lib/charset_wrapper.tph` e reverteu tudo, com 0 arquivos alterados.
  - **O que se fez:** a reextração com `System.IO.Compression`, que lê nomes UTF-8. Entraram 12.129 arquivos novos, sem falhas.
  - **De bônus:** apareceu a tradução em português, e o NWNforBG foi instalado com ela.
- **O BG Travel é um SFX RAR sólido.** Nem o `tar` nem o `7zr` o abrem. Ele foi extraído pelo próprio SFX (`-s -d`), numa pasta à parte, com um vigia para o caso de ele abrir um instalador sozinho. Não abriu.
- **Nomes em cirílico nos zips do IWD2_EET e do IWD_EET_End:** o `tar` pulou as mesmas entradas da S3a, que não são usadas pelos `.tp2`.

## A prova no jogo

- O jogo foi aberto pelo `InfinityLoader.exe` do BG2EE-P1 às 08:55, e um jogo novo começou na campanha do BG1.
- Os módulos carregaram: `INFAI-ACT-DEBUG modulo carregado` e `INFAI-TALK-DEBUG modulo carregado; tecla F9`.
- A telemetria `INFAI-P2` roda a cada 5 s.
  - Nos menus, os campos vêm `null`.
  - Em Candlekeep, registra `host.current_area_id = BG2600`, com o relógio andando (`game_time` de 31.503 a 31.704) e `party.companion_ids = []`.
- **Erros no log:** só as duas músicas ausentes de sempre (`mx1602.mus`, `mx2202.mus`).
- **O menu de campanhas do EET ganhou a do Neverwinter:** o `CAMPAIGN.2DA` tem SOA, TOB, BG1, SOD, BP1, BP2, TUT e NWN.

## Impressões da build

Hash: os primeiros 16 dígitos do SHA-256.

| Arquivo | Bytes | Hash |
|---|---|---|
| `chitin.key` | 1.280.354 | `9ce4e2245ef70798` |
| `weidu.log` | 2.659 | `4b8abe4e03a52df9` |
| `lang\pt_br\dialog.tlk` | 33.782.509 | `4e9b08f058f57a63` |
| `override\worldmap.wmp` | 628.352 | `89f2d7848a17649d` |
| `override\CAMPAIGN.2DA` | 4.273 | `06dcfd66c7ca9d5a` |
| `Baldur.exe` | 7.202.696 | `b51093a49140b2b8` |

- **Tamanho:** 131.573 arquivos e 18,75 GB.
- **Recursos:** 381 BIFFs e 50.877 arquivos no override.
- **Áreas no override, por prefixo (as maiores):**

  | Prefixo | Áreas | Origem provável |
  |---|---|---|
  | `BG` | 503 | — |
  | `NW` | 368 | Neverwinter |
  | `PF` | 289 | Paladins of Faerûn |
  | `QD` | 208 | — |
  | `ID` | 174 | Icewind Dale I |
  | `IW` | 116 | — |
  | `BD` | 76 | — |
  | `AC` | 62 | — |
  | `AR` | 53 | — |
  | `BS` | 45 | Seatower |
  | `DS` | 37 | — |
  | `F_` | 26 | Drizzt Saga |
  | `YS` | 21 | — |
  | `L#` | 20 | — |

  A atribuição de cada prefixo a um mod sai na coleta.
- **Espaço livre:** 9,1 GB no `vol2` e 16,3 GB no C:.
- **O `build_fingerprint` formal** do registry sai na coleta, como na P5.2c.

## O que fica para depois

- **A coleta** das áreas novas, como na P5.2c.
- **O teste único no jogo:** Easthaven, Neverwinter, Costa da Espada, Amn e Tethyr, com o atalho de laboratório onde não houver caminho pelo mapa.
- **Rever com o mapa BP-BGT:**
  - os bindings;
  - o atalho;
  - a ADR-0157 (D-P5). Uma ADR nova, se precisar.
- **A ADR dos Planos (D-P4):** a viagem para Sigil. As áreas já estão na build, mas ainda não há caminho até elas.
- **Limpeza, só com permissão do mantenedor:**
  - a build de reserva `vol2\BG2EE-P1`;
  - os zips do IWD;
  - as pastas extraídas em `vol2\mods`;
  - a cópia `pre-p53` da VM no Mac.
