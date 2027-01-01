import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4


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
        self.thread = str(uuid4())
        self.env = dict(os.environ, CODEX_THREAD_ID=self.thread, CODEX_HOME=str(self.root))
        self.meta = {"type": "session_meta", "payload": {
            "cwd": str(self.project), "account_scoped": True, "creator_user_id": "alice",
            "creator_account_id": "work",
        }}
        self.current = self.rollout(self.thread, self.meta, event("user_message", message="This turn."))

    def rollout(self, name, *records):
        thread = self.thread if name == self.thread else str(uuid4())
        path = self.day / f"rollout-2026-10-20T10-30-00-{thread}.jsonl"
        if records and records[0].get("type") == "session_meta":
            header = dict(records[0]["payload"])
            header.setdefault("id", thread)
            records = ({"type": "session_meta", "payload": header}, *records[1:])
        path.write_text("".join(json.dumps(r) + "\n" for r in records))
        return path

    def extract(self, *args):
        subprocess.run([sys.executable, EXTRACT, self.sessions, self.out, "--min-size", "0", *args],
                       check=True, capture_output=True, env=self.env)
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
        def meta(**changes):
            return {"type": "session_meta", "payload": {**self.meta["payload"], **changes}}

        self.rollout("no-meta", msg)
        self.rollout("no-cwd", meta(cwd=None), msg)
        self.rollout("sibling", meta(cwd=str(self.project) + "-2"), msg)
        self.rollout("nested", meta(cwd=str(self.project / "src")), msg)
        self.rollout("resumed", self.meta, msg, {"type": "turn_context", "payload": {"cwd": str(self.root)}}, msg)
        self.rollout("agent", meta(source={"subagent": {}}), msg)
        self.rollout("internal", meta(thread_source="memory_consolidation"), msg)
        self.assertEqual(self.extract("--codex-project", self.project), [])
        self.assertEqual(list(self.out.glob("*.txt")), [])

    def test_same_project_different_account_or_user(self):
        for name, changes in [
            ("other-account", {"creator_account_id": "personal"}),
            ("other-user", {"creator_user_id": "bob"}),
            ("unscoped", {"account_scoped": False}),
            ("unknown", {"creator_account_id": None}),
        ]:
            meta = {"type": "session_meta", "payload": {**self.meta["payload"], **changes}}
            self.rollout(name, meta, event("user_message", message="Private."))
        self.rollout("legacy", {"type": "session_meta", "payload": {"cwd": str(self.project)}},
                     event("user_message", message="Unknown owner."))
        self.rollout("mine", self.meta, event("user_message", message="My prior note."))
        self.assertEqual(self.extract("--codex-project", self.project), ["[USER]: My prior note."])
        self.assertEqual(len(list(self.out.glob("*.txt"))), 1)

    def test_missing_or_ambiguous_current_account_stops_before_writing(self):
        self.rollout("mine", self.meta, event("user_message", message="Private."))
        original = self.current.read_text()
        for case in ("no_thread", "no_header", "no_owner", "different_id", "other_project", "duplicate"):
            with self.subTest(case=case):
                self.env["CODEX_THREAD_ID"] = self.thread
                self.current.write_text(original)
                if case == "no_thread":
                    self.env.pop("CODEX_THREAD_ID")
                elif case == "no_header":
                    self.current.write_text("{}\n")
                elif case == "no_owner":
                    self.current.write_text(original.replace('"alice"', '""'))
                elif case == "different_id":
                    self.current.write_text(original.replace(self.thread, str(uuid4())))
                elif case == "other_project":
                    self.current.write_text(original.replace(str(self.project), str(self.root)))
                else:
                    (self.day / f"rollout-copy-{self.thread}.jsonl").write_text(original)
                with self.assertRaises(subprocess.CalledProcessError):
                    self.extract("--codex-project", self.project)
                self.assertFalse(self.out.exists())

    def test_ignores_linked_reverted_and_combined_histories(self):
        msg = event("user_message", message="Removed.")
        self.rollout("reverted", self.meta, msg, event("thread_rolled_back", num_turns=1))
        self.rollout("fork", self.meta, msg, self.meta, msg)
        self.rollout("forked-thread", {"type": "session_meta", "payload": {
            **self.meta["payload"], "forked_from_id": str(uuid4())}}, msg)
        external = self.rollout("external", self.meta, msg).rename(self.root / "elsewhere.jsonl")
        (self.day / f"rollout-link-{uuid4()}.jsonl").symlink_to(external)
        self.assertEqual(self.extract("--codex-project", self.project), [])

    def test_replacement_rollouts_suppress_discarded_text_before_filtering(self):
        for suffix in (".jsonl", ".jsonl.zst"):
            old = self.rollout("prior", self.meta, event("user_message", message="Discarded."))
            revision = old.with_name(f"{old.stem}_{uuid4()}{suffix}")
            revision.touch()
        self.rollout("valid", self.meta, event("user_message", message="Keep."))
        self.assertEqual(self.extract("--codex-project", self.project), ["[USER]: Keep."])

    def test_current_thread_with_replacement_is_ambiguous(self):
        self.current.with_name(f"{self.current.stem}_{uuid4()}.jsonl").touch()
        with self.assertRaises(subprocess.CalledProcessError):
            self.extract("--codex-project", self.project)
        self.assertFalse(self.out.exists())

    def test_documented_workflow_ignores_inherited_output_directory(self):
        # Run the actual skill command in a fresh shell with an unrelated build directory.
        shutil.copytree(EXTRACT.parents[2], self.project / ".agents/skills")
        self.out.mkdir()
        sentinel = self.out / "keep.txt"
        sentinel.write_text("Important build output")
        self.env["OUT_DIR"] = str(self.out)
        self.rollout("prior", self.meta, event("user_message", message="Correct account. " * 40))
        skill = (EXTRACT.parents[1] / "SKILL.md").read_text()
        command, = [cmd for cmd in re.findall(r"```bash\n(.*?)```", skill, re.S) if "--codex-project" in cmd]
        result = subprocess.run(["sh", "-c", command], cwd=self.project, env=self.env,
                                capture_output=True, text=True, check=True)
        self.assertEqual(list(self.out.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_text(), "Important build output")
        self.assertIn("Correct account.", result.stdout)
        self.assertNotIn("rm -rf", skill)

    def test_print_batches_cover_only_prior_chats_once(self):
        for i in range(4):
            self.rollout(f"chat-{i}", self.meta, event("user_message", message=f"Message {i}"))
        self.rollout("foreign", {"type": "session_meta", "payload": {
            **self.meta["payload"], "creator_account_id": "personal"}},
            event("user_message", message="Private."))
        texts = []
        for batch in ("1", "2", "3"):
            result = subprocess.run(
                [sys.executable, EXTRACT, self.sessions, "--codex-project", self.project,
                 "--min-size", "0", "--batches", "3", "--print-batch", batch],
                check=True, capture_output=True, text=True, env=self.env)
            texts.extend(re.findall(r"\[USER\]: (.*)", result.stdout))
            self.assertNotIn("Private.", result.stderr)
        self.assertCountEqual(texts, [f"Message {i}" for i in range(4)])

    def test_wont_reuse_another_projects_batches(self):
        self.rollout("first", self.meta, event("user_message", message="First project."))
        self.extract("--codex-project", self.project)
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.extract("--codex-project", self.project)
        self.assertIn(b"fresh output directory", error.exception.stderr)

    def test_default_still_reads_claude(self):
        self.rollout("ignored", self.meta, event("user_message", message="Codex only."))
        (self.sessions / "chat.jsonl").write_text(json.dumps({
            "type": "user", "message": {"content": "Remember to test."}}))
        self.assertEqual(self.extract(), ["[USER]: Remember to test."])


if __name__ == "__main__":
    unittest.main()
