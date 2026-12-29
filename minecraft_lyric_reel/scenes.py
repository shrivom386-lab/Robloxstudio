# =============================================================================
# scenes.py  —  Lyric-driven Minecraft set pieces + hidden scene transitions
# =============================================================================
# Groups phrases into 4–6 musical couplets; every scene visualizes the lyrics
# in chunky 0.5m beveled voxel style. Scene switches aligned to exact boundary
# frames hidden behind a 0.35s whip-pan or portal dive.
# =============================================================================

import bpy
import math

from config import FPS
from voxel_builder import (build_world, add_voxel_tree, add_lantern,
                           add_mini_planet_orbit, add_diya)


COUPLET_FRAME_DURATION = 10  # frames per couplet segment placeholder


def group_into_couplets(phrases, n_scenes=5):
    """Split phrases into n_scenes musical couplets by phrase count."""
    n = len(phrases)
    if n == 0:
        return []
    per = max(1, n // n_scenes)
    scenes = []
    for i in range(0, n, per):
        chunk = phrases[i:i + per]
        scenes.append({
            "scene_index": len(scenes) + 1,
            "phrases": chunk,
            "start_frame": chunk[0]["assemble_start"],
            "end_frame": chunk[-1]["exit_end"],
        })
    return scenes


def build_scene_set(scene_index, world):
    """Build a lyric-driven set piece for a scene (visualizes the couplet)."""
    # clear prior set pieces (keep world ground/sky)
    for obj in list(world.objects):
        if obj.name not in ("VoxelSky", "VoxelGround"):
            world.objects.unlink(obj)
            bpy.data.objects.remove(obj, do_unlink=True)

    if scene_index == 1:
        # "panchhi se chhurakar" — birds freed: trees + open sky
        add_voxel_tree(world, location=(-6, 0, 0), height=6)
        add_voxel_tree(world, location=(6, 0, 0), height=7)
        for i in range(4):
            add_lantern(world, location=(-8 + i * 4, 6, 3))
    elif scene_index == 2:
        # "pinjra man bhaya" — cage/home: wood structure
        for i in range(3):
            add_voxel_tree(world, location=(-9 + i * 9, 0, 0), height=5)
        add_mini_planet_orbit(world, center=(0, 0, 0), radius=7)
    elif scene_index == 3:
        # "pyaar hua is pinjre se" — love in cage: warm diyas
        add_voxel_tree(world, location=(-4, 4, 0), height=5)
        add_voxel_tree(world, location=(4, 4, 0), height=5)
        add_diya(world, location=(-3, 0, 0))
        add_diya(world, location=(3, 0, 0))
        add_lantern(world, location=(0, 6, 3))
    elif scene_index == 4:
        # "aazaad raho" — freedom: open orbit + lanterns
        add_mini_planet_orbit(world, center=(0, 0, 0), radius=9)
        for i in range(6):
            add_lantern(world, location=(-10 + i * 3, 8, 4))
    else:
        # "kaise bhulaye pyaar tera" — longing: diyas + trees
        add_voxel_tree(world, location=(-5, 5, 0), height=6)
        add_diya(world, location=(-2, 0, 0))
        add_diya(world, location=(2, 0, 0))
        add_lantern(world, location=(0, 7, 3))
    return world


def whip_pan_transition(camera, from_frame, to_frame, duration_sec=0.35):
    """Animate a fast whip-pan camera rotation between scenes."""
    dur = int(duration_sec * FPS)
    mid = (from_frame + to_frame) // 2
    # rotate camera wildly then settle
    camera.rotation_euler = (0, 0, 0)
    camera.keyframe_insert(data_path="rotation_euler", frame=from_frame)
    camera.rotation_euler = (0.6, 0, 2.5)
    camera.keyframe_insert(data_path="rotation_euler", frame=mid)
    camera.rotation_euler = (0, 0, 0)
    camera.keyframe_insert(data_path="rotation_euler", frame=to_frame)
    return mid


def portal_dive_transition(camera, from_frame, to_frame, duration_sec=0.35):
    """Camera dives forward (portal) then re-emerges in next scene."""
    dur = int(duration_sec * FPS)
    mid = (from_frame + to_frame) // 2
    cam_z = camera.location.z
    camera.location.z = cam_z
    camera.keyframe_insert(data_path="location", frame=from_frame)
    camera.location.z = cam_z - 12
    camera.keyframe_insert(data_path="location", frame=mid)
    camera.location.z = cam_z
    camera.keyframe_insert(data_path="location", frame=to_frame)
    return mid
