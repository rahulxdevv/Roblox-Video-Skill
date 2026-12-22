-- Anchored props for repeatable Edit-mode renders. Every pose uses immutable rest transforms.
local Props={}
local V,F,A,C=Vector3.new,CFrame.new,CFrame.Angles,Color3.fromRGB
local M=Enum.Material
local pi=math.pi
local hidden=F(0,-140,0)
local function model(parent,name)
    local m=Instance.new("Model")
    m.Name=name
    m.WorldPivot=F()
    m.Parent=parent
    return m
end
local function piece(parent,name,cf,size,color,material,shape)
    local p=Instance.new("Part")
    p.Name=name
    p.Anchored=true
    p.CanCollide=false
    p.TopSurface=Enum.SurfaceType.Smooth
    p.BottomSurface=Enum.SurfaceType.Smooth
    p.Material=material or M.SmoothPlastic
    if shape then p.Shape=shape end
    p.Size=size
    p.Color=color
    p.CFrame=cf
    p.Parent=parent
    return p
end
local function oval(parent,name,cf,size,color)
    local p=piece(parent,name,cf,size,color)
    local mesh=Instance.new("SpecialMesh")
    mesh.MeshType=Enum.MeshType.Sphere
    mesh.Parent=p
    return p
end
function Props.food(parent)
    local pie=model(parent,"CherryPie")
    local function disk(name,h,y,d,col,mat)
        piece(pie,name,F(0,y,0)*A(0,0,pi/2),V(h,d,d),col,mat,Enum.PartType.Cylinder)
    end
    disk("SilverTin",.16,-.12,1.83,C(134,147,163),M.Metal)
    disk("TinBead",.035,-.212,1.72,C(205,215,229),M.Metal)
    disk("Recess",.038,-.233,1.52,C(105,121,145),M.Metal)
    disk("TinBase",.04,-.254,1.14,C(183,198,214),M.Metal)
    for i=1,18 do
        piece(pie,"Flute",A(0,i*pi/9,0)*F(0,-.252,.682),V(.082,.05,.21),C(199,208,219),M.Metal)
    end
    disk("Pastry",.19,-.02,2.04,C(171,78,28))
    disk("Rim",.055,.015,2.26,C(197,209,224),M.Metal)
    disk("CherryFilling",.17,.095,1.98,C(164,17,37))
    for i=0,23 do
        local a=A(0,i*pi/12,0)
        oval(pie,"Crimp",a*F(0,.15,1),V(.36,.26,.3),i%2==0 and C(248,180,85) or C(231,141,56))
        if i%3==0 then
            oval(pie,"Cherry",a*F(0,.165,.64),V(.31,.2,.29),C(216,24,53))
        end
    end
    for j=0,1 do
        for i=-2,2 do
            local x=i*.36
            local len=2*math.sqrt(.96^2-x^2)
            piece(pie,"Lattice",A(0,pi/4+j*pi/2,0)*F(x,.207+j*.046,0),
                V(.14,.065,len),j==0 and C(238,161,68) or C(255,203,117))
        end
    end
    local cream=model(parent,"CreamSplat")
    local ivory=C(255,248,223)
    for i=0,10 do
        local a=i*2*pi/11
        local radius=.42+.13*math.sin(i*21)
        oval(cream,"WhippedCream",F(math.cos(a)*radius,math.sin(a)*radius*.74,.04)*A(0,0,a),
            V(.69+.19*math.sin(i*6.8),.39,.2),ivory)
    end
    oval(cream,"CreamCenter",F(0,0,.07),V(1.37,.94,.21),ivory)
    for i,x in ipairs({-.62,-.31,.21,.57}) do
        oval(cream,"Drip",F(x,-.397,.07),V(.14,.65+.22*math.sin(i*4),.16),ivory)
    end
    for i=1,5 do
        local a=i*2.5
        oval(cream,"Berry",F(math.cos(a)*.48,math.sin(a)*.39,.17)*A(0,0,a),V(.24,.15,.13),C(188,23,44))
        piece(cream,"Crumb",F(math.sin(a)*.58,math.cos(a)*.42,.19)*A(0,0,a),V(.15,.11,.085),C(239,154,63))
    end
    pie:PivotTo(hidden)
    cream:PivotTo(hidden)
    return pie,cream
end

