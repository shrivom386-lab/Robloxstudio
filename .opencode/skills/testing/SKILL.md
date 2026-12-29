---
name: Testing
description: Plan and run tests efficiently: pick the right scope, add or update tests, and debug failures. Use when verifying changes or when tests fail.
---

# Testing

Use this skill to verify behavior with the smallest reliable test scope.

## Workflow

1. **Detect the test setup**: look for `package.json`, `pyproject.toml`, `pytest.ini`, `go.mod`, `Cargo.toml`, `*.sln`/`*.csproj`, or existing test folders.
2. **Pick scope** (smallest first):
   - Targeted tests for the changed module/function.
   - Package/module suite.
   - Full suite only when needed (wide impact or requested).
3. **Run** the relevant command and capture the failing output.

## When adding tests

- Follow existing test framework and naming conventions.
- Cover: happy path, key edge cases, and the bug/regression being fixed.
- Keep tests deterministic (no real time/network unless the project already does).
- Prefer clear arrange/act/assert structure.

## When tests fail

1. Read the full error and identify the failing assertion.
2. Reproduce with the narrowest test/command.
3. Determine if the code or the test expectation is wrong.
4. Fix the root cause, then re-run the targeted test, then broaden scope if appropriate.

## Reporting

- State what you ran (exact command) and the result.
- If you couldn't run tests, say why and what should be run.
- Note any gaps in coverage or environment limitations.
