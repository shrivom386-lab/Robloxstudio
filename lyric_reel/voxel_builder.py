# =============================================================================
# voxel_builder.py  —  Bulletproof 3D voxel text engine (native Blender, RULE 3)
# FONT curves -> mesh -> extrude 0.08m -> REMESH(mode='BLOCKS', octree_depth=6/7)
# + dark drop-shadow backing layer for 100% legibility.
# =============================================================================
import bpy
import mathutils
import os
import config


def _resolve_font():
    p = config.resolve_font()
    if not p or not __import__("os").path.exists(p):
        raise FileNotFoundError(f"Font not found: {p}")
    return p


def _load_font(font_path):
    # Strict: no silent fallback. Raise if Blender cannot load it.
    try:
        font = bpy.data.fonts.load(font_path)
    except Exception as e:
        raise RuntimeError(f"Blender failed to load font '{font_path}': {e}")
    if font is None:
        raise RuntimeError(f"Blender returned None for font '{font_path}'")
    return font


def _apply_remesh(obj, depth=config.VOXEL_REMESH_DEPTH):
    mod = obj.modifiers.new(name="VoxelRemesh", type="REMESH")
    mod.mode = "BLOCKS"
    mod.octree_depth = depth
    mod.scale = 1.0
    mod.use_remove_disconnected = False
    return mod


def build_voxel_text(text, font_path=None, name="LyricText"):
    """Build a single 3D voxel-text object (mesh) from `text`.
    Supports '\n' for wrapped lines. Returns (main_obj, shadow_obj).
    Raises on any font/text failure — never silently skips."""
    import os
    if font_path is None:
        font_path = _resolve_font()
    if not text or not text.strip():
        raise ValueError("build_voxel_text called with empty text")

    # --- create FONT curve -------------------------------------------------
    curve = bpy.data.curves.new(name + "_Curve", type="FONT")
    curve.body = text
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = config.VOXEL_EXTRUDE
    curve.bevel_depth = 0.0
    curve.bevel_resolution = 0
    curve.size = 1.0  # will be scaled after measuring bbox
    font = _load_font(font_path)
    curve.font = font

    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)

    # --- convert curve -> mesh --------------------------------------------
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    try:
        bpy.ops.object.convert(target="MESH")
    except Exception as e:
        raise RuntimeError(f"Failed to convert text curve to mesh: {e}")

    # --- remesh to crisp voxel blocks --------------------------------------
    _apply_remesh(obj, config.VOXEL_REMESH_DEPTH)
    try:
        bpy.ops.object.modifier_apply(modifier="VoxelRemesh")
    except Exception as e:
        raise RuntimeError(f"Failed to apply voxel remesh: {e}")

    obj.name = name
    return obj


def build_shadow_backing(main_obj, name="LyricShadow"):
    """Thicker dark drop-shadow/backing mesh slightly behind & below main text."""
    shadow = main_obj.copy()
    shadow.data = main_obj.data.copy()
    shadow.name = name
    bpy.context.collection.objects.link(shadow)
    # offset slightly behind (camera is looking down -Z; local +Z goes away from camera)
    # and a touch down for a drop-shadow feel
    shadow.location = (main_obj.location[0], main_obj.location[1],
                       main_obj.location[2] + 0.06)
    shadow.scale = (main_obj.scale[0] * 1.06, main_obj.scale[1] * 1.06,
                    main_obj.scale[2])
    from materials import shadow_material
    mat = shadow_material(name + "_Mat")
    if shadow.data.materials:
        shadow.data.materials[0] = mat
    else:
        shadow.data.materials.append(mat)
    return shadow


def center_origin_to_bbox(obj):
    """Re-center object origin to its bounding-box center so scaling is symmetrical."""
    mw = obj.matrix_world
    coords = [mw @ v.co for v in obj.data.vertices]
    if not coords:
        return
    xs = [c[0] for c in coords]; ys = [c[1] for c in coords]; zs = [c[2] for c in coords]
    center = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2)
    # shift mesh vertices opposite so world position unchanged but origin moves to center
    delta = mathutils.Vector(center)
    for v in obj.data.vertices:
        v.co -= delta
    obj.matrix_world = mw
    obj.location = (obj.location[0] + center[0], obj.location[1] + center[1],
                    obj.location[2] + center[2])


import mathutils  # noqa: E402
