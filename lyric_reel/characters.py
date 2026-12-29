# =============================================================================
# characters.py  —  Immutable rigged Minecraft-style characters (built ONCE)
# Hero_Boy & Hero_Girl per CHARACTER_BIBLE. Blocky cubes, parented to a root,
# blocky faces (emissive pixels), optional idle bob. scenes.py only reposes.
# =============================================================================
import bpy
from mathutils import Vector
from materials import character_skin_material, new_material
import config


def _cube(name, size=1.0, location=(0, 0, 0), material=None):
    bpy.ops.mesh.primitive_cube_add(size=size, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = Vector((size, size, size))
    obj.location = Vector(location)
    if material:
        if obj.data.materials:
            obj.data.materials[0] = material
        else:
            obj.data.materials.append(material)
    return obj


def _voxel(name, sx, sy, sz, location, material):
    """A rectangular voxel block."""
    obj = _cube(name, size=1.0, location=location, material=material)
    obj.scale = Vector((sx, sy, sz))
    return obj


def _pixel_face(parent, name, color_hex, sx, sy, sz, location, strength=2.0):
    mat = new_material(name + "_Mat", base_color=color_hex, emissive=True,
                       strength=strength, roughness=0.0, metallic=0.0)
    return _voxel(name, sx, sy, sz, location, mat)


def build_hero_boy(root_name="Hero_Boy"):
    b = config.CHARACTER_BIBLE["Hero_Boy"]
    root = bpy.data.objects.new(root_name, None)
    bpy.context.collection.objects.link(root)
    root.location = Vector((0, 0, 0))
    parts = []

    skin = character_skin_material("BoySkin", b["skin"])
    hair = new_material("BoyHair", base_color=b["hair"], emissive=False)
    glasses = new_material("BoyGlasses", base_color=b["glasses"], emissive=False)
    kurta = character_skin_material("BoyKurta", b["kurta"])
    stole = character_skin_material("BoyStole", b["stole"])
    pajama = character_skin_material("BoyPajama", b["pajama"])
    shoes = character_skin_material("BoyShoes", b["shoes"])

    S = 0.5  # voxel unit scale
    # Head 8x8x8 -> 4x4x4 at S=0.5
    head = _voxel("BoyHead", 4*S, 4*S, 4*S, (0, 0, 2.2*S), skin)
    hair_top = _voxel("BoyHair", 4.1*S, 4.1*S, 1.2*S, (0, 0, 2.9*S), hair)
    # glasses (thin band across eyes)
    gl = _voxel("BoyGlasses", 4.2*S, 0.25*S, 1.0*S, (0, -2.05*S, 2.2*S), glasses)
    # eyes (pixel)
    eye_l = _pixel_face(root, "BoyEyeL", "#FFFFFF", 0.35*S, 0.3*S, 0.1*S,
                        (-0.9*S, -2.1*S, 2.25*S))
    eye_r = _pixel_face(root, "BoyEyeR", "#FFFFFF", 0.35*S, 0.3*S, 0.1*S,
                        (0.9*S, -2.1*S, 2.25*S))
    pupil_l = _pixel_face(root, "BoyPupilL", "#111111", 0.18*S, 0.18*S, 0.11*S,
                          (-0.9*S, -2.14*S, 2.25*S))
    pupil_r = _pixel_face(root, "BoyPupilR", "#111111", 0.18*S, 0.18*S, 0.11*S,
                          (0.9*S, -2.14*S, 2.25*S))

    # Torso 8x12x4 -> 4x6x2
    torso = _voxel("BoyTorso", 4*S, 2*S, 6*S, (0, 0, 0.9*S), kurta)
    # stole draped
    stole_o = _voxel("BoyStole", 4.4*S, 0.35*S, 6.2*S, (0, -1.15*S, 0.9*S), stole)
    # arms (2-segment bendable)
    arm_l = _voxel("BoyArmL", 0.9*S, 0.9*S, 3*S, (-2.4*S, 0, 0.9*S), skin)
    arm_r = _voxel("BoyArmR", 0.9*S, 0.9*S, 3*S, (2.4*S, 0, 0.9*S), skin)
    # legs
    leg_l = _voxel("BoyLegL", 1.4*S, 1.4*S, 4*S, (-0.9*S, 0, -1.6*S), pajama)
    leg_r = _voxel("BoyLegR", 1.4*S, 1.4*S, 4*S, (0.9*S, 0, -1.6*S), pajama)
    sh_l = _voxel("BoyShoeL", 1.6*S, 1.6*S, 0.7*S, (-0.9*S, 0, -3.7*S), shoes)
    sh_r = _voxel("BoyShoeR", 1.6*S, 1.6*S, 0.7*S, (0.9*S, 0, -3.7*S), shoes)

    for p in [head, hair_top, gl, eye_l, eye_r, pupil_l, pupil_r,
              torso, stole_o, arm_l, arm_r, leg_l, leg_r, sh_l, sh_r]:
        p.parent = root
        parts.append(p)

    return root, parts


def build_hero_girl(root_name="Hero_Girl"):
    g = config.CHARACTER_BIBLE["Hero_Girl"]
    root = bpy.data.objects.new(root_name, None)
    bpy.context.collection.objects.link(root)
    root.location = Vector((0, 0, 0))
    parts = []

    skin = character_skin_material("GirlSkin", g["skin"])
    hair = new_material("GirlHair", base_color=g["hair"], emissive=False)
    saree = character_skin_material("GirlSaree", g["saree"])
    pallu = character_skin_material("GirlPallu", g["pallu_hem"])
    bangles = character_skin_material("GirlBangles", g["bangles"])
    bindi = character_skin_material("GirlBindi", g["flower_clip"])

    S = 0.5
    head = _voxel("GirlHead", 4*S, 4*S, 4*S, (0, 0, 2.2*S), skin)
    hair_top = _voxel("GirlHair", 4.1*S, 4.1*S, 1.2*S, (0, 0, 2.9*S), hair)
    bindi_o = _voxel("GirlBindi", 0.7*S, 0.25*S, 0.3*S, (0, -2.1*S, 2.45*S), bindi)
    eye_l = _pixel_face(root, "GirlEyeL", "#FFFFFF", 0.35*S, 0.3*S, 0.1*S,
                        (-0.9*S, -2.1*S, 2.25*S))
    eye_r = _pixel_face(root, "GirlEyeR", "#FFFFFF", 0.35*S, 0.3*S, 0.1*S,
                        (0.9*S, -2.1*S, 2.25*S))
    pupil_l = _pixel_face(root, "GirlPupilL", "#111111", 0.18*S, 0.18*S, 0.11*S,
                          (-0.9*S, -2.14*S, 2.25*S))
    pupil_r = _pixel_face(root, "GirlPupilR", "#111111", 0.18*S, 0.18*S, 0.11*S,
                          (0.9*S, -2.14*S, 2.25*S))

    # saree torso + flared skirt (stepped)
    torso = _voxel("GirlTorso", 4*S, 2*S, 5*S, (0, 0, 1.0*S), saree)
    skirt = _voxel("GirlSkirt", 4.6*S, 0.4*S, 3.2*S, (0, 0, -1.0*S), saree)
    hem = _voxel("GirlHem", 4.9*S, 0.3*S, 0.6*S, (0, 0, -2.7*S), pallu)
    arm_l = _voxel("GirlArmL", 0.9*S, 0.9*S, 2.8*S, (-2.5*S, 0, 1.1*S), skin)
    arm_r = _voxel("GirlArmR", 0.9*S, 0.9*S, 2.8*S, (2.5*S, 0, 1.1*S), skin)
    bang_l = _voxel("GirlBangleL", 1.0*S, 0.2*S, 0.2*S, (-2.6*S, 0, -0.4*S), bangles)
    bang_r = _voxel("GirlBangleR", 1.0*S, 0.2*S, 0.2*S, (2.6*S, 0, -0.4*S), bangles)
    leg_l = _voxel("GirlLegL", 1.3*S, 1.3*S, 3.4*S, (-0.8*S, 0, -2.9*S), saree)
    leg_r = _voxel("GirlLegR", 1.3*S, 1.3*S, 3.4*S, (0.8*S, 0, -2.9*S), saree)

    for p in [head, hair_top, bindi_o, eye_l, eye_r, pupil_l, pupil_r,
              torso, skirt, hem, arm_l, arm_r, bang_l, bang_r, leg_l, leg_r]:
        p.parent = root
        parts.append(p)

    return root, parts


def set_character_visible(root, visible):
    for p in root.children:
        p.hide_viewport = not visible
        p.hide_render = not visible
    root.hide_viewport = not visible
    root.hide_render = not visible


def idle_bob(root, start_frame, end_frame, amplitude=0.06, speed=4.0):
    """Gentle floating hover for the character root."""
    root.location = Vector((0, 0, 0))
    root.keyframe_insert(data_path="location", frame=start_frame)
    mid = (start_frame + end_frame) // 2
    root.location.z += amplitude
    root.keyframe_insert(data_path="location", frame=mid)
    root.location.z = 0
    root.keyframe_insert(data_path="location", frame=end_frame)
