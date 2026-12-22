-- itt_core.lua: Pure frame(t) engine for Roblox In-This-Town shorts.
-- Safe against reloads (overwrites _G.ITT_Core cleanly).

local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local ContentProvider = game:GetService("ContentProvider")
local HttpService = game:GetService("HttpService")

local Core = {}

Core.FACE_NAMES = {
	"neutral","talk_a","talk_b","talk_c","blink",
	"smile","grin","happy","laugh","smug",
	"side_eye","bored","worried","sad","cry",
	"angry","furious","shocked","scared","surprised",
	"suspicious","determined","nervous","confused","embarrassed",
	"shout","dead",
}

-- Ground height by downward raycast (ignores Characters, Effects, Camera)
function Core.groundY(x, z, fallbackY, ignoreList)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignoreList or {}
	local hit = workspace:Raycast(Vector3.new(x, 80, z), Vector3.new(0, -160, 0), params)
	if hit then
		return hit.Position.Y
	end
	return fallbackY or 0
end

-- Strip all executable / interactive objects from a Creator Store model
function Core.sanitizeModel(model)
	local removed = 0
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("LuaSourceContainer")
			or d:IsA("ClickDetector")
			or d:IsA("ProximityPrompt")
			or d:IsA("Sound")
			or d:IsA("RemoteEvent")
			or d:IsA("RemoteFunction")
			or d:IsA("BindableEvent")
			or d:IsA("BindableFunction")
			or d:IsA("Tool")
		then
			d:Destroy()
			removed += 1
		elseif d:IsA("BasePart") then
			d.Anchored = true
		end
	end
	return removed
end

