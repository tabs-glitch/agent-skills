QUESTION — Attack this plan before we build it.

Attached: the measured ground truth about the situation, and `plan.md` — the plan we
intend to execute.

**Your job is to be the critic.** Not to improve the plan diplomatically, not to praise
what is sound — to find what is wrong with it *before* a single line is written. Assume
the authors are capable and have already thought about the obvious things. Assume
anything that survives your review will actually get built, and that you will not get a
second chance to object.

We are deliberately telling you **nothing** about which parts we ourselves suspect. Do
not try to infer it. Where you think the plan is fine, say so briefly and move on; spend
your effort where it is not.

## What to look for

1. **Where does this break in production?** Name the specific mechanism, not a category
   of risk. "Data quality may be poor" is useless; "step 5 links on Y, but Y is not
   unique in this dataset, so some links will be wrong and nothing detects it" is useful.
2. **Where is the reasoning actually wrong** — a conclusion that does not follow from
   the evidence, an inference from a measurement that the measurement does not support,
   or a fact in the ground truth that contradicts a claim in the plan.
3. **Where are we too optimistic?** Effort, hit rates, human compliance, how much can
   run unattended, how long anything takes. Say what the honest number probably is.
4. **Where is the chosen path suboptimal** — it will work, but something materially
   cheaper, faster or more robust was available and was not taken.
5. **Ordering errors.** Anything sequenced before its true prerequisite, anything that
   could run far earlier, anything whose value depends on a step that comes after it.
6. **What is missing entirely** — a failure mode, a dependency, a stakeholder, an
   operational reality, or a piece of work the plan does not mention but that its own
   success requires.
7. **The cuts.** The plan removes several workstreams. Which of those cuts is a mistake,
   and what specifically will go wrong because of it?
8. **The architectural rules** stated as constants that override convenience. Are they
   right? Where will they produce a bad outcome if followed literally? Is there a case
   where the plan itself violates them without noticing?
9. **The falsification test / success metrics.** Would they actually detect failure?
   Construct a scenario where the programme is failing badly and every one of those
   metrics still looks fine.
10. **The gates, guardrails and exemptions.** For each: what happens when the gate is
    skipped under time pressure, when the sample is unrepresentative, or when the
    exemption quietly becomes permanent? Who enforces it, and what happens when nobody
    does?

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
labelled `S1` costs a real round of work. Equally, do not soften a genuine blocker.

Then, for each finding:
- **the claim or step you are attacking**, quoted;
- **the concrete failure**: what happens, in what order, and who notices — or why nobody
  does;
- **what evidence in the attached files supports your objection** (or, honestly, that it
  is inference rather than evidence);
- **what would falsify your concern** — the cheapest check that proves you wrong.

End with the single change you would make if you could only change one thing, and the
one part of the plan you would defend hardest against other critics.

Do not soften. If a step is unbuildable as written, say so. If the ordering is wrong, say
so. If you believe the plan is broadly sound and the real risk lies elsewhere, say that
too — but only after looking hard.
