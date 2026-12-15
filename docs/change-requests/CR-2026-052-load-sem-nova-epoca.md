# CR-2026-052: o load que não muda a época (SPEC-003, REQ-STATE-002)

Estado: aprovada pelo mantenedor em 2026-12-14 ("ajuste o que for necessário" para testar sem reiniciar o serviço pelo terminal); provada no jogo em 2026-12-15: com o serviço ligado, dois loads da mesma cópia abriram os ramos `br-60c739f20ffb` e `br-887ab7f51045`, e a quest recomeçou nos dois.

Baseline: SPEC-003 no `main`; ramo `spec013-pecas-3-a-5` (PR #134).

## Motivo

**No segundo teste da traição, em 2026-12-14, os NPCs da quest sumiram.** O registro da campanha `lab-s1f` mostra o motivo:

| Hora (UTC) | Época | Tempo do jogo | O que foi |
|---|---|---|---|
| 17:52:30 | 0 | 360284 | o serviço abre o ramo `br-af7b9612e092` |
| 17:52:43 | 0 | 1314334 | a viagem até IA0010 |
| 19:08:22 | 0 | 360378 | o jogo reaberto e a cópia carregada |
| 19:09:38 | 0 | 360374 | a cópia carregada de novo |
| 19:20:27 | 0 | 360434 | a cópia carregada de novo |

- **A época não mudou:** o número de sessão do probe (`session_seq`) ficou 0 o tempo todo, com o jogo reiniciado e três loads.
- **O tempo voltou:** o tempo voltou para trás a cada load, mas o gravador só decidia ramo quando a época mudava.
- **A consequência:** o serviço continuou no ramo antigo, onde a traição já tinha acontecido. Lá, ele procurou o Garret, não achou e deu a quest como falhada, com o refém perdido. O Helmuth e as sentinelas ficaram suspensos.

O teste `test_time_going_back_inside_one_session_never_forks` (#29) guardava a regra contrária. Ele nasceu da suspeita de leituras falsas do tempo, e a própria correção do #29 mostrou que não havia leitura falsa. Até hoje não havia um load sem mudança de época.

## Mudança

- **No gravador** (`src/infinity_ai/state/recorder.py`): um tempo menor que o último observado, além da tolerância de pausa de 2 ticks, abre uma sessão nova naquele tempo, como uma época nova. A decisão de ramo continua a mesma (`decide_branch`): cria um ramo filho se algo foi gravado depois daquele tempo, e senão continua.
- **Na SPEC-003** (`estados-e-fallback.md`): a regra está escrita na seção "Ramos e restauração de save".
- **Nos testes** (`tests/test_recorder.py`):
  - o recuo de pausa não cria ramo;
  - o replay do S3u: o load sem nova época cria ramo, a viagem seguinte fica no mesmo ramo novo, e um segundo load cria outro;
  - um reload sem nada gravado depois do save continua no ramo.

O probe não muda. A época continua valendo quando muda.

## Efeito no laboratório

Com o serviço ligado, carregar uma cópia anterior abre um ramo novo, e a quest recomeça daquele ponto. Não é preciso reiniciar o serviço nem o jogo entre um teste e outro.

## Verificação

- a suíte completa, `check_public_files` e `check_historical_adrs`;
- **no jogo:** carregar duas vezes a cópia de antes do posto com o serviço ligado. Em cada load, o Garret, o Helmuth e as sentinelas devem nascer de novo.
