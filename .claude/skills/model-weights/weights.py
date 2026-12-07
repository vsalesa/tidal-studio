#!/usr/bin/env python3
"""Model weights + usage (stdlib only).

  weights.py show                      table of task -> model/effort
  weights.py set <task-id> <model> <effort>   change one row, then sync
  weights.py sync                      regenerate docs tables + agent frontmatter
  weights.py usage [--days N] [--sessions] [--project SUBSTR] [--dir PATH] [--json]

Source of truth: .claude/model_weights.json (the hook reads it directly).
Usage is parsed from Claude Code transcripts: ~/.claude/projects/**/*.jsonl,
assistant lines with message.model and message.usage; deduplicated by message id.
"""
import argparse, datetime, glob, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CFG = os.path.join(ROOT, ".claude", "model_weights.json")
DOCS = {"en": os.path.join(ROOT, "docs", "MODEL_ROUTING.md"), "es": os.path.join(ROOT, "docs", "MODEL_ROUTING.es.md")}
HEAD = {"en": "| Task | Examples in this repo | Model | Effort | Why |", "es": "| Tarea | Ejemplos en este repo | Modelo | Esfuerzo | Por qué |"}
START, END = "<!-- weights:start -->", "<!-- weights:end -->"


def load():
    with open(CFG, encoding="utf-8") as f:
        return json.load(f)


def save(cfg):
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write("\n")


def table(cfg, lang):
    lines = [HEAD[lang], "|---|---|---|---|---|"]
    for t in cfg["tasks"]:
        x = t[lang]
        lines.append("| %s | %s | %s | %s | %s |" % (x["task"], x["examples"], cfg["models"][t["model"]], t["effort"], x["why"]))
    return "\n".join(lines)


def sync(cfg):
    changed = []
    for lang, path in DOCS.items():
        s = open(path, encoding="utf-8").read()
        new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: START + "\n" + table(cfg, lang) + "\n" + END, s, flags=re.S)
        if new != s:
            open(path, "w", encoding="utf-8").write(new)
            changed.append(os.path.relpath(path, ROOT))
    for name, a in cfg.get("agents", {}).items():
        path = os.path.join(ROOT, ".claude", "agents", name + ".md")
        if not os.path.exists(path):
            continue
        s = open(path, encoding="utf-8").read()
        new = re.sub(r"(?m)^model: .*$", "model: " + a["model"], s, count=1)
        new = re.sub(r"(?m)^effort: .*$", "effort: " + a["effort"], new, count=1)
        if new != s:
            open(path, "w", encoding="utf-8").write(new)
            changed.append(os.path.relpath(path, ROOT))
    return changed


def cmd_show(cfg):
    w = max(len(t["id"]) for t in cfg["tasks"])
    for t in cfg["tasks"]:
        print("%-*s  %-7s %-6s  %s" % (w, t["id"], t["model"], t["effort"], t["en"]["task"]))
    for n, a in cfg.get("agents", {}).items():
        print("agent %-12s %-7s %s" % (n, a["model"], a["effort"]))


def cmd_set(cfg, tid, model, effort):
    if model not in cfg["models"]:
        sys.exit("model must be one of: " + ", ".join(cfg["models"]))
    if effort not in cfg["efforts"]:
        sys.exit("effort must be one of: " + ", ".join(cfg["efforts"]))
    for t in cfg["tasks"]:
        if t["id"] == tid:
            t["model"], t["effort"] = model, effort
            save(cfg)
            print("changed:", ", ".join(sync(cfg)) or "nothing")
            return
    for n, a in cfg.get("agents", {}).items():
        if n == tid:
            a["model"], a["effort"] = model, effort
            save(cfg)
            print("changed:", ", ".join(sync(cfg)) or "nothing")
            return
    sys.exit("unknown id; run show. ids: " + ", ".join(t["id"] for t in cfg["tasks"]) + ", " + ", ".join(cfg.get("agents", {})))


def family(model):
    m = (model or "").lower()
    for k in ("opus", "sonnet", "haiku", "fable"):
        if k in m:
            return k
    return m or "unknown"


