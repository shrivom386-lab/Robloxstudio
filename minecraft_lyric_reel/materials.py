# =============================================================================
# materials.py  —  Blender 4.x materials for Minecraft 3D lyric reel
# =============================================================================
# High-contrast emissive lyric cubes + Minecraft voxel world/character materials.
# =============================================================================

import bpy


def clear_materials():
    """Remove all materials (clean slate). Use with care."""
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)


def _new(name):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m


def _output_node(m):
    out = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    return out


def _link(m, from_node, from_socket, to_node, to_socket):
    m.node_tree.links.new(from_node.outputs[from_socket], to_node.inputs[to_socket])


# ---------------------------------------------------------------------------
# Lyric text materials (Rule 3 — High-Contrast)
# ---------------------------------------------------------------------------
def lyric_fill_material(name="LyricFill"):
    """Bright emissive front face: #FFF8E7 (gold #FFD54F for emphasis)."""
    m = _new(name)
    nodes = m.node_tree.nodes
    emissive = nodes.new("ShaderNodeEmission")
    emissive.inputs["Color"].default_value = (1.0, 0.973, 0.910, 1.0)   # #FFF8E7
    emissive.inputs["Strength"].default_value = 1.6
    out = _output_node(m)
    _link(m, emissive, "Emission", out, "Surface")
    return m


def lyric_gold_material(name="LyricGold"):
    """Emphasis word gold: #FFD54F."""
    m = _new(name)
    nodes = m.node_tree.nodes
    emissive = nodes.new("ShaderNodeEmission")
    emissive.inputs["Color"].default_value = (1.0, 0.835, 0.310, 1.0)   # #FFD54F
    emissive.inputs["Strength"].default_value = 1.8
    out = _output_node(m)
    _link(m, emissive, "Emission", out, "Surface")
    return m


def lyric_backing_material(name="LyricBacking"):
    """Dark extruded shadow backing: #140C08."""
    m = _new(name)
    nodes = m.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.078, 0.047, 0.031, 1.0)  # #140C08
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    out = _output_node(m)
    _link(m, bsdf, "BSDF", out, "Surface")
    return m


# ---------------------------------------------------------------------------
# Minecraft voxel world materials
# ---------------------------------------------------------------------------
def voxel_grass_material(name="VoxelGrass"):
    m = _new(name)
    nodes = m.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.18, 0.5, 0.18, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.8
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    out = _output_node(m)
    _link(m, bsdf, "BSDF", out, "Surface")
    return m


def voxel_sky_material(name="VoxelSky"):
    m = _new(name)
    nodes = m.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.4, 0.7, 1.0, 1.0)   # cool sky
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    out = _output_node(m)
    _link(m, bsdf, "BSDF", out, "Surface")
    return m


def voxel_wood_material(name="VoxelWood"):
    m = _new(name)
    nodes = m.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.55, 0.35, 0.2, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    out = _output_node(m)
    _link(m, bsdf, "BSDF", out, "Surface")
    return m


def voxel_lantern_material(name="VoxelLantern"):
    """Warm glowing lanterns/diyas (dual-tone cool sky + warm glow)."""
    m = _new(name)
    nodes = m.node_tree.nodes
    emissive = nodes.new("ShaderNodeEmission")
    emissive.inputs["Color"].default_value = (1.0, 0.6, 0.2, 1.0)
    emissive.inputs["Strength"].default_value = 4.0
    out = _output_node(m)
    _link(m, emissive, "Emission", out, "Surface")
    return m


# ---------------------------------------------------------------------------
# Character materials (per CHARACTER_BIBLE)
# ---------------------------------------------------------------------------
def character_skin_material(name, hex_color):
    m = _new(name)
    nodes = m.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = _hex_rgba(hex_color)
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Specular IOR Level"].default_value = 0.3
    out = _output_node(m)
    _link(m, bsdf, "BSDF", out, "Surface")
    return m


def character_cloth_material(name, hex_color):
    m = _new(name)
    nodes = m.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = _hex_rgba(hex_color)
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Specular IOR Level"].default_value = 0.05
    out = _output_node(m)
    _link(m, bsdf, "BSDF", out, "Surface")
    return m


def character_hair_material(name="#4A2C1D"):
    m = _new(name)
    nodes = m.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = _hex_rgba("#4A2C1D")
    bsdf.inputs["Roughness"].default_value = 0.7
    out = _output_node(m)
    _link(m, bsdf, "BSDF", out, "Surface")
    return m


def character_glass_material(name="#111111"):
    m = _new(name)
    nodes = m.node_tree.nodes
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = _hex_rgba("#111111")
    bsdf.inputs["Roughness"].default_value = 0.1
    bsdf.inputs["Specular IOR Level"].default_value = 0.9
    out = _output_node(m)
    _link(m, bsdf, "BSDF", out, "Surface")
    return m


def _hex_rgba(hex_color):
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0,
            int(h[4:6], 16) / 255.0, 1.0)


def apply_material(obj, material, slot_index=0):
    if len(obj.data.materials) <= slot_index:
        obj.data.materials.append(material)
    else:
        obj.data.materials[slot_index] = material
    return material
