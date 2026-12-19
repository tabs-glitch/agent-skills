---
name: team-usa
description: >-
  Run a larger coding task as a team of agent CLIs from different labs: the agent that loaded this
  skill orchestrates, another one implements, and reviewers from a different lab check the result
  before merge. Use for work that spans several slices, touches production, migrations, money or
  contracts between repositories, or when the user says "/team-usa", "work with Codex", "you
  orchestrate", "run this autonomously". Do not use for one-line edits or questions without code.
---

# team-usa: one orchestrator, one worker, independent reviewers

**You are the host.** Whichever agent is reading this file orchestrates: Claude Code, Codex, Grok,
Cursor or Gemini. The other installed CLIs are your worker and your reviewers. They are peers, not
shell scripts.

Set these once. `HOST` is your own engine: `claude`, `codex`, `grok`, `cursor` or `gemini`.

```bash
TEAM="python3 <directory of this SKILL.md>/scripts/team.py"
HOST=<your engine>
```

In a shell that does not split variables (zsh), write the command out in full.

**If you were dispatched by another agent** (the variable `TEAM_DEPTH` is set), you are a worker or
a reviewer. Do the brief you were given and do not start a team of your own.

## When it pays

Use the team when a mistake costs more than another round: production, migrations, money, public
contracts, anything hard to undo. For a small local change, do it yourself.

Every dispatch and review sends code to another vendor under the user's own CLI login. If the user
has not already agreed to that for this repository, ask once before the first call.

## The loop

### 0. Ownership, before any code

If the task creates a persistent entity or a new outbound capability, find out who owns it already.
A duplicate found after implementation is a week thrown away. If the repository has an
`ownership.yaml`, read it; the format is in `references/ownership.example.yaml`. If the answer is
not there, say so. Do not invent an owner.

### 1. Slice

One slice is one logical change with a file set you can hold in your head. Give it its own branch
and git worktree. Before starting, check that the base is current, that no active branch edits the
same files, and that a new migration number is free on every branch. Never run two slices over the
same files at once.

### 2. Assign

```bash
$TEAM assign --host $HOST --probe   # asks each installed engine for one word, then assigns
```

- The worker comes from a different lab than you when one is available. You may also write the code
  yourself; then you are the worker, and you pass `--worker $HOST` to every review.
- **A reviewer never comes from the lab that wrote the code.** A reviewer is valuable because its
  blind spots differ, not because it is a second opinion.
- A reviewer marked `shares-host-lab` shares a lab with you. That is acceptable, but say so.
- Cursor runs models from several labs. Set `TEAM_MODEL_CURSOR` so its lab is known; otherwise it
  is never counted as independent. `TEAM_MODEL_CLAUDE`, `TEAM_MODEL_CODEX`, `TEAM_MODEL_GROK` and
  `TEAM_MODEL_GEMINI` work the same way.

### 3. Dispatch

Write the brief to a file first, in its own step. Include:

- the goal and the end state;
- boundaries: what must not change;
- what is already known about this code, including earlier failures;
- the exact gate commands, and the rule that a gate which could not start counts as not passed;
- an invitation to object: "if the plan does not hold, stop and say why".

Do not write a line-by-line script. Context and invariants help; dictated steps waste the worker.

```bash
$TEAM dispatch --host $HOST --worktree W --prompt brief.md --report report.md
```

Run it in the background if your shell has a time limit. The command closes stdin, because an agent
CLI waiting on an open stdin looks exactly like one that is thinking. Exit code 5 means the slice
was not completed, whatever files it left behind. Exit code 0 means only that the worker finished
normally; whether the work is done is for steps 4 and 5 to show.

### 4. Read the report

Read it before the diff. Give every deviation, caveat and objection an explicit answer. Treat "tests
pass" as a claim and run the gates yourself:

```bash
$TEAM gates W "npm test" "npx tsc --noEmit"
```

There are three results, not two: PASS, FAIL and NOT RUN. NOT RUN is never green.

### 5. Review

```bash
$TEAM roles W --base origin/main                                  # roles this diff needs
$TEAM review --host $HOST --worker WORKER --role ROLE --worktree W --task brief.md --claims report.md
$TEAM verdicts --worktree W
```

Run the selected roles in parallel. The selector is a keyword heuristic: add a role when you know of
a risk it missed.

| Role | Question it answers |
|---|---|
| `regression-auditor` | Who else depends on what changed? |
| `data-steward` | What happens to existing data, and can it be undone? |
| `observability` | If this fails in production, who finds out? |
| `boundary-values` | What happens at zero, empty, maximum and midnight? |
| `runtime-reality` | Which assumption does the real environment break? |
| `ownership-boundary` | Does this duplicate something another system owns? |

Each reviewer works in a disposable clone, because a CLI's "read-only" mode often limits its edit
tools and not its shell. The clone protects your worktree; it is not a security sandbox for the rest
of the disk. Files ignored by git, such as `.env`, are not copied; everything git
tracks is. Other programs' secret-looking environment variables are withheld. Verdicts are tied to the exact state of
the worktree, so a fix always needs a new review. A commit also counts as a
new state: commit the slice first, then review it.

### 6. Decide

- **BLOCK**: do not merge. Check each finding against the code. Send the confirmed ones back as a
  fix brief: the finding, the scenario and the boundaries, not the implementation.
- **WARN**: your decision. Write down why you rejected a finding.
- **UNKNOWN or MISSING**: not reviewed. This is never the same as clean.
- **CLEAR** on every role and green gates: ready to merge.

A fix is checked by a fresh review, never by the agent that wrote it. If you believe a BLOCK is
wrong, show the evidence to the user. You cannot clear it yourself.

## When no independent reviewer is available

Do not substitute a model from the worker's lab: that looks like independent review and hides that it
is not. You may walk through the checklists in `roles/` yourself; `boundary-values` and
`runtime-reality` suit this best. Report it plainly as "reviewed by the orchestrator, no independent
review", and do not use it to clear a BLOCK.

## Stop and ask the user

- a production migration, deletion, spending, or a changed contract between systems, unless the user
  has already approved it;
- two requirements that contradict each other;
- an entity with no known owner;
- merge or deploy, if the repository's rules do not already allow it.

Otherwise keep going to the next slice.
