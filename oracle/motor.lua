-- Ponte entre o NTZ Oracle e o motor de cálculo do Path of Building (PoE2). Recebe e devolve JSON.
local json = require("dkjson")
local calada = function() end
print, ConPrintf, ConPrintTable = calada, calada, calada
io.read = function() return "" end
dofile("HeadlessWrapper.lua")
ConPrintf, ConPrintTable = calada, calada
if __mainObject__.promptMsg then error(__mainObject__.promptMsg) end

local TIER = { { 1, 1 }, { 20, 2 }, { 41, 3 }, { 60, 4 }, { 70, 5 } }   -- nível em que cada suporte costuma cair (estimativa)
local familias
local function suporte(id, nivel)
	local alvo
	for _, g in pairs(build.data.gems) do
		if g.gameId == id then alvo = g break end
	end
	if not alvo or not alvo.gemFamily then return alvo end
	local max = 1
	for _, t in ipairs(TIER) do if nivel >= t[1] then max = t[2] end end
	if not familias then
		familias = {}
		for _, g in pairs(build.data.gems) do
			if g.gemFamily then
				familias[g.gemFamily] = familias[g.gemFamily] or {}
				table.insert(familias[g.gemFamily], g)
			end
		end
	end
	local melhor
	for _, g in ipairs(familias[alvo.gemFamily]) do
		local t = g.Tier or 1
		if t <= max and t <= (alvo.Tier or 1) and (not melhor or t > (melhor.Tier or 1)) then melhor = g end
	end
	return melhor
end

local function numeros(o)
	local r = { total = o.FullDPS or 0, habilidades = {} }
	for _, k in ipairs({ "Life", "EnergyShield", "Mana", "Spirit", "Armour", "Evasion", "TotalEHP", "FireResist", "ColdResist", "LightningResist",
		"ChaosResist", "Str", "Dex", "Int", "MovementSpeedMod" }) do
		if type(o[k]) == "number" then r[k] = o[k] end
	end
	for _, s in ipairs(o.SkillDPS or {}) do
		table.insert(r.habilidades, { nome = s.name, dps = s.dps, vezes = s.count, parte = s.skillPart })
	end
	return r
end

-- Maior nível da gema que o personagem já pode usar; nil se ainda não pode.
local function nivel_gema(d, nivel)
	local melhor
	for n, l in pairs(d.grantedEffect.levels) do
		if n <= (d.naturalMaxLevel or 20) and (l.levelRequirement or 0) <= nivel and n > (melhor or 0) then melhor = n end
	end
	return melhor
end

local cmd = {}

-- Monta o personagem. p.xml já traz árvore, peças e configuração; as gemas entram aqui porque dependem dos dados do motor.
function cmd.montar(p)
	local texto = p.xml:gsub('classInternalId="(%a+)"', function(nome)
		for _, c in pairs(__mainObject__.main:LoadTree(latestTreeVersion).classes) do
			if c.name == nome then return 'classInternalId="' .. c.integerId .. '"' end
		end
	end)
	loadBuildFromXML(texto, "NTZ")
	if not build or not build.skillsTab then error("build nao abriu") end
	local tab, usados = build.skillsTab, {}
	wipeTable(tab.socketGroupList)
	for _, g in ipairs(p.gemas) do
		local grupo, tem = { label = "", enabled = true, includeInFullDPS = true, gemList = {} }, false
		local function por(d, nivel)
			if d then
				table.insert(grupo.gemList, { nameSpec = d.name, gemId = d.id, level = nivel, quality = 0, enabled = true,
					enableGlobal1 = true, enableGlobal2 = true, count = 1, statSetIndex = 1 })
				return true
			end
		end
		for _, d in pairs(build.data.gems) do
			if d.gameId == g.id then
				local n = nivel_gema(d, p.nivel)
				tem = n and por(d, n)
				break
			end
		end
		for _, id in ipairs(g.suportes or {}) do por(suporte(id, p.nivel), 1) end
		if tem then
			tab:ProcessSocketGroup(grupo)
			table.insert(tab.socketGroupList, grupo)
			local n = {}
			for _, x in ipairs(grupo.gemList) do table.insert(n, x.nameSpec .. " " .. x.level) end
			table.insert(usados, n)
		end
	end
	build.mainSocketGroup = 1
	build.buildFlag = true
	runCallback("OnFrame")
	local _, base = build.calcsTab:GetMiscCalculator()
	local pecas, ruins = {}, {}
	for nome, s in pairs(build.itemsTab.slots) do
		local it = s.selItemId and build.itemsTab.items[s.selItemId]
		if it then
			pecas[nome] = it.name
			for _, l in ipairs({ it.explicitModLines, it.implicitModLines, it.enchantModLines or {}, it.runeModLines or {} }) do
				for _, m in ipairs(l) do if m.extra then table.insert(ruins, m.line) end end
			end
		end
	end
	local n = 0
	for _ in pairs(build.spec.allocNodes) do n = n + 1 end
	local lista = {}
	for id in pairs(build.spec.allocNodes) do table.insert(lista, id) end
	return { lista = lista, base = numeros(base), gemas = usados, pecas = pecas, nao_entendi = ruins, nos = n, classe = build.spec.curAscendClassName }
end

-- Troca uma peça (ou tira, com item vazio) e diz o que muda.
function cmd.trocar(p)
	local calc, base = build.calcsTab:GetMiscCalculator()
	local item, ruins = nil, {}
	if p.item and p.item ~= "" then
		item = new("Item"):Item(p.item)
		if not item.base then error("base desconhecida") end
		item:NormaliseQuality()
		item:BuildModList()
		for _, l in ipairs({ item.explicitModLines, item.implicitModLines }) do
			for _, m in ipairs(l) do if m.extra then table.insert(ruins, m.line) end end
		end
	end
	return { nao_entendi = ruins, base = numeros(base), novo = numeros(calc({ repSlotName = p.slot, repItem = item }, true)) }
end

function ntz(texto)
	local ok, r = xpcall(function()
		local p = json.decode(texto)
		return cmd[p.cmd](p)
	end, debug.traceback)
	return json.encode(ok and { ok = true, r = r } or { ok = false, erro = tostring(r) })
end
