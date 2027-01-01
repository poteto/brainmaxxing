"""Exercise the commands Codex runs, without a model or a local Codex install."""

import json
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
            ["sh", "-c", hook["command"]], cwd=self.brain / "plans",
            input="{}", capture_output=True, text=True, check=True,
        ).stdout

    def test_loads_index_from_subdirectory(self):
        for source in ("startup", "resume"):
            self.assertIn(self.index.read_text(), self.run_hook("SessionStart", source))

    def test_unchanged_vault_preserves_curated_index(self):
        original = self.index.read_bytes()
        self.run_hook("PostToolUse", "Bash")
        self.assertEqual(self.index.read_bytes(), original)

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
        self.run_hook("PostToolUse", "apply_patch")
        self.assertIn("## Other\n- [[notes]]", self.index.read_text())
