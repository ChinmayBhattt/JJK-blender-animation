"""Shinjuku golden-hour city street environment, lighting, sky, and destructible arena."""
import math
import random
import bpy
import bmesh
from mathutils import Vector

from materials import (
    get_or_create_collection,
    link_to_collection,
    make_pbr_material,
    make_toon_material,
    make_emission_material,
)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablock in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.armatures, bpy.data.actions):
        for item in list(datablock):
            if item.users == 0:
                datablock.remove(item)


def setup_render_and_world(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.frame_start = 1
    scene.frame_end = 720
    scene.frame_current = 1
    scene.render.fps = 24
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 24
    scene.eevee.taa_samples = 16

    # Color management: AgX or Standard for punchy anime colors
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "Medium High Contrast"
    except Exception:
        pass

    # World: golden afternoon anime sky matching reference frames
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("ShinjukuSky")
        scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (680, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (480, 0)
    bg.inputs[1].default_value = 0.65

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    texcoord.location = (-450, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-250, 0)
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.location = (-60, 0)
    map_r.inputs["From Min"].default_value = -0.05
    map_r.inputs["From Max"].default_value = 0.45

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (180, 0)
    ramp.color_ramp.interpolation = "B_SPLINE"
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = (0.98, 0.72, 0.48, 1.0)  # warm golden horizon haze
    e1 = ramp.color_ramp.elements[1]
    e1.position = 1.0
    e1.color = (0.34, 0.56, 0.86, 1.0)  # clear afternoon sky blue
    e2 = ramp.color_ramp.elements.new(0.28)
    e2.color = (0.94, 0.86, 0.76, 1.0)

    nt.links.new(texcoord.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])

    # Clear compositor so renders never output blank frames
    scene.use_nodes = False
    scene.compositing_node_group = None


def setup_lights(col):
    # Warm golden sun (matching afternoon light in references)
    sun_data = bpy.data.lights.new("Shinjuku_Sun", type="SUN")
    sun_data.energy = 2.6
    sun_data.color = (1.0, 0.88, 0.72)
    sun_data.angle = math.radians(2.0)
    sun = bpy.data.objects.new("Shinjuku_Sun", sun_data)
    sun.location = (12, -8, 25)
    sun.rotation_euler = (math.radians(56), math.radians(15), math.radians(-48))
    link_to_collection(sun, col)

    # Cool sky fill light from opposite side (subtle so cel shadows stay crisp)
    fill_data = bpy.data.lights.new("Sky_Fill", type="AREA")
    fill_data.energy = 45.0
    fill_data.color = (0.65, 0.78, 1.0)
    fill_data.size = 16.0
    fill = bpy.data.objects.new("Sky_Fill", fill_data)
    fill.location = (-8, 6, 12)
    fill.rotation_euler = (math.radians(125), 0, math.radians(-30))
    link_to_collection(fill, col)

    # Warm bounce from street ahead
    rim_data = bpy.data.lights.new("Arena_Rim", type="AREA")
    rim_data.energy = 55.0
    rim_data.color = (1.0, 0.76, 0.52)
    rim_data.size = 10.0
    rim = bpy.data.objects.new("Arena_Rim", rim_data)
    rim.location = (0, 14, 4.5)
    rim.rotation_euler = (math.radians(-70), 0, 0)
    link_to_collection(rim, col)


def add_box(name, loc, size, mat, col):
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    link_to_collection(obj, col)
    return obj


def build_shinjuku_street():
    env_col = get_or_create_collection("Shinjuku_Street")
    setup_lights(env_col)

    mat_asphalt = make_pbr_material("Mat_Asphalt", (0.09, 0.095, 0.11), roughness=0.82)
    mat_sidewalk = make_pbr_material("Mat_Sidewalk", (0.34, 0.33, 0.32), roughness=0.85)
    mat_line_white = make_pbr_material("Mat_RoadLine", (0.86, 0.87, 0.89), roughness=0.6)
    mat_bldg_warm = make_toon_material("Mat_Bldg_Warm", (0.58, 0.45, 0.37), (0.30, 0.23, 0.21), rim_strength=0.05)
    mat_bldg_cool = make_toon_material("Mat_Bldg_Cool", (0.44, 0.46, 0.51), (0.22, 0.24, 0.28), rim_strength=0.05)
    mat_bldg_tan = make_toon_material("Mat_Bldg_Tan", (0.64, 0.56, 0.48), (0.34, 0.29, 0.27), rim_strength=0.05)
    mat_glass = make_pbr_material("Mat_WindowGlass", (0.12, 0.17, 0.24), roughness=0.12, metallic=0.65)
    mat_sign_red = make_emission_material("Mat_Sign_Red", (1.0, 0.18, 0.15), strength=2.6)
    mat_sign_cyan = make_emission_material("Mat_Sign_Cyan", (0.25, 0.75, 1.0), strength=2.4)
    mat_sign_board = make_toon_material("Mat_Sign_Board", (0.82, 0.78, 0.72), (0.45, 0.43, 0.40), rim_strength=0.0)
    mat_pole = make_pbr_material("Mat_MetalPole", (0.18, 0.19, 0.21), roughness=0.4, metallic=0.8)

    # Main Roadway
    add_box("Road_Asphalt", (0, 0, -0.05), (14.0, 110.0, 0.10), mat_asphalt, env_col)

    # Sidewalks & Curbs
    for side in (-1, 1):
        add_box(f"Sidewalk_{side}", (side * 10.5, 0, 0.07), (7.0, 110.0, 0.24), mat_sidewalk, env_col)
        add_box(f"Curb_{side}", (side * 7.1, 0, 0.08), (0.25, 110.0, 0.26), mat_sidewalk, env_col)

    # Crosswalk stripes (foreground & midground)
    for y_cross in (-10.0, 12.0):
        for i in range(-5, 6):
            add_box(
                f"Crosswalk_{int(y_cross)}_{i}",
                (i * 1.15, y_cross, 0.004),
                (0.55, 2.8, 0.008),
                mat_line_white,
                env_col,
            )

    # Center dashed road lines
    for y_pos in range(-44, 48, 6):
        if -12 <= y_pos <= -8 or 10 <= y_pos <= 14:
            continue
        add_box(f"CenterLine_{y_pos}", (0, y_pos, 0.004), (0.18, 3.0, 0.008), mat_line_white, env_col)

    # Buildings along both sides + distant cross-street backdrop buildings
    rng = random.Random(42)
    bldg_mats = [mat_bldg_warm, mat_bldg_cool, mat_bldg_tan]
    bldg_specs = []
    for side in (-1, 1):
        y = -42.0
        while y < 44.0:
            depth = rng.uniform(8.5, 13.5)
            width = rng.uniform(10.0, 14.0)
            height = rng.uniform(14.0, 38.0)
            # Leave central east block (side==1, y in [-10, 19]) for the Battle Rooftop Building!
            if side == 1 and -10.0 <= y <= 18.0:
                y += depth + 1.5
                continue
            x = side * (13.8 + width * 0.5)
            bldg_specs.append((f"Bldg_{side}_{int(y)}", (x, y + depth * 0.5, height * 0.5), (width, depth, height), rng.choice(bldg_mats), side))
            y += depth + rng.uniform(1.0, 2.8)

    # Far horizon skyline buildings closing the avenue
    for i, (bx, by, bw, bd, bh) in enumerate([
        (-9.0, 52.0, 14.0, 10.0, 34.0),
        (8.0, 55.0, 15.0, 10.0, 42.0),
        (-2.0, 62.0, 18.0, 10.0, 48.0),
        (-6.0, -52.0, 14.0, 10.0, 32.0),
        (9.0, -54.0, 14.0, 10.0, 38.0),
    ]):
        bldg_specs.append((f"Skyline_{i}", (bx, by, bh * 0.5), (bw, bd, bh), bldg_mats[i % 3], 0))

    for name, loc, size, bmat, side in bldg_specs:
        add_box(name, loc, size, bmat, env_col)
        # Add inset horizontal window bands facing the street
        bx, by, bz = loc
        bw, bd, bh = size
        floors = max(2, int(bh // 3.8))
        if side != 0:
            face_x = bx - side * (bw * 0.5 + 0.02)
            for fl in range(1, floors):
                wz = fl * 3.6
                if wz > bh - 2.0:
                    continue
                add_box(f"{name}_win_{fl}", (face_x, by, wz), (0.08, bd * 0.82, 1.7), mat_glass, env_col)
        else:
            face_y = by - (bd * 0.5 + 0.02) if by > 0 else by + (bd * 0.5 + 0.02)
            for fl in range(1, floors):
                wz = fl * 3.8
                if wz > bh - 2.0:
                    continue
                add_box(f"{name}_win_{fl}", (bx, face_y, wz), (bw * 0.82, 0.08, 1.8), mat_glass, env_col)

    # Signature Shinjuku rooftop/facade signage & street props (inspired by Image 2 & 3)
    add_box("Sign_ToyotaStyle", (13.6, 16.0, 13.5), (0.3, 4.6, 3.2), mat_sign_board, env_col)
    add_box("Sign_LogoRing", (13.4, 16.0, 13.5), (0.2, 2.2, 1.6), mat_sign_cyan, env_col)
    add_box("Sign_CafeRed", (-13.5, 9.0, 4.2), (0.25, 3.2, 1.1), mat_sign_red, env_col)
    add_box("Sign_CafeCyan", (-13.5, 4.5, 4.2), (0.25, 2.4, 1.1), mat_sign_cyan, env_col)

    # Streetlights & utility poles
    for side in (-1, 1):
        for y in (-16.0, 0.0, 16.0, 32.0):
            px = side * 7.6
            add_box(f"LampPost_{side}_{int(y)}", (px, y, 2.8), (0.14, 0.14, 5.6), mat_pole, env_col)
            add_box(f"LampArm_{side}_{int(y)}", (px - side * 0.65, y, 5.5), (1.3, 0.12, 0.12), mat_pole, env_col)

    # Destructible street debris chunks (sit quietly below road until Beat 4 Black Flash!)
    debris_col = get_or_create_collection("Arena_Debris", env_col)
    debris_objs = []
    for idx in range(18):
        ang = (idx / 18.0) * math.tau + rng.uniform(-0.15, 0.15)
        rad = rng.uniform(0.8, 3.6)
        dx = math.cos(ang) * rad
        dy = math.sin(ang) * rad
        sx = rng.uniform(0.22, 0.55)
        sy = rng.uniform(0.22, 0.55)
        sz = rng.uniform(0.08, 0.18)
        chunk = add_box(f"Debris_{idx}", (dx, dy, -0.15), (sx, sy, sz), mat_asphalt, debris_col)
        chunk.rotation_euler = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, math.tau))
        debris_objs.append((chunk, dx, dy, sz))

    # Animate debris launching upward on Black Flash impact (frame 178)
    for idx, (chunk, dx, dy, sz) in enumerate(debris_objs):
        chunk.location = (dx, dy, -0.15)
        chunk.keyframe_insert(data_path="location", frame=175)
        chunk.keyframe_insert(data_path="rotation_euler", frame=175)

        lift_z = rng.uniform(0.8, 3.8)
        out_scale = rng.uniform(1.25, 2.1)
        chunk.location = (dx * out_scale, dy * out_scale, lift_z)
        chunk.rotation_euler = (
            rng.uniform(-2.5, 2.5),
            rng.uniform(-2.5, 2.5),
            rng.uniform(-3.0, 3.0),
        )
        chunk.keyframe_insert(data_path="location", frame=200)
        chunk.keyframe_insert(data_path="rotation_euler", frame=200)

        chunk.location = (dx * (out_scale + 0.4), dy * (out_scale + 0.4), sz * 0.5)
        chunk.keyframe_insert(data_path="location", frame=235)

        # Second wave: Mahoraga slam (frame 385) & Unlimited Hollow Purple (frame 445)
        chunk.keyframe_insert(data_path="location", frame=382)
        chunk.keyframe_insert(data_path="rotation_euler", frame=382)
        chunk.location = (dx * 1.4, dy * 1.4 - 1.2, rng.uniform(1.0, 4.2))
        chunk.rotation_euler = (rng.uniform(-3.0, 3.0), rng.uniform(-3.0, 3.0), rng.uniform(-3.0, 3.0))
        chunk.keyframe_insert(data_path="location", frame=405)
        chunk.keyframe_insert(data_path="rotation_euler", frame=405)
        chunk.location = (dx * 1.7, dy * 1.7 - 1.5, sz * 0.5)
        chunk.keyframe_insert(data_path="location", frame=436)
        chunk.location = (dx * 2.6, dy * 2.6, rng.uniform(2.5, 6.8))
        chunk.rotation_euler = (rng.uniform(-5.0, 5.0), rng.uniform(-5.0, 5.0), rng.uniform(-5.0, 5.0))
        chunk.keyframe_insert(data_path="location", frame=480)
        chunk.keyframe_insert(data_path="rotation_euler", frame=480)

    # =========================================================================
    # DESTRUCTIBLE SHINJUKU ROOFTOP ARENA (X: 11..29, Y: -9..19, Z_ROOF = 14.0m)
    # =========================================================================
    roof_col = get_or_create_collection("Shinjuku_Rooftop", env_col)
    mat_concrete = make_toon_material("Mat_RoofConcrete", (0.48, 0.47, 0.46), (0.26, 0.25, 0.26), rim_strength=0.06)
    mat_hvac = make_toon_material("Mat_RoofHVAC", (0.62, 0.65, 0.68), (0.34, 0.36, 0.40), rim_strength=0.08)

    # Main 4-story building body below Z = 14.0m
    add_box("BattleBldg_Body", (20.0, 5.0, 7.0), (18.0, 28.0, 14.0), mat_bldg_cool, roof_col)
    for fl in range(1, 4):
        add_box(f"BattleBldg_Win_{fl}", (10.95, 5.0, fl * 3.6), (0.12, 24.0, 1.8), mat_glass, roof_col)

    # Rooftop parapet walls (with breakable sections)
    add_box("Roof_Parapet_W", (11.2, 5.0, 14.45), (0.4, 28.0, 0.9), mat_concrete, roof_col)
    add_box("Roof_Parapet_E", (28.8, 5.0, 14.45), (0.4, 28.0, 0.9), mat_concrete, roof_col)
    add_box("Roof_Parapet_N", (20.0, 18.8, 14.45), (18.0, 0.4, 0.9), mat_concrete, roof_col)
    add_box("Roof_Parapet_S", (20.0, -8.8, 14.45), (18.0, 0.4, 0.9), mat_concrete, roof_col)

    # Rooftop Stairwell Penthouse & Water Tank (partially wrecked during 3v1 + Hollow Purple!)
    pent = add_box("Roof_Penthouse", (25.5, 13.5, 15.8), (4.2, 5.0, 3.6), mat_concrete, roof_col)
    add_box("Roof_WaterTank", (25.5, 13.5, 18.4), (2.2, 2.2, 1.8), mat_hvac, roof_col)
    add_box("Roof_Antenna", (25.5, 13.5, 20.8), (0.15, 0.15, 3.6), mat_pole, roof_col)

    # Destructible HVAC units & AC boxes across rooftop (launch/smash at frames 320, 420, 570!)
    hvac_specs = [
        ("Roof_HVAC_1", (15.5, 10.5, 14.65), (1.8, 1.2, 1.3), 322),
        ("Roof_HVAC_2", (15.5, 12.2, 14.65), (1.8, 1.2, 1.3), 348),
        ("Roof_HVAC_3", (23.5, 1.5, 14.65), (2.0, 1.4, 1.3), 415),
        ("Roof_HVAC_4", (14.5, -2.5, 14.65), (1.6, 1.2, 1.2), 566),
        ("Roof_HVAC_5", (24.0, -4.5, 14.65), (2.2, 1.3, 1.3), 568),
    ]
    for hname, hloc, hsize, f_smash in hvac_specs:
        hobj = add_box(hname, hloc, hsize, mat_hvac, roof_col)
        hobj.keyframe_insert(data_path="location", frame=f_smash - 1)
        hobj.keyframe_insert(data_path="rotation_euler", frame=f_smash - 1)
        hobj.location = (hloc[0] + rng.uniform(-3.5, 3.5), hloc[1] + rng.uniform(-3.5, 3.5), 14.65 + rng.uniform(1.8, 5.5))
        hobj.rotation_euler = (rng.uniform(-2.2, 2.2), rng.uniform(-2.2, 2.2), rng.uniform(-2.5, 2.5))
        hobj.keyframe_insert(data_path="location", frame=f_smash + 22)
        hobj.keyframe_insert(data_path="rotation_euler", frame=f_smash + 22)
        hobj.location = (hobj.location.x + rng.uniform(-1.5, 1.5), hobj.location.y + rng.uniform(-1.5, 1.5), 14.5)
        hobj.keyframe_insert(data_path="location", frame=f_smash + 42)

    # Rooftop Rubble Chunks (erupt on rooftop impacts: 330, 566 Hollow Purple, 672 World Cutting Slash)
    for idx in range(24):
        rx = 19.5 + rng.uniform(-6.5, 6.5)
        ry = 5.0 + rng.uniform(-8.0, 8.0)
        rc = add_box(f"Roof_Rubble_{idx}", (rx, ry, 13.7), (rng.uniform(0.28, 0.72), rng.uniform(0.28, 0.72), rng.uniform(0.12, 0.28)), mat_concrete, roof_col)
        rc.rotation_euler = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, math.tau))
        rc.keyframe_insert(data_path="location", frame=326)
        rc.keyframe_insert(data_path="rotation_euler", frame=326)
        # First rooftop clash pop
        rc.location = (rx + rng.uniform(-0.8, 0.8), ry + rng.uniform(-0.8, 0.8), 14.15 + rng.uniform(0.0, 1.5))
        rc.keyframe_insert(data_path="location", frame=346)
        # Settle slightly before Hollow Purple blast
        rc.location = (rx + rng.uniform(-1.0, 1.0), ry + rng.uniform(-1.0, 1.0), 14.12)
        rc.keyframe_insert(data_path="location", frame=563)
        rc.keyframe_insert(data_path="rotation_euler", frame=563)
        # Unlimited Hollow Purple rooftop devastation (565-610)!
        rc.location = (rx + rng.uniform(-3.0, 3.0), ry + rng.uniform(-3.0, 3.0), 14.5 + rng.uniform(2.5, 8.5))
        rc.rotation_euler = (rng.uniform(-4.0, 4.0), rng.uniform(-4.0, 4.0), rng.uniform(-4.0, 4.0))
        rc.keyframe_insert(data_path="location", frame=595)
        rc.keyframe_insert(data_path="rotation_euler", frame=595)
        rc.location = (rx + rng.uniform(-3.5, 3.5), ry + rng.uniform(-3.5, 3.5), 14.14)
        rc.keyframe_insert(data_path="location", frame=622)

    # Penthouse gets sliced/shifted slightly on World Cutting Slash (frame 672)!
    pent.keyframe_insert(data_path="location", frame=670)
    pent.keyframe_insert(data_path="rotation_euler", frame=670)
    pent.location = (25.8, 13.8, 15.65)
    pent.rotation_euler = (0.08, -0.06, 0.04)
    pent.keyframe_insert(data_path="location", frame=688)
    pent.keyframe_insert(data_path="rotation_euler", frame=688)

    return env_col


if __name__ == "__main__":
    clear_scene()
    setup_render_and_world(bpy.context.scene)
    build_shinjuku_street()
    print("Shinjuku street environment built successfully.")
