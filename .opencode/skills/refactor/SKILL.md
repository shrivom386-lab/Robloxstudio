---
name: Refactor
description: Perform safe, behavior-preserving refactors like rename, extract, move, and simplify. Use when restructuring code without changing functionality.
---

# Refactor

Use this skill to improve structure while preserving behavior.

## Principles

- **Behavior-preserving** unless the user explicitly requests a behavior change.
- **Small steps**: one refactor at a time, easy to verify.
- **Match the codebase**: follow existing patterns and naming.

## Workflow

1. **Understand scope**: identify the symbol/ module, its callers, and tests.
2. **Plan**: state the refactor and confirm there are no hidden behavior changes.
3. **Apply**:
   - Rename/move: update all references, imports, exports, and docs.
   - Extract: keep signatures clear; avoid leaking internals.
   - Simplify: remove duplication/dead code only when proven unused.
4. **Verify**: run the most relevant tests/lint or at least a targeted check.
5. **Report**: what changed, what stayed the same, and how it was verified.

## Safety checks

- Search for all usages before renaming/removing (`grep`/symbol search).
- Watch for public API/serialization/config name changes.
- Don't mix refactors with feature changes in the same patch unless asked.
- If risk is high or coverage is thin, add/confirm a test before refactoring.
