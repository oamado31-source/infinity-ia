# CR-2026-047 — As horas das ligações do PoF no Norte (ADR-0158, fatia 3b)

Estado: aprovada pelo mantenedor (2026-12-08), na curadoria em blocos da fatia 3b.

Baseline: fatia 3a no main (#118, `6c334d0`).

REQ-WORLD-015/016/021.

Motivo:
- A fatia 3a pôs as Docas de Targos (PF0025) e Easthaven (PF0047) no Norte, nas coordenadas do Icewind Dale.
- As ligações do PoF que saem delas não mudaram. Com isso, Easthaven fica a 100 h de Águas Profundas.
- Pela Estrada Alta e pela rota de caravanas da Espinha do Mundo, o caminho soma 220 h.
- A ADR-0158 (item 5) manda corrigir por CR o que o cânone mostra muito errado.

Diff, em `knowledge/geography/1369-DR/correcoes-mapa.v1.json` (`retime`, em cada sentido que existe no arquivo; várias ligações do PoF são de mão única):

| Ligação | Antes | Depois | Conta |
|---|---|---|---|
| Easthaven (PF0047) → Águas Profundas (PF0064), só nesse sentido | 100 h | 220 h | 8 + 108 + 16 + 12 + 76, pelas estradas novas |
| Easthaven (PF0047) ↔ Athkatla (AR0020) | 440 h | 512 h | 220 + 140 até Baldur's Gate + 152 até Athkatla |
| Docas de Targos (PF0025) → Baldur's Gate do PoF (PF0020), só nesse sentido | 220 h | 352 h | 212 até Águas Profundas + 140 |
| Docas de Targos (PF0025) ↔ Athkatla (AR0020) | 440 h | 504 h | 212 + 140 + 152 |

Fica como está: Docas de Targos ↔ PF0059, 400 h, porque o cânone não dá base para mudar.

A calibração:
- **A âncora:** a ligação do PoF entre Águas Profundas e Baldur's Gate tem 140 h. *The Savage Frontier* (p. 7) dá 32 dias de carroça para esse trecho. Daí, 4,375 h por dia de carroça.
- **As milhas:** 12 milhas por dia de carroça (DMG 2e revisado). Daí, 0,365 h por milha.

Riscos:
- as viagens longas do PoF ficam mais demoradas;
- quem já tinha decorado as horas antigas estranha.

Mitigação:
- as horas novas são a soma do caminho por terra, e o atalho do PoF deixa de ser mais rápido que a estrada;
- a migração dos saves (`links_fingerprint`) leva as horas novas aos saves no mapa da 3a.

Migração: os saves no mapa da fatia 3a são regravados com o mapa novo, como na ADR-0159.

Aceite: na prova S3g, a viagem de Easthaven a Águas Profundas mostra cerca de 220 h.

Fora:
- as viagens por mar e o preço da passagem de barco ficam para a fatia do mar;
- PF0059.
