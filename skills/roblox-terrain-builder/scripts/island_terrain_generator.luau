-- Island terrain generator example extracted from the original terrain skill.
-- Adapt the coordinate/config section and inspect chunk bounds before running.
-- This script writes Roblox Terrain; do not execute it against a production place
-- until protected regions, seed, resolution, and overwrite policy are verified.

local G = {}
local T = workspace.Terrain
local OX, OZ = 5500, 0
local Y0, NY, CH = -64, 106, 64
local HALF = 4608
local DEEP = -52
local M = Enum.Material
local Air, Sand, Rock, Grass, Leafy, Ground, Water = M.Air, M.Sand, M.Rock, M.Grass, M.LeafyGrass, M.Ground, M.Water
local Snow, Salt, Mud, Slate, Asphalt, Limestone = M.Snow, M.Salt, M.Mud, M.Slate, M.Asphalt, M.Limestone

local function clamp(x,a,b) return x<a and a or (x>b and b or x) end
local function smooth(a,b,x) local t=clamp((x-a)/(b-a),0,1) return t*t*(3-2*t) end
local function fbm(x,z,s,oct)
	local a,f,sum,norm = 1,1,0,0
	for i=1,oct do sum += math.noise(x*f + s*7.31, z*f + s*3.17, s + i*1.7)*a; norm += a; a *= 0.5; f *= 2.03 end
	return sum/norm
end
local function ridged(x,z,s,oct)
	local a,f,sum,norm = 1,1,0,0
	for i=1,oct do
		local n = 1 - math.abs(clamp(math.noise(x*f + s*7.31, z*f + s*3.17, s + i*1.7)*2.2, -1, 1))
		sum += n*n*a; norm += a; a *= 0.5; f *= 2.1
	end
	return sum/norm
end

local islands = {}
local function segDist(px,pz,ax,az,bx,bz)
	local vx, vz = bx-ax, bz-az
	local t = clamp(((px-ax)*vx+(pz-az)*vz)/(vx*vx+vz*vz), 0, 1)
	local dx, dz = px-(ax+vx*t), pz-(az+vz*t)
	return math.sqrt(dx*dx+dz*dz)
end
local function lobeField(isl, rx, rz)
	local best = -9
	for _,L in ipairs(isl.lobes) do
		local a, b = (rx-L[1])/L[3], (rz-L[2])/L[4]
		local v = 1 - math.sqrt(a*a+b*b)
		if v > best then best = v end
	end
	return best
end
local function ramp(angles, dx, dz)
	local r = 0
	local a = math.atan2(dz, dx)
	for _,ra in ipairs(angles) do
		local da = math.abs((a-ra+math.pi)%(2*math.pi)-math.pi)
		r = math.max(r, math.exp(-(da/0.75)^2))
	end
	return r
end

local function genSpires(isl)
	local g = isl.gen
	local r = Random.new(g.seedSpire or 991)
	isl.spires = {}
	local function ok(x, z, rad)
		if isl.peak and (x-isl.peak[1])^2 + (z-isl.peak[2])^2 < isl.peak[3]^2 then return false end
		for _,p in ipairs(isl.paths) do
			for i = 1, #p-1 do if segDist(x,z,p[i][1],p[i][2],p[i+1][1],p[i+1][2]) < rad+30 then return false end end
		end
		for _,rv in ipairs(isl.rivers) do
			for i = 1, #rv.pts-1 do if segDist(x,z,rv.pts[i][1],rv.pts[i][2],rv.pts[i+1][1],rv.pts[i+1][2]) < rad+70 then return false end end
		end
		for _,l in ipairs(isl.lagoons) do
			if math.sqrt(((x-l[1])/l[3])^2+((z-l[2])/l[4])^2) < 1.5 then return false end
		end
		for _,f in ipairs(isl.features) do
			if math.sqrt(((x-f[1])/f[3])^2+((z-f[2])/f[4])^2) < 1.15 then return false end
		end
		for _,q in ipairs(isl.spires) do
			if math.sqrt((x-q[1])^2+(z-q[2])^2) < q[3]+rad+50 then return false end
		end
		return true
	end
	local tries, land, stacks = 0, 0, 0
	while (land < g.land or stacks < g.stacks) and tries < 12000 do
		tries += 1
		local x, z = r:NextNumber(-1250,1250), r:NextNumber(-850,760)
		local s = lobeField(isl, x, z)
		if s > 0.15 and land < g.land then
			local isArch = land < g.arch
			local rad = isArch and r:NextNumber(55,80) or r:NextNumber(26,52)
			local H = isArch and r:NextNumber(110,160) or r:NextNumber(55,140)
			if ok(x,z,rad) then table.insert(isl.spires, {x,z,rad,H,isArch}); land += 1 end
		elseif s < -0.14 and s > -0.4 and stacks < g.stacks then
			local rad = r:NextNumber(20,40)
			local H = r:NextNumber(40,100)
			if ok(x,z,rad) then table.insert(isl.spires, {x,z,rad,H,false}); stacks += 1 end
		end
	end
