-- Dense animation engine example extracted from the original animation skill.
-- Execute the setup/engine section first, define animations in shared.BL.ANIMS,
-- then execute the bake section in small batches. Replace the example rig path.
-- This is a reference script: inspect the live rig and tool schema before running.

local SS = game.ServerStorage
local rig = workspace.BearLord_AnimRig
for _, j in ipairs(rig:GetDescendants()) do if j:IsA("Motor6D") then j.Transform = CFrame.new() end end
local old = SS:FindFirstChild("Anims_Dense"); if old then old:Destroy() end
local folder = Instance.new("Folder"); folder.Name = "Anims_Dense"; folder.Parent = SS

local NAMES = {root="LowerTorso", waist="UpperTorso", neck="Head", rsh="RightUpperArm", rel="RightLowerArm", rwr="RightHand",
	lsh="LeftUpperArm", lel="LeftLowerArm", lwr="LeftHand", rhip="RightUpperLeg", rkn="RightLowerLeg", rank="RightFoot",
	lhip="LeftUpperLeg", lkn="LeftLowerLeg", lank="LeftFoot"}
local TREE = {root={"waist","lhip","rhip"}, waist={"neck","lsh","rsh"}, lsh={"lel"}, lel={"lwr"}, rsh={"rel"}, rel={"rwr"},
	lhip={"lkn"}, lkn={"lank"}, rhip={"rkn"}, rkn={"rank"}}
local JK = {"root","waist","neck","rsh","rel","rwr","lsh","lel","lwr","rhip","rkn","rank","lhip","lkn","lank"}
local SC = {"dy","px","pz","fit"}   -- scalar channels: root height offset, root x/z offset, ground-fit blend
-- neutral standing pose in degrees {x,y,z}; any joint not given in a key falls back to this
local BASE = {waist={-3,0,0}, neck={4,0,0}, rsh={6,0,13}, lsh={6,0,-13}, rel={22,0,0}, lel={22,0,0}, rwr={6,0,0}, lwr={6,0,0},
	rhip={2,0,3}, lhip={2,0,-3}, rkn={-4,0,0}, lkn={-4,0,0}}
-- overlap: seconds each joint trails the main motion
local LAG = {root=0, waist=0.02, neck=0.05, rsh=0.015, lsh=0.015, rel=0.035, lel=0.035, rwr=0.07, lwr=0.07,
	rhip=0, lhip=0, rkn=0.01, lkn=0.01, rank=0.02, lank=0.02}

local motorByPart1 = {}
for _, m in ipairs(rig:GetDescendants()) do if m:IsA("Motor6D") then motorByPart1[m.Part1.Name] = m end end
local CHILD = {LowerTorso={"UpperTorso","LeftUpperLeg","RightUpperLeg"}, UpperTorso={"Head","LeftUpperArm","RightUpperArm"},
	LeftUpperArm={"LeftLowerArm"}, LeftLowerArm={"LeftHand"}, RightUpperArm={"RightLowerArm"}, RightLowerArm={"RightHand"},
	LeftUpperLeg={"LeftLowerLeg"}, LeftLowerLeg={"LeftFoot"}, RightUpperLeg={"RightLowerLeg"}, RightLowerLeg={"RightFoot"}}

-- forward kinematics: Transform table (by part name) -> world CFrame per part
local function fk(T)
	local world = {}
	local function go(name, parentCF)
		local m = motorByPart1[name]
		local cf = parentCF * m.C0 * (T[name] or CFrame.new()) * m.C1:Inverse()
		world[name] = cf
		for _, c in ipairs(CHILD[name] or {}) do go(c, cf) end
	end
	go("LowerTorso", rig.HumanoidRootPart.CFrame)
	return world
