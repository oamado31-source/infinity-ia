-- SPDX-License-Identifier: Apache-2.0
-- Infinity AI - portao P3 (ADR-0136): a primeira escrita no jogo, por um gateway minimo.
--
-- O servico grava em override\INFAIACT.lua so a tabela INFAI_ACT_Request, com literais ja
-- validados: {action_id, op, area, name, cre, x, y, facing, count, strref}. Este modulo a rele a cada meio segundo
-- e, para um action_id novo:
--   SPAWN_CREATURE: o lider do grupo executa na hora a acao do proprio jogo, uma vez por copia
--     (count, ADR-0143), todas no mesmo instante,
--     CreateCreature("<CRE nosso>",[x.y],<direcao>), montada de um modelo fixo. No BG2:EE essa
--     acao nao recebe nome de script (ACTION.IDS): o nome nosso (INFAI_*) vem dentro do arquivo da
--     criatura, um dos nossos (IA*.CRE), instalado com o jogo fechado; CR-2026-051: com value 1
--     ficam hostis (Enemy()) e, com text, lancam as magias (como no CAST), na conta, ja criadas;
--   DESPAWN: acha na area a criatura com o nosso nome de script e executa nela, na hora, DestroySelf();
--   SET_HOSTILE (ADR-0142): executa Enemy() (acao do proprio jogo) nas criaturas vivas com o nosso
--     nome; depois de 3 s conta as vivas (before) e as hostis (observed, alianca >= 200).
--   CALL (ADR-0144): mostra sobre a cabeca de quem oferece a quest (criatura do jogo, pelo nome
--     de script) uma frase do dialog.tlk; so exibicao, responde na hora;
--   ESCAPE (ADR-0144): enfileira EscapeArea() nas nossas vivas com o nome; elas andam ate a saida
--     mais proxima e somem; conta a cada segundo, ate 30 s, ate nao sobrar nenhuma;
--   CHEGADA (ADR-0145): ao carregar uma area, cumpre o plano de chegada (INFAIARR.lua) dela: cria o
--     que falta de cada nome nosso no mesmo instante e responde cada entrada como um SPAWN;
--   PASSAGEM (ADR-0146): as passagens abertas pela quest (INFAIDOR.lua) para e de areas nossas;
--     o lider parado no ponto por 1 s leva o grupo (LeaveAreaLUA, um membro por vez, na hora);
--     outro membro parado no ponto passa sozinho (teste 2026-11-30: o batedor vai na frente);
--   GRUPOS QUE LUTAM (teste 2026-11-30, INFAIFGT.lua): um provocado vira o grupo todo na hora;
--   WHERE (ADR-0146, laboratorio): so le onde o lider esta; ADR-0152: com um nome nosso, onde
--     esta a nossa criatura viva com esse nome;
--   RUN (ADR-0152): as nossas vivas com o nome correm ate um ponto (MoveToPoint, modelo fixo);
--     teste 2026-11-30: ficam hostis (Enemy()) ao correr, para poderem ser atacadas;
--   ATTACK (ADR-0152, ajuste): as nossas com o nome atacam outras nossas (Attack, modelo fixo);
--   CAST (ADR-0160): as nossas vivas com o nome lancam, em ordem, de 1 a 3 magias no inimigo mais
--     proximo ou em si mesmas (SpellRES, modelo fixo, na fila delas: so o que tem memorizado);
--   NOTICE (ADR-0152, teste): uma linha da quest (a falha) no registro de mensagens; so texto;
--   SET_VAR, VARS, JOURNAL (ADR-0153): o estado da quest em variaveis NOSSAS (INFAI_*) no save, e
--     o diario do proprio jogo; SetGlobal() e AddJournalEntry() de modelos fixos;
--   WRITE (teste 2026-11-30): varias dessas gravacoes num pedido so, em ordem (diario e variaveis);
--   MISSOES (ADR-0153, teste): as nossas quests na aba Missoes do diario (INFAIJRL.lua), depois das
--     do jogo, quando o jogo monta a tabela dela;
--   ANDAR (ADR-0148): um SPAWN (ou uma chegada) com to_x/to_y enfileira MoveToPoint() (acao do
--     proprio jogo, modelo fixo) nas nossas recem-criadas com o nome: nascem na porta e andam ate o
--     ponto, e ficam la (teste 2026-11-30: a ordem e repetida na conta, 3 s depois, porque a dada
--     no instante da criacao se perdia);
--   CALL (ADR-0148): tambem sobre uma criatura nossa, quando a quest a declara;
--   REWARD (ADR-0148): o lider executa na hora GiveGoldForce() e AddexperienceParty() (modelo fixo,
--     valores da quest curada); depois de 1 s le o ouro do grupo: observed 1 se subiu exatamente o
--     valor (sem ouro, se o XP do lider subiu), senao UNVERIFIED (o servico nunca reenvia);
--   MAGIAS (teste 2026-11-30): a cada 200 ms le a acao atual do grupo; uma magia com alvo numa
--     nossa, ou num ponto perto dela, a deixa provocada (vale na proxima contagem);
--   COUNT (ADR-0140): so le. Conta na area as criaturas VIVAS com o nosso nome e responde na hora,
--     sem executar nada. O seletor do jogo devolve tambem os corpos: o estado de morte (0x800,
--     a mesma checagem da caixa) os tira da conta, de COUNT, de SPAWN e de DESPAWN.
-- Responde no console (espelhado no InfinityLoader.log):
--   INFAI-ACT {"schema":"infinity-ai.act.v1","action_id":...,"status":"ACCEPTED|DONE|REFUSED",
--              "observed":N,"reason":...}
-- DONE traz quantas criaturas com o nosso nome a area tinha antes (before) e tem depois (observed),
-- e quantas criaturas a area tinha ao todo antes (seen_before) e depois (seen): as copias pedidas
-- nas duas contagens (ADR-0143), ou nenhuma, e a confirmacao do host. So arquivos IA* sao criados e so nomes INFAI_
-- sao removidos; nada do jogo original e tocado. O modulo
-- nunca atribui valores ao motor: so executa acoes do proprio jogo.
-- As tres acoes estao no INSTANT.IDS e rodam na hora (EEex ...Instantly), sem passar pela fila de
-- quem age: no laboratorio (ADR-0142), um CreateCreature na fila do lider se perdeu quando o
-- primeiro inimigo nascido hostil pausou o jogo e o grupo entrou em combate.

INFAI_ACT_SCHEMA = "infinity-ai.act.v1"
INFAI_ACT_POLL_MS = 500
INFAI_ACT_CHECK_MS = 3000        -- espera antes de contar o resultado
INFAI_ACT_RANGE = 30000          -- a area inteira; o motor usa raio de 16 bits com sinal (65535 vira -1)
INFAI_ACT_STATE_DEAD = 0x800     -- STATE.IDS: o seletor do jogo devolve tambem os corpos (lab, ADR-0140)
INFAI_ACT_EVILCUTOFF = 200       -- EA.IDS: de 200 para cima e inimigo do grupo (ADR-0142)
INFAI_ACT_ALLY = 4               -- EA.IDS ALLY: o aliado nosso, o circulo verde (ADR-0160)
INFAI_ACT_MAX_COUNT = 8          -- ADR-0143: copias criadas juntas num pedido
INFAI_ACT_COPY_STEP = 40         -- ADR-0143: pixels entre uma copia e a seguinte
INFAI_ACT_ESCAPE_MS = 30000      -- ADR-0144: quanto a saida pela porta pode levar
INFAI_ACT_ESCAPE_STEP_MS = 1000  -- ADR-0144: de quanto em quanto se conta durante a saida
INFAI_ARR_SETTLE_MS = 300        -- ADR-0145: espera minima depois da troca de area
INFAI_LOOKOUT_SHOUT_MS = 3000   -- teste 2026-11-30: o vigia grita parado antes de correr
INFAI_DOOR_RADIUS = 60           -- ADR-0146: px em volta do ponto da passagem
INFAI_DOOR_STILL_MS = 1000       -- ADR-0146: quanto o lider fica no ponto antes de passar
INFAI_DOOR_RELOAD_MS = 5000      -- ADR-0146: rele o plano de passagens com o grupo na area
INFAI_ACT_REWARD_MS = 1000       -- ADR-0148: espera antes de conferir o ouro
INFAI_ACT_MAX_GOLD = 10000       -- ADR-0148: os limites da recompensa de uma quest
INFAI_ACT_MAX_XP = 50000

INFAI_ACT_State = INFAI_ACT_State or { done = {}, check = nil, next_poll = 0, arrivals = {},
	arr_area = nil }

local function infai_json_string(s)
	s = string.gsub(s, '[%c"\\]', function(c)
		if c == '"' then return '\\"' end
		if c == '\\' then return '\\\\' end
		return string.format('\\u%04x', string.byte(c))
	end)
	return '"' .. s .. '"'
end

local function infai_act_emit(id, status, observed, reason, before, seen, seen_before, px, py, hostile)
	print("INFAI-ACT {" ..
		'"schema":' .. infai_json_string(INFAI_ACT_SCHEMA) ..
		',"action_id":' .. infai_json_string(id) ..
		',"status":' .. infai_json_string(status) ..
		',"observed":' .. (type(observed) == "number" and string.format("%d", observed) or "null") ..
		',"reason":' .. (reason and infai_json_string(reason) or "null") ..
		',"before":' .. (type(before) == "number" and string.format("%d", before) or "null") ..
		',"seen":' .. (type(seen) == "number" and string.format("%d", seen) or "null") ..
		',"seen_before":' .. (type(seen_before) == "number" and string.format("%d", seen_before) or "null") ..
		(type(px) == "number" and string.format(',"x":%d,"y":%d', px, py) or "") ..
		(type(hostile) == "number" and string.format(',"hostile":%d', hostile) or "") .. '}')
end

-- So o arquivo de pedido do servico e descartado do cache (como INFAIRSP na caixa).
local function infai_act_drop_cached(resref)
	return pcall(function()
		local res = EEex_Resource_Fetch(resref or "INFAIACT", "LUA")
		if res ~= nil then EngineGlobals.dimmDump(res) end
	end)
end

local function infai_act_op_ok(op)
	return op == "SPAWN_CREATURE" or op == "DESPAWN" or op == "COUNT" or op == "SET_HOSTILE"
		or op == "CALL" or op == "ESCAPE" or op == "WHERE" or op == "REWARD" or op == "RUN"
		or op == "ATTACK" or op == "NOTICE" or op == "SET_VAR" or op == "VARS" or op == "JOURNAL"
		or op == "WRITE" or op == "CAST"
end

local function infai_act_int(v, lo, hi)
	return type(v) == "number" and v == math.floor(v) and v >= lo and v <= hi
end

