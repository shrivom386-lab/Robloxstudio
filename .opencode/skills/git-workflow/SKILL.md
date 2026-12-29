---
name: Git Workflow
description: Standardize git work: branch naming, focused commits, PR summaries, and changelogs. Use when starting a change, preparing commits, or drafting PR/release notes.
---

# Git Workflow

Use this skill to keep repository work fast, consistent, and low-risk.

## Before changing code

1. Inspect state: `git status`, current branch, and recent commits.
2. Confirm the goal and scope. Avoid mixing unrelated changes.
3. If not on a suitable branch, propose a branch name before creating it.
   - Format: `<type>/<short-topic>` (e.g., `feat/add-export`, `fix/login-null`).

## While working

- Keep diffs small and reviewable.
- Do not revert or overwrite unrelated user changes.
- Stage only files that belong to the task.

## Commits

1. Review staged/unstaged diff before committing.
2. Write a clear commit message:
   - `feat: ...` new behavior
   - `fix: ...` bug fix
   - `refactor: ...` internal change
   - `docs: ...` documentation
   - `test: ...` tests
   - `chore: ...` tooling/maintenance
3. Commit one logical change at a time.
4. Never commit secrets or generated junk unless requested.

## PR / change summary

When asked for a PR description or summary, include:
- **What** changed (bullets, tied to files/areas)
- **Why** it changed
- **How to verify** (commands or manual steps)
- **Risks/notes** (migrations, follow-ups, known gaps)

## Changelog

When asked for release notes:
- Group by Added / Changed / Fixed / Removed.
- Write user-facing impact, not just file names.
- Note breaking changes explicitly.

## Safety

- Never force-push, reset hard, or amend unless the user explicitly asks.
- If the worktree is dirty with unfamiliar changes, stop and ask how to proceed.
