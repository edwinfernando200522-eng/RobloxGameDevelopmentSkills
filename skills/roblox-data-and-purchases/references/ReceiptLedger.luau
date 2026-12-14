--!strict
-- Grant-exactly-once decision for developer-product receipts. Pure: the caller injects the grant and save
-- functions, so every branch is testable headless. Reference implementation for roblox-data-and-purchases.
-- Not executed in the authoring environment: run ReceiptLedger.spec.luau before relying on it.

local ReceiptLedger = {}

export type Entry = { id: string, at: number }
export type Decision = "Granted" | "NotProcessedYet"
export type Args = {
	ledger: { Entry }, -- the profile's own table; mutated in place so grant and id stay together
	purchaseId: string,
	playerPresent: boolean,
	profileLoaded: boolean,
	grant: () -> boolean, -- must not yield; must validate before changing anything
	save: () -> boolean, -- saves NOW under the session lock; true only if the write landed
	now: number,
	cap: number, -- newest N ids kept (count, never age)
}

ReceiptLedger.KEY = "Receipts"

function ReceiptLedger.has(ledger: { Entry }, id: string): boolean
	for _, e in ledger do
		if e.id == id then
			return true
		end
	end
	return false
end

--- Append the id and trim the oldest entries so at most `cap` remain.
function ReceiptLedger.record(ledger: { Entry }, id: string, at: number, cap: number)
	table.insert(ledger, { id = id, at = at })
	while #ledger > cap do
		table.remove(ledger, 1)
	end
end

--- Drop malformed entries loaded from a save (call from SaveData.sanitize).
function ReceiptLedger.sanitize(raw: any): { Entry }
	local out: { Entry } = {}
	if type(raw) ~= "table" then
		return out
	end
	for _, e in raw do
		if type(e) == "table" and type(e.id) == "string" and type(e.at) == "number" then
			table.insert(out, { id = e.id, at = e.at })
		end
	end
	return out
end

function ReceiptLedger.process(a: Args): Decision
	if not a.playerPresent or not a.profileLoaded then
		return "NotProcessedYet"
	end

	if not ReceiptLedger.has(a.ledger, a.purchaseId) then
		local ok, granted = pcall(a.grant)
		if not ok or granted ~= true then
			return "NotProcessedYet" -- nothing recorded: a retry may grant
		end
		-- no yield between the grant and the record
		ReceiptLedger.record(a.ledger, a.purchaseId, a.now, a.cap)
	end

	-- Already granted (this call or an earlier one): make sure it is durable before acknowledging.
	local saved, ok = pcall(a.save)
	if saved and ok == true then
		return "Granted"
	end
	return "NotProcessedYet" -- grant + id stay in memory together; redelivery cannot grant twice
end

return ReceiptLedger
