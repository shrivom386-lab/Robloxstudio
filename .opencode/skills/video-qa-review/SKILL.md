---
name: Video QA Review
description: Quality-check an AI-generated video for visual artifacts, continuity, audio, captions, and export issues. Use before final delivery/publish.
---

# Video QA Review

Use this skill to catch issues before publishing.

## Review pass (watch at full speed, then frame-step problem areas)

### Visual
- Artifacts: flicker, warping/morphing, jitter, temporal inconsistency.
- Anatomy/details: hands, faces, eyes, limbs, text/logos, physics glitches.
- Composition: subject readable, no unwanted crop, stable horizon.
- Continuity: character/outfit/props, lighting/time, scene layout, color match.
- Style: matches the style bible across shots.

### Audio
- Sync: VO/lips/actions aligned to visuals and beats.
- Clarity: no clipping, distortion, hum, pops; consistent levels.
- Mix: VO intelligible over music; SFX not distracting; clean start/end.

### Captions/text
- Spelling, punctuation, names/terms correct.
- Timing synced; no overlap with safe margins/UI; readable size/contrast.

### Technical/export
- Correct aspect ratio, resolution, fps, duration.
- No black frames, frozen frames, dropped audio, or encoder glitches.
- File plays correctly on target platform/device.

## Report format

- List issues by severity: **blocker** (must fix), **major**, **minor**.
- For each: timestamp/shot, symptom, likely cause, recommended fix (regenerate, patch, edit, audio adjust).

## Output

Deliver a pass/fail summary, issue list, and a prioritized fix plan.
