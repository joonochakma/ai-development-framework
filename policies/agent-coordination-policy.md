# Agent coordination policy — approved 2026-11-30
D21–D35 confirmed by product owner. Requirements, not evidence of implemented automation.
- D21/D32: Resume unfinished work and recover interrupted sessions from durable handovers; verify branch, commit, working tree and tests before resuming.
- D22/D23: Prioritize approved tasks by dependencies and business value; assign by specialization.
- D24: Reserve tasks centrally and use isolated worktrees; prevent duplicate work and concurrent conflicting edits.
- D25/D26: Maintain versioned development memory and reusable validated solutions in GitHub; never store credentials or sensitive customer data.
- D27: Update stale documentation automatically; require approval for significant deletions.
- D28: Switch providers when usage limits are reached only where supported and authorized; preserve handover, respect quotas and provider permissions. Otherwise stop safely and record next action.
- D29: Optional JC Lab Ollama adapter for lightweight tasks; validate connectivity, data handling and quality before enabling.
- D30/D31: Track available token and cost metrics; mark unavailable metrics unknown; route simple tasks to cheaper capable models and complex tasks to stronger models within approved budgets.
- D33: Maintain central activity log with task, agent, repository, branch, commit, test/review evidence and status; redact secrets.
- D34: Escalate only when human intervention is necessary under development-policy-v2.md; continue unrelated safe work where possible.
- D35: Generate daily development progress reports covering completed work, review status, blockers, next tasks and available usage metrics. Delivery schedule and channel pending; no scheduled automation enabled by this document.
Native Kiro orchestration, provider switching, metrics and local LLM integration require technical validation. Existing approval boundaries remain in force. Reusable repository initialized.