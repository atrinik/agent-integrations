---
name: atrinik-content-change
description: Change authored content on `main`, including maps, archetypes, media, and scripts.
---

# Atrinik content change

`content@main` is the sole authored source for replacement and Classic targets.
Use a `content` worktree and select the target-specific publisher during
validation; never edit, recreate, or create a PR against the former `1.x`
line. Retained `content-1x` checkouts, artifacts, and records are immutable
migration or release evidence. When drafting a linked content/Classic issue,
name `content@main` and the Classic-target artifact generated from it. Use a
separate owned worktree in each repository that cross-repository work touches.

## Establish the contract

1. Select the exact checkout/branch and read its root and nearest `arch/` or
   `maps/` guides.
2. Use `tools/content_catalog` for stable identities and references; trace each
   affected map, archetype, animation, image, artifact, treasure, faction,
   interface, and script.
3. Preserve layout, formatting, case, attribution, and per-asset licenses.
   Exclude unrelated normalization and never mask missing references.
4. Treat embedded Python as Classic runtime code. Isolate generated runtime
   output and never overwrite mutable server state.

## Validate

Run the checkout's aggregate contract, schema, syntax, and runtime validator:

```sh
python3 tools/validate.py
git diff --check
```

Run focused or read-only world audits only when relevant. `classic-runtime`
runs the content release locked by Classic's dependency sync, not a content
checkout, so live Classic checks of an unreleased content change are not
supported: do not hand-edit Classic's synced runtime content to fake one.
After a content release and a Classic lock update, verify live behavior with
`classic-runtime`.
