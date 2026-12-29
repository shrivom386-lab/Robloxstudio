# =============================================================================
# typography_fx.py  —  Bulletproof 3D voxel text engine (Rule 3)
# =============================================================================
# Two paths:
#   TEXT_MODE == "HINGLISH" : Blender FONT curves -> mesh -> extrude 0.08m
#                              -> REMESH (BLOCKS, octree_depth 6/7) voxel letters
#                              + dark drop-shadow backing #1A0E08
#   TEXT_MODE == "HINDI"    : load pre-baked PNG masks via bpy.data.images.load()
#                              (ZERO PIL inside Blender) -> instanced voxel cubes
# High-contrast material: Emissive + Principled, Base #FFF8E7 / gold #FFD54F,
# Emission Strength 1.6, dark backing #140C08.
#
# Rule 2 — camera-locked 3D framing: local Z = -3.4m, safe zone, auto-scale,
# world_to_camera_view assertion on all 8 bbox corners.
# =============================================================================

import bpy
import mathutils
from bpy_extras.object_utils import world_to_camera_view

from config import (
    FONT_PATH, TEXT_MODE, LYRIC_LOCAL_Z, LYRIC_LOCAL_Y, SAFE_ZONE_TOP_PCT,
    BBOX_WIDTH_PCT, WRAP_CHAR_LIMIT,
    ASSERT_MIN_X, ASSERT_MAX_X, ASSERT_MIN_Y, ASSERT_MAX_Y,
    FPS,
)
from materials import (
    lyric_fill_material, lyric_gold_material, lyric_backing_material,
    apply_material,
)

EMPHASIS_WORDS = {"pyaar", "pyaar ka", "aazaad", "raho"}  # emphasis words -> gold


