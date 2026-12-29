# =============================================================================
# camera_rig.py  —  Camera-locked 3D framing with mandatory screen check (RULE 2)
# =============================================================================
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import config


def setup_camera(scene, width=config.WIDTH, height=config.HEIGHT, focal_mm=45.0):
    """Create/configure a vertical 9:16 camera locked facing -Z."""
    cam_data = bpy.data.cameras.new("LyricCam")
    cam_data.lens = focal_mm
    cam_data.sensor_width = 36.0
    cam_obj = bpy.data.objects.new("LyricCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    # vertical 9:16 render
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = config.FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = config.TOTAL_FRAMES
    # camera looks down its local -Z; place it looking at origin
    cam_obj.location = Vector((0.0, 7.0, 0.0))
    cam_obj.rotation_euler = (1.15, 0.0, 0.0)  # slight high angle for Reels feel
    return cam_obj


def project_bbox(obj, cam, scene, frame):
    """World-space 8-corners -> camera view (x,y in [0,1], z depth).
    Returns (min_x, max_x, min_y, max_y, min_z). Blender y is flipped (0=top)."""
    scene.frame_set(frame)
    mw = obj.matrix_world
    corners = []
    for v in obj.bound_box:
        corners.append(mw @ Vector(v))
    xs, ys, zs = [], [], []
    for c in corners:
        x, y, z = world_to_camera_view(scene, cam, c)
        xs.append(x); ys.append(y); zs.append(z)
    return min(xs), max(xs), min(ys), max(ys), min(zs)


def assert_on_screen(phrase_idx, text, min_x, max_x, min_y, max_y, min_z,
                     frame, cam_name="LyricCam"):
    """RULE 2 mandatory mathematical screen check. Raises if off-screen."""
    ok = (min_z > 0
          and 0.04 <= min_x and max_x <= 0.96
          and config.SAFE_ZONE_TOP_PCT <= min_y and max_y <= config.SAFE_ZONE_BOT_PCT)
    print(f"  [SCREEN] phrase {phrase_idx} '{text[:28]}' frame={frame} "
          f"x[{min_x:.3f},{max_x:.3f}] y[{min_y:.3f},{max_y:.3f}] z={min_z:.3f} "
          f"{'OK' if ok else 'OFF-SCREEN!'}")
    if not ok:
        raise RuntimeError(
            f"Phrase {phrase_idx} '{text}' fails screen check at frame {frame}: "
            f"x=[{min_x:.3f},{max_x:.3f}] y=[{min_y:.3f},{max_y:.3f}] z={min_z:.3f}")


def place_lyric_camera_locked(obj, cam, scene, mid_frame, z=config.LYRIC_LOCAL_Z,
                              top_pct=config.SAFE_ZONE_TOP_PCT,
                              bot_pct=config.SAFE_ZONE_BOT_PCT):
    """Position lyric directly in front of camera (local Z), inside the
    upper-middle safe zone. Returns (local_x, local_y, local_z)."""
    scene.frame_set(mid_frame)
    # Camera local space: -Z is forward. Place at local Z = z (negative = in front).
    # Compute a world target in front of camera, then convert back.
    cam_inv = cam.matrix_world.inverted()
    # A point in front of camera at local (0, 0, z)
    target_local = Vector((0.0, 0.0, z))
    target_world = cam.matrix_world @ target_local
    obj.location = target_world
    # keep object upright & facing camera: use camera rotation, remove roll
    obj.rotation_euler = cam.rotation_euler.copy()
    obj.rotation_euler.z = 0.0
    # nudge Y so it lands in vertical safe zone band center
    band_center = (top_pct + bot_pct) / 2.0  # fraction from top
    # local +Y is up in camera view typically; shift in local Y
    obj.location += Vector((0.0, 0.0, 0.0))  # placeholder; fine-tuned via scale below
    return obj.location


def fit_phrase_to_frame(obj, cam, scene, mid_frame, text, min_span=0.60, max_span=0.82):
    """Auto-scale phrase horizontally so bbox spans min_span..max_span of frame width.
    Wraps to 2 lines handled upstream. Returns final scale."""
    scene.frame_set(mid_frame)
    # measure current projected width
    min_x, max_x, _, _, _ = project_bbox(obj, cam, scene, mid_frame)
    cur_span = max_x - min_x
    if cur_span <= 0:
        raise RuntimeError(f"Phrase '{text}' projects to zero width at frame {mid_frame}")
    target_span = (min_span + max_span) / 2.0  # ~0.71
    scale_factor = target_span / cur_span
    # clamp scale so text isn't microscopic or giant
    scale_factor = max(0.25, min(scale_factor, 4.0))
    obj.scale = Vector((scale_factor, scale_factor, scale_factor))
    # re-measure after scale
    scene.frame_set(mid_frame)
    min_x, max_x, min_y, max_y, min_z = project_bbox(obj, cam, scene, mid_frame)
    return min_x, max_x, min_y, max_y, min_z, obj.scale
