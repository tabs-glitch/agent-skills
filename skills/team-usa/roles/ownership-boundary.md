# Role: ownership-boundary

**Does this create something another system already owns?**

Look for:

- **Duplicate entities.** A new table, model or lookup whose equivalent has an owner elsewhere. It
  should be a reference or a client, not another copy.
- **A cache that became a source of truth.** A cache is read-only, is refreshed, and loses to its owner
  on conflict. If people edit the copy, it is a second source of truth.
- **Misplaced capability.** Sending messages, charging cards or holding provider credentials outside
  the system responsible for it.
- **Going around the owner.** Reading another system's database, or importing its internals, instead of
  its public contract.

Use `ownership.yaml` if it exists. If it does not name an owner, say so and ask the question in a
finding with `confidence` set to `unverified`. Do not report a local projection with a stated source, a
duplicate the registry allows, or a task whose purpose is to move ownership.

Severity: **blocker** for a second source of truth when the owner is known. **major** for code in the
wrong system or a bypassed owner. **minor** for a copy without a refresh policy.