-- Lighting presets: disables ALL foreign PostEffects (especially DoF/Blur)
function Core.applyLighting(presetName)
	local OURS = { ITT_CC = true, ITT_Bloom = true, ITT_SunRays = true, ITT_Atmo = true }
	for _, root in ipairs({ Lighting, workspace.CurrentCamera }) do
		if root then
			for _, e in ipairs(root:GetDescendants()) do
				if e:IsA("PostEffect") then
					if (not OURS[e.Name]) or e:IsA("DepthOfFieldEffect") or e:IsA("BlurEffect") then
						e.Enabled = false
					end
				end
			end
		end
	end

	-- Keep exactly one Atmosphere
	for _, ch in ipairs(Lighting:GetChildren()) do
		if ch:IsA("Atmosphere") and ch.Name ~= "ITT_Atmo" then
			ch:Destroy()
		end
	end

	local cc = Lighting:FindFirstChild("ITT_CC")
	if not cc then
		cc = Instance.new("ColorCorrectionEffect")
		cc.Name = "ITT_CC"
		cc.Parent = Lighting
	end
	local bloom = Lighting:FindFirstChild("ITT_Bloom")
	if not bloom then
		bloom = Instance.new("BloomEffect")
		bloom.Name = "ITT_Bloom"
		bloom.Parent = Lighting
	end
	local sun = Lighting:FindFirstChild("ITT_SunRays")
	if not sun then
		sun = Instance.new("SunRaysEffect")
		sun.Name = "ITT_SunRays"
		sun.Parent = Lighting
	end
	local atmo = Lighting:FindFirstChild("ITT_Atmo")
	if not atmo then
		atmo = Instance.new("Atmosphere")
		atmo.Name = "ITT_Atmo"
		atmo.Parent = Lighting
	end

	cc.Enabled = true
	bloom.Enabled = true
	sun.Enabled = true

	pcall(function()
		Lighting.Technology = Enum.Technology.ShadowMap
	end)
	Lighting.GlobalShadows = true

	if presetName == "natural_afternoon" then
		-- Neutral daylight with cool sky fill. Avoid double-tinting pale surfaces.
		Lighting.ClockTime = 14.35
		Lighting.GeographicLatitude = 28
		Lighting.Brightness = 3.15
		Lighting.ShadowSoftness = 0.34
		Lighting.Ambient = Color3.fromRGB(116, 124, 150)
		Lighting.OutdoorAmbient = Color3.fromRGB(150, 161, 187)
		Lighting.ColorShift_Top = Color3.fromRGB(36, 21, 9)
		Lighting.ColorShift_Bottom = Color3.fromRGB(4, 8, 20)
		Lighting.EnvironmentDiffuseScale = 0.74
		Lighting.EnvironmentSpecularScale = 0.38
		cc.Brightness = 0.012
		cc.Contrast = 0.085
		cc.Saturation = 0.145
		cc.TintColor = Color3.fromRGB(255, 252, 251)
		bloom.Intensity = 0.045
		bloom.Size = 14
		bloom.Threshold = 2
		sun.Intensity = 0.025
		sun.Spread = 0.45
		atmo.Density = 0.218
		atmo.Offset = 0.11
		atmo.Color = Color3.fromRGB(207, 227, 255)
		atmo.Decay = Color3.fromRGB(125, 177, 241)
		atmo.Glare = 0.04
		atmo.Haze = 0.65
	elseif presetName == "golden_hour" then
		Lighting.ClockTime = 17.35
		Lighting.Brightness = 2.8
		Lighting.ShadowSoftness = 0.32
		Lighting.Ambient = Color3.fromRGB(118, 96, 86)
		Lighting.OutdoorAmbient = Color3.fromRGB(152, 126, 110)
		Lighting.ColorShift_Top = Color3.fromRGB(255, 206, 148)
		Lighting.ColorShift_Bottom = Color3.fromRGB(110, 96, 116)
		cc.Brightness = 0.01
		cc.Contrast = 0.11
		cc.Saturation = 0.18
		cc.TintColor = Color3.fromRGB(255, 234, 204)
		bloom.Intensity = 0.30
		bloom.Size = 24
		bloom.Threshold = 1.4
		sun.Intensity = 0.14
		sun.Spread = 0.65
		atmo.Density = 0.28
		atmo.Color = Color3.fromRGB(255, 212, 168)
		atmo.Decay = Color3.fromRGB(190, 142, 134)
		atmo.Glare = 0.22
		atmo.Haze = 1.1
	elseif presetName == "warm_interior" then
		Lighting.ClockTime = 15.6
		Lighting.Brightness = 2.6
		Lighting.ShadowSoftness = 0.35
		Lighting.Ambient = Color3.fromRGB(122, 110, 98)
		Lighting.OutdoorAmbient = Color3.fromRGB(142, 132, 124)
		Lighting.ColorShift_Top = Color3.fromRGB(255, 226, 188)
		Lighting.ColorShift_Bottom = Color3.fromRGB(108, 98, 92)
		cc.Brightness = 0.02
		cc.Contrast = 0.08
		cc.Saturation = 0.12
		cc.TintColor = Color3.fromRGB(255, 240, 222)
		bloom.Intensity = 0.24
		bloom.Size = 18
		bloom.Threshold = 1.5
		sun.Intensity = 0.04
		atmo.Density = 0.18
		atmo.Haze = 0.5
	end
end

