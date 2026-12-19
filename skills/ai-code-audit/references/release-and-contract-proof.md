# Release and Contract Proof

Use this checklist when an audit touches sibling services, auth, migrations, deployment, or release closeout. It turns “tests are green” into bounded runtime evidence without exposing secrets or causing unnecessary live mutations.

## 1. Canonical repository scope

1. Scan Git tracked files or a clean `git archive HEAD` snapshot first.
2. Inspect the requested diff separately.
3. Inventory branches, worktrees, stashes, open PRs, generated output, and nested worktree mirrors.
4. Treat mirrors and abandoned branches as comparison inputs, not duplicate-code proof from the canonical tree.

## 2. Exact boundary contracts

For every high-risk producer→consumer edge:

1. Locate the real payload and header builder in the producer.
2. Locate the real validator, auth decorator, and persistence path in the consumer.
3. Pass the exact bounded producer artifact through the consumer validator or local HTTP surface.
4. Add a parity fixture sourced from that builder shape; avoid two handwritten fixtures that can drift together.
5. Verify size, depth, unknown-field, idempotency, and replay semantics in addition to happy-path shape.

For auth, compare platform secret names/digests without printing values. When safe, send an authenticated request that is deliberately invalid before mutation. A consumer `400` validation response instead of `401` proves the credential crossed the boundary while avoiding fake production records and paid provider work.

For discovery→action flows, prove advertised-to-executable closure. Capture an exact identifier or capability returned by search/list/discovery, then pass that same identity through its intended compare/optimize/execute endpoint. Verify eligibility, pricing/state semantics, completeness, and error shape. A valid search response is a contract failure if the advertised object cannot be consumed downstream.

For separated credential domains, run paired probes: cron/operator, service/admin, read/write, or equivalent. Credential A must be rejected by domain B, while credential B must cross B's auth boundary. Inspect production fallback chains because two distinct secret names can still collapse to one effective authority.

## 3. Authorization and data-retirement boundary

“Retire the integration” authorizes stopping the live integration only. It does not, by itself, authorize deleting historical data imported through that integration.

Before any destructive recommendation or command, write a deletion contract that states:

1. exact tables, object stores, archives, row classes, predicates, and estimated counts
2. which customer/contact facts, business history, provenance, and source records remain
3. whether the action stops future writes, clears attribution, deletes imported source rows, deletes canonical facts, or deletes archives
4. inbound and self-referencing foreign keys plus indexes on every child-side reference used by the delete
5. backup/rollback boundary and pre/post counts, checksums, or other invariants
6. the explicit user authorization covering each destructive class

Treat generic storage, source archives, and shared cloud credentials as retained until exclusive ownership by the retired integration is proven. Prefer disabling runtime paths, schedulers, secrets, and future writes while preserving historical truth.

## 4. Migration transition safety

Check all of the following:

- migration ordinals are unique, contiguous when required, and checksum-verified
- migration execution is serialized
- destructive test resets are unmistakably limited to disposable databases
- backfills tolerate historical malformed data or fail before mutation
- destructive queries are exercised on production-scale fixtures and have indexed child-side foreign-key paths, including self-references
- pre-change row counts/invariants are recorded and post-change invariants prove either the intended mutation or a full rollback
- old and new writers can overlap safely, or the rollout explicitly prevents overlap
- release-command failure stops the new image from serving
- a verified backup/snapshot exists before irreversible changes
- rollback compatibility is explicit; if the old image cannot read/write the new schema, require fix-forward

Final schema tests are necessary but insufficient. Add transition tests for the actual rolling, scale-to-zero, queue, or worker topology.

A statement timeout inside an atomic release transaction is neither partial success nor permission to retry with broader limits. Prove rollback, unchanged invariants, and absence of orphan queries first. Then fix the query plan or scope before another attempt.

## 5. Deterministic verification harness

- Identify required startup configuration before running the suite.
- Supply isolated test-only values for required session keys, credentials, endpoints, and databases; never copy production secrets into test output.
- Do not weaken a fail-closed production startup guard because test collection lacks configuration. Fix the harness instead.
- Keep paid/live-provider evaluations explicitly separate from deterministic CI.
- Require destructive database tests to prove they target a disposable local/CI database immediately before reset.
- Run lockfile and generated dependency checks in the target deployment platform; a macOS-local green check can still drift on Linux.

## 6. Release identity chain

Before closeout, align:

1. intended merge SHA and clean `main`
2. successful CI on that exact SHA
3. immutable deployed image built from that SHA
4. platform Machine/container identity and health checks
5. parsed health and readiness bodies containing the expected semantic status and revision
6. exact migration parity in the running image
7. current logs without recurring auth, readiness, migration, or 5xx failures
8. a safe real-consumer boundary probe when the integration is release-critical
9. the complete deployed resource graph, including detached schedulers, standby machines, workers, release jobs, and one-shot callers that the primary deploy may not update

Repeat health/readiness assertions enough times to catch startup or routing transients. Do not infer readiness from HTTP 200 alone.

### Terminal-state contract

