# Codex adapter
Per Kiro Crew docs shipped with KiroCrew.app (`kiro_crew/docs/steering-and-hooks.md`, `agent-spec-fields.md`; not runtime-tested): the docs say the Codex backend gets no agent spec; it reads `AGENTS.md` (steering-and-hooks.md). So the portable layer is `AGENTS.md`.
Install: `python3 scripts/adf.py install-codex --target <project dir>` writes `AGENTS.md` with the framework rules and roles.
Not verified: Codex CLI is not installed on this machine, so Codex-native config (`config.toml`, custom prompts) and subagent behaviour were not tested and are not implemented.