local function infai_act_valid(req)
	if type(req) ~= "table" or type(req.action_id) ~= "string" then return false end
	if not string.match(req.action_id, "^[a-z0-9]+$") or #req.action_id ~= 10 then return false end
	if not infai_act_op_ok(req.op) then return false end
	if type(req.area) ~= "string" or not string.match(req.area, "^[A-Z0-9]+$") or #req.area > 8 then
		return false
	end
	if type(req.name) ~= "string" or #req.name > 32 then return false end
	if req.op == "CALL" then
		-- ADR-0144: o nome de script de quem oferece a quest e uma frase do dialog.tlk; so
		-- exibicao. ADR-0148: pode ser uma criatura nossa, quando a quest a declara.
		if not string.match(req.name, "^[A-Z0-9_]+$") then
			return false
		end
		local r = req.strref
		if type(r) ~= "number" or r ~= math.floor(r) or r < 0 or r > 999999 then return false end
		return true
	end
	-- O nome e sempre nosso: INFAI_ e letras, numeros ou sublinhado, ate 32 caracteres.
	if not string.match(req.name, "^INFAI_[A-Z0-9_]+$") then
		return false
	end
	if req.op == "SET_VAR" then
		-- ADR-0153: uma variavel NOSSA (INFAI_*), de 0 a 9, nunca INFAI_PARTY nem INFAI_VARS
		return req.name ~= "INFAI_PARTY" and req.name ~= "INFAI_VARS" and infai_act_int(req.value, 0, 9)
			and (req.count == nil or req.count == 1)
	elseif req.op == "JOURNAL" then
		-- ADR-0153: uma frase do dialog.tlk no diario do jogo; 0 em andamento, 1 concluida
		return req.name == "INFAI_PARTY" and infai_act_int(req.strref, 0, 999999)
			and (req.value == 0 or req.value == 1) and (req.count == nil or req.count == 1)
	elseif req.op == "WRITE" then
		-- teste 2026-11-30: varias gravacoes de uma vez, em ordem: "V:INFAI_X=1" (uma variavel
		-- NOSSA, 0 a 9) e "J:strref:0|1" (uma frase do dialog.tlk no diario); de 1 a 16
		if req.name ~= "INFAI_PARTY" or type(req.text) ~= "string" or #req.text > 1100 then return false end
		local n = 0
		for item in string.gmatch(req.text, "[^,]+") do
			local vname = string.match(item, "^V:(INFAI_[A-Z0-9_]+)=%d$")
			local jref = string.match(item, "^J:(%d+):[01]$")
			if vname ~= nil then
				if #vname > 32 or vname == "INFAI_PARTY" or vname == "INFAI_VARS" then return false end
			elseif jref == nil or #jref > 6 then
				return false
			end
			n = n + 1
		end
		return n >= 1 and n <= 16 and (req.count == nil or req.count == 1)
			and (req.value == nil or req.value == 0)
	elseif req.op == "VARS" then
		-- ADR-0153: so le variaveis nossas, de 1 a 32 nomes INFAI_*
		if req.name ~= "INFAI_VARS" or type(req.text) ~= "string" or #req.text > 1100 then return false end
		local n = 0
		for v in string.gmatch(req.text, "[^,]+") do
			if not string.match(v, "^INFAI_[A-Z0-9_]+$") or #v > 32 then return false end
			n = n + 1
		end
		return n >= 1 and n <= 32
	elseif req.value ~= nil and req.value ~= 0
			and not (req.op == "SPAWN_CREATURE" and req.value == 1) then
		-- CR-2026-051: um SPAWN pode pedir value 1 (ficam hostis assim que nascem)
		return false
	end
	if req.op == "CAST" or (req.op == "SPAWN_CREATURE" and req.text ~= nil and req.text ~= "") then
		-- CR-2026-051: o SPAWN pode levar as magias, no mesmo formato, lancadas assim que nascem
		-- ADR-0160: de 1 a 3 magias, cada uma "MAGIA:E" (o inimigo mais proximo) ou "MAGIA:S" (em si)
		if type(req.text) ~= "string" or #req.text > 40 then return false end
		local n = 0
		for item in string.gmatch(req.text, "[^,]+") do
			local spell = string.match(item, "^([A-Z0-9_#]+):[ES]$")
			if spell == nil or #spell > 8 then return false end
			n = n + 1
		end
		if n < 1 or n > 3 or (req.op == "CAST" and req.count ~= nil and req.count ~= 1) then
			return false
		end
	end
	if req.op == "NOTICE" then
		-- ADR-0152 (teste): uma linha da quest no registro de mensagens; so texto, nenhum codigo.
		if req.name ~= "INFAI_PARTY" or type(req.text) ~= "string" or #req.text < 1
				or #req.text > 400 or string.find(req.text, "[%c]") then
			return false
		end
		return req.count == nil or req.count == 1
	elseif req.text ~= nil and req.text ~= "" and req.op ~= "VARS" and req.op ~= "WRITE"
			and req.op ~= "CAST" and req.op ~= "SPAWN_CREATURE" then
		return false
	end
	if req.op == "REWARD" then
		-- ADR-0148: so ouro e XP dentro dos limites, ao menos um; nenhuma criatura e nomeada.
		if req.name ~= "INFAI_PARTY" or not infai_act_int(req.gold, 0, INFAI_ACT_MAX_GOLD)
				or not infai_act_int(req.xp, 0, INFAI_ACT_MAX_XP) or req.gold + req.xp == 0 then
			return false
		end
		return req.count == nil or req.count == 1
	elseif (req.gold ~= nil and req.gold ~= 0) or (req.xp ~= nil and req.xp ~= 0) then
		return false
	end
	local tx, ty = req.to_x, req.to_y
	if tx ~= nil or ty ~= nil then
		-- ADR-0148: o ponto ate onde andar, os dois ou nenhum, so num SPAWN com ponto de nascer
		if not infai_act_int(tx, -1, 32767) or not infai_act_int(ty, -1, 32767)
				or (tx < 0) ~= (ty < 0) then
			return false
		end
		local party = req.op == "WHERE"
			and (req.name == "INFAI_PARTY_NEAR" or req.name == "INFAI_PARTY_FAR")
		if tx >= 0 and req.op ~= "RUN" and req.op ~= "ESCAPE" and not party
				and (req.op ~= "SPAWN_CREATURE" or type(req.x) ~= "number" or req.x < 0) then
			return false
		end
	end
	-- ADR-0152: RUN sempre leva o ponto ate onde correr
	if req.op == "RUN" and (type(tx) ~= "number" or tx < 0) then return false end
	-- ADR-0152 (ajuste): ATTACK so contra nomes nossos, de 1 a 4, nunca o proprio atacante
	if req.op == "ATTACK" then
		if type(req.target) ~= "string" or #req.target > 140 then return false end
		local n = 0
		for t in string.gmatch(req.target, "[^,]+") do
			if not string.match(t, "^INFAI_[A-Z0-9_]+$") or #t > 32 or t == req.name then return false end
			n = n + 1
		end
		if n < 1 or n > 4 then return false end
	elseif req.target ~= nil and req.target ~= "" then
		return false
	end
	if req.op == "SPAWN_CREATURE" then
		-- So os nossos arquivos de criatura (IA*), que trazem o nome nosso dentro.
		if type(req.cre) ~= "string" or not string.match(req.cre, "^IA[A-Z0-9]+$") or #req.cre > 8 then
			return false
		end
		for _, v in ipairs({ req.x, req.y }) do
			if type(v) ~= "number" or v ~= math.floor(v) or v < -1 or v > 32767 then return false end
		end
		if type(req.facing) ~= "number" or req.facing < 0 or req.facing > 15 then return false end
		-- ADR-0143: as copias nascem juntas, de 1 a 8 (o limite de copies de uma presenca)
		local n = req.count
		if type(n) ~= "number" or n ~= math.floor(n) or n < 1 or n > INFAI_ACT_MAX_COUNT then return false end
		-- ADR-0152 (teste): os pontos das copias, ao menos um por copia, ate 8
		if req.spots ~= nil and req.spots ~= "" then
			if type(req.spots) ~= "string" or #req.spots > 100
					or not string.match(req.spots, "^%d+%.%d+[,%d%.]*$") then return false end
			local k = 0
			for sx, sy in string.gmatch(req.spots, "(%d+)%.(%d+)") do
				if tonumber(sx) > 32767 or tonumber(sy) > 32767 then return false end
				k = k + 1
			end
			if k < n or k > INFAI_ACT_MAX_COUNT then return false end
		end
	elseif req.count ~= nil and req.count ~= 1 then
		return false
	elseif req.spots ~= nil and req.spots ~= "" then
		return false
	end
	return true
end

local function infai_act_area()
	local ok, area = pcall(EEex_Area_GetVisible)
	if ok then return area end
	return nil
end

local function infai_act_area_name(area)
	local ok, name = pcall(function() return area.m_resref:get() end)
	if ok then return name end
	return nil
end

-- Morta pelo estado do proprio jogo (bit 0x800), como a caixa faz; sem leitura, conta como viva.
local function infai_act_dead(sprite)
	local ok, state = pcall(function() return sprite.m_baseStats.m_generalState end)
	if not ok or type(state) ~= "number" then return false end
	return math.floor(state / INFAI_ACT_STATE_DEAD) % 2 == 1
end

-- ADR-0152 (teste): escondido nas sombras ou invisivel (STATE.IDS 0x10 e 0x400000), pelo estado
-- atual (derivado); sem leitura, conta como visivel.
INFAI_ACT_STATE_INVISIBLE = 0x10
INFAI_ACT_STATE_IMPINVIS = 0x400000
local function infai_act_hidden(sprite)
	local ok, state = pcall(function() return sprite.m_derivedStats.m_generalState end)
	if not ok or type(state) ~= "number" then
		ok, state = pcall(function() return sprite.m_baseStats.m_generalState end)
	end
	if not ok or type(state) ~= "number" then return false end
	return math.floor(state / INFAI_ACT_STATE_INVISIBLE) % 2 == 1
		or math.floor(state / INFAI_ACT_STATE_IMPINVIS) % 2 == 1
end

-- ADR-0152 (teste): dos membros VIVOS e VISIVEIS do grupo nesta area, o mais perto (ou o mais
-- longe) de um ponto; responde quantos contam e o ponto dele.
local function infai_act_party_point(area, tx, ty, far)
	local best, bd, n = nil, nil, 0
	for i = 0, 5 do
		local ok, s = pcall(EEex_Sprite_GetInPortrait, i)
		if ok and s ~= nil and not infai_act_dead(s) and not infai_act_hidden(s) then
			local okp, x, y, here = pcall(function()
				return s.m_pos.x, s.m_pos.y, EEex_UDEqual(s.m_pArea, area)
			end)
			if okp and here == true and type(x) == "number" then
				n = n + 1
				local d = (x - tx) * (x - tx) + (y - ty) * (y - ty)
				if bd == nil or (far and d > bd) or (not far and d < bd) then
					best, bd = { x, y }, d
				end
			end
		end
	end
	return n, best
end

-- ADR-0152 (teste, 2026-11-29): uma magia sem dano (Emaranhar) nao deixa o alvo hostil no jogo.
-- Provocada e a criatura ferida (PV abaixo do maximo), com estado de incapacidade (STATE.IDS:
-- dormindo 0x1, panico 0x4, atordoada 0x8, indefesa 0x20, silenciada 0x1000, envenenada 0x4000,
-- lenta 0x10000, cega 0x40000, debilitada 0x100000) ou com mais efeitos ativos do que tinha na
-- primeira vez que foi contada. Sem leitura, nada conta.
INFAI_ACT_AFFECTED_STATES = { 0x1, 0x4, 0x8, 0x20, 0x1000, 0x4000, 0x10000, 0x40000, 0x100000 }
INFAI_ACT_EffectBase = INFAI_ACT_EffectBase or {}
-- Teste 2026-11-30: Emaranhar de novo nao provocou (salvaram, ou o efeito nao se le). Provocada
-- tambem e a nossa criatura que um membro do grupo escolheu como alvo de uma magia (acao atual
-- Spell, ForceSpell, SpellNoDec, ACTION.IDS 31, 113, 191), ou perto do ponto de uma magia num
-- ponto (SpellPoint, ForceSpellPoint, SpellPointNoDec, 95, 114, 192), lido a cada 200 ms.
INFAI_ACT_Aimed = INFAI_ACT_Aimed or {}
INFAI_ACT_SPELL_RADIUS = 250
local function infai_act_spell_kind(act)
	if act == 31 or act == 113 or act == 191 then return "at" end
	if act == 95 or act == 114 or act == 192 then return "point" end
	return nil
end
-- Responde o motivo (ferida, estado, magia, efeitos) ou nil. Teste 2026-11-30: os efeitos dos
-- itens de quem acabou de nascer chegam depois; nos primeiros 3 s a base so sobe, nunca provoca.
INFAI_ACT_EFFECT_SETTLE_MS = 3000
local function infai_act_provoked(sprite)
	local okh, hp, maxhp = pcall(function()
		return sprite.m_baseStats.m_hitPoints, sprite.m_derivedStats.m_nMaxHitPoints
	end)
	if okh and type(hp) == "number" and type(maxhp) == "number" and maxhp > 0 and hp < maxhp then
		return "ferida"
	end
	local oks, state = pcall(function() return sprite.m_derivedStats.m_generalState end)
	if oks and type(state) == "number" then
		for _, bit in ipairs(INFAI_ACT_AFFECTED_STATES) do
			if math.floor(state / bit) % 2 == 1 then return "estado" end
		end
	end
	local okid, sid = pcall(function() return sprite.m_id end)
	if okid and sid ~= nil and INFAI_ACT_Aimed[sid] then return "magia" end
	local oke, id, n = pcall(function() return sprite.m_id, sprite.m_timedEffectList.m_nCount end)
	if oke and id ~= nil and type(n) == "number" then
		local now = Infinity_GetClockTicks()
		local base = INFAI_ACT_EffectBase[id]
		if type(base) ~= "table" then
			INFAI_ACT_EffectBase[id] = { n = n, at = now }
		elseif now < base.at + INFAI_ACT_EFFECT_SETTLE_MS then
			if n > base.n then base.n = n end
		elseif n > base.n then
			return "efeitos"
		end
	end
	return nil
