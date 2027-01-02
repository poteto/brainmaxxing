# Brain

The `brain/` directory is this project's Obsidian vault. It keeps knowledge across sessions.

- Use only a regular project-local vault. Before reading or writing, check that `brain/` is a directory and `brain/index.md` is a regular file with a single hard link. If either is a symlink or a check fails, skip the vault and tell the user.
- Read `brain/index.md` first, then read the notes relevant to the task before acting.
- Use the `brain` skill to record lasting corrections and project knowledge. Keep secrets and raw conversations out of the vault.
- Keep one topic per file. After adding, moving, or removing notes, manually update the `[[wikilinks]]` in `brain/index.md` and any affected section indexes. Keep indexes link-only.