-- Build a clean R6 character with crisp SurfaceGui face card joined by classic Weld
function Core.buildR6(spec, parentFolder)
	local desc = Instance.new("HumanoidDescription")
	local skin = spec.skin or Color3.fromRGB(242, 204, 152)
	desc.HeadColor = skin
	desc.TorsoColor = spec.torso or Color3.fromRGB(58, 108, 196)
	desc.LeftArmColor = spec.arm or spec.torso or Color3.fromRGB(58, 108, 196)
	desc.RightArmColor = spec.arm or spec.torso or Color3.fromRGB(58, 108, 196)
	desc.LeftLegColor = spec.leg or Color3.fromRGB(48, 56, 72)
	desc.RightLegColor = spec.leg or Color3.fromRGB(48, 56, 72)
	if spec.shirtId and spec.shirtId > 0 then desc.Shirt = spec.shirtId end
	if spec.pantsId and spec.pantsId > 0 then desc.Pants = spec.pantsId end
	if spec.hairAccessory then desc.HairAccessory = tostring(spec.hairAccessory) end
	if spec.hatAccessory then desc.HatAccessory = tostring(spec.hatAccessory) end
	if spec.faceAccessory then desc.FaceAccessory = tostring(spec.faceAccessory) end
	if spec.neckAccessory then desc.NeckAccessory = tostring(spec.neckAccessory) end
	if spec.backAccessory then desc.BackAccessory = tostring(spec.backAccessory) end

	local model = Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R6)
	model.Name = spec.id
	local animScript = model:FindFirstChild("Animate")
	if animScript then animScript:Destroy() end

	-- Anchor HRP so pure frame(t) positioning never falls under physics
	local hrp = model:FindFirstChild("HumanoidRootPart")
	local torso = model:FindFirstChild("Torso")
	local head = model:FindFirstChild("Head")
	if hrp then hrp.Anchored = true end
	for _, p in ipairs(model:GetDescendants()) do
		if p:IsA("BasePart") then
			p.CanCollide = false
			p.CastShadow = true
		end
	end

	-- Hide default face decal completely
	if head then
		local oldFace = head:FindFirstChild("face")
		if oldFace then oldFace.Transparency = 1 end
	end

	-- Custom sculpted fallback hair / hat pieces (clean rigid parts if no catalog id)
	if spec.customHair and head then
		Core.attachHair(head, spec.customHair)
	end
	if spec.customHat and head then
		Core.attachHat(head, spec.customHat)
	end
	if spec.hoodieDetail and torso then
		Core.attachHoodieDetail(torso, spec.hoodieDetail)
	end
	if spec.bracelet and model:FindFirstChild("Left Arm") then
		Core.attachBracelet(model:FindFirstChild("Left Arm"), spec.bracelet, spec.id .. "_Bracelet")
	end

	-- Rigid hair only. Offset the head side of its weld in head-local space.
	if spec.hairLiftY and head then
		for _, acc in ipairs(model:GetChildren()) do
			if acc:IsA("Accessory") and acc.AccessoryType == Enum.AccessoryType.Hair then
				local h = acc:FindFirstChild("Handle")
				local w = h and h:FindFirstChildOfClass("Weld")
				local lift = CFrame.new(0, spec.hairLiftY, 0)
				if w and w.Part1 == head then
					w.C1 = lift * w.C1
				elseif w and w.Part0 == head then
					w.C0 = lift * w.C0
				end
			end
		end
	end

	-- Crisp SurfaceGui face card using classic Weld (NOT WeldConstraint!)
	local variant = spec.female and "f" or "m"
	local faceImg = nil
	if head then
		local card = Instance.new("Part")
		card.Name = "ITT_FaceCard"
		card.Size = Vector3.new(1.22, 1.22, 0.04)
		card.Transparency = 1
		card.CanCollide = false
		card.Massless = true
		card.CastShadow = false
		local w = Instance.new("Weld")
		w.Part0 = head
		w.Part1 = card
		w.C0 = CFrame.new(0, 0, -0.635)
		w.Parent = card
		card.Parent = head

		local gui = Instance.new("SurfaceGui")
		gui.Name = "ITT_FaceGui"
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 400
		gui.LightInfluence = 0.25
		gui.AlwaysOnTop = false
		gui.Parent = card

		local im = Instance.new("ImageLabel")
		im.Name = "FaceImage"
		im.BackgroundTransparency = 1
		im.Size = UDim2.fromScale(1, 1)
		im.Image = "rbxasset://textures/itt_faces/" .. variant .. "_neutral.png"
		im.Parent = gui
		faceImg = im
	end

	-- Store rest C0 for every Motor6D joint on R6
	local joints = {}
	local restC0 = {}
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("Motor6D") then
			joints[d.Name] = d
			restC0[d.Name] = d.C0
		end
	end

	model.Parent = parentFolder
	return {
		id = spec.id,
		model = model,
		hrp = hrp,
		torso = torso,
		head = head,
		leftArm = model:FindFirstChild("Left Arm"),
		rightArm = model:FindFirstChild("Right Arm"),
		leftLeg = model:FindFirstChild("Left Leg"),
		rightLeg = model:FindFirstChild("Right Leg"),
		faceImg = faceImg,
		variant = variant,
		joints = joints,
		restC0 = restC0,
		defaultFace = spec.defaultFace or "neutral",
		curFace = "",
		braceletPart = model:FindFirstChild(spec.id .. "_Bracelet", true),
	}
end

