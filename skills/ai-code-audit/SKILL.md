---
name: ai-code-audit
description: Audit repositories, diffs, and rapidly generated code for AI-slop, vibe-code drift, semantic plausibility bugs, duplicated logic or config, monolith files, dangerous defaults, hidden side effects, weak or cross-repo contracts, migration and rollout hazards, destructive data-retirement scope, state/data integrity risk, broad exception swallowing, dead prototype paths, hallucinated dependency or API risk, test/CI/reproducibility gaps, observability gaps, false-green release checks, and plan-code drift. Use when code appears heavily AI-generated, after large prompt-written diffs, during stabilization or code review, or when Codex should proactively sanity-check a repo and return findings plus a staged repair and verification plan without auto-fixing anything.
---

# AI Code Audit

Detect likely AI-generated code risks, confirm them with evidence, and return a repair plan. Do not auto-fix unless the user explicitly asks for implementation after the audit.

Core standard: AI code should be judged by proof, not vibes. Every meaningful finding should identify the source of truth, affected runtime paths or contracts, verification evidence, and what old path should be removed, quarantined, or explicitly retained.

## Default Behavior

- Start with a repo-wide scan before reading random files deeply.
- Treat scanner output as a lead list, not final truth.
- Establish the canonical scan scope before interpreting duplicate or dead-code signals.
- Confirm each important finding in the code before presenting it.
- Separate evidence from inference.
- Evaluate risk across six lanes: correctness, architecture, contracts, safety, verification, and operations.
- Prioritize state, auth, money, inventory, migration, and workflow risks over cosmetic cleanup.
- Treat runtime integration retirement and historical-data deletion as separate scopes requiring separate evidence and authorization.
- Treat retirement as a cross-surface proof problem: source deletion alone does not prove that routes, jobs, deploy config, image contents, effective env, state writers, sibling callers, or live processes are gone.
- Prefer a staged repair plan over speculative refactors.
- Translate user completion verbs into a terminal-state matrix before release work; do not leave an open PR or non-canonical deployment behind when the authorized outcome is to finish, ship, or close the work.
- Say explicitly that no fixes were applied.

## Proactive Invocation

If you are already working in a repo, invoke this skill even without an explicit request when the context shows signs such as:

- several very large source files or templates
- many near-duplicate modules or scripts
- config or env keys repeated across many files
- tests or diagnostics that hit live APIs
- many broad `except Exception` blocks
- multiple competing entrypoints or legacy paths
- type/schema/API/event/env drift
- page or route files bypassing feature/domain layers
- CI workflows that are red, cancelled, skipped, or non-reproducible
- dependency or API claims that look generated or unfamiliar
- large AI-written diffs landing with little or no test coverage

## Workflow

### 1. Map the repo

- Identify the main runtime, tests, scripts, templates, and state files.
- Note whether the repo looks productized or still prototype-heavy.
- Identify the dominant source-of-truth surfaces: schema, types, API contracts, state machines, config modules, docs, migrations, and CI.
- Inventory Git branches, worktrees, generated output, sibling producers/consumers, deploy config, and the current runtime identity when they are in scope.
- If a repo has its own AI-code quality/audit standard, use it as the local policy before the generic taxonomy.

### 2. Run the scanner

Run:

```bash
python3 <directory of this SKILL.md>/scripts/scan_ai_code_audit.py --tracked <repo-or-subtree>
```

Use the tracked-file pass as the canonical baseline. It excludes untracked worktree mirrors and generated output that can inflate duplicate, dead-code, network-test, and config-scatter findings. If exact `HEAD` truth is required in a dirty checkout, scan a temporary `git archive HEAD` snapshot. Then inspect the working diff or requested files separately. Never silently combine canonical code, mirrors, generated artifacts, and abandoned worktrees into one finding set.

If you are auditing a diff, scan the full tracked repo first, then read the changed files directly.

### 3. Confirm the hotspots

Prioritize:

- dangerous runtime defaults
- live side effects
- semantic plausibility bugs and missing edge cases
- workflow bypasses around auth, state machines, store scoping, money, inventory, and audit trails
- type/schema/API/event/env contract drift
- error swallowing
- monoliths
- config scatter
- test, CI, reproducibility, and observability gaps
- dependency, package, API, CLI, and local-helper hallucination risk

When migrations, sibling services, auth, or deployment are involved, read `references/release-and-contract-proof.md` and apply its boundary and closeout checks. In particular:

