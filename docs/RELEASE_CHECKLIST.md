# Release checklist

Rule (Victor, 2026-12-02): **every release refreshes ALL screenshots** (README EN + ES, `docs/screenshots/`) **and the website** (gh-pages). Not only the new feature's shots.

1. Retake every scripted scene: `tools/refresh_screenshots.sh` (English + Spanish, see `docs/screenshot-tool/README.md`).
2. Retake the scenes that have their own script (`tabs.js`, `v0*.js`, `ghimport.js`) when their UI changed.
3. New feature: add its graphical section screenshot (English).
4. Update README EN/ES and `docs/index.html` (What's new table, version links).
5. Bump `packaging/VERSION` on main (publishes the Release).
6. Sync gh-pages (now automatic: .github/workflows/pages.yml on every push to main touching docs/; manual fallback): `git archive origin/main docs | tar -x --strip-components=1` in a worktree on `origin/gh-pages`, keep `.nojekyll`, push.


Guards (2026-12-15): the screenshot script is resumable (stable work dir /tmp/tidal-shots, FRESH=1 starts over; copies images after every stage; a COMPLETE run writes docs/screenshots/.version). tests/test_screenshots_stamp.py fails if the stamp differs from packaging/VERSION, and .claude/hooks/screenshots_stale.py reminds Claude on every prompt. Run it detached: `setsid nohup tools/refresh_screenshots.sh &` (a session restart killed a plain background run).
Release notes (2026-12-15): PRs are rebase-merged, so commits carry no "(#N)"; tools/release_notes.py now asks GitHub which PR owns each commit, and the notes job rewrites bodies that only say "Maintenance release.". Check the Release page shows PR titles after publishing.
Screenshots workflow (2026-12-15): .github/workflows/screenshots.yml retakes everything on a runner (manual or on VERSION change) and opens a PR with docs/screenshots only; merging it triggers pages.yml. Releases no longer wait for screenshots. Its first run is untested: if it fails, fall back to tools/refresh_screenshots.sh and fix the workflow.
