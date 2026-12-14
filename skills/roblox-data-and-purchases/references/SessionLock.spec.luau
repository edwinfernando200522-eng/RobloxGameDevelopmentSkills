--!strict
local SessionLock = require("./SessionLock")

local LEASE = 300

return {
	["a new player's empty key can be claimed"] = function()
		local out = SessionLock.claim(nil, "A", 1000, LEASE)
		assert(out and out.lock and out.lock.owner == "A")
	end,
	["a live lease held by another server blocks the claim"] = function()
		local rec = { data = { coins = 5 }, lock = { owner = "B", at = 900 } }
		assert(SessionLock.claim(rec, "A", 1000, LEASE) == nil)
	end,
	["an expired lease can be taken and the data comes with it"] = function()
		local rec = { data = { coins = 5 }, lock = { owner = "B", at = 100 } }
		local out = SessionLock.claim(rec, "A", 1000, LEASE)
		assert(out and out.lock and out.lock.owner == "A")
		assert((out.data :: any).coins == 5)
	end,
	["re-claiming your own lock refreshes it"] = function()
		local rec = { data = {}, lock = { owner = "A", at = 900 } }
		local out = SessionLock.claim(rec, "A", 1000, LEASE)
		assert(out and out.lock and out.lock.at == 1000)
	end,
	["a server that lost the lock cannot write its stale snapshot"] = function()
		local rec = { data = { coins = 9 }, lock = { owner = "B", at = 1000 } }
		assert(SessionLock.save(rec, "A", 1001, { coins = 1 }, false) == nil)
		assert(SessionLock.save(nil, "A", 1001, { coins = 1 }, false) == nil)
	end,
	["the final save releases the lock in the same write"] = function()
		local rec = { data = {}, lock = { owner = "A", at = 1000 } }
		local out = SessionLock.save(rec, "A", 1001, { coins = 2 }, true)
		assert(out and out.lock == nil and (out.data :: any).coins == 2)
	end,
	["claim does not mutate the input record"] = function()
		local rec = { data = {}, lock = { owner = "B", at = 100 } }
		SessionLock.claim(rec, "A", 1000, LEASE)
		assert(rec.lock.owner == "B")
	end,
}
