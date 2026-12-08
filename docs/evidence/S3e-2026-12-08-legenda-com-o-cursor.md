# Evidência S3e: a legenda do mapa só com o cursor (2026-12-08)

**Gate:** decisão do mantenedor de 2026-12-08 sobre as sobreposições do mapa (S3d, achado 2): o nome e as horas aparecem só na localidade sob o cursor. A pergunta era se o motor permite isso escrevendo só a legenda em memória, que é um dos cinco campos da ADR-0158, item 9.

**Resultado: viável.**
- O cursor é lido, e a legenda é trocada a tempo.
- **A posição:** o motor posiciona as legendas quando o mapa abre. Por isso, elas ficam acesas com o mapa fechado e se apagam ao abrir, menos a do cursor (pedidos 4 e 5).
- **O limite:** onde há muitos ícones juntos, os ícones desenhados depois ainda cobrem a legenda.

**Executado por:**
- **Claude Code:**
  - instalou a prova de laboratório do T1 com o jogo fechado: `M_INFAWM.lua` (`e8182296e6d4`), `INFAWM.menu` (`e026234b54fc`) e o pedido vazio (`21cc91aebb74`), a partir de `C:\InfinityLab\staging\probe-p51d`;
  - com o jogo aberto, mandou três pedidos e leu o `InfinityLoader.log`.
- **O mantenedor:** carregou o S3D-ESTADO, abriu o mapa da região e passou o cursor sobre Baldur's Gate.

Nenhum save foi gravado durante a prova.

## Onde está a área sob o cursor

Os bindings do EEex v2.6.6.0 (`LuaBindings.dll`) expõem na tela do mapa, `CScreenWorldMap`, o campo `m_nHighlightArea`: o índice da área sob o cursor, ou 4294967295 quando o cursor não está sobre nenhuma.

Ao lado dele há outros campos: `m_nSelectedArea`, `m_bOverSelectedArea`, `m_nToolTip`, `m_vfLabel`, `m_aAreaRect` e `m_bFontDropShadow`.

## Pedido 1, a medida (S3E-L1)

O módulo do estado do mapa ficou parado durante a prova (`INFAI_WMS_Tick = nil`) para não desfazer os testes.

| Distrito | O que a prova escreveu | Na tela |
|---|---|---|
| BG0100 (Noroeste) | legenda -1 | nada: nem o nome nem as horas |
| BG0200 (Norte) | legenda 1509 (um espaço) | sem conclusão: a legenda fica debaixo de outros ícones |
| BG0300 (Nordeste) | nada (controle) | como antes |
| BG0600 (Oeste) | legenda -1 e nome 338800 | nada; nenhuma dica com o cursor em cima |

**O que o log mostrou:**
- **As escritas:** o motor aceitou todas. A legenda -1 é lida de volta como 4294967295.
- **O cursor:** cada passagem do cursor foi registrada na hora, com o índice e a área (`cursor | 50 | BG0600`, `45 | BG0100`, `105 | BD0010`, `184 | BS1000`).
- **A dica:** `m_nToolTip` ficou em 0 o tempo todo. O motor não mostra dica sozinho no mapa, então o nome tem de vir da legenda.

## Pedido 2, o protótipo (S3E-P1)

**Como funciona:**
- as 217 legendas das localidades ficam em -1;
- a cada quadro com o `WORLD_MAP` aberto, quando `m_nHighlightArea` muda, a área anterior volta a -1 e a nova recebe a sua legenda: o nome, ou o nome com "(Desconhecida)".

O log registrou 15 áreas diferentes, entre elas BG0300, BG0600, BG1100, BG1200, BG1600, BG1700, PF0020 e PF1319.

**Na tela:**
- **Sem o cursor:** o mapa fica limpo.
- **Com o cursor:** a legenda aparece na hora.
- **O limite:** com o cursor no Oeste (BG0600), a primeira linha aparece, mas "(Desconhecida)" e as horas ficam debaixo dos ícones vizinhos, Sudoeste (índice 56) e Centro (51).

**A causa provável:** o motor desenha cada área na ordem do índice, o ícone e depois a legenda. Por isso, uma área de índice maior cobre a legenda de uma de índice menor.

