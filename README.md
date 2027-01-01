# Brainmaxxing

![brainmaxxing](brainmaxxing.png)

Stupid simple persistent memory for Claude Code and OpenAI Codex. A markdown vault that your agent reads at session start and writes to when it learns something. It's also an [Obsidian](https://obsidian.md) vault, so you can browse your agent's memory yourself.

Comes with 16 engineering principles as starter content and six skills. Four form a learning loop: `reflect` after sessions, `ruminate` over past conversations, `meditate` to audit and prune. Two support structured work: `plan` for breaking down tasks into phased plans, `review` for principle-grounded code and plan review. Two hooks handle the plumbing: injecting the brain index at startup and rebuilding it when files change.

```mermaid
graph LR
    A[talk to your agent] --> B["/reflect"]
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

## Usage

The examples use Claude Code's `/` syntax. In Codex, type `$` to select a skill (`$brain`, `$reflect`, `$meditate`, `$ruminate`, `$plan` or `$review`). Codex's built-in `/plan` and `/review` do different things.

**`/reflect`**: Run this at the end of a session, or after your agent makes a mistake and you correct it. It scans the conversation for things worth remembering and writes them to the brain. Most of your brain content will come from this.

**`/meditate`**: Run this after your brain has accumulated some content. It reviews your skills against what's in the brain, finds contradictions, and suggests improvements to them. Also prunes stale notes and surfaces unstated principles hiding across multiple entries.

**`/ruminate`**: Run this occasionally (weekly, monthly, whenever). It digs through past project conversations looking for patterns that `/reflect` missed. Corrections you gave, preferences you repeated, knowledge that never got captured. Good for bootstrapping a brain from an existing conversation history.

**`/plan`**: Run this when you have a medium-to-large task that spans multiple files or has unclear scope. It breaks the work into small, phased plans grounded in your principles and writes them to `brain/plans/`. Planning only — it won't implement anything.

**`/review`**: Run this on code changes or plans. It walks through architecture, code quality, tests, and performance, numbering each issue with severity and tradeoff options. Checks principle compliance and scope discipline.

You don't need to use all of these. `/reflect` alone gets you most of the value.

## Installation

Tell Claude Code or Codex:

> Install brainmaxxing from https://github.com/poteto/brainmaxxing into this project.

Both clients share the same vault, skills and Bash scripts. Merge into existing files and directories so you keep your notes, skills and project settings.

Keep the vault inside the repository. Both hooks skip a symlinked `brain/`, a symlinked `brain/index.md`, or an index with multiple hard links. The root index is generated from note paths, so keep custom content in separate notes.

1. Copy `brain/` into the project root (the starter vault)
2. Copy `.agents/skills/` (brain, reflect, ruminate, meditate, plan, review)
3. Copy `.claude/hooks/` for both clients. Codex runs these scripts directly and doesn't need Claude Code installed.

### Claude Code

Merge the hook configuration into `.claude/settings.json` and append the brain instructions from `CLAUDE.md` to the project's `CLAUDE.md`.

### OpenAI Codex

1. Append the brain instructions from `AGENTS.md` to the project's root `AGENTS.md`.
2. For automatic indexing, merge the [hook definitions](.codex/hooks.json) into `.codex/hooks.json` at the Git repository root. The [hooks](https://developers.openai.com/codex/hooks/) use Git and Bash to load the index at session start and refresh it after patches and shell commands.
3. Open the trusted project in Codex CLI, review the scripts and approve the hooks with `/hooks`. Start a new session and try `$reflect`. If you skip the hooks, `AGENTS.md` tells Codex how to read and maintain the index manually.

Optional history mining with `$ruminate` needs Python 3.9+ and a local, ChatGPT-authenticated Codex chat started at the project root. The extractor finds the current thread in `${CODEX_HOME:-$HOME/.codex}/sessions` using `CODEX_THREAD_ID`. It reads prior uncompressed JSONL chats only when the recorded user, account and project-root directory match. It skips unscoped, forked or reverted histories and stops if it cannot verify the current thread's owner.

After switching accounts, start a new chat. The recorded owner identifies the thread creator and stays fixed on resume. The skill prints selected chat text for model analysis without writing temporary transcript files.

## License

MIT
