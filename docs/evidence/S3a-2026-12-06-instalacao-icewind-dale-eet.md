# Evidência S3a — Icewind Dale I e II instalados no EET (2026-12-06)

**Gate:** P5.2b da SPEC-015. CR-2026-046; plano em `docs/gamedata/atlas-p5-2-icewind-dale.md`. Laboratório single-player.
**Resultado:** **aprovado.**
- O BG2EE-P1 foi reconstruído a partir do P0 (D4) e virou a build com o EET mais o Icewind Dale I e II.
- O jogo abre, o EEex e os três módulos do Infinity AI carregam, e um jogo novo começa em Candlekeep (BG2600), com a telemetria ativa.
- O P1 com o EET anterior está guardado em `C:\InfinityLab\BG2EE-P1-eet`.

**Executado por:**
- **Claude Code:** a instalação, por SSH, com o jogo fechado.
- **O mantenedor:** autorizou os downloads e provou no jogo.

## A preparação (P5.2a)

Registrada na seção 6 do plano. Em resumo:
- O disco virtual cresceu para 90 GB, e o volume novo está montado em `C:\InfinityLab\vol2`.
- `C:\InfinityLab\BG2EE-P1` é uma junção para `vol2\BG2EE-P1`, que começou como cópia exata do P0.
- Os três mods foram baixados como zip, do commit fixado, com os SHA-256 registrados no plano.

## A instalação

Todos os mods saíram com "SUCCESSFULLY INSTALLED". Os argumentos comuns foram `--use-lang pt_BR --no-exit-pause --skip-at-view --noautoupdate`.

| Ordem | Mod | Idioma e componente | Duração | Textos no `dialog.tlk` |
|---|---|---|---|---|
| 1 | EET v15.0 (G3) | `--language 0 --force-install 0`, `--args-list p` com o BG:EE da GOG | 23 min (20:33 → 20:56) | 271.485 |
| 2 | IWD1_EET 1.2 (`58d69b28`) | `--language 1` (English) `--force-install 1` | cerca de 2,5 min | 282.184 |
| 3 | IWD2_EET 1.1 (`e3edc8be`) | `--language 1 --force-install 0` | cerca de 5 min | 297.956 |
| 4 | IWD_EET_End 1.0 (`ae5728f9`) | `--language 1 --force-install 0` | menos de 1 min | 298.063 |
| 5 | EET_end | `--language 0 --force-install 0` (instalação padrão) | cerca de 2,5 min | — |
| 6 | EEex v1.3.1 | `--force-install-list 0 1` | segundos | — |
| 7 | LightingPack v3.2 | `--force-install 2` | segundos | — |
| 8 | EET_gui | `--force-install 0` (Siege of Dragonspear) | segundos | — |
| 9 | Os nossos arquivos | Os 17 arquivos do override do `BG2EE-P1-eet`, idênticos aos da P5.1d (`M_INFAIA.lua` `cfd807a51ab1`). `LogFile=InfinityLoader.log` religado no `InfinityLoader.ini`. | — | — |

O `weidu.log` final, na ordem: EET, IWD1_EET #1 #1, IWD2_EET #1 #0, IWD_EET_End #1 #0, EET_end, EEex #0 e #1, LightingPack #2, EET_gui.

**Os mods do Icewind Dale não têm tradução para o português.** Os textos novos entram em inglês no `dialog.tlk` em pt_BR.

## O que deu errado e como se resolveu

- **O autoextraível do EET abre o instalador sozinho.**
  - **O que acontece:** depois de extrair, o `EET-v15.0.exe` (SFX RAR) roda o `setup-EET.exe` sem argumentos. Esse processo para na pergunta de idioma, e o `Start-Process -Wait` do script fica esperando por ele. Perdemos 40 minutos assim; nada foi instalado nesse tempo.
  - **O que se fez:** encerrar o processo sem argumentos. Depois disso o script seguiu para a instalação certa.
  - **Para a próxima vez:** extrair o SFX sem executar, ou vigiar desde o primeiro minuto. Daqui em diante, toda instalação longa rodou com um vigia que avisa se o log do WeiDU parar.
