"""poneglyph lint --discovery: example-task retrieval against the find ranker."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import cli, lint  # noqa: E402

PASSWORD_QUERY = "Hash a user password with bcrypt and verify a login attempt."
GOOD_DESCRIPTION = "Use when a task needs the example procedure, with the decision rules and the checks."


def skill_text(name: str, description: str, example: str | None, body: str, tags: str = "") -> str:
    meta = ""
    if tags:
        meta += f'  tags: "{tags}"\n'
    if example is not None:
        meta += f'  example-task: "{example}"\n'
    metadata = f"metadata:\n{meta}" if meta else ""
    return (
        f"---\nname: {name}\ndescription: {description}\n{metadata}---\n\n"
        f"# {name.replace('-', ' ')}\n\n{body}\n"
    )


class DiscoveryLintTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self._write_corpus()

    def write(self, name: str, description: str, example: str | None, body: str, tags: str = "") -> Path:
        folder = self.root / name
        folder.mkdir()
        (folder / "SKILL.md").write_text(skill_text(name, description, example, body, tags), encoding="utf-8")
        return folder

    def _write_corpus(self) -> None:
        self.write(
            "store-and-verify-passwords",
            "Use when storing or verifying user passwords with a slow hash such as bcrypt.",
            PASSWORD_QUERY,
            "Use bcrypt or argon2. Never store plaintext passwords.",
            "passwords, bcrypt, hashing",
        )
        self.write(
            "hash-passwords",
            "Use when hashing passwords for storage and checking a login password with bcrypt.",
            "Store a login password as a bcrypt hash and verify it.",
            "Hash passwords with bcrypt. Verify the login password against the stored hash.",
            "passwords, bcrypt",
        )
        self.write(
            "verify-login-passwords",
            "Use when verifying a login password against a stored bcrypt hash.",
            "Verify a login password against the stored hash.",
            "Compare the login password with the stored bcrypt hash.",
            "passwords, login",
        )
        self.write(
            "reset-user-passwords",
            "Use when resetting a user password after hashing the replacement with bcrypt.",
            "Reset a user password and store the new bcrypt hash.",
            "Issue a reset, hash the new password, store it.",
            "passwords, reset",
        )
        self.write(
            "office-plant-watering",
            "Use when watering office plants on a weekly schedule.",
            "Please hash the password.",
            "Water office plants once a week.",
            "plants, watering",
        )
        self.write(
            "weekly-meal-plan",
            "Use when organizing a weekly meal plan for a household.",
            None,
            "Plan meals for the week.",
        )
        self.write(
            "unmatched-token-skill",
            GOOD_DESCRIPTION,
            "???",
            "This skill has an example-task that the ranker cannot match.",
        )

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["lint", *argv])
        return code, out.getvalue(), err.getvalue()

    def discovery_findings(self, results):
        found = {}
        for result in results:
            hits = [f for f in result["findings"] if f["rule"] == "discovery-top3"]
            if hits:
                found[result["name"]] = hits
        return found

    def test_rank_one_skill_has_no_discovery_finding(self):
        results = lint.lint_paths([self.root], discovery=True)
        found = self.discovery_findings(results)
        self.assertNotIn("store-and-verify-passwords", found)

    def test_shadowed_skill_reports_rank_and_keys_above(self):
        results = lint.lint_paths([self.root], discovery=True)
        found = self.discovery_findings(results)
        self.assertIn("office-plant-watering", found)
        finding = found["office-plant-watering"][0]
        self.assertEqual(finding["severity"], "warning")
        self.assertEqual(finding["file"], "SKILL.md")
        self.assertRegex(finding["message"], r"^rank [4-9]\d*; ranked above: ")
        self.assertIn("lint0/store-and-verify-passwords", finding["message"])
        above = finding["message"].split("ranked above: ", 1)[1].split(", ")
        self.assertGreaterEqual(len(above), 3)
        self.assertNotIn("lint0/office-plant-watering", above)

    def test_skill_without_example_task_is_skipped(self):
        results = lint.lint_paths([self.root], discovery=True)
        names = {result["name"]: result for result in results}
        self.assertEqual(
            [f for f in names["weekly-meal-plan"]["findings"] if f["rule"] == "discovery-top3"],
            [],
        )

    def test_unmatched_query_reports_no_match(self):
        results = lint.lint_paths([self.root], discovery=True)
        found = self.discovery_findings(results)
        self.assertIn("unmatched-token-skill", found)
        self.assertTrue(found["unmatched-token-skill"][0]["message"].startswith("no match"))

    def test_flag_absent_leaves_output_unchanged(self):
        code_plain, out_plain, err_plain = self.run_cli("--json", str(self.root))
        code_again, out_again, err_again = self.run_cli("--json", str(self.root))
        self.assertEqual((code_plain, err_plain, out_plain), (code_again, err_again, out_again))
        payload = json.loads(out_plain)
        rules = {f["rule"] for skill in payload["skills"] for f in skill["findings"]}
        self.assertNotIn("discovery-top3", rules)
        results = lint.lint_paths([self.root])
        self.assertEqual(self.discovery_findings(results), {})
        code_text, out_text, _ = self.run_cli(str(self.root))
        self.assertEqual(code_text, 0)
        self.assertNotIn("discovery-top3", out_text)
        code_strict, _, _ = self.run_cli("--strict", str(self.root))
        self.assertEqual(code_strict, 0)

    def test_discovery_flag_emits_findings_and_strict_fails(self):
        code, out, err = self.run_cli("--discovery", "--json", str(self.root))
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        found = self.discovery_findings(payload["skills"])
        self.assertIn("office-plant-watering", found)
        self.assertIn("unmatched-token-skill", found)
        self.assertNotIn("store-and-verify-passwords", found)
        self.assertNotIn("weekly-meal-plan", found)
        code_strict, _, _ = self.run_cli("--discovery", "--strict", str(self.root))
        self.assertEqual(code_strict, 1)

    def test_rule_filters_and_rule_alone_enables_the_check(self):
        code, out, err = self.run_cli("--discovery", "--rule", "discovery-top3", "--json", str(self.root))
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        rules = {f["rule"] for skill in payload["skills"] for f in skill["findings"]}
        self.assertEqual(rules, {"discovery-top3"})

        code, out, err = self.run_cli("--discovery", "--ignore-rule", "discovery-top3", "--json", str(self.root))
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        rules = {f["rule"] for skill in payload["skills"] for f in skill["findings"]}
        self.assertNotIn("discovery-top3", rules)

        code, out, err = self.run_cli("--discovery", "--category", "discovery", "--json", str(self.root))
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        rules = {f["rule"] for skill in payload["skills"] for f in skill["findings"]}
        self.assertEqual(rules, {"discovery-top3"})

        code, out, err = self.run_cli("--discovery", "--category", "security", "--json", str(self.root))
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        rules = {f["rule"] for skill in payload["skills"] for f in skill["findings"]}
        self.assertNotIn("discovery-top3", rules)

        # --rule discovery-top3 alone enables the opt-in check.
        code, out, err = self.run_cli("--rule", "discovery-top3", "--json", str(self.root))
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        found = self.discovery_findings(payload["skills"])
        self.assertIn("office-plant-watering", found)

        code, out, err = self.run_cli("--category", "discovery", "--json", str(self.root))
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        found = self.discovery_findings(payload["skills"])
        self.assertIn("office-plant-watering", found)

    def test_list_rules_includes_discovery_top3(self):
        self.assertEqual(lint.RULE_CATEGORIES["discovery-top3"], "discovery")
        codes = [rule["code"] for rule in lint.list_rules()]
        self.assertIn("discovery-top3", codes)
        listed = lint.list_rules(categories=["discovery"])
        self.assertEqual([rule["code"] for rule in listed], ["discovery-top3"])
        code, out, err = self.run_cli("--list-rules")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("discovery-top3", out)
        help_text = " ".join(cli._build_parser()._subparsers._group_actions[0].choices["lint"].format_help().split())
        self.assertIn("--discovery", help_text)
        self.assertIn("run each skill's example-task as a search and warn when the skill is not in the top 3", help_text)

    def test_output_is_deterministic(self):
        first = lint.lint_paths([self.root], discovery=True)
        second = lint.lint_paths([self.root], discovery=True)
        self.assertEqual(
            [(r["name"], r["findings"]) for r in first],
            [(r["name"], r["findings"]) for r in second],
        )


if __name__ == "__main__":
    unittest.main()
