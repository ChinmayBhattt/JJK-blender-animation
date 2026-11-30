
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

    # Sukuna's desperate X-slash defense on frames 222-240
    for idx, rz in enumerate((math.radians(-65), math.radians(-115))):
        sh_sl = _make_crescent_slash(f"VFX_Sukuna_DefenseSlash_{idx}", 1.1, 0.35, 0.03, mat_slash, vfx_col)
        _key_vis_and_scale(sh_sl, 1, (0.01, 0.01, 0.01), visible=False)
        _key_vis_and_scale(sh_sl, 221, (0.01, 0.01, 0.01), visible=False)
        _key_loc_rot(sh_sl, 222, loc=(0.0, 2.8, 1.35), rot=(0.6 if idx == 0 else -0.6, 0.4, rz))
        _key_vis_and_scale(sh_sl, 225, (1.3, 1.3, 1.3), visible=True)
        _key_loc_rot(sh_sl, 240, loc=(0.0, 3.2, 1.35), rot=(0.6 if idx == 0 else -0.6, 0.4, rz))
        _key_vis_and_scale(sh_sl, 240, (1.6, 1.6, 1.6), visible=True)

    return vfx_col
