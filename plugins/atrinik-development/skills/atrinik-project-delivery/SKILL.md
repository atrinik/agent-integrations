---
name: atrinik-project-delivery
description: Coordinate authorized Atrinik multi-issue projects across repositories, owned worktrees, dependencies, review, and acceptance.
---

# Coordinate an Atrinik project

Own the authorized project through verified acceptance. Launch, direct, reuse,
and review workers yourself; do not ask the user to relay messages or restart a
session merely to cross a milestone. Create a persistent goal only when the user
explicitly requests one. Skill selection is not write authority, and this
coordination does not broaden product scope, repository ownership, external
write, merge, or deployment authority.

Each leaf is ordinary source work: an owned Git worktree in the owning
repository (`git worktree add`), with its own build directory, delivered as a
pull request through that repository's normal contract. A pinned build
container may run toolchain checks without owning the delivery. Existing dirty
worktrees and foreign sessions stay external until their owner hands them off;
never copy their patches into a new leaf.

## Plan and delegate

Verify the live parent, acceptance, repository ownership, issue/PR graph,
dependencies, existing work, and granted external operations. Reconcile native
issue relationships and prose. Mark foreign or uncertain work as external; do
not assign it to a new writer.

Keep a compact, durable milestone plan built from live Git and PR evidence,
somewhere a resumed session can read it (a file or issue comment the owner
chooses; never one that exposes credentials): goal and acceptance, completed
artifacts and the revision/environment where their evidence is valid,
remaining dependencies, exact repository/worktree/path ownership, authority
limits, and the next runnable action. The plan grants no Git worktree reuse or
external authority.

Expose all ready, disjoint work up to actual runtime capacity. Keep model-worker
capacity separate from CPU/GPU/build limits, dependencies, file ownership, and
shared-resource conflicts. Prefer:

- GPT-6 Astra for architecture, ambiguity, security/concurrency decisions, and
  independent integrated review;
- GPT-5.6 Sol for ordinary implementation;
- Terra for narrow tests and mechanical refactors; and
- Luna for bounded extraction or inventory.

Use an available sufficiently capable model if a preference is unavailable,
and escalate when uncertainty or failed approaches require stronger reasoning.
Reuse a related worker for follow-up instead of growing unrelated history.

Each writing worker owns one repository worktree and a disjoint path or branch.
Tell it other workers are active and that it must preserve their changes. Send a
compact task packet with the goal, acceptance, exact repository/base/branch and
owned paths, dependencies, authority limits, relevant instructions, validation,
and stop boundary. Keep credentials and private recovery data out of packets.
Workers may create narrowly required code, fixtures, tests, commits, and PR
preparation to repair an in-scope source failure. That exception does not
independently grant live runtime, deployment, merge, or external mutations
beyond the user's existing authorization.

## Converge and hand off

Keep unaffected lanes moving. A blocker report must identify the concrete
operation, resource or conflict, explain why it matters, and name the event that
makes retry useful. Do not repeatedly poll unchanged state; use a watcher or a
pending tool call where available.

Treat worker output as provisional. Route findings to the owning worker, then
run integrated validation and an independent final review. Readiness is not
merge or deployment authority.

At every milestone, leave the durable plan with:

- goal and acceptance;
- completed artifacts and valid evidence, including revision/environment;
- remaining dependencies and exact ownership;
- authority limits; and
- the next runnable action.

Refresh evidence after relevant base, head, dependency, environment, or graph
changes. Close the parent only with explicit closure authority and current
criterion-by-criterion terminal evidence. Otherwise report exact remaining
actions, owners, and runnable lanes without claiming the project complete.
