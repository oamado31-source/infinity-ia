# SPEC-015 — P2.2: hierarquia geográfica e subáreas

**Estado:** implementação proposta para revisão no PR P2.2; validação na build real pendente.
**Baseline:** PR #86 merged; registry v1 permanece disponível e inalterado no modo padrão.

## Contrato

A camada geográfica v2 consome uma projeção v1 válida e um manifesto de curadoria v1. O manifesto guarda IDs estáveis e referências ao cânone, sem copiar resumos ou assets. O ID da subárea não é derivado do RESREF, coordenada ou idioma. `parent_id` dos nós canônicos continua intacto; `geographic_parent_id` permite explicitar uma contenção mais precisa dentro da mesma ramificação, com evidência do nó e do novo pai. Um nó sem papel curado permanece UNCLASSIFIED. O registro não é fonte de conhecimento de NPCs.

Papéis: WORLD, REGION, LOCALITY, DISTRICT, SITE. Tipos de subárea: EXTERIOR, INTERIOR, DUNGEON, FLOOR, DISTRICT. A primeira curadoria contém 11 nós classificados e 9 subáreas declaradas: oito exteriores de Athkatla e a Coroa de Cobre (interior, sob o sítio canônico situado nas Favelas). São propostas baseadas nas referências já curadas do pacote 1369 DR, não em classificação automática de arquivos. Os recursos sugeridos são CANON_REFERENCE_ONLY, LISTED ou NOT_LISTED no inventário pinado. Ainda não há ligação efetiva, homologação de ARE, entrada validada, licença de redistribuição, coordenadas globais ou viagem.

Validações: IDs únicos, evidências existentes e pertencentes ao registro canônico verificado, papel/pai compatíveis, ausência de ciclos, refinamento dentro do ramo canônico, referências candidatas pertencentes ao pai e não duplicadas. O manifesto e a revisão v1 entram na revisão v2. O schema v1 não foi alterado; v2 explícito, sem migração destrutiva.

## Execução local

```bash
DIR="$HOME/.infinity-ai/knowledge/install-c05b2b973695b622"
python3 tools/windows-lab/build_geographic_registry.py \
  --areas "$DIR/areas.pt_BR.json" \
  --worldmaps "$DIR/worldmaps.pt_BR.json" \
  --year 1369 \
  --hierarchy knowledge/geography/1369-DR/athkatla-pilot.v1.json
```

Esperado na build P1 já coletada: 75 nós, 429 candidatos, 45 observações WMP, 11 nós com papel explicitamente curado, 9 subáreas, 9 referências de subárea listadas, zero bindings e zero homologações. Se houver divergência, não promover. O arquivo v2 tem revisão própria e permanece fora do Git. Não é necessário SSH.

## Próximos gates

P2.3 verifica presença de ARE por recurso/KEY/override, classifica dependências e define bindings explícitos por build com evidência SPEC-010/012. P2.4 trata variantes temporais; P2.5 coordenadas globais e fontes; P2.6 estados de cobertura. P4 valida carregamento e transições no motor. Nenhum jogo externo, quest ou script de jogo foi instalado.
