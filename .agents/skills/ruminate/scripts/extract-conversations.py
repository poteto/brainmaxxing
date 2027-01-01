#!/usr/bin/env python3
"""Extract user and assistant messages from Claude Code or Codex JSONL files.

Usage: extract-conversations.py <project-dir> <output-dir> [options]
       extract-conversations.py <project-dir> --print-batch N [options]

Options:
  --codex-project PATH  Search a Codex sessions directory for this exact working directory
  --print-batch N    Print one batch (1-based) without creating files
  --batches N        Number of batch manifests to create (default: 5)
  --from YYYY-MM-DD  Include conversations modified on or after this date
  --to YYYY-MM-DD    Include conversations modified on or before this date
  --min-size BYTES   Minimum file size in bytes (default: 500)

Date filters are composable:
  --from 2026-02-13 --to 2026-02-13   Exactly Feb 13
  --from 2026-02-13                    Feb 13 onwards
  --to 2026-02-13                      Up to and including Feb 13

Output:
  <output-dir>/000_<uuid>.txt  — extracted messages per conversation
  <output-dir>/batches/batch_0.txt ... batch_N.txt — file lists for each batch
"""

import argparse
import json
import os
import re
import sys
import glob
from datetime import date, datetime
from pathlib import Path


def extract_messages(fpath: str) -> list[str]:
    """Extract user and assistant text messages from a JSONL conversation file."""
    messages = []
    with open(fpath) as f:
        for line in f:
            try:
                d = json.loads(line)
            except (json.JSONDecodeError, ValueError):
                continue

            msg_type = d.get("type", "")
            msg = d.get("message", {})
            if not isinstance(msg, dict):
                continue

            content = msg.get("content", "")
            texts = []
            if isinstance(content, str):
                texts.append(content)
            elif isinstance(content, list):
                for c in content:
                    if isinstance(c, dict) and c.get("type") == "text":
                        texts.append(c["text"])

            for t in texts:
                clean = t.strip()
                if not clean or len(clean) <= 10:
                    continue
                # Skip system-reminder-only messages
                if clean.startswith("<system-reminder>") and clean.endswith("</system-reminder>"):
                    continue

                if msg_type == "user" and not d.get("isMeta"):
                    messages.append(f"[USER]: {t[:3000]}")
                elif msg_type == "assistant":
                    messages.append(f"[ASSISTANT]: {t[:800]}")

    return messages


def codex_header(stream):
    """Only the first physical record can establish a rollout's owner."""
    try:
        record = json.loads(stream.readline())
    except ValueError:
        return {}
    if not isinstance(record, dict) or record.get("type") != "session_meta":
        return {}
    meta = record.get("payload")
    return meta if isinstance(meta, dict) else {}


def creator(meta):
    ids = (meta.get("creator_user_id"), meta.get("creator_account_id"))
    if meta.get("account_scoped") is True and all(isinstance(i, str) and i.strip() for i in ids):
        return ids
    return None


def codex_rollouts(sessions):
    """Reject ambiguous threads before date or size filters can hide a replacement."""
    files = {}
    for path in sessions.rglob("rollout-*.jsonl*"):
        # A revert can retain the original and add <thread>_<revision>.jsonl.
        match = re.search(r"-([0-9a-f-]{36})(_[^.]+)?\.jsonl(\.zst)?$", path.name)
        if not match:
            continue
        thread, revision, compressed = match.groups()
        if thread in files or revision or compressed or path.is_symlink() or not path.is_file():
            files[thread] = None
        else:
            files[thread] = path
    return files


def extract_codex_messages(fpath: Path, project: str, owner) -> list[str]:
    """Read prior chats only for the same project, user and account."""
    messages = []
    with fpath.open("rb") as f:
        meta = codex_header(f)
        if creator(meta) != owner or meta.get("id") != fpath.stem[-36:]:
            return []
        if meta.get("forked_from_id") or not matches_project(meta, project):
            return []
        for line in f:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue

            kind, payload = record.get("type"), record.get("payload")
            if kind == "session_meta":  # A fork can contain another thread's history.
                return []
            if kind == "turn_context" and not matches_project(payload, project):
                return []  # A resumed thread can change directories.
            if kind != "event_msg" or not isinstance(payload, dict):
                continue
            if payload.get("type") == "thread_rolled_back":
                return []  # Don't resurrect discarded turns.

            # Legacy rollouts store message events, paginated ones store completed items.
            # response_item also contains model inputs and can duplicate the chat.
            role, text = payload.get("type"), payload.get("message")
            if role == "item_completed":
                item = payload.get("item")
                if not isinstance(item, dict) or not isinstance(item.get("content"), list):
                    continue
                role = item.get("type")
                text = "\n".join(
                    part["text"] for part in item["content"]
                    if isinstance(part, dict) and part.get("type") in ("text", "Text")
                    and isinstance(part.get("text"), str)
                )
            if not isinstance(text, str) or not text.strip():
                continue
            if role in ("user_message", "UserMessage"):
                messages.append(f"[USER]: {text[:3000]}")
            elif role in ("agent_message", "AgentMessage"):
                messages.append(f"[ASSISTANT]: {text[:800]}")
    return messages


