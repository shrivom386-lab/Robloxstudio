---
name: AI Video Prompting
description: Craft and iterate high-quality prompts for AI image/video generation (subject, action, camera, lighting, motion, negatives). Use when generating or refining clips/shots.
---

# AI Video Prompting

Use this skill to get reliable, high-quality generations with controlled iteration.

## Prompt anatomy (include what matters)

1. **Subject**: who/what, key traits (match style bible).
2. **Action**: one clear action/beat (avoid multiple complex actions).
3. **Scene**: location, time, background elements.
4. **Composition/camera**: framing, angle, lens feel, camera move (pan/dolly/handheld/static).
5. **Lighting/mood**: light source, contrast, atmosphere.
6. **Style/quality**: medium, texture/detail, palette cues.
7. **Constraints**: duration, aspect ratio, no on-screen text (if unwanted), negatives.

## Templates

**Text-to-video shot**
`[style]. [subject] [single action] in [scene]. [composition + camera move]. [lighting/mood]. [color/texture]. smooth natural motion, coherent details.`

**Image-to-video (animate a keyframe)**
`Animate this image: [subject] [subtle action], [camera move], preserve identity/outfit/background, stable motion, no morphing.`

**Negative cues (when supported)**
`blurry, flicker, jitter, morphing, deformed hands/face, extra limbs, text watermark, inconsistent clothing`

## Iteration strategy

- Change **one variable at a time** (action OR camera OR lighting).
- Lock a good keyframe first, then animate (image-to-video) for consistency.
- Use short clips (2-5s) per beat; stitch in edit.
- For failures: simplify action, reduce camera motion, tighten composition, add references.
- Keep a small log: prompt, seed/settings (if any), result, next tweak.

## Safety/quality checks before rendering

- Is the action physically simple and readable?
- Is camera motion specified (or intentionally static)?
- Are character/scene anchors included for continuity?
- Does the prompt conflict with the style bible? resolve conflicts.

## Output

Provide the final prompt(s), negative prompt, and 2-3 targeted variants to try.
