-- SPDX-License-Identifier: Apache-2.0
-- Infinity AI - SPEC-015 P3, teste T1 (CR-2026-042): probe de LABORATORIO do mapa-mundi.
--
-- So para o laboratorio e para saves descartaveis; nao faz parte do produto e sai do override
-- quando o T1 terminar. Nao escreve o WMP da instalacao: o que o T1 mudar fica na memoria do
-- jogo e, se o save descartavel for gravado, so nele.
--
-- A cada meio segundo rele override\INFAWMRQ.lua, que define so a tabela
--   INFAI_WM_Request = { id = "<id>", run = function(log, wm) ... end }
-- e, para um id novo, executa run uma vez, protegido por pcall. O codigo de cada passo do teste
-- (ler os bits das areas, aplicar os estados de teste) vem no proprio pedido, escrito pelo
-- laboratorio, para que o T1 avance sem reiniciar o jogo.
-- Responde no console (espelhado no InfinityLoader.log), uma linha por chamada de log:
--   INFAI-WM <id> <campos separados por " | ">
-- e no fim: INFAI-WM <id> END ok|erro <mensagem>.

INFAI_WM_State = INFAI_WM_State or { done = {}, next_poll = 0 }
local INFAI_WM_POLL_MS = 500

local function infai_wm_drop_cached()
	return pcall(function()
		local res = EEex_Resource_Fetch("INFAWMRQ", "LUA")
		if res ~= nil then EngineGlobals.dimmDump(res) end
	end)
end

local function infai_wm_world_map()
	local ok, wm = pcall(function() return EEex_EngineGlobal_CBaldurChitin.m_pObjectGame.m_cWorldMap end)
	if ok then return wm end
	return nil
end

-- Chamado a cada frame pelo menu oculto INFAI_WM_Menu (INFAWM.menu). Retorna false.
function INFAI_WM_Tick()
	local st = INFAI_WM_State
	local now = Infinity_GetClockTicks()
	if now < st.next_poll then return false end
	st.next_poll = now + INFAI_WM_POLL_MS
	INFAI_WM_Request = nil
	infai_wm_drop_cached()
	pcall(Infinity_DoFile, "INFAWMRQ")
	local req = INFAI_WM_Request
	if type(req) ~= "table" or type(req.id) ~= "string" or type(req.run) ~= "function" then
		return false
	end
	if st.done[req.id] then return false end
	st.done[req.id] = true
	local id = req.id
	local function log(...)
		local parts = {}
		for i = 1, select("#", ...) do parts[#parts + 1] = tostring((select(i, ...))) end
		print("INFAI-WM " .. id .. " " .. table.concat(parts, " | "))
	end
	local ok, err = pcall(req.run, log, infai_wm_world_map())
	print("INFAI-WM " .. id .. " END " .. (ok and "ok" or ("erro " .. tostring(err))))
	return false
end

EEex_Menu_AddMainFileLoadedListener(function()
	EEex_Menu_LoadFile("INFAWM")
end)

local function infai_wm_push_menu()
	Infinity_PushMenu("INFAI_WM_Menu")
end
EEex_GameState_AddInitializedListener(infai_wm_push_menu)
EEex_Menu_AddAfterMainFileReloadedListener(infai_wm_push_menu)

print("INFAI-WM modulo de laboratorio carregado")
