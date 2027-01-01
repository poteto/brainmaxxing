# Brain

The `brain/` directory is an Obsidian vault shared across sessions.

- Use only an ordinary project-local vault. Before manual access, check that `brain/` and `brain/index.md` aren't symlinks and the index has one hard link. If either is linked, skip vault access and report it to the user.
- Start with `brain/index.md` if the index isn't already in context. Read the notes relevant to the task before acting.
- Use the `brain` skill to record durable corrections and project knowledge. Keep secrets and raw conversations out of the vault.
- Keep one topic per file and link notes with `[[wikilinks]]`. If the hooks aren't running, update `brain/index.md` when adding, moving, or removing notes.
