-- Preflight for deterministic R6 drivers. Pass shot-specific contacts in the config.
local function scan(config)
	local cast,fx,frame=_G.ITT_Cast,_G.ITT_FX,_G.ITT_Frame
	assert(cast and fx and frame,"Load the scene and story first")
	local camera=workspace.CurrentCamera
	local hitLog={}
	local checks={body=0,prop=0,sight=0,feet=0}
	local function report(i,key)
		local e=hitLog[key] or {first=i,last=i,count=0}
		if e.last~=i or e.count==0 then e.count+=1 end
		e.last=i
		hitLog[key]=e
	end
	local owner,items,filters={},{},{}
	local function register(id,model)
		local params=OverlapParams.new()
		params.FilterType=Enum.RaycastFilterType.Exclude
		params.FilterDescendantsInstances={model}
		params.RespectCanCollide=false
		filters[id]=params
		items[id]={}
		local parts=model:IsA("BasePart") and {model} or model:GetDescendants()
		for _,p in ipairs(parts) do
			if p:IsA("BasePart") and p.Transparency<.98 then
				owner[p]=id
				table.insert(items[id],p)
			end
		end
	end
	for id,ch in pairs(cast) do register(id,ch.model) end
	for id,m in pairs(config.props) do register(id,m) end
	local ground=RaycastParams.new()
	ground.FilterType=Enum.RaycastFilterType.Include
	ground.FilterDescendantsInstances={workspace.ITT_World}
	local function floorY(p)
		local c=p.CFrame
		return c.Y-(math.abs(c.RightVector.Y)*p.Size.X+math.abs(c.UpVector.Y)*p.Size.Y+math.abs(c.LookVector.Y)*p.Size.Z)/2
	end
	local function test(i,t,id,part)
		local kind=cast[id] and "body" or "prop"
		checks[kind]+=1
		for _,q in ipairs(workspace:GetPartBoundsInBox(part.CFrame,part.Size*.974,filters[id])) do
			if q.Transparency>=.98 or q==part then continue end
			local other=owner[q]
			if other==id or (not other and not q:IsDescendantOf(workspace.ITT_World)) then continue end
			if not other and q.Position.Y+q.Size.Y/2<.09 and q.CFrame.UpVector.Y>.99 and floorY(part)>-.05 then continue end
			if config.allowed(t,id,part,other,q) then continue end
			-- Refine broad-phase bounds with the engine's collision geometry.
			local exact=workspace:GetPartsInPart(part,filters[id])
			if table.find(exact,q) then
				report(i,id.."/"..part.Name.." x "..(other or q.Parent.Name).."/"..q.Name)
			end
		end
	end
	local rays=RaycastParams.new()
	rays.FilterType=Enum.RaycastFilterType.Exclude
	for i=config.first,config.last do
		local t=i/config.fps
		frame(t)
		for id,parts in pairs(items) do
			local ch=cast[id]
			-- Skip detailed mesh checks if the whole rigid model is isolated.
			if not ch and #parts>75 then
				local cf,sz=config.props[id]:GetBoundingBox()
				local nearby=false
				checks.prop+=1
				for _,q in ipairs(workspace:GetPartBoundsInBox(cf,sz,filters[id])) do
					if q.Transparency<.98 and not config.allowed(t,id,parts[1],owner[q],q) then nearby=true break end
				end
				if not nearby then continue end
			end
			if ch and ch.hrp.Position.Y<-5 then continue end
			if ch then
				local bottom=math.min(floorY(ch.leftLeg),floorY(ch.rightLeg))
				local support=workspace:Raycast(ch.hrp.Position+Vector3.new(0,-1.8,0),Vector3.new(0,-2.5,0),ground)
				checks.feet+=1
				if not support or math.abs(bottom-support.Position.Y)>.095 then report(i,id.." foot clearance") end
			end
			for _,p in ipairs(parts) do
				if p.Position.Y>-5 and p.Position.Y<60 then test(i,t,id,p) end
			end
		end
		for _,id in ipairs(config.focus(t)) do
			local c=cast[id]
			local cp=camera.CFrame.Position
			local ignore={c.model}
			for _,effect in ipairs(fx.splashes) do table.insert(ignore,effect) end
			rays.FilterDescendantsInstances=ignore
			for _,p in ipairs({c.torso,c.leftLeg,c.rightLeg}) do
				local aim=p.Position
				local offset=camera.CFrame:PointToObjectSpace(aim)
				local limit=-offset.Z*math.tan(math.rad(camera.FieldOfView)/2)
				if math.abs(offset.X)<limit*9/16 and math.abs(offset.Y)<limit then
					local hit=workspace:Raycast(cp,aim-cp,rays)
					checks.sight+=1
					if hit and hit.Instance.Transparency<.98 and not config.cover(t,id,hit.Instance,p.Name) then
						report(i,id.." "..p.Name.." hidden by "..(owner[hit.Instance] or hit.Instance.Parent.Name).."/"..hit.Instance.Name)
					end
				end
			end
			for _,x in ipairs({-.23,0,.23}) do
				local eye=c.head.CFrame:PointToWorldSpace(Vector3.new(x,.05,-.55))
				local ray=workspace:Raycast(cp,eye-cp,rays)
				checks.sight+=1
				if ray and ray.Instance.Transparency<.98 and not config.cover(t,id,ray.Instance,"eyes") then
					report(i,id.." obstructed by "..(owner[ray.Instance] or ray.Instance.Parent.Name).."/"..ray.Instance.Name)
				end
				local d=camera.CFrame:PointToObjectSpace(eye)
				local hh=-d.Z*math.tan(math.rad(camera.FieldOfView)/2)
				if hh<=0 or math.abs(d.X)>hh*9/16*.98 or math.abs(d.Y)>hh*.98 then report(i,id.." cropped eyes") end
			end
		end
		if i%20==0 then task.wait() end
	end
	return {checks=checks,issues=hitLog,frames=config.last-config.first+1}
end
_G.ITT_Scan=scan
return "Clearance check ready"
