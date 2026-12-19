---
name: bench
description: >-
  Harden a plan, roadmap or spec by sending it to independent models as hostile critics, fixing only
  what blocks the goal, and stopping as soon as nothing blocking is left. Use when the user says
  "/bench", "bench this plan", "harden this roadmap", "tear this plan apart" or wants a plan
  stress-tested before building. For documents, not code, and not for a single quick opinion.
---

# Bench: good enough to reach the goal, then stop

Critics attack the document, you fix what prevents the goal, and you stop. The last few percent of
polish cost more than they return.

This skill uses the panel in the `council` skill, including its privacy rules: everything you send
leaves the machine. Below, `COUNCIL` is `<skills directory>/council/scripts/council.py`.

## 1. Set up

Write the goal in one line first: **what must be true for this to have worked**. It is the ruler for
every severity. Without it, "critical" means "I do not like it" and the run never ends.

```
bench/<topic>/
  ground-truth/*.md   measured facts; you never edit these during a run
  plan.md             the clean current version
  ledger.md           findings and decisions; never sent to the panel
  history/  rounds/
```

If there is no ground truth, say so: findings will be opinions that nothing can disprove.

`plan.md` must read as if it had always been this way: no changelog, no "round 2 found", no replies to
critics. A document that shows its own history tells the next critics what to think.

## 2. Ask whether, before how

Send `templates/kill-round.md` with the ground truth and the plan. It asks whether this is worth
building, and at what size. Do it first; after several rounds of polishing nobody asks honestly.

Bring the user the spread of verdicts and the arguments on both sides. **The user decides**: build it,
build less, build something else, or stop. Do not settle it by majority.

## 3. Run a round

1. Save `plan.md` as `history/plan-vN.md`.
2. Build the question from `templates/round-1.md`, or `templates/round-n.md` for later rounds, with the
   goal at the top.
3. Run:

   ```bash
   python3 COUNCIL --question-file question.md --context ground-truth/*.md plan.md --out rounds/rN.md
   ```

   Leave `ground-truth/*.md` out if there are no such files.

4. The round counts only with at least three answers from three labs. A failed seat did not look; it did
   not agree. From round 3, replace one or two seats, because a fixed panel converges on itself.
5. **Verify before you triage.** Check each claimed blocker against the document and the ground truth. A
   finding they contradict is invalid. If most blockers fail this check, the round was noise.
6. Triage against the goal:
   - **S1**: the goal is not reached. Only these hold the door.
   - **S2**: the goal is reached, but the result is clearly worse. Fix it if it is cheap.
   - **S3**: polish. Write it down and leave it.
7. Record each finding in the ledger (`templates/ledger.md`). Rejecting one needs a specific fact, not
   "seems minor".
8. Rewrite the document. Set a length limit before round 1. If the document outgrows it for reasons
   other than S1 fixes, the user decides whether to accept the growth.

Never tell the panel what earlier rounds found or what you changed.

## 4. Stop

- **DONE**: a valid round with at least four answers from three labs has no S1. One such round is
  enough. Read the answers to establish this; do not count headings, because critics often write a
  blocker as plain prose.
- **STALL**: an S1 returns after you fixed it. Put the disagreement to the user.
- **BUDGET**: five rounds. An open S1 makes it a STALL.
- **INVALID**: the panel cannot be assembled twice in a row.

Before you declare DONE, show the user the open S2 and S3 findings and every S1 you rejected, with the
reason. Say it plainly: no blocking findings are left, which does not mean the document is perfect.
