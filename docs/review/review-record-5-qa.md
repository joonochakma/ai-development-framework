- Reviewer: adf-qa
- Session: dashboard_chat-7-1796080937
- Reviewed commit: 7c131b2
- Verdict: PASS WITH CONDITIONS

# Review record 5 (QA): delegation boundary

The reviewer's record of the same commit is separate: `docs/review/review-record-5.md`.

## Provenance (recorded by the author session, not by QA)
- QA was the `adf-qa` agent in its own Kiro Crew dashboard chat `chat-7-1796080937` (created 2026-12-01 10:22 AEDT, project `ai-development-framework`), separate from the author's chat. It ran commands and mutations in `/tmp/adf-r5`, a `git archive` copy of the commit.
- Same model family as the author. Not human review; identity and independence are not authenticated.
- Reviewed commit `7c131b2` = `23672a0` plus two documentation files (see `review-record-5.md`, Provenance).
- Text: QA's reply copied from the chat transcript; formatting kept. Nothing was added to the findings.

## QA report (verbatim)

**Verdict: PASS WITH CONDITIONS** for commit `7c131b2`. It is a docs-only commit on top of `23672a0`, and all findings below are Low or Info. I changed nothing in the repo and installed nothing globally. `git status` is clean. All mutation work was done in `/tmp/adf-r5`, a `git archive` copy of the commit.

**Baseline**

| Command | Result |
|---|---|
| `python3 -m unittest discover -s tests` | Ran 151 tests, OK |
| `python3 scripts/adf.py check` | `ok` |
| `python3 scripts/adf.py scan` | Gitleaks 8.30.1, no leaks in history or working tree |
| `verify_default_servers.py` (Crew's bundled Python) | `RESULT: BOUNDARY HOLDS`. The output matches `.after.txt` except one Crew config warning line. |
| `project_wire.py` | The PM gets `kirocrew-core` with the 3 spawn grants and `kirocrew-cron` excluded. The reviewer gets no Crew server and 7 read-only tools. |

**Negative authorization tests.** I ran 38 spec mutations through `boundary_errors`:
- **Rejected (35):**
  - Wildcards (`*`, `@builtin`, `@kirocrew-core/*`).
  - Case and whitespace variants of crew tool names.
  - Missing, per-tool or glob opt-outs.
  - A hand-declared `kirocrew-core` or `KiroCrew-Core` in `mcpServers`.
  - Non-list fields.
  - A non-PM role renamed to `adf-project-manager`.
  - For the PM: a 4th crew tool, a whole-server grant, a missing grant, a missing cron opt-out, excluding core, and spawn tools in `allowedTools`.
- **Passed (3):** a non-PM role with an `mcpServers` alias `crew`, the PM with a duplicate grant, and the PM with `includeMcpJson` true.

I ran the validator-passing shapes through Crew's own `with_default_crew_servers`:
- **`crew` alias:** it mounts only that user-declared server, not `kirocrew-core` or `kirocrew-cron`.
- **Duplicate grant:** it adds no new capability.
- **`includeMcpJson`:** this one is not a crew path.

I found no spec that passes `boundary_errors` and still gets a Crew server or spawn tool mounted, apart from the declared memory-tool gap below.

**Test strength**
- **Validator disabled:** 15 of 24 boundary tests fail, which matches the claim.
- **`check()` call site removed:** 14 tests fail, so the wiring is covered.
- **Rule-level mutations:** I ran 18 and 15 were caught. The 3 survivors are:
  - The `.strip()` call in `_names_crew`.
  - The `"kirocrew-" in e` clause in `_names_crew`.
  - Case-insensitive matching of the `mcpServers` key.

**Findings**

| ID | Sev | Finding |
|---|---|---|
| F1 | Low | The validator rejects specs Crew accepts as opt-outs: `managedToolPolicy.excludeServers` and `@server/*`. That is safe and strict, but it contradicts the docstring's "opted_out" parity. Document it. |
| F2 | Low | Three validator branches have no test (the `.strip()` call, the `"kirocrew-" in e` clause, and case-insensitive `mcpServers` matching). Crew compares `server in declared` exactly, so case-insensitivity is stricter than needed. Add tests or drop the branches. |
| F3 | Low | A non-PM role can list a crew tool in `allowedTools`, because only `tools` is checked. `check()` catches it through the "allowedTools not a subset of tools" rule, and the role opts out anyway, so nothing is exposed. |
| F4 | Info | The PM can carry a duplicate spawn grant, and `includeMcpJson` is not boundary-checked. Neither adds capability. |
| F5 | Info | The credit-limit section of `docs/pilot/autonomous-exercise.md` matches `subagents.md`. Credits are reported after a run (`spawn_status`) and `max_turns` is a tool-call budget. The doc correctly says per-run and total limits are not hard caps. |

**Could not verify**
- **Runtime enforcement:** what KAS enforces at runtime. The offline projection shows only what Crew sends, and no live run was done.
- **Gap the author declared:** a session granted orchestrator memory gets Crew's `memory` tool regardless of `tools`. I did not test it.
- **`managed_mcp_spec_entry`:** it is stubbed with a placeholder in both pilot scripts.
- **Independence:** this review does not prove independence. It is a fresh QA session in the same model family as the author.

Conditions: record this in `docs/review/review-record-5.md`, and address F1 and F2 or accept them. No handover file was written, because the repo is read-only for me in this task.

## Disposition
See `docs/review/review-record-5-disposition.md`.
