# AI Development Framework (ADF)

A reusable, provider-neutral foundation for structured AI-assisted software development across projects, repositories and coding assistants.

## Why ADF exists

AI coding assistants can accelerate delivery, but conversations, requirements and implementation decisions often become fragmented across tools and sessions. Switching assistants, reaching usage limits or onboarding another developer can mean rebuilding context and repeating work.

ADF aims to make the development process persistent, repeatable and independent of any single AI provider. Project knowledge belongs in version-controlled documentation, not exclusively in chat history.

## Features

- **Shared agent roles:** project management, product analysis, architecture, development, DevOps, QA, independent review and documentation.
- **Provider-neutral instructions:** reusable development standards and policies with tool-specific integration where supported.
- **Project isolation:** project-specific requirements, context and configuration remain separate.
- **Persistent handovers:** record decisions, completed work, verification evidence, blockers and next steps.
- **Quality gates:** structured testing, review and human approval before release.
- **Permission boundaries:** role-based tool policies and least-privilege guidance; enforcement depends on the host integration.
- **Multi-repository workflows:** coordinate changes across applications, services, infrastructure and documentation without requiring a monorepo.
- **Validation tooling:** check framework configuration and run automated tests; optional secret scanning where available.

## Intended users

Solo developers, small engineering teams and organisations using multiple AI coding assistants across new or existing software projects. ADF is not tied to a programming language, cloud provider or application architecture.

## Development workflow

```mermaid
flowchart TD
    A[Requirements and backlog] --> B[Project management and planning]
    B --> C[Architecture and design]
    C --> D[Implementation]
    D --> E[Testing and review]
    E --> F{Quality gates satisfied?}
    F -->|No| D
    F -->|Yes| G[Human approval and release]
    G --> H[Documentation and handover]
    H --> A
```

Git repositories hold durable project context. Coding assistants consume the relevant instructions and handovers, implement scoped changes and record evidence for the next session.

## Agent roles

| Role | Responsibility |
| --- | --- |
| Project manager | Coordinate scope, dependencies, tasks and handovers |
| Product analyst | Clarify requirements and acceptance criteria |
| Architect | Design solutions and document trade-offs |
| Developer | Implement scoped changes and tests |
| DevOps | Manage infrastructure, CI/CD and deployment readiness |
| QA | Verify functionality and report defects |
| Reviewer | Independently assess code, security and quality |
| Documentation | Maintain specifications, decisions and handovers |

These are responsibilities, not a guarantee that every host can automatically spawn or enforce separate agents.

## Design principles

Keep shared framework policy separate from project requirements. Prefer explicit scope, small reviewable changes, evidence-based completion and human control over consequential actions. Never store credentials in agent instructions or handovers. Treat host-specific permissions as a separate enforcement layer.

## Tool compatibility

| Tool | Integration | Status |
| --- | --- | --- |
| Kiro | Agent configuration via sync tooling | Pilot integration; validate permissions and scope locally |
| Codex | Generated AGENTS.md | Installation command available; runtime validation required |
| Other assistants | Shared policies and handover documents | Manual adoption; native adapters not assumed |

## Getting started

Supported platforms for the current tooling: macOS and Linux. Python 3 is required.

```sh
python3 scripts/adf.py check
python3 -m unittest discover -s tests
```

For Codex, generate instructions in a target project:

```sh
python3 scripts/adf.py install-codex --target <dir>
```

For Kiro, the documented global installation command is:

```sh
python3 scripts/adf.py sync-kiro
```

This writes adf-* agents to ~/.kiro/agents. Review the command options and existing configuration before installation; prefer project-scoped setup when isolation is required. Review generated files before using them.

Optional secret scan (requires an existing Gitleaks installation; does not install it):

```sh
python3 scripts/adf.py scan
```

## Documentation and handovers

- [Handovers](docs/handovers/)
- [Trust model and known limits](docs/trust-model.md)
- [Review records](docs/review/)

## Project status and limitations

Development-stage framework. The initial pilot used WBM, but its application requirements are not part of ADF's general scope. Review through round 4 was performed by same-family agent sessions (READY WITH CONDITIONS), not independent human review. The latest commit has not been independently verified. Native integrations, orchestration and permission enforcement must be validated before relying on them. ADF is not itself a hosted agent runtime or a shared credit pool.

