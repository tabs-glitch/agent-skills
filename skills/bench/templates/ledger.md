# Findings ledger: <topic>

This file is never sent to the panel.

Goal: <one line>
Version: vN. Valid rounds: M. Length: A lines at v1, B lines now. Limit: L.

## Round N, plan vN, X answers / Y failed

| ID | Severity | Finding | Type | Seats | Verified against | Decision | Reason |
|---|---|---|---|---|---|---|---|
| N.1 | S1 | <short name> | NEW | <models> | <fact or section> | accepted | <the fix> |
| N.2 | S2 | <short name> | RECUR of 2.1 | <models> | <fact or section> | rejected | <the fact that disproves it> |

Type: NEW, RECUR (the earlier fix did not work), or CAUSED BY (one of our own fixes created it).
Decision: accepted, rejected (needs a disproving fact), or deferred (goes into the plan's risks).

## Changes to the plan in this round

- <change>, closes N.1
- lines added by S1 fixes: <n>; lines added by everything else: <n>

## Stop check

Valid round: yes/no. Open S1: <n>. Returned S1: <n>. Result: continue / DONE / STALL / BUDGET / INVALID
