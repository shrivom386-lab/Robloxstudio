---
name: Code Review
description: Perform a focused code review for bugs, regressions, security issues, style consistency, and missing tests. Use when reviewing changes or before committing/PR.
---

# Code Review

Use this skill to give fast, high-signal reviews.

## Inputs

- Prefer reviewing the actual diff (`git diff`, staged diff) and the surrounding code.
- If no diff is available, review the files the user specifies.

## Checklist

1. **Correctness**: logic errors, edge cases, null/empty handling, off-by-one, error paths.
2. **Regressions**: behavior changes vs existing callers/contracts.
3. **Security**: injection, unsafe eval/exec, path traversal, secrets in code/logs, auth/permission gaps.
4. **Performance**: obvious N+1/loops, unnecessary work, large allocations (only when relevant).
5. **Consistency**: matches existing project patterns, naming, and structure.
6. **Tests**: are changes covered? suggest minimal tests for risky paths.

## How to report

- List findings first, ordered by severity (high → low).
- For each finding include: file/line, the issue, why it matters, and a concrete fix.
- If no issues found, say so explicitly and mention any residual risk or untested areas.
- Keep summaries brief; avoid style nitpicks unless they affect readability or consistency.

## Fixing

- Only apply fixes the user asked for.
- When fixing, keep changes minimal and re-check the affected area.
