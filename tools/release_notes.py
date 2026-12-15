#!/usr/bin/env python3
"""Release notes for a tag: what changed since the previous tag (English) plus a Spanish section.

usage: release_notes.py <tag> [--prev TAG] [--head SHA]   (needs `gh`, GH_TOKEN, GITHUB_REPOSITORY)
English = each merged PR's title and its "## Summary" bullets. Spanish = packaging/release-notes/<v>.es.md
when present, otherwise the PR list with a pointer to README.es.md. packaging/release-notes/<v>.md
(hand-written English) replaces the generated English part.
"""
import argparse, json, os, re, subprocess, sys

REPO = os.environ.get("GITHUB_REPOSITORY", "vsalesa/tidal-studio")


def gh(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    return json.loads(out.stdout) if out.returncode == 0 and out.stdout.strip() else None


def tags():
    rows = []
    for page in (1, 2, 3):
        r = gh(f"repos/{REPO}/tags?per_page=100&page={page}") or []
        rows += r
    key = lambda n: tuple(int(x) for x in re.findall(r"\d+", n))
    return sorted((t["name"] for t in rows if re.fullmatch(r"v\d+\.\d+\.\d+", t["name"])), key=key)


def summary(body):
    m = re.search(r"##\s*Summary\s*\n(.*?)(?:\n##\s|\n---|\Z)", body or "", re.S)
    return (m.group(1).strip() if m else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--prev")
    ap.add_argument("--head")
    a = ap.parse_args()
    v = a.tag.lstrip("v")
    ts = tags()
    prev = a.prev or next((t for t in reversed(ts) if t != a.tag and
                           tuple(map(int, t[1:].split("."))) < tuple(map(int, v.split(".")))), None)
    head = a.head or a.tag
    prs = {}
    if prev:
        cmp = gh(f"repos/{REPO}/compare/{prev}...{head}") or {}
        for c in cmp.get("commits", []):
            line = c["commit"]["message"].splitlines()[0]
            m = re.search(r"\(#(\d+)\)\s*$", line)
            if m:
                prs[int(m.group(1))] = line
                continue
            # Rebase-merged PRs (Victor's rule) keep their own commit message, with no "(#N)": ask GitHub which PR owns the commit
            for pr in gh(f"repos/{REPO}/commits/{c['sha']}/pulls") or []:
                if pr.get("merged_at"):
                    prs.setdefault(pr["number"], line)
    en, es = [], []
    for n, line in sorted(prs.items()):
        p = gh(f"repos/{REPO}/pulls/{n}") or {}
        title = p.get("title") or re.sub(r"\s*\(#\d+\)$", "", line)
        s = summary(p.get("body"))
        en.append(f"### {title} (#{n})\n" + (s + "\n" if s else ""))
        es.append(f"- {title} (#{n})")
    nf = f"packaging/release-notes/{v}.md"
    ef = f"packaging/release-notes/{v}.es.md"
    out = ["## What's new in " + a.tag, ""]
    if os.path.exists(nf):
        out += [open(nf).read().strip(), ""]
    else:
        out += ["\n".join(en) if en else "Maintenance release.", ""]
    out += ["## Novedades (español)", ""]
    if os.path.exists(ef):
        out += [open(ef).read().strip()]
    else:
        out += ["Cambios de esta versión (detalle en inglés arriba; guía completa en `README.es.md`):", ""] + (es or ["- Versión de mantenimiento."])
    out += ["", f"**Full Changelog**: https://github.com/{REPO}/compare/{prev}...{a.tag}" if prev else ""]
    print("\n".join(out))


main()
