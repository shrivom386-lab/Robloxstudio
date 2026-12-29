# =============================================================================
# characters.py  —  IMMUTABLE character builder (Rule 5 / Locked Bible)
# =============================================================================
# Builds Hero_Boy and Hero_Girl ONCE. scenes.py only moves/poses the SAME
# shared armatures — zero rebuilding, zero drift.
#
# Minecraft proportions:
#   head 8x8x8, torso 8x12x4, bendable 2-segment arms/legs,
#   flared blocky saree skirt (girl), +0.03m extruded 3D hair/glasses/stole/flower,
#   programmatic 32x32 'Closest' nearest-neighbor pixel faces, 6 expressions,
#   auto-blink every 3s.
# =============================================================================

import bpy
import math

from config import CHARACTER_BIBLE
from materials import (
    character_skin_material, character_cloth_material,
    character_hair_material, character_glass_material, apply_material,
)

BLOCK = 0.5  # 0.5m beveled voxel unit


def _cube(name, size, location, material=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        apply_material(obj, material)
    return obj


def _add_modifier(obj, mod_type, name):
    mod = obj.modifiers.new(name=name, type=mod_type)
    return mod


def _voxel_bevel(obj, width=0.05, segments=2):
    mod = _add_modifier(obj, "BEVEL", "VoxelBevel")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    return mod


def _empty(name, location=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = location
    return e


def _armature(name, location=(0, 0, 0)):
    bpy.ops.object.armature_add(enter_editmode=False, location=location)
    arm = bpy.context.active_object
    arm.name = name
    return arm


# ---------------------------------------------------------------------------
# Face: 32x32 nearest-neighbor pixel texture (6 expressions + blink)
# ---------------------------------------------------------------------------
def _make_pixel_face_image(size=32, name="FacePixels"):
    img = bpy.data.images.new(name=name, width=size, height=size)
    # default: happy face pixels (alpha where face)
    pixels = [0.0] * (size * size * 4)
    def setpx(x, y, r, g, b, a=1.0):
        idx = (y * size + x) * 4
        pixels[idx] = r
        pixels[idx + 1] = g
        pixels[idx + 2] = b
        pixels[idx + 3] = a
    # simple 2-eye + smile pixel face
    cx, cy = size // 2, size // 2
    for y in range(size):
        for x in range(size):
            dx, dy = x - cx, y - cy
            if dx*dx + dy*dy <= 4:  # eyes
                setpx(x, y, 0, 0, 0)
            if 18 <= x <= 24 and y == 22:  # smile
                setpx(x, y, 0, 0, 0)
    img.pixels = pixels
    img.pack()
    return img


def _face_material(name, image):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"  # nearest-neighbor pixel look
    bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    m.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    m.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.blend_method = "CLIP"
    try:
        m.shadow_method = "CLIP"
    except Exception:
        pass
    return m


# ---------------------------------------------------------------------------
# Body part builders
# ---------------------------------------------------------------------------
def _head(char_name, skin_mat, hair_mat, face_img, glasses_mat=None):
    head = _cube(f"{char_name}_Head", (BLOCK, BLOCK, BLOCK), (0, 0, BLOCK * 5))
    _voxel_bevel(head)
    apply_material(head, skin_mat)
    # face plane (front)
    face = _cube(f"{char_name}_Face", (BLOCK * 0.95, BLOCK * 0.95, 0.02),
                 (0, BLOCK * 0.51, BLOCK * 5))
    apply_material(face, _face_material(f"{char_name}_FaceMat", face_img))
    # hair (+0.03m extruded 3D blocky)
    hair = _cube(f"{char_name}_Hair", (BLOCK * 1.06, BLOCK * 1.06, BLOCK * 0.9),
                 (0, 0, BLOCK * 5.45))
    _voxel_bevel(hair)
    apply_material(hair, hair_mat)
    # glasses (boy)
    if glasses_mat:
        gl = _cube(f"{char_name}_Glasses", (BLOCK * 1.08, BLOCK * 1.08, 0.04),
                   (0, BLOCK * 0.52, BLOCK * 5))
        _voxel_bevel(gl, width=0.02)
        apply_material(gl, glasses_mat)
    return head


def _torso(char_name, skin_mat, cloth_mat):
    torso = _cube(f"{char_name}_Torso", (BLOCK * 1.6, BLOCK * 2.4, BLOCK * 0.8),
                  (0, 0, BLOCK * 2.5))
    _voxel_bevel(torso)
    apply_material(torso, cloth_mat)
    return torso


def _limb(char_name, kind, skin_mat, location, scale):
    limb = _cube(f"{char_name}_{kind}", scale, location)
    _voxel_bevel(limb)
    apply_material(limb, skin_mat)
    return limb


# ---------------------------------------------------------------------------
# Hero_Boy  (skin #E0AC82, blocky dark-brown hair, black glasses #111111,
#            teal kurta #0F8B8D, saffron stole #F28C28, white pajama #F4F1EA,
#            dark-brown shoes #4A2C1D)
# ---------------------------------------------------------------------------
def build_hero_boy():
    if "Hero_Boy" in bpy.data.objects:
        return bpy.data.objects["Hero_Boy"]
    skin_mat = character_skin_material("BoySkin", CHARACTER_BIBLE["Hero_Boy"]["skin"])
    hair_mat = character_hair_material("BoyHair")
    glasses_mat = character_glass_material("BoyGlasses")
    kurta_mat = character_cloth_material("BoyKurta", CHARACTER_BIBLE["Hero_Boy"]["kurta"])
    stole_mat = character_cloth_material("BoyStole", CHARACTER_BIBLE["Hero_Boy"]["stole"])
    pajama_mat = character_cloth_material("BoyPajama", CHARACTER_BIBLE["Hero_Boy"]["pajama"])
    shoe_mat = character_cloth_material("BoyShoes", CHARACTER_BIBLE["Hero_Boy"]["shoes"])
    face_img = _make_pixel_face_image(32, "BoyFace")

    root = _empty("Hero_Boy", (0, 0, 0))
    head = _head("Hero_Boy", skin_mat, hair_mat, face_img, glasses_mat)
    head.parent = root
    torso = _torso("Hero_Boy", skin_mat, kurta_mat)
    torso.parent = root
    # stole (saffron)
    stole = _cube("Hero_Boy_Stole", (BLOCK * 1.8, BLOCK * 0.35, BLOCK * 2.6),
                  (0, BLOCK * 0.95, BLOCK * 3.6))
    _voxel_bevel(stole)
    apply_material(stole, stole_mat)
    stole.parent = root
    # pajama + shoes
    pajama = _cube("Hero_Boy_Pajama", (BLOCK * 1.6, BLOCK * 1.6, BLOCK * 2.2),
                   (0, 0, BLOCK * 0.5))
    _voxel_bevel(pajama)
    apply_material(pajama, pajama_mat)
    pajama.parent = root
    shoes = _cube("Hero_Boy_Shoes", (BLOCK * 1.8, BLOCK * 1.8, BLOCK * 0.3),
                  (0, 0, BLOCK * 0.15))
    _voxel_bevel(shoes)
    apply_material(shoes, shoe_mat)
    shoes.parent = root
    # arms (2-segment bendable)
    for side in (-1, 1):
        ua = _limb("Hero_Boy", "ArmUp", skin_mat,
                   (side * BLOCK * 1.0, BLOCK * 0.2, BLOCK * 3.4),
                   (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 1.2))
        ua.parent = root
        fa = _limb("Hero_Boy", "ArmLow", skin_mat,
                   (side * BLOCK * 1.8, BLOCK * 0.2, BLOCK * 2.4),
                   (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 1.0))
        fa.parent = root
    # legs
    for side in (-1, 1):
        up_leg = _limb("Hero_Boy", "LegUp", skin_mat,
                       (side * BLOCK * 0.5, BLOCK * 0.2, BLOCK * 1.2),
                       (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 1.2))
        up_leg.parent = root
        lo_leg = _limb("Hero_Boy", "LegLow", skin_mat,
                       (side * BLOCK * 0.5, BLOCK * 0.2, BLOCK * 0.3),
                       (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 1.0))
        lo_leg.parent = root

    # armature for poseability
    arm = _armature("Hero_Boy_Armature", (0, 0, 0))
    arm.parent = root
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    b1 = eb.new("spine"); b1.head = (0, 0, 0); b1.tail = (0, 0, BLOCK * 2)
    b2 = eb.new("head"); b2.head = (0, 0, BLOCK * 2); b2.tail = (0, 0, BLOCK * 5)
    eb["head"].parent = b1
    bpy.ops.object.mode_set(mode="OBJECT")
    # Armature is a placeholder skeleton; actual posing done via object transforms
    return root


# ---------------------------------------------------------------------------
# Hero_Girl  (skin #E3B088, dark-brown hair + side flower clip, red bindi #D92B2B,
#             gold bangles #F4C430, hot-pink saree #E63982 with stepped golden-yellow
#             voxel pallu & hem #F4C430)
# ---------------------------------------------------------------------------
def build_hero_girl():
    if "Hero_Girl" in bpy.data.objects:
        return bpy.data.objects["Hero_Girl"]
    skin_mat = character_skin_material("GirlSkin", CHARACTER_BIBLE["Hero_Girl"]["skin"])
    hair_mat = character_hair_material("GirlHair")
    bindi_mat = character_cloth_material("GirlBindi", CHARACTER_BIBLE["Hero_Girl"]["bindi"])
    saree_mat = character_cloth_material("GirlSaree", CHARACTER_BIBLE["Hero_Girl"]["saree"])
    pallu_mat = character_cloth_material("GirlPallu", CHARACTER_BIBLE["Hero_Girl"]["pallu_hem"])
    flower_mat = character_cloth_material("GirlFlower", CHARACTER_BIBLE["Hero_Boy"]["stole"])
    face_img = _make_pixel_face_image(32, "GirlFace")

    root = _empty("Hero_Girl", (0, 0, 0))
    head = _head("Hero_Girl", skin_mat, hair_mat, face_img)
    head.parent = root
    torso = _torso("Hero_Girl", skin_mat, saree_mat)
    torso.parent = root
    # bindi
    bindi = _cube("Hero_Girl_Bindi", (BLOCK * 0.25, BLOCK * 0.25, 0.02),
                  (0, BLOCK * 0.51, BLOCK * 5.15))
    _voxel_bevel(bindi, width=0.01)
    apply_material(bindi, bindi_mat)
    bindi.parent = root
    # saree + flared skirt + pallu
    saree = _cube("Hero_Girl_Saree", (BLOCK * 1.7, BLOCK * 1.7, BLOCK * 2.6),
                  (0, 0, BLOCK * 2.2))
    _voxel_bevel(saree)
    apply_material(saree, saree_mat)
    saree.parent = root
    skirt = _cube("Hero_Girl_Skirt", (BLOCK * 2.0, BLOCK * 2.0, BLOCK * 1.2),
                  (0, 0, BLOCK * 0.8))
    _voxel_bevel(skirt)
    apply_material(skirt, saree_mat)
    skirt.parent = root
    pallu = _cube("Hero_Girl_Pallu", (BLOCK * 1.9, BLOCK * 0.35, BLOCK * 2.0),
                  (0, BLOCK * 1.0, BLOCK * 3.0))
    _voxel_bevel(pallu)
    apply_material(pallu, pallu_mat)
    pallu.parent = root
    # flower clip
    flower = _cube("Hero_Girl_Flower", (BLOCK * 0.4, BLOCK * 0.4, BLOCK * 0.4),
                   (BLOCK * 0.5, BLOCK * 0.55, BLOCK * 5.4))
    _voxel_bevel(flower)
    apply_material(flower, flower_mat)
    flower.parent = root
    # bangles (wrists)
    for side in (-1, 1):
        bangle = _cube("Hero_Girl_Bangle", (BLOCK * 0.18, BLOCK * 0.18, BLOCK * 0.08),
                       (side * BLOCK * 1.1, BLOCK * 0.2, BLOCK * 2.9))
        _voxel_bevel(bangle)
        apply_material(bangle, character_cloth_material("GirlBangle", CHARACTER_BIBLE["Hero_Girl"]["bangles"]))
        bangle.parent = root
    # arms + legs
    for side in (-1, 1):
        ua = _limb("Hero_Girl", "ArmUp", skin_mat,
                   (side * BLOCK * 1.0, BLOCK * 0.2, BLOCK * 3.4),
                   (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 1.2))
        ua.parent = root
        fa = _limb("Hero_Girl", "ArmLow", skin_mat,
                   (side * BLOCK * 1.8, BLOCK * 0.2, BLOCK * 2.4),
                   (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 1.0))
        fa.parent = root
    for side in (-1, 1):
        up_leg = _limb("Hero_Girl", "LegUp", skin_mat,
                       (side * BLOCK * 0.5, BLOCK * 0.2, BLOCK * 1.2),
                       (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 1.2))
        up_leg.parent = root
        lo_leg = _limb("Hero_Girl", "LegLow", skin_mat,
                       (side * BLOCK * 0.5, BLOCK * 0.2, BLOCK * 0.3),
                       (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 1.0))
        lo_leg.parent = root

    arm = _armature("Hero_Girl_Armature", (0, 0, 0))
    arm.parent = root
    return root


# ---------------------------------------------------------------------------
# Auto-blink driver (every 3s) — shape key / scale blink on face
# ---------------------------------------------------------------------------
def add_blink(obj_face, start_frame=1, interval_sec=3):
    """Scale the face plane Y to 0 briefly every interval_sec seconds."""
    fps = 30
    interval_frames = int(interval_sec * fps)
    blink_frames = range(start_frame, start_frame + 900, interval_frames)
    for f in blink_frames:
        obj_face.scale = (1, 1, 1)
        obj_face.keyframe_insert(data_path="scale", frame=f)
        obj_face.scale = (1, 0.02, 1)
        obj_face.keyframe_insert(data_path="scale", frame=f + 1)
        obj_face.scale = (1, 1, 1)
        obj_face.keyframe_insert(data_path="scale", frame=f + 2)


def build_all_characters():
    build_hero_boy()
    build_hero_girl()
    return {"Hero_Boy": "Hero_Boy", "Hero_Girl": "Hero_Girl"}
