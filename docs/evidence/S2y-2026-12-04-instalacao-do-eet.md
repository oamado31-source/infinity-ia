# Evidência S2y — O EET instalado no laboratório (2026-12-04)

**Gate:** P5.1b da SPEC-015 (CR-2026-045, plano em `docs/gamedata/atlas-p5-1-costa-da-espada.md`). Laboratório single-player.
**Resultado:** **aprovado.**
- O BG2EE-P1 virou a build com o EET: o EET, a interface do EET, o EEex 1.3.1, o LightingPack e os nossos três módulos.
- O jogo abre e um jogo novo começa em Candlekeep (BG2600).
- O P1 anterior está guardado em `C:\InfinityLab\BG2EE-P1-pre-eet`.

**Executado por:**
- **Claude Code:** a instalação, por SSH, com o jogo fechado.
- **O mantenedor:** baixou os jogos da GOG e provou no jogo.

## A instalação

| Passo | O que foi feito | Resultado |
|---|---|---|
| Jogos do mantenedor | Instaladores offline da GOG, para Windows, 64 bits, na versão 2.7.3.0-s: o BG:EE e o Siege of Dragonspear. Os `.exe` têm assinatura válida da GOG. Instalação silenciosa em `C:\GOG Games\Baldur's Gate Enhanced Edition`. | Os dois logs registram "Installation process succeeded". O erro de janela no fim (`0xC000041D`) acontece sem área de trabalho e veio depois da instalação. `Baldur.exe` 2.7.3.0. |
| DLC Merger v2.1 (Argent77) | Baixado com permissão da release oficial do GitHub (1,4 MB). Componente 1 instalado no BG:EE, com `--use-lang pt_BR`. | "SUCCESSFULLY INSTALLED Merge Siege of Dragonspear DLC". A primeira tentativa parou esperando o teclado e foi refeita com o idioma e uma entrada vazia. |
| Cópia de segurança | O P1 foi renomeado para `BG2EE-P1-pre-eet`, com tudo: EEex, LightingPack, quests e saves de teste. O P1 foi recriado como cópia do P0. | O P0 é idêntico à instalação da Steam: mesmo `chitin.key`, mesmos `dialog.tlk` e sem override. |
| EET v15.0 (Gibberlings Three, GPLv3) | Baixado com permissão da release oficial (208 MB). `setup-EET.exe` com o caminho do BG:EE (`--args-list p`), `--use-lang pt_BR` e mensagens em inglês. Depois `setup-EET_end.exe` e o componente 0 de `setup-EET_gui.exe`. | "SUCCESSFULLY INSTALLED" nos três. Nenhum aviso de instalação. O `dialog.tlk` em pt_BR passou a ter 271.485 textos. |
| EEex e LightingPack | Reinstalados com os instaladores guardados na cópia de segurança, nos mesmos componentes: EEex #0 #0 e #0 #1, e LightingPack #0 #2. | `weidu.log` na ordem do EET: EET, EET_end, EEex, LightingPack, EET_gui. |
| Os nossos arquivos | Só a base do módulo: `M_INFAI.lua`, `M_INFAIA.lua`, `M_INFAIT.lua`, os menus `INFAIAM`, `INFAIP2` e `INFAITLK`, e os arquivos de plano vazios. | As quests e a tela do mapa-múndi ficam para depois: dependem dos textos novos e da coleta da build nova. |

## A falha na abertura e a correção

- **Sintoma:** com os nossos arquivos, o `Baldur.exe` caía ao abrir, com o código `0xC0000409` (três vezes no registro de eventos do Windows). O log do carregador, que veio desligado na configuração nova e foi religado (`LogFile=InfinityLoader.log`), terminava logo depois de o módulo das ações carregar.
- **Diagnóstico por metades:**
  - sem nenhum arquivo nosso, o jogo abriu;
  - com tudo menos o módulo de conversa, caiu;
  - sem o `M_INFAIA.lua`, abriu;
  - com o `M_INFAIA.lua` e a tela antiga do mapa-múndi, abriu.
- **Causa:** o módulo carregava o menu do mapa-múndi (`INFAIMUN`) dentro de um `pcall`. O menu não existia nessa build, e um menu ausente derruba o motor, o que o `pcall` não segura.
- **Correção:** `M_INFAIA.lua` agora só carrega um menu se o recurso existir (`EEex_Resource_Fetch(nome, "MENU")`). Vale para o `INFAIAM` e para o `INFAIMUN`. Um teste novo garante isso.
- **Prova:** com o módulo corrigido, o de conversa de volta e sem a tela do mapa-múndi, o jogo abriu. Os três módulos carregaram, e a telemetria passou a registrar.

## A prova final

- Jogo novo pela campanha padrão do EET (BG1).
- A telemetria registra `host.current_area_id = BG2600` (Candlekeep), com o relógio andando.
- O log tem um único erro de Lua, e ele é do próprio menu do jogo, na criação de personagem (`prepareSounds`, "invalid order function for sorting"). Não vem do nosso código, e o jogo seguiu normalmente.

## Disco e arquivos na VM

- **Espaço livre:** cerca de 5 GB.
- **Instaladores apagados:** as cópias da GOG na VM; os originais ficaram no Mac do mantenedor.
- **Dumps:** os do crash da P6.2 foram apagados com permissão.
- **Fica na VM:** os instaladores do DLC Merger e do EET, em `C:\InfinityLab\staging`.

## O que vem a seguir (P5.1c)

1. A coleta da build nova: inventário, o mapa regional do EET e as áreas do BG1 com o prefixo BG.
2. A curadoria da primeira localidade da Costa da Espada.
3. As homologações de Amn e do Tethyr refeitas nesta build.
4. O instalador das quests, com os números de texto novos.
