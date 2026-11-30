# Kiro Crew adapter
Per Kiro Crew docs shipped with KiroCrew.app (`kiro_crew/docs/agent-spec-fields.md`; not runtime-tested): specs live at `~/.kiro/agents/<name>.json`; kiro-cli silently falls back to its default agent when a spec has unknown keys. `kirocrew agent validate agents/specs` checked all 8 specs (0 problems) on 2026-11-30.
Install: `python3 scripts/adf.py install-kiro` (or `sync-kiro` to prune stale `adf-*` specs). Only `adf-*.json` files are touched.
Caveat: the `codex` ACP backend receives no agent spec, so these specs apply to the Kiro surfaces only. Automatic orchestration of these agents is not verified.
