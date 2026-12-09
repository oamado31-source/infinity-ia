# CR-2026-049: a escala do EET entre Baldur's Gate e Amn (ADR-0158)

Estado: aprovada pelo mantenedor em 2026-12-08; prova S3l aprovada no jogo em 2026-12-09.

Baseline: CR-2026-048 no main (#124, `16b2527`).

REQ-WORLD-015/016/021.

## Motivo

**Duas ligações chegam a Athkatla vindas do norte, e o cânone discorda das duas:**

| Trecho | Horas hoje | De onde |
|---|---|---|
| Beregost → Athkatla | 48 h: 16 h até Nashkel + 32 h de Nashkel a Athkatla | EET |
| Baldur's Gate → Athkatla | 152 h na ida, 140 h na volta | PoF |

- **A diferença:** a ligação do PoF leva três vezes o caminho do EET, então quem viaja chega por caminhos com horas muito diferentes.
- **O efeito na CR-2026-048:** as somas da CR-2026-047, de Easthaven e das Docas de Targos a Athkatla, contavam as 152 h do PoF.

## O cânone

| Fonte | O que dá | Horas, pela calibração de 0,365 h por milha |
|---|---|---|
| *Forgotten Realms Campaign Setting* (caixa de 1993), PDF p. 128 | Amn fica 200 milhas ao sul de Beregost, pela Estrada do Comércio | Beregost → Athkatla: 73 h |
| Pôster da mesma caixa (PDF p. 331–332), medido na escala da âncora: Águas Profundas → Baldur's Gate = 140 h | As distâncias pela Estrada do Comércio | Baldur's Gate → Athkatla: 89 h; Beregost → Athkatla: 54 h; Baldur's Gate → Castelo Lança-de-dragão: 71 h |

- **A conclusão:** de Baldur's Gate a Athkatla são umas 90 a 110 h. O EET fica um pouco curto, e o PoF muito longo.
- **Uma dúvida no texto:** a caixa diz "Amn". Pode ser o país ou a antiga cidade de Amn, na Estrada do Comércio. O pôster serve de segunda conferência e dá a mesma faixa.

## Diff

Vai em `knowledge/geography/1369-DR/correcoes-mapa.v1.json`, no `retime`. O `retime` grava as horas nos dois sentidos e em todos os registros do par.

| Par | Antes | Depois | Conta |
|---|---|---|---|
| Nashkel (BG4800) ↔ Athkatla (AR0020) | 32 | **56** | Beregost → Athkatla: 16 + 56 = 72 h, as 200 milhas da caixa |
| Baldur's Gate do PoF (PF0020) ↔ Athkatla | 152 na ida, 140 na volta | **96** | O caminho do EET: Baldur's Gate → Beregost em 24 h, mais 72 h |
| Easthaven (PF0047) ↔ Athkatla | 512 (CR-2026-047) | **456** | 220 + 140 + 96 |
| Docas de Targos (PF0025) ↔ Athkatla | 504 (CR-2026-047) | **448** | 212 + 140 + 96 |

**O efeito, pela simulação** (todas as localidades abertas):

| De → a | Antes | Depois |
|---|---|---|
| Beregost → Athkatla | 48 | 72 |
| Baldur's Gate → Athkatla | 72 | 96 |
| Águas Profundas → Athkatla | 212 | 236 |
| Águas Profundas → Encontro Comercial | 228 | 252 |
| Baldur's Gate → Beregost, Castelo Lança-de-dragão e Águas Profundas | 24, 80 e 140 | sem mudança |

## Fica como está

- **As horas de dentro do BG1/EET.** Baldur's Gate → Beregost em 20 a 24 h, contra as 35 h do pôster, é a compressão do próprio jogo para a aventura do BG1. Esticá-las mudaria o ritmo de toda a campanha do BG1.
- **As horas do SoD.** Baldur's Gate → Castelo Lança-de-dragão em 80 h bate com o pôster (71 h).

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Ir de Beregost a Amn fica 24 h mais longo | É a distância dos livros. A ligação continua sendo a do EET, com a mesma entrada e os mesmos encontros |
| A estimativa pelo pôster pode errar | Ela fica marcada como `estimate`. A caixa dá a mesma faixa por outro caminho |

## Migração

Os saves são regravados com o mapa novo, como na ADR-0159.

## Aceite

Na prova S3l, o mapa precisa mostrar:
- de Beregost, Athkatla a 72 h;
- de Águas Profundas, Athkatla perto de 236 h.

Baldur's Gate, Beregost, Neverwinter e o Castelo Lança-de-dragão não mudam.