function Props.sedan(group)
    local car=model(group,"ScarletSedan")
    local base=F(-21.85,-.32,27.65)*A(0,math.rad(-17),0)
    local red,dark,glass,black,chrome=C(188,22,33),C(101,11,21),C(32,66,92),C(23,26,34),C(200,215,221)
    local moving={}
    local function panel(name,cf,size,col,groupId,mat,shape)
        local p=piece(car,name,base*cf,size,col,mat,shape)
        if groupId then table.insert(moving,{p,cf,size,groupId}) end
        return p
    end
    local function block(name,x,y,z,w,h,d,col,g,rot,mat)
        return panel(name,F(x,y,z)*(rot or F()),V(w,h,d),col,g,mat)
    end
    block("Underbody",0,.94,0,5.1,.77,10.2,black,"body")
    block("Sill",0,1.42,0,5.48,1.21,10.45,dark,"body")
    block("Belt",0,1.97,0,5.63,1.03,10.58,red,"body")
    block("Boot",0,2.52,-4.13,5.39,.22,2.19,red,"body",A(-.06,0,0))
    block("Hood",0,2.54,3.67,5.37,.24,3.17,red,"hood",A(.09,0,0))
    block("Cabin",0,3.24,-.43,4.95,1.56,3.85,glass,"cabin")
    block("Roof",0,4.14,-.43,5.14,.24,3.98,red,"roof")
    block("Sunroof",0,4.27,-.34,3.97,.035,2.87,black,"roof")
    block("FrontGlass",0,3.27,2.085,4.96,.13,2.03,glass,"wind",A(.93,0,0))
    block("RearGlass",0,3.27,-2.97,4.96,.13,2.03,glass,"rear",A(-.93,0,0))
    block("GrilleFrame",0,1.72,5.299,3.1,1,.12,chrome,"body")
    block("Grille",0,1.72,5.38,2.98,.88,.09,black,"body")
    for i=-2,2 do block("Slat",0,1.73+.147*i,5.44,2.86,.033,.04,C(83,96,111),"body") end
    block("Badge",0,1.89,5.49,.31,.31,.09,chrome,"body",A(0,0,.785),M.Metal)
    block("Bumper",0,1.04,5.18,5.56,.33,.55,red,"bumper")
    block("Splitter",0,.82,5.2,5.61,.13,.59,black,"bumper")
    for _,s in ipairs({-1,1}) do
        block("Door",s*2.79,1.65,-.18,.11,1.53,4.76,red,"body")
        block("DoorCut",s*2.856,1.65,-.41,.018,1.52,.042,dark,"body")
        block("WindowRail",s*2.64,2.485,-.43,.32,.08,5.94,chrome,"body")
        block("Pillar",s*2.49,3.24,-.41,.13,1.58,.21,black,"cabin")
        block("Post",s*2.48,3.27,2.085,.18,.19,2.05,red,"wind",A(.93,0,0))
        block("Post",s*2.48,3.27,-2.97,.18,.19,2.05,red,"rear",A(-.93,0,0))
        for _,z in ipairs({-.15,-2.08}) do block("Handle",s*2.89,2.16,z,.065,.085,.48,chrome,"body") end
        block("MirrorMount",s*2.74,2.67,1.75,.54,.12,.19,black,"body")
        block("Mirror",s*3.02,2.79,1.75,.65,.32,.42,red,"body",A(0,-s*.26,0))
        block("LightSocket",s*2.12,2.05,5.303,1.13,.56,.12,black,"body")
        block("LED",s*2.12,2.16,5.38,1.02,.13,.085,C(225,246,255),"body",nil,M.Neon)
        block("Indicator",s*2.55,1.97,5.38,.16,.18,.075,C(251,141,18),"body",nil,M.Neon)
        block("FogLight",s*2.05,1.35,5.33,.65,.15,.1,chrome,"body")
        block("TailLamp",s*1.99,2.1,-5.32,1.29,.39,.09,C(250,39,27),"body",nil,M.Neon)
        block("HoodRidge",s*1.84,2.67,3.78,.095,.045,2.79,C(225,52,54),"hood",A(.09,0,0))
        for _,z in ipairs({-3.41,3.41}) do
            local g=s==1 and z>0 and "buckled" or nil
            local function wheel(name,x,w,d,col,material)
                panel(name,F(s*x,1.09,z),V(w,d,d),col,g,material,Enum.PartType.Cylinder)
            end
            wheel("InnerRim",2.81,.16,2.12,black)
            wheel("Tire",2.82,.52,2.18,C(23,24,27),M.Rubber)
            wheel("Rim",3.09,.055,1.54,chrome,M.Metal)
            wheel("Disc",3.13,.043,1.32,black)
            for i=1,5 do
                panel("Spoke",F(s*3.17,1.09,z)*A(i*2*pi/5,0,0)*F(0,.31,0),V(.075,.68,.13),chrome,g,M.Metal)
            end
            wheel("Hub",3.21,.066,.41,chrome,M.Metal)
        end
    end
    -- Keep the wheels planted and fold the glass between the belt and roof.
    local last=0
    local function crush(k)
        if last==k then return end
        last=k
        local sag=.34*k
        for _,item in ipairs(moving) do
            local p,cf,sz,g=table.unpack(item)
            local shift=F(0,-sag,0)
            if g=="roof" then
                shift=shift*F(0,-1.4*k,0)*A(.026*k,0,-.042*k)
            elseif g=="cabin" then
                shift=shift*F(0,-.7*k,0)
                p.Size=V(sz.X,math.max(.04,sz.Y-1.4*k),sz.Z)
            elseif g=="wind" or g=="rear" then
                local h=1.63-1.4*k
                p.Size=V(sz.X,sz.Y,math.sqrt(1.22^2+h^2))
                cf=F(cf.Position)*A((g=="wind" and 1 or -1)*math.atan2(h,1.22),0,0)
                shift=shift*F(0,-.7*k,0)
            elseif g=="hood" then
                shift=shift*F(0,2.4,5.22)*A(.26*k,0,.05*k)*F(0,-2.4,-5.22)
            elseif g=="bumper" then
                shift=shift*F(.18*k,-.19*k,.2*k)*A(0,.05*k,-.084*k)
            elseif g=="buckled" then
                shift=F(3.16,1.1,3.41)*A(0,-.27*k,.24*k)*F(-2.82,-1.1,-3.41)
                shift=F(-.34*(1-k),0,0)*shift
            end
            p.CFrame=base*shift*cf
        end
    end
    return crush
end
_G.ITT_Props=Props
return "Story props ready"
