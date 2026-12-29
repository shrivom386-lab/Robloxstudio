# =============================================================================
# voxel_builder.py  —  Chunky 0.5m beveled voxel set pieces
# =============================================================================
# Dual-tone cool sky + warm glowing lanterns/diyas. EEVEE Next ready.
# =============================================================================

import bpy
import math

from config import BLOCK
from materials import (
    voxel_sky_material, voxel_grass_material, voxel_wood_material,
    voxel_lantern_material, apply_material, _hex_rgba,
)


def _cube(name, size, location, material=None, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.rotation_euler = rotation
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        apply_material(obj, material)
    bevel = obj.modifiers.new(name="VoxelBevel", type="BEVEL")
    bevel.width = 0.05
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    return obj


def _link_to_collection(obj, collection):
    """Link obj to collection, unlinking from any others first."""
    # Unlink from all current collections
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    collection.objects.link(obj)


def build_world(collection_name="MinecraftWorld"):
    """Build the base Minecraft-style world: sky dome + grass ground."""
    world = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(world)

    # Sky dome (cool sky, dual-tone)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=40, location=(0, 0, 0))
    sky = bpy.context.active_object
    sky.name = "VoxelSky"
    sky.scale = (1, 1, 0.5)
    bpy.context.view_layer.objects.active = sky
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    apply_material(sky, voxel_sky_material("SkyMat"))
    _link_to_collection(sky, world)

    # Grass ground plane (voxel chunks)
    ground = _cube("VoxelGround", (80, 80, 1), (0, 0, -0.5),
                   material=voxel_grass_material("GrassMat"))
    _link_to_collection(ground, world)
    return world


def add_voxel_tree(world, location=(0, 0, 0), height=6):
    """Chunky voxel tree: wood trunk + leaf block."""
    trunk = _cube("TreeTrunk", (BLOCK, BLOCK, height),
                  (location[0], location[1], height / 2),
                  material=voxel_wood_material("WoodMat"))
    leaves = _cube("TreeLeaves", (BLOCK * 2.5, BLOCK * 2.5, BLOCK * 2.5),
                   (location[0], location[1], height + BLOCK * 1.25),
                   material=voxel_grass_material("LeafMat"))
    _link_to_collection(trunk, world)
    _link_to_collection(leaves, world)
    return trunk, leaves


def add_lantern(world, location=(0, 0, 0)):
    """Warm glowing lantern/diya (Emissive strength 4)."""
    body = _cube("Lantern", (BLOCK * 0.6, BLOCK * 0.6, BLOCK * 0.9),
                 location, material=voxel_lantern_material("LanternMat"))
    flame = _cube("LanternFlame", (BLOCK * 0.3, BLOCK * 0.3, BLOCK * 0.4),
                  (location[0], location[1], location[2] + BLOCK * 0.65),
                  material=voxel_lantern_material("FlameMat"))
    _link_to_collection(body, world)
    _link_to_collection(flame, world)
    return body, flame


def add_mini_planet_orbit(world, center=(0, 0, 0), radius=8):
    """Mini-planet orbit: ring of voxels around a center (14-18mm wide shots)."""
    objs = []
    count = 16
    for i in range(count):
        ang = (i / count) * 2 * math.pi
        x = center[0] + radius * math.cos(ang)
        y = center[1] + radius * math.sin(ang)
        z = center[2] + 2
        block = _cube(f"PlanetVoxel_{i:02d}", (BLOCK, BLOCK, BLOCK),
                      (x, y, z), material=voxel_wood_material("PlanetMat"))
        _link_to_collection(block, world)
        objs.append(block)
    return objs


def add_diya(world, location=(0, 0, 0)):
    """Small diya (oil lamp) for warm glow."""
    base = _cube("DiyaBase", (BLOCK * 0.5, BLOCK * 0.5, BLOCK * 0.2),
                 (location[0], location[1], location[2] + BLOCK * 0.1),
                 material=voxel_wood_material("DiyaMat"))
    oil = _cube("DiyaOil", (BLOCK * 0.4, BLOCK * 0.4, BLOCK * 0.15),
                (location[0], location[1], location[2] + BLOCK * 0.27),
                material=voxel_lantern_material("DiyaOilMat"))
    wick = _cube("DiyaWick", (BLOCK * 0.08, BLOCK * 0.08, BLOCK * 0.15),
                 (location[0], location[1], location[2] + BLOCK * 0.4),
                 material=voxel_lantern_material("DiyaWickMat"))
    for o in (base, oil, wick):
        _link_to_collection(o, world)
    return base, oil, wick
