---
name: meditate
description: >-
  Audit and evolve the brain vault — prune outdated content, discover cross-cutting principles,
  review skills for structural encoding opportunities. Triggers: "meditate", "audit the brain".
---

# Meditate

**Quality bar:** A note earns its place by being **high-signal** (the agent would reliably get this wrong without it), **high-frequency** (comes up in most sessions or most tasks of a type), or **high-impact** (getting it wrong causes significant damage or wasted work). Everything else is noise. A lean, precise brain outperforms a comprehensive but bloated one.

## Process

### 1. Build snapshots

```bash
snapshots=$(mktemp -d) || exit 1
sh .agents/skills/meditate/scripts/snapshot.sh brain/ "$snapshots/brain.md"
sh .agents/skills/meditate/scripts/snapshot.sh .agents/skills/ "$snapshots/skills.md"
```

Save both printed paths for the audit and review. Remove the two snapshots and their empty temporary directory when the passes finish, even if you skip the review.

Use the project's `AGENTS.md` in DSH. In Claude Code, use `CLAUDE.md` and include the project's auto-memory directory (`~/.claude/projects/<project>/memory/`) if it exists.

### 2. Auditor (blocking — its report feeds step 3)

Follow the [audit and review prompts](references/agents.md). Use a read-only subagent for each pass when available, or perform the passes yourself.

Audit the brain snapshot, project instructions, and any auto-memory supplied in step 1 for staleness, redundancy, low-value content, verbosity, and orphans. Return a categorized report.

**Early-exit gate:** If the auditor finds fewer than 3 actionable items, skip step 3 and go directly to step 4.

### 3. Reviewer (after auditor completes)

Use the brain snapshot, skills snapshot, auditor report, and `brain/principles.md` to cover three concerns in one pass.

- **Synthesis**: Proposes missing wikilinks, flags principle tensions, suggests clarifications.
- **Distillation**: Identifies recurring patterns that reveal unstated principles. New principles must be (1) independent, (2) evidenced by 2+ notes, (3) actionable.
- **Skill review**: Cross-references skills against brain principles. Finds contradictions, missed structural enforcement, redundant instructions.

### 4. Review reports

Present the user with a consolidated summary. See `references/agents.md` for the report format.

### 5. Route skill-specific learnings

Check all reports for findings that belong in skill files, not `brain/`. Update the skill's SKILL.md or references/ directly. Read the skill first to avoid duplication.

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
- **Project instructions**: Revise or remove outdated brain guidance
- **Stale auto-memory**: Delete or rewrite only in the Claude Code directory supplied in step 1

### 7. Housekeep

Update `brain/index.md` for any files added or removed.

## Summary

```
## Meditate Summary
- Pruned: [N notes deleted, M condensed, K merged]
- Extracted: [N new principles, with one-line + evidence count each]
- Skill review: [N findings, M applied]
- Housekeep: [state files cleaned]
```