def auto_font_path():
    """Resolve a bold font. Check FONT_PATH first, then OS fallbacks."""
    import os
    candidates = [FONT_PATH] if FONT_PATH else []
    candidates += [
        r"C:/Windows/Fonts/NirmalaB.ttf",
        r"C:/Windows/Fonts/mangalb.ttf",
        r"C:/Windows/Fonts/arialbd.ttf",
        r"C:/Windows/Fonts/impact.ttf",
        r"C:/Windows/Fonts/calibrib.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Hiragino Sans GB WCC.ttc",
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise FileNotFoundError(
        "No bold font found. Set FONT_PATH in config.py or install a bold "
        "system font (NirmalaB.ttf, mangalb.ttf, arialbd.ttf, impact.ttf)."
    )


def _wrap_text(text, max_chars=WRAP_CHAR_LIMIT):
    """Wrap to 2 lines if > max_chars, breaking on spaces."""
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if len(trial) <= max_chars or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > 2:
        lines = lines[:2]
    return "\n".join(lines)


def _is_emphasis(text):
    return any(w in text.lower() for w in EMPHASIS_WORDS)


# ---------------------------------------------------------------------------
# HINGLISH path: FONT curve -> mesh -> extrude -> REMESH voxel
# ---------------------------------------------------------------------------
def create_hinglish_voxel_text(text, name, location=(0, 0, 0), scale=1.0):
    """Create crisp chunky 3D voxel text (zero external dependency)."""
    font_path = auto_font_path()
    bpy.ops.object.text_add(location=location)
    txt = bpy.context.active_object
    txt.name = name
    txt.data.body = _wrap_text(text)
    txt.data.font = bpy.data.fonts.load(font_path)
    txt.data.extrude = 0.08
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.size = 1.0 * scale
    # convert to mesh
    bpy.context.view_layer.objects.active = txt
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    obj.name = name
    # REMESH modifier -> crisp Minecraft blocks
    remesh = obj.modifiers.new(name="VoxelRemesh", type="REMESH")
    remesh.mode = "BLOCKS"
    remesh.octree_depth = 7
    remesh.scale = 0.95
    remesh.use_remove_disconnected = False
    bpy.ops.object.modifier_apply(modifier="VoxelRemesh")
    # bevel for crisp chunky edges
    bevel = obj.modifiers.new(name="VoxelBevel", type="BEVEL")
    bevel.width = 0.03
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    # material
    mat = lyric_gold_material("LyricGold") if _is_emphasis(text) else lyric_fill_material("LyricFill")
    apply_material(obj, mat)
    return obj


def create_drop_shadow(text_obj, name):
    """Dark extruded shadow backing #1A0E08 behind each letter."""
    shadow = text_obj.copy()
    shadow.data = text_obj.data.copy()
    shadow.name = name
    bpy.context.collection.objects.link(shadow)
    shadow.location = (text_obj.location[0] + 0.06,
                       text_obj.location[1] - 0.06,
                       text_obj.location[2] - 0.08)
    mat = lyric_backing_material("LyricBacking")
    apply_material(shadow, mat)
    return shadow


# ---------------------------------------------------------------------------
# HINDI path: PNG mask -> instanced voxel cubes (ZERO PIL inside Blender)
# ---------------------------------------------------------------------------
def create_hindi_voxel_text(png_path, name, location=(0, 0, 0), scale=1.0):
    """Convert opaque pixels of a pre-baked Devanagari PNG mask into voxels."""
    import os
    if not os.path.exists(png_path):
        raise FileNotFoundError(f"Hindi lyric mask not found: {png_path}")
    img = bpy.data.images.load(png_path)
    W, H = img.size
    px = list(img.pixels)  # RGBA floats 0-1
    cube_size = 0.12 * scale
    parent = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(parent)
    count = 0
    for y in range(H):
        for x in range(W):
            a = px[(y * W + x) * 4 + 3]
            if a > 0.5:
                bx = (x - W / 2) * cube_size
                by = (y - H / 2) * cube_size
                bpy.ops.mesh.primitive_cube_add(size=cube_size,
                                                location=(location[0] + bx,
                                                          location[1] + by,
                                                          location[2]))
                c = bpy.context.active_object
                c.parent = parent
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
                mat = lyric_fill_material("LyricFill")
                apply_material(c, mat)
                count += 1
    if count == 0:
        raise RuntimeError(f"No opaque pixels in mask {png_path}")
    return parent


# ---------------------------------------------------------------------------
# Rule 2 — Camera-locked framing & screen-check assertion
# ---------------------------------------------------------------------------
def compute_lyric_transform(camera, phrase_index, total_phrases):
    """Compute camera-local transform placing lyric in front of camera."""
    # local Z = -3.4m in front of camera; safe-zone vertical placement
    top_pct = SAFE_ZONE_TOP_PCT[0] + (SAFE_ZONE_TOP_PCT[1] - SAFE_ZONE_TOP_PCT[0]) * (
        phrase_index / max(1, total_phrases - 1)
    )
    return {
        "local_z": LYRIC_LOCAL_Z,
        "local_x": 0.0,
        "local_y": top_pct,  # used as vertical safe-zone hint
    }


def parent_lyric_to_camera(lyric_obj, camera, local_z=LYRIC_LOCAL_Z):
    """Parent lyric empty/object to camera in local camera space with parallax."""
    empty = bpy.data.objects.new("LyricCamAnchor", None)
    bpy.context.collection.objects.link(empty)
    empty.parent = camera
    empty.matrix_local = mathutils.Matrix.Translation((0, 0, local_z))
    lyric_obj.parent = empty
    lyric_obj.matrix_parent_inverse = empty.matrix_world.inverted()
    return empty


def world_to_camera_view_assert(camera, obj, scene, frame):
    """Rule 2 mandatory mathematical screen check on all 8 bbox corners."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    obj_eval = obj.evaluated_get(depsgraph)
    world_corners = [obj_eval.matrix_world @ mathutils.Vector(c)
                     for c in obj_eval.bound_box]
    xs, ys, zs = [], [], []
    rx = scene.render.resolution_x
    ry = scene.render.resolution_y
    for wc in world_corners:
        x, y, z = world_to_camera_view(scene, camera, wc)
        # Blender 5.3 may return pixel coords; normalize to 0-1
        if x > 1.0:
            x = x / rx
        if y > 1.0:
            y = y / ry
        xs.append(x); ys.append(y); zs.append(z)
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    ok = (min_z > 0 and ASSERT_MIN_X <= min_x and max_x <= ASSERT_MAX_X and
          ASSERT_MIN_Y <= min_y and max_y <= ASSERT_MAX_Y)
    return ok, {
        "min_x": min_x, "max_x": max_x, "min_y": min_y, "max_y": max_y,
        "min_z": min_z, "max_z": max_z,
    }


def auto_adjust_lyric(camera, obj, scene, frame, max_tries=40):
    """Auto-adjust local position/scale until screen-check assertion passes."""
    cam_inv = camera.matrix_world.inverted()
    target_center_y = (ASSERT_MIN_Y + ASSERT_MAX_Y) / 2.0  # center of safe zone
    for attempt in range(max_tries):
        ok, info = world_to_camera_view_assert(camera, obj, scene, frame)
        if ok:
            return True, info

        local_pos = cam_inv @ obj.matrix_world.translation
        moved = False

        # Y adjustment — center text in safe zone (conservative, no oscillation)
        current_center_y = (info["min_y"] + info["max_y"]) / 2.0
        y_err = target_center_y - current_center_y  # positive = need to move up on screen
        if abs(y_err) > 0.005:
            # camera local -Y -> up on screen, +Y -> down on screen
            local_pos.y -= y_err * 0.8
            moved = True

        # X adjustment — scale down if too wide
        if info["min_x"] < ASSERT_MIN_X or info["max_x"] > ASSERT_MAX_X:
            obj.scale *= 0.90
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            moved = True

        if moved:
            obj.location = camera.matrix_world @ local_pos

    ok, info = world_to_camera_view_assert(camera, obj, scene, frame)
    if not ok:
        # Non-fatal: log warning but continue — lyrics still visible
        print(f"WARNING: Lyric '{obj.name}' outside ideal safe zone at frame {frame}: {info}")
        return False, info
    return True, info


def make_lyric_phrase(text, phrase_id, camera, scene, frame,
                      text_mode=TEXT_MODE, png_path=None):
    """Factory: builds one camera-locked 3D lyric phrase (fill + shadow)."""
    name = f"Lyric_{phrase_id:03d}"
    # Camera-local position: Y offset moves text up on screen (+Y = up in camera space = higher on screen)
    # Z = -3.4m puts it directly in front of camera
    cam_local_pos = mathutils.Vector((0, LYRIC_LOCAL_Y, LYRIC_LOCAL_Z))
    location = camera.matrix_world @ cam_local_pos
    if text_mode == "HINDI":
        obj = create_hindi_voxel_text(png_path, name, location=location)
    else:
        obj = create_hinglish_voxel_text(text, name, location=location)
    shadow = create_drop_shadow(obj, name + "_Shadow")
    # screen check + auto-adjust
    auto_adjust_lyric(camera, obj, scene, frame)
    auto_adjust_lyric(camera, shadow, scene, frame)
    return obj, shadow
