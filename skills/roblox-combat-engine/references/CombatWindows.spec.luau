--!strict
-- Headless spec for CombatWindows. Run with Lune from the project root (see roblox-proof-pipeline).
local CombatWindows = require("./CombatWindows")

local jab = {
	Startup = 0.12, Active = 0.08, Recovery = 0.30,
	Cancel = { From = 0.38, To = 0.5, Into = { "Cross", "Dodge" } },
}
local allowance = { Base = 0.05, PerPing = 0.5, Max = 0.15 }

local function near(a: number, b: number): boolean
	return math.abs(a - b) < 1e-9
end

return {
	["a valid move passes"] = function()
		assert(CombatWindows.validate(jab))
	end,
	["a move with no active window is refused"] = function()
		local ok = CombatWindows.validate({ Startup = 0.1, Active = 0, Recovery = 0.2 })
		assert(not ok)
	end,
	["non-finite times are refused"] = function()
		assert(not CombatWindows.validate({ Startup = 0 / 0, Active = 0.1, Recovery = 0.2 }))
		assert(not CombatWindows.validate({ Startup = 0.1, Active = math.huge, Recovery = 0.2 }))
	end,
	["a cancel that opens before recovery is refused"] = function()
		local bad = { Startup = 0.12, Active = 0.08, Recovery = 0.3, Cancel = { From = 0.15, To = 0.4, Into = { "X" } } }
		assert(not CombatWindows.validate(bad))
	end,
	["phase boundaries are half-open"] = function()
		assert(CombatWindows.phase(jab, 0.119) == "startup")
		assert(CombatWindows.phase(jab, 0.12) == "active")
		assert(CombatWindows.phase(jab, 0.2) == "recovery")
		assert(CombatWindows.phase(jab, 0.5) == "done")
	end,
	["allowance is base + half ping, capped"] = function()
		assert(near(CombatWindows.allowance(allowance, 0.1), 0.1))
		assert(near(CombatWindows.allowance(allowance, 5), 0.15))
	end,
	["a bad ping gets the base allowance"] = function()
		assert(near(CombatWindows.allowance(allowance, 0 / 0), 0.05))
		assert(near(CombatWindows.allowance(allowance, -1), 0.05))
		assert(near(CombatWindows.allowance(allowance, math.huge), 0.05))
	end,
	["overlapping freezes count once"] = function()
		local frozen, ends = CombatWindows.addFreeze(0, 0, 1.0, 0.12)
		assert(near(frozen, 0.12) and near(ends, 1.12))
		frozen, ends = CombatWindows.addFreeze(frozen, ends, 1.05, 0.10)
		assert(near(frozen, 0.15) and near(ends, 1.15))
		frozen, ends = CombatWindows.addFreeze(frozen, ends, 1.06, 0.01) -- fully inside
		assert(near(frozen, 0.15) and near(ends, 1.15))
	end,
	["hit-stop does not make a legitimate second target late"] = function()
		-- Heavy: active 0.30-0.45. Second target claimed 0.39 s into the move after a 0.12 s freeze,
		-- arriving at 0.51 s wall time. Without removing the freeze it would be outside the window.
		local heavy = { Startup = 0.30, Active = 0.15, Recovery = 0.4 }
		local t = CombatWindows.moveTime(0, 0.51, 0.12)
		assert(near(t, 0.39))
		assert(CombatWindows.hitAccepted(heavy, t, 0.05))
	end,
	["a hit exactly at the end of the window is accepted, just after plus slack is not"] = function()
		assert(CombatWindows.hitAccepted(jab, 0.2, 0))
		assert(not CombatWindows.hitAccepted(jab, 0.2 + 0.06, 0.05))
	end,
	["canStart: idle, finished, cancel window, spam"] = function()
		assert(CombatWindows.canStart(nil, 0, "Jab", 0.05))
		assert(CombatWindows.canStart(jab, 0.5, "Jab", 0.05))
		assert(CombatWindows.canStart(jab, 0.40, "Cross", 0.05))
		assert(not CombatWindows.canStart(jab, 0.40, "Jab", 0.05)) -- not a listed cancel
		assert(not CombatWindows.canStart(jab, 0.10, "Cross", 0.05)) -- still in startup
	end,
	["playbackSpeed guards an unloaded clip"] = function()
		assert(CombatWindows.playbackSpeed(0, jab) == 1)
		assert(near(CombatWindows.playbackSpeed(0.24, jab), 2))
	end,
}
