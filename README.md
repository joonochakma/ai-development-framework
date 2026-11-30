# AI Development Framework

Private, reusable framework for coordinating AI-assisted software development across projects. Provider-neutral policies, agent roles, handovers and quality gates; native integrations require validation.

Initial pilot: WBM. Project-specific requirements remain in their respective repositories.

Status: foundation initialization; automation not yet operational.

## Use
- `python3 scripts/adf.py check` validate repo and specs
- `python3 scripts/adf.py sync-kiro` install `adf-*` agents to `~/.kiro/agents`
- `python3 scripts/adf.py install-codex --target <dir>` write Codex `AGENTS.md`
- `python3 -m unittest discover tests`
Handovers: `docs/handovers/`.
