from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from release_audit import audit  # noqa: E402


class ReleaseAuditTests(unittest.TestCase):
    def test_clean_tree_passes(self) -> None:
        with tempfile.TemporaryDirectory() as raw_dir:
            root = Path(raw_dir)
            (root / "README.md").write_text("# clean\n", encoding="utf-8")
            self.assertEqual([], audit(root))

    def test_unexpected_directory_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw_dir:
            root = Path(raw_dir)
            (root / "private-assets").mkdir()
            (root / "private-assets" / "draft.md").write_text(
                "draft\n", encoding="utf-8"
            )
            issues = audit(root)
            self.assertTrue(
                any("unexpected top-level" in issue for issue in issues)
            )

    def test_secret_pattern_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw_dir:
            root = Path(raw_dir)
            (root / "docs").mkdir()
            (root / "docs" / "config.txt").write_text(
                "-----BEGIN " + "PRIVATE KEY-----\n", encoding="utf-8"
            )
            issues = audit(root)
            self.assertTrue(any("private key" in issue for issue in issues))


if __name__ == "__main__":
    unittest.main()
