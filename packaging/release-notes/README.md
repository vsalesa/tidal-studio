# Release notes

Every release gets notes. `tools/release_notes.py <tag>` builds them from the merged PRs since the previous tag
(title + "## Summary" bullets, English) plus a Spanish section. To hand-write them, add `<version>.md` (English)
and `<version>.es.md` (Spanish) here before bumping `packaging/VERSION`. Releases whose notes are empty, a bare
PR-title list or a copy of another version are rewritten automatically on the next push to main touching `packaging/`.
