"""Exercise the commands Codex runs, without a model or a local Codex install."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HOOKS = json.loads((ROOT / ".codex/hooks.json").read_text())["hooks"]


class CodexHooksTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "project with spaces"
        self.cwd = self.repo / "src"
        self.cwd.mkdir(parents=True)
        self.brain = self.repo / "brain"
        self.index = self.brain / "index.md"
        shutil.copytree(ROOT / "brain", self.brain)
        shutil.copytree(ROOT / ".claude/hooks", self.repo / ".claude/hooks")
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)

    def run_hook(self, event, value):
        group, = HOOKS[event]
        if group.get("matcher"):
            self.assertRegex(value, group["matcher"])
        hook, = group["hooks"]
        return subprocess.run(
            ["sh", "-c", hook["command"]], cwd=self.cwd,
            input="{}", capture_output=True, text=True, check=True,
        ).stdout

    def test_loads_index_from_subdirectory(self):
        for source in ("startup", "resume"):
            self.assertIn(self.index.read_text(), self.run_hook("SessionStart", source))

    def test_unchanged_vault_preserves_curated_index(self):
        original = self.index.read_bytes()
        self.run_hook("PostToolUse", "Bash")
        self.assertEqual(self.index.read_bytes(), original)

    def assert_skips_linked_index(self, external):
        original = "# Private notebook\nDo not inject or replace.\n"
        external.write_text(original)
        with self.subTest(event="SessionStart"):
            self.assertEqual(self.run_hook("SessionStart", "startup"), "")
        with self.subTest(event="PostToolUse"):
            self.run_hook("PostToolUse", "Bash")
            self.assertEqual(external.read_text(), original)
            self.assertTrue(self.index.samefile(external))

    def test_skips_symlinked_vault(self):
        external = self.repo.parent / "notebook"
        self.brain.rename(external)
        self.brain.symlink_to(external, target_is_directory=True)
        self.assert_skips_linked_index(external / "index.md")

    def test_skips_symlinked_index(self):
        external = self.repo.parent / "home.md"
        self.index.rename(external)
        self.index.symlink_to(external)
        self.assert_skips_linked_index(external)

    def test_skips_hardlinked_index(self):
        external = self.repo.parent / "home.md"
        os.link(self.index, external)
        self.assert_skips_linked_index(external)

    def test_add_and_remove_note(self):
        note = self.brain / "plans/first.md"
        note.write_text("# First\n")
        self.run_hook("PostToolUse", "apply_patch")
        index = self.index.read_text()
        self.assertIn("## Principles\n", index)
        self.assertCountEqual(
            re.findall(r"\[\[(.*?)\]\]", index),
            [str(p.relative_to(self.brain).with_suffix(""))
             for p in self.brain.rglob("*.md") if p != self.index],
        )

        note.unlink()
        self.run_hook("PostToolUse", "Bash")
        self.assertNotIn("[[plans/first]]", self.index.read_text())

    def test_standalone_note(self):
        (self.brain / "notes.md").write_text("# Notes\n")
        self.index.chmod(0o640)
        original = self.index.read_bytes()
        with self.index.open("rb") as previous:
            self.run_hook("PostToolUse", "apply_patch")
            self.assertEqual(previous.read(), original)
        self.assertEqual(self.index.stat().st_mode & 0o777, 0o640)
        self.assertIn("## Other\n- [[notes]]", self.index.read_text())