end
local function lowest(part, cf)  -- lowest world Y of a part's bounding box corners
	local h = part.Size / 2; local mn = math.huge
	for sx = -1, 1, 2 do for sy = -1, 1, 2 do for sz = -1, 1, 2 do
		mn = math.min(mn, (cf * Vector3.new(h.X*sx, h.Y*sy, h.Z*sz)).Y)
	end end end
	return mn
end
local restW = fk({})
local ground = math.min(lowest(rig.LeftFoot, restW.LeftFoot), lowest(rig.RightFoot, restW.RightFoot))

-- monotone cubic (PCHIP) curve; loops wrap one key before/after so the seam is smooth
local function mk(ts, vs, loop, len)
	local T, V = {}, {}
	if loop then
		local m = #ts - 1                     -- last key duplicates the first (t = len)
		T[1] = ts[m] - len; V[1] = vs[m]
		for i = 1, m do T[i+1] = ts[i]; V[i+1] = vs[i] end
		T[m+2] = len; V[m+2] = vs[1]
	else
		for i = 1, #ts do T[i] = ts[i]; V[i] = vs[i] end
	end
	local n = #T
	local M = {}
	for i = 2, n-1 do
		local h0, h1 = T[i]-T[i-1], T[i+1]-T[i]
		local d0, d1 = (V[i]-V[i-1])/h0, (V[i+1]-V[i])/h1
		if d0*d1 <= 0 then M[i] = 0 else
			local w1, w2 = 2*h1+h0, h1+2*h0
			M[i] = (w1+w2)/(w1/d0 + w2/d1)
		end
	end
	if loop then M[1] = M[n-1]; M[n] = M[2] else M[1] = 0; M[n] = 0 end
	return {T=T, V=V, M=M, n=n}
end
local function ev(c, u)
	local T, V, M, n = c.T, c.V, c.M, c.n
	if u <= T[1] then return V[1] end
	if u >= T[n] then return V[n] end
	local i = 1
	for j = 1, n-1 do
		if u >= T[j] and u <= T[j+1] then i = j; break end
	end
	local h = T[i+1]-T[i]; local s = (u-T[i])/h
	local s2, s3 = s*s, s*s*s
	return (2*s3-3*s2+1)*V[i] + (s3-2*s2+s)*h*M[i] + (-2*s3+3*s2)*V[i+1] + (s3-s2)*h*M[i+1]
end

local function cp(spec, t, over)      -- copy a key pose to time t, with overrides
	local n = {}
	for k, v in pairs(spec) do n[k] = v end
	n.t = t
	for k, v in pairs(over or {}) do n[k] = v end
	return n
end
local SWAP = {rsh="lsh", lsh="rsh", rel="lel", lel="rel", rwr="lwr", lwr="rwr", rhip="lhip", lhip="rhip", rkn="lkn", lkn="rkn", rank="lank", lank="rank"}
local function mirror(spec, tOff)     -- left/right mirror a key pose (for walk/run second half)
	local m = {}
	for k, v in pairs(spec) do
		if k == "t" then m.t = v + tOff
		elseif SWAP[k] then m[SWAP[k]] = {v[1] or 0, -(v[2] or 0), -(v[3] or 0)}
		elseif k == "root" or k == "waist" or k == "neck" then m[k] = {v[1] or 0, -(v[2] or 0), -(v[3] or 0)}
		elseif k == "px" then m.px = -v
		else m[k] = v end
	end
	return m
end

local function prepare(anim)          -- build one spline per joint channel
	table.sort(anim.keys, function(a, b) return a.t < b.t end)
	local ts = {}
	for i, k in ipairs(anim.keys) do ts[i] = k.t end
	anim.ch = {}
	for _, key in ipairs(JK) do
		for c = 1, 3 do
			local vs = {}
			for i, k in ipairs(anim.keys) do local v = k[key] or BASE[key] or {0,0,0}; vs[i] = v[c] or 0 end
			anim.ch[key..c] = mk(ts, vs, anim.loop, anim.len)
		end
	end
	for _, s in ipairs(SC) do
		local vs = {}
		for i, k in ipairs(anim.keys) do vs[i] = k[s] or 0 end
		anim.ch[s] = mk(ts, vs, anim.loop, anim.len)
	end
