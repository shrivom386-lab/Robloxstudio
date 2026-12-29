# =============================================================================
# materials.py  —  High-contrast emissive voxel text + Minecraft world materials
# =============================================================================
import bpy
import config  # noqa: E402


def _hex_to_rgb(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def new_material(name, base_color="#FFF8E7", emissive=True, strength=1.6,
                 roughness=0.6, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    for n in list(nodes):
        nodes.remove(n)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*_hex_to_rgb(base_color), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emissive:
        bsdf.inputs["Emission Color"].default_value = (*_hex_to_rgb(base_color), 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.blend_method = "OPAQUE"
    return mat


def text_material(name="LyricVoxel", base_color=config.TEXT_BASE_COLOR,
                  emiss_color=config.TEXT_EMISS_COLOR, strength=config.TEXT_EMISS_STRENGTH):
    return new_material(name, base_color=base_color, emissive=True,
                        strength=strength, roughness=0.45, metallic=0.15)


def shadow_material(name="LyricShadow"):
    return new_material(name, base_color=config.SHADOW_BACK_COLOR,
                        emissive=False, strength=0.0, roughness=0.9, metallic=0.0)


def ground_material(name="Ground"):
    return new_material(name, base_color=config.GROUND_COLOR, emissive=False,
                        roughness=0.9, metallic=0.0)


def sky_material(name="Sky"):
    return new_material(name, base_color=config.SKY_COLOR, emissive=False,
                        roughness=1.0, metallic=0.0)


def character_skin_material(name, hexcolor):
    return new_material(name, base_color=hexcolor, emissive=False,
                        roughness=0.7, metallic=0.0)


def apply(obj, material):
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)
