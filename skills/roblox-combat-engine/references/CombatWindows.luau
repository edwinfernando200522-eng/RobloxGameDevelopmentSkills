--!strict
-- Pure combat timing contract. Plain numbers only (no Instances, no Vector3) so it runs headless under Lune.
-- Reference implementation for roblox-combat-engine. Not executed in the authoring environment:
-- run the spec (CombatWindows.spec.luau) before relying on it.

local CombatWindows = {}

export type Cancel = { From: number, To: number, Into: { string } }
export type Move = {
	Startup: number,
	Active: number,
	Recovery: number,
	Cancel: Cancel?,
	HitStop: number?,
}
export type Allowance = { Base: number, PerPing: number, Max: number }
export type Phase = "startup" | "active" | "recovery" | "done"

local function finite(x: any): boolean
	return type(x) == "number" and x == x and x > -math.huge and x < math.huge
end

function CombatWindows.duration(move: Move): number
	return move.Startup + move.Active + move.Recovery
end

--- A move with no active window, bad numbers, or a cancel that opens before recovery is refused.
function CombatWindows.validate(move: Move): (boolean, string?)
	for _, key in { "Startup", "Active", "Recovery" } do
		local v = (move :: any)[key]
		if not finite(v) or v < 0 then
			return false, key .. " must be a finite number >= 0"
		end
	end
	if move.Active <= 0 then
		return false, "move has no active window"
	end
	local c = move.Cancel
	if c then
		if not (finite(c.From) and finite(c.To)) then
			return false, "cancel times must be finite"
		end
		if c.From < move.Startup + move.Active then
			return false, "cancel opens before recovery"
		end
		if c.To < c.From or c.To > CombatWindows.duration(move) then
			return false, "cancel window out of range"
		end
	end
	return true, nil
end

function CombatWindows.phase(move: Move, t: number): Phase
	if t < move.Startup then
		return "startup"
	elseif t < move.Startup + move.Active then
		return "active"
	elseif t < CombatWindows.duration(move) then
		return "recovery"
	end
	return "done"
end

--- Slack = base + perPing * ping, capped. Bad pings (NaN, negative, infinite) fall back to the base.
function CombatWindows.allowance(a: Allowance, ping: number): number
	local p = if finite(ping) and ping > 0 then ping else 0
	return math.min(a.Max, a.Base + a.PerPing * p)
end

--- Seconds into the move on the server clock, with hit-stop freezes removed.
function CombatWindows.moveTime(startedAt: number, now: number, frozen: number): number
	return math.max(0, now - startedAt - frozen)
end

--- Add one freeze to the running total. Overlapping freezes count once.
--- Returns (newFrozenTotal, newFreezeEndsAt).
function CombatWindows.addFreeze(frozen: number, freezeEnds: number, now: number, duration: number): (number, number)
	local newEnd = now + duration
	local from = math.max(now, freezeEnds)
	if newEnd <= from then
		return frozen, freezeEnds
	end
	return frozen + (newEnd - from), newEnd
end

--- Is a hit claimed at moveTime t acceptable? (active window, widened by slack on both sides)
function CombatWindows.hitAccepted(move: Move, t: number, slack: number): boolean
	return t >= move.Startup - slack and t <= move.Startup + move.Active + slack
end

--- May `nextName` start now? Idle, finished (within slack), or inside a cancel window into it.
function CombatWindows.canStart(current: Move?, t: number, nextName: string, slack: number): boolean
	if not current then
		return true
	end
	if t >= CombatWindows.duration(current) - slack then
		return true
	end
	local c = current.Cancel
	if c and t >= c.From - slack and t <= c.To + slack then
		return table.find(c.Into, nextName) ~= nil
	end
	return false
end

--- Playback speed so the clip's Hit marker lands at move.Startup. 1 when the clip is not loaded yet.
function CombatWindows.playbackSpeed(clipHitTime: number, move: Move): number
	if not finite(clipHitTime) or clipHitTime <= 0 or move.Startup <= 0 then
		return 1
	end
	return math.clamp(clipHitTime / move.Startup, 0.5, 2.5)
end

return CombatWindows