local function weldPart(parent, part, c0)
	part.CanCollide = false
	part.Massless = true
	part.Anchored = false
	part.CastShadow = true
	part.Material = part.Material or Enum.Material.SmoothPlastic
	local w = Instance.new("Weld")
	w.Part0 = parent
	w.Part1 = part
	w.C0 = c0
	w.Parent = part
	part.Parent = parent
	return part
end

function Core.attachHair(head, cfg)
	local col = cfg.color or Color3.fromRGB(58, 40, 28)
	local style = cfg.style or "short"
	local function block(sz, c0, shape, mat)
		local p = Instance.new("Part")
		p.Name = "HairPiece"
		p.Size = sz
		p.Color = col
		p.Material = mat or Enum.Material.SmoothPlastic
		if shape == "ball" then p.Shape = Enum.PartType.Ball end
		return weldPart(head, p, c0)
	end
	if style == "messy" then
		-- Smooth rounded cap + crisp forehead swoops (never covers eyes)
		block(Vector3.new(1.34, 0.42, 1.32), CFrame.new(0, 0.47, 0.04))
		block(Vector3.new(1.32, 0.68, 0.44), CFrame.new(0, 0.14, 0.46))
		block(Vector3.new(0.20, 0.50, 1.10), CFrame.new(-0.62, 0.22, 0.14))
		block(Vector3.new(0.20, 0.50, 1.10), CFrame.new(0.62, 0.22, 0.14))
		block(Vector3.new(0.68, 0.22, 0.48), CFrame.new(-0.18, 0.65, -0.22) * CFrame.Angles(0.08, 0, 0.10))
		block(Vector3.new(0.50, 0.18, 0.42), CFrame.new(0.28, 0.62, -0.18) * CFrame.Angles(0.06, 0, -0.12))
	elseif style == "bob_ponytail" then
		block(Vector3.new(1.38, 0.46, 1.36), CFrame.new(0, 0.44, 0.04))
		block(Vector3.new(1.36, 0.88, 0.44), CFrame.new(0, 0.06, 0.48))
		block(Vector3.new(0.24, 0.82, 0.62), CFrame.new(-0.62, 0.06, 0.26))
		block(Vector3.new(0.24, 0.82, 0.62), CFrame.new(0.62, 0.06, 0.26))
		-- Side parted bangs above eyebrows
		block(Vector3.new(0.52, 0.22, 0.28), CFrame.new(-0.34, 0.50, -0.52) * CFrame.Angles(0, 0, 0.18))
		block(Vector3.new(0.46, 0.20, 0.28), CFrame.new(0.32, 0.52, -0.50) * CFrame.Angles(0, 0, -0.15))
		-- Ponytail at back
		local band = Instance.new("Part")
		band.Size = Vector3.new(0.38, 0.22, 0.22)
		band.Color = cfg.tieColor or Color3.fromRGB(238, 196, 48)
		weldPart(head, band, CFrame.new(0, 0.18, 0.72))
		block(Vector3.new(0.44, 0.96, 0.42), CFrame.new(0, -0.26, 0.92) * CFrame.Angles(0.28, 0, 0))
	elseif style == "short_side" then
		block(Vector3.new(1.34, 0.36, 1.30), CFrame.new(0, 0.46, 0.04))
		block(Vector3.new(1.30, 0.54, 0.36), CFrame.new(0, 0.22, 0.48))
		block(Vector3.new(0.20, 0.40, 0.88), CFrame.new(-0.60, 0.26, 0.14))
		block(Vector3.new(0.20, 0.40, 0.88), CFrame.new(0.60, 0.26, 0.14))
	end
end

