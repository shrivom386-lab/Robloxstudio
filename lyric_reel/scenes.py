# =============================================================================
# scenes.py  —  Minecraft set + locked characters (built ONCE)
# =============================================================================
import bpy
from mathutils import Vector
from materials import new_material, apply, ground_material
from characters import build_hero_boy, build_hero_girl, idle_bob
import config


def build_world(scene):
    # Ground plane
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "Ground"
    apply(ground, ground_material("GroundMat"))

    # World background (cool sky)
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    h = config.SKY_COLOR.lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)) + (1.0,)
    bg.inputs[0].default_value = rgb
    bg.inputs[1].default_value = 1.2
    scene.world = world


def voxel_block(name, sx, sy, sz, location, material):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = Vector((sx, sy, sz))
    apply(obj, material)
    return obj


def build_set():
    """Simple voxel village / cage silhouette around the characters."""
    wall = new_material("Wall", base_color="#5D4037", emissive=False, roughness=0.9)
    lantern = new_material("Lantern", base_color="#FFD54F", emissive=True, strength=2.5)

    # house base
    voxel_block("HouseBase", 6, 0.4, 6, (0, 0, 0), wall)
    # walls
    voxel_block("WallL", 0.4, 6, 4, (-3, 0, 2), wall)
    voxel_block("WallR", 0.4, 6, 4, (3, 0, 2), wall)
    voxel_block("WallB", 6, 0.4, 4, (0, -3, 2), wall)
    voxel_block("WallF", 6, 0.4, 4, (0, 3, 2), wall)
    # roof
    voxel_block("Roof", 6.4, 0.4, 6.4, (0, 0, 4.2), wall)
    # cage bars (open)
    for i, x in enumerate((-1.2, -0.4, 0.4, 1.2)):
        voxel_block(f"Bar{i}", 0.2, 0.2, 3, (x, 2.1, 0.5 + i * 0.0), wall)
    # lanterns
    voxel_block("LanternL", 0.4, 0.4, 0.4, (-2.2, 2.2, 3.2), lantern)
    voxel_block("LanternR", 0.4, 0.4, 0.4, (2.2, 2.2, 3.2), lantern)


def build_characters():
    boy, boy_parts = build_hero_boy("Hero_Boy")
    girl, girl_parts = build_hero_girl("Hero_Girl")
    boy.location = Vector((-1.2, 0, 0))
    girl.location = Vector((1.2, 0, 0))
    return boy, girl


def animate_characters(boy, girl, start_frame, end_frame):
    idle_bob(boy, start_frame, end_frame)
    idle_bob(girl, start_frame, end_frame, amplitude=0.05, speed=5.0)