- compare exact real producer payload/header builders with consumer validation; do not infer compatibility from parallel fixtures or docs
- check migration ordering, checksums, old/new writer overlap, backup/rollback boundaries, and release-command behavior
- for destructive data work, inventory exact tables, row classes, filters, estimated counts, inbound/self-referencing foreign keys, child-side indexes, archives, and pre/post invariants before recommending execution
- treat HTTP 200 alone as insufficient; verify response semantics, readiness, exact revision/image identity, migration parity, logs, and a real consumer boundary when safe
- distinguish merged, built, deployed, and verified; also inspect the actual deploy build context and effective runtime environment when ignored files, generated artifacts, or staged secret changes can drift from the Git SHA
- for behavior-preserving monolith extraction, freeze route/import/auth/response and side-effect contracts with characterization tests before moving code; line-count reduction is not completion proof
- for retired side-effect paths, prove both absence and ownership: no executable callers across source/runtime surfaces, one named canonical owner remains, and bounded post-release counters show the retired effect did not occur
- derive soak duration and sampling cadence from the repository's runtime contract or failure mode; require time-based proof when leaks, checkpoints, queues, retries, or long-lived readers cannot be validated by one snapshot
- interpret readiness, aggregate health, worker heartbeats, and backlog as separate signals; investigate transient degradation across at least one full worker cycle instead of either ignoring it or widening a staleness threshold to hide slow work
- compare secret names or platform digests, never secret values; prefer a non-mutating authenticated negative probe when it can distinguish auth failure from body validation
- prove trust-domain separation, not only credential presence: credential A must fail on domain B while credential B succeeds, and production fallback chains must not silently collapse cron, operator, admin, or public API roles
- test advertised-to-executable closure: every identifier, capability, route, or canonical object emitted by discovery/search/list endpoints must be accepted by its intended downstream compare/optimize/execute path with consistent identity and eligibility semantics
- inventory the full deployed resource graph, not only resources managed by the main deploy command: scheduled/standby/one-shot machines, workers, release jobs, external cron callers, and detached services must be checked for orphan commands, stale images, removed endpoints, and secret drift
- make release validators prove they can fail: exercise a known-stale digest, missing resource, wrong credential, degraded body, or equivalent negative fixture before trusting a green validator; compare the active canonical resource directly instead of accepting membership in a mixed set containing stale artifacts
- verify effective process privilege from the live child process tree or `/proc`, not only from platform startup logs; a root init/Tini launcher is distinct from an application worker that failed to drop privileges
- verify CI trigger coverage for the actual publication path and exact SHA, then inspect warnings from action runtimes/tooling instead of treating a green conclusion as warning-free proof
- make the deterministic test harness satisfy required startup config with isolated test values; do not weaken a fail-closed production guard merely to make test collection pass

Read the flagged files before elevating a scanner hint into a real finding.

### Destructive and retirement scope gate

Before recommending or implementing an integration retirement, cleanup, purge, or destructive migration:

- separate runtime teardown, prevention of new writes, attribution cleanup, imported source-row deletion, canonical fact deletion, and archive/object deletion
- write an exact deletion contract: tables or storage, predicates, estimated counts, retained data classes, foreign-key paths, backup/rollback boundary, and post-change invariants
- preserve customer/contact facts, business history, provenance, and source archives by default unless the user explicitly authorizes deleting those classes
- never infer permission to delete historical data from requests such as “remove,” “retire,” “stop using,” or “clean up” an integration
- treat generic buckets, archive storage, and shared credentials as retained until exclusive ownership by the retired integration is proven
- if a destructive statement times out inside an atomic transaction, verify rollback and unchanged invariants; do not report partial success or silently retry at larger scale

### 4. Classify the findings

Group findings into these lanes:

- Correctness
- Architecture
- Contracts
- Safety
- Verification
- Operations

For each non-trivial finding, capture:

- Source of truth: which file, schema, test, doc, or runtime path should govern?
- Blast radius: which callers, routes, jobs, data contracts, or workflows are affected?
- Verification: what command, test, probe, grep, or inspection proves the issue?
- Lifecycle: should the old path be deleted, quarantined, documented, or left with a removal condition?
- Authorization boundary: does the requested scope permit runtime cleanup, data deletion, both, or neither?
- Transition safety: can old and new writers, schemas, images, or consumers overlap safely during rollout?
- Completion proof: which CI, image, readiness, migration, backup, log, and live-boundary evidence is required before saying done?
- Negative proof: which removed routes, imports, jobs, env names, processes, state files, delivery attempts, or side-effect events must remain absent, and for what observation window?