end

local function genKnolls(isl)
	local g = isl.gen
	local r = Random.new(1337)
	isl.knolls = {}
	local function ok(x, z, rad)
		if isl.peak and (x-isl.peak[1])^2 + (z-isl.peak[2])^2 < (isl.peak[3]+40)^2 then return false end
		for _,l in ipairs(isl.lagoons) do
			if math.sqrt(((x-l[1])/l[3])^2+((z-l[2])/l[4])^2) < 1.7 then return false end
		end
		for _,rv in ipairs(isl.rivers) do
			for i = 1, #rv.pts-1 do if segDist(x,z,rv.pts[i][1],rv.pts[i][2],rv.pts[i+1][1],rv.pts[i+1][2]) < rad*0.7+30 then return false end end
		end
		for _,f in ipairs(isl.features) do
			if math.sqrt(((x-f[1])/f[3])^2+((z-f[2])/f[4])^2) < 1.05 then return false end
		end
		for _,q in ipairs(isl.spires) do
			if math.sqrt((x-q[1])^2+(z-q[2])^2) < q[3]*1.3+rad*0.7 then return false end
		end
		for _,k in ipairs(isl.knolls) do
			if math.sqrt((x-k[1])^2+(z-k[2])^2) < (rad+k[3])*0.52 then return false end
		end
		return true
	end
	local tries = 0
	while #isl.knolls < g.knolls and tries < 20000 do
		tries += 1
		local x, z = r:NextNumber(-1150,1150), r:NextNumber(-780,660)
		local rad = r:NextNumber(70,190)
		if lobeField(isl, x, z) > 0.22 and ok(x, z, rad) then
			table.insert(isl.knolls, {x, z, rad*r:NextNumber(0.75,1.3), rad*r:NextNumber(0.75,1.3), r:NextNumber(14,46)})
		end
	end
	-- rolling bumps on top of the big mesas
	local r2 = Random.new(2024)
	for fi, f in ipairs(isl.features) do
		if f[5] >= 80 and not (isl.noTop and isl.noTop[fi]) then
			for j = 1, 5 do
				local a, rr = r2:NextNumber(0, 2*math.pi), r2:NextNumber(0.1, 0.55)
				local rad = r2:NextNumber(45, 90)
				table.insert(isl.knolls, {f[1]+math.cos(a)*rr*f[3], f[2]+math.sin(a)*rr*f[4], rad*r2:NextNumber(0.8,1.3), rad*r2:NextNumber(0.8,1.3), r2:NextNumber(8, 24)})
			end
		end
	end
end

local function genRing(isl)
	local pts = {}
	for k = 0, 35 do
		local a = k/36*2*math.pi
		local ca, sa = math.cos(a), math.sin(a)
		local d = 0
		while d < 1600 and lobeField(isl, ca*d, sa*d) > 0.42 do d += 10 end
		table.insert(pts, {ca*(d-10), sa*(d-10)})
	end
	table.insert(pts, pts[1])
	table.insert(isl.paths, pts)
end

local function mk(s)
	s.gen = s.gen or {}
	s.gen.land = s.gen.land or 9; s.gen.arch = s.gen.arch or 4; s.gen.stacks = s.gen.stacks or 8; s.gen.knolls = s.gen.knolls or 70
	islands[s.name] = s
	genSpires(s); genKnolls(s); genRing(s)
	return s
end