function Core.attachHat(head, cfg)
	local kind = cfg.kind or "cap"
	local col = cfg.color or Color3.fromRGB(205, 58, 52)
	local trim = cfg.trim or Color3.fromRGB(240, 210, 74)
	if kind == "cap" then
		local crown = Instance.new("Part")
		crown.Size = Vector3.new(1.34, 0.52, 1.36)
		crown.Color = col
		weldPart(head, crown, CFrame.new(0, 0.48, 0.02))
		local brim = Instance.new("Part")
		brim.Size = Vector3.new(1.30, 0.12, 0.78)
		brim.Color = col
		weldPart(head, brim, CFrame.new(0, 0.28, -0.82))
	elseif kind == "police_cap" then
		local base = Instance.new("Part")
		base.Size = Vector3.new(1.34, 0.36, 1.34)
		base.Color = Color3.fromRGB(28, 42, 74)
		weldPart(head, base, CFrame.new(0, 0.46, 0))
		local top = Instance.new("Part")
		top.Size = Vector3.new(1.52, 0.26, 1.52)
		top.Color = Color3.fromRGB(38, 58, 98)
		weldPart(head, top, CFrame.new(0, 0.68, 0.04))
		local brim = Instance.new("Part")
		brim.Size = Vector3.new(1.30, 0.10, 0.62)
		brim.Color = Color3.fromRGB(20, 22, 26)
		weldPart(head, brim, CFrame.new(0, 0.32, -0.78))
		local badge = Instance.new("Part")
		badge.Size = Vector3.new(0.32, 0.24, 0.08)
		badge.Color = trim
		badge.Material = Enum.Material.Metal
		weldPart(head, badge, CFrame.new(0, 0.56, -0.72))
	elseif kind == "top_hat" then
		local brim = Instance.new("Part")
		brim.Size = Vector3.new(1.86, 0.12, 1.86)
		brim.Color = col
		weldPart(head, brim, CFrame.new(0, 0.50, 0))
		local cyl = Instance.new("Part")
		cyl.Shape = Enum.PartType.Cylinder
		cyl.Size = Vector3.new(0.95, 1.18, 1.18)
		cyl.Color = col
		weldPart(head, cyl, CFrame.new(0, 0.98, 0) * CFrame.Angles(0, 0, math.pi * 0.5))
		local band = Instance.new("Part")
		band.Shape = Enum.PartType.Cylinder
		band.Size = Vector3.new(0.18, 1.22, 1.22)
		band.Color = trim
		weldPart(head, band, CFrame.new(0, 0.62, 0) * CFrame.Angles(0, 0, math.pi * 0.5))
	end
end

function Core.attachHoodieDetail(torso, cfg)
	local col = cfg.color or Color3.fromRGB(40, 82, 152)
	local hood = Instance.new("Part")
	hood.Size = Vector3.new(1.72, 0.52, 0.72)
	hood.Color = col
	hood.Material = Enum.Material.Fabric
	weldPart(torso, hood, CFrame.new(0, 0.86, 0.44))
	if cfg.emblemColor then
		local em = Instance.new("Part")
		em.Shape = Enum.PartType.Cylinder
		em.Size = Vector3.new(0.07, 0.42, 0.42)
		em.Color = cfg.emblemColor
		weldPart(torso, em, CFrame.new(0.44, 0.40, -0.52) * CFrame.Angles(0, math.pi * 0.5, 0))
		-- Hoodie drawstrings + kangaroo pocket
		local pocket = Instance.new("Part")
		pocket.Size = Vector3.new(1.22, 0.54, 0.08)
		pocket.Color = col:Lerp(Color3.new(0, 0, 0), 0.12)
		pocket.Material = Enum.Material.Fabric
		weldPart(torso, pocket, CFrame.new(0, -0.48, -0.52))
		for _, sx in ipairs({ -0.20, 0.20 }) do
			local st = Instance.new("Part")
			st.Size = Vector3.new(0.06, 0.56, 0.06)
			st.Color = Color3.fromRGB(238, 240, 245)
			weldPart(torso, st, CFrame.new(sx, 0.56, -0.53))
		end
	end
	if cfg.sashColor then
		local sash = Instance.new("Part")
		sash.Size = Vector3.new(2.08, 0.36, 1.08)
		sash.Color = cfg.sashColor
		sash.Material = Enum.Material.Fabric
		weldPart(torso, sash, CFrame.new(0, 0.0, 0) * CFrame.Angles(0, 0, 0.65))
	end
end

function Core.attachBracelet(arm, col, name)
	local br = Instance.new("Part")
	br.Name = name or "Bracelet"
	br.Size = Vector3.new(1.12, 0.24, 1.12)
	br.Color = col or Color3.fromRGB(205, 214, 224)
	br.Material = Enum.Material.Metal
	br.Reflectance = 0.25
	weldPart(arm, br, CFrame.new(0, -0.72, 0))
	return br
