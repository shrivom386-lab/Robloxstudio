---
name: Visual Style Bible
description: Define and enforce a consistent visual style for AI video (look, color, camera, lighting, characters, environments). Use to prevent style drift across shots.
---

# Visual Style Bible

Use this skill to make multi-shot AI video look cohesive.

## 1) Define the style (lock these)

- **Medium/look**: photoreal, 3D blocky, anime, clay, painterly, etc.
- **Era/setting**: time period, world rules.
- **Color palette**: 3-5 key colors + contrast/saturation level.
- **Lighting**: key style (soft daylight, neon, golden hour, moody rim light).
- **Camera language**: lens feel (wide/35mm/tele), framing, movement style, stability.
- **Texture/detail level**: clean/simple vs gritty/detailed; grain/film look.
- **Mood keywords**: 5-8 words that must stay consistent.

## 2) Character & asset sheets

For each recurring character/prop/location, record:
- Fixed traits (must not change): identity, face/hair, outfit, colors, proportions, signature prop.
- Allowed variation: pose, expression, distance.
- Reference image(s) to use for generation.

## 3) Shot consistency rules

- Reuse the same style block in every prompt.
- Keep one camera/lighting logic per scene; change deliberately between scenes.
- Limit new elements per shot; preserve anchors (wardrobe, palette, environment).
- For continuity, specify: "same character/wardrobe/location as previous shot".

## 4) Prompt style block (template)

Create a reusable block to append to prompts:
`[medium], [era/setting], [palette], [lighting], [camera/lens], [mood], [detail/texture], high quality, coherent composition`

Also define a negative block when supported:
`no text artifacts, no extra limbs, no flicker, no warped faces, no inconsistent outfit`

## Output

Deliver a one-page style bible + reusable prompt/negative blocks + consistency checklist.
