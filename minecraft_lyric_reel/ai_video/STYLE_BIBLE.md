# AI VIDEO STYLE BIBLE — "Pinjra" Minecraft Lyric Reel

## 1) Locked look
- **Medium/look**: 3D blocky voxel Minecraft-style animation, stylized cubic characters, clean soft textures, rounded-off cubic edges, bright saturated storybook colors.
- **Era/setting**: Indian village at twilight/night — lantern-lit courtyard, terrace, stepped voxel hills, big square stars, blocky moon.
- **Palette**: deep indigo night blue (#0D1444), twilight blue (#1C2E56), teal (#0F8B8D), saffron orange (#F28C28), rose pink (#E63982), gold (#FFD54F), warm amber lantern glow (#FFA848).
- **Lighting**: warm amber lantern key light against cool indigo night; soft volumetric glow halos; gentle rim light on characters.
- **Camera language**: vertical 9:16, 35mm-feel, gentle slow push-in / slow pull-back / soft orbit; stable horizon; one camera move per shot.
- **Texture/detail**: crisp, clean, softly beveled voxel blocks; subtle night glow; no film grain.
- **Mood keywords**: dreamy, romantic, nostalgic, warm, hopeful, tender, magical night.

## 2) Character & asset sheet
| Asset | Fixed traits (must not change) |
|---|---|
| **Hero_Boy** | Blocky Minecraft-style young Indian man; warm tan skin; dark brown blocky hair; black rectangular glasses; teal kurta; saffron-orange stole down the chest; white pajama; brown shoes; gentle warm smile. |
| **Hero_Girl** | Blocky Minecraft-style young Indian woman; warm tan skin; long dark brown blocky hair; orange flower clip; small red bindi; rose-pink saree with gold border and gold pallu; gold bangles; warm smile. |
| **Golden Bird (panchhi)** | Small golden voxel bird, glowing amber-gold, tiny cubic wings, bright dot eye. |
| **Golden Cage (pinjra)** | Ornate golden voxel birdcage, round/hexagonal voxel bars, glows like a lantern. |
| **Setting** | Voxel Indian village rooftop/courtyard at night; hanging amber lanterns; sky lanterns; stepped voxel hills; indigo sky with square stars and a blocky moon. |

Allowed variation: pose, expression, distance, which lanterns are visible.

## 3) Reusable prompt blocks
**STYLE BLOCK (append to every shot):**
`3D blocky voxel Minecraft-style animation, stylized cubic characters with clean soft textures, Indian village at night, deep indigo sky with square stars and a blocky moon, stepped voxel hills, warm golden lantern glow, palette of indigo, teal, saffron orange, rose pink, gold and amber, 35mm lens feel, gentle cinematic camera, dreamy romantic hopeful mood, crisp clean detail, soft volumetric glow, high quality, coherent composition`

**NEGATIVE BLOCK:**
`no on-screen text, no captions, no subtitles, no watermark, no logo, no extra limbs, no warped faces, no flicker, no morphing, no realistic humans, no photoreal, no inconsistent outfits, no blurry frames`

## 4) Shot list (30s total, 5 shots x 6s)
| # | Time | Lyric cue | Shot | Camera |
|---|---|---|---|---|
| 1 | 0.0–6.0s | (intro) / "panchhi se" | Golden voxel birdcage with golden bird hanging on lantern-lit tree branch; Hero_Girl below looking up; moon and stars | Slow push-in |
| 2 | 6.0–12.0s | "chhurakar uska ghar / tum apne ghar par le aaye / ye pyaar ka" | Golden bird flies free out of the cage across the starry sky past the blocky moon; Hero_Boy and Hero_Girl on a terrace watching, smiling | Slow tilt up following bird |
| 3 | 12.0–18.0s | "pinjra man bhaya / hum ji bhar kar muskaye" | Cozy terrace of their voxel home; Hero_Boy and Hero_Girl sitting together laughing warmly; the golden birdcage lantern glows; bird perched on the cage | Slow arc / gentle push-in |
| 4 | 18.0–24.0s | "jab pyaar hua is pinjre / se tum kahne lage" | Close two-shot: boy and girl looking at each other smiling, golden birdcage lantern between them, fireflies, warm lantern light | Gentle push-in |
| 5 | 24.0–30.0s | "aazaad raho / hum kaise bhulayen pyaar tera" | Golden bird flies free across the huge blocky moon and starry sky; couple on rooftop releasing sky lanterns, watching it go | Slow pull-back, bird rises |

## 5) Consistency checklist (per shot)
- [ ] Does look/medium match the voxel Minecraft style?
- [ ] Hero_Boy: teal kurta + saffron stole + glasses + white pajama?
- [ ] Hero_Girl: rose-pink saree + gold pallu + flower clip + bindi + bangles?
- [ ] Same indigo night / amber lantern lighting direction?
- [ ] Same palette, same camera logic (one move per shot)?
- [ ] No text/watermark inside the generated frame?
- [ ] Motion stable, no morph/flicker?

## 6) Pipeline (per skills)
1. Generate canonical **reference image** (both characters + birdcage + world).
2. Generate 5 **keyframes** referencing the canonical image (image-to-image references).
3. **Image-to-video**: animate each keyframe (image as `start`), 9:16, 6s, 1080p.
4. Stitch 5x6s clips → 30s, overlay SRT-synced Hinglish/Hindi lyrics in post (Python/Pillow + ffmpeg), mux original song MP3, strip AI audio.
5. QA review pass (frames at key timestamps, audio sync, export specs).
