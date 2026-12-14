---
name: roblox-data-and-purchases
description: Build Roblox persistence and Robux purchases that never lose or duplicate value. Use for DataStore save/load, session locking, autosave, BindToClose, teleport and rejoin races, migrations, developer products and game passes (ProcessReceipt / BindReceiptHandler), economy grants, anti-dupe, trading, leaderboards (ordered stores), and any "player lost progress", "got items twice" or "paid and got nothing" report.
---

# Roblox Data and Purchases

Data-loss bugs share one shape: **nothing errors, and the wrong snapshot quietly wins.** Every DataStore call is a network request that can fail, be throttled, or race another server.

## 1. Single writer

Exactly one module (`DataService`) touches `DataStoreService`. Other systems get the loaded profile table and change it **in memory**; DataService decides when it is written. Two writers on one key is the most common cause of rollbacks. Before writing save code, search the project for `DataStoreService`, `GetDataStore` and any profile library (ProfileStore etc.); if one exists, extend it - never add a second writer.

## 2. Rules

1. Key by `UserId` (`"Player_" .. userId`), never by name.
2. `pcall` every call. **A failed load is a network failure, not a new player.** Mark the session not-loaded and refuse to save it, or defaults overwrite real progress at the next autosave. Gate saves on "load succeeded", not "load did not error".
3. Load on `PlayerAdded`; save on `PlayerRemoving`, in `game:BindToClose`, and on an autosave timer (60-120 s, from Config). Never save on every value change.
4. Write with `UpdateAsync` plus a **session lock**. Every `SetAsync` on a player key needs a written reason.
5. **The `UpdateAsync` callback is pure.** It cannot yield, Roblox may run it more than once, and returning `nil` cancels the write. Never grant, fire remotes or increment counters inside it; act after it returns, using a flag set by the *last* callback run.
6. In `PlayerRemoving`, read everything you save **before the first yield**. The Player is torn down soon after.
7. Only JSON-like data persists. Convert `Vector3`, `CFrame`, `Color3`, Instances to plain tables. NaN and infinity do not survive a round trip: sanitise before saving.
8. Players already in the server when your service starts never fire `PlayerAdded`: loop `Players:GetPlayers()` once after connecting.
9. Version the schema and write `migrate` as a pure, spec'd function. Decide the old-shape rule in code, not at runtime by guessing.

## 3. Session locking

A player can be in two servers briefly (teleport, fast rejoin, a crashed server that has not let go). Both load, both save, last blind write wins. A lock makes one server the owner of a key.

- Record shape: `{ data = ..., lock = { owner = sessionId, at = os.time() } }`.
- **Claim** inside `UpdateAsync`: refuse (return `nil`) if another owner's lease is still live; otherwise stamp yourself.
- **Save** only while you still own the key; the final save releases the lock **in the same write**. A server that lost the lock must never write its stale snapshot.
- Lease >= 3x the autosave interval (60 s autosave -> 300 s lease); each autosave refreshes it.
- Session id from `HttpService:GenerateGUID(false)`, not `game.JobId` (empty in Studio).
- Claim blocked: retry 3x with backoff (~2, 4, 8 s), then kick with a plain message or load read-only. **Never load defaults and carry on.**

Reference: `references/SessionLock.luau` + `SessionLock.spec.luau`.

## 4. Purchases: grant exactly once

A receipt handler fails two ways, both costly: it **grants twice** or it **takes Robux and grants nothing**. Neither throws.

Set `ProcessReceipt` (or one `BindReceiptHandler` family - never half-migrate) **once, at the top level of one server Script, before anything yields**. A place with no callback auto-acknowledges receipts and an acknowledged receipt can never be fetched again. The callback itself waits for the data service.

Decision order (`ReceiptLedger.process` encodes it):

1. Player not in this server -> `NotProcessedYet` (Roblox redelivers on join).
2. Wait for the profile (up to ~30 s while the player stays). Pending receipts arrive on join, usually before data loads, and there is **no time-based retry**: an early `NotProcessedYet` can strand a purchase until the next purchase or rejoin.
3. No profile -> `NotProcessedYet` (also the two-server case: the lock means only one server holds a profile).
4. `PurchaseId` already in the profile's ledger -> do not grant again; go to step 6.
5. **Grant, then record the PurchaseId, with no yield between.** Unknown product, a throwing handler, or one returning false -> `NotProcessedYet`, nothing recorded.
6. **Save now under the session lock.**
7. Return `PurchaseGranted` **only if that save landed**; else `NotProcessedYet`. Grant and id stay in memory together, so a redelivery can never grant twice.

Why the ledger is mandatory: Roblox can redeliver a receipt whose `PurchaseGranted` failed to record on its backend. Without the id saved in the same write as the grant, redelivery grants again. **Cap the ledger by count (newest ~100), never by age** - old unresolved receipts can still return.

Game passes: check ownership on the server, mirror it to a server-set attribute for UI, handle mid-session purchase via `PromptGamePassPurchaseFinished` plus an ownership re-check.

After writing the handler, run Roblox's `rbx-process-receipt-misuse` audit skill over it if the Studio MCP serves it. Fix every finding before shipping.

Reference: `references/ReceiptLedger.luau` + `ReceiptLedger.spec.luau`.

## 5. Economy grants and math

- Every grant is **idempotent and server-side**: computed from config and server state, never from a client number.
- Validate before changing anything; a grant must not yield halfway through.
- Keep a bounded transaction log (who, what, amount, source, time) for support and anti-dupe forensics.
- Trading and gifting: two-phase and atomic (both sides locked, validated, committed in one server step; if either save fails, neither side changes). Never let items exist in two inventories at once.
- Big-number games: use a bounded representation, display with suffixes, clamp and sanitise before save.
- Randomised paid rewards need disclosed odds and must follow current Roblox policy (verify).
- Ordered stores (leaderboards): write on a throttle, not per change; treat as eventually consistent.

## 6. Throttling

DataStore requests have budgets. Batch saves, back off on failure, never loop unbounded retries, and avoid saving every player in the same frame (stagger autosaves).

## 7. Verification

1. Run the specs (`lune run test`) - lock claim/blocked/expired/lost-lock/release and every receipt branch.
2. Mutation check: make a failed save return "Granted" and confirm specs go red.
3. In Studio: join, change data, leave, rejoin (data intact); kill the server path (simulate failed load) and confirm saves are refused; two-client rejoin race; test product purchase while data still loading; redeliver the same receipt.
4. Check Output for DataStore warnings and request budget.

## 8. Anti-patterns

`SetAsync` without a reason; saving defaults after a failed load; granting inside `UpdateAsync`; a second place that writes the same key; keying by name; granting before the save lands; trusting a client price/amount; unbounded ledger or no ledger; setting `ProcessReceipt` after a yield.
