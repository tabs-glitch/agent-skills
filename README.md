# agent-skills

Four skills for coding agents, built around one idea: **the model that wrote something should not be the
one that approves it.** They are written for Claude Code, Codex and Grok. The scripts use
only Python 3.9+ and git; the model CLIs or API key each skill needs are listed below.

| Skill | What it does |
|---|---|
| [team-usa](skills/team-usa/SKILL.md) | Runs a coding task as a team of agent CLIs. One orchestrates, one writes, and reviewers from another lab check the result. |
| [council](skills/council/SKILL.md) | Puts one question to models from five labs in parallel, then reports agreement, real disagreement and a next step. |
| [bench](skills/bench/SKILL.md) | Sends a plan to hostile critics, fixes what blocks the goal, and stops. |
| [ai-code-audit](skills/ai-code-audit/SKILL.md) | Audits AI-written code for plausible but wrong logic, contract drift and false-green checks. Reports a plan and changes nothing. |

## team-usa: whoever runs it, leads

The agent you start from is the orchestrator. Nothing is tied to one vendor.

| You start in | Orchestrator | Worker and reviewers |
|---|---|---|
| Claude Code | Claude | chosen from Codex, Grok, Cursor, Gemini |
| Codex | Codex | chosen from Claude, Grok, Cursor, Gemini |
| Grok | Grok | chosen from Claude, Codex, Cursor, Gemini |

You need at least two of these CLIs, installed and signed in. Three labs is better: then the reviewer is
independent of both the author and the orchestrator.

What the script enforces, so the agent does not have to remember it:

- a reviewer never comes from the lab that wrote the code;
- reviewers work in a disposable snapshot, without your git history, other branches or ignored files
  such as `.env`;
- a verdict belongs to one exact state of the code, so a fix needs a new review;
- a reviewer that timed out or returned nonsense is `UNKNOWN`, never "clean";
- a check that could not start is `NOT RUN`, never "passed".

## Install

```bash
git clone https://github.com/tabs-glitch/agent-skills.git
cd agent-skills
./install.sh
```

This links the skills into `~/.claude`, `~/.codex`, `~/.grok` and `~/.cursor`, where those folders exist.
It never replaces a skill you already have. To install one skill, run `./install.sh team-usa`.
`bench` brings `council` with it.

Then ask your agent: "use team-usa for this task", or "ask the council whether we should split this
service".

## Before you run them

- `team-usa` sends your code to the vendors whose CLIs you have installed, under your own accounts. That
  includes every file git tracks, so a secret that was committed is sent too.
- `council` and `bench` send your question and the files you attach to OpenRouter and its providers. They
  need `OPENROUTER_API_KEY` and cost money per call. Requests ask for zero-data-retention endpoints.
- The disposable clone protects your working tree. It is not a security sandbox for the rest of the disk.
- The Grok integration follows xAI's published CLI reference and is tested with a stand-in, not yet with
  the real CLI. Reports are welcome.

## Tests

```bash
python3 -m unittest discover -s tests
```

MIT licence.
