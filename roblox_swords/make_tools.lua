--[[
  Transforma as espadas importadas em Tools prontos para usar.

  1. Importe os 5 .fbx (Home > Import 3D). Eles aparecem no Workspace.
  2. Abra View > Command Bar, cole TODO este script e aperte Enter.
  3. As espadas viram Tools dentro de StarterPack (aperte Play para testar).
  Dá para desfazer com Ctrl+Z.
]]

-- fx/fy = posição do centro do cabo, em fração da caixa da mesh (0 = esquerda/base, 1 = direita/topo)
local SWORDS = {
	Sword_Steampunk = { nome = "Espada Steampunk", fx = 0.5000, fy = 0.1762, luz = nil },
	Sword_Ice       = { nome = "Espada de Gelo",   fx = 0.5000, fy = 0.1905, luz = Color3.fromRGB(150, 210, 255) },
	Sword_Cosmic    = { nome = "Espada Cósmica",   fx = 0.5000, fy = 0.1765, luz = Color3.fromRGB(170, 110, 255) },
	Sword_Egyptian  = { nome = "Espada Egípcia",   fx = 0.5000, fy = 0.1443, luz = nil },
	Sword_Corrupted = { nome = "Espada Corrompida", fx = 0.5049, fy = 0.1779, luz = Color3.fromRGB(80, 255, 90) },
}

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local StarterPack = game:GetService("StarterPack")
ChangeHistoryService:SetWaypoint("Antes das espadas")

-- encontra as MeshParts (o importador pode colocar dentro de um Model com o mesmo nome)
local found = {}
for _, d in ipairs(workspace:GetDescendants()) do
	if d:IsA("MeshPart") then
		local key = SWORDS[d.Name] and d.Name or (d.Parent and SWORDS[d.Parent.Name] and d.Parent.Name)
		if key and not found[key] then
			found[key] = d
		end
	end
end

for key, info in pairs(SWORDS) do
	local part = found[key]
	if not part then
		warn("Não encontrei " .. key .. " no Workspace (importe o .fbx primeiro)")
		continue
	end
	local oldParent = part.Parent

	local tool = Instance.new("Tool")
	tool.Name = info.nome
	tool.CanBeDropped = false

	part.Name = "Handle"
	part.Anchored = false
	part.CanCollide = false
	part.Massless = true
	part.Parent = tool

	local s = part.Size
	if s.Y < s.X or s.Y < s.Z then
		warn(key .. ": a lâmina não está no eixo Y; confira World Up = Y nas opções de importação")
	end
	local gx = -s.X / 2 + s.X * info.fx
	local gy = -s.Y / 2 + s.Y * info.fy
	-- cabo na mão, lâmina para cima, fio virado para frente
	tool.Grip = CFrame.fromMatrix(Vector3.new(gx, gy, 0), Vector3.new(0, 0, -1), Vector3.new(0, 1, 0), Vector3.new(1, 0, 0))

	if info.luz then
		local light = Instance.new("PointLight")
		light.Color = info.luz
		light.Brightness = 1.2
		light.Range = 7
		light.Parent = part
	end

	tool.Parent = StarterPack
	if oldParent and oldParent:IsA("Model") and #oldParent:GetChildren() == 0 then
		oldParent:Destroy()
	end
	print("OK: " .. info.nome .. " -> StarterPack")
end

ChangeHistoryService:SetWaypoint("Espadas viraram Tools")
