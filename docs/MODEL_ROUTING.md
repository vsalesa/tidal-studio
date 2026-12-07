# Model routing

Pick the cheapest model and the lowest effort that can do the job. Start there, and go up only when the result fails.
Spanish version: [MODEL_ROUTING.es.md](MODEL_ROUTING.es.md).

The table below is generated from `.claude/model_weights.json`. Change it with the `model-weights` skill (`python3 .claude/skills/model-weights/weights.py set <task-id> <model> <effort>`), never by hand. The same skill shows token usage per model (`weights.py usage`).

## Effort levels

- `low`: the change is local and the answer sits in one place. Edit or answer directly.
- `medium`: the change spans a few files, or needs a short plan first.
- `high`: needs tracing across modules, weighing design options, or checking a subtle behaviour.

<!-- weights:start -->
| Task | Examples in this repo | Model | Effort | Why |
|---|---|---|---|---|
| Config, hooks, docs | `.claude/settings.json`, a README line, `CLAUDE.md` | Sonnet 5.5 | low | Mechanical, nothing to plan |
| One-file fix | Wrong label in `web/`, typo in a prompt in `server/assistant.py` | Sonnet 5.5 | low | Single file, clear fix |
| Lookups and questions | Where `skills.py` picks a skill; what `engine.py` sends to SuperCollider | Haiku 5.5 | low | The answer is in the code; Graphify finds it |
| Renames | Rename a helper used in one module | Sonnet 5.5 | low | Mechanical |
| Multi-file feature | New setting read in `server/app.py`, shown in `web/` | Sonnet 5.5 | medium | Plan across files, no deep design |
| UI work | New panel, button or state in `web/` | Sonnet 5.5 | medium | Local layout and state decisions |
| Non-trivial bug | Behaviour that spans two or three modules | Sonnet 5.5 | high | Trace across modules before editing |
| Architecture | How Maestro plans and picks skills (`assistant.py`, `skills.py`) | Opus 5.5 | high | Trade-offs and design choices |
| Cross-cutting refactor | Changing a layer used by several server modules | Opus 5.5 | high | Many dependents to keep consistent |
| Hard debugging | A bug a cheaper model already failed to fix | Opus 5.5 | high | Needs new hypotheses, not more of the same |
<!-- weights:end -->

## Roles: Opus orchestrates, Sonnet works

- Sonnet is the default worker for almost everything: code, docs, screenshots, tests. Haiku is only for trivial lookups.
- Opus only orchestrates: it plans, splits and reviews, and delegates every implementation, lookup, screenshot or docs subtask with the Agent tool. It keeps for itself only architecture, cross-cutting refactors and hard debugging.
- `.claude/agents/implementer.md` (Sonnet, medium) and `.claude/agents/researcher.md` (Haiku, low, read-only) make delegation one call: `Agent(subagent_type="implementer", prompt=...)`.
- `.claude/hooks/model_routing.py` enforces the reminder (warning, never a block, so subagents keep working): it injects this table at session start and on every prompt, and warns when a main session on Opus calls Edit, Write or a test/build command. Subagent calls are ignored.

## Escalation

1. Match the task to a row and use that row's model and effort.
2. If the result fails (tests still red after two fixes, or the answer is wrong), raise effort one level on the same model: `low` -> `medium` -> `high`.
3. If it still fails at `high`, move to the next model and start it at `medium` (Sonnet) or `high` (Opus).
4. Start at Sonnet or Opus right away when the task touches 5 or more files.
5. Never raise effort to compensate for missing facts. Explore first with Graphify.

## Subtasks at several levels

A request can be split again, and each subtask again, down to two levels below the request (request -> task -> subtask). Each leaf gets its own row above.

1. Split only when parts are independent and differ in difficulty. A part that touches one file or one step is done directly: briefing a subagent costs more than the work.
2. Parts that edit the same file run in sequence, never in parallel.
3. A subtask at the last level does not split again.
4. Every subtask states its output: what to return and a size limit (for example, "up to 10 file paths").
5. The parent integrates the results with Sonnet `medium`, or Haiku `low` when it only concatenates them.
6. A failing subtask escalates alone, by the escalation rules. Sibling subtasks are not redone.
7. In Claude Code, subtasks run as subagents with the `model` parameter, in parallel only when independent.

## Token savers

- Explore code with Graphify before grep or Read.
- Use Context7 for library docs.
- Run only the tests for the code you changed.
- Build installers and regenerate README and screenshots only at releases.
