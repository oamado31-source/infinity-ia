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

Revisar dados reais, páginas PVRZ e mapas auxiliares, variantes e scripts conforme necessário; curadoria explícita de novas associações, inclusive dependências SPEC-010/012. A P2.3 não declara áreas jogáveis. P4 requer prova no motor.
