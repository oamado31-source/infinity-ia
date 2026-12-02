# ADR-0155 — Atlas híbrido: mapa-múndi nativo para Amn, tela própria para o resto de Faerûn

**Estado:** APROVADA pelo mantenedor em 2026-12-01 (gate G3 da SPEC-015).  
**Data:** 2026-12-01  
**Relaciona-se com:** SPEC-015 (P3, POC-WORLD-03), CR-2026-042, ADR-0152 e ADR-0154; REQ-WORLD-001, 006, 007, 008, 010, 019, 022 e 026; evidência S2r.

## Contexto

A P3 perguntou se o mapa-múndi do próprio BG2:EE consegue mostrar os estados de cobertura do atlas: PLANNED (cinza, sem acesso), PARTIAL e ACTIVE. Os testes (evidência S2r) mostraram:

- O motor já desenha um cinza. Uma área visível, sem os bits "alcançável" e "visitada", aparece com o ícone desbotado e o texto "Destino Inalcançável", e o clique nela é ignorado.
- Uma área alcançável fica colorida e tem rota. A rota só passa por áreas alcançáveis.
- O EEex v2.6.6.0 dá acesso ao mapa da campanha em memória (`m_cWorldMap`, `CWorldMapArea.m_dwFlags`); a mudança vale na hora e é gravada no save, sem escrever o WMP da instalação.
- O estado do mapa é por campanha: o save guarda a própria cópia do WMP.
- Os dois mapas do jogo só mostram Amn e o Tethyr de ToB. Localidades de outras regiões não têm lugar neles.

## Decisão

1. **Atlas híbrido.**
   - **Amn e o Tethyr de ToB:** o mapa-múndi nativo do jogo.
   - **O resto de Faerûn:** uma tela própria, quando a primeira localidade de fora desses mapas entrar.
   - **Fonte da verdade:** o registry da SPEC-015, para as duas telas.
2. **Estados no mapa nativo:**
   - **PLANNED:** visível, sem "alcançável" e sem "visitada".
   - **ACTIVE:** subárea homologada e alcançável.
   - **PARTIAL:** localidade com subáreas nos dois estados.
   - **RESTRICTED e UNKNOWN:** ocultos ou cinza, nunca alcançáveis.
3. **Aplicação em tempo de jogo:** um módulo EEex aplica os bits a partir de um arquivo gerado do registry, na carga do jogo. O WMP da instalação não é escrito. Escrever ou montar um WMP novo continua sob a REQ-WORLD-026.
4. **O atlas não libera o que a campanha não liberou.** Por padrão, o atlas só acinzenta ou esconde. Ele não liga "alcançável" nem "visitada" numa área que o jogo ainda não liberou. A regra completa de composição com o estado da campanha é definida e testada na P4, antes de qualquer promoção.
5. **A tela própria fica para a P5.** Ela não é construída agora. O fundo de Faerûn precisa ser próprio ou licenciado e não entra no repositório se for protegido (SPEC-015 §5.3). Ela só começa quando houver uma localidade de fora de Amn com subárea a integrar, com plano e testes próprios.
6. **O probe da P3 é de laboratório.** O probe usado nos testes (`M_INFAWM.lua`) não é o módulo do produto e sai do `override` ao fim da fase. O módulo da P4 é escrito com pedidos fechados, sem executar código vindo de arquivo.

## Consequências

- O G3 está fechado. A P4 pode vincular áreas do BG2:EE a localidades e mostrar PLANNED, PARTIAL e ACTIVE no mapa nativo.
- A P4 precisa entregar:
  - a regra de composição do estado do atlas com o da campanha;
  - o gerador do arquivo de estados;
  - o módulo EEex de pedidos fechados;
  - testes de save/load e de não regressão da progressão.
- A tela própria e o fundo de Faerûn viram pendência da P5, junto com os pacotes externos.
- Nada desta decisão autoriza escrever o WMP da instalação, importar pacotes externos ou promover áreas sem a homologação da P4.
- Multiplayer continua fora, sob a ADR-0113.
