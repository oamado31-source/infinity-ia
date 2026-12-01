# Evidência S2q — A quest dos reféns completa, no jogo (2026-11-30 a 2026-12-01)

**Gate:** etapa 1, single player, saves descartáveis. A quest "Os Reféns da Estrela de Waukeen" (local, `~/.infinity-ai/quests/local/`) na Coroa de Cobre (AR0406), nas Docas (AR0300) e nas áreas nossas do navio (IA0002 a IA0004).
**Resultado:** **aprovado no laboratório ARM64/VM.** A quest foi do aceite à entrega, com os reféns vivos.

**Executado por:** mantenedor, no jogo (cópia `BG2EE-P1`, campanha `lab-s1f`), e Claude Code.

**Decisões em teste:**
- ADR-0153, as quests no diálogo do jogo;
- ADR-0152, o alarme e a falha;
- CR-2026-038 e CR-2026-039.

## O que passou

| # | Etapa | No jogo | Log |
|---|---|---|---|
| 1 | **Oferta** | Doran entra pela porta e anda até o balcão. O diálogo do jogo tem três falas e, no pedido, três respostas: aceitar, perguntar a recompensa ("duas mil moedas... só quando os reféns voltarem vivos") e pensar. | `DO JOGO: aceite` |
| 2 | **Diário** | A quest aparece na aba Missões, com título e linhas. | — |
| 3 | **Tobin no cais** | Ele está lá desde o início da campanha. Antes do aceite, recusa; depois, oferece o barco à noite. | `DO JOGO: tobin`; `noite-no-cais` |
| 4 | **Barco a remo** | Tobin vai junto e espera lá. No barco, o grupo não é visto. | `a-bordo` |
| 5 | **Emaranhar do barco** | Os piratas viram na hora em que a magia é conjurada. | `INFAI-DIAG magia do grupo (acao 95)`; `grupo provocado ... (5 virados)` |
| 6 | **Entrada furtiva** | Escondida, a Imoen não é vista. Quando sai das sombras fora do barco, o convés vira. | `grupo provocado ... (visto em 1528.894)` |
| 7 | **Vigia do convés** | Vira hostil, grita "Intrusos! Às armas!" parado e só corre 3 s depois. A Imoen, escondida na escada, bloqueou a passagem dele. | `vigia gritando`; `vigia correndo` |
| 8 | **Batedor** | A Imoen passa sozinha pelo alçapão e o resto do grupo fica. As presenças do andar nascem pela mão dela. | `chegada preparada ... (area 1 -> 7)` |
| 9 | **Meio do navio** | Visto ao chegar, salvo quem desce escondido. O vigia sai da ponta oposta e corre ao alçapão do porão. | `grupo provocado: INFAI_PIRATA_MEIO (5 virados, visto)` |
| 10 | **Porão** | Os piratas e a capitã viram ao ver o grupo. O efreeti aparece, e os reféns sobrevivem. | `DEFEATED` de saelra; `ENTER IAEFREET` |
| 11 | **Ilvara livre** | Ela conta a verdade da garrafa no diálogo do jogo. | `DO JOGO: ilvara` |
| 12 | **Entrega** | Doran paga em nome da casa Argrim, pelo diálogo, e a quest vai para as concluídas. | `DO JOGO: ilvara, entrega` |

## O que apareceu no caminho, e a correção

Cada linha tem a sua entrada na tabela de achados da ADR-0152 ou da ADR-0153.

1. **Emaranhar não acordava ninguém.** O jogo só deixa hostil quem sofre dano.
   - O módulo lê a magia que o grupo lança em uma criatura nossa ou num ponto perto dela.
   - Quando um grupo nosso que luta é provocado, o módulo o vira na hora (`INFAIFGT.lua`).
   - É a única ação do módulo sem pedido do serviço, por decisão do mantenedor.
2. **O vigia ficava parado.** Depois, corria cedo demais, chegava à escotilha em 3 s e a missão falhava.
   - Ele passou para longe da escotilha, no convés e no meio.
   - Corre junto com o grupo, já hostil, e grita parado por 3 s antes de correr.
3. **A furtividade.**
   - Escondido ou invisível nunca é visto.
   - "Visto" passou ao módulo, que olha toda área com alguém do grupo, mesmo fora da tela: no convés, alguém fora do barco; no meio e no porão, em qualquer lugar.
4. **O batedor.**
   - O líder no ponto leva o grupo; outro membro passa sozinho.
   - Quem cria as criaturas é um membro do grupo naquela área.
5. **A demora do serviço.** Cada pedido ao jogo leva uns 8 s.
   - O que o grupo vê na hora vai antes do resto: alarme, fuga, hostilidade, ataque aos reféns e a criação de quem luta.
   - A gravação no save vem logo depois de um passo, mesmo com o jogo pausado.
   - A operação `WRITE` grava o diário e as variáveis num pedido só.
6. **A hostilidade parcial.** 4 de 5 piratas viraram, e o serviço travou o convés.
   - Basta um virar; o módulo repete a ordem em quem ficou calmo.
7. **O porão.** O efreeti nascia depois da luta e o ataque aos reféns saía minutos depois; numa rodada, Ilvara morreu.
   - A criação e a contagem do efreeti são urgentes.
   - O módulo manda os piratas aos reféns quando o grupo vira.
8. **O serviço mudo depois de um reinício.** O `INFAIFGT.lua` faltava na lista de arquivos voláteis da impressão dos mods.

9. **Os ajustes finais do mantenedor.**
   - O efreeti aparecia calmo: quem aparece depois do seu ponto passou a vir lutando.
   - Na entrega, Doran passou a voltar à porta por onde entrou e a sumir lá (`leave` `DOOR`).
   - Os dois ainda não foram vistos no jogo.

## Falhas vistas, como desenhadas

- **Alarme:** o vigia alcançou a escotilha, a quest falhou, e a falha apareceu na hora no registro de mensagens.
- **Refém perdido:** Ilvara morreu, a quest falhou, e Doran ficou desconfiado.

## Pendente

- **As últimas correções do módulo ainda não foram instaladas:** a ordem de ataque aos reféns só conta quando algum pirata a recebe, e a volta de Doran à porta. Entram na próxima vez que o jogo fechar. Na rodada final, o serviço repetiu a ordem de ataque, e ela valeu.
- **Não conferido no jogo:**
  - o ouro e o XP da entrega (2000 e 7500);
  - os nós do Tobin do barco na volta.

## Verificação do ramo

- A suíte passa inteira (821 testes, com `lupa` e `jsonschema`), e `pyflakes` não dá avisos.
- `check_historical_adrs` e `check_public_files` passam.
- Nenhum dado do jogo no repositório. As áreas, as criaturas, o `dialog.tlk`, os `DLG` e os planos ficam no laboratório (REQ-CANON-004, CR-2026-030).
