"""Exercise installation, migration and the two layouts already used by projects."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "project-governance"
NAMES = ("PROJECT", "REQUIREMENTS", "DECISIONS", "STATUS", "WORKLOG", "TASKBOARD")


class Portability(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="project-constitution-")
        self.root = Path(self.temp.name) / "home with spaces"
        self.root.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def install(self, *args):
        env = {**os.environ, "CODEX_HOME": str(self.root / "forbidden-real-home"), "DSH_HOME": str(self.root / "forbidden-dsh")}
        return subprocess.run([sys.executable, str(REPO / "scripts/install.py"), "--home", str(self.root), *args], text=True, capture_output=True, env=env)

    def check(self):
        return subprocess.run([sys.executable, str(SKILL / "scripts/check_governance.py"), str(self.root)], text=True, capture_output=True)

    def layout(self, nested=True):
        base = self.root / "00-项目治理" if nested else self.root
        base.mkdir(exist_ok=True)
        templates = SKILL / "assets/templates"
        shutil.copyfile(templates / "AGENTS.md", self.root / "AGENTS.md")
        # The fixture tests structural recovery, not business confirmation.
        if not nested:
            (self.root / "00-项目治理").mkdir()
        shutil.copyfile(templates / "governance-README.md", self.root / "00-项目治理/README.md")
        for name in NAMES:
            shutil.copyfile(templates / f"{name}.md", base / f"{name}.md")
        return base

    def test_all_four_entrypoints_and_idempotence(self):
        result = self.install("--tools", "codex", "claude", "zcode", "dsh")
        self.assertEqual(result.returncode, 0, result.stderr)
        for tool in ("codex", "claude", "zcode", "dsh"):
            self.assertEqual((self.root / f".{tool}/skills/project-governance").resolve(), SKILL)
        self.assertFalse((self.root / "forbidden-real-home").exists())
        self.assertFalse((self.root / "forbidden-dsh").exists())
        again = self.install("--tools", "codex", "claude", "zcode", "dsh")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(again.stdout.count("current-link"), 4)

    def test_dry_run_does_not_write(self):
        result = self.install("--tools", "codex", "dsh", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_conflict_preserves_existing_skill_and_other_targets(self):
        target = self.root / ".claude/skills/project-governance"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("user instruction", encoding="utf-8")
        result = self.install("--tools", "codex", "claude")
        self.assertEqual(result.returncode, 1)
        self.assertEqual((target / "SKILL.md").read_text(), "user instruction")
        self.assertFalse((self.root / ".codex").exists())

    def test_old_link_migration(self):
        old = self.root / "old source"
        old.mkdir()
        target = self.root / ".codex/skills/project-governance"
        target.parent.mkdir(parents=True)
        target.symlink_to(old, target_is_directory=True)
        result = self.install("--tools", "codex", "--adopt-link-from", str(old))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(target.resolve(), SKILL)
        self.assertTrue(old.is_dir())

    def test_copy_and_changed_copy_preservation(self):
        result = self.install("--tools", "dsh", "--copy")
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.root / ".dsh/skills/project-governance"
        self.assertFalse(target.is_symlink())
        self.assertTrue((target / "references/initialize.md").is_file())
        self.assertEqual(self.install("--tools", "dsh", "--copy").returncode, 0)
        (target / "SKILL.md").write_text("local edits", encoding="utf-8")
        self.assertEqual(self.install("--tools", "dsh", "--copy").returncode, 1)
        self.assertEqual((target / "SKILL.md").read_text(), "local edits")

    def test_nested_layout_and_relative_links(self):
        base = self.layout()
        (base / "STATUS.md").write_text("[需求](<REQUIREMENTS.md:3>)\n", encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("REQUIRED 8/8", result.stdout)

    def test_root_layout_and_duplicate_detection(self):
        self.layout(nested=False)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("LAYOUT root", result.stdout)
        (self.root / "00-项目治理/STATUS.md").write_text("conflicting state", encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("mixed or duplicate", result.stdout)


if __name__ == "__main__":
    unittest.main()
