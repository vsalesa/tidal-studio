#!/usr/bin/env python3
"""Screenshot-freshness hook (stdlib only). Warns, never blocks.
Runs on SessionStart and UserPromptSubmit. If packaging/VERSION differs from docs/screenshots/.version (written by a
COMPLETE tools/refresh_screenshots.sh run), it tells Claude the screenshots are stale for this version.
"""
import json, os, sys

root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
def read(p):
    try:
        return open(os.path.join(root, p)).read().strip()
    except OSError:
        return None
ver, stamp = read("packaging/VERSION"), read("docs/screenshots/.version")
if ver and stamp != ver:
    msg = ("SCREENSHOTS STALE: packaging/VERSION is %s but docs/screenshots/.version is %s. Victor's rule: every release retakes ALL "
           "screenshots (README EN+ES, docs, gh-pages). Before declaring a release/PR ready, run tools/refresh_screenshots.sh "
           "(resumable, copies after each stage; setsid nohup it, ~1h) and follow docs/RELEASE_CHECKLIST.md. Never say screenshots "
           "are updated until the stamp equals VERSION and the images are committed." % (ver, stamp or "missing"))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": json.load(sys.stdin).get("hook_event_name", "UserPromptSubmit") if not sys.stdin.isatty() else "UserPromptSubmit", "additionalContext": msg}}))
