---
name: Docs Writer
description: Create or update documentation (README, usage guides, API docs, changelogs) based on the actual code and behavior. Use when docs are missing, stale, or requested.
---

# Docs Writer

Use this skill to produce accurate, minimal, useful documentation.

## Workflow

1. **Read the source of truth**: code, config, CLI help, and existing docs.
2. **Identify the audience**: user, contributor, or operator.
3. **Update the right place**: prefer existing docs over new files; avoid duplication.

## Guidelines

- Be concrete and accurate; derive commands/flags/examples from the real project.
- Keep structure scannable: short intro, prerequisites, setup, usage, config, troubleshooting.
- Use copy-pasteable commands and real file paths.
- Call out defaults, limits, and breaking/important behavior.
- Don't invent features or options that don't exist.

## Common outputs

- **README**: what it is, quick start, usage, config, development/test commands.
- **Change notes**: user-facing Added/Changed/Fixed/Removed.
- **API/module docs**: purpose, inputs/outputs, examples, errors/edge cases.

## Finish

- Verify links/commands against the codebase where practical.
- Note any assumptions or details you couldn't confirm.
