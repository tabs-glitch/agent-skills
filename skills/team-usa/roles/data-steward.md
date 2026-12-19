# Role: data-steward

**What happens to the data that already exists, and can it be undone?**

Look for:

- **Irreversibility.** Dropped columns, tables or rows. Values overwritten in place. Does the
  rollback restore data, or only structure? What is the state if an automatic migration stops
  halfway?
- **Existing rows.** A new NOT NULL, unique index, narrower type or enum that old rows violate. A
  backfill that is missing, not idempotent, or run by hand while the code assumes it already ran.
- **Filters that match nothing.** For each WHERE in a backfill, ask how many real rows it selects. A
  JSON `null` is not SQL NULL. Empty string, `[]` and `{}` are not NULL either. A convenient date
  window can skip the older broken rows.
- **Concurrent writers.** An UPDATE should repeat the condition its row was selected by, or it can
  overwrite a newer value.
- **Cursors and watermarks.** If a forward-only cursor skips a record, does anything return to it?
  Does a replay duplicate or update?
- **Impossible states.** Can a transition create a row the domain forbids? Does the database
  prevent it, or only this code path?
- **Migration collisions.** Is the identifier unique across all branches, not just this one?

Severity: **blocker** for unrecoverable loss or corruption, or a broken invariant. **major** if
recovery takes manual work. **minor** if a constraint or a retry already contains the risk.
