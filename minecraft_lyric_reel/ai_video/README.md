# AI Video Pipeline — "Pinjra" Minecraft Lyric Reel

## ✅ DELIVERED (local render, v2)
| File | Specs |
|---|---|
| `ai_reel_v2_hinglish.mp4` | 30.00s, 1080x1920, 30fps, H.264+AAC 192k, 6.41 MB, Hinglish lyrics |
| `ai_reel_v2_hindi.mp4` | 30.00s, 1080x1920, 30fps, H.264+AAC 192k, 6.33 MB, Devanagari lyrics |

Rendered by `render_video_v2.py` — 5 shots x 6s (cage on branch -> bird freed -> terrace
laughter -> close two-shot -> free-flight finale) with camera moves (push-in/tilt/pan/pull-back),
animated golden bird, bobbing lanterns, rising sky lanterns, fireflies, twinkling stars,
crossfades, vignette, lyric scrim, fade in/out, SRT-synced lyrics, original MP3 muxed.
QA passed: 5 smoke frames + frames at 3/9/15/21/27s in both languages (lyric timing, Devanagari
rendering, cage-bird continuity, emphasis coloring).

```
py render_video_v2.py --mode hinglish --out ai_reel_v2_hinglish.mp4
py render_video_v2.py --mode hindi    --out ai_reel_v2_hindi.mp4
```
Options: `--smoke` (one QA frame per shot into `smoke/`), env `LYRIC_Y` (default 450).

## Status: AI-generation pipeline BLOCKED on billing (OpenCode API balance empty)
Both `generate_image` (muse-image-2.0, grok-imagine-image-2.0) and `generate_video`
failed with: *"Your balance is empty. Add balance at https://opencode.ai/console/org_01MAZ1M92PFVF1GPGC7BJAQEC5/billing?credits=1"*.
Blender MCP (`tools.blender.*`) is also offline (not connected at localhost:9876).

## What is ready
| File | Purpose |
|---|---|
| `STYLE_BIBLE.md` | One-page visual style bible + character anchors + consistency checklist |
| `shot_prompts.json` | 5 shots x 6s: keyframe prompts + image-to-video motion prompts |
| `assemble_ai_reel.py` | Post-production: 5 AI clips -> 1080x1920@30fps, 0.267s crossfades, SRT-synced 3D Hinglish/Hindi lyrics, original song MP3 muxed, AI audio discarded |
| `test_clips/` | placeholder copies of `final_reel.mp4` used for assembler validation only |

## Resume steps (once balance is added or another media provider is connected)
1. `generate_image` -> `ai_video/ref_canonical.png` (canonical reference, 9:16, 2K)
2. `generate_image` x5 with `images=[ref_canonical.png]` -> `ai_video/keyframes/shot_{1..5}.png`
   (prompts = `shots[i].keyframe_prompt` with `{style}` replaced by `style_block`)
3. `generate_video` x5 with `start=keyframes/shot_i.png`, `aspect="9:16"`, `duration=6`,
   `resolution="1080p"`, prompt = `shots[i].video_prompt` -> `ai_video/clips/shot_{1..5}.mp4`
4. Assemble:
   ```
   py assemble_ai_reel.py --mode hinglish --out ai_reel_hinglish.mp4
   py assemble_ai_reel.py --mode hindi    --out ai_reel_hindi.mp4
   ```
5. QA: extract frames at 2s/8s/15s/21s/27s, check identity/outfit continuity, text legibility, audio sync.

## Assembler options
- `--lyric-y 480` vertical centre of the lyric block (adjust per AI framing)
- `--no-scrim` disable the soft dark gradient behind lyrics
- `--clips-dir <dir>` (default `ai_video/clips`), `--clips shot_1.mp4,...`