end

-- Hostil pela alianca do proprio jogo (EA.IDS); sem leitura, nao conta como hostil.
local function infai_act_hostile(sprite)
	local ok, ea = pcall(function() return sprite.m_typeAI.m_EnemyAlly end)
	return ok and type(ea) == "number" and ea >= INFAI_ACT_EVILCUTOFF
end

-- As criaturas VIVAS da area com este nome de script (comparacao sem caixa), e quantas a busca viu
-- ao todo (diagnostico: zero visto quer dizer busca quebrada, nao criatura ausente).
local function infai_act_find(area, name)
	local found, seen = {}, 0
	pcall(function()
		-- Sem linha de visao: o EEex faz "bCheckForLineOfSight or 1", entao false LIGA a checagem
		-- (do canto 0,0 ninguem esta a vista; laboratorio, S1x). Zero e verdadeiro em Lua e a desliga.
		local all = EEex_Area_GetAllOfTypeStringInRange(area, 0, 0, "[ANYONE]", INFAI_ACT_RANGE, 0, 0)
		seen = #all
		for _, sprite in ipairs(all) do
			local okn, script = pcall(function() return sprite.m_scriptName:get() end)
			if okn and type(script) == "string" and string.upper(script) == string.upper(name)
					and not infai_act_dead(sprite) then
				table.insert(found, sprite)
			end
		end
	end)
	return found, seen
end

-- Teste 2026-11-30: o que cada membro do grupo esta lancando agora (so le) e, entre as nossas
-- (INFAI_*) da area, quem e o alvo ou esta perto do ponto: fica provocada (INFAI_ACT_Aimed).
local function infai_act_watch_spells(area)
	local ours = nil
	for i = 0, 5 do
		local ok, s = pcall(EEex_Sprite_GetInPortrait, i)
		local oka, act, x, y, target = false, nil, nil, nil, nil
		if ok and s ~= nil then
			oka, act, x, y, target = pcall(function()
				local a = s.m_curAction
				return a.m_actionID, a.m_dest.x, a.m_dest.y, a.m_acteeID.m_Instance
			end)
		end
		local kind = oka and infai_act_spell_kind(act) or nil
		if kind ~= nil then
			if ours == nil then
				ours = {}
				pcall(function()
					local all = EEex_Area_GetAllOfTypeStringInRange(area, 0, 0, "[ANYONE]",
						INFAI_ACT_RANGE, 0, 0)
					for _, sp in ipairs(all) do
						local okn, script = pcall(function() return sp.m_scriptName:get() end)
						if okn and type(script) == "string" and string.sub(string.upper(script), 1, 6) == "INFAI_"
								and not infai_act_dead(sp) then
							table.insert(ours, sp)
						end
					end
				end)
			end
			for _, sp in ipairs(ours) do
				local okp, id, px, py = pcall(function() return sp.m_id, sp.m_pos.x, sp.m_pos.y end)
				if okp and id ~= nil then
					local hit = kind == "at" and target == id
					if kind == "point" and type(x) == "number" and type(px) == "number" then
						hit = (px - x) * (px - x) + (py - y) * (py - y)
							<= INFAI_ACT_SPELL_RADIUS * INFAI_ACT_SPELL_RADIUS
					end
					if hit and not INFAI_ACT_Aimed[id] then
						INFAI_ACT_Aimed[id] = true
						print(string.format("INFAI-DIAG magia do grupo (acao %d) provocou %s",
							act, tostring(sp.m_scriptName:get())))
					end
				end
			end
		end
	end
end

-- O lider executa na hora CreateCreature uma vez por copia, um passo ao lado a cada uma (ADR-0143).
-- Devolve nil se deu certo, ou o motivo da recusa.
-- ADR-0152 (teste): os pontos das copias, "x.y,x.y" (validados antes); vazio sem pontos.
local function infai_act_spots(text)
	local out = {}
	if type(text) ~= "string" then return out end
	for sx, sy in string.gmatch(text, "(%d+)%.(%d+)") do table.insert(out, { tonumber(sx), tonumber(sy) }) end
	return out
end

-- Teste 2026-11-30: o grupo pode estar dividido (um batedor passou sozinho); quem cria e um membro
-- do grupo NESTA area (o lider, se estiver nela), pois CreateCreature cria na area de quem age.
local function infai_act_actor(area)
	for i = 0, 5 do
		local ok, s = pcall(EEex_Sprite_GetInPortrait, i)
		if ok and s ~= nil then
			local okp, here = pcall(function() return EEex_UDEqual(s.m_pArea, area) end)
			if okp and here == true then return s end
		end
	end
	return nil
end

local function infai_act_create(area, cre, x, y, facing, n, spots)
	local leader = infai_act_actor(area)
	if leader == nil then return "NO_PARTY" end
	if x < 0 then
		local okp = pcall(function() x, y = leader.m_pos.x + 60, leader.m_pos.y + 30 end)
		if not okp then return "NO_POINT" end
	end
	local pts = infai_act_spots(spots)
	local first = #pts - n                  -- as que faltam nascem nos ultimos pontos
	for i = 0, n - 1 do
		local xi = math.min(x + INFAI_ACT_COPY_STEP * i, 32767)
		local yi = y
		if #pts > 0 and pts[first + i + 1] ~= nil then xi, yi = pts[first + i + 1][1], pts[first + i + 1][2] end
		local action = string.format('CreateCreature("%s",[%d.%d],%d)', cre, xi, yi, facing)
		local okq = pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly, action, leader)
		if not okq then return "ACTION_FAILED" end
	end
	return nil
end

-- ADR-0148: as nossas com o nome andam ate o ponto (MoveToPoint, modelo fixo, na fila delas).
-- ADR-0142: Enemy() (acao do proprio jogo, INSTANT.IDS) numa criatura nossa; o unico lugar.
local function infai_act_enemy(sprite)
	pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly, "Enemy()", sprite)
end

-- DESPAWN: a criatura nossa some (DestroySelf, acao do proprio jogo); o unico lugar.
local function infai_act_destroy(sprite)
	pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly, "DestroySelf()", sprite)
end

-- ADR-0144: uma frase do dialog.tlk sobre a cabeca (so exibicao); o unico lugar.
local function infai_act_say(sprite, strref)
	return pcall(EEex_Sprite_DisplayTextRef, sprite, strref, { overHead = true })
end

local function infai_act_walk_one(sprite, tx, ty)
	local action = string.format('MoveToPoint([%d.%d])', tx, ty)
	pcall(EEex_Action_QueueResponseStringOnAIBase, action, sprite)
end

local function infai_act_walk(area, name, tx, ty)
	if type(tx) ~= "number" or tx < 0 then return end
	for _, sprite in ipairs(infai_act_find(area, name)) do
		infai_act_walk_one(sprite, tx, ty)
	end
end

-- ADR-0152 (ajuste): as nossas com o nome atacam outras nossas (Attack, modelo fixo, na fila
-- delas); os atacantes se dividem entre os alvos ainda vivos. Responde quantos receberam a ordem.
-- O unico modelo de Attack: as nossas atacam as nossas pelo nome de script (ADR-0152).
-- CR-2026-055 (laboratorio 2026-12-15): a ordem vem primeiro. Na fila, o Attack esperava a luta
-- que o roteiro dela ja tinha comecado: os ogros paravam nas sentinelas do portao em vez de descer
-- aos refugiados. ClearActions (INSTANT.IDS, do proprio jogo) limpa a fila dela antes.
-- Segundo teste da mesma CR: o Attack so acha o alvo no alcance da visao de quem ataca. Os ogros
-- dos cantos, a mais de 1000 px dos refugiados, ficaram parados. Longe, ela anda antes ate o
-- ponto onde o alvo esta (o MoveToPoint de modelo fixo) e ataca de la.
local INFAI_ACT_SIGHT = 300

local function infai_act_order_attack(area, sprite, target)
	pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly, "ClearActions(Myself)", sprite)
	local t = infai_act_find(area, target)[1]
	if t ~= nil then
		local ok, far, tx, ty = pcall(function()
			local dx, dy = t.m_pos.x - sprite.m_pos.x, t.m_pos.y - sprite.m_pos.y
			return dx * dx + dy * dy > INFAI_ACT_SIGHT * INFAI_ACT_SIGHT, t.m_pos.x, t.m_pos.y
		end)
		if ok and far then infai_act_walk_one(sprite, tx, ty) end
	end
	local action = string.format('Attack("%s")', target)
	pcall(EEex_Action_QueueResponseStringOnAIBase, action, sprite)
end

