from __future__ import annotations

import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class BookBuildTests(unittest.TestCase):
    def run_check(self, check: str) -> None:
        result = subprocess.run(
            ["node", str(ROOT / "scripts" / "test-book-build.mjs"), check],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=120,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_scoped_links_outline_diagrams_and_appendices(self) -> None:
        self.run_check("renderer")

    def test_mobile_dialog_keyboard_and_print_behavior(self) -> None:
        self.run_check("browser")


if __name__ == "__main__":
    unittest.main()
