# AI Development Framework

Private, reusable framework for coordinating AI-assisted software development across projects. Provider-neutral policies, agent roles, handovers and quality gates; native integrations require validation.

Initial pilot: WBM. Project-specific requirements remain in their respective repositories.

Status: foundation initialization; automation not yet operational.

## Use
- `python3 scripts/adf.py check` validate repo and specs
- `python3 scripts/adf.py sync-kiro` install `adf-*` agents to `~/.kiro/agents`
- `python3 scripts/adf.py install-codex --target <dir>` write Codex `AGENTS.md`
- `python3 scripts/adf.py scan` run Gitleaks if you already have it (never installs it)
- `python3 -m unittest discover -s tests`
Handovers: `docs/handovers/`. Trust model and known limits: `docs/trust-model.md`. Review records: `docs/review/`. macOS and Linux only. Not independently verified at the latest commit: reviewed through round 4 by same-family agent sessions (READY WITH CONDITIONS), not human review.
