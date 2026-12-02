# SPEC-015 — D5: fontes possíveis para a arte do mapa-múndi

**Data:** 2026-12-02. Pesquisa feita por Claude Code, só leitura de páginas públicas; nada foi baixado.
**Pergunta (D5, ADR-0156):** existe um mapa de Faerûn já pronto, com licença que permita usá-lo no Infinity AI, gratuito e distribuído aos jogadores, e no estilo dos mapas dos jogos? Se não, o mapa é desenhado por nós.

## Conclusão

**Não foi encontrado nenhum mapa com licença adequada.**
- **Mapas oficiais:** a política de conteúdo de fãs da Wizards não permite usar a propriedade intelectual dela em jogos, mesmo de graça.
- **Mapas de fãs:** os que permitem uso não declaram de onde vem o desenho, ou são parciais e pequenos. Os mais completos partem do traçado oficial.

Pela D5, o caminho é o **desenho próprio**, feito a partir dos dados curados. O Azgaar Fantasy Map Generator, com licença MIT e mapas livres, serve de ferramenta.

**Decisão do mantenedor (2026-12-02):** desenho próprio, no estilo de um mapa de Amn feito por fã e publicado no r/dndmaps ("A detailed map of Amn from the Forgotten Realms"). O post não pôde ser lido pelas ferramentas, porque o Reddit bloqueia leitura automática; autor e termos não foram identificados. O mapa serve só de referência de estilo, sem cópia nem traçado.

## Candidatos

| Fonte | O que é | Termos | Avaliação |
|---|---|---|---|
| Mapas oficiais da Wizards (por exemplo, o atlas interativo de 1999 e os mapas dos livros) | Faerûn inteira, arte profissional | Política de conteúdo de fãs: conteúdo grátis pode usar a propriedade intelectual da Wizards, com aviso obrigatório; mas *"Don't use Wizards' IP in other games"* vale mesmo para jogos grátis, e a permissão pode ser retirada a qualquer momento | Não serve como arte distribuída |
| Post Map (nooikko) | Mapa de Faerûn da 3ª edição, em tiles | Código MIT; a arte é da Wizards, usada sob a política de fãs, que é *"permission rather than a licence"* | Mostra o limite: nem quem usa o mapa oficial tem licença sobre ele |
| Wikimedia Commons, `Forgotten_Realms_map.jpg` | Mapa parcial, 943 × 657 px | CC BY-SA 4.0, declarado como trabalho próprio; a origem do traçado não é dita | Pequeno e parcial; o share-alike passaria a valer para o nosso mapa |
| DeviantArt, ForgottenRealmsArt, "Political map of Faerun" (2020) | Mapa político de Faerûn, 9526 × 6370 px | *"feel free to use and distribute as you please"*, sem licença nomeada; a origem do traçado não é dita | O único grande com permissão aberta, mas informal; exigiria confirmação escrita do autor; o estilo político não é o dos jogos |
| Atlas of Ice and Fire, "A New Map of Faerûn" (2020) | Mapa completo, c. 1371 DR | Nenhuma licença; o autor diz que usou como base o atlas interativo oficial | Derivado do oficial; não serve |
| Azgaar Fantasy Map Generator | Ferramenta para criar mapas de fantasia | MIT; a licença diz que os derivados, *"created maps, map images"*, podem ser usados sem restrição | Ferramenta para o desenho próprio, não um mapa pronto |

## O que fica em aberto

- **A geografia também é da Wizards.** Os nomes e o lugar das cidades e regiões de Faerûn são propriedade intelectual da Wizards. Um mapa desenhado por nós evita copiar uma arte, mas continua mostrando o mundo dela, como o resto do projeto (pacote canônico, áreas e quests no cenário). A cláusula de "outros jogos" da política de fãs vale para o projeto inteiro, não só para o mapa. É uma questão de governança do projeto, a ser decidida pelo mantenedor. Esta pesquisa não é parecer jurídico.
- **Estilo dos jogos.** Os mapas dos jogos são pintados à mão, em pergaminho. O desenho próprio pode imitar o estilo (paleta, traço, textura de pergaminho), mas não a arte dos jogos.
- **Uso local.** Para testes no laboratório, a arte dos próprios jogos pode ficar na cópia local do jogo, como já acontece com outros recursos (CR-2026-030/032). Ela não pode ser distribuída e não resolve o produto.

## Fontes

- [Wizards of the Coast — Fan Content Policy](https://company.wizards.com/en/legal/fancontentpolicy) (atualizada em 2017-11-15)
- [nooikko/post-map](https://github.com/nooikko/post-map) e o seu [NOTICE](https://github.com/nooikko/post-map/blob/main/NOTICE)
- [Wikimedia Commons — File:Forgotten_Realms_map.jpg](https://commons.wikimedia.org/wiki/File:Forgotten_Realms_map.jpg)
- [DeviantArt — Political map of Faerun (ForgottenRealmsArt)](https://www.deviantart.com/forgottenrealmsart/art/Political-map-of-Faerun-Forgotten-Realms-840400772)
- [Atlas of Ice and Fire — A New Map of Faerûn](https://atlasoficeandfireblog.wordpress.com/2020/06/10/a-new-map-of-faerun/)
- [Azgaar Fantasy Map Generator](https://github.com/Azgaar/Fantasy-Map-Generator) e a sua [licença](https://raw.githubusercontent.com/Azgaar/Fantasy-Map-Generator/master/LICENSE)
