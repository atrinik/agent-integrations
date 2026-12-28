# Provenance

This repository is MIT licensed. Six of the plugin's skills descend from
Atrinik workflow skills imported from the public `atrinik/atrinik` repository
at the full revision recorded in the installed plugin's
[`provenance.json`](plugins/atrinik-development/provenance.json), under that
repository's MIT license. The record keeps the original Git tree identities and
the license blob of that import.

No Git history or source material from the deleted private repository that
formerly used the `atrinik/agent-integrations` name is part of this public
repository. This public repository reuses only that name. The deleted
repository was used only as an already-reviewed package-shape reference; it is
not a public provenance source.

The three Classic skills are new MIT work and have separate authorship entries
in the provenance record; they do not inherit the imported wrapper
provenance. Their interface observations name the public Classic revisions
whose commands they describe.

## Plugin 2.0.0

The `./atrinik` workspace CLI was retired and `atrinik/atrinik` archived; the
archived repository stays readable at the recorded revisions. Plugin 2.0.0
removed the six imported skills and five packaged reference documents that
taught only that CLI. The import record lists them under `retired` with their
original identities, so the history of what was imported stays complete.

Earlier releases pinned individual locally edited files to reviewed commits
and had CI fetch those commits to verify the bytes. Plugin 2.0.0 replaced that
with a static record: `local_changes` lists each later local change with its
commit (or, for this release, its plugin version), the paths it touched or
removed, and a summary. Git history remains the authoritative record of every
edit.

Package validation checks the record against the package offline: the
imported and retired skill sets, the MIT license blob, the Classic interface
observations, and that every recorded path stays inside the plugin.
