from __future__ import annotations

from pathlib import Path
import re
import unittest

from tests.test_imported_skill_contracts import (
    LINK,
    read_guidance_contract,
    skill_frontmatter,
)


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/atrinik-development"
SKILLS = PLUGIN / "skills"


class MigratedMixedContractTests(unittest.TestCase):
    def test_container_launch_recipes_are_build_or_runtime_scoped(self) -> None:
            paths = []
            paths.extend(sorted((SKILLS / "").glob("*/SKILL.md")))
            paths.extend(sorted((SKILLS / "").glob("*/references/*.md")))
            allowed_configs = (
                ".devcontainer/server-runtime.json",
                ".devcontainer/windows-cross/devcontainer.json",
            )
            for path in paths:
                # Qualification is immutable historical evidence, not a current recipe.
                if path.name == "NATIVE_LINUX_QUALIFICATION.md":
                    continue
                text = path.read_text(encoding="utf-8")
                blocks = re.findall(r"(?:```|~~~)[^\n]*\n(.*?)(?:```|~~~)", text, re.DOTALL)
                for block in blocks:
                    commands = block.replace("\\\n", " ")
                    for line in commands.splitlines():
                        if re.match(r"\s*devcontainer\s+(?:up|exec)\b", line):
                            with self.subTest(path=path.relative_to(ROOT), command=line):
                                self.assertTrue(any(config in line for config in allowed_configs))
                        with self.subTest(path=path.relative_to(ROOT), command=line):
                            self.assertNotRegex(line, r"^\s*(?:code(?:\.cmd)?\b|vscode://|(?:xdotool|ydotool|osascript|wmctrl)\b)")
                with self.subTest(path=path.relative_to(ROOT)):
                    self.assertNotIn("Dev Containers: Reopen in Container", text)
                    self.assertNotIn("Dev Containers: Rebuild Container", text)

    def test_removed_stale_routes_do_not_return(self) -> None:
            paths = sorted((SKILLS / "").glob("*/SKILL.md"))
            corpus = "\n".join(path.read_text(encoding="utf-8") for path in paths)
            for stale in {
                "mixed-component profile",
                "more than one standalone repository",
                "Today this seed repository",
                "scenario create NAME --state",
            }:
                with self.subTest(stale=stale):
                    self.assertNotIn(stale, corpus)

    def test_ssh_signing_guidance_is_optional_and_secret_safe(self) -> None:
            skill = (
                SKILLS / "atrinik-github-governance/SKILL.md"
            ).read_text(encoding="utf-8")
            reference = (
                SKILLS
                / "atrinik-github-governance/references/ssh-signing.md"
            ).read_text(encoding="utf-8")
            corpus = "\n".join((skill, reference))
            normalized = " ".join(corpus.split())
    
            for marker in {
                "SSH signing is optional",
                "Git 2.34",
                "Ed25519",
                "ssh-agent",
                "gpg.format ssh",
                "user.signingkey",
                "commit.gpgsign true",
                "gpgsig",
                "**Verified**",
                "Signed-off-by",
                "build workers receive no signing agent or credentials",
                "public key",
                "private signing key",
                "verified author email",
                "references/ssh-signing.md",
            }:
                with self.subTest(marker=marker):
                    self.assertIn(marker, normalized)
    
            self.assertNotRegex(
                corpus, r"-----BEGIN [^-]*PRIVATE KEY-----"
            )
            self.assertNotRegex(
                corpus,
                r"(?im)^\s*(?:all|every|each)\s+commits?\s+must\s+be\s+signed\b",
            )
            self.assertNotRegex(
                corpus,
                r"(?i)\b(?:signed commits|commit signing|commit signatures)\s+"
                r"(?:is|are)\s+(?:required|mandatory)\b",
            )
            self.assertNotRegex(
                corpus,
                r"(?i)\b(?:repository|project|organization)\s+"
                r"(?:requires|enforces|mandates)\s+"
                r"(?:signed commits|commit signing)\b",
            )

    def test_pull_request_publication_contract_is_synchronized(self) -> None:
            governance_skill = (
                SKILLS / "atrinik-github-governance/SKILL.md"
            )
            # The PR-body grammar is owned by CONTRIBUTING and GitHub governance.
            # Entry guides route to that authority instead of copying it.
            governed = [governance_skill]
            markers = {
                "type(optional-scope): concise description",
                "reviewer explicitly requests a breaking change",
                "GitHub-Flavored Markdown",
                "actual line breaks",
                "literal `\\n` separators",
                "multi-section",
            }
            substantive_markers = {
                "PR bodies must be substantive",
                "`Summary`",
                "`Implementation / behavior`",
                "`Validation`",
                "`Limitations / follow-up`",
                "issue-closing line alone is insufficient",
                "preserve contributor-authored text",
                "byte-for-byte",
                "delivery-owned section",
            }
            for path in governed:
                guidance = " ".join(path.read_text(encoding="utf-8").split())
                for marker in markers:
                    with self.subTest(path=path.relative_to(ROOT), marker=marker):
                        self.assertIn(marker, guidance)
                for marker in substantive_markers:
                    with self.subTest(
                        path=path.relative_to(ROOT), marker=marker
                    ):
                        self.assertIn(marker, guidance)
                with self.subTest(path=path.relative_to(ROOT), marker="no automatic !"):
                    self.assertNotIn(
                        "type(optional-scope)!: concise description", guidance
                    )
                with self.subTest(path=path.relative_to(ROOT), marker="body input"):
                    self.assertRegex(
                        guidance,
                        r"multi-section bod(?:y|ies)[^.]{0,200}file"
                        r"[^.]{0,200}(?:standard input|stdin)",
                    )
                with self.subTest(path=path.relative_to(ROOT), marker="remote render"):
                    self.assertRegex(
                        guidance,
                        r"[Aa]fter (?:create/edit|creating or editing a pull request)"
                        r"[^.]{0,160}(?:inspect|verify)[^.]{0,80}(?:remote|GitHub)",
                    )
    
            for path in [governance_skill]:
                guidance = " ".join(path.read_text(encoding="utf-8").split())
                for marker in {
                    "headings",
                    "lists",
                    "inline code",
                    "issue-closing references",
                    "validation sections",
                    "bodyHTML",
                    "raw body",
                }:
                    with self.subTest(path=path.relative_to(ROOT), marker=marker):
                        self.assertIn(marker, guidance)
    
            _, governance_description = skill_frontmatter(governance_skill)
            self.assertIn("Publish Atrinik PRs", governance_description)
            governance_interface = (
                governance_skill.parent / "agents/openai.yaml"
            ).read_text(encoding="utf-8")
            self.assertIn("Publish PRs", governance_interface)
            self.assertIn("$atrinik-github-governance", governance_interface)
    
            unrelated = [
                path
                for path in (SKILLS / "").glob("*/SKILL.md")
                if path not in governed
            ]
            for path in unrelated:
                with self.subTest(path=path.relative_to(ROOT)):
                    guidance = " ".join(path.read_text(encoding="utf-8").split())
                    self.assertFalse(
                        all(marker in guidance for marker in markers),
                        "unrelated skill duplicates the complete PR publication contract",
                    )


if __name__ == "__main__":
    unittest.main()