end
local function tfor(anim, t, lag)     -- time with overlap applied (loops wrap, one-shots fade the lag in/out)
	local u
	if anim.loop then u = (t - lag) % anim.len
	else u = t - lag * math.sin(math.pi * t / anim.len) end
	return math.clamp(u, 0, anim.len)
end
local function sampleAll(anim, t)
	local val = {}
	for _, key in ipairs(JK) do
		local u = tfor(anim, t, (LAG[key] or 0) * (anim.lagMul or 1))
		val[key] = {ev(anim.ch[key.."1"], u), ev(anim.ch[key.."2"], u), ev(anim.ch[key.."3"], u)}
	end
	local u0 = tfor(anim, t, 0)
	for _, s in ipairs(SC) do val[s] = ev(anim.ch[s], u0) end
	return val
end

local function ang(v) return CFrame.Angles(math.rad(v[1] or 0), math.rad(v[2] or 0), math.rad(v[3] or 0)) end
local L1, L2 = 2.1, 2.1               -- MEASURE: thigh and shin length for this rig
local function legDrop(h, k)          -- how far a leg's foot rises/falls versus a straight leg
	local hx, hz, kx = math.rad(h[1]), math.rad(h[3]), math.rad(k[1])
	return (L1+L2) - (L1*math.cos(hx) + L2*math.cos(hx+kx)) * math.cos(hz)
end
local function buildT(val, rootY)
	local T = {}
	for _, key in ipairs(JK) do T[NAMES[key]] = ang(val[key]) end
	T.LowerTorso = CFrame.new(val.px or 0, rootY, val.pz or 0) * ang(val.root)
	return T
