"""Local config backups with real keys must not be committable."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SecretHygieneTests(unittest.TestCase):
    def test_conf_backup_is_ignored_and_absent(self):
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("conf.yaml.bak", gitignore)
        self.assertFalse((ROOT / "conf.yaml.bak").exists())


if __name__ == "__main__":
    unittest.main()
