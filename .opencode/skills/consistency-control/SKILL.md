---
name: Consistency Control
description: Maintain character, prop, and scene continuity across AI-generated shots using references, keyframes, and controlled fixes. Use when shots drift or must match.
---

# Consistency Control

Use this skill to keep a video coherent across multiple shots.

## Anchors (decide what must stay fixed)

- Character identity (face, hair, body proportions), wardrobe, key props.
- Environment layout, time-of-day/lighting direction, palette.
- Recurring text/logo elements (prefer adding in post, not generation).

## Techniques

1. **Reference-first**: generate/select a canonical reference image per character/scene; reuse it.
2. **Keyframe → video**: create a strong still, then image-to-video with minimal motion.
3. **Start/end frames**: for transitions or precise motion, lock start and end images.
4. **Shot matching**: repeat the same style block + "same character/wardrobe/location as shot N".
5. **Isolate changes**: change only pose/camera/action; keep everything else identical.
6. **Patch, don't reroll everything**: regenerate the broken segment; use inpaint/outpaint or edit pass for small defects.

## Continuity checklist (per shot)

- Identity/outfit/props match previous shot?
- Lighting direction/time-of-day consistent within scene?
- Scale and spatial layout consistent?
- Color/contrast matches style bible?
- Motion stable (no morph/flicker) and action readable?

## When drift happens

- Reduce motion complexity and camera movement.
- Tighten prompt to fixed traits; remove conflicting descriptors.
- Swap to image-to-video from the closest good frame.
- Split into simpler shots and bridge with an edit/cutaway.

## Output

Provide a continuity plan: anchors, which shots need references/keyframes, and specific fixes for drifting shots.