A S3d mostra o mesmo padrão:
- a legenda do Palácio Ducal (BD0010, índice 105) fica por cima dos distritos (45 a 58);
- a da Torre Marítima (BS1000, índice 184) fica por cima da do distrito Sul.

## Pedido 3, desfazer (S3E-U1)

- O módulo voltou: `INFAI-WMS ok | bits 0 | legendas 216`.
- BG0600 recuperou o nome original (4294967295).

## Pedido 4, a posição da legenda (S3E-L2)

**O problema:** com a legenda com o cursor já no módulo, o mantenedor viu que ela aparecia no meio do ícone. Antes, com as legendas fixas, Águas Profundas mostrava "Águas Profundas (Desconhecida) / Horas: 288" inteira embaixo da fortaleza.

O ícone é o mesmo nos dois casos. No `BPBGTMAP.bam` (BAM V2), o ícone 79 tem 69×55 px, com o centro em (34, 27).

**A prova:** o módulo ficou parado. Três legendas foram acesas antes de o mapa abrir: Baldur's Gate (PF0020), Águas Profundas (PF0064) e Port Llast (NW2000). Para o mapa abrir com elas acesas, o mantenedor abriu o mapa depois do pedido.

**O resultado:**
- **Sem o cursor:** as legendas ficaram embaixo do ícone.
- **Com o cursor em cima:** nada mudou.

**A conclusão:** o motor calcula a posição de cada legenda quando o mapa abre, a partir do texto que ela tem nessa hora. Uma legenda acesa depois de o mapa abrir cai no meio do ícone.

## Pedido 5, o protótipo na ordem certa (S3E-P2)

**Como funciona:**
- com o mapa fechado, as 274 legendas ficam acesas;
- ao abrir o mapa, todas ficam em -1, menos a da área sob o cursor;
- com o mapa aberto, a legenda acompanha o cursor;
- ao fechar, todas voltam a ficar acesas.

**O resultado:** com o mapa reaberto, a legenda sob o cursor ficou embaixo do ícone. O mantenedor não relatou nenhum piscar das legendas na abertura.

## No módulo, conferido no jogo

**A instalação**, com o jogo fechado:
- a prova de laboratório saiu do override;
- foi instalado o `M_INFAIA.lua` (`d185f69b0dbb`);
- o `INFAIWMS.lua` (`9a5ff21ef470`) traz as legendas de 217 localidades e de 57 outras áreas.

**A primeira instalação falhou** (`eef0544e7f01`): as legendas continuaram fixas. O módulo comparava `Infinity_IsMenuOnStack("WORLD_MAP") == true`, e o motor devolve um valor verdadeiro que não é o booleano `true`. Por isso, o módulo nunca via o mapa aberto.
- **A correção:** o módulo passou a aceitar qualquer valor verdadeiro.
- **O teste:** o motor falso dos testes agora devolve 1. Com o código antigo, o teste falha.

**O resultado**, conferido pelo mantenedor no S3D-ESTADO:
- o mapa abre limpo;
- a legenda da área sob o cursor aparece embaixo do ícone;
- fechar e abrir o mapa mantém o mesmo comportamento.

## O que fica

1. **No módulo:** a legenda com o cursor entra em `INFAI_WMS_HoverTick`, na ordem do pedido 5. Ela usa só `m_strLabel` e a leitura de `m_nHighlightArea`.
   - **Com o mapa fechado:** o save guarda as legendas inteiras.
   - **Os lugares de quest, as travessias por mar e o PF0062:** levam no `INFAIWMS.lua` a legenda do mapa da build, para também só aparecerem com o cursor. Os bits deles continuam sem ser escritos.
2. **A ordem do desenho vai para a fatia 3.** Nos aglomerados, um ícone de índice maior ainda pode cobrir a legenda. O mapa gerado pode ordenar as áreas de baixo para cima, pela coordenada y, da maior para a menor.
   - **O que isso muda:** as ligações e a impressão digital, por isso pede uma nova migração.
   - **A conferir no jogo:** se a ordem do índice é mesmo a ordem do desenho.
3. **A prova sai do override** com o jogo fechado, como na S3c.

## Dados do jogo

Nada do jogo foi para o repositório. Os pedidos da prova ficaram fora do repositório, na pasta de trabalho da sessão.