def matches_project(meta, project):
    if not isinstance(meta, dict):
        return False
    cwd = meta.get("cwd")
    source = meta.get("source")
    if isinstance(source, dict) and ("subagent" in source or "internal" in source):
        return False
    if meta.get("thread_source") in ("subagent", "guardian_review", "memory_consolidation"):
        return False
    return isinstance(cwd, str) and os.path.isabs(cwd) and os.path.realpath(cwd) == project


def file_mod_date(fpath: str) -> date:
    """Return the modification date of a file."""
    return datetime.fromtimestamp(os.path.getmtime(fpath)).date()


def main():
    parser = argparse.ArgumentParser(
        description="Extract messages from Claude Code or Codex conversation JSONL files."
    )
    parser.add_argument("project_dir", help="Directory containing .jsonl conversation files")
    parser.add_argument("output_dir", nargs="?", help="Directory to write extracted conversations")
    parser.add_argument("--print-batch", type=int, help="Print one batch (1-based) without writing files")
    parser.add_argument("--codex-project", type=os.path.realpath,
                        help="Treat project_dir as a Codex sessions tree and match this exact cwd")
    parser.add_argument("--batches", type=int, default=5, help="Number of batch manifests (default: 5)")
    parser.add_argument("--from", dest="from_date", type=date.fromisoformat,
                        help="Include conversations modified on or after this date (YYYY-MM-DD)")
    parser.add_argument("--to", dest="to_date", type=date.fromisoformat,
                        help="Include conversations modified on or before this date (YYYY-MM-DD)")
    parser.add_argument("--min-size", type=int, default=500,
                        help="Minimum file size in bytes (default: 500)")

    args = parser.parse_args()

    if args.batches < 1:
        parser.error("--batches must be positive")
    if (args.print_batch is None) == (args.output_dir is None) or args.output_dir == "":
        parser.error("Specify either output_dir or --print-batch")
    if args.print_batch is not None and not 1 <= args.print_batch <= args.batches:
        parser.error("--print-batch must be between 1 and --batches")
    if args.codex_project:
        rollouts = codex_rollouts(Path(args.project_dir))
        thread = os.environ.get("CODEX_THREAD_ID")
        current = rollouts.pop(thread, None)
        owner = None
        if current:
            with current.open("rb") as f:
                meta = codex_header(f)
            if meta.get("id") == thread and matches_project(meta, args.codex_project):
                owner = creator(meta)
        if not owner:
            parser.error("Cannot verify the Codex thread owner and project. Start a new local ChatGPT-authenticated Codex chat at the project root.")

    # A previous run may have left batch manifests for a different project.
    if args.codex_project and args.output_dir and (Path(args.output_dir) / "batches").exists():
        parser.error("Use a fresh output directory for Codex conversations")

    if args.output_dir:
        os.makedirs(args.output_dir, exist_ok=True)

    # Find conversation files, applying size and date filters
    files = []
    if args.codex_project:
        candidates = (p for p in rollouts.values() if p)
    else:
        candidates = glob.glob(f"{args.project_dir}/*.jsonl")
    for f in candidates:
        if os.path.getsize(f) < args.min_size:
            continue
        if args.from_date or args.to_date:
            mod = file_mod_date(f)
            if args.from_date and mod < args.from_date:
                continue
            if args.to_date and mod > args.to_date:
                continue
        files.append(f)

    files.sort(key=os.path.getmtime, reverse=True)

    date_desc = ""
    if args.from_date and args.to_date:
        date_desc = f" (from {args.from_date} to {args.to_date})"
    elif args.from_date:
        date_desc = f" (from {args.from_date})"
    elif args.to_date:
        date_desc = f" (to {args.to_date})"
    if not args.codex_project:
        print(f"Found {len(files)} non-empty conversations{date_desc}", file=sys.stderr)

    # Extract messages
    extracted = []
    count = 0
    for idx, fpath in enumerate(files):
        if args.codex_project:
            messages = extract_codex_messages(fpath, args.codex_project, owner)
        else:
            messages = extract_messages(fpath)
        if not messages:
            continue
        count += 1
        if args.print_batch is not None:
            if (count - 1) % args.batches == args.print_batch - 1:
                print(f"=== Conversation {count} ===")
                print("\n\n".join(messages))
            continue
        fname = os.path.basename(fpath).replace(".jsonl", "")
        out_path = f"{args.output_dir}/{idx:03d}_{fname}.txt"
        with open(out_path, "w") as out:
            out.write("\n\n".join(messages))
        extracted.append(out_path)

    print(f"Extracted {count} conversations with content", file=sys.stderr)
    if args.print_batch is not None:
        return

    # Create batch manifests
    batch_dir = f"{args.output_dir}/batches"
    os.makedirs(batch_dir, exist_ok=True)
    batch_size = max(1, (len(extracted) + args.batches - 1) // args.batches)

    for b in range(args.batches):
        batch_files = extracted[b * batch_size : (b + 1) * batch_size]
        if not batch_files:
            continue
        manifest = f"{batch_dir}/batch_{b}.txt"
        with open(manifest, "w") as mf:
            mf.write("\n".join(batch_files) + "\n")
        print(f"Batch {b}: {len(batch_files)} conversations", file=sys.stderr)

    # Print output dir for the caller
    print(args.output_dir)


if __name__ == "__main__":
    main()
