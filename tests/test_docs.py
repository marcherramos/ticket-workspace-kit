"""Keep the documentation honest about the tests and the example."""
from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTING_DOC = ROOT / "docs" / "testing.md"


def suite_test_names() -> set[str]:
    names: set[str] = set()

    def walk(suite):
        for item in suite:
            if isinstance(item, unittest.TestSuite):
                walk(item)
            else:
                names.add(item.id().split(".")[-1])

    walk(unittest.defaultTestLoader.discover(str(ROOT / "tests")))
    return names


class DocumentationTests(unittest.TestCase):
    def test_every_test_is_documented_here(self):
        documented = set(re.findall(r"`(test_\w+)`", TESTING_DOC.read_text(encoding="utf-8")))
        actual = suite_test_names()
        self.assertEqual(actual - documented, set(), "tests missing from docs/testing.md")
        self.assertEqual(documented - actual, set(), "docs/testing.md names tests that do not exist")

    def test_the_documented_test_count_is_current(self):
        match = re.search(r"\| Tests \| \*\*(\d+)\*\*", TESTING_DOC.read_text(encoding="utf-8"))
        self.assertIsNotNone(match, "docs/testing.md must state the number of tests")
        self.assertEqual(int(match.group(1)), len(suite_test_names()))

    def test_the_committed_example_matches_the_installer(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "build-example.py"), "--check"],
                                capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
