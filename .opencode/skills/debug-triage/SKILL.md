---
name: Debug Triage
description: Systematically diagnose bugs and errors: reproduce, isolate root cause, apply minimal fix, and verify. Use when something is broken or behaving unexpectedly.
---

# Debug Triage

Use this skill to resolve issues quickly without guesswork.

## Workflow

1. **Capture the symptom**: exact error message, logs, stack trace, and expected vs actual behavior.
2. **Reproduce**: find the smallest reliable repro (command, input, or steps).
3. **Locate**: trace from the error to the source (stack frames, grep for message/symbol, recent changes).
4. **Isolate root cause**: confirm *why* it fails, not just where. Check inputs, state, and assumptions.
5. **Fix minimally**: change the cause, not the symptom. Avoid unrelated refactors.
6. **Verify**: re-run the repro and relevant tests; confirm no regression in adjacent behavior.

## Tactics

- Read the code around the failure before editing.
- Compare working vs failing cases.
- Check config/env/version differences when behavior is inconsistent.
- Add a focused test when the bug is a regression or easy to pin down.

## Reporting

- State root cause, fix, and verification performed.
- If blocked, report what was tried, what was ruled out, and the next concrete step.
