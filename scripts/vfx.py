
"""Cursed Energy VFX: Six Eyes aura, Infinity barrier, Lapse Blue, Reversal Red, Hollow Purple, Dismantle slashes, Black Flash & shockwaves."""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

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
    """Build a sharp curved anime Dismantle/Cleave slash crescent blade."""
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    segs = 16
    arc = math.radians(130)
    top_v = []
    bot_v = []
    back_v = []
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
    """Build a jagged anime lightning shard."""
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


def _make_shockwave_ring(name, mat, col):
    ring = _make_torus_ring(name, 1.0, 0.045, mat, col, segs=32)
    return ring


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

    # 1. Infinity Barrier Dome around Gojo (Beat 3: frames 96-126)
    inf_dome = _make_sphere("VFX_Infinity_Dome", 1.25, mat_cyan_soft, vfx_col, segs=24, rings=16)
    _key_loc_rot(inf_dome, 1, loc=(0, -1.8, 1.05))
    _key_vis_and_scale(inf_dome, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(inf_dome, 95, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(inf_dome, 98, (1.0, 1.0, 1.0), visible=True)
    _key_vis_and_scale(inf_dome, 124, (1.08, 1.08, 1.08), visible=True)
    _key_vis_and_scale(inf_dome, 127, (0.01, 0.01, 0.01), visible=False)

    # 2. Sukuna Dismantle Slash Blades (Beat 3: frames 94-120, plus finale shield 218-240)
    slash_specs = [
        (94, 108, (0.3, 3.4, 1.35), (0.15, -0.7, 1.25), (0.3, 0.0, math.radians(-110))),
        (96, 110, (-0.4, 3.4, 1.15), (-0.2, -0.6, 1.05), (-0.5, 0.2, math.radians(-70))),
        (99, 113, (0.5, 3.5, 1.55), (0.25, -0.7, 1.40), (0.2, -0.3, math.radians(-95))),
        (102, 116, (-0.2, 3.5, 0.90), (-0.1, -0.65, 0.90), (-0.4, 0.1, math.radians(-85))),
        (105, 119, (0.1, 3.5, 1.70), (0.05, -0.7, 1.55), (0.6, 0.2, math.radians(-90))),
        (108, 122, (-0.5, 3.5, 1.30), (-0.25, -0.65, 1.15), (-0.2, -0.4, math.radians(-100))),
    ]
    for idx, (f0, f1, p0, p1, rot) in enumerate(slash_specs):
        sl = _make_crescent_slash(f"VFX_Dismantle_{idx}", 0.85, 0.30, 0.025, mat_slash, vfx_col)
        _key_vis_and_scale(sl, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(sl, f0 - 1, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(sl, f0, loc=p0, rot=rot)
        _key_vis_and_scale(sl, f0, (0.9, 0.9, 0.9), visible=True)
        _key_loc_rot(sl, f1, loc=p1, rot=rot)
        _key_vis_and_scale(sl, f1, (1.15, 1.15, 1.15), visible=True)
        # Deflect / scatter off Infinity
        _key_loc_rot(sl, f1 + 4, loc=(p1[0] + (1.8 if idx % 2 == 0 else -1.8), p1[1] - 1.2, p1[2] + 0.8), rot=(rot[0] + 0.8, rot[1] + 0.5, rot[2]))
        _key_vis_and_scale(sl, f1 + 5, (0.01, 0.01, 0.01), visible=False)

    # 3. Taijutsu Impact Shockwave Rings (Beat 2 & Beat 4)
    shock_events = [
        (40, (0.0, 0.0, 1.25), (math.radians(85), 0, 0), 1.4),
        (48, (0.0, 0.1, 1.15), (math.radians(80), 0.3, 0), 1.6),
        (82, (0.0, 0.4, 1.35), (math.radians(88), -0.3, 0), 2.2),
        (178, (0.0, 0.2, 1.20), (math.radians(75), 0.2, 0), 4.2),
        (182, (0.0, 0.2, 1.20), (math.radians(15), 0.4, 0), 5.0),
    ]
    for idx, (f_hit, loc, rot, max_s) in enumerate(shock_events):
        ring = _make_shockwave_ring(f"VFX_Shockwave_{idx}", mat_shock, vfx_col)
        _key_loc_rot(ring, 1, loc=loc, rot=rot)
        _key_vis_and_scale(ring, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(ring, f_hit - 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(ring, f_hit, (0.25, 0.25, 0.25), visible=True)
        _key_vis_and_scale(ring, f_hit + 7, (max_s, max_s, max_s * 0.4), visible=True)
        _key_vis_and_scale(ring, f_hit + 9, (max_s * 1.1, max_s * 1.1, 0.01), visible=False)

    # 4. Cursed Technique Lapse: Blue (frames 128-154 & 200-216)
    blue_core = _make_sphere("VFX_Blue_Orb", 0.32, mat_cyan, vfx_col)
    blue_aura = _make_sphere("VFX_Blue_Aura", 0.55, mat_cyan_soft, vfx_col)
    for orb, scl in ((blue_core, 1.0), (blue_aura, 1.0)):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 127, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 128, loc=(0.35, -1.0, 1.35))
        _key_vis_and_scale(orb, 132, (1.1 * scl, 1.1 * scl, 1.1 * scl), visible=True)
        _key_loc_rot(orb, 146, loc=(0.0, 3.0, 1.45))
        _key_vis_and_scale(orb, 148, (1.7 * scl, 1.7 * scl, 1.7 * scl), visible=True)
        _key_vis_and_scale(orb, 152, (0.01, 0.01, 0.01), visible=False)
        # Re-appear on Gojo's left hand to merge into Hollow Purple
        _key_vis_and_scale(orb, 200, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 202, loc=(-0.95, -1.75, 1.38))
        _key_vis_and_scale(orb, 205, (0.8 * scl, 0.8 * scl, 0.8 * scl), visible=True)
        _key_loc_rot(orb, 215, loc=(0.0, -1.55, 1.42))
        _key_vis_and_scale(orb, 216, (0.01, 0.01, 0.01), visible=False)

    # 5. Cursed Technique Reversal: Red (frames 155-172 & 200-216)
    red_core = _make_sphere("VFX_Red_Orb", 0.24, mat_red, vfx_col)
    red_aura = _make_sphere("VFX_Red_Aura", 0.44, mat_red_soft, vfx_col)
    for orb, scl in ((red_core, 1.0), (red_aura, 1.0)):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 155, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 156, loc=(0.35, -1.6, 1.38))
        _key_vis_and_scale(orb, 160, (0.95 * scl, 0.95 * scl, 0.95 * scl), visible=True)
        _key_loc_rot(orb, 168, loc=(0.0, 2.2, 1.25))
        _key_vis_and_scale(orb, 170, (1.5 * scl, 1.5 * scl, 1.5 * scl), visible=True)
        _key_vis_and_scale(orb, 172, (0.01, 0.01, 0.01), visible=False)
        # Re-appear on Gojo's right hand to merge into Hollow Purple
        _key_vis_and_scale(orb, 200, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 202, loc=(0.95, -1.75, 1.38))
        _key_vis_and_scale(orb, 205, (0.8 * scl, 0.8 * scl, 0.8 * scl), visible=True)
        _key_loc_rot(orb, 215, loc=(0.0, -1.55, 1.42))
        _key_vis_and_scale(orb, 216, (0.01, 0.01, 0.01), visible=False)

    # 6. BLACK FLASH Lightning Bolts (frames 177-196)
    for idx in range(12):
        ang_z = (idx / 12.0) * math.tau
        ang_x = ((idx % 3) - 1) * 0.65
        mat_l = mat_bf_black if idx % 2 == 0 else mat_bf_red
        bolt = _make_lightning_bolt(f"VFX_BlackFlash_{idx}", 2.6, mat_l, vfx_col, seed=100 + idx)
        _key_loc_rot(bolt, 1, loc=(0.0, 0.2, 1.20), rot=(ang_x, 0.0, ang_z))
        _key_vis_and_scale(bolt, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 176, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 178, (1.15, 1.15, 1.15), visible=True)
        _key_loc_rot(bolt, 186, loc=(0.0, 0.2, 1.20), rot=(ang_x + 0.3, 0.2, ang_z + 0.4))
        _key_vis_and_scale(bolt, 190, (1.45, 1.45, 1.45), visible=True)
        _key_vis_and_scale(bolt, 196, (0.01, 0.01, 0.01), visible=False)

    # 7. HOLLOW PURPLE Finale (frames 215-240)
    hp_core = _make_sphere("VFX_HollowPurple_Core", 0.36, mat_purple_core, vfx_col)
    hp_mid = _make_sphere("VFX_HollowPurple_Mid", 0.62, mat_purple_aura, vfx_col)
    hp_aura = _make_sphere("VFX_HollowPurple_Aura", 0.96, mat_purple_aura, vfx_col)
    hp_ring1 = _make_torus_ring("VFX_HollowPurple_Ring1", 1.0, 0.04, mat_purple, vfx_col)
    hp_ring2 = _make_torus_ring("VFX_HollowPurple_Ring2", 1.25, 0.035, mat_cyan, vfx_col)

    for obj, base_s in ((hp_core, 1.0), (hp_mid, 1.0), (hp_aura, 1.0), (hp_ring1, 1.0), (hp_ring2, 1.0)):
        _key_vis_and_scale(obj, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(obj, 214, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(obj, 215, loc=(0.0, -1.55, 1.42), rot=(0.4, 0.2, 0.0))
        _key_vis_and_scale(obj, 218, (0.85 * base_s, 0.85 * base_s, 0.85 * base_s), visible=True)
        _key_loc_rot(obj, 228, loc=(0.0, 1.1, 1.40), rot=(1.2, 2.5, 1.8))
        _key_vis_and_scale(obj, 228, (1.65 * base_s, 1.65 * base_s, 1.65 * base_s), visible=True)
        _key_loc_rot(obj, 240, loc=(0.0, 4.2, 1.35), rot=(2.8, 5.2, 3.6))
        _key_vis_and_scale(obj, 240, (2.45 * base_s, 2.45 * base_s, 2.45 * base_s), visible=True)
        # Dissipate cleanly as Part 2 begins (smoke clears for Mahoraga summoning)
        _key_vis_and_scale(obj, 246, (3.2 * base_s, 3.2 * base_s, 3.2 * base_s), visible=False)

    # Sukuna's desperate X-slash defense on frames 222-245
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
    # PART 2 VFX (Frames 241 - 480): TEN SHADOWS MAHORAGA -> UNLIMITED HOLLOW
    # =========================================================================
    mat_shadow = make_emission_material("VFX_TenShadows", (0.12, 0.04, 0.22), strength=1.8, alpha=0.88)
    mat_shadow_rim = make_fresnel_aura_material("VFX_Shadow_Aura", (0.45, 0.16, 0.85), strength=3.6, max_alpha=0.82, power=0.45)
    mat_gold_vfx = make_emission_material("VFX_AdaptGold", (1.0, 0.82, 0.22), strength=5.0)
    mat_maho_slash = make_emission_material("VFX_MahoSlash", (1.0, 0.92, 0.68), strength=4.2)

    # 8. Ten Shadows Summoning Pool & Dark Shadow Pillar (frames 250-284)
    shadow_pool = _make_sphere("VFX_ShadowPool", 1.0, mat_shadow, vfx_col)
    _key_loc_rot(shadow_pool, 1, loc=(0.0, 2.2, 0.03))
    _key_vis_and_scale(shadow_pool, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(shadow_pool, 249, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(shadow_pool, 255, (2.4, 2.4, 0.05), visible=True)
    _key_vis_and_scale(shadow_pool, 278, (3.2, 3.2, 0.06), visible=True)
    _key_vis_and_scale(shadow_pool, 286, (0.01, 0.01, 0.01), visible=False)

    shadow_pillar = _make_sphere("VFX_ShadowPillar", 1.0, mat_shadow_rim, vfx_col)
    _key_loc_rot(shadow_pillar, 1, loc=(0.0, 2.2, 1.6))
    _key_vis_and_scale(shadow_pillar, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(shadow_pillar, 256, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(shadow_pillar, 265, (1.4, 1.4, 2.8), visible=True)
    _key_vis_and_scale(shadow_pillar, 280, (1.8, 1.8, 3.4), visible=True)
    _key_vis_and_scale(shadow_pillar, 286, (0.01, 0.01, 0.01), visible=False)

    # 9. Mahoraga Sword of Extermination Slashes (Beat 7: 300-314 & Beat 8: 382-396)
    for idx, (f0, f1, p0, p1, rot) in enumerate([
        (300, 312, (0.3, -0.5, 2.0), (-0.4, -2.5, 1.2), (math.radians(35), math.radians(-55), math.radians(-90))),
        (382, 394, (0.2, -0.8, 1.9), (0.0, -3.8, 1.1), (math.radians(-25), math.radians(60), math.radians(-90))),
    ]):
        ms = _make_crescent_slash(f"VFX_MahoSlash_{idx}", 1.45, 0.45, 0.04, mat_maho_slash, vfx_col)
        _key_vis_and_scale(ms, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(ms, f0 - 1, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(ms, f0, loc=p0, rot=rot)
        _key_vis_and_scale(ms, f0, (1.0, 1.0, 1.0), visible=True)
        _key_loc_rot(ms, f1, loc=p1, rot=rot)
        _key_vis_and_scale(ms, f1, (1.35, 1.35, 1.35), visible=True)
        _key_vis_and_scale(ms, f1 + 3, (0.01, 0.01, 0.01), visible=False)

    # 10. Sukuna 2v1 Flanking Dismantle Slashes (frames 322-336)
    for idx, (f0, p0, p1, rz) in enumerate([
        (322, (1.1, -1.6, 1.3), (-0.6, -2.6, 1.25), math.radians(-145)),
        (326, (1.2, -1.7, 1.5), (-0.8, -2.7, 1.40), math.radians(-135)),
    ]):
        fl = _make_crescent_slash(f"VFX_FlankSlash_{idx}", 0.9, 0.30, 0.03, mat_slash, vfx_col)
        _key_vis_and_scale(fl, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(fl, f0 - 1, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(fl, f0, loc=p0, rot=(0.2, 0.0, rz))
        _key_vis_and_scale(fl, f0, (1.0, 1.0, 1.0), visible=True)
        _key_loc_rot(fl, f0 + 9, loc=p1, rot=(0.2, 0.0, rz))
        _key_vis_and_scale(fl, f0 + 11, (0.01, 0.01, 0.01), visible=False)

    # 11. Gojo Point-Blank Reversal Red Blast vs Mahoraga (frames 342-356)
    red2_core = _make_sphere("VFX_Red2_Core", 0.32, mat_red, vfx_col)
    red2_aura = _make_sphere("VFX_Red2_Aura", 0.58, mat_red_soft, vfx_col)
    for orb in (red2_core, red2_aura):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 341, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 342, loc=(0.0, -2.5, 1.38))
        _key_vis_and_scale(orb, 345, (1.0, 1.0, 1.0), visible=True)
        _key_loc_rot(orb, 351, loc=(0.0, -0.4, 1.65))
        _key_vis_and_scale(orb, 353, (2.6, 2.6, 2.6), visible=True)
        _key_vis_and_scale(orb, 357, (0.01, 0.01, 0.01), visible=False)

    # 12. Mahoraga Adaptation Golden Ring (frames 358-374 above wheel at z=3.0m)
    adapt_ring = _make_torus_ring("VFX_Adapt_GoldenRing", 1.0, 0.055, mat_gold_vfx, vfx_col)
    _key_loc_rot(adapt_ring, 1, loc=(0.0, 0.4, 3.05))
    _key_vis_and_scale(adapt_ring, 1, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(adapt_ring, 357, (0.01, 0.01, 0.01), visible=False)
    _key_vis_and_scale(adapt_ring, 359, (0.55, 0.55, 0.55), visible=True)
    _key_vis_and_scale(adapt_ring, 370, (2.2, 2.2, 0.6), visible=True)
    _key_vis_and_scale(adapt_ring, 374, (2.5, 2.5, 0.01), visible=False)

    # Shockwaves for Part 2 (Mahoraga landing 280, Red hit 351, Mahoraga slam 386, Ult Purple 439)
    for idx, (f_hit, loc, max_s) in enumerate([
        (280, (0.0, 2.2, 0.15), 3.6),
        (351, (0.0, -0.4, 1.65), 3.2),
        (386, (0.0, -2.0, 0.25), 4.5),
        (439, (0.0, 0.5, 3.6), 9.5),
    ]):
        ring = _make_shockwave_ring(f"VFX_Shockwave_P2_{idx}", mat_shock, vfx_col)
        _key_loc_rot(ring, 1, loc=loc, rot=(0.2, 0.1, 0.0))
        _key_vis_and_scale(ring, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(ring, f_hit - 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(ring, f_hit, (0.3, 0.3, 0.3), visible=True)
        _key_vis_and_scale(ring, f_hit + 10, (max_s, max_s, max_s * 0.4), visible=True)
        _key_vis_and_scale(ring, f_hit + 13, (max_s * 1.1, max_s * 1.1, 0.01), visible=False)

    # 13. UNLIMITED HOLLOW PURPLE SUPERNOVA (frames 410-480)
    ult_blue = _make_sphere("VFX_Ult_Blue", 0.48, mat_cyan, vfx_col)
    ult_blue_a = _make_sphere("VFX_Ult_BlueAura", 0.85, mat_cyan_soft, vfx_col)
    for orb in (ult_blue, ult_blue_a):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 409, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 412, loc=(0.0, 0.5, 4.3))
        _key_vis_and_scale(orb, 416, (1.1, 1.1, 1.1), visible=True)
        _key_loc_rot(orb, 438, loc=(0.0, 0.5, 3.65))
        _key_vis_and_scale(orb, 438, (1.4, 1.4, 1.4), visible=True)
        _key_vis_and_scale(orb, 440, (0.01, 0.01, 0.01), visible=False)

    ult_red = _make_sphere("VFX_Ult_Red", 0.42, mat_red, vfx_col)
    ult_red_a = _make_sphere("VFX_Ult_RedAura", 0.78, mat_red_soft, vfx_col)
    for orb in (ult_red, ult_red_a):
        _key_vis_and_scale(orb, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(orb, 421, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(orb, 422, loc=(0.0, -3.5, 2.2))
        _key_vis_and_scale(orb, 425, (1.0, 1.0, 1.0), visible=True)
        _key_loc_rot(orb, 438, loc=(0.0, 0.5, 3.65))
        _key_vis_and_scale(orb, 438, (1.35, 1.35, 1.35), visible=True)
        _key_vis_and_scale(orb, 440, (0.01, 0.01, 0.01), visible=False)

    ult_p_core = _make_sphere("VFX_Ult_PurpleCore", 0.65, mat_purple_core, vfx_col)
    ult_p_mid = _make_sphere("VFX_Ult_PurpleMid", 1.0, mat_purple_aura, vfx_col)
    ult_p_ring1 = _make_torus_ring("VFX_Ult_PurpleRing1", 1.25, 0.06, mat_purple, vfx_col)
    ult_p_ring2 = _make_torus_ring("VFX_Ult_PurpleRing2", 1.45, 0.05, mat_cyan, vfx_col)
    for obj in (ult_p_core, ult_p_mid, ult_p_ring1, ult_p_ring2):
        _key_vis_and_scale(obj, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(obj, 438, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(obj, 439, loc=(0.0, 0.5, 3.6), rot=(0.3, 0.4, 0.0))
        _key_vis_and_scale(obj, 440, (1.2, 1.2, 1.2), visible=True)
        _key_loc_rot(obj, 460, loc=(0.0, 0.5, 3.2), rot=(1.8, 3.2, 2.4))
        _key_vis_and_scale(obj, 460, (4.8, 4.8, 4.8), visible=True)
        _key_loc_rot(obj, 480, loc=(0.0, 0.5, 2.6), rot=(3.4, 5.8, 4.6))
        _key_vis_and_scale(obj, 480, (9.0, 9.0, 9.0), visible=True)

    for idx in range(10):
        ang_z = (idx / 10.0) * math.tau
        ang_x = ((idx % 3) - 1) * 0.75
        bolt = _make_lightning_bolt(f"VFX_UltLightning_{idx}", 5.5, mat_purple if idx % 2 == 0 else mat_purple_core, vfx_col, seed=300 + idx)
        _key_loc_rot(bolt, 1, loc=(0.0, 0.5, 3.6), rot=(ang_x, 0.0, ang_z))
        _key_vis_and_scale(bolt, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 438, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(bolt, 441, (1.2, 1.2, 1.2), visible=True)
        _key_loc_rot(bolt, 462, loc=(0.0, 0.5, 3.4), rot=(ang_x + 0.4, 0.3, ang_z + 0.6))
        _key_vis_and_scale(bolt, 480, (2.2, 2.2, 2.2), visible=True)

    return vfx_col
