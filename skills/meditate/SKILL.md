---
name: meditate
description: >-
  Audit and evolve the brain vault — prune outdated content, discover cross-cutting principles,
  review skills for structural encoding opportunities. Triggers: "meditate", "audit the brain".
---

# Meditate

**Quality bar:** A note earns its place by being **high-signal** (an agent would reliably get this wrong without it), **high-frequency** (comes up in most sessions or most tasks of a type), or **high-impact** (getting it wrong causes significant damage or wasted work).

## Process

### 1. Build snapshots

Read the project's `brain/` and the skill directories under review. For larger sets, run `sh "<meditate skill directory>/scripts/snapshot.sh" "<directory>" "<output>"` once per directory. Resolve the script relative to this `SKILL.md` and put outputs in a fresh private temporary directory. Without a shell, read the Markdown files directly.

Snapshots use `=== path/to/file.md ===` headers. Include project instructions (`AGENTS.md` or equivalent) and only additional memory sources the user supplies.

### 2. Auditor (blocking — its report feeds step 3)

Follow `references/agents.md` for both passes. Run them yourself in sequence or delegate each read-only pass if supported. Audit the notes, instructions and optional memory for stale, redundant, low-value, verbose and orphaned content.

**Early-exit gate:** If the auditor finds fewer than 3 actionable items, skip step 3 and go directly to step 4.

### 3. Reviewer (after auditor completes)

Use the brain and skills snapshots, auditor report and `brain/principles.md`.

Combines three concerns in a single pass:
- **Synthesis**: Proposes missing wikilinks, flags principle tensions, suggests clarifications.
- **Distillation**: Identifies recurring patterns that reveal unstated principles. New principles must be (1) independent, (2) evidenced by 2+ notes, (3) actionable.
- **Skill review**: Cross-references skills against brain principles. Finds contradictions, missed structural enforcement, redundant instructions.

### 4. Review reports

Present the user with a consolidated summary. See `references/agents.md` for the report format.

### 5. Route skill-specific learnings

Check all reports for findings that belong in skills, not `brain/`. Read the skill first. Update project-owned sources only; propose changes to installed plugins instead of editing their caches.

### 6. Apply changes

Apply all changes directly. The user reviews the diff.

- **Outdated notes**: Update or delete
- **Redundant notes**: Merge into the stronger note, delete the weaker
- **Low-value notes**: Delete
- **Verbose notes**: Condense in place
- **New connections**: Add `[[wikilinks]]`
- **Tensions**: Reword to clarify boundaries
- **New principles**: Only from the distillation section, only if genuinely independent. Write brain files and update `brain/principles.md`
- **Merge principles**: Look for principles that are subsets or specific applications of each other — merge the narrower into the broader
- **Project instructions**: Correct stale guidance
- **Optional memory sources**: Report proposed corrections separately

### 7. Housekeep

Check the root and topic indexes; refresh stale links using the `brain` skill or by hand. Remove any temporary snapshots you created.

## Summary

```
## Meditate Summary
- Pruned: [N notes deleted, M condensed, K merged]
- Extracted: [N new principles, with one-line + evidence count each]
- Skill review: [N findings, M applied]
- Housekeep: [state files cleaned]
```
