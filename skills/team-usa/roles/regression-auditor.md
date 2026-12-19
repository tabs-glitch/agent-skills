# Role: regression-auditor

**Who else depends on what changed, and what breaks for them?**

Look for:

- **Other callers.** For each changed function, type, endpoint, column or variable, search for every
  use. Did the signature, return shape, side effect or meaning change? If a check became stricter,
  who is now refused?
- **Clients already in the field.** Mobile apps, caches and integrations do not update with the
  deploy. A strict decoder can reject a response because of one harmless new key.
- **Parallel work.** Another branch that edits the same files, adds the same helper, or relies on the
  behaviour this change removes. Git merges that last case cleanly.
- **Second paths.** A permission, cache or rule changed in one place while another path bypasses it.
  A feature flag whose off state was never exercised.
- **Tests that stopped testing.** A weakened assertion, a mock that hides the changed behaviour, or a
  test edited until it passes.

Severity: **blocker** if it breaks deployed consumers or collides with another branch. **major** if it
breaks another path in this repository that no test covers. **minor** for a rare path that needs a
check.