Before mutating Git or production, translate completion words such as “finish,”
“close,” “ship,” or “fully refactor” into an explicit terminal-state matrix:
commit, push, PR state, merge state, canonical branch, CI, deployed artifact,
migration state, live verification, and retained cleanup surfaces. Unless the
user explicitly asks to stop for review or forbids merging, do not describe an
open mergeable PR as fully closed when the requested workflow includes shipping
or closing the work.

If production is deployed from a feature branch before merge, reconcile it with
the canonical branch before closeout:

1. Prefer merging, rebuilding/deploying from canonical `main`, rerunning the
   release command, and repeating live verification.
2. If post-merge CI or rebuild is unavailable, prove that the merge commit tree
   exactly equals the tested/deployed tree with Git tree hashes and state this
   bounded substitution. PR-head CI is not automatically CI on a new merge SHA.
3. Do not use tree equivalence after squash/rebase changes, conflict resolution,
   merge-queue rewriting, generated build-context drift, or any additional tree
   mutation.
4. Record commit identity, tree identity, immutable image digest, and effective
   runtime identity separately. A reused build cache is acceptable only when
   the resulting artifact provenance and digest are explicit.

Also prove these separations:

- merged is not built, built is not deployed, and deployed is not verified
- a branch deployment plus an open PR is not canonical closeout when the requested terminal state includes merge or full completion
- a failed release can leave unsafe code on `main` while production remains unchanged; both states require explicit remediation
- a matching Git revision does not prove a clean image when the platform built from a dirty working tree; inspect ignored/generated build-context artifacts and runtime inventory
- intended config changes are distinct from already staged platform secrets; compare effective names/digests and prevent unrelated config from hitchhiking on a deploy
- retired integration names, endpoints, jobs, credentials, and import paths are absent from the effective runtime environment and built image, not only from tracked source
- transient startup warnings are observations, not final failures; wait for machine checks, parsed readiness, and stable logs
- deploy-command success can precede machine replacement and secret propagation; wait until replacement states settle, health passes, and staged/partial config becomes fully deployed
- a platform log saying the launcher started as root does not prove the workload stayed root; inspect the live child UID/process tree, and conversely do not assume a drop-privilege wrapper worked without runtime proof

### Validator negative controls

A green release helper is evidence only if its failure behavior is also known:

1. Feed it a controlled stale digest, missing resource, degraded semantic body, wrong-role credential, or equivalent fixture.
2. Require a non-zero exit or explicit failing result; warnings with exit zero are false-green for release gates.
3. Restore the correct state and require the same validator to pass.
4. Compare against the active canonical resource directly. Avoid membership checks over mixed sets that include stopped experiments, old images, or unrelated machines.
5. Keep the helper read-only unless its contract explicitly includes remediation.

### Time-based and negative proof

When the failure mode involves checkpoints, cursors, queues, retries, leaked
readers, delayed work, or duplicate side effects, one healthy snapshot is not
enough:

1. Derive the observation window and cadence from the repository contract or
   the mechanism under review; do not invent a shorter soak for convenience.
2. Sample complete intervals and record progress counters, size ceilings,
   backlog/cursor movement, worker restarts, and error/pin/timeout signals.
3. Anchor side-effect queries to the exact release timestamp. Verify both live
   send metrics and durable delivery/ledger/audit rows, because last-cycle
   counters alone can miss an earlier effect.
4. Keep safety gates unchanged during a no-send canary and prove zero new
   delivery attempts or external-effect events when zero is expected.
5. Treat readiness, aggregate health, per-worker heartbeat freshness, backlog,
   and process state as distinct evidence. If they disagree, observe at least
   one full worker cycle and explain the cause before closing.
6. Do not silence a slow-worker warning by widening its staleness threshold
   unless the expected cadence and worst-case successful duration justify the
   new threshold.

### Retired-path matrix

For every removed runtime or side-effect path, check the applicable surfaces:

- tracked source and dynamic imports
- route, blueprint, CLI, cron, scheduler, supervisor, and entrypoint registration
- detached platform resources, including stopped scheduled machines whose schedule remains active, stale one-shot jobs, standby machines, and external cron definitions
- deploy config, effective env names, secrets names/digests, and process groups
- built-image inventory and immutable revision
- live process list, readiness worker set, and current logs
- durable claim/queue/state writers and readers
- sibling repositories, external callers, runbooks, and operator commands
- characterization tests for the surviving route/auth/response/import contract
- post-release delivery, ledger, or audit counters proving the retired effect
  remains absent

Name the surviving canonical owner. Deleting files without proving ownership
and runtime absence is incomplete retirement.

## 7. Closeout state

Report these separately:

- release blockers
- intentionally open product gates, such as default-off autonomy or paid live evaluations
- retained compatibility paths and their removal conditions
- superseded branches/PRs/worktrees/stashes and whether they were removed
- unique untracked or data-bearing artifacts retained in branches, worktrees, checkouts, archives, or object storage
- local housekeeping blocked by the environment

Do not force-delete a cleanup surface until patch equivalence and data retention are proven. Do not call the full cleanup complete while any item remains unverified. Do not misclassify a local Docker-daemon or temporary-file problem as a production failure.

For long-running live checks, report one of: passed, failed, or bounded/inconclusive. On timeout, terminate the probe, verify no orphan process remains, re-check readiness/WAL or equivalent service health, and state the missing proof precisely.
