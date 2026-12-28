from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/atrinik-development"
SKILLS = PLUGIN / "skills"
EXPECTED_SKILLS = {
    "atrinik-content-change",
    "atrinik-github-governance",
    "atrinik-guidance-maintenance",
    "atrinik-linux-gpu-qualification",
    "atrinik-project-delivery",
    "atrinik-protocol-change",
    "classic-native-change",
    "classic-protocol-change",
    "classic-runtime",
}
# Retired in 2.0.0 with the ./atrinik workspace CLI; they must not come back.
RETIRED_SKILLS = {
    "atrinik-c-change",
    "atrinik-issue-delivery",
    "atrinik-multi-repo-workspace",
    "atrinik-program-delivery",
    "atrinik-server-runtime",
    "atrinik-test-scenario",
}
CLASSIC_SKILLS = {
    "classic-native-change",
    "classic-protocol-change",
    "classic-runtime",
}
IMPORTED_SKILLS = EXPECTED_SKILLS - CLASSIC_SKILLS
# Sized for the nine 2.0.0 skills with about 25% headroom.
MAX_IMPORTED_CATALOG_BYTES = 1_300
MAX_IMPORTED_SKILL_BYTES = 25_000
MAX_CLASSIC_SKILL_BYTES = 24_000
RETIRED_DOCUMENTS = {
    "docs/COORDINATOR_AUTH.md",
    "docs/LINUX_EXECUTION.md",
    "docs/RUNTIME_HANDOFF.md",
    "docs/SOURCE_DELIVERY.md",
    "docs/WINDOWS_GPU_PREFLIGHT.md",
}
LINK = re.compile(r"\[[^]]+\]\(([^)]+)\)")
WRAPPER = "https://github.com/atrinik/atrinik.git"
CLASSIC = "https://github.com/atrinik/classic.git"
IMPORT_REVISION = "476cf9dad436ce7b5fb89113c46014fcca3b8f77"
SHA = re.compile(r"[0-9a-f]{40}")
PLUGIN_PREFIX = "plugins/atrinik-development/"


