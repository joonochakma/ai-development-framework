# Codex adapter
Verified: Kiro Crew docs say the Codex backend gets no agent spec; it reads `AGENTS.md` (steering-and-hooks.md). So the portable layer is `AGENTS.md`.
Install: `python3 scripts/adf.py install-codex --target <project dir>` writes `AGENTS.md` with the framework rules and roles.
Not verified: Codex CLI is not installed on this machine, so Codex-native config (`config.toml`, custom prompts) and subagent behaviour were not tested and are not implemented.
