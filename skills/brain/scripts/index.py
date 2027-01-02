"""Read or refresh a project's brain index, independently of the plugin location."""

import argparse
import fcntl
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile


def project_root(cwd):
    for directory in (cwd, *cwd.parents):
        if (directory / ".git").exists():
            return directory
    return cwd


def changed_paths(event, claude):
    if claude:
        operations = [event.get("tool_input")]
        keys = ("file_path",)
    else:
        profile = event.get("tool_profile")
        if not isinstance(profile, dict) or profile.get("name") != "file.modify":
            return
        data = profile.get("input")
        operations = data.get("operations") if isinstance(data, dict) else None
        keys = ("path", "from", "to")

    if not isinstance(operations, list):
        return
    for operation in operations:
        if not isinstance(operation, dict):
            continue
        for key in keys:
            value = operation.get(key)
            if not isinstance(value, str) or not value.endswith(".md"):
                continue
            path = Path(value)
            if claude:
                path = claude / path
            if path.is_absolute():
                yield path.resolve()


def render(notes):
    sections = defaultdict(list)
    standalone = []
    directories = {note.split("/", 1)[0] for note in notes if "/" in note}
    for note in sorted(notes):
        section = note.split("/", 1)[0]
        group = sections[section] if section in directories else standalone
        group.append(f"- [[{note}]]")
    lines = ["# Brain"]
    for section, links in sections.items():
        lines.extend(["", "## " + section[:1].upper() + section[1:], *links])
    if standalone:
        lines.extend(["", "## Other", *standalone])
    return "\n".join(lines) + "\n"


def refresh(index):
    vault = index.parent
    # Lock the directory: replacing the index changes its inode.
    directory = os.open(vault, os.O_RDONLY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        notes = {
            path.relative_to(vault).with_suffix("").as_posix()
            for path in vault.rglob("*.md")
            if path != index and path.is_file() and not path.is_symlink()
        }
        current = index.read_text(encoding="utf-8")
        links = re.findall(r"\[\[([^\]\n]+)\]\]", current)
        if notes == {link.split("|")[0].split("#")[0] for link in links}:
            return
        with NamedTemporaryFile(dir=vault, mode="w", encoding="utf-8", delete=False) as tmp:
            try:
                tmp.write(render(notes))
                tmp.flush()
                os.fchmod(tmp.fileno(), index.stat().st_mode & 0o777)
                os.replace(tmp.name, index)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
    finally:
        os.close(directory)


def handle(action, root, event, claude):
    vault = root / "brain"
    index = vault / "index.md"
    if vault.is_symlink() or index.is_symlink() or not index.is_file():
        if action == "refresh":
            raise ValueError(f"Expected a project vault with a regular file at {index}")
        return

    if action == "session":
        text = index.read_text(encoding="utf-8")
        if text.strip():
            context = "Brain vault index — read the relevant files before acting:\n\n" + text
            print(context if claude else json.dumps({"additional_context": context}))
    elif action == "refresh" or any(
        vault in path.parents and path != index for path in changed_paths(event, claude)
    ):
        refresh(index)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["session", "post-tool", "refresh"])
    parser.add_argument("--claude", type=Path, metavar="PROJECT")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if args.action == "refresh":
        return handle("refresh", args.project.resolve(), {}, None)
    if args.claude and args.action == "session":
        return handle("session", args.claude.resolve(), {}, args.claude)

    event = json.load(sys.stdin)
    if not isinstance(event, dict):
        return
    if args.claude:
        return handle(args.action, args.claude.resolve(), event, args.claude)

    expected = "SessionStart" if args.action == "session" else "PostToolUse"
    cwd = event.get("cwd")
    if event.get("hook_event_name") != expected or not isinstance(cwd, str):
        return
    if Path(cwd).is_absolute() and Path(cwd).is_dir():
        handle(args.action, project_root(Path(cwd).resolve()), event, None)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"brainmaxxing: {error}")