def git_blob(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def is_sha(value: object) -> bool:
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def validate_provenance(provenance: dict) -> None:
    """Check the static provenance record against the package as it stands.

    The record describes where imported content came from and which later
    local changes were made. It does not pin current bytes: Git history is the
    record of each edit.
    """
    if set(provenance) != {"schema_version", "policy", "imports", "original_work", "local_changes"}:
        raise ValueError("Unexpected provenance sections")
    if provenance["schema_version"] != 2 or provenance["policy"].get("self_revision_pin") is not None:
        raise ValueError("Unexpected provenance schema or policy")
    imports = provenance["imports"]
    if not isinstance(imports, list) or len(imports) != 1:
        raise ValueError("Expected exactly one import record")
    record = imports[0]
    if record.get("repository") != WRAPPER or record.get("revision") != IMPORT_REVISION:
        raise ValueError("Unexpected import origin")
    license_record = record.get("license", {})
    if (license_record.get("spdx") != "MIT" or license_record.get("path") != "LICENSE"
            or license_record.get("blob") != git_blob(PLUGIN / "LICENSE")):
        raise ValueError("Import MIT license does not match the packaged notice")
    shipped = set()
    for skill in record.get("skills", []):
        name = skill.get("source_path", "").removeprefix(".agents/skills/")
        if (skill.get("source_path") != ".agents/skills/" + name
                or skill.get("destination_path") != PLUGIN_PREFIX + "skills/" + name
                or not is_sha(skill.get("tree")) or name in shipped):
            raise ValueError("Unexpected imported skill record")
        if not (ROOT / skill["destination_path"] / "SKILL.md").is_file():
            raise ValueError("Imported skill is missing from the package")
        shipped.add(name)
    if shipped != IMPORTED_SKILLS:
        raise ValueError("Imported skill records differ from the packaged imported skills")
    retired = record.get("retired", {})
    if retired.get("plugin_version") != "2.0.0" or not str(retired.get("reason", "")).strip():
        raise ValueError("Missing retirement record")
    retired_skills, retired_documents = set(), set()
    for entry in retired.get("entries", []):
        source = entry.get("source_path", "")
        if source.startswith(".agents/skills/"):
            if set(entry) != {"source_path", "tree"} or not is_sha(entry["tree"]):
                raise ValueError("Unexpected retired skill record")
            seen, name = retired_skills, source.removeprefix(".agents/skills/")
        elif source.startswith("docs/"):
            if set(entry) != {"source_path", "blob"} or not is_sha(entry["blob"]):
                raise ValueError("Unexpected retired document record")
            seen, name = retired_documents, source
        else:
            raise ValueError("Unexpected retired path")
        if name in seen:
            raise ValueError("Duplicate retired record")
        seen.add(name)
    if retired_skills != RETIRED_SKILLS or retired_documents != RETIRED_DOCUMENTS:
        raise ValueError("Retired records differ from the retired set")
    if not record.get("migration_edits"):
        raise ValueError("Missing migration edits")
    originals = provenance["original_work"]
    if {item.get("path") for item in originals} != {"skills/" + name for name in CLASSIC_SKILLS}:
        raise ValueError("Unexpected original work records")
    for item in originals:
        if item.get("license") != "MIT" or "atrinik/agent-integrations" not in item.get("origin", ""):
            raise ValueError("Unexpected original work origin")
        observations = item.get("public_interface_observations", [])
        # The wrapper observation is historical; a Classic observation must follow it.
        if not observations or observations[-1].get("repository") != CLASSIC:
            raise ValueError("Current Classic interface observation missing")
        for observation in observations:
            if (observation.get("repository") not in {WRAPPER, CLASSIC}
                    or not is_sha(observation.get("revision")) or not observation.get("paths")):
                raise ValueError("Unexpected interface observation")
    if not provenance["local_changes"]:
        raise ValueError("Missing local changes")
    for change in provenance["local_changes"]:
        paths, removed = change.get("paths", []), set(change.get("removed_paths", []))
        if not paths or not str(change.get("summary", "")).strip():
            raise ValueError("Incomplete local change")
        if ("revision" in change) == ("plugin_version" in change):
            raise ValueError("Local change needs exactly one of revision or plugin_version")
        if "revision" in change and not is_sha(change["revision"]):
            raise ValueError("Local change revision must be a full commit ID")
        if "baseline" in change and not is_sha(change["baseline"]):
            raise ValueError("Local change baseline must be a full commit ID")
        for path in [*paths, *removed]:
            if not path.startswith(PLUGIN_PREFIX) or ".." in Path(path).parts:
                raise ValueError("Local change path outside the package")
        # Only the newest change describes the current tree; older ones are history.
        if change is provenance["local_changes"][-1]:
            for path in paths:
                if not (ROOT / path).is_file():
                    raise ValueError("Local change path missing from the package")
            for path in removed:
                if (ROOT / path).exists():
                    raise ValueError("Removed path still in the package")


def frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise ValueError(f"invalid frontmatter: {path}")
    values: dict[str, str] = {}
    for line in text.split("---\n", 2)[1].splitlines():
        key, separator, value = line.partition(":")
        if separator:
            values[key.strip()] = value.strip()
    return values


class PackageTests(unittest.TestCase):
    def test_marketplace_and_plugin_manifests_are_consistent(self) -> None:
        marketplace = json.loads(
            (ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8")
        )
        plugin = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
        codex = json.loads(
            (PLUGIN / ".codex-plugin/plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(marketplace["name"], "atrinik")
        self.assertEqual(len(marketplace["plugins"]), 1)
        entry = marketplace["plugins"][0]
        self.assertEqual(entry["name"], "atrinik-development")
        self.assertEqual(entry["source"], {
            "path": "./plugins/atrinik-development",
            "source": "local",
        })
        self.assertEqual(entry["policy"]["installation"], "AVAILABLE")
        self.assertEqual(plugin["name"], entry["name"])
        self.assertEqual(codex["name"], entry["name"])
        self.assertEqual(plugin["version"], codex["version"])
        self.assertEqual(codex["skills"], "./skills/")
        self.assertEqual(plugin["version"], "2.0.0")
        self.assertEqual(
            plugin["repository"],
            "https://github.com/atrinik/agent-integrations",
        )
        self.assertEqual(plugin["homepage"], plugin["repository"])
        self.assertEqual(
            plugin["extensions"]["com.openai"]["interface"]["websiteURL"],
            plugin["repository"],
        )
        self.assertEqual(plugin["license"], "MIT")

    def test_all_skills_have_complete_metadata(self) -> None:
        actual = {path.name for path in SKILLS.iterdir() if path.is_dir()}
        self.assertEqual(actual, EXPECTED_SKILLS)
        self.assertFalse(actual & RETIRED_SKILLS)
        for name in sorted(EXPECTED_SKILLS):
            skill = SKILLS / name
            with self.subTest(skill=name):
                metadata = frontmatter(skill / "SKILL.md")
                self.assertEqual(metadata["name"], name)
                self.assertTrue(metadata.get("description"))
                interface = (skill / "agents/openai.yaml").read_text(encoding="utf-8")
                self.assertIn("interface:", interface)
                policy = re.search(
                    r"(?m)^  allow_implicit_invocation: (true|false)$",
                    interface,
                )
                if name in CLASSIC_SKILLS:
                    self.assertIsNotNone(policy)
                    self.assertEqual(policy.group(1), "true")
                else:
                    self.assertIsNone(policy)

    def test_imported_skill_catalog_and_bodies_preserve_budgets(self) -> None:
        catalog = "".join(
            f"{name}\t{frontmatter(SKILLS / name / 'SKILL.md')['description']}\t"
            f".agents/skills/{name}/SKILL.md\n"
            for name in sorted(IMPORTED_SKILLS)
        )
        catalog_bytes = len(catalog.encode("utf-8"))
        skill_bytes = sum(
            len((SKILLS / name / "SKILL.md").read_bytes())
            for name in IMPORTED_SKILLS
        )
        self.assertLessEqual(
            catalog_bytes,
            MAX_IMPORTED_CATALOG_BYTES,
            f"imported skill catalog is {catalog_bytes} bytes",
        )
        self.assertLessEqual(
            skill_bytes,
            MAX_IMPORTED_SKILL_BYTES,
            f"imported SKILL.md bodies are {skill_bytes} bytes",
        )
        classic_bytes = sum(len((SKILLS / name / "SKILL.md").read_bytes()) for name in CLASSIC_SKILLS)
        self.assertLessEqual(classic_bytes, MAX_CLASSIC_SKILL_BYTES,
                             f"Classic SKILL.md bodies are {classic_bytes} bytes")

    def test_canonical_package_has_no_private_runtime_payload(self) -> None:
        self.assertFalse((PLUGIN / "server").exists())
        self.assertFalse((PLUGIN / "config").exists())
        self.assertFalse((PLUGIN / "bundle-manifest.json").exists())
        self.assertFalse((PLUGIN / "references").exists())
        self.assertEqual(
            {path.name for path in PLUGIN.iterdir()},
            {".codex-plugin", "LICENSE", "plugin.json", "provenance.json", "skills"},
        )

    def test_retired_wrapper_cli_is_not_taught(self) -> None:
        # Pinned links into the archived wrapper may stay as provenance, and guidance may
        # name the retired CLI to forbid it; invoking it may not.
        for path in sorted(PLUGIN.rglob("*")):
            if path.suffix not in {".md", ".yaml", ".json"} or path.name == "provenance.json":
                continue
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertNotRegex(text, r"\./atrinik [a-z]")
                self.assertNotIn("atrinik_workspace", text)
                self.assertNotIn("references/atrinik-workspace", text)
                for retired in RETIRED_SKILLS:
                    self.assertNotIn(retired, text)

    def test_installed_package_retains_license_and_provenance(self) -> None:
        notice = (PLUGIN / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", notice)
        self.assertIn("Copyright (c) 2026 Atrinik contributors", notice)
        provenance = json.loads((PLUGIN / "provenance.json").read_text(encoding="utf-8"))
        validate_provenance(provenance)

    def test_provenance_rejects_inconsistent_records(self) -> None:
        original = json.loads((PLUGIN / "provenance.json").read_text(encoding="utf-8"))

        def imported(p: dict) -> dict:
            return p["imports"][0]

        mutations = {
            "old schema": lambda p: p.update(schema_version=1),
            "extra section": lambda p: p.update(current_file_updates=[]),
            "self pin": lambda p: p["policy"].update(self_revision_pin="0" * 40),
            "wrong import repository": lambda p: imported(p).update(repository=CLASSIC),
            "wrong import revision": lambda p: imported(p).update(revision="0" * 40),
            "wrong license": lambda p: imported(p)["license"].update(spdx="GPL-2.0-or-later"),
            "wrong license blob": lambda p: imported(p)["license"].update(blob="0" * 40),
            "missing imported skill": lambda p: imported(p)["skills"].pop(),
            "duplicate imported skill": lambda p: imported(p)["skills"].append(
                copy.deepcopy(imported(p)["skills"][0])),
            "retired skill listed as shipped": lambda p: imported(p)["skills"].append({
                "source_path": ".agents/skills/atrinik-issue-delivery",
                "destination_path": PLUGIN_PREFIX + "skills/atrinik-issue-delivery",
                "tree": "0" * 40}),
            "short tree": lambda p: imported(p)["skills"][0].update(tree="6f430ce"),
            "outside destination": lambda p: imported(p)["skills"][0].update(destination_path="../foreign"),
            "missing retirement": lambda p: imported(p).pop("retired"),
            "missing retired skill": lambda p: imported(p)["retired"]["entries"].pop(0),
            "missing retired document": lambda p: imported(p)["retired"]["entries"].pop(),
            "duplicate retired entry": lambda p: imported(p)["retired"]["entries"].append(
                copy.deepcopy(imported(p)["retired"]["entries"][0])),
            "no local changes": lambda p: p.update(local_changes=[]),
            "current change names a missing path": lambda p: p["local_changes"][-1]["paths"].append(
                PLUGIN_PREFIX + "skills/missing/SKILL.md"),
            "current change removed a shipped path": lambda p: p["local_changes"][-1]["removed_paths"].append(
                PLUGIN_PREFIX + "skills/classic-runtime/SKILL.md"),
            "unknown retired path": lambda p: imported(p)["retired"]["entries"].append(
                {"source_path": "tools/foreign.py", "blob": "0" * 40}),
            "missing migration edits": lambda p: imported(p).update(migration_edits=[]),
            "missing original work": lambda p: p["original_work"].pop(),
            "foreign observation": lambda p: p["original_work"][0]["public_interface_observations"][0].update(
                repository="https://example.com/foreign.git"),
            "no Classic observation after the wrapper": lambda p: p["original_work"][0][
                "public_interface_observations"].__delitem__(slice(2, None)),
            "short local revision": lambda p: p["local_changes"][0].update(revision="f723d04"),
            "local change outside package": lambda p: p["local_changes"][0].update(paths=["../foreign.md"]),
            "local change without summary": lambda p: p["local_changes"][0].update(summary=" "),
            "local change with both identities": lambda p: p["local_changes"][0].update(plugin_version="2.0.0"),
        }
        for name, mutate in mutations.items():
            with self.subTest(case=name):
                candidate = copy.deepcopy(original)
                mutate(candidate)
                with self.assertRaises(ValueError):
                    validate_provenance(candidate)

    def test_local_links_resolve_within_package(self) -> None:
        paths = sorted(PLUGIN.rglob("*.md"))
        for path in paths:
            for raw_target in LINK.findall(path.read_text(encoding="utf-8")):
                target = raw_target.split("#", 1)[0]
                if not target or "://" in target:
                    continue
                with self.subTest(path=path.relative_to(ROOT), target=raw_target):
                    resolved = (path.parent / target).resolve()
                    self.assertTrue(resolved.is_relative_to(PLUGIN.resolve()))
                    self.assertTrue(resolved.is_file())

    def test_transfer_manifest_covers_each_migrated_source_test(self) -> None:
        transfer = json.loads(
            (ROOT / "tests/transfer_manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(transfer["source"]["revision"], IMPORT_REVISION)
        names = [item["source_test"] for item in transfer["transfers"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 20)
        provider_tests = {
            match.group(1)
            for path in (ROOT / "tests").glob("test_*.py")
            for match in re.finditer(
                r"(?m)^    def (test_[a-z0-9_]+)\(",
                path.read_text(encoding="utf-8"),
            )
        }
        for item in transfer["transfers"]:
            with self.subTest(source_test=item["source_test"]):
                if item["kind"] == "retired":
                    self.assertIsNone(item["provider_test"])
                    self.assertTrue(item.get("reason", "").strip())
                else:
                    self.assertIn(item["provider_test"], provider_tests)


if __name__ == "__main__":
    unittest.main()
