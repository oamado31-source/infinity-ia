# Evidência S3t: os lugares da campanha do Vale do Pôr do Sol (2026-12-13)

**Gate:** a CR-2026-050. As três áreas da quest "O Posto do Manto Vermelho" abrem no jogo, e o mapa de Faerûn ganha seis lugares novos: o posto, aberto, e cinco lugares fechados.

**Executado por:**
- **Claude Code:** copiou as áreas, gravou as legendas, gerou e instalou o mapa e o estado do mapa, e migrou uma cópia do save de teste, sempre com o jogo fechado.
- **O mantenedor:** marcou as posições na folha de recortes e conferiu no jogo.

## 1. O que entra

**As áreas:**

| Nossa área | Origem | Arquivos | Observação |
|---|---|---|---|
| `IA0010`, o posto | `BD3000`, Acampamento da Coalizão (SoD) | 8 | o WED e a luz da noite; minimapa desenhado (400×300), porque a build não tem um |
| `IA0011`, a trilha | `BG5000`, Vale das Tumbas (BG1) | 6 | minimapa da build |
| `IA0012`, o covil | `BG3601`, caverna (BG1) | 6 | minimapa da build |

**Os lugares no mapa:**

| Lugar | resref | Acesso | Posição |
|---|---|---|---|
| Posto do Manto Vermelho | `IA0010` | aberto, ligado à Ponte Boareskyr (`BD2000`) em 192 h | 2690, 2715 |
| Asbravn | `IA0101` | fechado | 2785, 2765 |
| Hluthvar | `IA0102` | fechado | 2525, 2615 |
| Corm Orp | `IA0103` | fechado | 2420, 2570 |
| Darkhold | `IA0104` | fechado | 2560, 2545 |
| Floresta Reaching | `IA0105` | fechado (pedido do mantenedor, 2026-12-11) | 2590, 2790 |

**As posições** foram marcadas pelo mantenedor sobre a folha v2, com o mapa de Faerûn como referência: o Vale do Pôr do Sol fica entre a Floresta Reaching e as Montanhas do Pôr do Sol. As 192 h saem de 742 px na pintura, na escala da âncora da calibração: 524 milhas a 0,365 h por milha.

## 2. A conferência automática

- **Os testes:** 977, todos passando, com o `lupa`.
- **O mapa gerado:**
  - 303 áreas e 2658 ligações;
  - as 297 áreas de antes saem iguais (posição, bits e legenda);
  - o posto entra no grupo grande de localidades, que passa a 191;
  - os lugares fechados não têm estrada.
- **No override,** o `worldmap.wmp` tem o mesmo SHA-256 do arquivo gerado (`842435398fd1…`).
- **O `dialog.tlk`:** 12 frases novas, as duas legendas de cada lugar (strrefs 339019 a 339030).
- **O `INFAIWMS.lua`:** o posto recebe os bits 1, 2 e 4, e os cinco lugares fechados, só o bit 1.
- **O save de teste:** a cópia migrada é `000000057-S3D-ESTADO-MAPADC0B14`, e o save original não foi alterado.

## 3. No jogo (mantenedor)

- **O mapa-múndi:** os seis ícones e as legendas pt-BR aparecem, e só o posto é alcançável.
- **O posto:** o grupo chega pela Ponte Boareskyr e vê o acampamento à noite, com o minimapa no lugar certo.
- **O veredito:** "Tudo ok".

## 4. O que a prova achou

A captura do minimapa mostrou as notas do mapa do acampamento do SoD. A cópia do ARE levava as 8 notas da sala original: "Tenda de Comando", "Acampamento da Equipe", os mercadores do SoD (Belegarm, Mizhena, Waizahb e Thaird), "Saída" e "Equipamentos de <CHARNAME>". A trilha e o covil não têm notas.

**A correção:** `make_area` passa a zerar também a contagem das notas do mapa (`0xC8`), e há um teste para isso.

**Pendente,** com o jogo fechado:
- reinstalar o `IA0010.ARE` com `build_area.py --source BD3000 --name IA0010 --apply`;
- voltar à cópia migrada do save, porque um save gravado depois de visitar o posto guarda a área com as notas antigas.

## 5. O que fica de fora

- **A trilha e o covil** só se alcançam pelas passagens da quest, que ainda não foi montada.
- **As peças 3 a 5 da proposta da quest:** os itens legíveis, Garret lutando e as nossas criaturas lançando magias.