end
local allParts = {}
for _, n in pairs(NAMES) do allParts[#allParts+1] = n end

-- one frame: sample, add secondary motion, keep feet flat and grounded, optionally fit whole body to floor
local function solveFrame(anim, t)
	local val = sampleAll(anim, t)
	if anim.extras then anim.extras(t, val) end
	val.rank = {-(val.rhip[1] + val.rkn[1]) + val.rank[1], val.rank[2], val.rank[3]}   -- ankle auto-levels the foot,
	val.lank = {-(val.lhip[1] + val.lkn[1]) + val.lank[1], val.lank[2], val.lank[3]}   -- plus any toe/heel offset in the key
	local autoY = -math.min(legDrop(val.rhip, val.rkn), legDrop(val.lhip, val.lkn)) + val.dy
	local rootY = autoY
	if val.fit > 0.001 then            -- "fit": blend to a whole-body floor fit (used for lying down / death)
		local w = fk(buildT(val, 0))
		local low = math.huge
		for _, n in ipairs(allParts) do low = math.min(low, lowest(rig[n], w[n])) end
		local fitY = -(low - ground) + val.dy
		local f = math.clamp(val.fit, 0, 1)
		rootY = (1-f)*autoY + f*fitY
	end
	return val, buildT(val, rootY)
end

shared.BL = {rig=rig, folder=folder, NAMES=NAMES, TREE=TREE, JK=JK, fk=fk, lowest=lowest, ground=ground,
	cp=cp, mirror=mirror, prepare=prepare, solveFrame=solveFrame, ANIMS={}}
return "engine ready, ground=" .. string.format("%.3f", ground)
```

local BL = shared.BL
local rig, folder, NAMES, TREE = BL.rig, BL.folder, BL.NAMES, BL.TREE
local fk, lowest, ground, solveFrame, prepare = BL.fk, BL.lowest, BL.ground, BL.solveFrame, BL.prepare
BL.report = BL.report or {}
BL.nextIdx = BL.nextIdx or 1
local FIRST, LAST = BL.nextIdx, 4          -- change LAST per batch (4, then 8, then #BL.ANIMS)

local function sampleTimes(anim)
	local list, seen = {}, {}
	local function add(t) local k = math.floor(t*1000+0.5); if not seen[k] then seen[k] = true; list[#list+1] = k/1000 end end
	local step = 1/anim.fps
	local n = math.floor(anim.len/step + 0.5)
	for i = 0, n do add(math.min(i*step, anim.len)) end
	add(anim.len)
	for _, m in ipairs(anim.markers or {}) do add(m[1]) end   -- markers get their own exact keyframe
	table.sort(list)
	return list
end

for idx = FIRST, math.min(LAST, #BL.ANIMS) do
	local anim = BL.ANIMS[idx]
	prepare(anim)
	local seq = Instance.new("KeyframeSequence")
	seq.Name = anim.name; seq.Loop = anim.loop; seq.Priority = anim.prio
	local times = sampleTimes(anim)
	local prev, maxStep = nil, 0
	local minFoot, maxFoot, minHand = math.huge, -math.huge, math.huge
	local mk_ = {}
	for _, m in ipairs(anim.markers or {}) do
		local ms = math.floor(m[1]*1000+0.5)
		mk_[ms] = mk_[ms] or {}
		table.insert(mk_[ms], m[2])
	end
	for _, t in ipairs(times) do
		local val, T = solveFrame(anim, t)
		if prev then   -- smoothness metric: biggest single-frame joint rotation
			for _, key in ipairs({"waist","neck","rsh","rel","lsh","lel","rhip","rkn","lhip","lkn"}) do
				for c = 1, 3 do maxStep = math.max(maxStep, math.abs(val[key][c] - prev[key][c])) end
			end
		end
		prev = val
		local w = fk(T)   -- grounding checks
		local foot = math.min(lowest(rig.LeftFoot, w.LeftFoot), lowest(rig.RightFoot, w.RightFoot)) - ground
		local hand = math.min(lowest(rig.LeftHand, w.LeftHand), lowest(rig.RightHand, w.RightHand)) - ground
		minFoot = math.min(minFoot, foot); maxFoot = math.max(maxFoot, foot); minHand = math.min(minHand, hand)
		local kf = Instance.new("Keyframe"); kf.Time = t
		local hrp = Instance.new("Pose"); hrp.Name = "HumanoidRootPart"; hrp.Weight = 0
		hrp.EasingStyle = Enum.PoseEasingStyle.Linear
		local function add(key, parent)
			local p = Instance.new("Pose"); p.Name = NAMES[key]; p.CFrame = T[NAMES[key]]; p.Weight = 1
			p.EasingStyle = Enum.PoseEasingStyle.Linear
			parent:AddSubPose(p)
			for _, ck in ipairs(TREE[key] or {}) do add(ck, p) end
		end
		add("root", hrp)
		kf:AddPose(hrp)
		for _, nm in ipairs(mk_[math.floor(t*1000+0.5)] or {}) do local m = Instance.new("KeyframeMarker"); m.Name = nm; m.Parent = kf end
		kf.Parent = seq
	end
	seq.Parent = folder
	task.wait()
	local mlist = {}
	for _, m in ipairs(anim.markers or {}) do mlist[#mlist+1] = m[2].."@"..string.format("%.2f", m[1]) end
	BL.report[#BL.report+1] = string.format("%s: %d keyframes @%dfps, %.2fs, loop=%s, prio=%s | max joint step %.1f deg/frame | foot %+.2f..%+.2f | hand low %+.2f | %s",
		anim.name, #times, anim.fps, anim.len, tostring(anim.loop), anim.prio.Name, maxStep, minFoot, maxFoot, minHand,
		#mlist > 0 and table.concat(mlist, ", ") or "no markers")
	BL.nextIdx = idx + 1
end
return table.concat(BL.report, "\n")
```

