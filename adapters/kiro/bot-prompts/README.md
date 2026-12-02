# Kiro Crew Bot prompts

Status: DRAFT, not runtime-tested. These are prompt texts for people who want a Kiro Crew Bot to play an ADF role. They are not agent specs and `adf.py` does not install them.

## Read first
- A Bot must start from the built-in `kirocrew` template (Kiro Crew refuses any other). It therefore starts with the full worker tools, not the narrow tool list of the matching `adf-*` spec.
- A prompt is a rule, not enforcement. The read-only roles below are read-only only if you remove the write, shell, spawn and cron tools from the Bot yourself in the Bot editor. `adf.py check` does not look at Bots.
- A Bot is not a spawn target of `adf-project-manager`. That spec may start only the seven `adf-*` names, and its prompt forbids passing `crew=`.
- Create a Bot only with the owner's approval. Do not give a Bot a schedule, check-in or cron unless the owner approved it.

## How to use
1. Pick a role file in this folder.
2. Create the Bot in Kiro Crew. Set its workspace to one project folder.
3. Paste the text between the `BEGIN PROMPT` and `END PROMPT` lines into the Bot's instructions.
4. Replace the three placeholders:
   - `<ADF_HOME>`: absolute path of your ADF checkout (pin a commit).
   - `<PROJECT_CONTEXT>`: path of the project instruction file (for example the project's `AGENTS.md`). Keep project content out of ADF.
   - `<TASK_BACKLOG>`: where approved tasks live.
5. Remove the tools the role must not have (table below).

## Tools to remove per role
| Role file | Keep | Remove from the Bot |
|---|---|---|
| `architect.md`, `product-analyst.md`, `reviewer.md` | read, search, list | write, edit, shell, spawn, cron, memory write |
| `developer.md`, `devops.md`, `documentation.md`, `qa.md` | read, search, write, shell | spawn, cron |
| `project-manager.md` | read, search, write, shell | cron; spawn only if the owner approves delegation |

## Limits that remain
- No per-repository write limit and no test-path limit for QA exist in ADF or in Kiro Crew specs. The prompts ask for them; nothing enforces them.
- Reviewer independence is not authenticated. Use a fresh session with no developer context, and let a human confirm.
- Credit use is not reported by ADF. Ask the Bot to note it in the handover as `unknown` if it cannot read it.