end

function Core.preloadFaces(castList)
	local assets = {}
	for _, ch in pairs(castList) do
		for _, fn in ipairs(Core.FACE_NAMES) do
			table.insert(assets, "rbxasset://textures/itt_faces/" .. ch.variant .. "_" .. fn .. ".png")
		end
	end
	pcall(function()
		ContentProvider:PreloadAsync(assets)
	end)
end

function Core.setFace(ch, faceName)
	if not ch or not ch.faceImg then return end
	if ch.curFace == faceName then return end
	ch.curFace = faceName
    ch.faceImg.ImageRectSize=Vector2.zero
    ch.faceImg.ImageRectOffset=Vector2.zero
	ch.faceImg.Image = "rbxasset://textures/itt_faces/" .. ch.variant .. "_" .. faceName .. ".png"
end

-- Place character by FEET position (x, y, z) facing yawDeg (0 = looking along -Z)
function Core.placeChar(ch, x, y, z, yawRad, tiltX, tiltZ)
	if not ch or not ch.hrp then return end
	local hipH = 3.0
	local cf = CFrame.new(x, y + hipH, z) * CFrame.Angles(0, yawRad or 0, 0)
	if tiltX or tiltZ then
		cf = cf * CFrame.Angles(tiltX or 0, 0, tiltZ or 0)
	end
	ch.hrp.CFrame = cf
end

-- Reset all Motor6D joints to rest C0
function Core.resetPose(ch)
	for name, j in pairs(ch.joints) do
		j.C0 = ch.restC0[name]
		j.C1 = j.C1
	end
end

-- Apply procedural R6 animation/pose (pure function of t)
-- Note: Shoulder CFrame rotates around local X axis (pitch forward/up)
function Core.applyPose(ch, mode, t, phase)
	local p = phase or 0
	local r = ch.restC0
	local j = ch.joints
	local function set(jn, rx, ry, rz, tx, ty, tz)
		local m = j[jn]
		if not m then return end
		local base = r[jn]
		if tx then
			base = base * CFrame.new(tx, ty or 0, tz or 0)
		end
		m.C0 = base * CFrame.Angles(rx or 0, ry or 0, rz or 0)
	end

	-- Reset first
	for name, m in pairs(j) do m.C0 = r[name] end

	if mode == "idle" then
		local b = math.sin(t * 2.2 + p) * 0.04
		set("Left Shoulder", 0, 0, -b - 0.04)
		set("Right Shoulder", 0, 0, b + 0.04)
		set("Neck", math.sin(t * 1.4 + p) * 0.03, math.sin(t * 0.9 + p) * 0.06, 0)
	elseif mode == "walk" then
		local s = math.sin(t * 8.5 + p)
		set("Left Shoulder", 0, 0, s * 0.55)
		set("Right Shoulder", 0, 0, s * 0.55)
		set("Left Hip", 0, 0, -s * 0.52)
		set("Right Hip", 0, 0, -s * 0.52)
		set("RootJoint", 0, 0, 0, 0, 0, math.abs(s) * 0.14)
	elseif mode == "talk_gest" then
		local s = math.sin(t * 5.8 + p)
		set("Right Shoulder", 0, 0, 0.38 + s * 0.16)
		set("Left Shoulder", 0, 0, -0.18 + s * 0.10)
		set("Neck", s * 0.05, math.sin(t * 2.8 + p) * 0.06, 0)
	elseif mode == "shock_up" then
		local s = math.sin(t * 10 + p) * 0.05
		set("Right Shoulder", 0, 0, 2.35 + s)
		set("Left Shoulder", 0, 0, -2.35 - s)
		set("Neck", -0.14, 0, 0)
	elseif mode == "hold_umbrella" then
		-- Arm bent slightly outward holding umbrella off to the side so face stays 100% open
		set("Right Shoulder", 0, -0.18, 0.62)
		set("Left Shoulder", 0, 0, -0.08)
		set("Neck", math.sin(t * 1.6 + p) * 0.03, 0.04, 0)
	elseif mode == "point" then
		set("Right Shoulder", 0, 0, 1.32)
		set("Left Shoulder", 0, 0, -0.10)
	elseif mode == "shrug" then
		set("Right Shoulder", -0.18, 0, 0.65)
		set("Left Shoulder", 0.18, 0, -0.65)
		set("Neck", 0, 0, 0.10)
	elseif mode == "wipe_wet" then
		local s = math.sin(t * 9 + p)
		set("Right Shoulder", 0, 0, 1.45 + s * 0.22)
		set("Left Shoulder", 0, 0, -0.35)
		set("Neck", 0.12, s * 0.06, 0)
	elseif mode == "yank" then
		set("Right Shoulder", 0, 0, 1.10)
		set("Left Shoulder", 0, 0, -1.05)
		set("Left Hip", 0, 0, -0.25)
		set("Right Hip", 0, 0, 0.25)
	end
