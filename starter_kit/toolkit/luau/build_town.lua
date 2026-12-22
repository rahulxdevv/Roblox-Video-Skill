-- build_town.lua: Idempotent builder for Town Square (Place 1) + Corner Cafe (Place 2)
-- Uses sanitized Creator Store kits in ServerStorage.ITT_Kits + real brick/cobble/wood materials.
-- Remember: never put `--` before `end` on the same line.

local Core = _G.ITT_Core or error("Load itt_core.lua first!")
local SS = game:GetService("ServerStorage")
local Kits = SS:WaitForChild("ITT_Kits")

local function clearFolder(name, parent)
	parent = parent or workspace
	local old = parent:FindFirstChild(name)
	if old then old:Destroy() end
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function part(parent, name, size, cf, color, mat, castShadow, collide)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = mat or Enum.Material.SmoothPlastic
	p.Anchored = true
	p.CanCollide = (collide ~= false)
	p.CastShadow = (castShadow ~= false)
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function makeSign(parent, name, cf, size, bgColor, textColor, text, pps, face)
	local board = part(parent, name, size, cf, bgColor, Enum.Material.SmoothPlastic, true, false)
	local sg = Instance.new("SurfaceGui")
	sg.Face = face or Enum.NormalId.Front
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = pps or 36
	sg.LightInfluence = 0
	sg.Parent = board
	local lbl = Instance.new("TextLabel")
	lbl.Size = UDim2.fromScale(1, 1)
	lbl.BackgroundTransparency = 1
	lbl.Text = text
	lbl.TextColor3 = textColor
	lbl.TextScaled = true
	lbl.Font = Enum.Font.GothamBlack
	lbl.Parent = sg
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0.06, 0)
	pad.PaddingRight = UDim.new(0.06, 0)
	pad.PaddingTop = UDim.new(0.08, 0)
	pad.PaddingBottom = UDim.new(0.08, 0)
	pad.Parent = lbl
	return board
end

-- Helper to scale + seat a kit Model with its bottom resting cleanly at targetY
local function placeKit(kitObj, parent, targetPos, rotYDeg, scale)
	local clone = kitObj:Clone()
	for _, d in ipairs(clone:GetDescendants()) do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
		end
	end
	if scale and math.abs(scale - 1) > 0.01 then
		pcall(function()
			clone:ScaleTo(scale)
		end)
	end
	local bbCF, bbSz = clone:GetBoundingBox()
	-- Compute pivot offset relative to bottom center of bounding box
	local pivot = clone:GetPivot()
	local bottomWorld = bbCF.Position - Vector3.new(0, bbSz.Y * 0.5, 0)
	local offset = pivot.Position - bottomWorld
	local rot = CFrame.Angles(0, math.rad(rotYDeg or 0), 0)
	clone:PivotTo(CFrame.new(targetPos + rot:VectorToWorldSpace(offset)) * rot)
	clone.Parent = parent
	return clone, bbSz
end

local function buildBrickFacade(parent, pos, width, height, depth, rotYDeg, brickCol, trimCol, awningCol, signText)
	local g = Instance.new("Model")
	g.Name = signText or "Building"
	local rot = CFrame.Angles(0, math.rad(rotYDeg or 0), 0)
	local base = CFrame.new(pos) * rot
	-- Main brick wall body
	part(g, "Body", Vector3.new(width, height, depth), base * CFrame.new(0, height * 0.5, 0), brickCol, Enum.Material.Brick)
	-- Stone cornice / roof trim
	part(g, "BaseTrim", Vector3.new(width + 0.6, 1.4, depth + 0.6), base * CFrame.new(0, 0.7, 0), trimCol, Enum.Material.Limestone)
	part(g, "MidTrim", Vector3.new(width + 0.6, 0.9, depth + 0.6), base * CFrame.new(0, 12.2, 0), trimCol, Enum.Material.Limestone)
	part(g, "Cornice", Vector3.new(width + 1.2, 1.3, depth + 1.2), base * CFrame.new(0, height + 0.2, 0), trimCol, Enum.Material.Limestone)
	-- Model the street-facing elevation in local coordinates, including the returns.
	local z = depth/2
	local function detail(name,x,y,d,w,h,t,color,mat)
		return part(g,name,Vector3.new(w,h,t),base*CFrame.new(x,y,z+d),color,mat or Enum.Material.SmoothPlastic,true,false)
	end
	local C = Color3.fromRGB
	local stone,ink,brass = C(243,237,217),C(32,54,77),C(217,161,63)
	local hall = signText=="TOWN HALL"
	detail("RoofShadow",0,height-.55,.55,width+1.5,.42,1.4,ink)
	detail("Coping",0,height+.91,-z,width+2,.38,depth+2,stone,Enum.Material.Limestone)
	for _,side in ipairs({-1,1}) do
		local sx = side*(width/2-.78)
		detail("Pier",sx,height/2,.27,1.15,height,.55,trimCol,Enum.Material.Limestone)
		detail("Capital",sx,height-1.1,.45,1.75,.76,.87,stone)
	end
	local function window(x,y,w,h,upper)
		detail("Casing",x,y,.21,w+.68,h+.65,.52,stone)
		detail("Recess",x,y,.49,w+.18,h+.18,.12,ink)
		detail("SkyGlass",x,y,.57,w,h,.1,upper and C(147,202,240) or C(70,126,157),Enum.Material.Glass)
		detail("Transom",x,y+h*.21,.65,w,.14,.16,stone)
		for k=1,(upper and 1 or 2) do
			detail("Mullion",x+(upper and 0 or (k-1.5)*w/3),y,.65,.14,h,.16,stone)
		end
		detail("Sill",x,y-h/2-.4,.53,w+1.2,.42,1.34,trimCol,Enum.Material.Limestone)
		detail("Lintel",x,y+h/2+.36,.47,w+1,.44,.9,stone)
	end
	detail("Entry",0,4.24,.21,5.8,8.48,.5,stone)
	detail("DoubleDoor",0,4,.51,5.12,8,.28,ink,Enum.Material.Wood)
	for _,s in ipairs({-1,1}) do
		detail("DoorPane",s*1.22,4.9,.69,2.02,5.4,.12,C(95,159,190),Enum.Material.Glass)
		detail("Handle",s*.32,3.45,.83,.12,1.18,.21,brass,Enum.Material.Metal)
		window(s*width*.293,5.12,width*.245,5.75,false)
		if hall then
			window(s*9,17.2,4.15,5.05,true)
			window(s*16.5,17.2,4.15,5.05,true)
			for _,cx in ipairs({4.2,19.5}) do
				detail("Portico",s*cx,4.8,1.65,1.4,9.6,1.45,stone,Enum.Material.Limestone)
				detail("Foot",s*cx,.78,1.65,2,1.56,2,trimCol)
				detail("Crown",s*cx,9.2,1.65,2,.78,2,trimCol)
			end
		else
			window(s*width*.29,17.1,4.4,4.85,true)
		end
	end
	if hall then
		detail("Canopy",0,9.9,1.42,width-1,.75,3.6,stone)
		detail("CanopyTrim",0,10.25,1.5,width-.6,.22,3.72,ink)
		local center=base*CFrame.new(0,17.52,z+.42)
		for i,col in ipairs({ink,brass,stone}) do
			local dia=7.55-(i-1)*.45
			local disk=part(g,"Dial",Vector3.new(.28,dia,dia),center*CFrame.new(0,0,.19*i)*CFrame.Angles(0,math.pi/2,0),col)
			disk.Shape=Enum.PartType.Cylinder
		end
		for i=0,11 do
			part(g,"Hour",Vector3.new(.17,i%3==0 and .64 or .38,.09),center*CFrame.Angles(0,0,-math.pi*i/6)*CFrame.new(0,2.83,.8),ink)
		end
		for _,hand in ipairs({{97.5,1.62},{90,2.48}}) do
			part(g,"Hand",Vector3.new(.2,hand[2],.11),center*CFrame.Angles(0,0,-math.rad(hand[1]))*CFrame.new(0,hand[2]/2,.92),ink)
		end
	else
		window(0,17.1,4.4,4.85,true)
		for i=0,10 do
			local sw=(width-2)/11
			local col=i%2==0 and awningCol or stone
			local x=(i-5)*sw
			detail("Awning",x,9.7,1.9,sw,.28,4.4,col,Enum.Material.Fabric).CFrame=base*CFrame.new(x,9.7,z+1.9)*CFrame.Angles(.28,0,0)
			detail("Valance",x,8.78,3.99,sw,.75,.15,col,Enum.Material.Fabric)
		end
	end
	detail("SignEdge",0,11.65,.62,16.45,2.49,.38,brass)
	makeSign(g,"Sign",base*CFrame.new(0,11.65,z+.86),Vector3.new(16,2.15,.22),ink,stone,signText,44,Enum.NormalId.Back)
	g.Parent = parent
	return g
