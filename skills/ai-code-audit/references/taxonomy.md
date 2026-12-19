# AI Code Audit Taxonomy

Use this file to turn vague "AI-slop" complaints into concrete, reviewable findings and a repair plan. The shorter portable standard lives in `quality-standard.md`; this file is the audit checklist and planning map.

## Severity Lanes

- Critical: can expose prod, corrupt state/data, leak secrets, bypass auth, or trigger unsafe live behavior now
- High: likely to cause bad decisions, lost data, wrong routing, or hard-to-debug regressions
- Medium: slows delivery, increases drift, or makes future breakage likely
- Low: readability or cleanup work that should wait behind correctness and safety

## Audit Lanes

| Lane | What to inspect | Common evidence |
|---|---|---|
| Correctness | Semantic behavior, edge cases, real domain inputs, completion of requested behavior | failing or missing rule tests, wrong units/date windows/input type, hallucinated local helper/API |
| Architecture | Boundaries, duplication, monoliths, route/page ownership, abstraction value | repeated logic, parallel paths, oversized mixed-concern files, god blueprints/pages |
| Contracts | Types, DB schema, migrations, JSON/API/event payloads, env/config, status/name conventions | hand-written duplicate enums, shape drift, inconsistent errors/status codes, config scatter |
| Safety | Auth, permissions, money, inventory, tenant/store scoping, state machines, audit trail, idempotency | direct status updates, missing signature checks, non-atomic writes, missing ledger/timeline |
| Verification | Tests, CI, mocks, fixtures, reproducibility, smoke-vs-unit separation | skipped stubs, live network in unit tests, cancelled CI, unverified migrations |
| Operations | Scripts, entrypoints, deploy/build config, observability, docs/plans truth | script lifecycle ambiguity, dead routes, hidden side effects, plan-code drift, weak logs |

## Problem Families

