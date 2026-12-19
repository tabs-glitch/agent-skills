---
name: council
description: >-
  Put one question to a panel of models from different labs in parallel, then synthesise where they
  agree, where they truly disagree and what to do next. Use when the user asks for the council, a
  second opinion from other models, "/council", "ask the panel", or a multi-model view on
  architecture, research or a hard decision. Do not run it on ordinary questions addressed to you;
  offer it in one line when a decision is costly and the evidence is mixed.
---

# Council: independent answers, one chairman

The panel answers without seeing each other. You are the chairman: you write the synthesis and do not
add your own vote to the count.

## Requirements

- Python 3.9+ and `OPENROUTER_API_KEY`. Calls are billed to that key.
- The question and every context file are sent to OpenRouter and the model providers. The script asks
  for zero-data-retention endpoints that do not collect data. Still never send secrets, credentials or
  personal data, and ask the user before you send private code or documents for the first time.

## Run it

1. Restate the question in full: the goal, the constraints, the numbers and what a good answer looks
   like. The panel knows only what you send. Do not reveal which answer you prefer.
2. Run:

   ```bash
   python3 <directory of this SKILL.md>/scripts/council.py \
     --question-file question.md --context notes.md --out board.md
   ```

   Choose other models with `--seats vendor/model,vendor/model` or `COUNCIL_SEATS`. Keep one seat per
   lab: two models from one lab are closer to one opinion than to two. Model ids change; if a seat
   returns HTTP 404, replace it with a current one.
3. **Read the `seats:` line first.** A failed seat is not a vote for the majority. With fewer than
   three answers from different labs, say that the panel is incomplete.

## Synthesise

Answer in the user's language:

1. what the panel agrees on;
2. the real disagreements, and which model holds each position;
3. the strongest argument, even if only one seat made it;
4. which factual claims you checked, and which you could not;
5. one recommendation and the next step.

Do not average a disagreement away. Agreement is not proof: models share training data. Check any claim
that decides the outcome against a primary source.

This is opinion, not measurement. If the result becomes a code change, test it as one.
