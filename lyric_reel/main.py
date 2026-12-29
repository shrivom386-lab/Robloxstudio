# =============================================================================
# main.py  —  Orchestrator: build timeline, set, characters, voxel lyrics,
#             camera-locked placement, audit, VSE audio, FINAL render.
# =============================================================================
import os
import sys
import json
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

# make sure sibling modules import when run via blender --python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
import sync_engine
import materials
import voxel_builder
import camera_rig
import scenes
from scenes import animate_characters
from materials import text_material, shadow_material, apply


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for t in list(bpy.data.textures):
        bpy.data.textures.remove(t)
    for i in list(bpy.data.images):
        bpy.data.images.remove(i)
    for c in list(bpy.data.curves):
        bpy.data.curves.remove(c)
    for w in list(bpy.data.worlds):
        bpy.data.worlds.remove(w)


def wrap_text(text, limit=config.WRAP_CHAR_LIMIT):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if len(trial) <= limit:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def build_phrase_objs(phrase, font_path, cam, scene):
    """Build main voxel text + shadow. Returns (main_obj, shadow_obj)."""
    display = wrap_text(phrase["text"])
    main = voxel_builder.build_voxel_text(display, font_path=font_path,
                                          name=f"Lyric_{phrase['id']:02d}")
    voxel_builder.center_origin_to_bbox(main)
    shadow = voxel_builder.build_shadow_backing(main,
                                                name=f"LyricShadow_{phrase['id']:02d}")
    # materials
    base = config.EMPHASIS_COLOR if any(
        emph in phrase["text"] for emph in ("pyaar", "aazaad", "ghar")
    ) else config.TEXT_BASE_COLOR
    mat = text_material(f"LyricMat_{phrase['id']:02d}", base_color=base,
                        emiss_color=config.TEXT_EMISS_COLOR)
    smat = shadow_material(f"ShadowMat_{phrase['id']:02d}")
    apply(main, mat)
    apply(shadow, smat)
    return main, shadow


def place_camera_locked(obj, cam, scene, mid_frame):
    scene.frame_set(mid_frame)
    cam_inv = cam.matrix_world.inverted()
    target_local = Vector((0.0, 0.0, config.LYRIC_LOCAL_Z))
    target_world = cam.matrix_world @ target_local
    obj.location = target_world
    obj.rotation_euler = cam.rotation_euler.copy()
    obj.rotation_euler.z = 0.0
    return obj.location


def keyframe_phrase(obj, shadow, phrase, cam, scene):
    """Apply RULE 4 hide / pop / hold / exit keyframes."""
    s = phrase
    asf = s["assemble_start"]; stf = s["start_frame"]
    enf = s["end_frame"]; exf = s["exit_end"]

    # hide before assemble
    obj.hide_render = True; obj.hide_viewport = True
    shadow.hide_render = True; shadow.hide_viewport = True
    obj.keyframe_insert(data_path="hide_render", frame=asf - 1 if asf > 1 else 1)
    obj.keyframe_insert(data_path="hide_viewport", frame=asf - 1 if asf > 1 else 1)
    shadow.keyframe_insert(data_path="hide_render", frame=asf - 1 if asf > 1 else 1)
    shadow.keyframe_insert(data_path="hide_viewport", frame=asf - 1 if asf > 1 else 1)

    # assemble pop: scale 0 at assemble_start, 1.08 at start_frame, 1.0 at start_frame+2
    obj.scale = Vector((0, 0, 0)); shadow.scale = Vector((0, 0, 0))
    obj.keyframe_insert(data_path="scale", frame=asf)
    shadow.keyframe_insert(data_path="scale", frame=asf)
    obj.hide_render = False; obj.hide_viewport = False
    shadow.hide_render = False; shadow.hide_viewport = False
    obj.keyframe_insert(data_path="hide_render", frame=asf)
    obj.keyframe_insert(data_path="hide_viewport", frame=asf)
    shadow.keyframe_insert(data_path="hide_render", frame=asf)
    shadow.keyframe_insert(data_path="hide_viewport", frame=asf)

    b = obj.scale.copy()
    obj.scale = Vector((b.x * 1.08, b.y * 1.08, b.z * 1.08))
    shadow.scale = obj.scale.copy()
    obj.keyframe_insert(data_path="scale", frame=stf)
    shadow.keyframe_insert(data_path="scale", frame=stf)

    obj.scale = b; shadow.scale = b
    obj.keyframe_insert(data_path="scale", frame=stf + 2)
    shadow.keyframe_insert(data_path="scale", frame=stf + 2)

    # gentle hover hold (z offset)
    zoff = 0.02
    obj.location.z += zoff; shadow.location.z += zoff
    obj.keyframe_insert(data_path="location", frame=stf + 2)
    shadow.keyframe_insert(data_path="location", frame=stf + 2)
    obj.location.z -= zoff; shadow.location.z -= zoff
    obj.keyframe_insert(data_path="location", frame=enf)
    shadow.keyframe_insert(data_path="location", frame=enf)

    # exit scatter/shrink
    obj.scale = Vector((0.5, 0.5, 0.5)); shadow.scale = obj.scale.copy()
    obj.keyframe_insert(data_path="scale", frame=enf + 1)
    shadow.keyframe_insert(data_path="scale", frame=enf + 1)
    obj.scale = Vector((0, 0, 0)); shadow.scale = Vector((0, 0, 0))
    obj.keyframe_insert(data_path="scale", frame=exf)
    shadow.keyframe_insert(data_path="scale", frame=exf)
    obj.hide_render = True; obj.hide_viewport = True
    shadow.hide_render = True; shadow.hide_viewport = True
    obj.keyframe_insert(data_path="hide_render", frame=exf)
    obj.keyframe_insert(data_path="hide_viewport", frame=exf)
    shadow.keyframe_insert(data_path="hide_render", frame=exf)
    shadow.keyframe_insert(data_path="hide_viewport", frame=exf)