| Family | What to flag | Default plan shape |
|---|---|---|
| Semantic plausibility bugs | Code compiles and looks right but misses real behavior, edge cases, units, date inclusivity, or input types | Add real-domain characterization tests, then fix the smallest rule surface |
| Monoliths | Very large files, mixed responsibilities, giant templates, orchestration plus business logic in one place | Split by responsibility, then add boundary tests before broader refactors |
| Duplicate logic | Same business rule, parser, SQL shape, formatter, resolver, or helper repeated across modules | Identify source of truth, converge reads first, then delete copies |
| Duplicate config | Store maps, hours, paths, env keys, status names, URLs, timeouts, roles copied across files | Centralize config, derive lookup tables once, remove literal copies |
| Dead prototypes and workflows | Old scripts, backup paths, alternate runtimes, shadow dashboards, dead routes, stale schema, unused docs/specs | Decide canonical path, prove caller absence, mark legacy paths, delete or quarantine extras |
| Incomplete refactors | Old and new paths coexist without owner, lifecycle, or removal condition | Pick canonical path, migrate callers, add deletion gate, document any temporary overlap |
| Premature abstractions | Interface/base/wrapper with no invariant, no meaningful duplication removal, and no boundary value | Inline or simplify unless it protects an external/auth/payment/persistence seam |
| Defensive overkill and silent fallbacks | Broad catches, impossible-state null checks, empty data fallback, swallowed parse/network errors | Classify failure types, preserve context, narrow catches, log or surface critical fallback |
| Dangerous defaults | `debug=True`, `0.0.0.0`, signature checks missing, unsafe deserialization, `shell=True`, overbroad tokens | Lock down prod defaults first, then add regression tests |
| Hidden side effects | Work at import time, top-level API calls, writes on startup, live probes in tests | Move side effects behind explicit entrypoints or factories |
| Weak contracts | Dict soup, shape drift, optional fields assumed to exist, loosely structured JSON state | Introduce typed boundaries or schema checks at module edges |
| Contract drift | Types, DB enums, migrations, JSON/API/event payloads, status names, or error shapes diverge | Derive from source of truth, add parity tests, normalize at edges |
| Workflow bypasses | Pages/routes/imports skip feature layer, auth checks, state-machine guards, tenant/store scoping, or audit writes | Move logic behind feature/domain boundary, add lint or tests to prevent bypass |
| Broad exception swallowing | `except Exception`, bare `except:`, `.catch(() => {})`, catch-all returns empty/legacy data | Keep only resilience-critical catches, add context-rich logging, re-raise or return typed errors |
| State corruption risk | Direct JSON overwrites, no locking, multiple writers, retry duplication, direct status mutation | Add atomic writes, locks, idempotency keys, transition guards, replay-safe behavior |
| Dependency/API hallucination risk | Suspicious imports, undocumented packages, generated install commands, non-existent APIs, invented local helpers/env vars | Verify dependencies against manifests and official docs before trusting them |
| Security by snippet | Plausible code with unsafe deserialization, missing auth/signature checks, secret logging, shell/HTML injection | Ground in OWASP/NIST-style controls, fix reachable production paths first |
| Test integrity gaps | Live network in unit tests, smoke scripts mislabeled as tests, mocks of the behavior under review, stale fixtures | Separate smoke from automated tests, mock externals, add business-rule tests |
| CI/reproducibility gaps | Red or cancelled CI, hidden runtime deps, lockfile drift, hardcoded build paths, tests that pass only locally | Restore a reliable verification gate, declare dependencies, document fallback verification while CI is broken |
| Observability gaps | Unstructured logs, missing correlation IDs, mutation without actor/reason, invisible fallback path | Standardize audit logs and preserve action causality |
| Plan-code drift | Docs or plans describe systems that are no longer the live path | Rebuild truth from code, annotate historical docs, update current docs |
| Entrypoint sprawl | Too many launch paths, overlapping daemons, unclear supported runtime | Define blessed start paths and deprecate overlapping launch mechanisms |
| Repository-scope contamination | Nested worktrees, generated output, vendored mirrors, or task artifacts inflate duplicate/dead-code/config findings | Re-run on Git tracked files or a clean `HEAD` snapshot; report operational artifacts separately |
| Cross-repo contract drift | Real producer payload/header builders disagree with consumer validation even though local fixtures pass | Import or capture the exact bounded producer artifact, add a consumer parity test, then reconcile one canonical wire contract |
| Migration rollout hazards | Final schema is valid but old/new writers, ordinal collisions, backfills, or rollback images are unsafe during deployment | Model the transition, test mixed-version writes, serialize or stop writers, verify backup and fix-forward boundary |
| Destructive scope expansion | Runtime retirement or cleanup silently expands into deletion of imported history, canonical facts, contact data, provenance, archives, or shared storage | Separate teardown from deletion, write an exact deletion contract, obtain explicit authorization, preserve historical truth by default |
| Destructive query scale/FK risk | A purge is logically correct but child/self-FK checks are unindexed or only tested on toy data | Inventory inbound references, add child-side indexes, test production-scale fixtures, record invariants, and prove rollback on timeout |
| False-green release checks | HTTP 200 or platform started state hides degraded body, stale SHA, missing migrations, or broken consumers | Align merge/CI/image SHA, parse readiness body, verify migration parity and logs, then probe a real boundary safely |
| Build-context and staged-config drift | Git revision matches while ignored/generated files or unrelated staged secrets enter the image/runtime | Inspect actual build context and image inventory, compare intended config with effective names/digests, then rebuild cleanly |
| Ambiguous live verification | A long probe times out and is mislabeled as pass, failure, or corruption without cleanup evidence | Stop the probe, prove no orphan process remains, re-check service health, and report the result as bounded/inconclusive |
| Incomplete cleanup proof | Merged work coexists with stale PRs, branches, worktrees, stashes, compatibility valves, or unverified local artifacts | Inventory each lifecycle surface and separate release blockers from local housekeeping blockers |
| Phantom retirement | Source files are deleted but a route, CLI, scheduler, supervisor entry, env/config key, image artifact, durable state writer, sibling caller, or live process can still invoke or imply the old workflow | Build a retirement matrix across code, deploy, image, runtime, state, callers, tests, and docs; name the surviving owner and prove the old effect stays absent |
| Split side-effect ownership | Multiple workers, facades, scanners, webhooks, or compatibility paths can perform or claim the same external effect | Trace every effect-capable entrypoint, designate one canonical owner, migrate or contain callers, then delete competing paths and verify post-release effect counters |
| Snapshot-only release proof | Startup/readiness is green once, but checkpoint progress, retry queues, cursor movement, memory/WAL growth, or delayed side effects can fail only over time | Derive an observation window from the runtime cadence/failure mode, sample complete intervals, and require bounded progress plus ceiling/error invariants |
| Health-signal conflation | HTTP status, readiness, aggregate health, heartbeat freshness, backlog, and process liveness are treated as interchangeable | Parse each signal separately, sample across a full worker cycle, investigate disagreement, and avoid masking slow work by relaxing thresholds without evidence |
| Advertised-to-executable contract gap | Search/list/discovery returns an identity or capability that compare/optimize/execute cannot consume with the same eligibility or state semantics | Capture an exact advertised identity, drive it through the downstream action, align one canonical identity model, and add closure tests |
| Credential-domain collapse | Distinct cron/operator/admin/service secret names exist, but fallback chains or shared tokens grant one domain access to another | Remove production cross-domain fallback, compare secret digests without values, and add paired positive/negative role probes |
| Deployed resource-graph drift | Main app is current while detached schedulers, standby machines, one-shot jobs, or external cron callers remain on stale images or invoke removed routes | Inventory every live resource and command, retire or update orphans, and compare each required resource to the active canonical digest |
| Validator false-green | A release helper checks the wrong comparison set, emits only warnings, or has never been shown to fail when an invariant is broken | Add controlled negative fixtures, require non-zero failure, compare against the active canonical resource, then prove pass after remediation |
| Process-privilege ambiguity | Platform logs show a root launcher and reviewers either assume the workload is root or assume a wrapper dropped privileges without checking children | Inspect the live process tree or `/proc`, verify application child UIDs and init/subreaper behavior, then regression-test the launcher contract |

