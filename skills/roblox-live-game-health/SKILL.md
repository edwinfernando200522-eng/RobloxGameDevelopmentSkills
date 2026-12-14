---
name: roblox-live-game-health
description: Make a Roblox launch measurable and keep a live game healthy with evidence. Use for onboarding and progression funnels wired to analytics with proof that every step is instrumented, headless pace simulation to find the progression wall before players do, contextual tutorials, fair shop checks, feedback mailboxes, reading analytics honestly (retention, funnel, economy, purchases), health checks, tune loops with predictions, and before-publish release gates.
---

# Roblox Live Game Health

Goal: know **where players quit, why, and what to change first** - and prove each change helped. Never answer "how is the game doing" from memory.

## 1. Contract first (one source of truth)

Write a small data file (for example `design/liveops.json`) and generate the in-game config from it so they cannot drift:

- place, universe and test place ids; every DataStore base name;
- **onboarding:** at most ~7 steps, step 1 is always `Join`, each with a target time; the first time the core loop *pays out* lands within ~90 s. Over budget? Cut steps and teach the rest contextually;
- **funnels:** a handful of progression funnels with named steps (key them from the game's own config lists so keys cannot drift);
- currencies, transaction types, custom events;
- feedback and pacing settings.

## 2. Instrument, and prove it

- Wire each funnel step to `AnalyticsService` (funnel, economy and custom events) and also to a saved **funnel ledger** per player (last step reached) so cohorts can be read from saves.
- **Wiring gate:** a script that fails if any contract step has no call site (or has two). "Instrumented" means a gate proved it.
- Log economy flows (sources and sinks) with consistent transaction types; log first-purchase timing and offer impressions.
- Never put secrets or personal data in events.

## 3. Pace before players do

A headless **pace simulator** plays a fresh player minute by minute from config (income, costs, upgrades, rebirths, rewards) and flags the **minute-10 wall**: stretches where the next meaningful purchase takes too long, where currency piles up with nothing to buy, or where one resource gates everything. Run it with and without purchases to catch an economy that only works if the player pays. Gate on the report.

## 4. Teach once, when needed

Contextual tutorials: each system is taught **once, the first time it is needed**, with a short card and a dismissal that persists in the save. No instruction wall at join. Specs: shown once, not shown again after completion, not shown during combat or loading.

## 5. Shop gate

Check the price ladder read from the real config: clear anchors, no pay-to-win power that breaks fairness, no cash packs that bypass the loop, odds tables disclosed for random rewards, purchases routed through the exactly-once handler (`roblox-data-and-purchases`). Open policy questions are **HOLDs** and must be resolved before release (`check --release` fails while any HOLD stands). Verify current Roblox monetisation and advertising policy from official sources.

## 6. Feedback loop

A small in-game feedback mailbox saved server-side, a report script that clusters notes, and a rule that player feedback becomes ranked work items, not a vibe.

## 7. Health check (always all three together)

1. **Analytics** pulled live from the platform's analytics API or the dashboard export (retention, concurrent, session length, conversion), compared to benchmark bands; once the game has enough daily users, prefer the platform's own similar-game benchmark band.
2. **Saves**, read-only: onboarding funnel by release cohort, progression funnels, currency distribution, purchases, open changes before/after. Exclude developer and test accounts.
3. **Feedback** since the last check.

Then rate each metric, state **how sure you are** (sample size, cohort age, data gaps), and name the **single most valuable next change**.

Rules: never ask for or accept an API key pasted in chat; keys live in environment variables or a secret store, with read-only scopes, never printed. Analytics read scopes only; never call write endpoints (campaign creation, budget changes) on the user's behalf.

## 7b. Honesty rules

- Small samples and young cohorts get wide error bars; say so.
- Benchmarks that are inferred rather than measured are labelled inferred.
- Correlation from one cohort is a hypothesis for the tune loop, not a conclusion.

## 8. Tune loop

For every change record: the funnel step or metric, what it was, the hypothesis, the exact edit, and a **prediction** (what should move, by roughly how much, by when). At the next review compare prediction to result, keep or revert, and log it. One change per step where possible so effects are attributable.

## 9. Release gates

- Wiring gate green; pace gate green; shop gate green with no HOLDs; no client-trusted purchase or reward; data session locking verified; text filtering verified; mobile checked; performance budgets met; rollback plan written; publish only when asked.
- After release: monitor server errors, retention drops, purchase failures and feedback for the first 24-72 hours, and keep a rollback ready.

## 10. Output expected

A dated review file: metrics with bands, confidence, funnel drop-offs, economy observations, feedback themes, and a ranked change list with predictions.
