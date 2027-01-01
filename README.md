# Brainmaxxing

![brainmaxxing](brainmaxxing.png)

Stupid simple persistent memory for Claude Code and OpenAI Codex. Both agents can read and write the same Markdown notes in [`brain/`](brain/). Open that folder in [Obsidian](https://obsidian.md) or browse it in your editor.

The starter vault includes [16 engineering principles](brain/principles.md). Six skills help you capture corrections, maintain the vault, plan work, and review changes.

[Install](#installation) · [Try it across two chats](#try-it-across-two-chats) · [See all six skills](#usage)

## Installation

Open the project where you want to keep notes and ask your agent to install Brainmaxxing. To try an unmerged branch, replace the URL below with the path to your checkout of that branch.

> Install Brainmaxxing from https://github.com/poteto/brainmaxxing into this project for the client I'm using. Preserve my existing notes, skills, instructions, and settings. Show me the hooks before enabling them.

For a manual install, copy [`brain/`](brain/) and the six folders under [`.agents/skills/`](.agents/skills/) into the same paths at your project root. Merge existing directories carefully. If you use both clients, do this once.

### OpenAI Codex

1. Append the [brain instructions](AGENTS.md) to the project's root `AGENTS.md`. Codex discovers skills in [`.agents/skills/`](https://developers.openai.com/codex/skills/).
2. For automatic indexing, copy [`.claude/hooks/`](.claude/hooks/) and merge the [Codex hook definitions](.codex/hooks.json) into `.codex/hooks.json` at the Git root. Codex runs the shared scripts with Git and Bash. You don't need Claude Code installed.
3. In a trusted project, open `/hooks` in Codex CLI. Review the scripts, approve `SessionStart` and `PostToolUse`, then start a new chat.

You can skip steps 2 and 3. The project instructions tell Codex how to read and update the index manually.

### Claude Code

1. Append the [brain instructions](CLAUDE.md) to the project's `CLAUDE.md`.
2. Make the six skills available in [`.claude/skills/`](https://code.claude.com/docs/en/skills). To share the same files with Codex, symlink each skill folder. For example, point `.claude/skills/reflect` at `../../.agents/skills/reflect`.
3. Copy [`.claude/hooks/`](.claude/hooks/) with executable permissions and merge the [Claude Code hook definitions](.claude/settings.json) into `.claude/settings.json`.

## Try it across two chats

Pick a real project convention. Here's an example for Codex. In Claude Code, use `/brain` in place of `$brain`.

> $brain Remember that our release notes call a customer account a workspace. Save this convention and tell me which note you wrote.

Check the note and its link in [`brain/index.md`](brain/index.md). Open a **new chat** in the same project and ask without repeating the answer.

> What do we call a customer account in release notes? Cite the project note.

The agent should answer “workspace” and point to the saved note. You can also save a convention in one client and recall it in the other.

## Usage

| Task | Claude Code | OpenAI Codex | What happens |
| --- | --- | --- | --- |
| Record a specific convention | `/brain` | `$brain` | Reads or updates a topic note and its links. |
| Capture a correction from this chat | `/reflect` | `$reflect` | Saves durable lessons in notes, skills, or project checks. |
| Find patterns in older chats | `/ruminate` | `$ruminate` | Presents findings and waits for approval before applying them. |
| Prune accumulated knowledge | `/meditate` | `$meditate` | Edits or deletes stale notes and can update skills and project instructions. Review the diff. |
| Break down a feature | `/plan` | `$plan` | Writes a phased plan in [`brain/plans/`](brain/plans/) and stops before implementation. |
| Review code or a plan | `/review` | `$review` | Reports issues, tradeoffs, and a verdict without applying fixes. |

In Codex, type `$` to select a skill. The built-in `/plan` and `/review` commands run different workflows.

```mermaid
graph LR
    A[talk to your agent] --> B[reflect]
    B --> C["brain/"]
    A --> L[brain]
    L --> C
    C --> D[meditate]
    D --> E[your skills get better]
    D --> F[your principles evolve]
    F --> C
    F --> E
    G[ruminate] --> C
    G -. mines .-> H[conversation history]
    C -. principles .-> I[plan]
    I -. plans .-> C
    C -. principles .-> J[review]
    J --> K[accept or revise]
```

## Memory and privacy

Notes are ordinary project files. Keep secrets and raw conversations out of the vault, and review changes before committing them. The root index is generated from note paths, so put custom content in separate notes.

Only `ruminate` needs past conversations. It runs a local Python 3.9+ extractor and passes selected user and assistant text to the model for analysis without creating temporary transcript files. You can use the other five skills without granting access to chat history.

In Codex, start a local ChatGPT-authenticated chat at the project root. The extractor uses `CODEX_THREAD_ID` to identify the current chat in `${CODEX_HOME:-$HOME/.codex}/sessions`. It selects earlier uncompressed JSONL chats with the same recorded user, account, and exact working directory. It skips the current chat, unscoped histories, forks, and detected reverts.

## Troubleshooting

- **The index is missing or stale.** Check that `brain/index.md` exists and both Bash scripts are in `.claude/hooks/`. The hooks skip a symlinked vault, a symlinked index, or an index with multiple hard links. For a missing index, restore the [starter index](brain/index.md) and ask the agent to reconcile it with your notes.
- **Codex doesn't load the index.** Check that both [hooks](https://developers.openai.com/codex/hooks/) are active in `/hooks`, then start a new chat. `SessionStart` loads the index and `PostToolUse` checks for added or removed notes after shell commands and patches.
- **Codex can't verify the chat owner.** Start a new, non-ephemeral chat at the project root, especially after switching accounts. Resuming a chat keeps its original creator. Extraction stops if it can't verify the owner and project.

## License

MIT