## Finding Evidence Template

Use this template before elevating a smell into a finding:

- Evidence: file/line, command output, test result, CI run, runtime path, or schema/query inspection.
- Inference: why this evidence implies risk.
- Source of truth: which code, schema, config, API doc, migration, or active spec should govern?
- Blast radius: which routes, jobs, callers, data, or users are affected?
- Authorization boundary: does the request permit runtime teardown, data deletion, both, or neither?
- Verification gap: what test/probe is missing or failing?
- Repair path: delete, centralize, derive, wrap, split, test, document, or surface for product decision.
- Transition proof: what happens while old/new code, schema, workers, or consumers overlap?
- Completion proof: which source/CI/image/readiness/migration/log/live-boundary evidence closes the finding?
- Data invariants: for destructive work, which pre/post counts, checksums, retention rules, and rollback evidence must hold?
- Retirement matrix: which source, registration, deploy, image, env, process, state, sibling-caller, test, and documentation surfaces were checked?
- Negative side-effect proof: which delivery/ledger/audit counters must remain unchanged after release, from which release timestamp, and for how long?

## Repair Planning Order

1. Production safety, auth, permissions, secrets, money, inventory, migrations, and data integrity
2. Rule correctness and contract drift
3. State and concurrency safety
4. Verification signal: tests, CI, reproducibility, fixture truth
5. Architecture simplification: duplicates, parallel paths, monoliths, bypasses
6. Observability and docs alignment
7. Cosmetic cleanup

## Output Shape

Use this default output structure:

1. Findings, ordered by severity
2. Open questions or assumptions
3. Staged repair plan
4. Verification commands or evidence used
5. Note that no fixes were applied
