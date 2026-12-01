"""The scorecard must be able to fail.

Each test copies the kit, seeds one defect and checks that the matching check
reports it. A scorecard that passes whatever you do to the kit measures
nothing.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


class ScorecardCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="twk-score-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.kit = self.tmp / "kit"
        shutil.copytree(ROOT, self.kit, ignore=shutil.ignore_patterns(".git", "__pycache__"))

    def score(self):
        out = subprocess.run([PY, str(self.kit / "scripts" / "scorecard.py"), "--json"],
                             capture_output=True, text=True, encoding="utf-8", timeout=300)
        report = json.loads(out.stdout)
        return {c["id"]: c for c in report["checks"]}, report["score"], out.returncode

    def test_the_untouched_kit_passes_every_check(self):
        checks, score, code = self.score()
        failed = {cid: c["problems"] for cid, c in checks.items() if not c["passed"]}
        self.assertEqual(failed, {})
        self.assertEqual((score, code), (100.0, 0))

    def test_a_skill_named_but_not_installed_fails_a3(self):
        skills = self.kit / "template" / ".claude" / "skills"
        (skills / "task").rename(skills / "todo")
        checks, score, code = self.score()
        self.assertFalse(checks["A3"]["passed"])
        self.assertIn("/task", " ".join(checks["A3"]["problems"]))
        self.assertEqual(code, 1)  # critical
        self.assertLess(score, 100.0)

    def test_a_token_in_the_repository_fails_a12(self):
        fake = "ghp_" + "a1B2" * 9  # built at runtime so this file stays clean
        (self.kit / "docs" / "leak.md").write_text(f"token: {fake}\n", encoding="utf-8")
        checks, _, code = self.score()
        self.assertFalse(checks["A12"]["passed"])
        self.assertEqual(code, 1)

    def test_a_guard_that_no_longer_asks_fails_a7(self):
        guard = self.kit / "template" / ".claude" / "hooks" / "guard.py"
        guard.write_text(guard.read_text(encoding="utf-8").replace('"permissionDecision": "ask"',
                                                                    '"permissionDecision": "allow"'), encoding="utf-8")
        checks, _, _ = self.score()
        self.assertFalse(checks["A7"]["passed"])

    def test_a_verifier_that_can_edit_fails_a6(self):
        agent = self.kit / "template" / ".claude" / "agents" / "verifier.md"
        agent.write_text(agent.read_text(encoding="utf-8").replace("tools: Read, Grep, Glob, Bash",
                                                                    "tools: Read, Grep, Glob, Bash, Edit"),
                         encoding="utf-8")
        checks, _, _ = self.score()
        self.assertFalse(checks["A6"]["passed"])

    def test_bloated_instructions_fail_a4(self):
        claude = self.kit / "template" / "CLAUDE.md"
        claude.write_text(claude.read_text(encoding="utf-8") + "\n- another rule" * 60, encoding="utf-8")
        checks, _, _ = self.score()
        self.assertFalse(checks["A4"]["passed"])

    def test_a_credential_in_the_mcp_config_fails_a8(self):
        installer = self.kit / "bin" / "new-workspace.py"
        installer.write_text(installer.read_text(encoding="utf-8").replace(
            '{"type": "http", "url": ATLASSIAN_MCP_URL}',
            '{"type": "http", "url": ATLASSIAN_MCP_URL, "headers": {"Authorization": "x"}}'), encoding="utf-8")
        checks, _, code = self.score()
        self.assertFalse(checks["A8"]["passed"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
