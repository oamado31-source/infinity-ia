# CR-2026-054: a Louvação no lugar da Oração (ADR-0160, D4)

Estado: aprovada pelo mantenedor em 2026-12-15 ("CR curta"). Já provada no jogo na S3u (`docs/evidence/S3u-2026-12-15-posto-pecas-3-a-5.md`).

Baseline: ADR-0160 no `main` (`e20a96f`).

## Motivo

A D4 da ADR-0160 diz que, na traição, Lhorvak lança "Oração em si mesmo e Imobilizar Pessoa no inimigo mais próximo". O BG2 não tem a Oração:
- a leitura dos nomes pt-BR das magias de sacerdote do 2º e do 3º círculo no `dialog.tlk` da build (2026-12-15) não achou nenhuma Oração;
- o 3º círculo vai de `SPPR301` (Animar os Mortos) a `SPPR319` (Invocar Insetos);
- no 2º círculo está a Louvação (`SPPR203`). No AD&D, a Oração é a versão mais forte da Louvação.

A quest de teste e a ficha local do Helmuth já usam a Louvação, e foi ela que saiu na prova S3u, com o `CAST` confirmado às 01:04:19 de 2026-12-15.

## Mudança

**A D4 passa a ser:** Lhorvak lança a **Louvação (`SPPR203`) em si mesmo** e **Imobilizar Pessoa (`SPPR208`) no inimigo mais próximo**. Depois, o `PRIEST1` segue com Comando e Imobilizar Pessoa, como antes.

O resto da ADR-0160 não muda. Nenhum código muda: o `cast` da quest e a ficha local já estão assim, e o verificador da quest confere que a magia está na ficha.

## Efeito

A pendência da evidência S3u ("A D4 diz Oração, mas a quest usa `SPPR203`") fica resolvida por esta CR.
