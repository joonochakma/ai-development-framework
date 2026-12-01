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

## Project status

The main branch contains the initial framework foundation. Active implementation and installation instructions are available on the [feature/framework-v1 development branch](../../tree/feature/framework-v1). Automation is not yet operational on main. The initial pilot used WBM; its application requirements remain in its own repositories.

Native integrations and permission enforcement require validation. ADF is not a hosted agent runtime or a shared credit pool.
