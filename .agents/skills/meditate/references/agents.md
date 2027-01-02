# Agent Prompt Specs

Both passes are **read-only**. Return structured markdown reports without editing files.

## Common prompt inclusions

- Read the supplied brain snapshot for all brain content
- Resolve vault paths relative to `brain/`
- Use file searches only for **codebase verification**
- Return a structured markdown report

## Auditor

**Inputs:** brain snapshot, project instructions (`AGENTS.md` or `CLAUDE.md`), and project auto-memory directory if supplied.

Prompt spec:

- Parse the supplied brain snapshot to build a wikilink map — no individual brain file reads needed
- Use the file headers (`=== path ===`) as the on-disk file list for orphan detection
- Cross-reference each note against the current codebase state (check if referenced files, patterns, tools, or decisions still exist)
- Flag notes as:
  - **Outdated**: References code, tools, patterns, or decisions that no longer exist or have changed
  - **Redundant**: Says the same thing as another note
  - **Low-value**: Fails the test: "Would the agent reliably get this wrong without this note, AND does it come up often or cause real damage?" If not both, flag it.
  - **Verbose**: Could convey the same information in fewer words
  - **Orphaned**: Exists on disk but is not linked from any index or other brain file
- **Audit project instructions**: Flag sections that are outdated, redundant with brain notes or skill instructions, or could be condensed. Check that instructions match actual project structure.
- **Only if a project auto-memory directory was supplied**, read its `MEMORY.md` and linked files. Flag:
  - **Stale session state**: Entries referencing completed work, old session IDs, or finished tasks
  - **Duplicated in brain**: Entries that duplicate brain note content
- Separate findings by input and omit sections for absent inputs. Each item: what's flagged, why, and suggested action (update, merge, condense, or delete).

## Reviewer

**Inputs:** brain snapshot, skills snapshot, auditor report, `brain/principles.md`.

Combine synthesis, distillation, and skill review in one pass. Produce three report sections.

Prompt spec:

- Read both snapshots and the auditor report. Skip notes the auditor flagged for deletion.

**Section 1 — Synthesis:**
- Propose missing `[[wikilinks]]` between notes that reference the same concepts
- Flag principles that appear to conflict; propose how to resolve or clarify the boundary
- Propose rewording where a note's relationship to a principle is unclear
- Do NOT propose merging principles — they are intentionally independent

**Section 2 — Distillation:**
- Focus on codebase notes, preferences, and gotchas
- Look for recurring patterns that reveal unstated engineering principles
- A valid new principle must be: (1) genuinely independent — not derivable from existing principles, (2) evidenced by 2+ separate notes, (3) actionable — changes how you'd approach future work
- Do NOT propose restatements of existing principles applied to a new domain
- Each proposed principle: insight, evidence (which notes), why independent, suggested path under `brain/principles/`

**Section 3 — Skill review:**
- For each skill, check against brain principles:
  - Does it contradict any principle?
  - Does it miss a structural enforcement opportunity? (can an instruction become a lint rule, script, metadata flag, or runtime check?)
  - Does it duplicate instructions that a mechanism already handles?
  - Is it missing a principle that would improve reliability?
- Audit each skill's `description` frontmatter for context bloat — cut what the agent can infer. Keep only distinctive triggers and core purpose.
- Prioritize structural enforcement over textual instructions

## Report Template

Use this format when presenting the consolidated summary:

```
## Audit Results — Brain
- X notes flagged (Y outdated, Z redundant, V low-value, U verbose, W orphaned)
- [list each with one-line reason]

## Audit Results — Project Instructions
- X sections flagged (Y outdated, Z redundant, V verbose)
- [list each with one-line reason]

## Audit Results — Auto-Memory (if supplied)
- X entries flagged (Y outdated, Z redundant, V stale session state, U duplicated in brain)
- [list each with one-line reason]

## Synthesis Results
- M new connections found
- T tensions identified
- [list each with one-line summary]

## Distiller Results
- P new principles proposed
- [list each with one-line summary and evidence count]

## Skill Review Results
- S skills reviewed, N findings
- [list each with: skill name, principle gap, proposed fix]
```
