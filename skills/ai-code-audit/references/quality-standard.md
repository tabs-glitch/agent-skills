# AI Code Quality Standard

Use this standard when auditing AI-heavy repositories, diffs, and generated code. It is deliberately stricter than a normal style review because AI code often looks clean before it is trustworthy.

## Core Principle

AI code should be judged by proof, not vibes.

Every meaningful AI-authored change should answer four questions:

1. What is the source of truth?
2. What runtime paths and data contracts are affected?
3. What verification proves the behavior, not just compilation?
4. What old path was removed, quarantined, or explicitly kept with a reason?

If those answers are missing, the change carries verification debt.

## Audit Lanes

| Lane | Question | Typical failures |
|---|---|---|
| Correctness | Does it do the right thing for real inputs and edge cases? | plausible but wrong logic, missing corner cases, wrong input type, hallucinated object/helper/API, incomplete implementation |
| Architecture | Is there one clear implementation path? | duplicate logic, parallel implementations, god files, route-level business logic, premature abstractions |
| Contracts | Do types, schemas, payloads, configs, and external shapes agree? | enum drift, JSON-shape drift, status/name mismatch, env/config scatter, API response inconsistency |
| Safety | Can this corrupt production, money, inventory, auth, state, or audit history? | state-machine bypass, direct status mutation, missing tenant/store scoping, unsafe defaults, non-idempotent writes |
| Verification | Can we prove it works repeatedly? | mocks of the thing under test, skipped stubs, live-only tests, CI timeouts, unverified migration effects |
| Operations | Can the system be run, debugged, and maintained? | script lifecycle ambiguity, dead routes, plan-code drift, weak observability, dependency/build reproducibility gaps |

Before applying these lanes, establish scope truth. A filesystem scan polluted by nested worktrees, generated output, vendored trees, or abandoned task directories is not canonical evidence. Scan tracked code or a clean `HEAD` snapshot first, then inspect requested diffs and operational artifacts separately.

## Problem Families

### A. Duplicates and Parallel Implementations

Flag repeated business rules, helpers, parser logic, SQL shapes, JSON builders, role checks, formatters, and status maps.

Repair by identifying the source of truth first, migrating callers, then deleting or quarantining the shadow path.

### B. Dead Code and Dead Workflows

Dead code includes unused functions, routes, scripts, schema, docs, specs, handoffs, and tests no CI path can run.

Do not delete runtime-facing paths from grep alone when dynamic imports, raw SQL, external callers, scheduled jobs, or manual ops scripts may exist.

### C. Monoliths and God Files

Large files are not automatically wrong. Flag files that mix concerns or make future agents copy-paste instead of reason.

High-risk signs include page files with data access, feature files with unrelated exports, giant procedural seed scripts, and client components mixing transformation, filtering, dialogs, rendering, and side effects.

### D. Inconsistency and Contract Drift

Flag inconsistent error shapes, status codes, names, payloads, enum definitions, and domain messages.

Prefer derived types, schema-backed constants, edge conversion, and parity tests over handwritten duplicate unions.

### E. Incomplete Refactors and Split Truth

Old and new paths can coexist only with an owner, replacement path, and removal condition.

Ask: if a new caller is added tomorrow, which path should it use? If unclear, the refactor is not done.

### F. Premature Abstractions

Flag abstractions that do not protect a real invariant or remove meaningful duplication. Do not remove an abstraction just because it has one implementation if it guards an external, auth, payment, or persistence boundary.

### G. Defensive Overkill and Silent Fallbacks

Flag defensive code that hides real failures or makes impossible states look normal: broad catches, empty fallbacks, swallowed parse errors, or silent legacy fallback on critical paths.

Useful defensive code names the failure class it handles and preserves debugging context.

### H. Test Pathologies

Flag tests that create confidence theater: mocking the function under test, behavior-free snapshots, skip blocks with no unblock condition, live-service tests labeled as unit tests, and stale fixtures.

Separate unit, integration, e2e, live smoke, and one-off diagnostic checks.

### I. Config Sprawl

Flag repeated constants, env reads, magic numbers, URLs, role names, timeout values, tenant/store maps, and feature flags.

Parse and validate config once, then pass derived config downward.

### J. Migration Entropy

Flag drift between migrations, schema definitions, raw SQL, queries, and live assumptions.

Prove runtime usage before destructive migrations. Preserve data when needed.

### K. Semantic Plausibility Bugs

AI often writes code that satisfies examples but misses the real domain.

Look for wrong edge cases, wrong date inclusivity, wrong units, wrong input type, and incomplete generation.

### L. API and Dependency Hallucination

Flag packages, APIs, local helpers, flags, env vars, CLI commands, and cloud resources that are not verified against the repo or official docs.

Do not install a dependency merely to make hallucinated code compile unless explicitly approved.

### M. Security by Snippet

Functionally plausible generated code can still be insecure. Flag unsafe deserialization, missing signature checks, secrets in logs, overbroad tokens, shell execution with interpolated input, direct HTML injection, and client-trusted authorization.

### N. State and Data Integrity Risk

Flag code that bypasses domain mutation rules: direct status updates, missing ledger/audit trail, non-idempotent retries, unsafe concurrent writes, or missing tenant/store scoping.

These findings outrank readability cleanup.

### O. Observability Gaps

Flag important behavior that cannot be reconstructed later: mutations without actor/reason, context-free logs, silent background failures, and invisible fallback paths.

### P. Build, CI, and Reproducibility Debt

Flag delivery failures: red/cancelled CI, hardcoded build paths, hidden runtime dependencies, lockfile drift, and tests that pass only on the original machine.