end

-- Build offsets in torso coordinates so both shoulders use the same pitch convention.
function Core.perform(ch,mode,t,age,phase,weight)
    local original={}
    if weight then
        for n,m in pairs(ch.joints) do original[n]=m.C0 end
    end
	local j,r=ch.joints,ch.restC0
	local function joint(n,pitch,yaw,roll)
		local cf=r[n]
		if cf then j[n].C0=CFrame.new(cf.Position)*CFrame.Angles(pitch,yaw,roll)*cf.Rotation end
	end
	local function pulse(center,w)
		return math.exp(-((age-center)/w)^2)
	end
	local beat=math.sin(2.7*t+phase)
	local breath=math.sin(3.65*t+phase)
	local right,left=.03+.04*beat,-.02-.04*beat
	local spreadL,spreadR=.045,.045
	local turn,lean,nod,tilt=.04*beat,0,.025*breath,.025*beat
	if mode=="explain" then
		local a=pulse(.38,.24)+.74*pulse(1.57,.32)+.86*pulse(2.46,.3)
		local b=pulse(.83,.28)+pulse(1.94,.34)
		right=.18+a*1.18
		left=.08+b*.82
		spreadR=.09+.24*a
		spreadL=.07+.12*b
		turn=.13*(b-a)
		lean=-.09*a
		nod=.12*(pulse(.24,.14)-pulse(.44,.18))+.065*breath
		tilt=.06*beat
	elseif mode=="promise" then
		local a=pulse(.6,.36)+pulse(1.82,.35)+pulse(2.89,.3)
		right=.5+a*1.08
		spreadR=.22+.21*a
		left=.18+.82*pulse(2.21,.43)
		turn=-.15*a
		nod=.07*breath+.12*pulse(3.4,.2)
	elseif mode=="shrug" then
		local a=pulse(.72,.46)+pulse(1.65,.35)*.72
		right=.25+.82*a
		left=.17+.98*a
		spreadR=.06+.49*a
		spreadL=.06+.43*a
		tilt=.16*a
		turn=-.1*beat
	elseif mode=="react" or mode=="pie_react" then
		local s=math.clamp(age/.34,0,1)
		local a=s*s*(3-2*s)*(.68+.31*pulse(.36,.205))
		right=2.27*a
		left=2.08*a
		spreadR=.08+.18*a
		spreadL=.08+.22*a
		if mode=="pie_react" then
			right=.55*a
			left=.64*a
			spreadR=1.38*a
			spreadL=1.29*a
		end
		nod=.20*pulse(.06,.11)-.08*pulse(.38,.18)
		lean=.13*a
		tilt=-.09*a
	elseif mode=="laugh" then
		local a=math.clamp(age*5,0,1)
		nod=.13*math.sin(age*14)*a
		right=1.25*a
		left=.48*a
		lean=-(.14+.054*math.sin(age*14))*a
		spreadL=.12*a
	elseif mode=="carry" then
		-- A distance-based stride eases to a stop. The grip stays in front of the hand.
		local distance=age
		local s=math.sin(distance*2.38)*phase
		joint("Right Hip",s*.345,0,0)
		joint("Left Hip",-s*.345,0,0)
		right=.96-.05*s
		left=.36*s
		spreadR=.09
		turn=.045*s
		nod=.025*math.sin(distance*4.76)
	end
	joint("Right Shoulder",right,0,spreadR)
	joint("Left Shoulder",left,0,-spreadL)
	joint("Neck",nod,-turn*.7,tilt)
	j["RootJoint"].C0=CFrame.Angles(lean,turn,0)*r["RootJoint"]
    if weight then
        for n,m in pairs(ch.joints) do m.C0=original[n]:Lerp(m.C0,weight) end
    end
