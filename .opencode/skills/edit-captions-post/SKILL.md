---
name: Edit, Captions & Post
description: Assemble AI-generated clips into a polished video with pacing, transitions, captions, color/sound polish, and export settings. Use in post-production.
---

# Edit, Captions & Post

Use this skill to turn raw generations into a finished video.

## 1) Assembly

- Organize assets (shots, VO, music, SFX, refs) with clear names.
- Build a rough cut following the shot list/beat sheet; cut dead frames.
- Keep shots tight: enter late, leave early; prioritize clarity.

## 2) Pacing & transitions

- Match cut rhythm to content (fast for energy, slower for emotion/clarity).
- Use simple transitions (cut/dissolve) by default; fancy transitions only when motivated.
- Cover jump cuts/drift with cutaways, overlays, or reframed inserts.

## 3) Captions/subtitles

- Captions: short lines, high contrast, safe margins, consistent style.
- Transcribe accurately; fix names/terms; keep timing synced.
- For music/lyric reels, align text to beats/phrases.

## 4) Visual polish

- Normalize exposure/contrast; match color across shots.
- Apply gentle sharpening/denoise only if needed; avoid over-processing.
- Fix aspect ratio/crop; add subtle motion/zoom only to enhance, not to hide artifacts.

## 5) Export

- Pick resolution/fps/bitrate for the target platform (e.g., 1080x1920 vertical, 1080p/4k horizontal).
- Use common delivery: H.264/AAC, yuv420p, faststart for web.
- Verify the final render end-to-end (audio sync, captions, no dropped frames).

## Helpful ffmpeg patterns (examples)

- Concat clips (re-encode): use a filter/scripted workflow when codecs differ.
- Burn captions: `ffmpeg -i in.mp4 -vf subtitles=captions.srt -c:a copy out.mp4`
- Web-friendly: `-c:v libx264 -pix_fmt yuv420p -movflags +faststart`

## Output

Deliver an edit plan/timeline notes and the exact commands/settings used.