### Q. Plan-Code-Doc Drift

Code is the first source of truth, then active baseline docs, then current specs, then older docs. Do not repair code to match stale docs without verifying current product intent.

### R. Cross-Repository Contract Drift

Consumer and producer fixtures can agree while the real wire contract disagrees. Inspect the exact sibling payload/header builder or captured bounded artifact, then exercise the consumer validator. Prefer an authenticated, deliberately invalid, non-mutating request when `400` versus `401` safely proves auth alignment without creating domain data.

### S. Migration and Rollout Interlocks

Migration safety includes the transition, not only the final schema. Check ordinal/checksum integrity, backfill ordering, concurrent old/new writers, release-command behavior, backup state, rollback boundaries, and whether the previous image remains schema-compatible. A green migration test does not prove a mixed-version rollout is safe.

### T. Release Identity and False-Green Health

HTTP 200, a green local build, or a platform “started” state is not release proof. Align merge SHA, CI SHA, immutable image identity, health/readiness body, migration parity, logs, and at least one real consumer boundary where safe. Parse semantic readiness fields such as `ok`, `status`, and `commit_sha` instead of trusting status code alone.

### U. Completion and Cleanup Truth

Separate product/release success from local housekeeping. Branches, worktrees, stashes, open PRs, temporary compatibility paths, and disposable test resources each need an explicit state. Environmental cleanup failure should remain visible, but must not be misreported as either a production regression or a fully completed cleanup.

### V. Retirement and Data-Deletion Scope Drift

Retiring a live integration does not authorize deleting historical customer, contact, repair, event, provenance, or archive data imported through it. Require an exact deletion contract covering tables/storage, predicates, counts, retained classes, foreign-key paths, backup/rollback, pre/post invariants, and explicit authorization. Prefer stopping runtime paths and future writes while preserving history.

### W. Source SHA, Build Context, and Staged Config Drift

A matching revision label does not prove the image was built only from tracked source. Platforms may package a dirty working tree, ignored bytecode, generated files, or empty legacy directories. Likewise, staged secrets can hitchhike on a later deploy. Inspect the actual build context, built image/runtime inventory, intended config diff, and effective environment names or digests.

### X. Advertised-to-Executable Closure

Discovery, search, and list endpoints create promises to downstream callers. An identity is not valid merely because it appears in a response: pass the exact returned identity through its intended compare, optimize, or execute path and verify consistent eligibility, completeness, price/state semantics, and errors.

### Y. Runtime Resource Graph and Validator Truth

The primary deploy command may not update detached schedulers, standby machines, one-shot jobs, or external cron callers. Inventory the complete resource graph and compare required resources directly to the active canonical image and contract. A release validator must also fail on a controlled stale or invalid fixture with a non-zero result; a warning-only helper or a comparison against a mixed stale set is confidence theater.

### Z. Credential and Process Boundary Proof

Distinct secret names do not prove distinct authority. Use paired positive/negative probes to show one credential domain cannot enter another, and remove production fallback chains that collapse roles. Likewise, verify effective application/worker UIDs from the live process tree: root init/Tini and a non-root child are different states, and wrapper intent is not runtime proof.

## Severity Model

| Severity | Meaning |
|---|---|
| Critical | Can expose prod, leak secrets, corrupt state/data, bypass auth, or trigger unsafe live behavior now |
| High | Likely to cause wrong decisions, data loss, bad routing, or hard-to-debug regressions |
| Medium | Slows delivery, increases drift, or makes future breakage likely |
| Low | Cosmetic or clarity cleanup that should wait behind correctness and safety |

## Repair Order

1. Production safety, auth, money, inventory, migrations, and data integrity.
2. Contract drift across types, schemas, payloads, APIs, env, and status machines.
3. Verification signal: unit tests, e2e health, smoke-vs-unit separation, reproducibility.
4. Parallel implementations, unfinished refactors, and dead workflows.
5. Monolith splits and architecture simplification.
6. Formatter/config/date/money consistency.
7. Cosmetic cleanup and docs alignment.

## Review Checklist

- Source of truth is named.
- Runtime paths touched by the change are listed.
- Old path is deleted, quarantined, or explicitly retained with a lifecycle reason.
- No new dependency was added without approval and manifest verification.
- No business rule was copied instead of reused.
- Domain mutation rules are preserved.
- Tenant/store/user scoping is preserved where applicable.
- Audit/timeline behavior is preserved for meaningful mutations.
- Error return shape is consistent with neighboring actions.
- Tests prove behavior, not only mocks or snapshots.
- CI or alternate verification evidence is provided.
- Docs/specs are updated only when they reflect live code truth.
- Canonical scan evidence excludes nested worktree mirrors and generated output.
- Exact producer and consumer boundary artifacts agree where sibling services are involved.
- Migration tests cover rollout overlap and rollback constraints, not only final schema parity.
- Destructive work has an exact deletion contract, explicit authorization, indexed foreign-key paths, and recorded pre/post invariants.
- Release proof aligns source, CI, image, readiness, migrations, logs, and live consumer behavior.
- Deploy proof covers the actual build context and staged/effective config, not only the Git revision.
- Timed-out live probes are reported as bounded/inconclusive after orphan-process and service-health checks.
- Exact identities advertised by discovery/search are consumable by their intended downstream action.
- Detached schedulers, standby machines, workers, and one-shot resources match the active canonical digest or have an explicit retirement state.
- Release validators have a controlled negative test that exits non-zero before their green result is trusted.
- Credential domains reject one another's tokens, and live application/worker child UIDs match the intended privilege boundary.
