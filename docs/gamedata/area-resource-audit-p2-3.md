# P2.3a — Auditoria local de recursos ARE

Primeiro incremento de P2.3; não estabelece bindings nem disponibilidade. A partir do inventário P1, consulta KEY/BIF e override (precedência do override), verifica tamanho e lê os bytes em lotes limitados, calcula SHA-256 e interpreta campos selecionados ARE V1.0. Registra referências WED, flags/tipo brutos, contagens de portas/atores/ambientes, entradas e regiões de viagem estáticas. Cruza destino e nome da entrada com os registros observados. Não avalia scripts, dependências de WED/TIS/PVRZ, colisões, direitos, variantes ou gameplay. NOT_LISTED é ausência no KEY/override enumerados, não prova universal de inexistência. SELECTED_FIELDS_PARSED não é validação integral do ARE. Falha de transporte aborta a coleta. O fingerprint do manifesto é conferido antes e depois; não prova imutabilidade integral dos BIFs.

Referência de formato: https://argent77.github.io/iesdp/file_formats/ie_formats/are_v1.htm (header, entrances, travel regions). Dados derivados permanecem locais; nenhuma escrita no jogo.

## Execução

Na worktree Atlas, VM ligada, jogo fechado, INFINITY_LAB_SSH configurado:

```bash
DIR="$HOME/.infinity-ai/knowledge/install-c05b2b973695b622"
python3 tools/windows-lab/audit_area_resources.py --areas "$DIR/areas.pt_BR.json"
```

Esperado: 429 candidatos se a build e o inventário não mudaram; contagens reais de leitura, falha e origem ainda desconhecidas. Somente o resumo deve ser compartilhado. A fase P2.3b investigará WED, tilesets, dependências e curadoria de bindings; nenhuma promoção nesta etapa.

## Evidência de execução real

Evidência de terminal do mantenedor (2026-11-28, worktree Atlas no head d967872): auditoria real concluída com 429/429 candidatos lidos e com SHA-256 calculado, 429 SELECTED_FIELDS_PARSED, 423 KEY_BIF, 6 OVERRIDE, 0 NONE e 763 regiões estáticas de viagem. Zero homologações, conforme escopo. Revisão do relatório: `sha256:18f2064965039de322c55f88bab976bbdc543abc1e73cb5df4ef309e3fc353af`. O CLI concluiu os controles de fingerprint do manifesto antes/depois e gravou relatório local fora do Git. CI do head de código `d967872e295ddd9f041819baa419befded1f2504` aprovada (run 46194338164). Evidência agregada fornecida pelo mantenedor; o JSON integral, os hashes individuais, a semântica de cada região e os destinos/entradas não foram auditados independentemente nesta etapa. Não se infere que os seis overrides sejam seis áreas novas, nem que as 763 regiões sejam rotas distintas ou utilizáveis. Dependências, scripts, bindings e gameplay permanecem pendentes.
