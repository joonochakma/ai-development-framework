# Quality and security policy — approved 2026-11-30
D36–D50 confirmed. These are requirements, not implemented checks.
- D36–D37: Scan dependencies and changes for vulnerabilities and secrets; redact findings, block exposed credentials and escalate rotation; never commit secrets.
- D38–D39: Require tests for new functionality and compatibility checks for existing API contracts; breaking changes require approval and migration plan.
- D40: Review AWS cost estimates and changes using available evidence; no unauthorized provisioning or expenditure.
- D41–D42: Update architecture diagrams when service boundaries change; maintain versioned central API contract registry.
- D43–D45: Test responsive frontend, accessibility and performance regressions using agreed baselines; report missing tooling or thresholds rather than claiming compliance.
- D46–D47: Maintain rollback instructions and generate release notes from verified changes.
- D48: Mandatory privacy and tenant isolation review including negative authorization tests for affected features.
- D49: Agents may challenge implementations with evidence; resolve blocking findings before completion.
- D50: Require actual test and independent review evidence before declaring complete; distinguish implementation, review, merge and deployment. Missing evidence means pending verification.
Implementation tooling, thresholds and CI integration remain to be validated per repository. Existing approval and deployment boundaries remain in force.
