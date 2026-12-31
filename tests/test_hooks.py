"""Offline contract checks for the project's Claude Code hook settings.

The dispatch helper models documented tool-name/source matching only; it does
not launch Claude Code. The matched hook commands themselves execute normally.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((ROOT / ".claude/settings.json").read_text())["hooks"]


class HookTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name) / "project"
        self.project.mkdir()
        shutil.copytree(ROOT / ".claude", self.project / ".claude")
        self.notes = self.project / "brain" / "notes"
        self.notes.mkdir(parents=True)
        (self.notes / "old.md").write_text("old")
        self.index = self.project / "brain" / "index.md"
        self.index.write_text("# Brain\n\n## Notes\n- [[notes/old]]\n")

    def dispatch(self, event, match_value):
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.project)}
        results = []
        for group in SETTINGS[event]:
            matcher = group.get("matcher", "*")
            if matcher != "*" and not re.fullmatch(matcher, match_value):
                continue
            for hook in group["hooks"]:
                payload = {"hook_event_name": event}
                if event == "PostToolUse":
                    payload["tool_name"] = match_value
                    payload["tool_input"] = {"file_path": str(self.notes / "new.md")}
                else:
                    payload["source"] = match_value
                results.append(subprocess.run(
                    ["bash", "-c", hook["command"]], input=json.dumps(payload),
                    text=True, env=env, capture_output=True, check=True,
                ))
        return results

    def test_write_rebuilds_index(self):
        (self.notes / "new.md").write_text("new")
        self.assertEqual(len(self.dispatch("PostToolUse", "Write")), 1)
        self.assertIn("[[notes/new]]", self.index.read_text())
        self.assertIn("[[notes/old]]", self.index.read_text())

    def test_bash_removal_rebuilds_index(self):
        (self.notes / "keep.md").write_text("keep")
        self.index.write_text("# Brain\n- [[notes/old]]\n- [[notes/keep]]\n")
        (self.notes / "old.md").unlink()
        self.assertEqual(len(self.dispatch("PostToolUse", "Bash")), 1)
        self.assertNotIn("[[notes/old]]", self.index.read_text())
        self.assertIn("[[notes/keep]]", self.index.read_text())

    def test_edit_unchanged_file_set_preserves_index(self):
        previous = self.index.read_bytes()
        (self.notes / "old.md").write_text("edited")
        self.assertEqual(len(self.dispatch("PostToolUse", "Edit")), 1)
        self.assertEqual(self.index.read_bytes(), previous)

    def test_read_does_not_dispatch(self):
        (self.notes / "new.md").write_text("new")
        self.assertEqual(self.dispatch("PostToolUse", "Read"), [])
        self.assertNotIn("[[notes/new]]", self.index.read_text())

    def test_project_path_with_spaces(self):
        renamed = self.project.with_name("project with spaces")
        self.project.rename(renamed)
        self.project = renamed
        self.notes = renamed / "brain" / "notes"
        self.index = renamed / "brain" / "index.md"
        result = self.dispatch("SessionStart", "startup")
        self.assertEqual(len(result), 1)
        self.assertIn("[[notes/old]]", result[0].stdout)
        (self.notes / "new.md").write_text("new")
        self.assertEqual(len(self.dispatch("PostToolUse", "Write")), 1)
        self.assertIn("[[notes/new]]", self.index.read_text())


if __name__ == "__main__":
    unittest.main()
