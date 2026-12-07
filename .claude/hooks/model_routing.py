#!/usr/bin/env python3
"""Model-routing hook (stdlib only). Warns, never blocks.

Events: SessionStart (remembers the model), UserPromptSubmit (injects the
routing table every prompt), PreToolUse (when the MAIN session runs on Opus
and edits/builds itself, reminds it to delegate to a subagent).
Subagent calls carry agent_id, so they are never warned.
"""
import json, os, re, sys, tempfile

BASE = (
    "MODEL ROUTING (docs/MODEL_ROUTING.md): Opus = ORCHESTRATOR ONLY (plan, split, review). "
    "Delegate with the Agent tool: subagent_type 'implementer' (Sonnet) for code, UI, docs, "
    "screenshots, tests; 'researcher' (Haiku) only for trivial lookups. "
    "Only design/architecture or hard debugging stays on Opus. Parallel for independent subtasks."
)


def build_table():
    """Append the weights from .claude/model_weights.json (single source of truth)."""
    try:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model_weights.json")
        cfg = json.load(open(path, encoding="utf-8"))
        rows = "; ".join("%s=%s/%s" % (t["id"], t["model"], t["effort"]) for t in cfg["tasks"])
        return BASE + " Weights (task=model/effort): " + rows + "."
    except Exception:
        return BASE


TABLE = build_table()
BASH_WORK = re.compile(r"\b(unittest|pytest|npm (run|test|build)|make|sed -i|refresh_screenshots|build)\b")


def state_path(sid):
    return os.path.join(tempfile.gettempdir(), "tidal-model-%s" % re.sub(r"\W", "", sid or "x"))


def main():
    try:
        d = json.load(sys.stdin)
    except Exception:
        return
    ev = d.get("hook_event_name")
    sid = d.get("session_id", "")
    out = None
    if ev == "SessionStart":
        if d.get("model"):
            open(state_path(sid), "w").write(d["model"])
        out = {"hookSpecificOutput": {"hookEventName": ev, "additionalContext": TABLE}}
    elif ev == "UserPromptSubmit":
        out = {"hookSpecificOutput": {"hookEventName": ev, "additionalContext": TABLE}}
    elif ev == "PreToolUse" and not d.get("agent_id"):
        try:
            model = open(state_path(sid)).read().lower()
        except OSError:
            model = ""
        tool = d.get("tool_name", "")
        cmd = (d.get("tool_input") or {}).get("command", "")
        work = tool in ("Edit", "Write", "NotebookEdit") or (tool == "Bash" and BASH_WORK.search(cmd))
        if "opus" in model and work:
            out = {"hookSpecificOutput": {"hookEventName": ev, "additionalContext":
                   "WARNING: you are Opus and are doing implementation yourself. " + TABLE +
                   " Next step: call Agent(subagent_type='implementer', prompt=<goal, files, output limit>)."}}
    if out:
        print(json.dumps(out))


main()
