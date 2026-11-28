# SPEC-015 — P2.1: projeção geográfica inicial

Escopo: registro privado de diagnóstico, não mapa jogável. A projeção consome a partição canônica já existente e dois inventários P1 locais. Não cria IDs canônicos novos; cidades que são REGION no cânone mantêm esse tipo, sem inferência de função geográfica. As referências por resref permanecem candidatas, incluindo sobreposições entre reino, cidade e distrito. Nenhuma associação por nome ou proximidade é feita. Regiões desconectadas da raiz são reportadas separadamente.

## Execução local (sem SSH, sem alterações no jogo)

Na raiz do repositório, na branch P2:

```bash
DIR="$HOME/.infinity-ai/knowledge/install-c05b2b973695b622"
python3 tools/windows-lab/build_geographic_registry.py \
  --areas "$DIR/areas.pt_BR.json" \
  --worldmaps "$DIR/worldmaps.pt_BR.json" \
  --year 1369
```

O resultado fica no mesmo diretório local, em arquivo atlas-registry.<ano>.<idioma>.<revisão>.json. A execução repetida com entradas idênticas preserva o mesmo resultado. Não publicar o relatório ou os inventários.

## Garantias e limites

- Fingerprint completo e idioma devem coincidir entre as entradas; revisão canônica e hashes dos documentos são registrados.
- O inventário P1 reúne AREs catalogados e resrefs WMP; a mera presença de um registro não prova existência física do ARE. A presença individual permanece UNKNOWN nesta etapa.
- Posições WMP preservam o espaço de imagem e referência ao recurso/hash; não são coordenadas no atlas. Coordenadas globais permanecem UNKNOWN.
- Dados canônicos com escopo restrito não devem ser expostos a jogadores: a saída é interna, não uma API ou UI.
- O schema v1 inicial só aceita projeções sem subáreas/bindings homologados. UNKNOWN e PLANNED são estados conservadores; PARTIAL, ACTIVE e RESTRICTED serão derivados após o contrato de curadoria e evidências específicas. Nenhum estado autoriza viagens.
- A etapa seguinte deve registrar IDs estáveis de subáreas, papéis geográficos explícitos, evidência SPEC-010/012, variantes temporais, posicionamento global e critérios de homologação por build. Nenhum pacote externo, mod, quest ou instalação é alterado.

## Testes

Fixtures sintéticas verificam correspondência por ID, ausência de promoção, discrepâncias entre inventários, limites de pixels, schema e armazenamento fora do Git. Execução local informada pelo mantenedor em 2026-11-28: 75 nós canônicos, 429 registros candidatos, 45 observações WMP, 14 candidatos com referências canônicas, 415 sem vínculo canônico direto, zero IDs canônicos não resolvidos, zero referências canônicas de área não observadas e zero subáreas homologadas (esperado). Revisão do registro: `sha256:685dc1dc802b506318d25d79b6fc5fc78f0a9295574d74f4a9533a45fb1898c1`. O comando concluiu e gravou o relatório fora do Git. Evidência baseada na saída do terminal, não em auditoria independente do JSON. O checkout local apresentava alterações não commitadas em arquivos de outros módulos; repetir em worktree limpa para atribuir a evidência exclusivamente ao código versionado.

A CI do commit `e7d064543068981166bb5aaa4ab67860cb11b01b` passou (run 46192254035). Confirmação em worktree isolada (detached HEAD `bda88b2`, `git status --short` sem saída): a execução local repetiu integralmente os totais anteriores e a revisão `sha256:685dc1dc802b506318d25d79b6fc5fc78f0a9295574d74f4a9533a45fb1898c1`. CI do mesmo head aprovada (run 46192668752). Evidência de terminal do mantenedor; não constitui auditoria independente do JSON ou homologação de áreas no motor. Os arquivos de quests do checkout original não foram alterados nesta operação.
