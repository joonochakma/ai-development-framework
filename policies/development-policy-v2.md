# Development policy v2
User accepted proposed D1–D20 defaults. This policy supersedes conflicting workflow.md defaults, subject to actual tool permissions and repository rules.
- Select approved Trello tasks automatically; continue without per-task prompting. Skip blocked tasks and document blockers.
- Fix minor bugs and make bounded minor enhancements autonomously: no new product scope, public API changes, dependencies with material risk, permission changes or cloud spend without approval. Escalate ambiguity.
- Commit and push feature branches; prepare PRs automatically when permitted. Follow each project's PR policy; default to deferring PR creation until authorized. Never auto-merge.
- Require independent review and actual test evidence before completion; run lint, tests, builds and bounded repair attempts. If independent review unavailable mark pending review.
- Update Trello, documentation and handovers with evidence; distinguish implemented, reviewed, merged and deployed states.
- Parallel agents use isolated worktrees and task reservations; coordinate shared contracts and avoid concurrent edits to same branch.
- Development deployments permitted only to explicitly approved environments within established security and cost limits; no production deployment, new paid resources or destructive operations without approval.
- Identify security issues and technical debt, record proposals, generate stand-up reports. Do not expose secrets.
- Agents may propose changes to their own instructions but human approval required before adoption. Share version-controlled configurations between developers.
- Native Kiro configuration and orchestration remain unverified; no claim of installation or automatic execution. Keep project-specific documentation in project repositories.