- **Nomes de arquivo em cirílico nos zips.** O `tar.exe` do Windows pulou 8 entradas com nome ilegível:
  - uma imagem de referência em `iwd2_eet/kits/images`, que é arte-fonte com `.jpg` e `.psd`;
  - sete rascunhos do autor em `iwd_eet_end/my_mod`, um mod auxiliar que não é instalado (cópias de biblioteca, planilha e save).

  Nenhum desses arquivos é usado pelos `.tp2` instalados.
- **Uma retomada pulou os mods.** A lista de mods, passada por `-File`, chegou ao script como um texto só. A correção foi chamar o script com `-Command` e um array.

## A prova no jogo

- O jogo foi aberto pelo `InfinityLoader.exe` do BG2EE-P1 às 21:14, e um jogo novo começou na campanha do BG1.
- Os módulos carregaram: `INFAI-ACT-DEBUG modulo carregado`, `INFAI-TALK-DEBUG modulo carregado; tecla F9` e a telemetria `INFAI-P2` a cada 5 s.
- A telemetria registra `host.current_area_id = BG2600`, com o relógio andando (`game_time` de 31.701 a 31.777) e `party.companion_ids = []`.
- **Erros no log:** só duas músicas ausentes (`mx1602.mus`, `mx2202.mus`), o mesmo ruído das builds anteriores. O erro de Lua do menu de criação de personagem que aparecia na S2y não apareceu desta vez.

## Impressões da build

Hash: os primeiros 16 dígitos do SHA-256.

| Arquivo | Bytes | Hash |
|---|---|---|
| `chitin.key` | 1.276.111 | `0232e29738bee998` |
| `weidu.log` | 940 | `2ace46cd3d5454f8` |
| `lang\pt_br\dialog.tlk` | 27.847.063 | `ada3a912965eea51` |
| `override\worldmap.wmp` | 438.344 | `ef97da8f29c3e40f` |
| `override\CAMPAIGN.2DA` | 3.809 | `bb3e7ab9494305df` |
| `Baldur.exe` | 7.202.696 | `b51093a49140b2b8` |

- **Tamanho:** 56.133 arquivos e 10,63 GB.
- **Recursos:** 356 BIFFs; 23.055 arquivos no override, entre eles 174 áreas `ID*.ARE` do Icewind Dale.
- **Espaço livre:** 12,7 GB no `vol2` e 5,6 GB no C:.
- **O `build_fingerprint` formal** do registry sai na coleta (P5.2c), como na P5.1c.

## Como se chega ao Icewind Dale nesta build

O Icewind Dale não vira uma campanha separada; o `CAMPAIGN.2DA` continua com SOA, TOB, BG1, SOD, BP1, BP2 e TUT. O IWD_EET_End encaixa a viagem na história do BG1, pelos scripts que acrescenta às áreas:
- depois que o Mulahey morre, aparecem em Nashkel três personagens: Veleta, Relesin e Poris;
- antes do capítulo 7, uma mensageira (`fcsherri`) aparece nas tavernas da Costa da Espada.

As áreas do Icewind Dale usam o prefixo `ID`; Easthaven, por exemplo, é `ID1000`. Para a coleta e a homologação, o caminho provável é um atalho de laboratório, como o da P5.1d. Isso fica decidido na P5.2c.

## Disco e arquivos na VM

- **Fica em `vol2\downloads`:** os três zips. Podem sair depois da P5.2d, com permissão.
- **Fica no laboratório:** o `BG2EE-P1-eet` (6,35 GB, no C:) e o `BG2EE-P1-pre-eet` (3,69 GB).

## O que vem a seguir (P5.2c)

1. A coleta da build nova: o inventário, o `build_fingerprint`, o mapa regional com as áreas `ID`, e se elas estão no mesmo WORLDMAP do EET.
2. As decisões D5 (o período) e D6 (a primeira localidade).
3. O caminho de laboratório até o Icewind Dale.