local function spireTerm(isl, lx, lz, rx, rz)
	local add = 0
	for i,p in ipairs(isl.spires) do
		local dx, dz = rx-p[1], rz-p[2]
		local dd = dx*dx+dz*dz
		if dd < (p[3]*1.7)^2 then
			local d = math.sqrt(dd)/p[3] + fbm(lx*0.03+i, lz*0.03, isl.seed+i, 2)*0.35
			local u = 1 - d
			if u > 0 then
				local rdg = ridged(lx*0.05, lz*0.05, isl.seed+i, 3)
				add = math.max(add, p[4]*(u^0.85)*(0.78+0.4*rdg))
			end
		end
	end
	return add
end
local function knollTerm(isl, lx, lz, rx, rz)
	local add = 0
	for i,k in ipairs(isl.knolls) do
		local dx, dz = (rx-k[1])/k[3], (rz-k[2])/k[4]
		local dd = dx*dx+dz*dz
		if dd < 1.7 then
			local d = math.sqrt(dd) + fbm(lx*0.01+i*2, lz*0.01, isl.seed+i, 2)*0.25
			local u = 1 - d
			if u > 0 then add = math.max(add, k[5]*smooth(0, 0.65, u)) end
		end
	end
	return add
end
local function riverTerm(isl, lx, lz, s, h)
	if s < 0.08 then return h, nil end
	local rx = lx-isl.x + fbm(lx*0.01+7, lz*0.01, 2, 2)*60
	local rz = lz-isl.z + fbm(lx*0.01, lz*0.01+9, 3, 2)*60
	local best, by = 1e9, 0
	for _,rv in ipairs(isl.rivers) do
		local pts = rv.pts
		for i = 1, #pts-1 do
			local d = segDist(rx,rz,pts[i][1],pts[i][2],pts[i+1][1],pts[i+1][2])
			if d < best then best, by = d, rv.y end
		end
	end
	if best > 70 then return h, nil end
	local wR = 15
	h = h + (by - h)*(1 - smooth(wR*0.9, 70, best))
	local wt
	if best < wR then
		h = by - 5.5*(1 - smooth(wR*0.55, wR, best))
		wt = by - 1.0
	end
	return h, wt
end