### 5. Return plan-only output

Return:

- findings first, ordered by severity
- a staged repair plan
- explicit verification and rollout gates for high-risk findings
- open questions or assumptions
- a brief note that no code changes were made

Do not jump straight from smell detection to code edits.

## Review Rules

- Do not call every odd pattern a bug. Mark weak signals as heuristics.
- Do not recommend harmonizing duplicated code until you identify the intended source of truth.
- Do not bury operational risks inside a generic summary.
- Do not trust README or comments over the running code path.
- Do not trust consumer and producer tests that duplicate one another; inspect at least one exact boundary artifact from the real sibling implementation.
- Do not call a release healthy from status code alone; parse the body and align source SHA, CI SHA, image identity, readiness, and migration state.
- Do not equate merged with shipped. A failed release can leave unsafe code on `main` while production remains unchanged; report and remediate both states separately.
- Do not equate a deployed feature branch with canonical closeout. If merge creates a new SHA, require post-merge CI/deploy proof or a bounded Git-tree equivalence proof as defined in `references/release-and-contract-proof.md`.
- Do not call an open PR “fully closed” when the user authorized and requested terminal completion; stop at review only when that gate was explicit.
- Do not trust a source SHA alone when the deploy builds a dirty working tree. Inspect ignored/generated build-context artifacts and the resulting image or container inventory.
- Do not let an unrelated staged secret or environment change hitchhike on the next deploy; compare intended config changes with effective runtime values without printing secrets.
- Do not call a timed-out live integrity probe a pass or a corruption signal. Terminate orphan probes, verify process cleanup and service health, and report the check as bounded or inconclusive.
- Do not treat local housekeeping failure as production failure, but do report it separately instead of claiming total cleanup.
- Do not delete a branch, worktree, checkout, bucket, or archive that contains unique untracked data until equivalence or retention is proven.
- Do not trust AI-generated dependency names, API names, or config keys without verification.
- Do not treat passing type checks as proof of domain correctness.
- Do not delete code based on import grep alone when dynamic routes, raw SQL, external callers, or operational scripts may exist.
- Do not call a retired path deleted until its source, route/CLI registration, scheduler/supervisor wiring, deploy/image/env surface, sibling callers, durable state writers, and runtime processes have been checked as applicable.
- Do not assume the primary deploy updated detached schedulers, standby machines, one-shot jobs, or external cron resources; enumerate their effective image digests and commands separately.
- Do not trust a green audit/release helper until a controlled negative case makes it fail with a non-zero result.
- Do not accept a discovery/search result as a valid contract merely because it serializes; prove the same exact identity is usable by the downstream action it advertises.
- Do not treat one green health response as soak proof, or one transient degraded response as a failure. Sample across the relevant cadence and reconcile readiness, worker state, backlog, logs, and progress counters.
- Do not hide auth, data integrity, migration, CI, or supply-chain risk inside "cleanup."
- Do not add a dependency to satisfy hallucinated code unless the user explicitly approves it.

## Common Problem Families

Use `references/quality-standard.md` for the portable audit standard and `references/taxonomy.md` for the detailed checklist and default planning moves.

The most common AI-code failure families are:

- semantic plausibility bugs
- monolith orchestration files
- duplicated logic and duplicated config
- dead prototypes and parallel implementations
- dangerous production defaults
- top-level side effects
- weak dict or JSON contracts
- type/schema/API/event/env contract drift
- workflow bypasses around auth, state machines, store scoping, and auditability
- broad exception swallowing
- non-atomic state writes and concurrency hazards
- dependency, package, API, CLI, or local-helper hallucination risk
- test suites that touch live systems or mock the behavior under review
- CI and reproducibility failures
- observability gaps
- docs, plans, or prompts drifting from code truth
- repository-scope contamination from worktree mirrors or generated output
- cross-repo producer/consumer contract drift
- migration transition and rollback hazards
- destructive retirement and historical-data retention drift
- source-SHA/build-context and staged-config drift
- false-green health checks and incomplete release proof

## Resources

- Scanner: `scripts/scan_ai_code_audit.py`
- Quality standard: `references/quality-standard.md`
- Taxonomy: `references/taxonomy.md`
- Release and contract proof: `references/release-and-contract-proof.md`
- Research notes: `references/research-notes.md`
