import json
import os
import shutil
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


PLUGIN = Path(__file__).resolve().parents[1]
HOOKS = json.loads((PLUGIN / "hooks.json").read_text())["hooks"]
SCRIPT = PLUGIN / "skills/brain/scripts/index.py"


class BrainHooks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="brain project ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / ".git").mkdir()
        self.vault = self.root / "brain"
        self.vault.mkdir()
        self.index = self.vault / "index.md"
        self.index.write_text("# Brain\n")

    def hook(self, name, **fields):
        handler, = HOOKS[name]
        args = [arg.replace("${PLUGIN_ROOT}", str(PLUGIN)) for arg in handler["args"]]
        event = {"hook_event_name": name, "session_id": "test", "cwd": str(self.root), **fields}
        return subprocess.run(
            [handler["command"], *args], cwd=PLUGIN, input=json.dumps(event),
            text=True, capture_output=True, check=True,
        ).stdout

    def modify(self, *operations):
        profile = {"name": "file.modify", "input": {"operations": operations}, "result": {}}
        return self.hook("PostToolUse", tool_name="test", tool_input={}, tool_result={},
                         tool_profile=profile)

    def refresh(self):
        subprocess.run(["python3", SCRIPT, "refresh", "--project", self.root],
                       cwd=PLUGIN, check=True)

    def test_session_uses_project_not_package_and_stops_at_nested_repo(self):
        nested = self.root / "src"
        nested.mkdir()
        self.index.write_text('# Brain\n- [[a "quoted" note]]\n')
        output = self.hook("SessionStart", cwd=str(nested))
        self.assertEqual(json.loads(output), {
            "additional_context": "Brain vault index — read the relevant files before acting:\n\n"
                                  + self.index.read_text()
        })
        (nested / ".git").touch()
        self.assertEqual(self.hook("SessionStart", cwd=str(nested)), "")
        self.assertFalse((nested / "brain").exists())
        self.assertEqual(self.hook("SessionStart", cwd="."), "")
        self.index.write_text("")
        self.assertEqual(self.hook("SessionStart"), "")

    def test_move_in_and_out_and_delete(self):
        directory = self.vault / "plans"
        directory.mkdir()
        (directory / "index.md").touch()
        outside = self.root / "outside.md"
        note = directory / "first.md"
        note.touch()
        self.assertEqual(self.modify(
            {"kind": "edit", "path": str(outside)},
            {"kind": "move", "from": str(outside), "to": str(note)},
        ), "")
        self.assertEqual(self.index.read_text(),
                         "# Brain\n\n## Plans\n- [[plans/first]]\n- [[plans/index]]\n")
        note.rename(outside)
        self.modify({"kind": "move", "from": str(note), "to": str(outside)})
        self.assertNotIn("[[plans/first]]", self.index.read_text())
        (directory / "index.md").unlink()
        self.modify({"kind": "delete", "path": str(directory / "index.md")})
        self.assertEqual(self.index.read_text(), "# Brain\n")

    def test_unrelated_and_unprofiled_events_leave_drift_for_manual_refresh(self):
        (self.vault / "new.md").touch()
        self.modify({"kind": "write", "path": str(self.root / "brain-backup/note.md")})
        self.modify({"kind": "edit", "path": str(self.index)})
        self.hook("PostToolUse", tool_input={"file_path": str(self.vault / "new.md")})
        self.hook("PostToolUse", tool_profile={"name": "file.modify", "input": None})
        self.assertEqual(self.index.read_text(), "# Brain\n")
        self.refresh()
        self.assertIn("[[new]]", self.index.read_text())

    def test_parallel_refresh_preserves_starter_links_and_custom_order(self):
        shutil.copytree(PLUGIN / "brain", self.vault, dirs_exist_ok=True)
        starter = self.index.read_text()
        self.refresh()
        self.assertEqual(self.index.read_text(), starter)
        (self.vault / "new.md").touch()
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda _: self.refresh(), range(3)))
        text = self.index.read_text()
        self.assertEqual(text.count("[[new]]"), 1)
        self.assertEqual(text.count("[[principles]]"), 1)
        self.assertIn("[[plans/index]]", text)
        self.index.write_text("# Custom\n" + text)
        self.refresh()
        self.assertEqual(self.index.read_text(), "# Custom\n" + text)

    def test_claude_hooks_use_native_input_and_plain_context(self):
        (self.root / ".claude").mkdir()
        (self.root / ".claude/skills").symlink_to(PLUGIN / "skills")
        hooks = json.loads((PLUGIN / ".claude/settings.json").read_text())["hooks"]
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.root))

        def run(event, **fields):
            command = hooks[event][0]["hooks"][0]["command"]
            return subprocess.run(
                ["sh", "-c", command], env=env, cwd=self.root,
                input=json.dumps(fields), text=True, capture_output=True, check=True,
            ).stdout

        self.assertIn(self.index.read_text(), run("SessionStart", source="resume"))
        note = self.vault / "example.md"
        note.touch()
        run("PostToolUse", tool_input={"file_path": "README.md"})
        self.assertNotIn("[[example]]", self.index.read_text())
        run("PostToolUse", tool_input={"file_path": str(note)})
        self.assertIn("[[example]]", self.index.read_text())
