# Security policy · Política de seguridad

## Reporting a vulnerability

Please **do not open a public issue** for security problems. Use **Security → Report a vulnerability** on this repository, or write to **contact@devleck.com**. Include what you found, how to reproduce it and the impact you think it has. You can expect an acknowledgement within a few days.

*Por favor no abras un issue público: usa el reporte privado de GitHub o escribe a contact@devleck.com.*

## Scope

This tool runs locally on the user's machine. Areas of interest:

- `install.sh`, `install.ps1`, `scripts/setup.mjs`: what gets installed and downloaded (models are pinned and verified by SHA-256).
- `scripts/update.mjs`: replacing files of an existing installation from a zip.
- `engine/clipper/download.py`: handling of URLs, video metadata and file names.
- The handling of `cookies.txt`, which is a user credential.
- The hooks in `.claude/`, which run when the folder is opened with Claude Code.

## How secrets are handled

The project needs no API keys and stores no secrets in the repository. A `cookies.txt` supplied by the user stays on their machine and is ignored by git, as are style profiles, downloaded videos and finished clips.