def setup_render(scene, mode):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = config.FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = config.TOTAL_FRAMES
    if mode == "SYNC_TEST":
        scene.render.resolution_x = config.SYNC_TEST_W
        scene.render.resolution_y = config.SYNC_TEST_H
    else:
        scene.render.resolution_x = config.WIDTH
        scene.render.resolution_y = config.HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = True
    try:
        scene.eevee.use_motion_blur = True
        scene.eevee.motion_blur_shutter = 0.5
    except Exception:
        pass
    # compositor glare/glow minimal
    scene.use_nodes = True
    nt = scene.node_tree
    try:
        for n in list(nt.nodes):
            if n.type in ("COMPOSITER", "VIEWER"):
                continue
            nt.nodes.remove(n)
    except Exception:
        pass
    # output ffmpeg h264 + aac
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.audio_codec = "AAC"
    scene.render.ffmpeg.audio_bitrate = 192
    scene.render.filepath = config.OUTPUT_MP4


def add_audio_vse(scene):
    seq = scene.sequence_editor
    if seq is None:
        seq = scene.sequence_editor_create()
    seq.sequences.new_sound("song", config.AUDIO_PATH, channel=1, frame_start=1)


def render_proof(scene, cam, phrase, path):
    scene.frame_set(phrase["mid_frame"])
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[PROOF] rendered {path} at frame {phrase['mid_frame']}")


def main():
    mode = config.MODE
    config.ensure_dirs()
    # Load pre-built timeline (built by sync_engine.py with whisper + RMS);
    # do NOT re-transcribe inside Blender (no whisper/ffmpeg in Blender's python).
    if os.path.exists(config.SYNCED_TIMELINE_JSON):
        timeline = json.load(open(config.SYNCED_TIMELINE_JSON, encoding="utf-8"))
        print(f"[TIMELINE] loaded {len(timeline['phrases'])} phrases from JSON")
    else:
        timeline = sync_engine.build_timeline()
    phrases = timeline["phrases"]
    font_path = config.resolve_font()
    print(f"[FONT] {font_path}")

    clear_scene()
    scene = bpy.context.scene
    cam = camera_rig.setup_camera(scene, config.WIDTH, config.HEIGHT, focal_mm=45.0)

    scenes.build_world(scene)
    scenes.build_set()
    boy, girl = scenes.build_characters()
    animate_characters(boy, girl, 1, config.TOTAL_FRAMES)

    created = []
    for p in phrases:
        main_obj, shadow = build_phrase_objs(p, font_path, cam, scene)
        # initial placement at mid_frame
        place_camera_locked(main_obj, cam, scene, p["mid_frame"])
        shadow.location = main_obj.location.copy()
        shadow.location.z += 0.06
        shadow.scale = main_obj.scale.copy()
        # fit horizontal span & screen check
        min_x, max_x, min_y, max_y, min_z, sc = camera_rig.fit_phrase_to_frame(
            main_obj, cam, scene, p["mid_frame"], p["text"])
        shadow.scale = main_obj.scale.copy()
        camera_rig.assert_on_screen(p["id"], p["text"], min_x, max_x, min_y,
                                    max_y, min_z, p["mid_frame"])
        keyframe_phrase(main_obj, shadow, p, cam, scene)
        created.append((main_obj, shadow, p))

    # RULE 5 audit
    assert len(created) == len(phrases) and len(created) > 0, "Lyric count mismatch!"
    print("\n=== LYRIC AUDIT ===")
    print(f"{'#':>3} {'Text':<26} {'Start-End':<12} {'Screen X':<16} {'Screen Y':<16} Status")
    for main_obj, shadow, p in created:
        scene.frame_set(p["mid_frame"])
        min_x, max_x, min_y, max_y, min_z = camera_rig.project_bbox(
            main_obj, cam, scene, p["mid_frame"])
        print(f"{p['id']:>3} {p['text'][:24]:<26} "
              f"{p['start_frame']}-{p['end_frame']:<9} "
              f"[{min_x:.2f},{max_x:.2f}]     [{min_y:.2f},{max_y:.2f}]     VISIBLE")
    render_proof(scene, cam, phrases[0], config.PROOF_FRAME_PNG)

    # VSE audio
    add_audio_vse(scene)

    setup_render(scene, mode)
    print(f"\n[RENDER] mode={mode} frames 1-{config.TOTAL_FRAMES} -> {config.OUTPUT_MP4}")
    bpy.ops.render.render(animation=True)
    print("[DONE] render complete")


if __name__ == "__main__":
    main()
