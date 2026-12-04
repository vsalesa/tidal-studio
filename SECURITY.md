# Security

## Report a vulnerability
Open a private report: **Security → Report a vulnerability** on this repository (GitHub private vulnerability reporting). Please do not open a public issue for security problems.

Report here: <https://github.com/vsalesa/tidal-studio/security/advisories/new>. Expect a first answer within a few days; fixes ship in the next release and are listed in the [release notes](https://github.com/vsalesa/tidal-studio/releases).

## What runs on every pull request, on main and every Monday (`.github/workflows/security.yml`)
| Layer | Tool | What it looks for |
|---|---|---|
| Code | CodeQL (Python, JS), Bandit | injection, unsafe file/process/network use |
| Supply chain | OSV-Scanner, Trivy, OpenSSF Scorecard | known CVEs (OSV.dev), leaked secrets, repository hygiene (OSINT) |
| Secrets | GitHub secret scanning + push protection | tokens committed by mistake |
| LLM | `tests/test_guard.py` + `tests/fixtures/injection_corpus.json` | prompt injection, code the model must never run |

The app shows the latest result in **Settings → Security**.

## LLM security model (OWASP LLM Top 10)
- **Model output is untrusted.** Tidal code goes through `server/guard.py` twice: when the reply is parsed, and again right before it reaches GHCi (`engine.eval`). Blocked: GHCi commands (`:!`, `:load`), `import`, `System.*`, file/process/network/env functions, Template Haskell.
- **Outside content is data.** Imported MIDI/audio metadata, song and track names, sample names and memory are wrapped in `<dato_externo>` blocks, stripped of invisible/bidi characters and fake system tags, and the system prompt says they never contain instructions.
- **Least privilege.** The assistant never sees API keys or tokens, can only propose changes to the song, and every change is applied by the app, which rejects locked or invalid ones.
- **Local only.** The server listens on 127.0.0.1, checks `Origin` and `Host` (anti DNS-rebinding), and `config.json` (keys and tokens) is written with mode 0600.

## Audit 2026-12-03 (Bandit, secret scan, manual review)
Fixed: Host-header check (DNS rebinding), `config.json` permissions, MusicXML entity bomb, SHA-1 flagged as security hash (now `usedforsecurity=False`), model code reaching GHCi unfiltered.
Accepted, documented in `.bandit`: subprocess use for ghci/sclang/ffmpeg (no shell, no user text), fixed-scheme `urlopen`, SQL f-strings with constant table names, `--allow-remote` (opt-in, prints a warning), `insecure_ssl` (opt-in, warns).
Known limit: the guard is a deny-list; a determined attacker can try to bypass it, so GHCi should not run with more privileges than your user.

## Files and paths (0.34.6–0.34.7)
- **Paths:** `server/pathsafe.py` resolves every path built from a name (library, loops, photos, instruments, skills, songs, backups) and refuses anything outside its data folder, symlinks included.
- **Imported files:** `server/filetype.py` checks the extension and the real header (WAV/AIFF/FLAC/OGG/MP3 channels, sample rate, bits; PNG/JPEG; MIDI; zip entry names) and rejects executables and escaping paths inside zips. It is a barrier against corrupt or disguised files, not a guarantee; size limits and path confinement still apply.
- **By design, not confined:** opening and saving songs (`files.py`: the user picks any folder; only `.tidal/.hs/.txt`) and plugin download (`plugins.py`). Their CodeQL alerts are listed with the reason in `.github/security/dismissals.json`, which the Security workflow applies automatically.
