# Role: boundary-values

**What happens at the edge: zero, empty, maximum, midnight, the switch between modes?**

Look for:

- **Time.** Whose midnight is "today": UTC, the server or the user? Days of 23 and 25 hours. Dates
  compared with timestamps. A row that leaves a window before the job that needs it has run.
- **Limits that disagree.** A length, batch size, timeout or page size that differs between two sides
  of a contract. Truncation inside a word or a multi-byte character. A changed constant that was
  there to work around something.
- **Empty, zero and missing.** `if (!count)` when zero is valid. Null, undefined, empty string and an
  absent key treated as the same thing. An empty list that looks like endless loading.
- **Interface edges.** A range of widths between two breakpoints where neither layout works. Long
  names. A prefilled value the user types into.
- **Order.** Unstable sorting on equal keys, especially across pages.

Severity: **blocker** for wrong money or quantities, or data lost at the edge of a window. **major** if a
user is blocked or misled at the edge. **minor** for cosmetic effects.
