---
name: Project Scaffold
description: Quickly scaffold common project files and configs (README, .gitignore, env examples, CI, lint/format, basic structure). Use when bootstrapping or filling missing project setup.
---

# Project Scaffold

Use this skill to add missing project scaffolding quickly and consistently.

## Workflow

1. **Inspect first**: detect language, framework, package manager, and existing conventions.
2. **Propose** the minimal set of files to add; don't overwrite existing files without confirmation.
3. **Create** files that match the project's stack and style.
4. **Verify**: ensure paths/commands referenced in configs actually exist.

## Common scaffolds (pick what's relevant)

- **.gitignore**: stack-appropriate ignores (deps, build, env, OS/IDE noise).
- **README.md**: project name, setup, run, test, structure.
- **.env.example**: required env vars with placeholder values (never real secrets).
- **Formatting/lint config**: only if the project already uses or requests a tool; follow existing config.
- **CI workflow**: simple install/build/test pipeline matching the project's package manager.
- **Basic dirs**: `src/`, `tests/`, `scripts/` only when they fit the project.

## Rules

- Prefer the project's established tools (npm/pnpm/yarn, pytest, go test, etc.).
- Keep configs minimal and documented; avoid speculative options.
- Do not add heavy dependencies or opinionated tooling without asking.
- Never include secrets; use placeholders and document where real values come from.
