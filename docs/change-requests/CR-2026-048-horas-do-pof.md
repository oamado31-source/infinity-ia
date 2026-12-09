# CR-2026-048: as horas do PoF, a regra da maior hora (ADR-0158)

Estado: aprovada pelo mantenedor em 2026-12-08; prova S3k aprovada no jogo.

Baseline: S3j no main (#123, `3e2b784`).

REQ-WORLD-015/016/021.

## Motivo

- **Ligações repetidas.** O PoF tem três pares com dois registros para o mesmo destino, com horas diferentes. O caso mais visível é a Cidade dos Sacerdotes (PF0029) a Athkatla, com 24 h e 160 h.
  - Na prova S3i, o motor mostrou Águas Profundas a Athkatla em 300 h, pelo registro de 160 h. A simulação dava 164 h, pelo de 24 h.
  - Nenhum modelo simples reproduz qual dos dois registros o motor escolhe.
- **Pares assimétricos.** Em outros pares, a volta não bate com a ida. Às vezes a diferença é grande, como Águas Profundas → Castelo das Colinas Esquecidas, com 12 h na ida e 60 h na volta.
- **Um atalho de mão única.** O Desfiladeiro (PF0066) → Águas Profundas leva 24 h, mas a Floresta Alta, colada nele, fica a 60 h.
- **A ADR-0158** (item 5) manda corrigir por CR o que o cânone mostra muito errado.

### Por que não pelas milhas

- O mapa do BP-BGT não é em escala e tem recortes, como Athkatla e Neverwinter. A proporção entre horas e pontos do mapa vai de 0,04 a 0,26.
- Os lugares do PoF são criações do mod, então não há milhas do cânone para eles.
- Por isso a regra é de coerência entre as próprias horas do mod.

## A regra da maior hora

Quando um par do PoF tem duas horas diferentes, seja por registro repetido ou por ida e volta, e uma é 1,5 vez a outra ou mais, as duas direções ficam com a maior. Assim o PoF nunca vira atalho. Abaixo de 1,5, fica como o mod fez.

## Diff

Em `knowledge/geography/1369-DR/correcoes-mapa.v1.json`, no `retime`. O `retime` grava as horas nos dois sentidos e em todos os registros do par.

| Par | Antes | Depois |
|---|---|---|
| Cidade dos Sacerdotes (PF0029) ↔ Athkatla (AR0020) | ida 24 e 160 (repetida), volta 144 | 160 |
| Floresta (PF0061) ↔ Athkatla | ida 160 e 180 (repetida), volta 120 | 180 |
| Montanhas do Pôr do Sol, segunda versão (PF8100) → Baldur's Gate (PF0020) | 8 e 180 (repetida) | 180 |
| Águas Profundas (PF0064) ↔ Castelo das Colinas Esquecidas (PF0012) | ida 12, volta 60 | 60 |
| Cidade dos Sacerdotes ↔ Aldeia (PF0065) | 20 e 40 | 40 |
| Athkatla ↔ Caça aos Trolls (PF0069) | 80 e 140 | 140 |
| Floresta Alta (PF0026) ↔ Floresta de Turlang (PF0003) | 20 e 12 | 20 |
| Caverna de Trademeet (PF0001, lugar de quest) ↔ Athkatla | 8 e 20 | 20 |
| Vale (PF0058, lugar de quest) ↔ Docas de Targos (PF0025) | 8 e 4 | 8 |
| Desfiladeiro (PF0066) → Águas Profundas, só ida | 24 | 100: 40 até a Floresta Alta + 60 dela até Águas Profundas |

**O efeito, pela simulação.** A simulação só aproxima o motor (ver a S3i), e o número depende de quais áreas estão abertas.

| De Águas Profundas a | Antes | Depois, com os bits do arquivo | Depois, com todas as localidades abertas |
|---|---|---|---|
| Athkatla | 164 | 280 | 212, pelas duas Baldur's Gates e pelas 48 h do EET entre Beregost e Athkatla |
| Castelo das Colinas Esquecidas | 12 | 60 | 60 |
| Desfiladeiro | — | 100 | 100 |
| Baldur's Gate, Neverwinter e Castelo Lança-de-dragão | 140, 76 e 128 | sem mudança | sem mudança |

O cânone dá umas 292 h de Águas Profundas a Athkatla. A escala do EET em volta de Baldur's Gate já estava anotada como pendência.

## Fica como está

- **Os 25 pares do PoF com diferença abaixo de 1,5.**
- **As ligações repetidas do BG1 e do SoD**, como Cloakwood e a Travessia do Caminho da Costa. São do próprio jogo.
- **Kuldahar.** As horas vêm do mapa do IWD1 no BP-BGT, e os livros lidos não dão milhas para a Mão Decepada, as Profundezas de Dorn ou o Dente do Wyrm.
  - Fica anotada uma incoerência: Kuldahar → Dente do Wyrm direto dá 384 h, contra 112 h pelas Profundezas de Dorn.
  - As Profundezas de Dorn são lugar de quest fechado, então hoje o motor não passa por elas.

## Riscos e mitigação

- **Risco:** algumas viagens do PoF ficam mais longas.
- **Mitigação:** as horas novas são as do próprio mod, na direção mais longa. Não entra nenhuma hora inventada, exceto a do Desfiladeiro, que é a soma de duas ligações do mod.

## Migração

Os saves são regravados com o mapa novo, como na ADR-0159.

## Aceite

Na prova S3k, o mapa mostra o Castelo das Colinas Esquecidas a 60 h e o Desfiladeiro a 100 h de Águas Profundas, e Athkatla entre 212 e 300 h. Baldur's Gate, Neverwinter e o Castelo Lança-de-dragão não mudam.
