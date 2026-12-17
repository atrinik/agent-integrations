from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/atrinik-development"
SKILLS = PLUGIN / "skills"
LINK = re.compile(r"\[[^]]+\]\(([^)]+)\)")


def read_guidance_contract(path: Path) -> str:
    visited: set[Path] = set()

    def expand(current: Path) -> str:
        current = current.resolve()
        if current in visited:
            return ""
        visited.add(current)
        text = current.read_text(encoding="utf-8")
        references = []
        for target in LINK.findall(text):
            if "://" in target or target.startswith("#"):
                continue
            candidate = (current.parent / target.split("#", 1)[0]).resolve()
            if candidate.is_file() and candidate.is_relative_to(ROOT):
                references.append(expand(candidate))
        return "\n".join((text, *references))

    return expand(path)


def skill_frontmatter(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise ValueError(f"invalid frontmatter: {path}")
    block = text.split("---\n", 2)[1]
    values = {}
    for line in block.splitlines():
        key, separator, value = line.partition(":")
        if separator:
            values[key.strip()] = value.strip()
    name = values.get("name", "")
    description = values.get("description", "")
    if name != path.parent.name or not description:
        raise ValueError(f"invalid frontmatter: {path}")
    return name, description


class ImportedSkillContractTests(unittest.TestCase):
    def test_content_change_uses_main_as_sole_authored_source(self) -> None:
            content = " ".join(
                (
                    SKILLS / "atrinik-content-change/SKILL.md"
                ).read_text(encoding="utf-8").split()
            )
            for marker in {
                "`content@main` is the sole authored source",
                "select the target-specific publisher",
                "never edit, recreate, or create a PR against the former `1.x` line",
                "Classic-target artifact generated from it",
                "python3 tools/validate.py",
                "live Classic checks of an unreleased content change are not supported",
                "verify live behavior with `classic-runtime`",
            }:
                with self.subTest(marker=marker):
                    self.assertIn(marker, content)

    def test_native_pr_stack_governance_is_guarded_and_complete(self) -> None:
            skill = SKILLS / "atrinik-github-governance"
            package = {
                path.relative_to(skill).as_posix()
                for path in skill.rglob("*")
                if path.is_file()
            }
            self.assertEqual(
                package,
                {
                    "SKILL.md",
                    "agents/openai.yaml",
                    "references/pr-stack-review-and-merge.md",
                    "references/ssh-signing.md",
                },
            )
    
            body = read_guidance_contract(skill / "SKILL.md")
            interface = (skill / "agents/openai.yaml").read_text(encoding="utf-8")
            reference = (
                skill / "references/pr-stack-review-and-merge.md"
            ).read_text(encoding="utf-8")
            normalized = " ".join(reference.split())
    
            _, description = skill_frontmatter(skill / "SKILL.md")
            self.assertIn("review and explicitly merge native PR stacks", description)
            self.assertIn("references/pr-stack-review-and-merge.md", body)
            self.assertIn("Review-only work is read-only", body)
            self.assertIn("skip steps 3–5", body)
            self.assertNotIn("skip steps 3–6", body)
            self.assertNotIn("skip steps 2–5", body)
            # The github-settings publisher, audit and Project sync are retired.
            normalized_body = " ".join(body.split())
            for marker in {
                "publisher, audit and Project sync are retired",
                "Never run its `bin/` scripts",
                "from its current tree, an old checkout or a release",
                "make it only if the task asks for it (step 4)",
                "organization rulesets aimed at all repositories",
                "only when the current task asks for that change",
                "record the change in the same task",
                # The read-only settings check replaces ad hoc live comparison.
                "run the read-only settings check from a checkout of `atrinik/github-settings`",
                "`python3 check_settings.py baselines/atrinik.json`",
                "Before and after any settings change",
                "Report any difference the task did not cause",
                "only when the task authorizes that exact change",
                "update `baselines/atrinik.json` for it and open a pull request in `atrinik/github-settings`",
                "quotes the check output and explains each remaining line",
                "rerun the check after the change and after the baseline update",
            }:
                with self.subTest(marker=marker):
                    self.assertIn(marker, normalized_body)
            for stale in {"publisher plan", "github-settings/AGENTS.md", "before `--apply`",
                          "tools its current `README.md` documents",
                          "update the Actions allowlist", "compare them with the live GitHub API",
                          "against a fresh live read"}:
                with self.subTest(stale=stale):
                    self.assertNotIn(stale, normalized_body)
            self.assertIn("review a native PR stack", interface)
            self.assertIn("explicit user authority", interface)
    
            for marker in {
                "X-GitHub-Api-Version: 2026-03-10",
                "GET /repos/{owner}/{repo}/stacks?pull_request={number}",
                "GET /repos/{owner}/{repo}/stacks/{stack_number}",
                "Never infer membership from branch names",
                "same-repository linear dependency chains",
                "keep independent pull requests independent",
                "[Establish the exact native PR stack](#establish-the-exact-native-pr-stack)",
                "[Freeze and review both views](#freeze-and-review-both-views)",
                "[Require exact merge authority and current preflight](#require-exact-merge-authority-and-current-preflight)",
                "[Execute the guarded native atomic operation](#execute-the-guarded-native-atomic-operation)",
                "[Verify the result and preserve remaining work](#verify-the-result-and-preserve-remaining-work)",
                "[Read-only forward fixture](#read-only-forward-fixture)",
                "Define the selected portion as every position through the named top PR",
                "contiguous already-merged lower prefix",
                "every later selected layer must be open",
                "Reverify each prefix member's `merged_at`",
                "closed, reordered, missing, or inconsistent prefix",
                "The active suffix is the mutation scope",
                "With no merged prefix",
                "position 1 must target the frozen current trunk branch/SHA",
                "With a merged prefix, verify it from merge-result ancestry",
                "first active-suffix PR to target the frozen current trunk branch/SHA",
                "only each later active PR to base on the preceding active head",
                "cannot list unknown requests",
                "parent-to-head incremental diff",
                "trunk-to-selected-top cumulative diff",
                "Any push, rebase, retarget, membership change, lower-layer merge",
                "every required and applicable check exists and passes",
                "no self-approval is used",
                "actionable review conversation is resolved",
                "skipped-but-required",
                "GitHub CLI 2.97.0",
                "`github/gh-stack` v0.1.0",
                "does not send the asynchronous API's `sha` field",
                "repos/OWNER/REPOSITORY/pulls/TOP_PR/merge-async",
                "gh api --include --method PUT",
                "-f sha=REVIEWED_TOP_HEAD_SHA",
                "-f merge_method=squash",
                "-f merge_action=direct_merge",
                "`202 pending`",
                "`409` existing request",
                "Immediate `200 merged` or `200 enqueued`, or `400 failed`",
                "requested method/action/head",
                "Explicitly record a UUID as unavailable",
                "never invent absent response fields",
                "`403`, `404`, or `422`",
                "Do not resubmit without renewed authority, review, and preflight",
                "fixed upper bound",
                "gh api --include",
                "repos/OWNER/REPOSITORY/pulls/TOP_PR/merge-async/UUID",
                "separate the HTTP status from the body status",
                "For every poll, likewise separate and retain the included HTTP status",
                "body-level `pending` returned under polling HTTP `200`",
                "A timeout, transport loss, malformed response",
                "polling `403`, `404`, an expired result",
                "any unexpected non-`200` polling response",
                "whatever stack, selected and remaining PR, target ref/history",
                "stop with the UUID and exact response in a recovery handoff",
                "any later mutation requires refreshed authority, review, and preflight",
                "full authority, review, and preflight contract is refreshed",
                "Never emulate atomic merge with sequential `gh pr merge`",
                "For a partial-stack merge",
                "the previously merged prefix remains unchanged",
                "exactly the active suffix merged",
                "no unselected upper layer merged",
                "For every attempted operation, record in the handoff its HTTP status",
                "returned UUID or option fields only when supplied",
                "explicitly mark absent server fields unavailable",
                "For every terminal operation also record stack number and trunk",
                "stack number and trunk",
                "every selected PR's reviewed base/head and resulting squash SHA",
                "final target branch and tip",
                "Never call a merge endpoint in a forward test",
            }:
                with self.subTest(marker=marker):
                    self.assertIn(marker, normalized)
    
            self.assertEqual(reference.count("gh api --include"), 2)
    
            for prohibited in {
                "Never force-push",
                "bypass or relax rules",
                "enable auto-merge",
                "close issues manually",
                "apply cleanup",
                "blindly resubmit",
            }:
                with self.subTest(prohibited=prohibited):
                    self.assertIn(prohibited, normalized)
    
            self.assertIn(
                "Merge-ready handoffs from earlier delivery work are inputs",
                normalized,
            )
            self.assertNotIn("stacked pull request", reference.lower())
            terminology = "\n".join(
                path.read_text(encoding="utf-8")
                for path in {
                    skill / "SKILL.md",
                    skill / "agents/openai.yaml",
                    skill / "references/pr-stack-review-and-merge.md",
                }
            )
            self.assertNotIn("PR-stack", terminology)
            self.assertIn(
                "During every standalone PR stack review phase",
                normalized,
            )
            self.assertIn("including review under an explicit merge request", normalized)
            self.assertIn("do not create or update any report or other file", normalized)
            self.assertIn("Only a separately write-authorized delivery", normalized)
            for marker in {
                "For each implementation layer, check acceptance behavior",
                "cross-layer interactions that no single layer diff can prove",
                "A blocker needs a concrete failure, unmet acceptance criterion, or violated contract",
                "Keep that evidence in memory and the response",
            }:
                with self.subTest(review_marker=marker):
                    self.assertIn(marker, normalized)
            self.assertNotIn("deep-review checklist", normalized)
            self.assertNotIn("program-delivery", normalized)

    def test_project_delivery_uses_plain_worktrees_without_helper_state(self) -> None:
            skill = SKILLS / "atrinik-project-delivery"
            self.assertEqual(
                {path.relative_to(skill).as_posix() for path in skill.rglob("*") if path.is_file()},
                {"SKILL.md", "agents/openai.yaml"},
            )
            text = " ".join((skill / "SKILL.md").read_text(encoding="utf-8").split())
            for marker in {
                "an owned Git worktree in the owning repository (`git worktree add`)",
                "its own build directory",
                "never copy their patches into a new leaf",
                "The plan grants no Git worktree reuse or external authority",
                "Each writing worker owns one repository worktree and a disjoint path or branch",
                "independent final review",
                "Readiness is not merge or deployment authority",
                "Close the parent only with explicit closure authority",
            }:
                with self.subTest(marker=marker):
                    self.assertIn(marker, text)
            for stale in {"project_delivery", "ledger", "revalidate-current-targets-cas",
                          "SOURCE_DELIVERY", "coordinator probe"}:
                with self.subTest(stale=stale):
                    self.assertNotIn(stale, text)


if __name__ == "__main__":
    unittest.main()
