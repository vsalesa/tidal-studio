---
name: model-weights
description: View or change the model routing weights (task type -> model + effort) and show token usage distribution by model from local Claude Code transcripts. Use when asked about model weights, routing, or "how much did each model get used".
---

# Model weights and usage

Single source of truth: `.claude/model_weights.json`. The hook `.claude/hooks/model_routing.py` reads it directly; `sync` regenerates the tables in `docs/MODEL_ROUTING.md` / `.es.md` (between `weights:start/end` markers) and the `model`/`effort` lines of `.claude/agents/*.md`. Never edit those tables by hand.

Run from the repo root (stdlib only):

- View: `python3 .claude/skills/model-weights/weights.py show`
- Change a row (also syncs docs and agents): `python3 .claude/skills/model-weights/weights.py set <task-id|agent> <opus|sonnet|haiku> <low|medium|high>`
- Re-sync after editing the JSON by hand: `python3 .claude/skills/model-weights/weights.py sync`
- Usage by model (in/out/cache tokens, % share, bar): `python3 .claude/skills/model-weights/weights.py usage [--days 7] [--sessions] [--project tidal] [--json]`

Usage reads `~/.claude/projects/**/*.jsonl` (the machine where Claude Code runs; cloud sessions only see their own). Messages are deduplicated by message id. `%` counts all token kinds including cache reads.

When the user asks to change weights, run `set`, then show the result and mention the files changed. Tooling only: no version bump.
