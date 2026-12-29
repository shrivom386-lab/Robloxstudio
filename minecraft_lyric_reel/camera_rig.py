# =============================================================================
# camera_rig.py  —  One-take camera rig (vertical 9:16 Reels)
# =============================================================================
# Camera: 38–50mm for close-ups, 14–18mm for mini-planet orbits.
# Locked one-take camera that lyrics parent to for camera-locked framing.
# =============================================================================

import bpy
import math

from config import RESOLUTION_X, RESOLUTION_Y, FPS


def setup_render_settings(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = RESOLUTION_X
    scene.render.resolution_y = RESOLUTION_Y
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.save_output = True
    scene.render.use_file_extension = True
    # Disable motion blur and advanced EEVEE features to avoid OpenGL crashes
    try:
        scene.eevee.use_motion_blur = False
        scene.eevee.use_ssr = False
        scene.eevee.use_ssr_refraction = False
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "Standard"
    except Exception:
        pass


def create_camera(name="LyricCam", location=(0, -12, 6), rotation=(math.radians(70), 0, 0)):
    bpy.ops.object.camera_add(location=location, rotation=rotation)
    cam = bpy.context.active_object
    cam.name = name
    cam.data.type = "PERSP"
    cam.data.lens = 38  # close-up default
    cam.data.sensor_width = 36
    cam.data.sensor_height = 36
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 3.4
    cam.data.dof.aperture_fstop = 2.8
    return cam


def set_focal_length(camera, mm):
    camera.data.lens = mm


def compose_vertical(camera):
    """Ensure camera fits vertical 9:16 frame (sensor already square-ish)."""
    camera.data.sensor_width = 36
    camera.data.sensor_height = 20  # tall portrait sensor feel
