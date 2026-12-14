--!strict
local ReceiptLedger = require("./ReceiptLedger")

local function make(over: any?)
	local state = { grants = 0, saves = 0, ledger = {} :: { any } }
	local args = {
		ledger = state.ledger,
		purchaseId = "P1",
		playerPresent = true,
		profileLoaded = true,
		grant = function()
			state.grants += 1
			return true
		end,
		save = function()
			state.saves += 1
			return true
		end,
		now = 100,
		cap = 3,
	}
	if over then
		for k, v in over do
			(args :: any)[k] = v
		end
	end
	return state, args
end

return {
	["a normal purchase grants once, records, saves, acknowledges"] = function()
		local s, a = make()
		assert(ReceiptLedger.process(a :: any) == "Granted")
		assert(s.grants == 1 and s.saves == 1 and #s.ledger == 1)
	end,
	["a redelivered receipt never grants twice"] = function()
		local s, a = make()
		ReceiptLedger.process(a :: any)
		assert(ReceiptLedger.process(a :: any) == "Granted")
		assert(s.grants == 1)
	end,
	["player absent -> not processed, nothing granted"] = function()
		local s, a = make({ playerPresent = false })
		assert(ReceiptLedger.process(a :: any) == "NotProcessedYet")
		assert(s.grants == 0)
	end,
	["profile not loaded -> not processed, nothing granted"] = function()
		local s, a = make({ profileLoaded = false })
		assert(ReceiptLedger.process(a :: any) == "NotProcessedYet")
		assert(s.grants == 0)
	end,
	["a failed save is never acknowledged, and the retry does not grant again"] = function()
		local fail = true
		local s, a = make({
			save = function()
				return not fail
			end,
		})
		assert(ReceiptLedger.process(a :: any) == "NotProcessedYet")
		assert(s.grants == 1 and #s.ledger == 1)
		fail = false
		assert(ReceiptLedger.process(a :: any) == "Granted")
		assert(s.grants == 1)
	end,
	["a grant that returns false records nothing"] = function()
		local s, a = make({
			grant = function()
				return false
			end,
		})
		assert(ReceiptLedger.process(a :: any) == "NotProcessedYet")
		assert(#s.ledger == 0)
	end,
	["a grant that throws records nothing"] = function()
		local s, a = make({
			grant = function()
				error("boom")
			end,
		})
		assert(ReceiptLedger.process(a :: any) == "NotProcessedYet")
		assert(#s.ledger == 0)
	end,
	["a save that throws is not acknowledged"] = function()
		local _, a = make({
			save = function()
				error("datastore down")
			end,
		})
		assert(ReceiptLedger.process(a :: any) == "NotProcessedYet")
	end,
	["the ledger keeps the newest ids by count"] = function()
		local ledger = {}
		for i = 1, 5 do
			ReceiptLedger.record(ledger, "P" .. i, i, 3)
		end
		assert(#ledger == 3 and ledger[1].id == "P3" and ledger[3].id == "P5")
	end,
	["sanitize drops malformed entries"] = function()
		local out = ReceiptLedger.sanitize({ { id = "a", at = 1 }, { id = 5 }, "x", { at = 2 } })
		assert(#out == 1 and out[1].id == "a")
		assert(#ReceiptLedger.sanitize(nil) == 0)
	end,
}
