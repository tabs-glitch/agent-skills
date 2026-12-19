QUESTION — Attack this plan before we build it. (Repeat review.)

Attached: the measured ground truth about the situation, and `plan.md` — the plan we
intend to execute.

**Your job is to be the critic.** Not to improve the plan diplomatically, not to praise
what is sound — to find what is wrong with it *before* a single line is written. Assume
the authors are capable. Assume anything that survives your review gets built, and that
you will not get a second chance to object.

**One thing you should know, and nothing more:** this document has already been through
hostile review and revised. We are **not** telling you how many times, what was found,
which parts changed, or why. Do not try to infer it. Three consequences for how you
spend your effort:

- **Revision is not evidence of correctness.** Do not assume a section is safe because
  it looks deliberate, defensive, or heavily specified. If a first-order problem is
  still sitting there in plain sight, say so plainly — a previous reviewer missing it
  is not a reason for you to skip it.
- **The deeper layer is where the value is now.** Second-order interactions between
  steps, things that are individually fine and jointly broken.
- **A fix can introduce a worse problem than the one it solved.** Look specifically for
  places where a correction, guardrail, gate, default, queue or exemption creates a new
  failure mode, shifts a risk somewhere less visible, or makes something un-shippable in
  practice. Treat every constraint in this document as a suspect, not as settled law.

We are telling you nothing about which parts we ourselves suspect. Where the plan is
fine, say so in a line and move on; spend your effort where it is not.

## What to look for

1. **Where does this break in production?** Name the specific mechanism, not a category
   of risk. "Data quality may be poor" is useless; "step X links on Y, but Y is not
   unique in this dataset, so N% of links will be wrong and nothing detects it" is
   useful.
2. **Where is the reasoning actually wrong** — a conclusion that does not follow, an
   inference a measurement does not support, or a fact in the ground truth that
   contradicts a claim in the plan.
3. **Where are we too optimistic?** Effort, hit rates, human compliance, how much runs
   unattended, how long things take. Give the honest number.
4. **Where is the chosen path suboptimal** — it will work, but something materially
   cheaper, faster or more robust was available and not taken.
5. **Ordering errors** — anything before its true prerequisite, anything that could run
   far earlier, anything whose value depends on a later step.
6. **What is missing entirely** — a failure mode, dependency, stakeholder, operational
   reality, or piece of work the plan does not mention but that its own success requires.
7. **The cuts.** The plan removes several workstreams by name. Which cut is a mistake,
   and what specifically goes wrong because of it?
8. **The architectural rules and governing constraints.** They are stated as overriding.
   Are they right? Where do they produce a bad outcome if followed literally? **Does the
   plan violate them anywhere without noticing?**
9. **The falsification test / success metrics.** Construct a scenario where the
   programme is failing badly and every one of those metrics still looks fine.
10. **The gates, guardrails, defaults and exemptions specifically.** For each: what
    happens when the gate is skipped under time pressure, when the sample is
    unrepresentative, when the accept-all default is what a tired human actually clicks,
    or when the exemption quietly becomes permanent? Who enforces it, and what happens
    when nobody does?
11. **Complexity as a failure mode.** Is this document still executable by the people who
    have to execute it? Name the parts that should be deleted or merged, and say what
    protection is lost if they are.

Refer to parts of the plan by their **section title and quoted text**, not by section
number — the document is revised between reviews and the numbering moves.

## How to answer

Rank findings by **severity × likelihood**, worst first. Open each finding with a line
in exactly this form so it can be tracked across reviews:

`### [S1|S2|S3] <short stable handle, 3-6 words> — <section title being attacked>`

Severity scale — judged **against the goal stated at the top of this question**, not against
your idea of an ideal document:
- **S1** — if this stands, the stated goal is not reached. Blocking.
- **S2** — the goal is still reached, but the outcome is materially worse, or the path drifts.
- **S3** — refinement, clarification, taste.

We are not trying to make this document perfect; we are trying to make it good enough to reach
that goal, and then stop. Do not inflate a refinement into a blocker to make a point — an `S3`
labelled `S1` costs a real round of work. Equally, do not soften a genuine blocker. If this
version is good enough to reach the goal, saying so plainly is a useful answer, not a failure
to find something.

Then, for each finding:
- **the claim or step you are attacking**, quoted;
- **the concrete failure**: what happens, in what order, and who notices — or why nobody
  does;
- **what evidence in the attached files supports it** (or, honestly, that it is
  inference);
- **what would falsify your concern** — the cheapest check that proves you wrong.

End with three things: the single change you would make if you could only change one;
the one part you would defend hardest against other critics; and — if you can find one —
**the constraint in this document that looks most like a fix that cost more than the
problem it solved.**

Do not soften. If a step is unbuildable as written, say so. If the accumulated
guardrails have made the plan un-executable, say that. If you believe the plan is now
broadly sound and the real risk lies elsewhere, say that too — but only after looking
hard.
