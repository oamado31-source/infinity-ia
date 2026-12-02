# P2.3b — Dependências visuais e vínculos candidatos

Escopo: primeiro passe de dependências selecionadas, não auditoria integral ou instalação. Consome o relatório ARE P2.3a e o registry v2 P2.2; valida as revisões dos documentos, fingerprint, idioma e digest comum do inventário. Verifica o fingerprint do manifesto da VM antes e depois da coleta. Não relê AREs; seus hashes são evidências da coleta anterior, não prova de imutabilidade posterior.

## Cobertura

- WED V1.3: leitura/hash da origem efetiva, overlays, dimensões, tilesets e índices primários/secundários; sem validar todos os polígonos ou portas.
- TIS: leitura/hash de override ou payload do BIF (sem cabeçalho sintético); interpreta tiles de 12 bytes/PVRZ ou 5120 bytes/paleta. Limite de 16 MiB por recurso; tamanho/formatos não suportados são reportados, não presumidos ausentes.
- PVRZ: deriva nomes candidatos seguindo a convenção EE (remove segundo caractere, mantém N noturno e acrescenta índice decimal); verifica listagem KEY/override, detecta nomes compartilhados. Não lê/decomprime páginas nem valida texturas, dimensões ou integridade. Índice -1 é tile preto sem página.
- BMP SR/HT/LM/LN, MOS, WED noturno e script BCS da área: somente candidatos por convenção ou referência e presença no catálogo. Não são prova de dependência integral, conteúdo narrativo, caminhabilidade ou variantes completas.
- Grafo: pares direcionados distintos de regiões estáticas de viagem com destino no inventário, excluindo autoarestas; contagem de estados de entrada. Sugestões de adjacência em um salto com âncoras já curadas, distinguindo reciprocidade. Não infere pertencimento de interior ou localidade por conexão.
- Vínculos candidatos: subáreas explicitamente curadas no registry v2, associadas ao hash ARE observado e estado da cadeia visual. A saída é um relatório separado; não altera registry, cânone, arquivos ARE nem status de disponibilidade. Zero homologações.

Referências de formato: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/wed_v1.3.htm ; https://gibberlings3.github.io/iesdp/file_formats/ie_formats/tis_v1.htm ; https://gibberlings3.github.io/iesdp/file_formats/general.htm.

## Execução local

VM ligada, jogo fechado, SSH já configurado. Na worktree Atlas:

```bash
DIR="$HOME/.infinity-ai/knowledge/install-c05b2b973695b622"
python3 tools/windows-lab/audit_area_dependencies.py \
  --audit "$DIR/area-resource-audit.18f2064965039de3.json" \
  --registry "$DIR/atlas-registry.1369.pt_BR.fbb95500e5a02a51.json"
```

Espera-se 429 áreas e nove vínculos candidatos, nenhum homologado. As contagens WED/TIS/PVRZ e sugestões são desconhecidas até coleta. Compartilhar apenas resumo. O relatório area-dependencies.<revisão>.json fica fora do Git. Não exige repetir coleta ARE ou WMP. Se houver divergências, revisar recursos e build antes de promover.

## Gates restantes

Fechados em 2026-12-01; ver "Coleta completa após a correção" e "Fechamento do gate P2.3b" no fim deste documento. A P2.3 não declara áreas jogáveis. P4 requer prova no motor.

## Evidência real do primeiro passe

Evidência de terminal do mantenedor (2026-11-29, worktree Atlas no head 6023ac6): 429 áreas, 375/375 WED e 390/390 TIS interpretados nos campos selecionados; 2.365/2.365 nomes candidatos PVRZ listados no catálogo, 427 áreas REFERENCES_OBSERVED (duas restantes exigem inspeção), 649 pares direcionados distintos de transições estáticas, 761 entradas MATCH e duas UNKNOWN (763 registros), nove vínculos candidatos e 93 sugestões de adjacência, zero homologações. Revisão `sha256:05dc8fea2cf8734db7499f086c2480f72814785d5b0c14b9212128303e1aadb3`. Relatório local preservado fora do Git; CI do head de código aprovada (run 46224333351). Evidência agregada, sem inspeção independente dos registros: faltam identificar as duas exceções visuais e as duas entradas UNKNOWN, verificar se há sobreposição e investigar causas. PVRZ apenas catalogadas, não lidas/descomprimidas; adjacência não comprova contenção; não inferir que todas as 93 sugestões sejam novas em relação ao cânone. Nenhuma promoção. O primeiro passe pode ser revisado separadamente, mas G2/P2.3b integral permanece aberto até revisão das dependências, exceções e associações.

