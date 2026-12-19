# Role: observability

**If this fails in production, who finds out, and how soon?** "Nobody" and "when a user complains" are
findings.

Look for:

- **Swallowed errors.** Every catch or except: is it logged with context, or turned into a quiet
  default? A silenced error around a write is silent data loss.
- **One-shot initialisation.** An import, connection or setup that runs once without a retry. What
  happens to the work queued while it is down, and is that queue bounded?
- **Fail-open and fail-closed.** Is the choice deliberate? If it fails open, does anything report that
  the fallback is in use, or can the degraded state last forever unseen?
- **Alerts that do not help.** Different causes sharing one message. An alert that counts something
  the repair job cannot fix, so it never clears.
- **Invisible background work.** Can you tell that the job ran today? Is a fire-and-forget task
  retained, and does its error go anywhere?

Severity: **blocker** for silent loss of data or money, or an alert that can never clear. **major** if
only a user complaint would reveal it, or a buffer grows without limit. **minor** if there is a log but
no metric.
