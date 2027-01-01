import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


EXTRACT = Path(__file__).resolve().parents[1] / ".agents/skills/ruminate/scripts/extract-conversations.py"


def event(kind, **fields):
    return {"type": "event_msg", "payload": {"type": kind, **fields}}


class ConversationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sessions = self.root / "sessions"
        self.day = self.sessions / "2026/10/20"
        self.day.mkdir(parents=True)
        self.out = self.root / "out"
        self.project = self.root / "my project"
        self.project.mkdir()
        self.meta = {"type": "session_meta", "payload": {"cwd": str(self.project)}}

    def rollout(self, name, *records):
        path = self.day / f"rollout-{name}.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in records))
        return path

    def extract(self, *args):
        subprocess.run([sys.executable, EXTRACT, self.sessions, self.out, "--min-size", "0", *args],
                       check=True, capture_output=True)
        return [Path(p).read_text() for batch in (self.out / "batches").glob("*.txt")
                for p in batch.read_text().splitlines()]

    def test_only_chat_events(self):
        path = self.rollout("chat", self.meta,
                            event("user_message", message="Keep this short."),
                            {"type": "response_item", "payload": {"type": "message", "role": "user",
                             "content": [{"type": "input_text", "text": "Keep this short."}]}},
                            event("agent_reasoning", message="private"),
                            event("agent_message", message="Done."))
        with path.open("a") as f:
            f.write('{"incomplete":')
        self.assertEqual(self.extract("--codex-project", self.project),
                         ["[USER]: Keep this short.\n\n[ASSISTANT]: Done."])

    def test_paginated_chat(self):
        def completed(role, *parts):
            return event("item_completed", item={"type": role, "content": parts})

        self.rollout("items", self.meta,
                     completed("UserMessage", {"type": "text", "text": "Run tests."},
                               {"type": "image", "text": "skip"}),
                     completed("CommandExecution", {"type": "Text", "text": "hidden"}),
                     completed("AgentMessage", {"type": "Text", "text": "Passed."}))
        self.assertEqual(self.extract("--codex-project", self.project),
                         ["[USER]: Run tests.\n\n[ASSISTANT]: Passed."])

    def test_reject_unscoped_or_mixed_sessions(self):
        msg = event("user_message", message="Do not extract.")
        self.rollout("no-meta", msg)
        self.rollout("no-cwd", {"type": "session_meta", "payload": {}}, msg)
        self.rollout("sibling", {"type": "session_meta", "payload": {"cwd": str(self.project) + "-2"}}, msg)
        self.rollout("resumed", self.meta, msg, {"type": "turn_context", "payload": {"cwd": str(self.root)}}, msg)
        self.rollout("agent", {"type": "session_meta", "payload": {
            "cwd": str(self.project), "source": {"subagent": {}}}}, msg)
        self.rollout("internal", {"type": "session_meta", "payload": {
            "cwd": str(self.project), "thread_source": "memory_consolidation"}}, msg)
        self.assertEqual(self.extract("--codex-project", self.project), [])
        self.assertEqual(list(self.out.glob("*.txt")), [])

    def test_wont_reuse_another_projects_batches(self):
        self.rollout("first", self.meta, event("user_message", message="First project."))
        self.extract("--codex-project", self.project)
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.extract("--codex-project", self.root)
        self.assertIn(b"fresh output directory", error.exception.stderr)

    def test_default_still_reads_claude(self):
        self.rollout("ignored", self.meta, event("user_message", message="Codex only."))
        (self.sessions / "chat.jsonl").write_text(json.dumps({
            "type": "user", "message": {"content": "Remember to test."}}))
        self.assertEqual(self.extract(), ["[USER]: Remember to test."])


if __name__ == "__main__":
    unittest.main()
