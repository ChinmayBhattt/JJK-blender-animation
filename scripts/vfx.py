"""Cursed Energy VFX for 30s (720f) fight: Part 1 street + Part 2/3 Mahoraga & Agito rooftop + RCT + World Cutting Slash."""
import math
import random
import bpy
import bmesh
from mathutils import Vector

from materials import (
    get_or_create_collection,
    link_to_collection,
    make_emission_material,
    make_fresnel_aura_material,
)


def _key_vis_and_scale(obj, frame, scale_vec, visible=True):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    obj.keyframe_insert(data_path="hide_render", frame=frame)
    obj.keyframe_insert(data_path="hide_viewport", frame=frame)
    obj.scale = scale_vec
    obj.keyframe_insert(data_path="scale", frame=frame)


def _key_loc_rot(obj, frame, loc=None, rot=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert(data_path="location", frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def _make_sphere(name, radius, mat, col, segs=24, rings=16):
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_to_collection(obj, col)
    return obj


def _make_torus_ring(name, major_r, minor_r, mat, col, segs=36):
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    rings_verts = []
    minor_segs = 10
    for i in range(segs):
        theta = (i / segs) * math.tau
        cx = math.cos(theta) * major_r
        cy = math.sin(theta) * major_r
        rad_dir = Vector((math.cos(theta), math.sin(theta), 0))
        z_dir = Vector((0, 0, 1))
        ring = []
        for j in range(minor_segs):
            phi = (j / minor_segs) * math.tau
            pt = Vector((cx, cy, 0)) + (rad_dir * math.cos(phi) + z_dir * math.sin(phi)) * minor_r
            ring.append(bm.verts.new(pt))
        rings_verts.append(ring)
    for i in range(segs):
        inext = (i + 1) % segs
        for j in range(minor_segs):
            jnext = (j + 1) % minor_segs
            bm.faces.new((rings_verts[i][j], rings_verts[inext][j], rings_verts[inext][jnext], rings_verts[i][jnext]))
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_to_collection(obj, col)
    return obj


def _make_crescent_slash(name, radius, width, thickness, mat, col):
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    segs = 16
    arc = math.radians(130)
    top_v, bot_v, back_v = [], [], []
    for i in range(segs + 1):
        t = i / segs
        ang = -arc * 0.5 + t * arc
        taper = math.sin(t * math.pi)
        r_out = radius + width * 0.5 * taper
        r_in = radius - width * 0.5 * taper
        pt_out = Vector((math.cos(ang) * r_out, math.sin(ang) * r_out, 0))
        pt_mid_top = Vector((math.cos(ang) * (r_in + width * 0.25 * taper), math.sin(ang) * (r_in + width * 0.25 * taper), thickness * taper))
        pt_mid_bot = Vector((pt_mid_top.x, pt_mid_top.y, -thickness * taper))
        top_v.append(bm.verts.new(pt_out))
        bot_v.append(bm.verts.new(pt_mid_top))
        back_v.append(bm.verts.new(pt_mid_bot))
    for i in range(segs):
        bm.faces.new((top_v[i], top_v[i + 1], bot_v[i + 1], bot_v[i]))
        bm.faces.new((bot_v[i], bot_v[i + 1], back_v[i + 1], back_v[i]))
        bm.faces.new((back_v[i], back_v[i + 1], top_v[i + 1], top_v[i]))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_to_collection(obj, col)
    return obj


def _make_lightning_bolt(name, length, mat, col, seed=1):
    rng = random.Random(seed)
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    steps = 7
    pts = [Vector((0, 0, 0))]
    for i in range(1, steps):
        t = i / steps
        pts.append(Vector((
            rng.uniform(-0.18, 0.18) * length,
            t * length,
            rng.uniform(-0.18, 0.18) * length,
        )))
    pts.append(Vector((0, length, 0)))

    rings = []
    for idx, p in enumerate(pts):
        rad = (1.0 - idx / len(pts) * 0.85) * 0.055
        ring = []
        for s in range(4):
            a = (s / 4.0) * math.tau
            ring.append(bm.verts.new(p + Vector((math.cos(a) * rad, 0, math.sin(a) * rad))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(4):
            sn = (s + 1) % 4
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_to_collection(obj, col)
    return obj


def _make_plane_slash(name, width, depth, mat, col):
    """Build a razor-thin wide spatial slash plane for Sukuna's World Cutting Slash."""
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width, depth, 0.045), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_to_collection(obj, col)
    return obj


def build_vfx():
    vfx_col = get_or_create_collection("Fight_VFX")
    for obj in list(vfx_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mat_cyan = make_emission_material("VFX_Cyan", (0.14, 0.80, 1.0), strength=3.6)
    mat_cyan_soft = make_fresnel_aura_material("VFX_Cyan_Soft", (0.20, 0.86, 1.0), strength=3.4, max_alpha=0.72, power=0.45)
    mat_red = make_emission_material("VFX_Red", (1.0, 0.08, 0.10), strength=4.2)
    mat_red_soft = make_fresnel_aura_material("VFX_Red_Soft", (1.0, 0.10, 0.15), strength=3.8, max_alpha=0.78, power=0.45)
    mat_purple = make_emission_material("VFX_Purple", (0.62, 0.16, 1.0), strength=4.6)
    mat_purple_core = make_emission_material("VFX_Purple_Core", (0.94, 0.78, 1.0), strength=6.0)
    mat_purple_aura = make_fresnel_aura_material("VFX_Purple_Aura", (0.58, 0.12, 1.0), strength=4.5, max_alpha=0.80, power=0.45)
    mat_slash = make_emission_material("VFX_Slash", (1.0, 0.10, 0.12), strength=3.6)
    mat_bf_black = make_emission_material("VFX_BlackFlash_Core", (0.02, 0.01, 0.02), strength=0.0)
    mat_bf_red = make_emission_material("VFX_BlackFlash_Red", (1.0, 0.06, 0.10), strength=4.8)
    mat_shock = make_emission_material("VFX_Shockwave", (0.95, 0.96, 1.0), strength=3.2, alpha=0.75)

    mat_shadow = make_emission_material("VFX_TenShadows", (0.12, 0.04, 0.22), strength=1.8, alpha=0.88)
    mat_shadow_rim = make_fresnel_aura_material("VFX_Shadow_Aura", (0.45, 0.16, 0.85), strength=3.6, max_alpha=0.82, power=0.45)
    mat_gold_vfx = make_emission_material("VFX_AdaptGold", (1.0, 0.82, 0.22), strength=5.0)
    mat_maho_slash = make_emission_material("VFX_MahoSlash", (1.0, 0.92, 0.68), strength=4.2)
    mat_agito_elec = make_emission_material("VFX_AgitoElec", (0.45, 0.88, 1.0), strength=4.5)
    mat_rct_green = make_fresnel_aura_material("VFX_RCT_Aura", (0.28, 1.0, 0.68), strength=4.8, max_alpha=0.85, power=0.45)
    mat_rct_core = make_emission_material("VFX_RCT_Core", (0.75, 1.0, 0.88), strength=5.5)
    mat_world_black = make_emission_material("VFX_WorldSlash_Black", (0.02, 0.01, 0.03), strength=0.0)
    mat_world_edge = make_emission_material("VFX_WorldSlash_Edge", (1.0, 0.95, 0.98), strength=6.5)

    # =========================================================================
    # PART 1 VFX (Frames 1 - 240): Street Fight
    # =========================================================================
    inf_dome = _make_sphere("VFX_Infinity_Dome", 1.25, mat_cyan_soft, vfx_col, segs=24, rings=16)
    _key_loc_rot(inf_dome, 1, loc=(0, -1.8, 1.05))
    _key_vis_and_scale(inf_dome, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(inf_dome, 95, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(inf_dome, 98, (1.0, 1.0, 1.0), visible=True)
    _key_vis_and_scale(inf_dome, 124, (1.08, 1.08, 1.08), visible=True)
    _key_vis_and_scale(inf_dome, 127, (0.01, 0.01, 0.01), visible=False)

    for idx, (f0, f1, p0, p1, rot) in enumerate([
        (94, 108, (0.3, 3.4, 1.35), (0.15, -0.7, 1.25), (0.3, 0.0, math.radians(-110))),
        (96, 110, (-0.4, 3.4, 1.15), (-0.2, -0.6, 1.05), (-0.5, 0.2, math.radians(-70))),
        (99, 113, (0.5, 3.5, 1.55), (0.25, -0.7, 1.40), (0.2, -0.3, math.radians(-95))),
        (102, 116, (-0.2, 3.5, 0.90), (-0.1, -0.65, 0.90), (-0.4, 0.1, math.radians(-85))),
        (105, 119, (0.1, 3.5, 1.70), (0.05, -0.7, 1.55), (0.6, 0.2, math.radians(-90))),
        (108, 122, (-0.5, 3.5, 1.30), (-0.25, -0.65, 1.15), (-0.2, -0.4, math.radians(-100))),
    ]):
        sl = _make_crescent_slash(f"VFX_Dismantle_{idx}", 0.85, 0.30, 0.025, mat_slash, vfx_col)
        _key_vis_and_scale(sl, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(sl, f0 - 1, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(sl, f0, loc=p0, rot=rot)
        _key_vis_and_scale(sl, f0, (0.9, 0.9, 0.9), visible=True)
        _key_loc_rot(sl, f1, loc=p1, rot=rot)
        _key_vis_and_scale(sl, f1, (1.15, 1.15, 1.15), visible=True)
        _key_loc_rot(sl, f1 + 4, loc=(p1[0] + (1.8 if idx % 2 == 0 else -1.8), p1[1] - 1.2, p1[2] + 0.8), rot=(rot[0] + 0.8, rot[1] + 0.5, rot[2]))
        _key_vis_and_scale(sl, f1 + 5, (0.01, 0.01, 0.01), visible=False)

    for idx, (f_hit, loc, rot, max_s) in enumerate([
        (40, (0.0, 0.0, 1.25), (math.radians(85), 0, 0), 1.4),
        (48, (0.0, 0.1, 1.15), (math.radians(80), 0.3, 0), 1.6),
        (82, (0.0, 0.4, 1.35), (math.radians(88), -0.3, 0), 2.2),
        (178, (0.0, 0.2, 1.20), (math.radians(75), 0.2, 0), 4.2),
        (182, (0.0, 0.2, 1.20), (math.radians(15), 0.4, 0), 5.0),
    ]):
        ring = _make_torus_ring(f"VFX_Shockwave_{idx}", 1.0, 0.045, mat_shock, vfx_col, segs=32)
        _key_loc_rot(ring, 1, loc=loc, rot=rot)
        _key_vis_and_scale(ring, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(ring, f_hit - 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(ring, f_hit, (0.25, 0.25, 0.25), visible=True)
        _key_vis_and_scale(ring, f_hit + 7, (max_s, max_s, max_s * 0.4), visible=True)
        _key_vis_and_scale(ring, f_hit + 9, (max_s * 1.1, max_s * 1.1, 0.01), visible=False)

    blue_core = _make_sphere("VFX_Blue_Orb", 0.32, mat_cyan, vfx_col)
    blue_aura = _make_sphere("VFX_Blue_Aura", 0.55, mat_cyan_soft, vfx_col)
    for orb in (blue_core, blue_aura):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 127, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 128, loc=(0.35, -1.0, 1.35))
        _key_vis_and_scale(orb, 132, (1.1, 1.1, 1.1), visible=True)
        _key_loc_rot(orb, 146, loc=(0.0, 3.0, 1.45))
        _key_vis_and_scale(orb, 148, (1.7, 1.7, 1.7), visible=True)
        _key_vis_and_scale(orb, 152, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 200, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 202, loc=(-0.95, -1.75, 1.38))
        _key_vis_and_scale(orb, 205, (0.8, 0.8, 0.8), visible=True)
        _key_loc_rot(orb, 215, loc=(0.0, -1.55, 1.42))
        _key_vis_and_scale(orb, 216, (0.01, 0.01, 0.01), visible=False)

    red_core = _make_sphere("VFX_Red_Orb", 0.24, mat_red, vfx_col)
    red_aura = _make_sphere("VFX_Red_Aura", 0.44, mat_red_soft, vfx_col)
    for orb in (red_core, red_aura):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 155, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 156, loc=(0.35, -1.6, 1.38))
        _key_vis_and_scale(orb, 160, (0.95, 0.95, 0.95), visible=True)
        _key_loc_rot(orb, 168, loc=(0.0, 2.2, 1.25))
        _key_vis_and_scale(orb, 170, (1.5, 1.5, 1.5), visible=True)
        _key_vis_and_scale(orb, 172, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 200, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 202, loc=(0.95, -1.75, 1.38))
        _key_vis_and_scale(orb, 205, (0.8, 0.8, 0.8), visible=True)
        _key_loc_rot(orb, 215, loc=(0.0, -1.55, 1.42))
        _key_vis_and_scale(orb, 216, (0.01, 0.01, 0.01), visible=False)

    for idx in range(12):
        ang_z = (idx / 12.0) * math.tau
        ang_x = ((idx % 3) - 1) * 0.65
        bolt = _make_lightning_bolt(f"VFX_BlackFlash_{idx}", 2.6, mat_bf_black if idx % 2 == 0 else mat_bf_red, vfx_col, seed=100 + idx)
        _key_loc_rot(bolt, 1, loc=(0.0, 0.2, 1.20), rot=(ang_x, 0.0, ang_z))
        _key_vis_and_scale(bolt, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 176, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 178, (1.15, 1.15, 1.15), visible=True)
        _key_loc_rot(bolt, 186, loc=(0.0, 0.2, 1.20), rot=(ang_x + 0.3, 0.2, ang_z + 0.4))
        _key_vis_and_scale(bolt, 190, (1.45, 1.45, 1.45), visible=True)
        _key_vis_and_scale(bolt, 196, (0.01, 0.01, 0.01), visible=False)

    hp_core = _make_sphere("VFX_HollowPurple_Core", 0.36, mat_purple_core, vfx_col)
    hp_mid = _make_sphere("VFX_HollowPurple_Mid", 0.62, mat_purple_aura, vfx_col)
    hp_aura = _make_sphere("VFX_HollowPurple_Aura", 0.96, mat_purple_aura, vfx_col)
    hp_ring1 = _make_torus_ring("VFX_HollowPurple_Ring1", 1.0, 0.04, mat_purple, vfx_col)
    hp_ring2 = _make_torus_ring("VFX_HollowPurple_Ring2", 1.25, 0.035, mat_cyan, vfx_col)
    for obj in (hp_core, hp_mid, hp_aura, hp_ring1, hp_ring2):
        _key_vis_and_scale(obj, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(obj, 214, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(obj, 215, loc=(0.0, -1.55, 1.42), rot=(0.4, 0.2, 0.0))
        _key_vis_and_scale(obj, 218, (0.85, 0.85, 0.85), visible=True)
        _key_loc_rot(obj, 228, loc=(0.0, 1.1, 1.40), rot=(1.2, 2.5, 1.8))
        _key_vis_and_scale(obj, 228, (1.65, 1.65, 1.65), visible=True)
        _key_loc_rot(obj, 240, loc=(0.0, 4.2, 1.35), rot=(2.8, 5.2, 3.6))
        _key_vis_and_scale(obj, 240, (2.45, 2.45, 2.45), visible=True)
        _key_vis_and_scale(obj, 246, (3.0, 3.0, 3.0), visible=False)

    for idx, rz in enumerate((math.radians(-65), math.radians(-115))):
        sh_sl = _make_crescent_slash(f"VFX_Sukuna_DefenseSlash_{idx}", 1.1, 0.35, 0.03, mat_slash, vfx_col)
        _key_vis_and_scale(sh_sl, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(sh_sl, 221, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(sh_sl, 222, loc=(0.0, 2.8, 1.35), rot=(0.6 if idx == 0 else -0.6, 0.4, rz))
        _key_vis_and_scale(sh_sl, 225, (1.3, 1.3, 1.3), visible=True)
        _key_loc_rot(sh_sl, 240, loc=(0.0, 3.2, 1.35), rot=(0.6 if idx == 0 else -0.6, 0.4, rz))
        _key_vis_and_scale(sh_sl, 240, (1.6, 1.6, 1.6), visible=True)
        _key_vis_and_scale(sh_sl, 245, (0.01, 0.01, 0.01), visible=False)

    # =========================================================================
    # PART 2 VFX (Frames 241 - 480): Mahoraga + Agito Summon -> Rooftop -> Arm Cut!
    # =========================================================================
    # Ten Shadows Pools & Pillars for BOTH Mahoraga (0, 2.2) and Agito (-2.2, 2.4)
    for tag, px, py in (("Maho", 0.0, 2.2), ("Agito", -2.2, 2.4)):
        pool = _make_sphere(f"VFX_ShadowPool_{tag}", 1.0, mat_shadow, vfx_col)
        _key_loc_rot(pool, 1, loc=(px, py, 0.03))
        _key_vis_and_scale(pool, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(pool, 249, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(pool, 255, (2.2, 2.2, 0.05), visible=True)
        _key_vis_and_scale(pool, 278, (2.9, 2.9, 0.06), visible=True)
        _key_vis_and_scale(pool, 286, (0.01, 0.01, 0.01), visible=False)

        pil = _make_sphere(f"VFX_ShadowPillar_{tag}", 1.0, mat_shadow_rim, vfx_col)
        _key_loc_rot(pil, 1, loc=(px, py, 1.6))
        _key_vis_and_scale(pil, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(pil, 256, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(pil, 265, (1.3, 1.3, 2.7), visible=True)
        _key_vis_and_scale(pil, 280, (1.6, 1.6, 3.2), visible=True)
        _key_vis_and_scale(pil, 286, (0.01, 0.01, 0.01), visible=False)

    # Rooftop Agito Lightning Arcs (frames 316-332)
    for idx in range(5):
        bolt = _make_lightning_bolt(f"VFX_Agito_Bolt_{idx}", 3.2, mat_agito_elec, vfx_col, seed=200 + idx)
        _key_loc_rot(bolt, 1, loc=(17.2, 4.4, 15.8), rot=(0.2 * (idx - 2), 0.1, math.radians(-145 + idx * 14)))
        _key_vis_and_scale(bolt, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 315, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 318, (1.1, 1.1, 1.1), visible=True)
        _key_vis_and_scale(bolt, 330, (1.25, 1.25, 1.25), visible=True)
        _key_vis_and_scale(bolt, 333, (0.01, 0.01, 0.01), visible=False)

    # Rooftop Gojo Reversal Red vs Mahoraga (frames 334-348)
    red_r_c = _make_sphere("VFX_RoofRed_Core", 0.32, mat_red, vfx_col)
    red_r_a = _make_sphere("VFX_RoofRed_Aura", 0.56, mat_red_soft, vfx_col)
    for orb in (red_r_c, red_r_a):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 333, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 334, loc=(19.5, 1.5, 15.4))
        _key_vis_and_scale(orb, 337, (1.0, 1.0, 1.0), visible=True)
        _key_loc_rot(orb, 344, loc=(19.5, 4.4, 15.6))
        _key_vis_and_scale(orb, 346, (2.4, 2.4, 2.4), visible=True)
        _key_vis_and_scale(orb, 350, (0.01, 0.01, 0.01), visible=False)

    # Mahoraga Adaptation Golden Ring on Rooftop (frames 350-366)
    adapt_ring = _make_torus_ring("VFX_Adapt_GoldenRing", 1.0, 0.055, mat_gold_vfx, vfx_col)
    _key_loc_rot(adapt_ring, 1, loc=(19.5, 4.6, 17.05))
    _key_vis_and_scale(adapt_ring, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(adapt_ring, 349, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(adapt_ring, 351, (0.6, 0.6, 0.6), visible=True)
    _key_vis_and_scale(adapt_ring, 362, (2.4, 2.4, 0.6), visible=True)
    _key_vis_and_scale(adapt_ring, 366, (2.7, 2.7, 0.01), visible=False)

    # Mahoraga Sword Slash that SEVERS GOJO'S RIGHT ARM! (frames 372-384)
    m_cut_slash = _make_crescent_slash("VFX_Maho_ArmCutSlash", 1.55, 0.45, 0.04, mat_maho_slash, vfx_col)
    _key_vis_and_scale(m_cut_slash, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(m_cut_slash, 371, (0.01, 0.01, 0.01), visible=False)
    _key_loc_rot(m_cut_slash, 372, loc=(19.9, 3.0, 15.8), rot=(math.radians(35), math.radians(-50), math.radians(-90)))
    _key_vis_and_scale(m_cut_slash, 372, (1.0, 1.0, 1.0), visible=True)
    _key_loc_rot(m_cut_slash, 379, loc=(19.9, 1.6, 15.05), rot=(math.radians(35), math.radians(-50), math.radians(-90)))
    _key_vis_and_scale(m_cut_slash, 380, (1.3, 1.3, 1.3), visible=True)
    _key_vis_and_scale(m_cut_slash, 384, (0.01, 0.01, 0.01), visible=False)

    # Crimson Blood / Impact Burst when Gojo's Arm is Severed (frames 376-392)
    arm_burst = _make_sphere("VFX_ArmCut_Burst", 0.35, mat_red, vfx_col)
    _key_loc_rot(arm_burst, 1, loc=(19.95, 1.5, 15.15))
    _key_vis_and_scale(arm_burst, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(arm_burst, 375, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(arm_burst, 377, (1.1, 1.1, 1.1), visible=True)
    _key_vis_and_scale(arm_burst, 384, (1.6, 0.8, 1.2), visible=True)
    _key_vis_and_scale(arm_burst, 390, (0.01, 0.01, 0.01), visible=False)

    # One-Armed Gojo Left-Hand Black Flash vs Agito (frames 442-462)
    for idx in range(8):
        ang_z = (idx / 8.0) * math.tau
        bolt = _make_lightning_bolt(f"VFX_Roof_BlackFlash_{idx}", 2.6, mat_bf_black if idx % 2 == 0 else mat_bf_red, vfx_col, seed=400 + idx)
        _key_loc_rot(bolt, 1, loc=(18.4, 2.2, 15.3), rot=(0.4 * ((idx % 3) - 1), 0.0, ang_z))
        _key_vis_and_scale(bolt, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 441, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 443, (1.2, 1.2, 1.2), visible=True)
        _key_vis_and_scale(bolt, 456, (1.4, 1.4, 1.4), visible=True)
        _key_vis_and_scale(bolt, 462, (0.01, 0.01, 0.01), visible=False)

    # =========================================================================
    # PART 3 VFX (Frames 481 - 720): RCT Regen -> Unlimited Hollow -> World Slash!
    # =========================================================================
    # Reverse Cursed Technique (RCT) Healing Aura on Gojo's Right Arm (frames 492-532)
    rct_core = _make_sphere("VFX_RCT_Core", 0.12, mat_rct_core, vfx_col)
    rct_aura = _make_sphere("VFX_RCT_Aura", 0.28, mat_rct_green, vfx_col)
    for orb in (rct_core, rct_aura):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 491, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 492, loc=(19.82, -1.25, 15.08))
        _key_vis_and_scale(orb, 502, (1.0, 1.0, 1.0), visible=True)
        _key_vis_and_scale(orb, 524, (1.25, 1.25, 1.25), visible=True)
        _key_vis_and_scale(orb, 532, (0.01, 0.01, 0.01), visible=False)

    # Unlimited Hollow Purple above Rooftop (frames 538-610)
    ult_blue = _make_sphere("VFX_Ult_Blue", 0.50, mat_cyan, vfx_col)
    ult_blue_a = _make_sphere("VFX_Ult_BlueAura", 0.88, mat_cyan_soft, vfx_col)
    for orb in (ult_blue, ult_blue_a):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 537, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 538, loc=(19.5, 4.0, 18.2))
        _key_vis_and_scale(orb, 543, (1.2, 1.2, 1.2), visible=True)
        _key_loc_rot(orb, 563, loc=(19.5, 4.0, 17.6))
        _key_vis_and_scale(orb, 563, (1.5, 1.5, 1.5), visible=True)
        _key_vis_and_scale(orb, 565, (0.01, 0.01, 0.01), visible=False)

    ult_red = _make_sphere("VFX_Ult_Red", 0.45, mat_red, vfx_col)
    ult_red_a = _make_sphere("VFX_Ult_RedAura", 0.80, mat_red_soft, vfx_col)
    for orb in (ult_red, ult_red_a):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 547, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 548, loc=(19.5, -1.8, 16.0))
        _key_vis_and_scale(orb, 551, (1.1, 1.1, 1.1), visible=True)
        _key_loc_rot(orb, 563, loc=(19.5, 4.0, 17.6))
        _key_vis_and_scale(orb, 563, (1.45, 1.45, 1.45), visible=True)
        _key_vis_and_scale(orb, 565, (0.01, 0.01, 0.01), visible=False)

    ult_p_core = _make_sphere("VFX_Ult_PurpleCore", 0.68, mat_purple_core, vfx_col)
    ult_p_mid = _make_sphere("VFX_Ult_PurpleMid", 1.05, mat_purple_aura, vfx_col)
    ult_p_ring1 = _make_torus_ring("VFX_Ult_PurpleRing1", 1.3, 0.06, mat_purple, vfx_col)
    ult_p_ring2 = _make_torus_ring("VFX_Ult_PurpleRing2", 1.5, 0.05, mat_cyan, vfx_col)
    for obj in (ult_p_core, ult_p_mid, ult_p_ring1, ult_p_ring2):
        _key_vis_and_scale(obj, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(obj, 563, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(obj, 564, loc=(19.5, 4.0, 17.5), rot=(0.3, 0.4, 0.0))
        _key_vis_and_scale(obj, 566, (1.6, 1.6, 1.6), visible=True)
        _key_loc_rot(obj, 588, loc=(19.5, 4.0, 16.8), rot=(1.8, 3.2, 2.4))
        _key_vis_and_scale(obj, 588, (7.5, 7.5, 7.5), visible=True)
        _key_loc_rot(obj, 610, loc=(19.5, 4.0, 16.5), rot=(3.4, 5.8, 4.6))
        _key_vis_and_scale(obj, 610, (10.5, 10.5, 10.5), visible=False)

    for idx in range(10):
        ang_z = (idx / 10.0) * math.tau
        ang_x = ((idx % 3) - 1) * 0.75
        bolt = _make_lightning_bolt(f"VFX_UltLightning_{idx}", 5.8, mat_purple if idx % 2 == 0 else mat_purple_core, vfx_col, seed=500 + idx)
        _key_loc_rot(bolt, 1, loc=(19.5, 4.0, 17.5), rot=(ang_x, 0.0, ang_z))
        _key_vis_and_scale(bolt, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 563, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 567, (1.4, 1.4, 1.4), visible=True)
        _key_loc_rot(bolt, 595, loc=(19.5, 4.0, 17.0), rot=(ang_x + 0.4, 0.3, ang_z + 0.6))
        _key_vis_and_scale(bolt, 608, (2.2, 2.2, 2.2), visible=False)

    # WORLD CUTTING SLASH (Frames 666-684): Razor-sharp spatial crescent slicing right through Gojo's waist!
    ws_core = _make_crescent_slash("VFX_WorldSlash_Core", 2.2, 0.45, 0.04, mat_world_black, vfx_col)
    ws_edge = _make_crescent_slash("VFX_WorldSlash_Edge", 2.25, 0.68, 0.025, mat_world_edge, vfx_col)
    for obj in (ws_core, ws_edge):
        _key_vis_and_scale(obj, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(obj, 665, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(obj, 666, loc=(19.5, 6.8, 15.17), rot=(0.25, 0.15, math.radians(-90)))
        _key_vis_and_scale(obj, 667, (0.9, 0.9, 0.9), visible=True)
        _key_loc_rot(obj, 674, loc=(19.5, 3.1, 15.17), rot=(0.25, 0.15, math.radians(-90)))
        _key_vis_and_scale(obj, 674, (1.25, 1.25, 1.1), visible=True)
        _key_loc_rot(obj, 682, loc=(19.5, -1.5, 15.17), rot=(0.25, 0.15, math.radians(-90)))
        _key_vis_and_scale(obj, 684, (1.4, 1.4, 0.01), visible=False)

    # Crimson bisection flash at Gojo's waist (frames 673-690)
    kk_flash = _make_sphere("VFX_KitKat_Flash", 0.45, mat_red, vfx_col)
    _key_loc_rot(kk_flash, 1, loc=(19.5, 0.5, 15.17))
    _key_vis_and_scale(kk_flash, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(kk_flash, 672, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(kk_flash, 674, (1.6, 1.6, 0.5), visible=True)
    _key_vis_and_scale(kk_flash, 688, (0.01, 0.01, 0.01), visible=False)

    return vfx_col