end

local function buildPlanter(parent, pos)
	local m = Instance.new("Model")
	m.Name = "Planter"
	part(m, "Box", Vector3.new(4.4, 2.0, 4.4), CFrame.new(pos + Vector3.new(0, 1.0, 0)), Color3.fromRGB(148, 128, 112), Enum.Material.Limestone)
	part(m, "Rim", Vector3.new(4.9, 0.45, 4.9), CFrame.new(pos + Vector3.new(0, 2.1, 0)), Color3.fromRGB(205, 194, 178), Enum.Material.Limestone)
	local bush = part(m, "Bush", Vector3.new(3.6, 2.8, 3.6), CFrame.new(pos + Vector3.new(0, 3.1, 0)), Color3.fromRGB(76, 124, 62), Enum.Material.SmoothPlastic)
	bush.Shape = Enum.PartType.Ball
	local bush2 = part(m, "Bush2", Vector3.new(2.4, 2.2, 2.4), CFrame.new(pos + Vector3.new(1.0, 3.6, 0.6)), Color3.fromRGB(92, 142, 68), Enum.Material.SmoothPlastic)
	bush2.Shape = Enum.PartType.Ball
	m.Parent = parent
	return m
end

local function buildTown()
	-- Hide default Baseplate + SpawnLocation
	local bp = workspace:FindFirstChild("Baseplate")
	if bp then bp.Transparency = 1; bp.CanCollide = false end
	local sp = workspace:FindFirstChild("SpawnLocation")
	if sp then
		sp.Transparency=1
		sp.CanCollide=false
		sp.CastShadow=false
		for _,d in ipairs(sp:GetDescendants()) do
			if d:IsA("Decal") then d.Transparency=1 end
		end
	end
	local clouds=workspace.Terrain:FindFirstChild("ITT_Clouds") or Instance.new("Clouds")
	clouds.Name="ITT_Clouds"
	clouds.Cover=.633
	clouds.Density=.36
	clouds.Color=Color3.fromRGB(251,252,255)
	clouds.Parent=workspace.Terrain

	local world = clearFolder("ITT_World")
	local town = Instance.new("Folder"); town.Name = "TownSquare"; town.Parent = world
	local buildings = Instance.new("Folder"); buildings.Name = "Buildings"; buildings.Parent = town
	local props = Instance.new("Folder"); props.Name = "Props"; props.Parent = town
	local cafe = Instance.new("Folder"); cafe.Name = "CornerCafe"; cafe.Parent = world
	local cafeBuild = Instance.new("Folder"); cafeBuild.Name = "Buildings"; cafeBuild.Parent = cafe

	-- =========================================================================
	-- PLACE 1: TOWN SQUARE (centered around 0,0,0)
	-- =========================================================================
	-- Distant grass ground so no void ever peeks past buildings
	part(town, "GrassBase", Vector3.new(420, 1, 420), CFrame.new(0, -1.0, 0), Color3.fromRGB(112, 148, 86), Enum.Material.Grass, false, true)
	-- Clean airy sunlit sandstone/concrete plaza (way cleaner under characters than noisy cobblestone!)
	part(town, "PlazaCobble", Vector3.new(96, 0.8, 90), CFrame.new(0, -0.4, -25), Color3.fromRGB(174, 169, 168), Enum.Material.Concrete, false, true)
	-- Crisp subtle plaza walkway strips
	part(town, "WalkCenter", Vector3.new(12, 0.04, 72), CFrame.new(0, -0.006, -17), Color3.fromRGB(189, 181, 175), Enum.Material.Sandstone, false, true)
	-- Decorative sandstone apron around fountain
	local ring = part(town, "FountainPad", Vector3.new(0.1, 21, 21), CFrame.new(-11, -0.018, -19) * CFrame.Angles(0, 0, math.pi * 0.5), Color3.fromRGB(222, 212, 196), Enum.Material.Sandstone, false, true)
	ring.Shape = Enum.PartType.Cylinder
	-- Street road running East-West at Z = +20..38 (slightly lower at Y = -0.32)
	part(town, "Road", Vector3.new(260, 0.7, 18), CFrame.new(0, -0.68, 29), Color3.fromRGB(70, 74, 82), Enum.Material.Asphalt, false, true)
	part(town, "CurbNorth", Vector3.new(180, 0.65, 1.4), CFrame.new(0, -0.32, 19.6), Color3.fromRGB(204, 198, 190), Enum.Material.Concrete, false, true)
	part(town, "CurbSouth", Vector3.new(180, 0.65, 1.4), CFrame.new(0, -0.32, 38.4), Color3.fromRGB(204, 198, 190), Enum.Material.Concrete, false, true)
	part(town, "SouthWalk", Vector3.new(220, 0.8, 24), CFrame.new(0, -0.4, 51), Color3.fromRGB(206, 198, 186), Enum.Material.Concrete, false, true)
	-- Yellow road dashes
	for dx = -80, 80, 12 do
		part(town, "Dash", Vector3.new(6, 0.08, 0.55), CFrame.new(dx, -0.30, 29), Color3.fromRGB(224, 184, 66), Enum.Material.SmoothPlastic, false, false)
	end
	-- Crosswalk stripes right at X = 0
	for dz = 22, 36, 3.2 do
		part(town, "Crosswalk", Vector3.new(10, 0.08, 1.7), CFrame.new(0, -0.29, dz), Color3.fromRGB(226, 224, 216), Enum.Material.SmoothPlastic, false, false)
	end

	-- Creator Store Fountain centerpiece
	placeKit(Kits.Kit_Fountain, props, Vector3.new(-11, 0.035, -19), 0, 0.52)

	-- Background Town Buildings (warm brick, limestone, terracotta)
	buildBrickFacade(buildings, Vector3.new(19, 0, -69), 44, 22, 14, 0,
		Color3.fromRGB(158, 76, 66), Color3.fromRGB(218, 204, 182), Color3.fromRGB(54, 96, 124), "TOWN HALL")

	buildBrickFacade(buildings, Vector3.new(-38, 0, -46), 28, 24, 14, 18,
		Color3.fromRGB(172, 134, 96), Color3.fromRGB(222, 210, 190), Color3.fromRGB(168, 62, 54), "BAKERY")
	buildBrickFacade(buildings, Vector3.new(38, 0, -44), 28, 24, 14, -18,
		Color3.fromRGB(132, 92, 78), Color3.fromRGB(214, 202, 184), Color3.fromRGB(48, 118, 102), "CORNER CAFE")
	-- Side flanking facades so side shots never show empty horizon
	buildBrickFacade(buildings, Vector3.new(-52, 0, -10), 34, 22, 14, 90,
		Color3.fromRGB(144, 102, 84), Color3.fromRGB(212, 198, 178), Color3.fromRGB(84, 96, 128), "BOOKS & MAPS")
	buildBrickFacade(buildings, Vector3.new(52, 0, -8), 34, 22, 14, -90,
		Color3.fromRGB(166, 112, 82), Color3.fromRGB(220, 206, 182), Color3.fromRGB(196, 124, 46), "HONESTY CAFE")

	-- Complete the street behind the pedestrian passage.
	buildBrickFacade(buildings,Vector3.new(-25,0,-85),32,21,14,0,
		Color3.fromRGB(173,120,89),Color3.fromRGB(241,227,203),Color3.fromRGB(72,120,146),"MARKET")
	-- Crisp HONESTY ONLY notice board right in Town Square
	local postL = part(props, "NoticePostL", Vector3.new(0.55, 6.2, 0.55), CFrame.new(18.5, 3.1, -6), Color3.fromRGB(84, 58, 38), Enum.Material.Wood)
	local postR = part(props, "NoticePostR", Vector3.new(0.55, 6.2, 0.55), CFrame.new(25.5, 3.1, -6), Color3.fromRGB(84, 58, 38), Enum.Material.Wood)
	local nbFrame = part(props, "NoticeFrame", Vector3.new(8.2, 5.2, 0.55), CFrame.new(22, 5.2, -6), Color3.fromRGB(92, 62, 40), Enum.Material.Wood)
	makeSign(props, "NoticeBoard", CFrame.new(22, 5.2, -5.68), Vector3.new(7.4, 4.4, 0.16), Color3.fromRGB(238, 228, 206), Color3.fromRGB(162, 42, 38), "HONESTY ONLY\n1 LIE = 1 HIT", 36, Enum.NormalId.Back)

	-- Mayor Vance's CRUSHED SEDAN + GRAND PIANO dramatically ON TOP of its roof
	local carGroup = Instance.new("Model"); carGroup.Name = "CrushedCar"; carGroup.Parent = props
    local crush = _G.ITT_Props.sedan(carGroup)
    local piano = placeKit(Kits.Kit_Piano, carGroup, Vector3.new(-21.85, 3.94, 27.65), -22, .42)
    local pianoHome = piano:GetPivot()
    piano:PivotTo(pianoHome+Vector3.new(0,90,0))
	-- Lamp & Bench pairs placed cleanly on the plaza flanks (clear of camera sightlines!)
	placeKit(Kits.Kit_LampBench, props, Vector3.new(-18, 0.0, -4), 35, 0.92)
	placeKit(Kits.Kit_LampBench, props, Vector3.new(33, 0.0, -3), -145, 0.92)
	placeKit(Kits.Kit_LampBench, props, Vector3.new(-26, 0.0, -24), 55, 0.92)
	placeKit(Kits.Kit_LampBench, props, Vector3.new(26, 0.0, -24), -55, 0.92)

	-- Planters framing the plaza
	buildPlanter(props, Vector3.new(-11, 0, -3))
	buildPlanter(props, Vector3.new(11, 0, -15))
	buildPlanter(props, Vector3.new(-22, 0, -34))
	buildPlanter(props, Vector3.new(22, 0, -34))
	buildPlanter(props, Vector3.new(-29, 0, 13))
	buildPlanter(props, Vector3.new(31, 0, 14))

	-- Layered shade trees. Keep a clean central lane from the street to the hall.
	local C, V = Color3.fromRGB, Vector3.new
	local function tree(x,z,s,turn,autumn)
		local m=Instance.new("Model")
		m.Name="StreetMaple"
		local base=CFrame.new(x,0,z)*CFrame.Angles(0,turn,0)
		local function branch(a,b,r)
			local p=part(m,"Branch",V(r,r,(b-a).Magnitude)*s,base*CFrame.lookAt((a+b)*s/2,b*s),C(102,70,48),Enum.Material.Wood,false,false)
			p.CanQuery=false
		end
		branch(V(0,0,0),V(0,9,0),1.28)
		for _,side in ipairs({-1,1}) do branch(V(0,5,0),V(3.8*side,10,1),.76) end
		-- Six-sided, tapered foliage with a broad lower tier and an offset crown.
		local function crown(offset,r,h,color)
			local center=base*CFrame.new(offset*s)
			local function tri(a,b,c)
				if (a-c).Magnitude > (a-b).Magnitude then b,c=c,b end
				if (b-c).Magnitude > (a-b).Magnitude then a,c=c,a end
				local dir=(b-a).Unit
				local mid=a+dir*(c-a):Dot(dir)
				for _,edge in ipairs({a,b}) do
					local len=(edge-mid).Magnitude
					if len>.009 then
						local up,back=(c-mid).Unit,(mid-edge).Unit
						local p=Instance.new("WedgePart")
						p.Anchored=true
						p.CanCollide=false
						p.CanQuery=false
						p.CastShadow=false
						p.Name="Canopy"
						p.Size=V(.035,(c-mid).Magnitude*s,len*s+.008)
						p.CFrame=center*CFrame.fromMatrix((c+edge)*s/2,up:Cross(back),up,back)
						p.Color=color
						p.Material=Enum.Material.Grass
						p.Parent=m
					end
				end
			end
			local function ring(k,y,scale)
				local a=math.pi*k/3
				return V(math.sin(a)*r*scale,y*h,math.cos(a)*r*scale)
			end
			for k=0,5 do
				local a,b=ring(k,0,1),ring(k+1,0,1)
				local d,e=ring(k,.76,.65),ring(k+1,.76,.65)
				tri(a,b,d)
				tri(d,b,e)
				tri(d,e,V(0,1.04*h,0))
				tri(a,b,V(0,-.26*h,0))
			end
		end
		local colors=autumn and {C(142,64,29),C(180,78,28),C(201,100,35)} or {C(45,99,54),C(86,134,47),C(109,153,50)}
		branch(V(0,5,0),V(1.1,13.4,0),.88)
		crown(V(3.6,9.2,.1),4.64,6.6,colors[1])
		crown(V(-3.26,9.8,1.24),4.58,6.15,colors[2])
		crown(V(.78,13.6,0),5.6,6.4,colors[3])
		part(m,"TreeWell",V(5.4,.24,5.4)*s,base,C(189,178,159),Enum.Material.Limestone,false)
		part(m,"Soil",V(4.6,.28,4.6)*s,base,C(94,74,52),Enum.Material.Ground,false)
		m.Parent=props
	end
	for i,v in ipairs({{-19,-46,.86},{-9,-43,.81},{1,-53,.74},{20,-48,.84},{47,-32,.82},{-34,-12,1.0},{40,2,.68},{-36,1,.91},{45,15,.72}}) do
		tree(v[1],v[2],v[3],i*1.7,i==2 or i==5 or i==8)
	end
    -- Separate story locations, each in its own local +Z-facing frame.
    for _,site in ipairs({
        {"SUNRISE INN",-145,10,0,C(236,176,108),C(47,118,113)},
        {"WESTBRIDGE HIGH",-145,107,180,C(152,60,50),C(55,70,127)}
    }) do
        local label,x,z,angle,wall,accent=table.unpack(site)
        local stage=Instance.new("Model")
        stage.Name=label
        stage.Parent=buildings
        local school=angle==180
        local base=CFrame.new(x,0,z)*CFrame.Angles(0,math.rad(angle),0)
        local function block(n,x0,y,z0,w,h,d,c,mat)
            return part(stage,n,V(w,h,d),base*CFrame.new(x0,y,z0),c,mat or Enum.Material.SmoothPlastic,true,false)
        end
        block("Court",0,-.34,0,104,.68,82,C(199,186,168),school and Enum.Material.Concrete or Enum.Material.Cobblestone)
        for k=-6,6 do
            block("PaverJoint",k*6,.002,0,.034,.007,38,C(143,141,136))
            block("CrossJoint",0,.003,k*5+2,75,.007,.036,C(147,142,138))
        end
        local function pos(dx,dz) return base:PointToWorldSpace(V(dx,0,dz)) end
        buildBrickFacade(stage,pos(0,-20),38,school and 23 or 17,14,angle,wall,C(238,222,192),accent,label)
        if not school then
            for j=-8,8 do
                block("Portico",j*.93,7.45,-10.35,.93,.27,5.1,j%2==0 and accent or C(250,229,186))
                block("Scallop",j*.93,7.04,-7.87,.93,.71,.18,j%2==0 and accent or C(250,229,186))
            end
            for _,side in ipairs({-1,1}) do
                block("Post",side*7.55,3.55,-8,.32,7.1,.32,C(110,70,36))
            end
        end
        for _,side in ipairs({-1,1}) do
            local loc=pos(13*side,-8)
            tree(loc.X,loc.Z,side==1 and .82 or .99,side*2.37,side==-1 and school)
            buildBrickFacade(stage,pos(32*side,-24),25,26,15,angle,school and wall or C(177,125,94),
                C(221,211,189),accent,school and (side==1 and "LIBRARY" or "GYM") or (side==1 and "BOOKS" or "BAKERY"))
            block("Bed",side*10,.47,-6,6,.94,2,C(169,147,122),Enum.Material.Limestone)
            block("Shrubs",side*10,1.29,-6,5.74,.88,1.73,C(73,129,58),Enum.Material.Grass)
            if school then
                block("Banner",side*9,7,-11.65,2.48,7,.18,accent)
                for _,h in ipairs({4.1,4.5,9.8}) do block("Gold",side*9,h,-11.54,2.49,.19,.08,C(254,194,67)) end
                makeSign(stage,"Class",base*CFrame.new(side*9,7,-11.5),V(2.28,2.4,.12),accent,C(248,235,206),"W",53,Enum.NormalId.Back)
                for i=0,3 do
                    if side==1 then block("Step",0,.15+i*.23,-8-i*1.12,13,.3+i*.46,1.14,C(176,178,180),Enum.Material.Concrete) end
                end
            else
                for i=0,7 do
                    block("Canopy",side*(4.64+i*.89),6.25,-11.08,.89,.3,3.7,i%2==0 and accent or C(255,239,194))
                    block("Valance",side*(4.64+i*.89),5.95,-9.32,.89,.56,.16,i%2==0 and accent or C(255,239,194))
                end
                placeKit(Kits.Kit_LampBench,stage,pos(side*8.7,-3.7),angle-side*15,.68)
            end
        end
    end
	-- The south side of the square opens onto a boulevard and park.
	local street=Instance.new("Model")
	street.Name="Boulevard"
	street.Parent=buildings
	local function block(name,x,y,z,w,h,d,col,mat,shadow)
		return part(street,name,V(w,h,d),CFrame.new(x,y,z),col,mat or Enum.Material.SmoothPlastic,shadow==true,false)
	end
	local concrete,metal=C(182,177,163),C(76,85,91)
	local function hedge(x,z,length)
		block("Bed",x,.49,z,length,.98,3.25,concrete,Enum.Material.Concrete,true)
		block("Hedge",x,1.67,z,length-.45,1.7,2.85,C(54,102,49),Enum.Material.Grass,true)
	end
	for _,x in ipairs({-40,-13,14,41,68}) do
		hedge(x,54,17)
		block("Lawn",x,.035,59,26.95,.08,8,C(83,132,61),Enum.Material.Grass)
	end
	hedge(-34,-31,9)
	hedge(17,-29,11)
	hedge(-26,6,12)
	hedge(39,9,9)
	for i,x in ipairs({-66,-49,-28,0,37,56,73}) do tree(x,59,1.02+(i%3)*.21,i*1.2,i%3==2) end
	for _,x in ipairs({-61,-33,-6,40,62}) do
		block("SignalPole",x,8,41,.25,16,.25,metal,Enum.Material.Metal,true)
		block("Arm",x,15.98,38.25,.26,.26,5.66,metal,Enum.Material.Metal)
		block("Lantern",x,15.74,35.5,1.3,.42,2.65,C(52,62,71))
		block("Diffuser",x,15.48,35.5,1.06,.11,2.46,C(247,246,215))
	end
	for j=-4,4 do
		local x=8+j*.97
		block("Crossing",x,-.292,29,.59,.036,16.6,C(220,217,202))
	end
	for _,z in ipairs({21.2,36.9}) do block("Lane",0,-.30,z,218,.025,.15,C(219,215,206)) end
	for x=-88,88,6 do
		block("Joint",x,.007,46,.042,.014,13.8,C(132,133,134))
	end
	for _,z in ipairs({43,48}) do block("Joint",0,.006,z,210,.014,.045,C(132,133,134)) end
	-- A few distant blocks with alternating window ribbons and shaded storefronts.
	for i,site in ipairs({{-95,106,42,36},{-49,110,77,28},{-13,126,58,30},{30,120,92,29},{70,108,65,33},{105,126,45,28},{-72,-110,60,31},{-27,-128,51,25},{50,-120,48,36},{99,-82,60,36}}) do
		local x,z,h,w=table.unpack(site)
		local col=i%2==0 and C(114,152,179) or C(106,133,155)
		block("Office",x,h/2,z,w,h,25,col)
		for y=4,h-1,5 do block("Spandrel",x,y,z,w+.44,.9,25.5,C(188,202,209)) end
		for _,side in ipairs({-1,1}) do block("Core",x+side*w*.47,h/2,z,1.8,h+1,26,C(212,213,204)) end
		block("Roof",x,h,z,w+1,1.2,26,concrete)
	end
	for i,x in ipairs({-75,-38,12,53,90}) do
		local h=12+(i%3)*4
		block("Arcade",x,h/2,80,33,h,19,i%2==0 and C(179,136,96) or C(220,217,204),Enum.Material.Concrete,true)
		block("Glazing",x,5.1,70.38,31,9,.5,C(59,94,111),Enum.Material.Glass)
		for j=-3,3 do block("Frame",x+j*4.9,5.1,70.06,.22,9.2,.33,metal) end
		block("Brow",x,10.45,69.5,34,1.28,4.35,C(53,62,77),Enum.Material.Metal,true)
		if h>15 then block("Clerestory",x,h-2.9,70.31,30,3.7,.42,C(108,162,196),Enum.Material.Glass) end
	end

	-- Restrained paving joints bordering the clear foreground.
	for z=-52,18,7 do
		part(town,"Joint",V(94,.012,.048),CFrame.new(0,.003,z),C(155,151,151),Enum.Material.Concrete,false,false)
	end
	for _,x in ipairs({-28,-21,-14,-6,6,14,21,28}) do
		part(town,"Joint",V(.056,.012,74),CFrame.new(x,.004,-18),C(155,151,151),Enum.Material.Concrete,false,false)
	end

	-- Add gentle warm afternoon lamp glow (Shadows = false for fast capture)
	for _, lpos in ipairs({ Vector3.new(-18, 12, -4), Vector3.new(33, 12, -3) }) do
		local bulb = part(props, "LampBulb", Vector3.new(0.8, 0.8, 0.8), CFrame.new(lpos), Color3.fromRGB(255, 226, 168), Enum.Material.Neon, false, false)
		bulb.Transparency = 1
		local pl = Instance.new("PointLight")
		pl.Color = Color3.fromRGB(255, 220, 165)
		pl.Brightness = 0.85
		pl.Range = 22
		pl.Shadows = false
		pl.Parent = bulb
	end

	-- =========================================================================
	-- PLACE 2: CORNER CAFE INTERIOR (open fourth wall facing +Z, at X=+180, Z=0)
	-- =========================================================================
	local cx, cz = 180, 0
	part(cafeBuild, "CafeFloor", Vector3.new(44, 0.8, 38), CFrame.new(cx, -0.4, cz + 4), Color3.fromRGB(138, 96, 62), Enum.Material.WoodPlanks, false, true)
	-- Floor apron beyond open fourth wall so wide shots never show void
	part(cafeBuild, "CafeApron", Vector3.new(70, 0.8, 28), CFrame.new(cx, -0.42, cz + 36), Color3.fromRGB(156, 144, 128), Enum.Material.Cobblestone, false, true)
	-- Back wall (brick) + Side walls (warm plaster)
	part(cafeBuild, "BackWall", Vector3.new(44, 18, 1.4), CFrame.new(cx, 9, cz - 14), Color3.fromRGB(168, 98, 76), Enum.Material.Brick)
	part(cafeBuild, "LeftWall", Vector3.new(1.4, 18, 36), CFrame.new(cx - 21.5, 9, cz + 4), Color3.fromRGB(228, 214, 192), Enum.Material.Plaster)
	part(cafeBuild, "RightWall", Vector3.new(1.4, 18, 36), CFrame.new(cx + 21.5, 9, cz + 4), Color3.fromRGB(228, 214, 192), Enum.Material.Plaster)
	part(cafeBuild, "Ceiling", Vector3.new(44, 1.2, 36), CFrame.new(cx, 18.2, cz + 4), Color3.fromRGB(96, 72, 54), Enum.Material.Wood)
	-- Big warm window on left wall with afternoon sky blocker
	part(cafeBuild, "WindowGlow", Vector3.new(0.4, 8.5, 16), CFrame.new(cx - 20.6, 8.2, cz + 2), Color3.fromRGB(255, 232, 186), Enum.Material.Neon, false, false)
	part(cafeBuild, "WinMullionV", Vector3.new(0.6, 9, 0.6), CFrame.new(cx - 20.5, 8.2, cz + 2), Color3.fromRGB(82, 56, 38), Enum.Material.Wood, false, false)
	part(cafeBuild, "WinMullionH", Vector3.new(0.6, 0.6, 16.6), CFrame.new(cx - 20.5, 8.2, cz + 2), Color3.fromRGB(82, 56, 38), Enum.Material.Wood, false, false)
	-- HONESTY ONLY giant framed sign on back brick wall
	part(cafe, "CafeSignFrame", Vector3.new(18.8, 5.2, 0.6), CFrame.new(cx, 12.2, cz - 13.0), Color3.fromRGB(76, 52, 34), Enum.Material.Wood)
	makeSign(cafe, "HonestySign", CFrame.new(cx, 12.2, cz - 12.6), Vector3.new(17.6, 4.2, 0.2),
		Color3.fromRGB(242, 232, 208), Color3.fromRGB(168, 42, 38), "HONESTY ONLY CAFE", 36, Enum.NormalId.Back)
	-- Service counter
	part(cafe, "Counter", Vector3.new(26, 3.8, 3.6), CFrame.new(cx, 1.9, cz - 8.5), Color3.fromRGB(112, 74, 46), Enum.Material.Wood)
	part(cafe, "CounterTop", Vector3.new(26.6, 0.45, 4.2), CFrame.new(cx, 4.0, cz - 8.5), Color3.fromRGB(224, 214, 198), Enum.Material.Marble)
	-- Hero wooden booth table (center stage at cx, 0, cz+1)
	part(cafe, "TableTop", Vector3.new(8.2, 0.45, 4.4), CFrame.new(cx, 2.8, cz + 1), Color3.fromRGB(132, 86, 52), Enum.Material.WoodPlanks)
	part(cafe, "TableLeg", Vector3.new(1.0, 2.8, 1.0), CFrame.new(cx - 2.6, 1.4, cz + 1), Color3.fromRGB(58, 42, 32), Enum.Material.Metal)
	part(cafe, "TableLeg2", Vector3.new(1.0, 2.8, 1.0), CFrame.new(cx + 2.6, 1.4, cz + 1), Color3.fromRGB(58, 42, 32), Enum.Material.Metal)
	-- Burnt toast plate on Leo's side + clean plate on Maya's side
	local plateL = part(cafe, "PlateLeo", Vector3.new(0.22, 1.6, 1.6), CFrame.new(cx - 1.9, 3.12, cz + 1) * CFrame.Angles(0, 0, math.pi * 0.5), Color3.fromRGB(242, 238, 230), Enum.Material.SmoothPlastic)
	plateL.Shape = Enum.PartType.Cylinder
	part(cafe, "BurntToast", Vector3.new(0.95, 0.32, 0.95), CFrame.new(cx - 1.9, 3.35, cz + 1) * CFrame.Angles(0, 0.3, 0), Color3.fromRGB(52, 34, 26), Enum.Material.Slate)
	local plateM = part(cafe, "PlateMaya", Vector3.new(0.22, 1.6, 1.6), CFrame.new(cx + 1.9, 3.12, cz + 1) * CFrame.Angles(0, 0, math.pi * 0.5), Color3.fromRGB(242, 238, 230), Enum.Material.SmoothPlastic)
	plateM.Shape = Enum.PartType.Cylinder
	-- Cafe wooden chairs / benches + coffee mugs + espresso counter dressing
	for _, bx in ipairs({ cx - 3.6, cx + 3.6 }) do
		part(cafe, "BenchSeat", Vector3.new(2.0, 0.35, 3.4), CFrame.new(cx + (bx - cx) * 1.15, 1.5, cz + 1), Color3.fromRGB(108, 68, 44), Enum.Material.WoodPlanks)
		part(cafe, "BenchBack", Vector3.new(0.35, 2.6, 3.4), CFrame.new(cx + (bx - cx) * 1.38, 2.8, cz + 1), Color3.fromRGB(108, 68, 44), Enum.Material.WoodPlanks)
	end
	part(cafe, "EspressoMachine", Vector3.new(3.2, 2.2, 2.0), CFrame.new(cx - 7.5, 5.2, cz - 8.5), Color3.fromRGB(178, 182, 188), Enum.Material.Metal)
	part(cafe, "PastryCase", Vector3.new(6.2, 1.9, 2.2), CFrame.new(cx + 6.5, 5.1, cz - 8.5), Color3.fromRGB(224, 238, 246), Enum.Material.Glass, false)
	part(cafe, "PastryBase", Vector3.new(6.0, 0.5, 2.0), CFrame.new(cx + 6.5, 4.4, cz - 8.5), Color3.fromRGB(196, 152, 92), Enum.Material.Wood)
	-- Mugs + napkin holder on table
	local mugL = part(cafe, "MugLeo", Vector3.new(0.55, 0.45, 0.45), CFrame.new(cx - 1.1, 3.3, cz + 2.0) * CFrame.Angles(0, 0, math.pi * 0.5), Color3.fromRGB(58, 118, 186), Enum.Material.SmoothPlastic)
	mugL.Shape = Enum.PartType.Cylinder
	local mugM = part(cafe, "MugMaya", Vector3.new(0.55, 0.45, 0.45), CFrame.new(cx + 1.1, 3.3, cz + 2.0) * CFrame.Angles(0, 0, math.pi * 0.5), Color3.fromRGB(238, 198, 68), Enum.Material.SmoothPlastic)
	mugM.Shape = Enum.PartType.Cylinder
	part(cafe, "PlantPot", Vector3.new(1.6, 1.8, 1.6), CFrame.new(cx - 16, 0.9, cz - 9), Color3.fromRGB(168, 96, 68), Enum.Material.Slate)
	local pBush = part(cafe, "CafePlant", Vector3.new(2.4, 2.8, 2.4), CFrame.new(cx - 16, 2.9, cz - 9), Color3.fromRGB(72, 128, 64), Enum.Material.SmoothPlastic)
	pBush.Shape = Enum.PartType.Ball
	part(cafe, "PlantPotR", Vector3.new(1.6, 1.8, 1.6), CFrame.new(cx + 16, 0.9, cz - 9), Color3.fromRGB(168, 96, 68), Enum.Material.Slate)
	local pBushR = part(cafe, "CafePlantR", Vector3.new(2.4, 2.8, 2.4), CFrame.new(cx + 16, 2.9, cz - 9), Color3.fromRGB(72, 128, 64), Enum.Material.SmoothPlastic)
	pBushR.Shape = Enum.PartType.Ball
	-- Back bar and booth use the same teal as the exterior awning.
	local teal,almond,espresso=C(34,109,103),C(246,233,202),C(61,39,33)
	local function bar(name,x,y,z,w,h,d,color,material)
		return part(cafe,name,V(w,h,d),CFrame.new(cx+x,y,z),color,material,false,false)
	end
	cafe.Counter.Color=teal
	for x=-12,12,1.5 do
		bar("Flute",x,1.94,-6.62,.12,3.5,.15,C(60,144,128))
	end
	bar("Kick",0,.25,-6.55,26,.46,.25,espresso)
	bar("BrassRail",0,3.55,-6.59,26,.12,.2,C(203,147,65),Enum.Material.Metal)
	bar("CupShelf",0,6.36,-12.51,12,.28,1.45,espresso,Enum.Material.Wood)
	for i=-4,4 do
		local x=i*1.17
		local mug=bar("Cup",x,6.93,-12.39,.86,.72,.72,i%2==0 and almond or teal)
		mug.Shape=Enum.PartType.Cylinder
		mug.CFrame*=CFrame.Angles(0,0,math.pi/2)
		bar("Handle",x+.39,6.94,-12.4,.22,.42,.15,mug.Color)
	end
	for _,side in ipairs({-1,1}) do
		local x=side*6.8
		bar("Pot",x,4.75,-7.55,1.08,1.07,1.08,C(188,92,55),Enum.Material.Slate)
		for i=-2,2 do
			local leaf=bar("Leaf",x+i*.31,5.86-math.abs(i)*.1,-7.55, .53,1.65,.54,C(61+i*8,134+i*7,71))
			leaf.Shape=Enum.PartType.Ball
			leaf.CFrame*=CFrame.Angles(0,0,-.42*i)
		end
		bar("BoothBase",side*4.67,.73,1,1.68,1.46,3.45,espresso,Enum.Material.Wood)
		bar("Cushion",side*4.36,1.8,1,1.94,.35,3.46,teal,Enum.Material.Fabric)
		bar("Backrest",side*4.87,3,1,.53,2.38,3.46,teal,Enum.Material.Fabric)
		bar("Piping",side*4.87,4.21,1,.55,.1,3.48,almond)
		bar("CupHandle",side*1.36,3.31,2,.19,.29,.1,side<0 and C(58,118,186) or C(238,198,68))
		local coffee=bar("Coffee",side*1.1,3.58,2,.025,.36,.36,espresso)
		coffee.Shape=Enum.PartType.Cylinder
		coffee.CFrame*=CFrame.Angles(0,0,math.pi/2)
	end
	cafe.EspressoMachine.CFrame+=V(-2,0,0)
	bar("EspressoPanel",-9.5,5.4,-7.47,2.8,.95,.13,espresso)
	for i=0,2 do bar("Switch",-10.3+i*.78,5.4,-7.35,.24,.24,.14,almond) end
	cafe.PastryCase.CFrame+=V(3,0,0)
	cafe.PastryCase.Transparency=.72
	cafe.PastryBase.CFrame+=V(3,0,0)
	for i=0,4 do
		bar("Bun",7.9+.98*i,4.94,-8.21,.93,.66,1.1,C(209,125,47),Enum.Material.Sand).Shape=Enum.PartType.Ball
	end
	for _, px in ipairs({ cx - 6.6, cx + 6.6 }) do
		part(cafe, "Cord", Vector3.new(0.18, 4.5, 0.18), CFrame.new(px, 15.8, cz + 1), Color3.fromRGB(36, 36, 40), Enum.Material.Metal, false, false)
		local shade = part(cafe, "LampShade", Vector3.new(1.25, 1.6, 1.6), CFrame.new(px, 13.2, cz + 1), Color3.fromRGB(245, 206, 132), Enum.Material.Neon, false, false)
		shade.Shape=Enum.PartType.Cylinder
		shade.CFrame*=CFrame.Angles(0,0,math.pi/2)
		local cap=bar("Shade",px-cx,13.67,1,.93,2.05,2.05,teal,Enum.Material.Metal)
		cap.Shape=Enum.PartType.Cylinder
		cap.CFrame*=CFrame.Angles(0,0,math.pi/2)
		local pl = Instance.new("PointLight")
		pl.Color = Color3.fromRGB(255, 214, 150)
		pl.Brightness = 0.53
		pl.Range = 24
		pl.Shadows = false
		pl.Parent = shade
	end

	-- =========================================================================
	-- CAST (R6 + Real Roblox Catalog Mesh Hair, Hats, Shirts & Pants + 1024px itt_faces!)
	-- =========================================================================
	local castFolder = clearFolder("ITT_Cast")
	local castSpecs = {
		{
			id = "leo", female = false, defaultFace = "smile",
			skin = Color3.fromRGB(240, 190, 150),
			torso = Color3.fromRGB(46, 102, 186),
			arm = Color3.fromRGB(240, 190, 150),
			leg = Color3.fromRGB(44, 52, 68),
			hairAccessory = "80252193816373", hairLiftY = 0.055,
			neckAccessory = "124442197389942",
			backAccessory = "139475892133668",
			shirtId = 9507602537,
			pantsId = 5297574760,
			bracelet = Color3.fromRGB(214, 224, 236),
		},
		{
			id = "maya", female = true, defaultFace = "happy",
			skin = Color3.fromRGB(228, 184, 138),
			torso = Color3.fromRGB(240, 236, 222),
			arm = Color3.fromRGB(228, 184, 138),
			leg = Color3.fromRGB(52, 56, 70),
			hairAccessory = "138055511769905",
			hatAccessory = "17560860312",
			neckAccessory = "83357337606300",
			shirtId = 125466586164277,
			pantsId = 129751741938237,
			bracelet = Color3.fromRGB(214, 224, 236),
		},
		{
			id = "mayor", female = false, defaultFace = "smug",
			skin = Color3.fromRGB(238, 194, 158),
			torso = Color3.fromRGB(48, 50, 74),
			arm = Color3.fromRGB(48, 50, 74),
			leg = Color3.fromRGB(34, 36, 48),
			hatAccessory = "70438438241040",
			hairAccessory = "138711048086095",
			shirtId = 11996637526,
			pantsId = 15464063392,
		},
		{
			id = "officer", female = false, defaultFace = "determined",
			skin = Color3.fromRGB(196, 146, 108),
			torso = Color3.fromRGB(36, 58, 98),
			arm = Color3.fromRGB(36, 58, 98),
			leg = Color3.fromRGB(26, 36, 62),
			hatAccessory = "4376938259",
			shirtId = 17140163501,
			pantsId = 4944607821,
		},
		-- Background Townspeople (detailed realistic classic shirts + cosmetics!)
		{
			id = "town1", female = false, defaultFace = "neutral",
			skin = Color3.fromRGB(236, 196, 156),
			arm = Color3.fromRGB(236, 196, 156), torso = Color3.fromRGB(240, 236, 222), leg = Color3.fromRGB(62, 66, 74),
			hairAccessory = "104665559818956",
			backAccessory = "71933546021443",
			shirtId = 94955904907714,
			pantsId = 84240518199510,
		},
		{
			id = "town2", female = true, defaultFace = "smile",
			skin = Color3.fromRGB(214, 168, 128),
			arm = Color3.fromRGB(214, 168, 128), torso = Color3.fromRGB(240, 236, 222), leg = Color3.fromRGB(68, 72, 82),
			hairAccessory = "138791094905112",
			backAccessory = "79394744768859",
			shirtId = 12782060088,
			pantsId = 129751741938237,
		},
		{
			id = "town3", female = false, defaultFace = "bored",
			skin = Color3.fromRGB(182, 134, 98),
			arm = Color3.fromRGB(182, 134, 98), torso = Color3.fromRGB(142, 128, 106), leg = Color3.fromRGB(58, 60, 68),
			hairAccessory = "80554973119970",
			shirtId = 138433393865096,
			pantsId = 16720404009,
		},
		{
			id = "town4", female = false, defaultFace = "neutral",
			skin = Color3.fromRGB(244, 208, 174),
			arm = Color3.fromRGB(244, 208, 174), torso = Color3.fromRGB(108, 124, 142), leg = Color3.fromRGB(56, 62, 74),
			hairAccessory = "125921004054119", hairLiftY = 0.11,
			neckAccessory = "99283763165058",
			shirtId = 138976582758695,
			pantsId = 121406849891424,
		},
		{
			id = "town5", female = false, defaultFace = "surprised",
			skin = Color3.fromRGB(228, 186, 148),
			arm = Color3.fromRGB(228, 186, 148), torso = Color3.fromRGB(152, 116, 86), leg = Color3.fromRGB(60, 58, 62),
			hatAccessory = "1028606",
			hairAccessory = "12661217831",
			backAccessory = "13863526477",
			shirtId = 86155628359750,
			pantsId = 11317862822,
		},
		{
			id = "town6", female = true, defaultFace = "smile",
			skin = Color3.fromRGB(164, 118, 86),
			arm = Color3.fromRGB(164, 118, 86), torso = Color3.fromRGB(240, 236, 222), leg = Color3.fromRGB(52, 54, 64),
			hairAccessory = "129461047168417",
			shirtId = 964523348,
			pantsId = 92804777089848,
		},
	}

	local cast = {}
	for _, spec in ipairs(castSpecs) do
		cast[spec.id] = Core.buildR6(spec, castFolder)
	end
	Core.preloadFaces(cast)

	-- =========================================================================
	-- STORY FX PROPS (opaque, flicker-free!)
	-- =========================================================================
	local fx = clearFolder("ITT_FX")

	-- Local pivot is the grip. Each sector is two right triangles sharing the ridge.
	local umb = Instance.new("Model")
	umb.Name="YellowUmbrella"
	local origin=CFrame.new(0,-100,0)
	local function stick(name,a,b,r,col)
		local p=part(umb,name,V((a-b).Magnitude,r,r),origin*CFrame.lookAt((a+b)/2,b)*CFrame.Angles(0,math.pi/2,0),col,Enum.Material.SmoothPlastic,false,false)
		p.Shape=Enum.PartType.Cylinder
		return p
	end
	local wood=C(106,62,36)
	local shaft=stick("Shaft",V(0,-.38,0),V(0,4.48,0),.115,wood)
	shaft.PivotOffset=shaft.CFrame:ToObjectSpace(origin)
	umb.PrimaryPart=shaft
	stick("Grip",V(0,-.58,0),V(0,.16,0),.23,wood)
	stick("Hook",V(0,-.58,0),V(.32,-.58,0),.205,wood)
	stick("Tip",V(0,4.33,0),V(0,4.75,0),.17,C(187,121,32))
	local apex=V(0,4.42,0)
	local function rim(i)
		local a=i*math.pi/6
		return V(2.44*math.cos(a),i%12==9 and 3.79 or 3.58,2.44*math.sin(a))
	end
	local function panel(a,b,top,col)
		local along=(b-a).Unit
		local mid=a+along*(top-a):Dot(along)
		for _,edge in ipairs({a,b}) do
			local up=(top-mid).Unit
			local back=(mid-edge).Unit
			local p=Instance.new("WedgePart")
			p.Name="Silk"
			p.Anchored=true
			p.CanCollide=false
			p.CastShadow=false
			p.Size=V(.043,(top-mid).Magnitude,(edge-mid).Magnitude+.009)
			p.CFrame=origin*CFrame.fromMatrix((top+edge)/2,up:Cross(back),up,back)
			p.Color=col
			p.Material=Enum.Material.Fabric
			p.Parent=umb
		end
	end
	for i=0,11 do
		local a,b=rim(i),rim(i+1)
		panel(a,b,apex,i%2==0 and C(255,199,30) or C(249,178,14))
		stick("Rib",apex-V(0,.042,0),a,.045,C(175,110,22))
		stick("Hem",a,b,.083,C(245,147,15))
		stick("Brace",V(0,3.18,0),apex:Lerp(a,.52),.036,wood)
	end
	umb.Parent=fx

    -- The only cloud layer is the sky. The small drop enters from above the shot.
    local drop=Instance.new("Model")
    drop.Name="Raindrop"
    drop.WorldPivot=CFrame.new()
    drop.Parent=fx
    for i=0,6 do
        local r=.42*(1-i*.138)
        local p=part(drop,"Water",Vector3.new(r,r,r),CFrame.new(0,i*.114,0),
            Color3.fromRGB(64+13*i,161+9*i,234),Enum.Material.Glass,false,false)
        p.Shape=Enum.PartType.Ball
    end
    drop:PivotTo(CFrame.new(0,-120,0))
    local pie,cream=_G.ITT_Props.food(fx)
    local debris=Instance.new("Model")
    debris.Name="Wreckage"
    debris.Parent=fx
    local fragments={}
    for i=1,24 do
        local col=({Color3.fromRGB(154,201,215),Color3.fromRGB(182,24,36),Color3.fromRGB(50,57,69),Color3.fromRGB(241,234,213)})[1+i%4]
        local p=part(debris,"Fragment"..i,Vector3.new(.08+.052*(i%3),.058,.25+.09*(i%4)),CFrame.new(0,-120,0),col,Enum.Material.Metal,false,false)
        p.Shape=Enum.PartType.Wedge
        table.insert(fragments,p)
    end
	-- Wooden Bucket / Water Bucket
	local bucket = part(fx, "WoodenBucket", Vector3.new(2.2, 2.0, 2.0), CFrame.new(0, -120, 0) * CFrame.Angles(0, 0, math.pi * 0.5), Color3.fromRGB(134, 88, 48), Enum.Material.WoodPlanks, true, false)
	bucket.Shape = Enum.PartType.Cylinder

	-- Giant Red Brick
	local brick = part(fx, "GiantBrick", Vector3.new(4.2, 2.2, 2.4), CFrame.new(0, -120, 0), Color3.fromRGB(192, 54, 44), Enum.Material.Brick, true, false)

	-- Water and cream droplets
	local splashes = {}
	for i = 1, 14 do
		local sp = part(fx, "Splash" .. i, Vector3.new(0.32, 0.32, 0.32), CFrame.new(0, -120, 0),
			(i % 2 == 0) and Color3.fromRGB(98, 206, 255) or Color3.fromRGB(242, 248, 255), Enum.Material.SmoothPlastic, false, false)
        local mesh=Instance.new("SpecialMesh")
        mesh.MeshType=Enum.MeshType.Sphere
        mesh.Parent=sp
        table.insert(splashes, sp)
	end

	-- Apply the user's chosen look: natural_afternoon
	Core.applyLighting("natural_afternoon")

	_G.ITT_Cast = cast
	_G.ITT_FX = {
		umb=umb, drop=drop, pie=pie, cream=cream, crush=crush,
        pianoHome=pianoHome, fragments=fragments, debris=debris,
		bucket = bucket, brick = brick, splashes = splashes,
	}
	return "TownSquare + CornerCafe + 10 characters + FX ready!"
end

_G.ITT_BuildTown = buildTown
return buildTown
