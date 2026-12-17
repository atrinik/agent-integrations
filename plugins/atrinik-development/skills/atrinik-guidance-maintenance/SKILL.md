---
name: atrinik-guidance-maintenance
description: Synchronize Atrinik agent and contributor guidance after contract changes or during drift reviews.
---

# Maintain Atrinik agent guidance

For an audit, stay read-only and report evidenced drift. For requested changes,
use an owned Git worktree in each repository you change. An audit alone does
not authorize cleanup or external writes.

## Gather evidence

1. List the repositories in scope. Each Atrinik component is its own
   repository (for example `atrinik/classic`, `atrinik/content`,
   `atrinik/protocol`); there is no workspace wrapper or shared manifest. In
   each checkout, inspect `git status --short` and the current branch.
   Preserve dirty checkouts and report unavailable ones.
2. Review recent and path-specific history. Verify behavior against code,
   `--help` output, CMake presets, CI workflows, and the relevant README or
   architecture sections.
3. Read each repository's root `AGENTS.md`, the nearest nested guide, and the
   relevant skill. Exclude generated or preserved copies below `build/`.
4. Record path, owner, lines, evidence, and status: current, stale, missing,
   duplicated, or unverifiable.

## Correct ownership and drift

- Keep each root `AGENTS.md` below 150 lines; put the overview, folder map,
  routing, universal safety, and exact contributor commands there.
- Put component architecture and validation in the nearest nested guide. Put
  repetitive non-obvious procedures in skills; use only `name` and a
  trigger-optimized `description` in frontmatter, and align the concise
  imperative body with `agents/openai.yaml`.
- Put operator behavior in `README.md`, lifecycle and trust invariants in
  `docs/ARCHITECTURE.md`, and contributor checks in `CONTRIBUTING.md`.
- Remove stale duplication and link to its owner. Specialist checks load only
  when the affected mechanism needs them. Do not turn a historical incident
  into a universal preflight. Edit only evidenced drift or the requested
  policy, and synchronize only surfaces sharing the contract. For skill
  additions or removals, update inventory tests and UI metadata.
- Guidance must not teach the retired `./atrinik` workspace CLI. Replace such
  instructions with the owning repository's direct commands: for Classic, its
  CMake presets in the pinned build container and `tools/dev/run-local`.
  Links to the archived `atrinik/atrinik` repository at pinned revisions may
  stay as provenance.

## Validate

Run the changed repository's own documented checks (its `CONTRIBUTING.md` or
CI workflow), then:

```sh
git diff --check
```

Run the active Codex `skill-creator` validator for changed skills. For
substantial routing changes, independently exercise realistic task scenarios
with temporary fixtures; do not mutate live resources to test guidance. Add
ShellCheck, actionlint, or builds when relevant. Never claim coverage for
unread checkouts.

## Report

```text
Guidance audit
Scope: repositories and revision/range reviewed
History/direction: evidence-backed themes
Inventory: path | owner | lines | status
Changes:
- path — correction and reason
Validation:
- command — pass, fail, or not run with reason
Gaps:
- inaccessible/unverified contract, or none
```

For a no-change audit, write `Changes: none` and cite supporting evidence.