def collect(base, days=None, project=None):
    """Return {(family, session): [in, out, cache_create, cache_read, msgs]} deduplicated."""
    cutoff = None
    if days:
        cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).isoformat()
    seen, data = set(), {}
    for path in glob.glob(os.path.join(base, "**", "*.jsonl"), recursive=True):
        if project and project not in path:
            continue
        try:
            fh = open(path, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                msg = d.get("message") or {}
                u = msg.get("usage")
                if d.get("type") != "assistant" or not u or not msg.get("model") or msg["model"].startswith("<"):
                    continue
                if cutoff and (d.get("timestamp") or "") < cutoff:
                    continue
                key = (msg.get("id"), d.get("requestId"))
                if key[0]:
                    if key in seen:
                        continue
                    seen.add(key)
                sid = d.get("sessionId") or os.path.basename(path)[:8]
                row = data.setdefault((family(msg["model"]), sid), [0, 0, 0, 0, 0])
                row[0] += u.get("input_tokens") or 0
                row[1] += u.get("output_tokens") or 0
                row[2] += u.get("cache_creation_input_tokens") or 0
                row[3] += u.get("cache_read_input_tokens") or 0
                row[4] += 1
    return data


def fmt(n):
    return "%.1fM" % (n / 1e6) if n >= 1e6 else "%.1fk" % (n / 1e3) if n >= 1e3 else str(n)


def render(data, sessions):
    by = {}
    for (fam, sid), r in data.items():
        t = by.setdefault(fam, [0] * 5)
        for i in range(5):
            t[i] += r[i]
    tot = sum(r[0] + r[1] + r[2] + r[3] for r in by.values()) or 1
    out = ["%-8s %8s %8s %9s %9s %6s %6s  %s" % ("model", "in", "out", "cache_w", "cache_r", "msgs", "%", "")]
    for fam, r in sorted(by.items(), key=lambda kv: -sum(kv[1][:4])):
        share = 100.0 * sum(r[:4]) / tot
        out.append("%-8s %8s %8s %9s %9s %6d %5.1f%%  %s" % (fam, fmt(r[0]), fmt(r[1]), fmt(r[2]), fmt(r[3]), r[4], share, "#" * int(round(share / 2.5))))
    out.append("(%% = share of all tokens incl. cache; %d sessions)" % len({s for _, s in data}))
    if sessions:
        out.append("")
        per = {}
        for (fam, sid), r in data.items():
            per.setdefault(sid, {})[fam] = sum(r[:4])
        for sid, m in sorted(per.items(), key=lambda kv: -sum(kv[1].values()))[:15]:
            s = sum(m.values()) or 1
            out.append("%s  %8s  %s" % (sid[:8], fmt(s), "  ".join("%s %d%%" % (f, round(100 * v / s)) for f, v in sorted(m.items(), key=lambda kv: -kv[1]))))
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show")
    sub.add_parser("sync")
    s = sub.add_parser("set")
    s.add_argument("task"), s.add_argument("model"), s.add_argument("effort")
    u = sub.add_parser("usage")
    u.add_argument("--days", type=int)
    u.add_argument("--sessions", action="store_true")
    u.add_argument("--project")
    u.add_argument("--dir", default=os.path.join(os.path.expanduser("~"), ".claude", "projects"))
    u.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    if a.cmd == "usage":
        data = collect(a.dir, a.days, a.project)
        if not data:
            sys.exit("no usage found under " + a.dir)
        if a.json:
            print(json.dumps([{"model": k[0], "session": k[1], "in": v[0], "out": v[1], "cache_write": v[2], "cache_read": v[3], "msgs": v[4]} for k, v in data.items()]))
        else:
            print(render(data, a.sessions))
        return
    cfg = load()
    if a.cmd == "show":
        cmd_show(cfg)
    elif a.cmd == "sync":
        print("changed:", ", ".join(sync(cfg)) or "nothing")
    else:
        cmd_set(cfg, a.task, a.model, a.effort)


if __name__ == "__main__":
    main()
