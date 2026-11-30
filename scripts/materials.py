"""Shared anime cel-shading, outline, textured face, and VFX material builders for Blender 5.3."""
import bpy


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_toon_material(
    name,
    lit_color,
    shadow_color,
    rim_color=None,
    rim_strength=0.25,
    shadow_threshold=0.42,
    roughness=0.85,
):
    """Create a sharp 2-tone anime cel-shaded material using ShaderToRGB."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)

    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diffuse.location = (-300, 100)
    diffuse.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
    diffuse.inputs[1].default_value = roughness

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    s2rgb.location = (-100, 100)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (100, 100)
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*shadow_color, 1.0)
    ramp.color_ramp.elements[1].position = shadow_threshold
    ramp.color_ramp.elements[1].color = (*lit_color, 1.0)

    nt.links.new(diffuse.outputs[0], s2rgb.inputs[0])
    nt.links.new(s2rgb.outputs[0], ramp.inputs[0])

    if rim_color is not None and rim_strength > 0:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.location = (-100, -160)
        lw.inputs[0].default_value = 0.35

        rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
        rim_ramp.location = (100, -160)
        rim_ramp.color_ramp.interpolation = "CONSTANT"
        rim_ramp.color_ramp.elements[0].position = 0.0
        rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        rim_ramp.color_ramp.elements[1].position = 0.72
        rim_ramp.color_ramp.elements[1].color = (*rim_color, 1.0)

        mix_rim = nt.nodes.new("ShaderNodeMix")
        mix_rim.data_type = "RGBA"
        mix_rim.blend_type = "ADD"
        mix_rim.location = (360, 40)
        mix_rim.inputs[0].default_value = rim_strength

        nt.links.new(lw.outputs[0], rim_ramp.inputs[0])
        nt.links.new(ramp.outputs[0], mix_rim.inputs[6])
        nt.links.new(rim_ramp.outputs[0], mix_rim.inputs[7])
        final_color_socket = mix_rim.outputs[2]
    else:
        final_color_socket = ramp.outputs[0]

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (520, 40)
    emis.inputs[1].default_value = 1.0
    nt.links.new(final_color_socket, emis.inputs[0])
    nt.links.new(emis.outputs[0], out.inputs[0])

    mat.diffuse_color = (*lit_color, 1.0)
    return mat


def make_outline_material(name="Anime_Ink_Outline", color=(0.02, 0.02, 0.03)):
    """Create backfacing-culled solid ink material for inverted-hull outlines."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (250, 0)
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (0, 0)
    emis.inputs[0].default_value = (*color, 1.0)
    emis.inputs[1].default_value = 1.0
    nt.links.new(emis.outputs[0], out.inputs[0])
    mat.diffuse_color = (*color, 1.0)
    return mat


def make_emission_material(name, color, strength=8.0, alpha=1.0):
    """Create a glowing emission material (optionally transparent/additive-like)."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (450, 0)
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (0, 80)
    emis.inputs[0].default_value = (*color, 1.0)
    emis.inputs[1].default_value = strength

    if alpha < 0.999:
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.location = (0, -80)
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.location = (240, 0)
        mix.inputs[0].default_value = alpha
        nt.links.new(transp.outputs[0], mix.inputs[1])
        nt.links.new(emis.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
    else:
        nt.links.new(emis.outputs[0], out.inputs[0])

    mat.diffuse_color = (*color, 1.0)
    return mat


def make_fresnel_aura_material(name, color, strength=3.5, max_alpha=0.75, power=0.45):
    """Create a rim-glowing energy shell (clear center, luminous anime edge)."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (550, 0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (100, -100)
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (100, 100)
    emis.inputs[0].default_value = (*color, 1.0)
    emis.inputs[1].default_value = strength

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-320, 0)
    lw.inputs[0].default_value = power

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-100, 0)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (max_alpha, max_alpha, max_alpha, 1.0)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (340, 0)

    nt.links.new(lw.outputs["Facing"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs[0])
    nt.links.new(transp.outputs[0], mix.inputs[1])
    nt.links.new(emis.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])

    mat.diffuse_color = (*color, 1.0)
    return mat


def make_face_toon_material(name, face_img_path, glow_img_path, shadow_tint=(0.80, 0.67, 0.62), shadow_threshold=0.40):
    """Cel-shaded anime face material using painted RGB texture + unshaded eye/teeth glow mask."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)

    uv = nt.nodes.new("ShaderNodeTexCoord")
    uv.location = (-680, 120)

    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.location = (-420, 220)
    img_c = bpy.data.images.load(face_img_path, check_existing=True)
    img_c.reload()
    tex_col.image = img_c
    tex_col.extension = "EXTEND"

    tex_glow = nt.nodes.new("ShaderNodeTexImage")
    tex_glow.location = (-420, -60)
    img_g = bpy.data.images.load(glow_img_path, check_existing=True)
    img_g.reload()
    img_g.colorspace_settings.name = "Non-Color"
    tex_glow.image = img_g
    tex_glow.extension = "EXTEND"

    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diffuse.location = (-420, -320)
    diffuse.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
    diffuse.inputs[1].default_value = 0.85

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    s2rgb.location = (-200, -320)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (0, -320)
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*shadow_tint, 1.0)
    ramp.color_ramp.elements[1].position = shadow_threshold
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix_shad = nt.nodes.new("ShaderNodeMix")
    mix_shad.data_type = "RGBA"
    mix_shad.blend_type = "MULTIPLY"
    mix_shad.location = (220, 140)
    mix_shad.inputs[0].default_value = 1.0

    mix_glow = nt.nodes.new("ShaderNodeMix")
    mix_glow.data_type = "RGBA"
    mix_glow.blend_type = "MIX"
    mix_glow.location = (440, 120)

    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (640, 80)
    emis.inputs[1].default_value = 1.0

    nt.links.new(uv.outputs["UV"], tex_col.inputs["Vector"])
    nt.links.new(uv.outputs["UV"], tex_glow.inputs["Vector"])
    nt.links.new(diffuse.outputs[0], s2rgb.inputs[0])
    nt.links.new(s2rgb.outputs[0], ramp.inputs[0])

    nt.links.new(tex_col.outputs["Color"], mix_shad.inputs[6])
    nt.links.new(ramp.outputs[0], mix_shad.inputs[7])

    nt.links.new(tex_glow.outputs["Color"], mix_glow.inputs[0])
    nt.links.new(mix_shad.outputs[2], mix_glow.inputs[6])
    nt.links.new(tex_col.outputs["Color"], mix_glow.inputs[7])

    nt.links.new(mix_glow.outputs[2], emis.inputs[0])
    nt.links.new(emis.outputs[0], out.inputs[0])

    mat.diffuse_color = (0.95, 0.80, 0.68, 1.0)
    return mat


def make_pbr_material(name, base_color, roughness=0.5, metallic=0.0, emission=None, emission_strength=0.0):
    """Create a standard Principled BSDF material for environment surfaces."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = (*base_color, 1.0)
    return mat


def add_toon_outline(obj, thickness=0.012, material_name="Anime_Ink_Outline"):
    """Add inverted-hull anime ink outline via Solidify modifier."""
    outline_mat = make_outline_material(material_name)
    if outline_mat.name not in [m.name for m in obj.data.materials if m]:
        obj.data.materials.append(outline_mat)
    idx = list(obj.data.materials).index(outline_mat)

    mod = obj.modifiers.new(name="InkOutline", type="SOLIDIFY")
    mod.thickness = -thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.material_offset = idx
    return mod
