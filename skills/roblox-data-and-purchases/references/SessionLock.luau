--!strict
-- Pure session-lock decisions for a DataStore record shaped { data = any?, lock = { owner, at }? }.
-- Reference implementation for roblox-data-and-purchases. Not executed in the authoring environment:
-- run SessionLock.spec.luau before relying on it.
-- Use from inside UpdateAsync: `return SessionLock.claim(record, SESSION_ID, os.time(), LEASE)`.

local SessionLock = {}

export type Lock = { owner: string, at: number }
export type Record = { data: any?, lock: Lock? }

--- Claim ownership. Returns the record to write, or nil to CANCEL because another live server holds the key.
function SessionLock.claim(record: Record?, sessionId: string, now: number, lease: number): Record?
	local out: Record = if record then table.clone(record) else {}
	local lock = out.lock
	if lock and lock.owner ~= sessionId and (now - lock.at) < lease then
		return nil
	end
	out.lock = { owner = sessionId, at = now }
	return out
end

--- Save only while this session still owns the key.
--- release = true clears the lock in the SAME write (the final save on leave).
--- Returns nil when ownership was lost: never write the stale snapshot.
function SessionLock.save(record: Record?, sessionId: string, now: number, data: any, release: boolean): Record?
	if not record or not record.lock or record.lock.owner ~= sessionId then
		return nil
	end
	return {
		data = data,
		lock = if release then nil else { owner = sessionId, at = now },
	}
end

return SessionLock