## Diagnóstico dirigido — 2026-11-29

Evidência de terminal do mantenedor a partir dos relatórios locais já coletados:
- AR0510 e AR0523 compartilham WED AR0510 e apresentam TILE_INDEX_OUT_OF_RANGE; trata-se de um WED compartilhado, não dois defeitos independentes. Overlay, TIS, índice e causa ainda não confirmados. A documentação comunitária identifica o teatro original e a variante de stronghold (https://www.gibberlings3.net/forums/topic/41024-bg2-issue-with-transition-after-pc-acquires-bard-stronghold/); proposta de identidade geográfica comum para revisão na P2.4, sem importar estado narrativo.
- AR0603 região 19: destino e entrada vazios; UNKNOWN. Inspecionar script e flags já coletados; não inferir destino nem disponibilidade.
- AR2900 região 5: destino AR2906, entrada Exit2900; destino fora do inventário (todos os ARE catalogados foram lidos na P2.3a). Manter referência bruta, sem autorizar transição ou criar recurso. A lista histórica IESDP menciona AR2906 com descrição incerta (https://argent77.github.io/iesdp/appendices/area_lists/bg2aref.htm); não comprova existência nesta build.
- 93 sugestões de adjacência, 92 com reciprocidade, zero com múltiplas âncoras. Reciprocidade não prova contenção.
- Próximo diagnóstico: comparar o índice máximo por overlay WED com tile_count de cada TIS e examinar os campos script_resref/flags_raw das duas regiões. Se necessário, reexaminar bytes WED/TIS apenas dos recursos afetados. Não corrigir nem ocultar alertas sem evidência. Referência de estrutura: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/wed_v1.3.htm.

CI do head documental 5793a5a aprovada; P2.3b permanece aberta, sem merge e sem promoção. Não houve acesso direto aos relatórios integrais nem alteração da instalação nesta etapa.

## Diagnóstico complementar — 2026-11-29

Saída local do mantenedor: WED AR0510 overlay 0 (32 x 22 células), TIS AR0510 em KEY/BIF, 704 tiles de 12 bytes, índice máximo 715; overlays 1–4 vazios. Limite válido 703. O parser atual combina índices primários e alternativos; o máximo não permite determinar quantas células ou índices são afetados. Releitura dirigida do WED/TIS com verificação dos hashes anteriores e separação de índices primários, secundários e células de portas é necessária. Não alterar arquivos nem mascarar inconsistência.
AR0603 região 19: area_script AR0603, region_script TELE0700, flags 0; dependência explícita de script, sem destino estático. Nome não prova destino.
AR2900 região 5: area_script AR2900, sem region_script, flags 0x804 (bits 2 e 11, Party Required/Door closed conforme IESDP ARE V1.0), destino AR2906 ausente no inventário; indisponível no Atlas. Não inferir estado runtime.
AR0600 é o único candidato sem reciprocidade, âncora AR0700; IESDP identifica Circus Tent (phased) e Waukeen's Promenade, respectivamente. Candidato a variante de estado, não ligação homologada. Manter REVIEW_ONLY.
Referências: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/wed_v1.3.htm ; https://argent77.github.io/iesdp/file_formats/ie_formats/are_v1.htm ; https://gibberlings3.github.io/iesdp/appendices/area_lists/bg2aref.htm .
CI de 39d8f367 aprovada. Gate P2.3b ainda aberto. Evidência agregada não implica inspeção dos bytes ou scripts; PVRZ e mapas auxiliares ainda não validados integralmente.


## Correção de semântica WED — AR0510 (2026-11-29)

A releitura dirigida de AR0510.WED e AR0510.TIS confirmou os hashes anteriores. O overlay base mede 32x22; o TIS tem 704 tiles. Não há portas declaradas. Nenhuma referência primária excede o TIS. As 12 referências secundárias 704–715 estão nas células 204–207, 236–239 e 268–271; todas têm flags de overlay iguais a zero e não pertencem a células de portas.

O campo secundário é condicional: representa tile alternativo de porta e/ou tile de overlay. O checker do Near Infinity valida o índice secundário quando o byte de flags é diferente de zero; a lista de door tile cells também seleciona células para alternância. Para flags zero e ausência de door cells, o renderer usa o tile primário, portanto os valores secundários são preservados como dados brutos/inativos, não tratados como dependências visuais selecionadas. Referências:
- IESDP WED V1.3: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/wed_v1.3.htm
- Near Infinity StructChecker: https://www.javatips.net/api/NearInfinity-master/src/org/infinity/check/StructChecker.java (verificação de flags em getWedCorruption)
- Near Infinity TilesetRenderer: https://www.javatips.net/api/NearInfinity-master/src/org/infinity/resource/are/viewer/TilesetRenderer.java

O parser passa a separar max_primary_tile, max_active_secondary_tile e max_inactive_secondary_tile, contando flags e door tile cells. max_referenced_tile passa a refletir apenas referências selecionadas. A schema de saída muda para infinity-ai.area-dependencies.v2. São preservados os valores secundários inativos para diagnóstico; não são descartados nem corrigidos. Testes sintéticos cobrem secundário inativo, overlay ativo e porta ativa.

Implicação esperada para a coleta completa: AR0510 e AR0523 deixam de receber falso positivo TILE_INDEX_OUT_OF_RANGE, desde que os relatórios reais confirmem as mesmas flags e zero door cells, como já observado no diagnóstico. O novo relatório local terá nova revisão; não sobrescrever o relatório anterior. O número final de áreas com referências selecionadas observadas só será conhecido após executar a nova coleta.


## Coleta completa após a correção — schema v2 (2026-11-29)

Relatório local `area-dependencies.320288ef9cd7b96d.json`, gerado em 2026-11-29 01:57, depois do commit da correção (`10a5a7f`, 01:47), com schema `infinity-ai.area-dependencies.v2`. Entradas: auditoria ARE `sha256:18f2064965039de322c55f88bab976bbdc543abc1e73cb5df4ef309e3fc353af` e registry `sha256:fbb95500e5a02a51a1b55ccbf9ebf9e172ad749b0ba5ab6fa27c734d9c429c4e`, build `sha256:c05b2b973695b622…`. O relatório anterior (`05dc8fea…`) foi preservado.

| Campo | Primeiro passe (v1) | Após a correção (v2) |
|---|---|---|
| Áreas | 429 | 429 |
| WED interpretados | 375/375 | 375/375 |
| TIS interpretados | 390/390 | 390/390 |
| Nomes PVRZ no catálogo | 2.365/2.365 | 2.365/2.365 |
| Áreas REFERENCES_OBSERVED | 427 | **429** |
| Pares direcionados distintos | 649 | 649 |
| Entradas MATCH / UNKNOWN | 761 / 2 | 761 / 2 |
| Vínculos candidatos | 9 | 9 |
| Sugestões de adjacência | 93 | 93 |
| Homologações | 0 | 0 |
| Secundários ativos / inativos / células de porta | — | 16.509 / 1.435 / 7.187 |

Conferência do JSON nesta etapa (leitura direta, não só a saída do terminal): as 429 áreas têm `visual_chain_status` REFERENCES_OBSERVED e nenhuma tem `issues`; AR0510 e AR0523 deixaram de acusar TILE_INDEX_OUT_OF_RANGE, como previsto pela releitura dirigida. As demais contagens não mudaram, o que confirma que a correção só alterou a semântica do índice secundário.

## Fechamento do gate P2.3b (decisão do mantenedor, 2026-12-01)

- **Exceções visuais:** resolvidas. Eram falso positivo do índice secundário inativo do WED AR0510, compartilhado por AR0510 e AR0523.
- **Entradas UNKNOWN:** classificadas, sem virar rota. AR0603 região 19 depende do script TELE0700, sem destino estático; AR2900 região 5 aponta para AR2906, ausente nesta build. As duas ficam indisponíveis no Atlas.
- **AR0600 → AR0700:** variante de estado, REVIEW_ONLY.
- **Adiado para a P4, por área promovida:** a leitura das páginas PVRZ, os mapas auxiliares (altura, luz, busca), as dependências ambientais e a curadoria de novas associações SPEC-010/012. Só fazem sentido para a área que for ativada, e nenhuma área é promovida antes da P4 com prova no motor.
- **Build atual:** depois desta coleta, a build do laboratório mudou de impressão (`sha256:c16d44dc341e99b3…`) por causa do `dialog.tlk` das quests (ADR-0153) e de um mod que só troca os shaders de iluminação; os dois não mexem em ARE, WED ou TIS. A evidência fica ligada a `c05b2b…`; a P4 coleta de novo na build em uso antes de qualquer promoção.