local function islandH(isl, lx, lz)
	local rx, rz = lx-isl.x, lz-isl.z
	local s = lobeField(isl, rx, rz)
	if s < -0.7 then return DEEP, nil end
	s += fbm(lx*0.0035+isl.seed, lz*0.0035, isl.seed, 3)*0.30 + fbm(lx*0.012+isl.seed, lz*0.012, isl.seed+1, 2)*0.05
	for _,l in ipairs(isl.lagoons) do
		local a, b = (rx-l[1])/l[3], (rz-l[2])/l[4]
		local v = 1 - math.sqrt(a*a+b*b)
		if v > 0 then s -= v*1.4 end
	end
	local cst = smooth(-0.1, 0.12, fbm(lx*0.0035+isl.seed*3, lz*0.0035, isl.seed+1, 2))
	local h
	if s < -0.02 then
		local q = -s
		h = -3 - 4*smooth(0.02,0.3,q) - 44*smooth(0.3,0.62,q)
		h += fbm(lx*0.02+isl.seed, lz*0.02, isl.seed+2, 2)*2*smooth(0.05,0.2,q)*(1-smooth(0.3,0.45,q))
		local rn = fbm(lx*0.045+31, lz*0.045, 9, 2)
		if rn > 0.28 and q > 0.06 and q < 0.5 then
			h += smooth(0.28,0.38,rn)*7*smooth(0.06,0.14,q)*(1-smooth(0.4,0.5,q))
		end
		h = math.max(h, DEEP)
	else
		h = -3 + (12 + 16*cst*(1-smooth(0.1,0.35,s)))*smooth(-0.02, 0.10-0.075*cst, s)
		h += clamp(fbm(lx*0.007+isl.seed, lz*0.007, isl.seed+6, 3)*2+0.25, 0, 1)*60*smooth(0.1,0.35,s)
	end
	for i,f in ipairs(isl.features) do
		local dx, dz = rx-f[1], rz-f[2]
		local d = math.sqrt((dx/f[3])^2 + (dz/f[4])^2)
		if d < 1.6 then
			d += fbm(lx*0.006+i*3.1, lz*0.006, isl.seed+i, 3)*0.34 + fbm(lx*0.02+i, lz*0.02, isl.seed+i*5, 2)*0.08 + fbm(lx*0.05+i, lz*0.05, isl.seed+i*7, 2)*0.05
			local m = 1 - d
			if m > 0 then
				local rp = (#f[6] > 0) and ramp(f[6], dx, dz) or 0
				local w = 0.09 + rp*0.9
				h += f[5]*smooth(0, w, m)
				h += fbm(lx*0.02+i, lz*0.02, isl.seed+i*2, 2)*8*smooth(0.12,0.3,m) + ridged(lx*0.03, lz*0.03, isl.seed+5, 3)*4*smooth(0.15,0.4,m)*(1-rp)
			end
		end
	end
	for _,p in ipairs(isl.peaks) do
		local gx, gz = rx-p[1], rz-p[2]
		local g = math.exp(-(gx*gx+gz*gz)/(p[3]*p[3]))
		if g > 0.002 then
			local rd = ridged(lx*p[5], lz*p[5], isl.seed+9, 4)
			h += p[4]*g*((1-p[6]) + p[6]*rd*1.35)
		end
	end
	h += spireTerm(isl, lx, lz, rx, rz) + knollTerm(isl, lx, lz, rx, rz)
	local wt
	h, wt = riverTerm(isl, lx, lz, s, h)
	return math.min(h, 350), wt
end

local function pathDist(isl, lx, lz)
	local px = lx-isl.x + fbm(lx*0.01, lz*0.01, 3, 2)*50
	local pz = lz-isl.z + fbm(lx*0.01+5, lz*0.01, 4, 2)*50
	local best = 1e9
	for _,path in ipairs(isl.paths) do
		for i = 1, #path-1 do
			local d = segDist(px,pz,path[i][1],path[i][2],path[i+1][1],path[i+1][2])
			if d < best then best = d end
		end
	end
	return best
end

local function surfMat(isl, h, slope, lx, lz, wt)
	if h < -30 then return Asphalt end
	if wt and h < wt + 1 then return Sand end
	local rn = fbm(lx*0.045+31, lz*0.045, 9, 2)
	if rn > 0.3 and h > -2.5 and h < 7 then return Rock end
	if h < 0.8 then
		if h >= -2 then return Sand end
		if h >= -20 then return (fbm(lx*0.03+99, lz*0.03, 4, 2) > 0.05) and Ground or Salt end
		return Mud
	end
	local n = fbm(lx*0.022+11, lz*0.022, 7, 2)
	if isl.snow and h > isl.snow + n*25 then
		if slope > 1.5 and n < 0 then return Rock end
		return Snow
	end
	if slope > 1.35 then return (n > 0.1) and Slate or Rock end
	if h > 6 and slope < 0.7 and pathDist(isl, lx, lz) < 12 then return Limestone end
	if h < 6 and slope < 0.6 then return Sand end
	if slope > 1.15 then return Rock end
	return (n > 0.1 or h < 40) and Leafy or Grass
end

function G.Build(name, c0, c1, z0, z1)
	local isl = islands[name]
	local written, t0 = 0, os.clock()
	for cxi = c0, c1 do
		for czi = z0, z1 do
			local wx0, wz0 = OX - HALF + cxi*256, OZ - HALF + czi*256
			local H, W = {}, {}
			local maxH = DEEP
			local ccx, ccz = wx0+128-OX, wz0+128-OZ
			local near = math.sqrt((ccx-isl.x)^2+(ccz-isl.z)^2) < isl.reach + 182
			for i = 0, CH+1 do
				local hr, wr = {}, {}
				for k = 0, CH+1 do
					local lx = (wx0 + (i-1)*4 + 2) - OX
					local lz = (wz0 + (k-1)*4 + 2) - OZ
					local h, wt = DEEP, nil
					if near then h, wt = islandH(isl, lx, lz) end
					hr[k] = h; wr[k] = wt
					if h > maxH then maxH = h end
				end
				H[i] = hr; W[i] = wr
			end
			if maxH <= DEEP + 0.01 then
				T:FillBlock(CFrame.new(wx0+128, Y0+212, wz0+128), Vector3.new(256, 424, 256), Air)
				T:FillBlock(CFrame.new(wx0+128, -58, wz0+128), Vector3.new(256, 12, 256), Asphalt)
				T:FillBlock(CFrame.new(wx0+128, -26, wz0+128), Vector3.new(256, 52, 256), Water)
			else
				written += 1
				local surf, deep = {}, {}
				for i = 1, CH do
					surf[i], deep[i] = {}, {}
					for k = 1, CH do
						local h = H[i][k]
						local slope = math.max(math.abs(H[i+1][k]-H[i-1][k]), math.abs(H[i][k+1]-H[i][k-1]))/8
						local lx = (wx0 + (i-1)*4 + 2) - OX
						local lz = (wz0 + (k-1)*4 + 2) - OZ
						surf[i][k] = surfMat(isl, h, slope, lx, lz, W[i][k])
						deep[i][k] = (h > 0) and Rock or ((h < -30) and Asphalt or Sand)
					end
				end
				local mats, occs, liqs = {}, {}, {}
				for i = 1, CH do
					local mi, oi, li = {}, {}, {}
					for j = 1, NY do
						local mj, oj, lj = table.create(CH), table.create(CH), table.create(CH)
						local yb = Y0 + (j-1)*4
						local yt = yb + 4
						for k = 1, CH do
							local h = H[i][k]
							local occ = clamp((h-yb)/4, 0, 1)
							local mat, liq = Air, 0
							if occ > 0 then mat = ((h - yt) > 8) and deep[i][k] or surf[i][k] end
							if yt <= 0 and occ < 0.99 then liq = 1 end
							local wtop = W[i][k]
							if wtop and occ < 0.99 and wtop > yb then liq = math.min(clamp((wtop-yb)/4, 0, 1), 1-occ) end
							mj[k], oj[k], lj[k] = mat, occ, liq
						end
						mi[j], oi[j], li[j] = mj, oj, lj
					end
					mats[i], occs[i], liqs[i] = mi, oi, li
				end
				local region = Region3.new(Vector3.new(wx0, Y0, wz0), Vector3.new(wx0+CH*4, Y0+NY*4, wz0+CH*4))
				T:WriteVoxelChannels(region, 4, {SolidMaterial = mats, SolidOccupancy = occs, LiquidOccupancy = liqs})
			end
			task.wait()
		end
	end
	return string.format("cols %d-%d rows %d-%d done in %.1fs (%d island chunks)", c0, c1, z0, z1, os.clock()-t0, written)
end

-- giant caves: find a tall cliff, walk to its base, tunnel in with big overlapping spheres
function G.Carve(name, want, seed)
	local isl = islands[name]
	local r2 = Random.new(seed or 77)
	local folder = game.ServerStorage:FindFirstChild("IslandMarkers")
	if not folder then folder = Instance.new("Folder"); folder.Name = "IslandMarkers"; folder.Parent = game.ServerStorage end
	local n, log, used = 0, {}, {}
	for i = 1, 6000 do
		if n >= want then break end
		local lx, lz = isl.x + r2:NextNumber(-1000, 1000), isl.z + r2:NextNumber(-650, 600)
		local h = islandH(isl, lx, lz)
		local ex = islandH(isl, lx+6, lz) - islandH(isl, lx-6, lz)
		local ez = islandH(isl, lx, lz+6) - islandH(isl, lx, lz-6)
		local mag = math.sqrt(ex*ex+ez*ez)
		if h > 25 and h < 170 and mag/12 > 1.6 then
			local dx, dz = ex/mag, ez/mag
			local bx, bz, bh = lx, lz, h
			for s = 1, 40 do
				bx -= dx*4; bz -= dz*4
				bh = islandH(isl, bx, bz)
				local gx = islandH(isl, bx+6, bz) - islandH(isl, bx-6, bz)
				local gz = islandH(isl, bx, bz+6) - islandH(isl, bx, bz-6)
				if math.sqrt(gx*gx+gz*gz)/12 < 0.45 then break end
			end
			local up = islandH(isl, bx+dx*45, bz+dz*45) - bh
			local far = true
			for _,u in ipairs(used) do if math.sqrt((u[1]-bx)^2+(u[2]-bz)^2) < 220 then far = false end end
			if far and bh > 2 and up >= 35 then
				local r = r2:NextNumber(20, 26)
				for k = 0, 6 do
					local wob = math.sin(k*0.8)*7
					local px = OX+bx+dx*(k*17+4) + dz*wob
					local pz = OZ+bz+dz*(k*17+4) - dx*wob
					T:FillBall(Vector3.new(px, bh + r*0.85 + k*1.5, pz), r*(k == 0 and 1.15 or (1 - 0.04*k)), Air)
				end
				local v = Instance.new("Vector3Value")
				v.Name = "Cave_"..name.."_"..(n+1)
				v.Value = Vector3.new(OX+bx+dx*70, bh+16, OZ+bz+dz*70)
				v.Parent = folder
				table.insert(used, {bx, bz})
				n += 1
				table.insert(log, string.format("(%.0f,%.0f,%.0f) r%.0f", OX+bx, bh, OZ+bz, r))
			end
		end
		if i % 300 == 0 then task.wait() end
	end
	return name.." caves "..n.." "..table.concat(log, " ")
end

-- arch through a feature (spur or ridge); axis horizontal, yaw rotates it
function G.Arch(name, featureIdx, yaw, len, r, cy)
	local isl = islands[name]
	local f = isl.features[featureIdx]
	local cf = CFrame.new(OX+isl.x+f[1], cy, OZ+isl.z+f[2]) * CFrame.Angles(0, yaw, 0) * CFrame.Angles(math.pi/2, 0, 0)
	T:FillCylinder(cf, len, r, Air)
	return string.format("arch at (%.0f,%.0f)", OX+isl.x+f[1], OZ+isl.z+f[2])
end

function G.SpireArches(name, seed)
	local isl = islands[name]
	local r2 = Random.new(seed or 5)
	local log = {}
	for i,p in ipairs(isl.spires) do
		if p[5] then
			local lx, lz = isl.x + p[1] + p[3]*1.45, isl.z + p[2]
			local hb = math.max((islandH(isl, lx, lz)), 4)
			local yaw = r2:NextNumber(0, math.pi)
			local cf = CFrame.new(OX+isl.x+p[1], hb + 32, OZ+isl.z+p[2]) * CFrame.Angles(0, yaw, 0) * CFrame.Angles(math.pi/2, 0, 0)
			T:FillCylinder(cf, p[3]*4, r2:NextNumber(24, 30), Air)
			table.insert(log, string.format("(%.0f,%.0f) H%.0f", OX+isl.x+p[1], OZ+isl.z+p[2], p[4]))
		end
		if i % 3 == 0 then task.wait() end
	end
	return "spire arches: "..table.concat(log, " ")
end

function G.Height(name, wx, wz) return islandH(islands[name], wx-OX, wz-OZ) end
function G.Island(name) return islands[name] end

-- ISLAND CONFIGS go here (coordinates relative to the island centre) ------------------------
mk{name="Jungle", x=-3300, z=-300, seed=11.7, reach=1650, peak={-100,-300,250},
	noTop={[1]=true,[4]=true},
	lobes={{0,0,640,540},{-120,-440,400,280},{560,120,400,340},{-560,200,380,320},{60,470,300,190}},
	lagoons={{-150,300,120,90},{420,380,100,80}},
	rivers={
		{y=13, pts={{-80,-20},{-110,80},{-160,200},{-150,300}}},
		{y=13, pts={{400,100},{380,220},{420,380}}},
	},
	features={
		{-80,-260,320,270,140,{1.5,0.3}},     -- 1 Jungle Peak plateau
		{-640,100,230,200,110,{0.3,5.5}},     -- 2 West mesa
		{600,40,250,220,120,{2.6,4.9}},       -- 3 East mesa
		{-150,-610,300,85,150,{}},            -- 4 Arch ridge (carve the big arch through it)
		{1000,160,190,60,70,{}},              -- 5 East sea-arch spur
		{-1010,260,170,55,65,{}},             -- 6 West sea-arch spur
		{200,-380,160,130,85,{1.3}},          -- 7 NE knoll mesa
	},
	peaks={{-100,-300,150,120,0.011,0.9},{80,-250,90,60,0.02,0.8},{-300,-250,90,50,0.02,0.8}},
	paths={
		{{60,520},{0,380},{-60,260},{-59,-5},{-70,-130},{-80,-260}},
		{{-60,260},{-250,200},{-432,156},{-540,120},{-640,100}},
		{{-60,260},{150,230},{397,149},{500,90},{600,40}},
	}}

return G
```