local function infai_act_attack(area, name, target)
	local alive = {}
	for t in string.gmatch(target, "[^,]+") do
		if #infai_act_find(area, t) > 0 then table.insert(alive, t) end
	end
	if #alive == 0 then return 0 end
	local found = infai_act_find(area, name)
	for i, sprite in ipairs(found) do
		infai_act_order_attack(area, sprite, alive[((i - 1) % #alive) + 1])
	end
	return #found
end

-- CR-2026-053 (laboratorio 2026-12-14): os aliados nossos da area (INFAI_*, EA ALLY, vivos) vao
-- contra as nossas com o nome, que viraram inimigas. O WTASIGHT deles so ataca quem estiver vendo:
-- o Garret, a uns 440 px do Helmuth, ficou parado ate os assassinos chegarem. Uma ordem do proprio
-- jogo (Attack), depois o script deles segue. Responde quantos receberam a ordem.
local function infai_act_allies_attack(area, target)
	local n = 0
	pcall(function()
		local all = EEex_Area_GetAllOfTypeStringInRange(area, 0, 0, "[ANYONE]", INFAI_ACT_RANGE, 0, 0)
		for _, sprite in ipairs(all) do
			local okn, script = pcall(function() return sprite.m_scriptName:get() end)
			local oke, ea = pcall(function() return sprite.m_typeAI.m_EnemyAlly end)
			if okn and type(script) == "string" and string.upper(string.sub(script, 1, 6)) == "INFAI_"
					and oke and ea == INFAI_ACT_ALLY and not infai_act_dead(sprite) then
				infai_act_order_attack(area, sprite, target)
				n = n + 1
			end
		end
	end)
	return n
end

-- ADR-0160: as nossas com o nome lancam, em ordem, as magias pedidas (SpellRES, acao do proprio
-- jogo, modelo fixo, na fila delas), no inimigo mais proximo ou em si mesmas. SpellRES so lanca o
-- que a criatura tem memorizado: nenhuma magia de graca. O unico lugar com SpellRES. Responde
-- quantas receberam a ordem.
local function infai_act_cast(area, name, text)
	local found = infai_act_find(area, name)
	for _, sprite in ipairs(found) do
		for item in string.gmatch(text, "[^,]+") do
			local spell, t = string.match(item, "^([A-Z0-9_#]+):([ES])$")
			if spell ~= nil then
				local target = (t == "S") and "Myself" or "NearestEnemyOf(Myself)"
				pcall(EEex_Action_QueueResponseStringOnAIBase,
					string.format('SpellRES("%s",%s)', spell, target), sprite)
			end
		end
	end
	return #found
end

-- ADR-0148: o ouro do grupo e o XP do lider, so leitura; nil sem leitura. Varios caminhos, o
-- primeiro que der um numero vale (laboratorio 2026-11-26: m_nPartyGold nao leu; a interface do
-- proprio jogo usa game:GetPartyGold()). Um Primitive<> do EEex traz o numero em m_value.
local function infai_act_num(get)
	local ok, v = pcall(get)
	if not ok then return nil end
	if type(v) == "number" then return v end
	if v ~= nil then
		local okv, inner = pcall(function() return v.m_value end)
		if okv and type(inner) == "number" then return inner end
	end
	return nil
end

local INFAI_ACT_GOLD_READS = {
	function() return game:GetPartyGold() end,
	function() return EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_nPartyGold end,
	function() return EngineGlobals.g_pBaldurChitin.m_pObjectGame.m_nPartyGold end,
}

local INFAI_ACT_XP_READS = {
	function() return EEex_Sprite_GetActiveStats(EEex_Sprite_GetInPortrait(0)).m_nXP end,
	function() return EEex_Sprite_GetInPortrait(0).m_baseStats.m_xp end,
}

local function infai_act_first(reads)
	for i = 1, #reads do
		local v = infai_act_num(reads[i])
		if v ~= nil then return v, i end
	end
	return nil, nil
end

local function infai_act_gold() return infai_act_first(INFAI_ACT_GOLD_READS) end
local function infai_act_xp() return infai_act_first(INFAI_ACT_XP_READS) end

-- Um membro do grupo ja esta nesta area (o motor o poe depois de trocar a area visivel); teste
-- 2026-11-30: pode ser so o batedor que passou sozinho.
local function infai_act_member_in(area)
	return infai_act_actor(area) ~= nil
end

-- ADR-0146: as passagens que a quest abriu (INFAIDOR) nesta area: o lider parado no ponto, por
-- um segundo, leva o grupo pela acao do proprio jogo de trocar de area. So de/para areas nossas
-- (IA e quatro digitos), nunca com inimigo vivo na area, e so depois de o lider sair do ponto uma
-- vez (para nao voltar ao chegar). Teste 2026-11-30 (mantenedor): outro membro parado no ponto
-- passa sozinho (o batedor vai na frente), com as mesmas regras, cada um com o seu estado.
local function infai_door_ok(e, name)
	if type(e) ~= "table" or type(e.id) ~= "string" or not string.match(e.id, "^[a-z0-9]+$")
			or #e.id ~= 10 or e.area ~= name or type(e.to) ~= "string"
			or not string.match(e.to, "^[A-Z0-9]+$") or #e.to > 8 or e.to == e.area then
		return false
	end
	if not string.match(e.area, "^IA%d%d%d%d$") and not string.match(e.to, "^IA%d%d%d%d$") then
		return false
	end
	for _, v in ipairs({ e.x, e.y, e.to_x, e.to_y }) do
		if type(v) ~= "number" or v ~= math.floor(v) or v < 0 or v > 32767 then return false end
	end
	return type(e.facing) == "number" and e.facing >= 0 and e.facing <= 15
end

local function infai_door_load(name)
	local st = INFAI_ACT_State
	st.doors = {}
	INFAI_DOOR_Plan = nil
	infai_act_drop_cached("INFAIDOR")
	pcall(Infinity_DoFile, "INFAIDOR")
	if type(INFAI_DOOR_Plan) ~= "table" then return end
	for _, e in ipairs(INFAI_DOOR_Plan) do
		if infai_door_ok(e, name) then
			table.insert(st.doors, { e = e, armed = {}, since = {} })
		end
	end
end

local function infai_door_enemy(area)
	local ok, any = pcall(function()
		local all = EEex_Area_GetAllOfTypeStringInRange(area, 0, 0, "[ANYONE]", INFAI_ACT_RANGE, 0, 0)
		for _, sprite in ipairs(all) do
			if infai_act_hostile(sprite) and not infai_act_dead(sprite) then return true end
		end
		return false
	end)
	return not ok or any
end

local function infai_door_tick(area, now)
	local st = INFAI_ACT_State
	if st.doors == nil or #st.doors == 0 then return end
	for i = 0, 5 do
		local ok, member, mx, my, here = pcall(function()
			local s = EEex_Sprite_GetInPortrait(i)
			return s, s.m_pos.x, s.m_pos.y, EEex_UDEqual(s.m_pArea, area)
		end)
		if ok and member ~= nil and here == true and type(mx) == "number" and not infai_act_dead(member) then
			for _, d in ipairs(st.doors) do
				local dx, dy = mx - d.e.x, my - d.e.y
				local inside = dx * dx + dy * dy <= INFAI_DOOR_RADIUS * INFAI_DOOR_RADIUS
				if not inside then
					d.armed[i], d.since[i] = true, nil
				elseif d.armed[i] then
					d.since[i] = d.since[i] or now
					if now >= d.since[i] + INFAI_DOOR_STILL_MS and not infai_door_enemy(area) then
						d.armed[i], d.since[i] = false, nil
						local action = string.format('LeaveAreaLUA("%s","",[%d.%d],%d)', d.e.to, d.e.to_x,
							d.e.to_y, d.e.facing)
						local moved = 0
						for j = 0, 5 do               -- the leader takes everyone; another, only itself
							local okm, who = pcall(EEex_Sprite_GetInPortrait, j)
							if okm and who ~= nil and (i == 0 or j == i) then
								if pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly, action, who) then
									moved = moved + 1
								end
							end
						end
						infai_act_emit(d.e.id, "DONE", moved, nil, 0)
						return
					end
				end
			end
		end
	end
end

-- Teste 2026-11-30 (mantenedor): os grupos nossos que lutam (INFAIFGT, so nomes nossos). Quando um
-- deles e provocado (alvo de magia do grupo, preso, ferido ou enfeiticado), o grupo todo vira na
-- hora, como o jogo vira um grupo atacado; o servico confirma na contagem seguinte. Antes, a
-- provocacao so era vista na contagem do servico, ate 2 min depois do Emaranhar.
local function infai_fight_ok(n)
	return type(n) == "string" and #n <= 32 and string.match(n, "^INFAI_[A-Z0-9_]+$") ~= nil
end

local function infai_fight_load()
	local st = INFAI_ACT_State
	st.fights = {}
	INFAI_FIGHT_Plan = nil
	infai_act_drop_cached("INFAIFGT")
	pcall(Infinity_DoFile, "INFAIFGT")
	if type(INFAI_FIGHT_Plan) ~= "table" then return end
	for _, e in ipairs(INFAI_FIGHT_Plan) do
		if type(e) == "table" and type(e.area) == "string" and string.match(e.area, "^[A-Z0-9]+$")
				and #e.area <= 8 and infai_fight_ok(e.name) then
			local f = { area = e.area, name = e.name, seen = e.seen == true }
			if type(e.assault) == "string" and #e.assault <= 140 then
				local ok, n = true, 0
				for a in string.gmatch(e.assault, "[^,]+") do
					if not infai_fight_ok(a) or a == e.name then ok = false end
					n = n + 1
				end
				if ok and n >= 1 and n <= 4 then f.assault = e.assault end
			end
			if f.seen and type(e.sx) == "number" and e.sx >= 0 and e.sx <= 32767 and type(e.sy) == "number"
					and e.sy >= 0 and e.sy <= 32767 and type(e.sr) == "number" and e.sr >= 1 and e.sr <= 1000 then
				f.sx, f.sy, f.sr, f.away = e.sx, e.sy, e.sr, e.away == true
			end
			if e.lookout ~= nil and infai_fight_ok(e.lookout) and e.lookout ~= e.name
					and type(e.to_x) == "number" and e.to_x >= 0 and e.to_x <= 32767
					and type(e.to_y) == "number" and e.to_y >= 0 and e.to_y <= 32767 then
				f.lookout, f.to_x, f.to_y = e.lookout, e.to_x, e.to_y
				if type(e.shout) == "number" and e.shout == math.floor(e.shout) and e.shout >= 0
						and e.shout <= 999999 then
					f.shout = e.shout
				end
			end
			table.insert(st.fights, f)
		end
	end
end

-- As areas onde ha alguem do grupo (a que esta na tela e as de quem passou sozinho), pelo nome,
-- e se ha ali um membro vivo e visivel (nem escondido, nem invisivel).
local function infai_fight_areas(here)
	local out = {}
	local okn, hn = pcall(function() return here.m_resref:get() end)
	if okn and hn ~= nil then out[hn] = { area = here, seen = false } end
	for i = 0, 5 do
		local ok, s, a, n = pcall(function()
			local m = EEex_Sprite_GetInPortrait(i)
			return m, m.m_pArea, m.m_pArea.m_resref:get()
		end)
		if ok and s ~= nil and a ~= nil and n ~= nil then
			out[n] = out[n] or { area = a, seen = false }
			out[n].pts = out[n].pts or {}
			local okp, x, y = pcall(function() return s.m_pos.x, s.m_pos.y end)
			if not infai_act_dead(s) and not infai_act_hidden(s) and okp and type(x) == "number" then
				out[n].seen = true
				table.insert(out[n].pts, { x, y })
			end
		end
	end
	return out
end

-- O grupo (ou o seu vigia) provocado, ou visto (com `seen`, um membro visivel na area dele): o
-- grupo vira e o vigia corre, hostil, ate o ponto dele, uma vez (o servico confirma, grita a
-- frase e vigia a corrida como antes). Olha toda area com alguem do grupo, nao so a da tela.
local function infai_fight_watch(here)
	local st = INFAI_ACT_State
	st.fight_ran = st.fight_ran or {}
	local areas = infai_fight_areas(here)
	for _, f in ipairs(st.fights or {}) do
		local at = areas[f.area]
		if at ~= nil then
			local provoked, calm = (f.seen and at.seen) and "visto" or nil, {}
			if provoked and f.sx ~= nil then         -- by the point: off the boat (away) or near it
				provoked = nil
				for _, pt in ipairs(at.pts or {}) do
					local dx, dy = pt[1] - f.sx, pt[2] - f.sy
					local far = dx * dx + dy * dy > f.sr * f.sr
					if far == f.away then provoked = string.format("visto em %d.%d", pt[1], pt[2]) end
				end
			end
			for _, sprite in ipairs(infai_act_find(at.area, f.name)) do
				provoked = provoked or infai_act_provoked(sprite)
				if not infai_act_hostile(sprite) then table.insert(calm, sprite) end
			end
			local watcher = f.lookout ~= nil and infai_act_find(at.area, f.lookout) or {}
			for _, sprite in ipairs(watcher) do
				local why = infai_act_provoked(sprite)
				provoked = provoked or (why and ("vigia: " .. why))
			end
			if provoked and #calm > 0 then
				for _, sprite in ipairs(calm) do infai_act_enemy(sprite) end
				print(string.format("INFAI-DIAG grupo provocado: %s (%d virados, %s)", f.name, #calm, provoked))
			end
			-- teste 2026-11-30: quem ataca os refens (assault) corre para eles na hora, uma vez
			-- (lab: no primeiro instante as recem-criadas ainda nao estavam na area e a ordem foi a
			-- ninguem; so conta como dada quando alguem a recebeu)
			if provoked and f.assault ~= nil and not st.fight_ran[f.name] then
				local n = infai_act_attack(at.area, f.name, f.assault)
				if n > 0 then
					st.fight_ran[f.name] = true
					print(string.format("INFAI-DIAG ataque aos refens: %s (%d)", f.name, n))
				end
			end
			-- CR-2026-053: virou (provocado, pelo dialogo ou pelo servico): os aliados vao, uma vez
			local key = "aliados:" .. f.name
			if not st.fight_ran[key] then
				for _, sprite in ipairs(infai_act_find(at.area, f.name)) do
					if infai_act_hostile(sprite) then
						local n = infai_act_allies_attack(at.area, f.name)
						if n > 0 then
							st.fight_ran[key] = true
							print(string.format("INFAI-DIAG aliados contra: %s (%d)", f.name, n))
						end
						break
					end
				end
			end
			if provoked and #watcher > 0 and not st.fight_ran[f.lookout] then
				-- teste 2026-11-30 (mantenedor): hostil na hora, grita parado e so corre 3 s depois
				st.fight_ran[f.lookout] = true
				for _, sprite in ipairs(watcher) do
					infai_act_enemy(sprite)
					if f.shout ~= nil then
						local ok, err = infai_act_say(sprite, f.shout)
						if not ok then print("INFAI-DIAG grito falhou: " .. tostring(err)) end
					end
				end
				st.lookout_go = st.lookout_go or {}
				st.lookout_go[f.lookout] = { area = at.area, x = f.to_x, y = f.to_y,
					at = Infinity_GetClockTicks() + INFAI_LOOKOUT_SHOUT_MS }
				print(string.format("INFAI-DIAG vigia gritando: %s", f.lookout))
			end
		end
	end
end

-- ADR-0145: ao carregar uma area do plano de chegada (INFAIARR), conta e cria no mesmo instante o
-- que falta de cada nome, antes de o grupo dar o primeiro passo; cada entrada responde como um
-- SPAWN (antes, depois e o total da area), depois da mesma espera.
local function infai_arr_enter(area, name, now)
	local st = INFAI_ACT_State
	INFAI_ARR_Plan = nil
	infai_act_drop_cached("INFAIARR")
	pcall(Infinity_DoFile, "INFAIARR")
	local plan = INFAI_ARR_Plan
	if type(plan) ~= "table" then return end
	for _, e in ipairs(plan) do
		local req = type(e) == "table" and { action_id = e.action_id, op = "SPAWN_CREATURE",
			area = e.area, name = e.name, cre = e.cre, x = e.x, y = e.y, facing = e.facing,
			count = e.count, to_x = e.to_x, to_y = e.to_y, spots = e.spots } or nil
		if req ~= nil and req.area == name and type(req.action_id) == "string"
				and not st.done[req.action_id] and infai_act_valid(req) then
			st.done[req.action_id] = true
			local found, seen_before = infai_act_find(area, req.name)
			local missing = req.count - #found
			local refused = nil
			if missing > 0 then
				refused = infai_act_create(area, req.cre, req.x, req.y, req.facing, missing, req.spots)
				if refused == nil then infai_act_walk(area, req.name, req.to_x, req.to_y) end
			end
			if refused ~= nil then
				infai_act_emit(req.action_id, "REFUSED", nil, refused)
			else
				table.insert(st.arrivals, { id = req.action_id, name = req.name, before = #found,
					seen_before = seen_before, at = now + INFAI_ACT_CHECK_MS })
			end
		end
	end
end

local function infai_act_run(req, now)
	local st = INFAI_ACT_State
	local area = infai_act_area()
	if area == nil or infai_act_area_name(area) ~= req.area then
		infai_act_emit(req.action_id, "REFUSED", nil, "WRONG_AREA")
		return
	end
	if req.op == "COUNT" then
		-- ADR-0152 (teste): conta tambem quantas foram provocadas: hostis pelo jogo, feridas, com
		-- estado de incapacidade ou com efeitos novos (atacadas ou enfeiticadas do barco)
		local found, seen = infai_act_find(area, req.name)
		local hostile = 0
		for _, sprite in ipairs(found) do
			if infai_act_hostile(sprite) or infai_act_provoked(sprite) then hostile = hostile + 1 end
		end
		infai_act_emit(req.action_id, "DONE", #found, nil, #found, seen, nil, nil, nil, hostile)
		return
	end
	if req.op == "VARS" then
		-- ADR-0153: as variaveis nossas no save, na mesma ordem (0 quando nunca gravada)
		local hash = nil
		pcall(function() hash = EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_variables end)
		local values = {}
		for v in string.gmatch(req.text, "[^,]+") do
			local value = 0
			if hash ~= nil then
				local ok, got = pcall(function()
					local found = EEex_Variable_Find(hash, v)
					if found == nil then return 0 end
					return found.m_intValue
				end)
				if ok and type(got) == "number" then value = got end
			end
			table.insert(values, string.format("%d", value))
		end
		print("INFAI-ACT {" .. '"schema":' .. infai_json_string(INFAI_ACT_SCHEMA) ..
			',"action_id":' .. infai_json_string(req.action_id) .. ',"status":"DONE","observed":' ..
			string.format("%d", #values) .. ',"reason":null,"before":null,"seen":null,"seen_before":null' ..
			',"values":[' .. table.concat(values, ",") .. ']}')
		return
	end
	if req.op == "SET_VAR" or req.op == "JOURNAL" or req.op == "WRITE" then
		-- ADR-0153: pelo lider, com a acao do proprio jogo, de um modelo fixo
		local okl, leader = pcall(EEex_Sprite_GetInPortrait, 0)
		if not okl or leader == nil then
			infai_act_emit(req.action_id, "REFUSED", nil, "NO_PARTY")
			return
		end
		local function setvar(name, value)
			return pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly,
				string.format('SetGlobal("%s","GLOBAL",%d)', name, value), leader)
		end
		local function journal(strref, done)
			return pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly,
				string.format('AddJournalEntry(%d,%s)', strref, done == 1 and "QUEST_DONE" or "QUEST"), leader)
		end
		local function readback(name)
			local back = nil
			pcall(function()
				local found = EEex_Variable_Find(EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_variables, name)
				if found ~= nil then back = found.m_intValue end
			end)
			return back
		end
		if req.op == "WRITE" then                -- teste 2026-11-30: tudo de uma vez, em ordem
			local values = {}
			for item in string.gmatch(req.text, "[^,]+") do
				local vname, v = string.match(item, "^V:(INFAI_[A-Z0-9_]+)=(%d)$")
				local ok
				if vname ~= nil then
					ok = setvar(vname, tonumber(v))
					local back = readback(vname)
					table.insert(values, string.format("%d", type(back) == "number" and back or -1))
				else
					local jref, jdone = string.match(item, "^J:(%d+):([01])$")
					ok = journal(tonumber(jref), tonumber(jdone))
				end
				if not ok then
					infai_act_emit(req.action_id, "REFUSED", nil, "ACTION_FAILED")
					return
				end
			end
			print("INFAI-ACT {" .. '"schema":' .. infai_json_string(INFAI_ACT_SCHEMA) ..
				',"action_id":' .. infai_json_string(req.action_id) .. ',"status":"DONE","observed":' ..
				string.format("%d", #values) .. ',"reason":null,"before":null,"seen":null,"seen_before":null' ..
				',"values":[' .. table.concat(values, ",") .. ']}')
			return
		end
		local ok
		if req.op == "SET_VAR" then ok = setvar(req.name, req.value) else ok = journal(req.strref, req.value) end
		if not ok then
			infai_act_emit(req.action_id, "REFUSED", nil, "ACTION_FAILED")
			return
		end
		if req.op == "JOURNAL" then
			infai_act_emit(req.action_id, "DONE", 1, nil, 1)
			return
		end
		local back = readback(req.name)
		infai_act_emit(req.action_id, "DONE", back, nil, back)
		return
	end
	if req.op == "NOTICE" then
		-- ADR-0152 (teste): a falha da quest, na hora, no registro de mensagens do jogo
		local ok = pcall(Infinity_DisplayString, req.text)
		infai_act_emit(req.action_id, ok and "DONE" or "REFUSED", ok and 1 or nil,
			not ok and "ACTION_FAILED" or nil, ok and 1 or nil)
		return
	end
	if req.op == "RUN" then
		-- ADR-0152: as nossas vivas com o nome correm ate o ponto (MoveToPoint, modelo fixo);
		-- responde quantas receberam a ordem (0: nenhuma viva, nada foi feito)
		-- teste 2026-11-30: quem foge vira hostil, para o grupo poder ataca-lo antes do ponto
		local found, seen = infai_act_find(area, req.name)
		for _, sprite in ipairs(found) do infai_act_enemy(sprite) end
		local go = (st.lookout_go or {})[req.name]
		if go ~= nil then                            -- still shouting: it runs when it ends
			go.x, go.y = req.to_x, req.to_y
		else
			infai_act_walk(area, req.name, req.to_x, req.to_y)
		end
		infai_act_emit(req.action_id, "DONE", #found, nil, #found, seen)
		return
	end
	if req.op == "ATTACK" then
		local found, seen = infai_act_find(area, req.name)
		local n = infai_act_attack(area, req.name, req.target)
		infai_act_emit(req.action_id, "DONE", n, nil, #found, seen)
		return
	end
	if req.op == "CAST" then                    -- ADR-0160
		local found, seen = infai_act_find(area, req.name)
		local n = infai_act_cast(area, req.name, req.text)
		infai_act_emit(req.action_id, "DONE", n, nil, #found, seen)
		return
	end
	if req.op == "WHERE" and (req.name == "INFAI_PARTY_NEAR" or req.name == "INFAI_PARTY_FAR") then
		-- ADR-0152 (teste): o membro visivel do grupo mais perto (ou mais longe) do ponto
		if type(req.to_x) ~= "number" or req.to_x < 0 then
			infai_act_emit(req.action_id, "REFUSED", nil, "BAD_REQUEST")
			return
		end
		local n, pt = infai_act_party_point(area, req.to_x, req.to_y, req.name == "INFAI_PARTY_FAR")
		if pt ~= nil then
			infai_act_emit(req.action_id, "DONE", n, nil, n, nil, nil, pt[1], pt[2])
		else
			infai_act_emit(req.action_id, "DONE", 0, nil, 0)
		end
		return
	end
	if req.op == "WHERE" and req.name ~= "INFAI_LEADER" then
		-- ADR-0152: onde esta a nossa criatura viva com o nome, so leitura (a primeira achada)
		local found, seen = infai_act_find(area, req.name)
		local s1 = found[1]
		local ok, x, y = false, nil, nil
		if s1 ~= nil then ok, x, y = pcall(function() return s1.m_pos.x, s1.m_pos.y end) end
		if ok and type(x) == "number" then
			infai_act_emit(req.action_id, "DONE", #found, nil, #found, seen, nil, x, y)
		else
			infai_act_emit(req.action_id, "DONE", #found, nil, #found, seen)
		end
		return
	end
	if req.op == "WHERE" then
		-- ADR-0146 (laboratorio): onde o lider esta, so leitura, para marcar o ponto de uma passagem
		local ok, x, y = pcall(function()
			local leader = EEex_Sprite_GetInPortrait(0)
			return leader.m_pos.x, leader.m_pos.y
		end)
		if ok and type(x) == "number" then
			infai_act_emit(req.action_id, "DONE", 1, nil, 1, nil, nil, x, y)
		else
			infai_act_emit(req.action_id, "REFUSED", nil, "NO_PARTY")
		end
		return
	end
	if req.op == "REWARD" then
		-- ADR-0148: paga na hora, pelo lider, com as acoes do proprio jogo; confere o ouro depois.
		local okl, leader = pcall(EEex_Sprite_GetInPortrait, 0)
		if not okl or leader == nil then
			infai_act_emit(req.action_id, "REFUSED", nil, "NO_PARTY")
			return
		end
		local gold_before, gold_how = infai_act_gold()
		local xp_before, xp_how = infai_act_xp()
		-- laboratorio: qual caminho leu o ouro e o XP (nenhum dado do jogador, so numeros)
		print(string.format("INFAI-DIAG reward gold=%s via=%s xp=%s via=%s", tostring(gold_before),
			tostring(gold_how), tostring(xp_before), tostring(xp_how)))
		if req.gold > 0 then
			pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly,
				string.format('GiveGoldForce(%d)', req.gold), leader)
		end
		if req.xp > 0 then
			pcall(EEex_Action_ExecuteResponseStringOnAIBaseInstantly,
				string.format('AddexperienceParty(%d)', req.xp), leader)
		end
		infai_act_emit(req.action_id, "ACCEPTED", nil, nil)
		st.check = { id = req.action_id, op = "REWARD", gold = req.gold, xp = req.xp,
			gold_before = gold_before, xp_before = xp_before, at = now + INFAI_ACT_REWARD_MS }
		return
	end
	if req.op == "CALL" then
		-- ADR-0144: a frase sobre a cabeca, pela mensagem que o jogo usa nas falas de ambiente;
		-- nada muda no jogo nem no save.
		local targets = infai_act_find(area, req.name)
		if #targets == 0 then
			infai_act_emit(req.action_id, "REFUSED", 0, "NOT_FOUND")
			return
		end
		for _, sprite in ipairs(targets) do infai_act_say(sprite, req.strref) end
		infai_act_emit(req.action_id, "DONE", #targets, nil, #targets)
		return
	end
	if req.op == "ESCAPE" then
		-- ADR-0144: EscapeArea() anda ate a saida mais proxima e some la; nao e instantanea (a
		-- criatura anda), entao vai na fila dela, nossa e fora de combate. A conta espera ate 30 s.
		local targets, seen_before = infai_act_find(area, req.name)
		if #targets == 0 then
			infai_act_emit(req.action_id, "REFUSED", 0, "NOT_FOUND")
			return
		end
		local door = type(req.to_x) == "number" and req.to_x >= 0
		if door then                                -- teste 2026-12-01: de volta a porta por onde entrou
			infai_act_walk(area, req.name, req.to_x, req.to_y)
		else
			for _, sprite in ipairs(targets) do
				pcall(EEex_Action_QueueResponseStringOnAIBase, "EscapeArea()", sprite)
			end
		end
		infai_act_emit(req.action_id, "ACCEPTED", nil, nil)
		INFAI_ACT_State.check = { id = req.action_id, name = req.name, before = #targets,
			seen_before = seen_before, at = now + INFAI_ACT_ESCAPE_STEP_MS,
			deadline = now + INFAI_ACT_ESCAPE_MS, op = "ESCAPE",
			door_x = door and req.to_x or nil, door_y = door and req.to_y or nil }
		return
	end
	if req.op == "SET_HOSTILE" then
		local targets = infai_act_find(area, req.name)
		if #targets == 0 then
			infai_act_emit(req.action_id, "REFUSED", 0, "NOT_FOUND")
			return
		end
		for _, sprite in ipairs(targets) do infai_act_enemy(sprite) end
		infai_act_emit(req.action_id, "ACCEPTED", nil, nil)
		INFAI_ACT_State.check = { id = req.action_id, name = req.name, before = #targets,
			at = now + INFAI_ACT_CHECK_MS, op = "SET_HOSTILE" }
		return
	end
	local found_before, seen_before = infai_act_find(area, req.name)
	local before = #found_before
	if req.op == "SPAWN_CREATURE" then
		-- ADR-0143: todas as copias no mesmo instante, antes que uma luta comece.
		local refused = infai_act_create(area, req.cre, req.x, req.y, req.facing, req.count, req.spots)
		if refused ~= nil then
			infai_act_emit(req.action_id, "REFUSED", nil, refused)
			return
		end
		infai_act_walk(area, req.name, req.to_x, req.to_y)
	else
		local targets = infai_act_find(area, req.name)
		if #targets == 0 then
			infai_act_emit(req.action_id, "REFUSED", 0, "NOT_FOUND")
			return
		end
		for _, sprite in ipairs(targets) do infai_act_destroy(sprite) end
	end
	infai_act_emit(req.action_id, "ACCEPTED", nil, nil)
	st.check = { id = req.action_id, name = req.name, before = before, seen_before = seen_before,
		at = now + INFAI_ACT_CHECK_MS }
	if req.op == "SPAWN_CREATURE" then          -- teste 2026-11-30: a ordem dada no instante da
		st.check.to_x, st.check.to_y = req.to_x, req.to_y   -- criacao se perdia; repete na conta
		-- CR-2026-051: hostis e com as magias na mesma conta, quando ja existem (antes da resposta)
		st.check.hostile = req.value == 1
		if req.text ~= nil and req.text ~= "" then st.check.casts = req.text end
	end
end

-- Chamado a cada frame pelo menu oculto INFAI_ACT_Menu (INFAIAM.menu). Retorna false.
function INFAI_ACT_Tick()
	local st = INFAI_ACT_State
	local now = Infinity_GetClockTicks()
	if INFAI_MUNDI_TravelTick ~= nil then pcall(INFAI_MUNDI_TravelTick, now) end   -- ADR-0157
	if INFAI_WMS_Tick ~= nil then pcall(INFAI_WMS_Tick, now) end                   -- ADR-0158
	if INFAI_WMS_HoverTick ~= nil then pcall(INFAI_WMS_HoverTick) end              -- S3e
	-- ADR-0145: a area carregada mudou? Cumpre o plano de chegada dela, uma vez, quando o lider
	-- ja esta nela (lab: na troca de area, o grupo ainda nao foi posto, e criar falha calado).
	local here = infai_act_area()
	local here_name = here ~= nil and infai_act_area_name(here) or nil
	if here ~= nil and now >= (st.spell_next or 0) then
		st.spell_next = now + 200
		infai_act_watch_spells(here)
	end
	if here_name ~= st.arr_area then
		st.arr_area = here_name
		st.arr_wait = here_name ~= nil and { name = here_name, since = now } or nil
	end
	if st.arr_wait ~= nil and here_name == st.arr_wait.name
			and now >= st.arr_wait.since + INFAI_ARR_SETTLE_MS and infai_act_member_in(here) then
		st.arr_wait = nil
		infai_arr_enter(here, here_name, now)
		infai_door_load(here_name)
		st.fight_ran, st.lookout_go = {}, {}     -- a load or a new area: they may run again
		infai_fight_load()
	end
	if st.arr_wait == nil and here ~= nil then
		if now >= (st.door_next or 0) then          -- a passage opened while the party is here
			st.door_next = now + INFAI_DOOR_RELOAD_MS
			local keep = {}
			for _, d in ipairs(st.doors or {}) do keep[d.e.id] = d end
			infai_door_load(here_name)
			for _, d in ipairs(st.doors) do         -- keep each passage's state across reloads
				if keep[d.e.id] ~= nil then d.armed, d.since = keep[d.e.id].armed, keep[d.e.id].since end
			end
			infai_fight_load()
		end
		infai_door_tick(here, now)
		if now >= (st.fight_next or 0) then
			st.fight_next = now + 200
			infai_fight_watch(here)
		end
		for name, go in pairs(st.lookout_go or {}) do  -- the shout is over: it runs
			if now >= go.at then
				st.lookout_go[name] = nil
				infai_act_walk(go.area, name, go.x, go.y)
				print(string.format("INFAI-DIAG vigia correndo: %s", name))
			end
		end
	end
	local waiting = {}
	for _, a in ipairs(st.arrivals) do
		if now >= a.at and here ~= nil then
			local found, seen = infai_act_find(here, a.name)
			infai_act_emit(a.id, "DONE", #found, nil, a.before, seen, a.seen_before)
		else
			table.insert(waiting, a)
		end
	end
	st.arrivals = waiting
	if st.check ~= nil and now >= st.check.at and st.check.op == "REWARD" then
		local c = st.check
		local gold_after = infai_act_gold()
		local xp_after = infai_act_xp()
		print(string.format("INFAI-DIAG reward-after gold=%s xp=%s", tostring(gold_after), tostring(xp_after)))
		local paid
		if c.gold > 0 then
			paid = c.gold_before ~= nil and gold_after ~= nil and gold_after - c.gold_before == c.gold
		else
			paid = c.xp_before ~= nil and xp_after ~= nil and xp_after > c.xp_before
		end
		if paid then
			infai_act_emit(c.id, "DONE", 1, nil)
		else
			infai_act_emit(c.id, "DONE", nil, "UNVERIFIED")
		end
		st.check = nil
	end
	if st.check ~= nil and now >= st.check.at then
		local area = infai_act_area()
		local count, seen, before = nil, nil, st.check.before
		if area ~= nil then
			local found
			found, seen = infai_act_find(area, st.check.name)
			count = #found
			if st.check.op == "ESCAPE" and st.check.door_x ~= nil then  -- na porta (ou no fim do prazo): some
				local left = 0
				for _, sprite in ipairs(found) do
					local ok, x, y = pcall(function() return sprite.m_pos.x, sprite.m_pos.y end)
					local dx, dy = (ok and x or 0) - st.check.door_x, (ok and y or 0) - st.check.door_y
					if not ok or dx * dx + dy * dy <= INFAI_DOOR_RADIUS * INFAI_DOOR_RADIUS
							or now >= st.check.deadline then
						infai_act_destroy(sprite)
					else
						left = left + 1
					end
				end
				if left > 0 then
					st.check.at = now + INFAI_ACT_ESCAPE_STEP_MS
					return false
				end
				found, seen = infai_act_find(area, st.check.name)
				count = #found
			end
			if st.check.op == "ESCAPE" and count > 0 and now < st.check.deadline then
				st.check.at = now + INFAI_ACT_ESCAPE_STEP_MS   -- ainda andando ate a saida
				return false
			end
			if st.check.op == "SET_HOSTILE" then        -- vivas (before) e hostis (observed)
				before = #found
				count = 0
				local calm = {}
				for _, sprite in ipairs(found) do
					if infai_act_hostile(sprite) then count = count + 1 else table.insert(calm, sprite) end
				end
				-- teste 2026-11-30: 4 de 5 viraram (um preso pelo Emaranhar?); a ordem e repetida
				-- em quem ficou, ate 3 vezes, 1 s cada, antes de responder
				if #calm > 0 and (st.check.tries or 0) < 3 then
					for _, sprite in ipairs(calm) do infai_act_enemy(sprite) end
					st.check.tries = (st.check.tries or 0) + 1
					st.check.at = now + 1000
					return false
				end
			end
		end
		if area ~= nil and st.check.hostile then       -- CR-2026-051: Enemy() antes das magias
			for _, sprite in ipairs(infai_act_find(area, st.check.name)) do infai_act_enemy(sprite) end
		end
		if area ~= nil and st.check.casts ~= nil then
			infai_act_cast(area, st.check.name, st.check.casts)
		end
		if area ~= nil and st.check.to_x ~= nil then
			infai_act_walk(area, st.check.name, st.check.to_x, st.check.to_y)
		end
		infai_act_emit(st.check.id, "DONE", count, nil, before, seen, st.check.seen_before)
		st.check = nil
	end
	if now < st.next_poll or st.check ~= nil then return false end
	st.next_poll = now + INFAI_ACT_POLL_MS
	INFAI_ACT_Request = nil
	infai_act_drop_cached()
	pcall(Infinity_DoFile, "INFAIACT")
	local req = INFAI_ACT_Request
	if type(req) ~= "table" or req.action_id == "" or req.action_id == nil then return false end
	if st.done[req.action_id] then return false end
	st.done[req.action_id] = true
	if not infai_act_valid(req) then
		infai_act_emit(type(req.action_id) == "string" and req.action_id or "", "REFUSED", nil, "BAD_REQUEST")
		return false
	end
	infai_act_run(req, now)
	return false
end

-- SPEC-015 P4.3r (ADR-0156, D7): o mapa-mundi de mesa, a terceira camada de mapa. Um botao
-- "Mapa-mundi" fica sobre o mapa da regiao do jogo (menu WORLD_MAP) e abre a tela INFAI_MUNDI
-- (INFAIMUN.menu, fundo INFAIMUN.MOS), cujos nomes, estados e textos vem de override\INFAIMUN.lua
-- (gerado da vista do mapa-mundi: so dados). Regiao colorida: o clique volta ao mapa da regiao.
-- Regiao cinza: o clique e recusado com uma linha na tela. O mapa da regiao nao e alterado.
INFAI_MUNDI_Message = ""

local function infai_mundi_load()
	INFAI_MUNDI_Data = nil
	infai_act_drop_cached("INFAIMUN")
	pcall(Infinity_DoFile, "INFAIMUN")
	if type(INFAI_MUNDI_Data) ~= "table" or type(INFAI_MUNDI_Data.regions) ~= "table" then
		INFAI_MUNDI_Data = nil
	end
	return INFAI_MUNDI_Data
end

local function infai_mundi_text(key)
	local d = INFAI_MUNDI_Data or infai_mundi_load()
	if d == nil or type(d[key]) ~= "string" then return "" end
	return d[key]
end

function INFAI_MUNDI_Title() return infai_mundi_text("title") end
function INFAI_MUNDI_ButtonText() return infai_mundi_text("button") end

local function infai_mundi_entry(id)
	local d = INFAI_MUNDI_Data
	if d == nil or type(id) ~= "string" then return nil end
	return (d.regions or {})[id] or (d.places or {})[id]
end

function INFAI_MUNDI_Name(id)
	local e = infai_mundi_entry(id)
	if e == nil or type(e.name) ~= "string" then return "" end
	return e.name
end

function INFAI_MUNDI_Tip(id)
	local d = INFAI_MUNDI_Data
	local r = d and d.regions and d.regions[id]
	if r == nil then return "" end
	return infai_mundi_text(r.coloured == true and "tip_open" or "tip_planned")
end

function INFAI_MUNDI_Open()
	if infai_mundi_load() == nil then return end
	INFAI_MUNDI_Message = ""
	Infinity_PushMenu("INFAI_MUNDI")
end

function INFAI_MUNDI_Close()
	Infinity_PopMenu("INFAI_MUNDI")
end

-- SPEC-015 P6.3 (ADR-0157): a viagem entre regioes, feita pela viagem do proprio jogo. Viaja-se sempre
-- pela borda da area (o mapa da regiao aberto pelo botao e so consulta). Clicar noutra regiao colorida
-- no mapa-mundi pede confirmacao com as horas da rota; o segundo clique parte:
--   1. no mapa da regiao de origem, ja aberto pela borda, o modulo escolhe a passagem (a area que esta
--      nos dois mapas, a Torre do Vigia) como um clique (OnMapMouseDown) e chama TravelToSelected:
--      o jogo viaja, conta o tempo e pode gerar encontros;
--   2. na passagem: SetWorldmap do mapa de destino e um aviso para abrir o mapa pela borda;
--   3. aberto o mapa de destino pela borda: AddWorldmapAreaFlag 1, 2 e 4 so na area de chegada, que
--      fica selecionada; o jogador clica em Viajar.
-- O jogo atualiza sozinho onde o grupo esta no mapa da regiao: nenhuma escrita no motor (lab
-- 2026-12-03: a chegada por LeaveAreaLUA deixava essa posicao, que o EEex nao mostra, na partida).
INFAI_MUNDI_SETTLE_MS = 3000          -- a chegada a passagem assenta antes de trocar o mapa
INFAI_MUNDI_SELECT_TRIES = 20         -- quantas vezes se tenta deixar a chegada selecionada
INFAI_MUNDI_Pending = nil
INFAI_MUNDI_Travel = nil

local function infai_mundi_say(text)
	if type(text) == "string" and text ~= "" then pcall(Infinity_DisplayString, text) end
end

-- Um bit de uma area do mapa ativo, pela acao do proprio jogo (ADR-0157; ADR-0158, item 9). O
-- efeito so aparece no pedido seguinte.
local function infai_wm_add_flag(area, bit)
	EEex_Action_ExecuteResponseStringOnAIBaseInstantly(
		string.format('AddWorldmapAreaFlag("%s",%d)', area, bit), EEex_Sprite_GetInPortrait(0))
end

local function infai_mundi_active_worldmap()
	local ok, v = pcall(function()
		return EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_cWorldMap.m_cResRef:get()
	end)
	return ok and type(v) == "string" and string.upper(v) or nil
end

-- A regiao do grupo: pela area onde o lider esta (um mapa da regiao pode servir varias regioes, como
-- o do EET, P5.1 D1); senao, a unica regiao colorida que usa o mapa da regiao ativo.
local function infai_mundi_current_region(d)
	local ok, area = pcall(function() return EEex_Sprite_GetInPortrait(0).m_pArea.m_resref:get() end)
	if ok and type(area) == "string" then
		area = string.upper(area)
		for id, r in pairs(d.regions or {}) do
			if type(r.areas) == "table" and r.areas[area] then return id end
		end
	end
	local wm, found = infai_mundi_active_worldmap(), nil
	if wm == nil then return nil end
	for id, r in pairs(d.regions or {}) do
		if r.worldmap == wm and r.coloured == true then
			if found ~= nil then return nil end
			found = id
		end
	end
	return found
end

local function infai_mundi_member_area(i)
	local ok, v = pcall(function() return EEex_Sprite_GetInPortrait(i).m_pArea.m_resref:get() end)
	return ok and type(v) == "string" and string.upper(v) or nil
end

-- O mapa da regiao esta aberto pela borda (o jogo deixa viajar)?
local function infai_mundi_travel_open()
	local ok, v = pcall(function()
		return Infinity_IsMenuOnStack("WORLD_MAP") and worldMapScreen:IsTravelButtonVisible()
	end)
	return ok and v == true
end

-- Indice e posicao na tela de uma area do mapa da regiao ativo (so leitura). O EET grava os nomes
-- do seu WORLDMAP em minusculas: a comparacao ignora maiusculas (P5.1d).
local function infai_mundi_find(area)
	local ok, i, x, y = pcall(function()
		local wm = EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_cWorldMap
		local view = EngineGlobals.g_pBaldurChitin.m_pEngineWorldMap.m_ptMapView
		local base = EEex_ReadPtr(EEex_UDToPtr(wm.m_ppAreas))
		for n = 0, wm.m_pData.m_nAreas - 1 do
			local a = EEex_PtrToUD(base + n * CWorldMapArea.sizeof, "CWorldMapArea")
			if string.upper(a.m_resCurrentArea:get()) == string.upper(area) then
				return n, a.m_mapLocationX - view.x, a.m_mapLocationY - view.y
			end
		end
		return nil
	end)
	if ok and i ~= nil then return i, x, y end
	return nil
end

-- Escolhe a area no mapa aberto, como o clique do jogador. Devolve true se ficou selecionada.
local function infai_mundi_select(area)
	local i, x, y = infai_mundi_find(area)
	if i == nil then return false end
	local ok, selected = pcall(function()
		worldMapScreen:OnMapMouseDown(x, y)
		return EngineGlobals.g_pBaldurChitin.m_pEngineWorldMap.m_nSelectedArea
	end)
	return ok and selected == i
end

-- Regiao colorida: a atual volta ao mapa da regiao; outra pede a viagem. Cinza: recusa, com uma linha.
function INFAI_MUNDI_Click(id)
	local d = INFAI_MUNDI_Data
	local r = d and d.regions and d.regions[id]
	if r == nil then return end
	if r.coloured ~= true then
		INFAI_MUNDI_Pending = nil
		INFAI_MUNDI_Message = INFAI_MUNDI_Name(id) .. infai_mundi_text("not_developed")
		return
	end
	local here = infai_mundi_current_region(d)
	-- a mesma regiao, ou outra no mesmo mapa da regiao (EET): volta ao mapa, e o jogo viaja
	if here == nil or here == id or (r.worldmap ~= nil and r.worldmap == infai_mundi_active_worldmap()) then
		INFAI_MUNDI_Pending = nil
		Infinity_PopMenu("INFAI_MUNDI")
		return
	end
	local route = d.routes and d.routes[here] and d.routes[here][id]
	if route == nil then
		INFAI_MUNDI_Message = INFAI_MUNDI_Name(id) .. infai_mundi_text("travel_no_route")
		return
	end
	if not infai_mundi_travel_open() then
		INFAI_MUNDI_Message = infai_mundi_text("travel_view_only")
		return
	end
	local at = infai_mundi_member_area(0) or ""
	local hours = route.departures and route.departures[at]
	if at == route.via then hours = route.hours_from_via end
	if type(hours) ~= "number" or INFAI_MUNDI_Travel ~= nil then
		INFAI_MUNDI_Message = infai_mundi_text("travel_not_from_here")
		return
	end
	if INFAI_MUNDI_Pending ~= id then
		INFAI_MUNDI_Pending = id
		INFAI_MUNDI_Message = infai_mundi_text("travel_to") .. INFAI_MUNDI_Name(id) .. ": " .. hours
			.. infai_mundi_text("travel_hours")
		return
	end
	INFAI_MUNDI_Pending = nil
	INFAI_MUNDI_Travel = { route = route, to = id, name = INFAI_MUNDI_Name(id), phase = "via",
		since = Infinity_GetClockTicks() }
	Infinity_PopMenu("INFAI_MUNDI")
	if at == route.via then
		print("INFAI-MUNDI viagem " .. here .. " -> " .. id .. " | ja na passagem " .. route.via)
		return
	end
	if not infai_mundi_select(route.via) then
		INFAI_MUNDI_Travel = nil
		infai_mundi_say(infai_mundi_text("travel_via_unreachable"))
		print("INFAI-MUNDI viagem " .. here .. " -> " .. id .. " | recusada: a passagem nao esta ao alcance")
		return
	end
	pcall(function() worldMapScreen:TravelToSelected() end)
	print("INFAI-MUNDI viagem " .. here .. " -> " .. id .. " | " .. hours .. " h | partida para " .. route.via)
end

function INFAI_MUNDI_TravelTick(now)
	local t = INFAI_MUNDI_Travel
	if t == nil then return end
	local route = t.route
	if t.phase == "via" then
		-- o jogo viaja; pode haver encontro no caminho: espera o grupo estar na passagem
		if infai_mundi_member_area(0) ~= route.via then t.at_via = nil; return end
		t.at_via = t.at_via or now
		if now < t.at_via + INFAI_MUNDI_SETTLE_MS then return end
		EEex_Action_ExecuteResponseStringOnAIBaseInstantly(string.format('SetWorldmap("%s")',
			route.worldmap), EEex_Sprite_GetInPortrait(0))
		t.phase, t.tries = "open", 0
		infai_mundi_say(infai_mundi_text("travel_open_edge") .. t.name .. ".")
		print("INFAI-MUNDI viagem -> " .. t.to .. " | na passagem " .. route.via .. " | mapa " .. route.worldmap)
		return
	end
	if t.phase == "open" then
		-- o jogador abre o mapa de destino pela borda: acende so a chegada e a deixa selecionada
		if not infai_mundi_travel_open() or infai_mundi_active_worldmap() ~= route.worldmap then return end
		if t.tries == 0 then
			for _, bit in ipairs({ 1, 2, 4 }) do infai_wm_add_flag(route.area, bit) end
		end
		t.tries = t.tries + 1
		if infai_mundi_select(route.area) then
			INFAI_MUNDI_Travel = nil
			infai_mundi_say(t.name .. infai_mundi_text("travel_marked"))
			print("INFAI-MUNDI viagem -> " .. t.to .. " | chegada " .. route.area .. " marcada")
		elseif t.tries >= INFAI_MUNDI_SELECT_TRIES then
			INFAI_MUNDI_Travel = nil
			print("INFAI-MUNDI viagem -> " .. t.to .. " | chegada " .. route.area .. " nao ficou marcada")
		end
	end
end

-- ADR-0158, fatia 2 (itens 9 e 10, D2) e ADR-0159: o estado do mapa de Faerun em memoria. De
-- override\INFAIWMS.lua (gerado da classificacao curada e do mapa da build: so dados), a cada
-- INFAI_WMS_CHECK_MS o modulo confere o mapa ativo e, se for o do arquivo:
--   - a impressao digital (numero de areas, resref e x, y de cada uma) nao bate: o save tem o mapa
--     antigo; avisa uma vez e nao escreve nada (a migracao e a ferramenta do laboratorio);
--   - bate: cada localidade ganha os bits 1, 2 e 4 (AddWorldmapAreaFlag); cada travessia por mar,
--     so o bit 1. Os bits dos lugares de quest nunca sao escritos. Escrever de novo nao muda nada,
--     e cada escrita e conferida no pedido seguinte.
-- As legendas so aparecem sob o cursor (mantenedor, 2026-12-08; S3e). A legenda de uma area e,
-- numa localidade, o nome, se o grupo a conhece ou ja visitou (bit 8), senao "Nome (Desconhecida)";
-- nas outras areas do arquivo, a legenda do mapa da build. O motor calcula a posicao de cada
-- legenda quando o mapa abre: uma legenda acesa depois cai no meio do icone (S3e). Por isso:
--   - com o mapa fechado, todas ficam acesas (e o save guarda as legendas inteiras);
--   - ao abrir o mapa, todas ficam sem legenda (INFAI_WMS_NO_LABEL, que esconde o nome e as horas),
--     menos a da area sob o cursor (CScreenWorldMap.m_nHighlightArea), que acompanha o cursor;
--   - ao fechar, todas voltam a ficar acesas.
-- Isso roda a cada quadro, em INFAI_WMS_HoverTick.
-- Os unicos campos escritos sao os cinco provados na S3c; aqui so m_strLabel.
INFAI_WMS_CHECK_MS = 5000
INFAI_WMS_VERIFY_MS = 1000
INFAI_WMS_NO_LABEL = -1                  -- lido de volta como 4294967295 (S3e)
INFAI_WMS_State = INFAI_WMS_State or { next = 0, verify = nil, warned = nil, matched = nil,
	open = false, hover = nil }

local function infai_wms_blank(label)
	return label == INFAI_WMS_NO_LABEL or label == 4294967295
end

local function infai_wms_load()
	INFAI_WMS_Data = nil
	infai_act_drop_cached("INFAIWMS")
	pcall(Infinity_DoFile, "INFAIWMS")
	local d = INFAI_WMS_Data
	if type(d) ~= "table" or type(d.map) ~= "table" or type(d.areas) ~= "table"
			or type(d.count) ~= "number" or type(d.worldmap) ~= "string" then
		INFAI_WMS_Data = nil
	end
	return INFAI_WMS_Data
end

local function infai_wms_has(flags, bits)
	for _, b in ipairs({ 1, 2, 4, 8 }) do
		if math.floor(bits / b) % 2 == 1 and math.floor(flags / b) % 2 ~= 1 then return false end
	end
	return true
end

-- As areas do mapa ativo, em ordem: { resref, x, y, ud }.
local function infai_wms_areas()
	local ok, out = pcall(function()
		local wm = EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_cWorldMap
		local base = EEex_ReadPtr(EEex_UDToPtr(wm.m_ppAreas))
		local list = {}
		for n = 0, wm.m_pData.m_nAreas - 1 do
			local a = EEex_PtrToUD(base + n * CWorldMapArea.sizeof, "CWorldMapArea")
			table.insert(list, { string.upper(a.m_resCurrentArea:get()), a.m_mapLocationX,
				a.m_mapLocationY, a })
		end
		return list
	end)
	return ok and out or nil
end

local function infai_wms_matches(d, list)
	if #list ~= d.count then return false end
	for i, a in ipairs(list) do
		local k = 3 * (i - 1)
		if a[1] ~= d.map[k + 1] or a[2] ~= d.map[k + 2] or a[3] ~= d.map[k + 3] then return false end
	end
	return true
end

-- A legenda de uma area quando o cursor esta sobre ela, ou nil se o arquivo nao da nenhuma.
local function infai_wms_want(d, resref, ud)
	local item = d.areas[resref]
	if type(item) ~= "table" then return nil end
	if type(item.known) == "number" and type(item.unknown) == "number" then
		local ok, flags = pcall(function() return ud.m_dwFlags end)
		flags = (ok and type(flags) == "number") and flags or 0
		local known = infai_wms_has(flags, 8) or (type(d.known) == "table" and d.known[resref] == true)
		return known and item.known or item.unknown
	end
	if type(item.label) == "number" then return item.label end
	return nil
end

-- O que falta escrever: { flags = { {resref, bit}, ... }, labels = { {ud, strref, resref}, ... } }.
-- Com o mapa aberto (open), so a area sob o cursor (indice hover, base 0) tem legenda.
-- Os bits de cada area do mapa ativo, por resref.
local function infai_wms_flags_by_area(list)
	local out = {}
	for _, a in ipairs(list) do
		local ok, flags = pcall(function() return a[4].m_dwFlags end)
		out[a[1]] = (ok and type(flags) == "number") and flags or 0
	end
	return out
end

-- A primeira versao de um lugar que o mod troca por outra (gives_way, 2026-12-09) deixa de
-- receber bits assim que o jogo mostra qualquer das outras (bit 1, que so o mod liga).
local function infai_wms_gave_way(item, by_area)
	if type(item.gives_way) ~= "table" then return false end
	for _, r in ipairs(item.gives_way) do
		if infai_wms_has(by_area[r] or 0, 1) then return true end
	end
	return false
end

local function infai_wms_needed(d, list, open, hover)
	local need = { flags = {}, labels = {} }
	local by_area = infai_wms_flags_by_area(list)
	for i, a in ipairs(list) do
		local item = d.areas[a[1]]
		if type(item) == "table" then
			if type(item.add) == "number" and not infai_wms_gave_way(item, by_area) then
				local ok, flags = pcall(function() return a[4].m_dwFlags end)
				flags = (ok and type(flags) == "number") and flags or 0
				for _, b in ipairs({ 1, 2, 4 }) do
					if math.floor(item.add / b) % 2 == 1 and not infai_wms_has(flags, b) then
						table.insert(need.flags, { a[1], b })
					end
				end
			end
			local want = infai_wms_want(d, a[1], a[4])
			if want ~= nil then
				if open and hover ~= i - 1 then want = INFAI_WMS_NO_LABEL end
				local okl, label = pcall(function() return a[4].m_strLabel end)
				local same = want == INFAI_WMS_NO_LABEL and infai_wms_blank(label) or label == want
				if okl and not same then table.insert(need.labels, { a[4], want, a[1] }) end
			end
		end
	end
	return need
end

function INFAI_WMS_Tick(now)
	local st = INFAI_WMS_State
	if now < st.next then return end
	st.next = now + INFAI_WMS_CHECK_MS
	local d = INFAI_WMS_Data or infai_wms_load()
	if d == nil or EEex_Sprite_GetInPortrait(0) == nil then return end
	local active = infai_mundi_active_worldmap()
	if active ~= string.upper(d.worldmap) then st.verify = nil; st.matched = nil; return end
	local list = infai_wms_areas()
	if list == nil then st.matched = nil; return end
	if not infai_wms_matches(d, list) then
		st.verify = nil
		st.matched = nil
		local key = #list .. ":" .. tostring(list[1] and list[1][1])
		if st.warned ~= key then
			st.warned = key
			print("INFAI-WMS mapa-antigo | " .. #list .. " areas | esperado " .. d.count .. " | nada escrito")
			infai_mundi_say(d.old_map)
		end
		return
	end
	st.matched = true
	local need = infai_wms_needed(d, list, st.open, st.hover)
	if st.verify ~= nil then
		-- ADR-0158, item 9: as acoes do jogo so aparecem agora, no pedido seguinte
		local v = st.verify
		st.verify = nil
		if #need.flags == 0 and #need.labels == 0 then
			print("INFAI-WMS ok | bits " .. v.flags .. " | legendas " .. v.labels)
		else
			local bad = {}
			for i = 1, math.min(#need.flags, 10) do
				table.insert(bad, need.flags[i][1] .. ":" .. need.flags[i][2])
			end
			for i = 1, math.min(#need.labels, 10) do table.insert(bad, need.labels[i][3] .. ":legenda") end
			print("INFAI-WMS falhou | " .. table.concat(bad, " "))
		end
		return
	end
	if #need.flags == 0 and #need.labels == 0 then return end
	for _, f in ipairs(need.flags) do pcall(infai_wm_add_flag, f[1], f[2]) end
	for _, l in ipairs(need.labels) do
		pcall(function() local ud = l[1]; ud.m_strLabel = l[2] end)     -- ADR-0158, item 9
	end
	st.verify = { flags = #need.flags, labels = #need.labels }
	st.next = now + INFAI_WMS_VERIFY_MS
end

-- A area de indice i (base 0) do mapa ativo, so se ela for a mesma do arquivo: o ponteiro e
-- relido a cada vez, e uma carga nova nunca recebe a escrita de um mapa velho.
local function infai_wms_area_at(d, i)
	if i == nil or i < 0 or i >= d.count then return nil end
	local ok, ud = pcall(function()
		local wm = EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_cWorldMap
		if wm.m_pData.m_nAreas ~= d.count then return nil end
		local base = EEex_ReadPtr(EEex_UDToPtr(wm.m_ppAreas))
		local a = EEex_PtrToUD(base + i * CWorldMapArea.sizeof, "CWorldMapArea")
		if string.upper(a.m_resCurrentArea:get()) ~= d.map[3 * i + 1] then return nil end
		return a
	end)
	return ok and ud or nil
end

local function infai_wms_set_label(d, i, on)
	local ud = infai_wms_area_at(d, i)
	if ud == nil then return end
	local want = infai_wms_want(d, d.map[3 * i + 1], ud)
	if want == nil then return end
	if not on then want = INFAI_WMS_NO_LABEL end
	pcall(function() ud.m_strLabel = want end)                            -- ADR-0158, item 9
end

-- A cada quadro: ao abrir o mapa da regiao, apaga as legendas menos a do cursor; com ele aberto,
-- a legenda acompanha o cursor; ao fechar, acende todas (S3e).
function INFAI_WMS_HoverTick()
	local st, d = INFAI_WMS_State, INFAI_WMS_Data
	if d == nil or st.matched ~= true then st.open, st.hover = false, nil; return end
	local open = Infinity_IsMenuOnStack("WORLD_MAP") and true or false   -- o motor nao da um booleano
	local h = nil
	if open then
		local ok, v = pcall(function()
			return EngineGlobals.g_pBaldurChitin.m_pEngineWorldMap.m_nHighlightArea
		end)
		if ok and type(v) == "number" and v >= 0 and v < d.count then h = v end
	end
	if open ~= st.open then
		for i = 0, d.count - 1 do infai_wms_set_label(d, i, not open or i == h) end
	elseif open and h ~= st.hover then
		if st.hover ~= nil then infai_wms_set_label(d, st.hover, false) end
		if h ~= nil then infai_wms_set_label(d, h, true) end
	end
	st.open, st.hover = open, h
end

-- ADR-0156: o mapa-mundi do jogo e o mapa da regiao, e os textos dizem isso. O jogo le o titulo
-- do WORLD_MAP e o texto do botao do mapa da area uma vez, quando carrega a interface (teste
-- 2026-12-02: trocar a string depois nao muda nada); os nossos ficam por cima, no INFAIMUN.menu
-- (o titulo sobre uma faixa preta; o botao igual ao do jogo, com a mesma acao).
function INFAI_MUNDI_RegionTitle() return infai_mundi_text("region_map_title") end
function INFAI_MUNDI_RegionButton() return infai_mundi_text("region_map_button") end

-- A mesma acao do botao do jogo no mapa da area (UI.MENU, AREA_MAP_TITLE): abrir o mapa da regiao.
function INFAI_MUNDI_OpenRegionMap()
	worldMapScreen:StartWorldMap(0)
	e:SelectEngine(worldMapScreen)
end

-- Um menu nosso vive sobre um menu do jogo enquanto ele esta aberto: entra no onOpen e sai no
-- onClose, chamando as funcoes originais (o WORLD_MAP do jogo nao tem onOpen).
local function infai_mundi_ride(game_menu, ours, also_close)
	local ok, menu = pcall(EEex_Menu_Find, game_menu)
	if not ok or menu == nil then return end
	local old_open = EEex_Menu_GetItemFunction(menu.reference_onOpen)
	EEex_Menu_SetItemFunction(menu.reference_onOpen, function()
		local result = nil
		if old_open ~= nil then result = old_open() end
		pcall(Infinity_PushMenu, ours)
		return result
	end)
	local old_close = EEex_Menu_GetItemFunction(menu.reference_onClose)
	EEex_Menu_SetItemFunction(menu.reference_onClose, function()
		if also_close ~= nil then pcall(Infinity_PopMenu, also_close) end
		pcall(Infinity_PopMenu, ours)
		if old_close ~= nil then return old_close() end
	end)
end

function INFAI_MUNDI_Hook()
	infai_mundi_ride("WORLD_MAP", "INFAI_MUNDI_BOTAO", "INFAI_MUNDI")     -- o mapa da regiao
	infai_mundi_ride("AREA_MAP_TITLE", "INFAI_MUNDI_AREA", nil)           -- o mapa da area
end

-- ADR-0153: as nossas quests na aba Missoes do diario. O jogo agrupa as entradas pela tabela que
-- buildQuestsTable monta ao carregar um jogo; as nossas entram depois das do jogo, de
-- override\INFAIJRL.lua (gerado pela ferramenta de dialogos: so numeros, strrefs nossos). Nenhuma
-- entrada do jogo e mexida.
local function infai_jrl_add()
	INFAI_JOURNAL_Quests = nil
	infai_act_drop_cached("INFAIJRL")
	pcall(Infinity_DoFile, "INFAIJRL")
	if type(INFAI_JOURNAL_Quests) ~= "table" then return end
	for _, q in ipairs(INFAI_JOURNAL_Quests) do
		if type(q) == "table" and type(q.title) == "number" and type(q.entries) == "table"
				and findQuest(q.title) == nil then
			createQuest(q.title)
			for _, e in ipairs(q.entries) do
				if type(e) == "number" then createEntry(q.title, -1, e, {}, nil) end
			end
		end
	end
end

local function infai_jrl_wrap()
	if INFAI_JRL_Base ~= nil or type(buildQuestsTable) ~= "function" then return end
	INFAI_JRL_Base = buildQuestsTable
	buildQuestsTable = function()
		INFAI_JRL_Base()
		pcall(infai_jrl_add)
	end
end
infai_jrl_wrap()

-- Um menu ausente derruba o motor ao carregar (lab 2026-12-04, build com EET sem a tela do
-- mapa-mundi: Baldur.exe 0xC0000409), e o pcall nao segura isso: so carrega o que existe.
local function infai_menu_exists(name)
	local ok, res = pcall(EEex_Resource_Fetch, name, "MENU")
	return ok and res ~= nil
end

EEex_Menu_AddMainFileLoadedListener(function()
	if infai_menu_exists("INFAIAM") then EEex_Menu_LoadFile("INFAIAM") end
	infai_jrl_wrap()
	if infai_menu_exists("INFAIMUN") and pcall(EEex_Menu_LoadFile, "INFAIMUN") then
		pcall(INFAI_MUNDI_Hook)                                         -- SPEC-015 P4.3r
	end
end)

local function infai_act_push_menu()
	Infinity_PushMenu("INFAI_ACT_Menu")
end
EEex_GameState_AddInitializedListener(infai_act_push_menu)
EEex_Menu_AddAfterMainFileReloadedListener(infai_act_push_menu)

print("INFAI-ACT-DEBUG modulo carregado")