end

-- Seat the lowest rotated foot on the support plane, including during a step.
function Core.plantFeet(ch,ground)
	local function bottom(leg)
		local c=leg.CFrame
		return c.Y-(math.abs(c.RightVector.Y)*leg.Size.X+math.abs(c.UpVector.Y)*leg.Size.Y+
			math.abs(c.LookVector.Y)*leg.Size.Z)*.5
	end
	local dy=ground-math.min(bottom(ch.leftLeg),bottom(ch.rightLeg))
	ch.hrp.CFrame+=Vector3.new(0,dy,0)
end

-- Aim head slightly toward world target (clamped to +/-35 deg so face never hides!)
function Core.lookHeadAt(ch, targetPos, strength)
	if not ch or not ch.head or not ch.joints["Neck"] then return end
	local neck = ch.joints["Neck"]
	local rest = ch.restC0["Neck"]
	local localPos = ch.torso.CFrame:PointToObjectSpace(targetPos)
	local yaw = math.atan2(-localPos.X, -localPos.Z)
	local dist = math.max(0.5, Vector2.new(localPos.X, localPos.Z).Magnitude)
	local pitch = math.atan2(localPos.Y - 1.2, dist)
	yaw = math.clamp(yaw, -0.58, 0.58)
	pitch = math.clamp(pitch, -0.35, 0.35)
	local k = strength or 0.75
	neck.C0 = rest * CFrame.Angles(-pitch * k, 0, -yaw * k)
end

-- Yaw/pitch angle blend camera helper (never blends opposite vectors!)
function Core.anglesFromDir(d)
	local m = d.Magnitude
	if m < 1e-4 then return 0, 0 end
	local dn = d / m
	return math.atan2(-dn.X, -dn.Z), math.asin(math.clamp(dn.Y, -1, 1))
end

function Core.blendCamera(pos1, look1, pos2, look2, u)
	u = math.clamp(u, 0, 1)
	local s = u * u * (3 - 2 * u)
	local pos = pos1:Lerp(pos2, s)
	local y1, p1 = Core.anglesFromDir(look1 - pos1)
	local y2, p2 = Core.anglesFromDir(look2 - pos2)
	local dy = ((y2 - y1 + math.pi) % (2 * math.pi)) - math.pi
	local yaw = y1 + dy * s
	local pitch = p1 + (p2 - p1) * s
	local dir = Vector3.new(-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch))
	local dist = (look1 - pos1).Magnitude * (1 - s) + (look2 - pos2).Magnitude * s
	return pos, pos + dir * math.max(2, dist)
end

function Core.setCamera(pos, look, fov)
	local cam = workspace.CurrentCamera
	cam.CameraType = Enum.CameraType.Scriptable
	cam.FieldOfView = fov or 52
	cam.CFrame = CFrame.lookAt(pos, look)
	return string.format("%.2f,%.2f,%.2f,%.2f,%.2f,%.2f", pos.X, pos.Y, pos.Z, look.X, look.Y, look.Z)
end

-- Subtle talking mouth cycle driven purely by t
function Core.talkingFace(t, seed)
	local idx = math.floor((t + (seed or 0)) / 0.12) % 4
	if idx == 0 then return "talk_a"
	elseif idx == 1 then return "talk_b"
	elseif idx == 2 then return "talk_c"
	else return "talk_a" end
end

-- Automatic gentle blink every ~3.4s
function Core.withBlink(faceName, t, seed)
	if faceName == "shocked" or faceName == "scared" or faceName == "shout" or faceName == "laugh" or faceName == "happy" or faceName == "cry" then
		return faceName
	end
	local cyc = (t + (seed or 0) * 1.7) % 3.6
	if cyc > 3.47 then
		return "blink"
	end
	return faceName
end

_G.ITT_Core = Core
return Core
