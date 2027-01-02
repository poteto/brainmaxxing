# Brainmaxxing

![brainmaxxing](brainmaxxing.png)

Persistent memory for coding agents. Your project keeps its notes in `brain/`, a folder of Markdown files you can open in [Obsidian](https://obsidian.md). Switch agents without moving your memory.

Brainmaxxing ships as an [Agent Plugins 1.1](https://agent-plugins.org/specification) package with six [Agent Skills](https://agentskills.io/specification), two optional hooks and 16 starter principles. Claude Code and skills-only clients work too.

## Get started

Clone this repository **outside** your project. From your project root, set `BM` to the absolute path of that checkout:

```sh
BM=/absolute/path/to/brainmaxxing
rsync -r --ignore-existing "$BM/brain/" brain/
```

Copy [AGENTS.md](AGENTS.md) into the project, or merge its Brain section once if you already have instructions. The vault belongs to your project. Updating the plugin doesn't require copying the starter notes again.

Load the checkout root (the directory containing `plugin.json`) with your client's plugin loader. For example, in **GitHub Copilot CLI**:

```sh
copilot --plugin-dir "$BM"
```

This loads the plugin for that session. Enable hooks only for a checkout you trust. Try asking your agent to **reflect on this session**.

### Other clients

- **Skills only:** Copy the six directories from `skills/` into your client's skill directory, such as `.agents/skills/`. Include scripts and references. Use the real directories, not the checkout's symlinks.
- **Claude Code:** Copy or link the six skill directories into `.claude/skills/`. For automation, merge the two hooks from [`.claude/settings.json`](.claude/settings.json) into your settings. Claude Code 2.1.277+ [reads `AGENTS.md` directly](https://code.claude.com/docs/en/memory#agents-md) by default when no `CLAUDE.md` or `CLAUDE.local.md` takes precedence. Otherwise, import `@AGENTS.md` once in your project's `CLAUDE.md`.
- **Upgrading a copied install:** Keep `brain/`. Compare your local `.agents/skills/` against `skills/` and preserve any customizations before switching. Replace old Brainmaxxing hook entries rather than appending duplicates. Use one discovery path and one set of hooks per client.

### How the index stays current

On macOS and Linux with Python 3.9+, `SessionStart` supplies `brain/index.md` as context. `PostToolUse` rebuilds its links when a reported file edit changes which notes exist. The portable hooks use the project's Git root, or the session directory outside Git. Claude Code uses its project root.

Without hooks, read `brain/index.md` at startup. After shell edits or changes your client doesn't report, refresh the index from the project root:

```sh
python3 "$BM/skills/brain/scripts/index.py" refresh --project .
```

Without Python, maintain `[[wikilinks]]` by hand. Keep the root index link-only: a rebuild regenerates it from filenames. Keep your notes in separate files.

## Usage

Ask for a skill by name or use your client's command syntax. Start with `reflect`.

```mermaid
graph LR
    A[talk to agent] --> B["/reflect"]
    B --> C["brain/"]
    C --> D["/meditate"]
    D --> E[your skills get better]
    D --> F[your principles evolve]
    F --> C
    F --> E
    G["/ruminate"] --> C
    G -. mines .-> H[conversation history]
    C -. principles .-> I["/plan"]
    I -. plans .-> C
    C -. principles .-> J["/review"]
    J --> K[accept or revise]
```

| Skill | What it does |
| --- | --- |
| `brain` | Reads and organizes notes and indexes. |
| `reflect` | Saves useful corrections and decisions from the current session. |
| `ruminate` | Finds patterns in transcripts you supply as text, Markdown or a selected Claude Code JSONL archive. |
| `meditate` | Prunes stale notes and checks skills against your principles. |
| `plan` | Writes a phased plan to `brain/plans/` without implementing it. |
| `review` | Checks changes or plans against your principles without editing files. |

## License

MIT
