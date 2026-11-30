"""Sculpted stylized anime Gojo Satoru and Ryomen Sukuna rigs matching close-up references."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

from materials import (
    get_or_create_collection,
    link_to_collection,
    make_toon_material,
    make_face_toon_material,
    add_toon_outline,
)


def _create_bmesh_obj(name, bm, mat, arm_obj, bone_name, col, smooth=True, outline=True, outline_thickness=0.006, subdiv=0):
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_to_collection(obj, col)

    obj.parent = arm_obj
    vg = obj.vertex_groups.new(name=bone_name)
    if len(mesh.vertices) > 0:
        vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    arm_mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = arm_obj

    if subdiv > 0:
        sub = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        sub.levels = subdiv
        sub.render_levels = subdiv

    if outline:
        add_toon_outline(obj, thickness=outline_thickness)

    return obj


def _bm_tapered_limb(p0, p1, r0, r1, segs=14, rings=5, cap_ends=True, bulge_amt=0.08):
    bm = bmesh.new()
    v0 = Vector(p0)
    v1 = Vector(p1)
    axis = v1 - v0
    if axis.length < 1e-5:
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=8, radius=r0)
        bmesh.ops.translate(bm, verts=bm.verts, vec=v0)
        return bm

    z_dir = axis.normalized()
    up = Vector((0, 1, 0)) if abs(z_dir.y) < 0.9 else Vector((1, 0, 0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    ring_verts = []
    for i in range(rings + 1):
        t = i / rings
        pos = v0.lerp(v1, t)
        bulge = 1.0 + bulge_amt * math.sin(t * math.pi)
        r = (r0 * (1 - t) + r1 * t) * bulge
        verts = []
        for s in range(segs):
            ang = (s / segs) * math.tau
            pt = pos + (x_dir * math.cos(ang) + y_dir * math.sin(ang)) * r
            verts.append(bm.verts.new(pt))
        ring_verts.append(verts)

    for i in range(rings):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ring_verts[i][s], ring_verts[i][sn], ring_verts[i + 1][sn], ring_verts[i + 1][s]))

    if cap_ends:
        c0 = bm.verts.new(v0 - z_dir * (r0 * 0.65))
        c1 = bm.verts.new(v1 + z_dir * (r1 * 0.65))
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ring_verts[0][sn], ring_verts[0][s], c0))
            bm.faces.new((ring_verts[-1][s], ring_verts[-1][sn], c1))
    return bm


def _bm_ellipsoid(center, radii, segs=16, rings=12):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=radii, verts=bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    return bm


def _bm_hair_lock(points, widths, thickness_ratio=0.55):
    """Build a sculpted curved diamond-section anime hair lock along 3D polyline points."""
    bm = bmesh.new()
    n = len(points)
    rings = []
    for i in range(n - 1):
        p = Vector(points[i])
        nxt = Vector(points[i + 1])
        prv = Vector(points[i - 1]) if i > 0 else p
        tangent = (nxt - prv).normalized()
        # Orient wide face outward/radially from head center ~(0, 0, 1.72)
        radial = (p - Vector((0, -0.02, 1.72)))
        if radial.length < 1e-4:
            radial = Vector((0, 1, 0))
        radial.normalize()
        side = tangent.cross(radial)
        if side.length < 1e-4:
            side = Vector((1, 0, 0))
        side.normalize()
        thick_dir = side.cross(tangent).normalized()

        w = widths[i]
        th = w * thickness_ratio
        # 4-point crisp diamond blade cross-section
        rings.append([
            bm.verts.new(p + side * w),
            bm.verts.new(p + thick_dir * th),
            bm.verts.new(p - side * w),
            bm.verts.new(p - thick_dir * th),
        ])

    tip = bm.verts.new(Vector(points[-1]))
    bm.faces.new(rings[0][::-1])
    for i in range(len(rings) - 1):
        for s in range(4):
            sn = (s + 1) % 4
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    for s in range(4):
        sn = (s + 1) % 4
        bm.faces.new((rings[-1][s], rings[-1][sn], tip))
    return bm


def _merge_bmeshes(bm_list):
    out = bmesh.new()
    for sub in bm_list:
        m = bpy.data.meshes.new("_tmp_merge")
        sub.to_mesh(m)
        sub.free()
        out.from_mesh(m)
        bpy.data.meshes.remove(m)
    return out


def _build_armature(name, height_scale, col, include_wheel=False):
    """Build standard humanoid bone hierarchy facing +Y."""
    s = height_scale
    arm_data = bpy.data.armatures.new(name + "_Armature")
    arm_obj = bpy.data.objects.new(name, arm_data)
    link_to_collection(arm_obj, col)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None, connected=False):
        b = eb.new(bname)
        b.head = Vector(head) * s
        b.tail = Vector(tail) * s
        if parent:
            b.parent = parent
            b.use_connect = connected
        return b

    root = add_bone("root", (0, 0, 0), (0, 0.25, 0))
    pelvis = add_bone("pelvis", (0, 0, 0.95), (0, 0, 1.07), root)
    spine = add_bone("spine", (0, 0, 1.07), (0, 0, 1.29), pelvis, True)
    chest = add_bone("chest", (0, 0, 1.29), (0, 0, 1.50), spine, True)
    neck = add_bone("neck", (0, 0, 1.50), (0, 0, 1.58), chest, True)
    head = add_bone("head", (0, 0, 1.58), (0, 0, 1.84), neck, True)
    if include_wheel:
        # Wheel hovers above & slightly behind head; local +Y points straight up +Z so Y-twist spins the wheel!
        add_bone("wheel", (0, -0.05, 1.98), (0, -0.05, 2.20), chest, False)

    for side, sx in (("L", -1.0), ("R", 1.0)):
        sh = add_bone(f"shoulder.{side}", (sx * 0.06, 0, 1.44), (sx * 0.175, 0, 1.43), chest)
        ua = add_bone(f"upper_arm.{side}", (sx * 0.175, 0, 1.43), (sx * 0.34, 0.02, 1.21), sh, True)
        fa = add_bone(f"forearm.{side}", (sx * 0.34, 0.02, 1.21), (sx * 0.42, 0.12, 0.99), ua, True)
        add_bone(f"hand.{side}", (sx * 0.42, 0.12, 0.99), (sx * 0.44, 0.16, 0.87), fa, True)

    for side, sx in (("L", -1.0), ("R", 1.0)):
        th = add_bone(f"thigh.{side}", (sx * 0.10, 0, 0.94), (sx * 0.11, 0.01, 0.50), pelvis)
        sh_leg = add_bone(f"shin.{side}", (sx * 0.11, 0.01, 0.50), (sx * 0.11, -0.02, 0.08), th, True)
        add_bone(f"foot.{side}", (sx * 0.11, -0.02, 0.08), (sx * 0.11, 0.16, 0.02), sh_leg, True)

    bpy.ops.object.mode_set(mode="OBJECT")
    for pbone in arm_obj.pose.bones:
        pbone.rotation_mode = "XYZ"
    return arm_obj


def _build_sculpted_anime_head(prefix, arm_obj, s, mat_face, mat_skin, col):
    """Build a sculpted anime head with V-jaw, 3D nose ridge, ears, and planar frontal UV mapping."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")

    z_mid = 1.712
    rz = 0.148
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Base anime head silhouette (strong masculine anime jaw)
        rx = 0.102
        ry = 0.112
        if nz < 0.05:
            t = max(0.0, (0.05 - nz) / 1.05)
            # Keep cheekbones & jaw broad down to t=0.5, then taper cleanly to anime chin
            jaw = 1.0 - (t ** 1.75) * 0.56
            rx *= jaw
            ry *= max(0.55, 1.0 - (t ** 1.85) * 0.45)
        if ny > 0.0:
            ry *= 0.93
            if nz < -0.15:
                ny += 0.08 * max(0.0, (-0.15 - nz)) * math.exp(-(nx * 3.0) ** 2)

        x = nx * rx
        y = ny * ry
        z = z_mid + nz * rz

        # Sculpt integrated 3D anime nose bridge + sharp tip (front face only)
        if ny > 0.25 and abs(nx) < 0.26 and -0.52 < nz < 0.10:
            # Nose peaks at nz = -0.36 (z ~ 1.662)
            ridge_x = math.exp(-(nx / 0.105) ** 2)
            if nz >= -0.36:
                ridge_z = max(0.0, 1.0 - abs(nz + 0.36) / 0.46)
            else:
                ridge_z = max(0.0, 1.0 - abs(nz + 0.36) / 0.14)
            y += 0.022 * ridge_x * (ridge_z ** 0.85)

        v.co = Vector((x * s, y * s, z * s))

    # Assign distortion-free frontal planar UV coordinates matching face_textures.py
    for face in bm.faces:
        is_front = sum(l.vert.co.y for l in face.loops) / len(face.loops) > 0.01 * s
        for loop in face.loops:
            if is_front:
                vx, _, vz = loop.vert.co
                u = 0.5 + (vx / (0.245 * s))
                v_uv = (vz - 1.565 * s) / (0.300 * s)
                loop[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v_uv)))
            else:
                # Sample pure skin corner on back of head
                loop[uv_layer].uv = (0.04, 0.96)

    _create_bmesh_obj(
        f"{prefix}_Head",
        bm,
        mat_face,
        arm_obj,
        "head",
        col,
        smooth=True,
        outline=True,
        outline_thickness=0.0045,
        subdiv=1,
    )

    # Stylized anime ears
    for side, sx in (("L", -1), ("R", 1)):
        bm_ear = _bm_ellipsoid((sx * 0.095 * s, -0.010 * s, 1.695 * s), (0.015 * s, 0.022 * s, 0.036 * s), segs=12, rings=8)
        _create_bmesh_obj(f"{prefix}_Ear_{side}", bm_ear, mat_skin, arm_obj, "head", col, smooth=True, outline=True, outline_thickness=0.0035)


def _build_sukuna_hair(arm_obj, s, mat_hair, col):
    """Build Megumi-Sukuna's rounded dome spiky slate-black hair + forehead wisps (Image 1)."""
    locks = []
    # Rounded dome hair base hugging skull
    locks.append(_bm_ellipsoid((0, -0.022 * s, 1.780 * s), (0.116 * s, 0.118 * s, 0.108 * s), segs=22, rings=14))

    # Crisp sharp triangular spikes arranged on a true rounded spherical dome (no flat top!)
    center = Vector((0, -0.022, 1.775))
    for ring_idx, (elev_deg, count, len_scale) in enumerate([
        (12, 22, 1.02),
        (32, 20, 1.08),
        (54, 16, 1.05),
        (74, 10, 0.98),
    ]):
        elev = math.radians(elev_deg)
        for i in range(count):
            az = (i / count) * math.tau + ring_idx * 0.22
            dir_v = Vector((
                math.cos(elev) * math.cos(az),
                math.cos(elev) * math.sin(az),
                math.sin(elev),
            ))
            # Leave front forehead clear below hairline
            if dir_v.y > 0.42 and elev_deg < 48:
                continue
            jitter = 1.0 + 0.12 * math.sin(i * 3.7 + ring_idx * 1.9)
            r_in = 0.088
            r_mid = 0.132 * len_scale
            r_tip = 0.172 * len_scale * jitter
            p0 = (center + dir_v * (r_in * 0.85)) * s
            p1 = (center + dir_v * r_in) * s
            p2 = (center + dir_v * r_mid) * s
            p3 = (center + dir_v * r_tip) * s
            locks.append(_bm_hair_lock([p0, p1, p2, p3], [0.017 * s, 0.014 * s, 0.008 * s]))

    # Temple sideburns & delicate forehead hairline wisps (Image 1)
    for sx in (-1, 1):
        for kz, tz in ((1.75, 1.70), (1.71, 1.66)):
            p0 = Vector((sx * 0.094, 0.012, kz)) * s
            p1 = Vector((sx * 0.110, 0.020, kz - 0.01)) * s
            p2 = Vector((sx * 0.116, 0.012, tz)) * s
            locks.append(_bm_hair_lock([p0, p1, p2], [0.014 * s, 0.008 * s]))
    for fx in (-0.056, -0.028, 0.0, 0.028, 0.056):
        p0 = Vector((fx, 0.058, 1.810)) * s
        p1 = Vector((fx * 1.04, 0.088, 1.795)) * s
        p2 = Vector((fx * 1.08, 0.092, 1.775)) * s
        locks.append(_bm_hair_lock([p0, p1, p2], [0.009 * s, 0.004 * s]))

    bm_all = _merge_bmeshes(locks)
    _create_bmesh_obj("Sukuna_Hair", bm_all, mat_hair, arm_obj, "head", col, smooth=True, outline=True, outline_thickness=0.004)


def _build_gojo_hair(arm_obj, s, mat_hair, col):
    """Build Gojo's lush white/lavender swept-back locks + sweeping brow bangs (Image 2)."""
    locks = []
    locks.append(_bm_ellipsoid((0, -0.015 * s, 1.768 * s), (0.106 * s, 0.116 * s, 0.105 * s), segs=22, rings=14))
    locks.append(_bm_ellipsoid((0, -0.035 * s, 1.715 * s), (0.100 * s, 0.100 * s, 0.095 * s), segs=18, rings=12))

    # Sleek swept-back tousled locks hugging closer to the head curve (Image 2!)
    crown_specs = [
        ((0.00, 0.06, 1.84), (0.01, 0.01, 1.88), (0.02, -0.05, 1.89), (0.02, -0.11, 1.89), 0.036),
        ((-0.04, 0.05, 1.83), (-0.06, 0.00, 1.87), (-0.08, -0.06, 1.88), (-0.10, -0.12, 1.87), 0.034),
        ((0.04, 0.05, 1.83), (0.07, 0.00, 1.87), (0.09, -0.06, 1.88), (0.11, -0.12, 1.87), 0.034),
        ((-0.07, 0.03, 1.80), (-0.10, -0.02, 1.82), (-0.13, -0.08, 1.83), (-0.15, -0.14, 1.82), 0.032),
        ((0.07, 0.03, 1.80), (0.10, -0.02, 1.82), (0.13, -0.08, 1.83), (0.15, -0.14, 1.82), 0.032),
        ((0.00, -0.02, 1.83), (0.00, -0.08, 1.84), (0.00, -0.13, 1.83), (0.01, -0.17, 1.80), 0.036),
        ((-0.05, -0.02, 1.80), (-0.08, -0.08, 1.80), (-0.11, -0.13, 1.79), (-0.14, -0.17, 1.76), 0.032),
        ((0.05, -0.02, 1.80), (0.08, -0.08, 1.80), (0.11, -0.13, 1.79), (0.14, -0.17, 1.76), 0.032),
        ((-0.09, 0.00, 1.76), (-0.11, -0.05, 1.75), (-0.13, -0.11, 1.74), (-0.15, -0.15, 1.71), 0.028),
        ((0.09, 0.00, 1.76), (0.11, -0.05, 1.75), (0.13, -0.11, 1.74), (0.15, -0.15, 1.71), 0.028),
        ((-0.07, -0.07, 1.71), (-0.09, -0.11, 1.70), (-0.11, -0.15, 1.67), (-0.12, -0.17, 1.64), 0.026),
        ((0.07, -0.07, 1.71), (0.09, -0.11, 1.70), (0.11, -0.15, 1.67), (0.12, -0.17, 1.64), 0.026),
        ((0.00, -0.08, 1.68), (0.00, -0.12, 1.65), (0.00, -0.15, 1.62), (0.00, -0.16, 1.58), 0.028),
    ]
    for p0, p1, p2, p3, w in crown_specs:
        locks.append(_bm_hair_lock([Vector(p) * s for p in (p0, p1, p2, p3)], [w * s, w * 0.78 * s, w * 0.42 * s]))

    # Sweeping dynamic front bangs hugging forehead & curving past temples (Image 2!)
    bang_specs = [
        ((-0.05, 0.065, 1.83), (-0.07, 0.100, 1.80), (-0.09, 0.112, 1.76), (-0.10, 0.100, 1.73), 0.026),
        ((-0.01, 0.070, 1.84), (-0.01, 0.108, 1.81), (-0.02, 0.120, 1.77), (-0.04, 0.112, 1.74), 0.028),
        ((0.02, 0.070, 1.84), (0.04, 0.110, 1.81), (0.07, 0.118, 1.77), (0.09, 0.108, 1.74), 0.028),
        ((0.05, 0.062, 1.83), (0.08, 0.100, 1.80), (0.11, 0.105, 1.76), (0.13, 0.090, 1.73), 0.025),
        ((0.08, 0.035, 1.81), (0.11, 0.070, 1.78), (0.13, 0.076, 1.74), (0.14, 0.058, 1.70), 0.022),
        ((-0.08, 0.035, 1.81), (-0.11, 0.068, 1.78), (-0.12, 0.072, 1.74), (-0.12, 0.054, 1.70), 0.022),
    ]
    for p0, p1, p2, p3, w in bang_specs:
        locks.append(_bm_hair_lock([Vector(p) * s for p in (p0, p1, p2, p3)], [w * s, w * 0.72 * s, w * 0.40 * s]))

    bm_all = _merge_bmeshes(locks)
    _create_bmesh_obj("Gojo_Hair", bm_all, mat_hair, arm_obj, "head", col, smooth=True, outline=True, outline_thickness=0.004)


def build_gojo(col):
    """Build Gojo Satoru (Toji compression top, athletic neck/traps, Six Eyes, white swept hair)."""
    s = 1.03
    arm_obj = _build_armature("Gojo_Rig", s, col)

    mat_skin = make_toon_material("Gojo_Skin", (0.97, 0.83, 0.71), (0.78, 0.60, 0.50), rim_color=(1.0, 0.92, 0.85), rim_strength=0.12)
    mat_face = make_face_toon_material(
        "Gojo_Face",
        "/Users/chinmaybhatt/blend/textures/gojo_face.png",
        "/Users/chinmaybhatt/blend/textures/gojo_glow.png",
        shadow_tint=(0.82, 0.70, 0.65),
    )
    mat_hair = make_toon_material("Gojo_Hair", (0.97, 0.97, 1.0), (0.65, 0.63, 0.77), rim_color=(0.75, 0.9, 1.0), rim_strength=0.20)
    mat_shirt = make_toon_material("Gojo_Shirt", (0.14, 0.15, 0.18), (0.04, 0.045, 0.06), rim_color=(0.45, 0.78, 1.0), rim_strength=0.22)
    mat_pants = make_toon_material("Gojo_Pants", (0.11, 0.12, 0.14), (0.03, 0.035, 0.045), rim_color=(0.35, 0.65, 0.95), rim_strength=0.16)
    mat_shoe = make_toon_material("Gojo_Shoe", (0.07, 0.07, 0.08), (0.02, 0.02, 0.03), rim_strength=0.08)
    mat_dark = make_toon_material("Gojo_Ink", (0.05, 0.05, 0.06), (0.02, 0.02, 0.03), rim_strength=0.0)

    # Neck tucked BACK behind chin/jawline so chin & grin sit cleanly in front!
    _create_bmesh_obj("Gojo_Neck", _bm_tapered_limb((0, -0.022 * s, 1.47 * s), (0, -0.018 * s, 1.625 * s), 0.062 * s, 0.054 * s, 14, 4, bulge_amt=0.02), mat_skin, arm_obj, "neck", col)
    _create_bmesh_obj("Gojo_Collar", _bm_tapered_limb((0, -0.015 * s, 1.46 * s), (0, -0.012 * s, 1.525 * s), 0.078 * s, 0.062 * s, 14, 2, bulge_amt=0.0), mat_shirt, arm_obj, "chest", col, outline=False)
    _build_sculpted_anime_head("Gojo", arm_obj, s, mat_face, mat_skin, col)
    _build_gojo_hair(arm_obj, s, mat_hair, col)

    # Smooth sculpted Torso & Traps (no detached ball shoulders)
    _create_bmesh_obj("Gojo_Pelvis", _bm_ellipsoid((0, 0, 0.96 * s), (0.172 * s, 0.122 * s, 0.11 * s), 16, 10), mat_pants, arm_obj, "pelvis", col)
    _create_bmesh_obj("Gojo_Waist", _bm_tapered_limb((0, 0, 1.01 * s), (0, 0, 1.30 * s), 0.145 * s, 0.175 * s, 16, 4), mat_shirt, arm_obj, "spine", col)
    _create_bmesh_obj("Gojo_Chest", _bm_ellipsoid((0, 0.008 * s, 1.39 * s), (0.215 * s, 0.132 * s, 0.135 * s), 18, 12), mat_shirt, arm_obj, "chest", col)
    _create_bmesh_obj("Gojo_Sash", _bm_ellipsoid((0, 0, 1.01 * s), (0.176 * s, 0.128 * s, 0.032 * s), 16, 8), mat_dark, arm_obj, "pelvis", col)

    # Smooth continuous compression sleeves + bare hands
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _create_bmesh_obj(f"Gojo_Trap_{side}", _bm_tapered_limb((sx * 0.05 * s, -0.01 * s, 1.49 * s), (sx * 0.18 * s, 0, 1.42 * s), 0.062 * s, 0.058 * s, 12, 2, bulge_amt=0.0), mat_shirt, arm_obj, "chest", col, outline=False)
        _create_bmesh_obj(f"Gojo_UpperArm_{side}", _bm_tapered_limb((sx * 0.165 * s, 0, 1.43 * s), (sx * 0.34 * s, 0.02 * s, 1.21 * s), 0.062 * s, 0.050 * s, 14, 4), mat_shirt, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Gojo_Forearm_{side}", _bm_tapered_limb((sx * 0.34 * s, 0.02 * s, 1.21 * s), (sx * 0.42 * s, 0.12 * s, 0.99 * s), 0.048 * s, 0.036 * s, 14, 4), mat_shirt, arm_obj, f"forearm.{side}", col)
        _create_bmesh_obj(f"Gojo_Hand_{side}", _bm_ellipsoid((sx * 0.43 * s, 0.14 * s, 0.93 * s), (0.034 * s, 0.042 * s, 0.058 * s), 12, 8), mat_skin, arm_obj, f"hand.{side}", col)

    for side, sx in (("L", -1.0), ("R", 1.0)):
        _create_bmesh_obj(f"Gojo_Thigh_{side}", _bm_tapered_limb((sx * 0.10 * s, 0, 0.94 * s), (sx * 0.11 * s, 0.01 * s, 0.50 * s), 0.095 * s, 0.088 * s, 14, 5), mat_pants, arm_obj, f"thigh.{side}", col)
        _create_bmesh_obj(f"Gojo_Shin_{side}", _bm_tapered_limb((sx * 0.11 * s, 0.01 * s, 0.50 * s), (sx * 0.11 * s, -0.02 * s, 0.10 * s), 0.086 * s, 0.066 * s, 14, 5), mat_pants, arm_obj, f"shin.{side}", col)
        _create_bmesh_obj(f"Gojo_Foot_{side}", _bm_ellipsoid((sx * 0.11 * s, 0.06 * s, 0.045 * s), (0.052 * s, 0.132 * s, 0.044 * s), 12, 8), mat_shoe, arm_obj, f"foot.{side}", col)

    return arm_obj


def build_sukuna(col):
    """Build Megumi-Sukuna (black kimono + wide cream V-collar + dark turtleneck + wide spiky hair + tattoos)."""
    s = 0.98
    arm_obj = _build_armature("Sukuna_Rig", s, col)

    mat_skin = make_toon_material("Sukuna_Skin", (0.95, 0.78, 0.66), (0.76, 0.58, 0.48), rim_color=(1.0, 0.72, 0.62), rim_strength=0.12)
    mat_face = make_face_toon_material(
        "Sukuna_Face",
        "/Users/chinmaybhatt/blend/textures/sukuna_face.png",
        "/Users/chinmaybhatt/blend/textures/sukuna_glow.png",
        shadow_tint=(0.80, 0.66, 0.60),
    )
    mat_hair = make_toon_material("Sukuna_Hair", (0.14, 0.17, 0.20), (0.05, 0.07, 0.09), rim_strength=0.0)
    mat_kimono = make_toon_material("Sukuna_Kimono", (0.12, 0.13, 0.16), (0.04, 0.04, 0.06), rim_color=(0.8, 0.35, 0.35), rim_strength=0.12)
    mat_lapel = make_toon_material("Sukuna_Lapel", (0.93, 0.90, 0.81), (0.65, 0.61, 0.55), rim_color=(1.0, 0.9, 0.8), rim_strength=0.10)
    mat_hakama = make_toon_material("Sukuna_Hakama", (0.14, 0.14, 0.17), (0.045, 0.045, 0.06), rim_color=(0.8, 0.35, 0.35), rim_strength=0.12)
    mat_dark = make_toon_material("Sukuna_Dark", (0.08, 0.08, 0.10), (0.02, 0.02, 0.03), rim_strength=0.05)

    # Neck tucked BACK behind chin/jawline so chin & tattoos stay 100% clear!
    _create_bmesh_obj("Sukuna_Neck", _bm_tapered_limb((0, -0.022 * s, 1.47 * s), (0, -0.018 * s, 1.625 * s), 0.062 * s, 0.053 * s, 14, 4, bulge_amt=0.02), mat_skin, arm_obj, "neck", col)
    _create_bmesh_obj("Sukuna_InnerNeck", _bm_tapered_limb((0, -0.014 * s, 1.44 * s), (0, -0.012 * s, 1.535 * s), 0.078 * s, 0.064 * s, 14, 2, bulge_amt=0.0), mat_dark, arm_obj, "chest", col, outline=False)
    _build_sculpted_anime_head("Sukuna", arm_obj, s, mat_face, mat_skin, col)
    _build_sukuna_hair(arm_obj, s, mat_hair, col)

    # Black Kimono Body + Iconic Wide Cream-White V-Lapel Collar (Image 1!)
    _create_bmesh_obj("Sukuna_Pelvis", _bm_ellipsoid((0, 0, 0.96 * s), (0.180 * s, 0.128 * s, 0.115 * s), 16, 10), mat_hakama, arm_obj, "pelvis", col)
    _create_bmesh_obj("Sukuna_Waist", _bm_tapered_limb((0, 0, 1.01 * s), (0, 0, 1.30 * s), 0.155 * s, 0.180 * s, 16, 4), mat_kimono, arm_obj, "spine", col)
    _create_bmesh_obj("Sukuna_Chest", _bm_ellipsoid((0, 0.008 * s, 1.39 * s), (0.220 * s, 0.132 * s, 0.138 * s), 18, 12), mat_kimono, arm_obj, "chest", col)
    _create_bmesh_obj("Sukuna_Belt", _bm_ellipsoid((0, 0, 1.01 * s), (0.184 * s, 0.136 * s, 0.044 * s), 16, 8), mat_dark, arm_obj, "pelvis", col)

    # Wide Cream-White V-Lapels sitting cleanly OUTSIDE the kimono chest (Image 1!)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        lapel_pts = [
            Vector((sx * 0.135 * s, 0.035 * s, 1.505 * s)),
            Vector((sx * 0.085 * s, 0.115 * s, 1.460 * s)),
            Vector((sx * 0.035 * s, 0.155 * s, 1.385 * s)),
            Vector((-sx * 0.025 * s, 0.168 * s, 1.295 * s)),
        ]
        bm_lapel = _bm_hair_lock(lapel_pts, [0.048 * s, 0.052 * s, 0.046 * s], thickness_ratio=0.38)
        _create_bmesh_obj(f"Sukuna_Lapel_{side}", bm_lapel, mat_lapel, arm_obj, "chest", col, smooth=True, outline=True, outline_thickness=0.0035)

    # Kimono upper sleeves + bare muscular forearms with double black curse bands
    for side, sx in (("L", -1.0), ("R", 1.0)):
        ua0 = Vector((sx * 0.165 * s, 0, 1.43 * s))
        ua1 = Vector((sx * 0.34 * s, 0.02 * s, 1.21 * s))
        fa1 = Vector((sx * 0.42 * s, 0.12 * s, 0.99 * s))
        _create_bmesh_obj(f"Sukuna_Trap_{side}", _bm_tapered_limb((sx * 0.06 * s, 0, 1.49 * s), (sx * 0.18 * s, 0, 1.42 * s), 0.072 * s, 0.065 * s, 12, 2, bulge_amt=0.0), mat_kimono, arm_obj, "chest", col, outline=False)
        _create_bmesh_obj(f"Sukuna_Sleeve_{side}", _bm_tapered_limb(ua0, ua1, 0.082 * s, 0.078 * s, 14, 4), mat_kimono, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Sukuna_Forearm_{side}", _bm_tapered_limb(ua1, fa1, 0.048 * s, 0.035 * s, 14, 4), mat_skin, arm_obj, f"forearm.{side}", col)
        _create_bmesh_obj(f"Sukuna_Hand_{side}", _bm_ellipsoid((sx * 0.43 * s, 0.14 * s, 0.93 * s), (0.034 * s, 0.042 * s, 0.058 * s), 12, 8), mat_skin, arm_obj, f"hand.{side}", col)

        for idx, t in enumerate((0.45, 0.72)):
            p_a = ua1.lerp(fa1, t - 0.06)
            p_b = ua1.lerp(fa1, t + 0.06)
            _create_bmesh_obj(f"Sukuna_WristBand_{side}_{idx}", _bm_tapered_limb(p_a, p_b, 0.046 * s, 0.043 * s, 12, 2), mat_dark, arm_obj, f"forearm.{side}", col, outline=False)

    # Loose Dark Hakama Pants & Footwear
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _create_bmesh_obj(f"Sukuna_Thigh_{side}", _bm_tapered_limb((sx * 0.10 * s, 0, 0.94 * s), (sx * 0.11 * s, 0.01 * s, 0.50 * s), 0.105 * s, 0.098 * s, 14, 5), mat_hakama, arm_obj, f"thigh.{side}", col)
        _create_bmesh_obj(f"Sukuna_Shin_{side}", _bm_tapered_limb((sx * 0.11 * s, 0.01 * s, 0.50 * s), (sx * 0.11 * s, -0.02 * s, 0.10 * s), 0.094 * s, 0.068 * s, 14, 5), mat_hakama, arm_obj, f"shin.{side}", col)
        _create_bmesh_obj(f"Sukuna_Foot_{side}", _bm_ellipsoid((sx * 0.11 * s, 0.06 * s, 0.045 * s), (0.052 * s, 0.132 * s, 0.044 * s), 12, 8), mat_dark, arm_obj, f"foot.{side}", col)

    return arm_obj


def build_mahoraga(col):
    """Build Divine General Mahoraga (~2.85m hulking shikigami with 4 head-wings, 8-handled wheel, and arm blade)."""
    s = 1.52  # ~2.85m towering height!
    arm_obj = _build_armature("Mahoraga_Rig", s, col, include_wheel=True)

    mat_skin = make_toon_material("Maho_Skin", (0.86, 0.87, 0.91), (0.50, 0.52, 0.62), rim_color=(0.85, 0.88, 1.0), rim_strength=0.18)
    mat_hair = make_toon_material("Maho_Hair", (0.84, 0.85, 0.90), (0.52, 0.54, 0.62), rim_strength=0.12)
    mat_hakama = make_toon_material("Maho_Hakama", (0.14, 0.14, 0.18), (0.04, 0.04, 0.06), rim_color=(0.6, 0.4, 0.8), rim_strength=0.15)
    mat_sash = make_toon_material("Maho_Sash", (0.48, 0.16, 0.36), (0.24, 0.06, 0.18), rim_strength=0.10)
    mat_gold = make_toon_material("Maho_WheelGold", (0.95, 0.76, 0.24), (0.60, 0.42, 0.10), rim_color=(1.0, 0.92, 0.55), rim_strength=0.30)
    mat_blade = make_toon_material("Maho_Blade", (0.82, 0.79, 0.72), (0.45, 0.43, 0.38), rim_color=(1.0, 0.88, 0.65), rim_strength=0.22)
    mat_dark = make_toon_material("Maho_Dark", (0.06, 0.06, 0.08), (0.02, 0.02, 0.03), rim_strength=0.04)

    # Thick monstrous neck + eyeless head with snarl mouth + 4 head-wings + white back tail
    _create_bmesh_obj("Maho_Neck", _bm_tapered_limb((0, -0.015 * s, 1.46 * s), (0, 0.0 * s, 1.63 * s), 0.082 * s, 0.068 * s, 14, 4), mat_skin, arm_obj, "neck", col)
    _create_bmesh_obj("Maho_Head", _bm_ellipsoid((0, 0.01 * s, 1.71 * s), (0.095 * s, 0.115 * s, 0.132 * s), 18, 12), mat_skin, arm_obj, "head", col)
    # Jagged dark snarl mouth (no eyes!)
    _create_bmesh_obj("Maho_Snarl", _bm_ellipsoid((0, 0.102 * s, 1.655 * s), (0.064 * s, 0.026 * s, 0.024 * s), 14, 8), mat_dark, arm_obj, "head", col, outline=False)
    _create_bmesh_obj("Maho_Teeth", _bm_ellipsoid((0, 0.110 * s, 1.655 * s), (0.052 * s, 0.018 * s, 0.013 * s), 12, 6), mat_skin, arm_obj, "head", col, outline=False)

    # 4 iconic head-wings (2 large upper temple wings, 2 smaller cheek wings)
    wing_bms = []
    for sx in (-1.0, 1.0):
        wing_bms.append(_bm_hair_lock([
            Vector((sx * 0.08, 0.02, 1.74)) * s,
            Vector((sx * 0.18, -0.04, 1.78)) * s,
            Vector((sx * 0.27, -0.14, 1.82)) * s,
            Vector((sx * 0.34, -0.24, 1.86)) * s,
        ], [0.036 * s, 0.044 * s, 0.028 * s], thickness_ratio=0.30))
        wing_bms.append(_bm_hair_lock([
            Vector((sx * 0.08, 0.03, 1.67)) * s,
            Vector((sx * 0.15, -0.02, 1.68)) * s,
            Vector((sx * 0.22, -0.10, 1.70)) * s,
        ], [0.024 * s, 0.020 * s], thickness_ratio=0.30))
    _create_bmesh_obj("Maho_HeadWings", _merge_bmeshes(wing_bms), mat_skin, arm_obj, "head", col)

    # Long flowing white spine-tail hair behind head
    bm_tail = _bm_hair_lock([
        Vector((0, -0.09, 1.73)) * s,
        Vector((0, -0.18, 1.64)) * s,
        Vector((0, -0.25, 1.48)) * s,
        Vector((0, -0.28, 1.28)) * s,
    ], [0.055 * s, 0.068 * s, 0.045 * s], thickness_ratio=0.45)
    _create_bmesh_obj("Maho_HairTail", bm_tail, mat_hair, arm_obj, "head", col)

    # EIGHT-HANDLED WHEEL (Dharmachakra hovering at z ~ 1.98*s = 3.0m, bound to "wheel" bone!)
    wheel_parts = []
    wz = 1.98 * s
    wy = -0.05 * s
    # Outer ring (torus built via segments)
    r_wheel = 0.28 * s
    r_tube = 0.022 * s
    segs = 28
    ring_verts = []
    for i in range(segs):
        ang = (i / segs) * math.tau
        rad_dir = Vector((math.cos(ang), math.sin(ang), 0))
        c = Vector((0, wy, wz)) + rad_dir * r_wheel
        sub_r = []
        for j in range(8):
            phi = (j / 8.0) * math.tau
            sub_r.append(c + (rad_dir * math.cos(phi) + Vector((0, 0, 1)) * math.sin(phi)) * r_tube)
        ring_verts.append(sub_r)
    bm_ring = bmesh.new()
    v_grid = [[bm_ring.verts.new(pt) for pt in r] for r in ring_verts]
    for i in range(segs):
        inext = (i + 1) % segs
        for j in range(8):
            jn = (j + 1) % 8
            bm_ring.faces.new((v_grid[i][j], v_grid[inext][j], v_grid[inext][jn], v_grid[i][jn]))
    wheel_parts.append(bm_ring)
    wheel_parts.append(_bm_ellipsoid((0, wy, wz), (0.055 * s, 0.055 * s, 0.024 * s), 14, 8))
    # 8 Spokes + Handle Spheres
    for i in range(8):
        ang = (i / 8.0) * math.tau
        dx, dy = math.cos(ang), math.sin(ang)
        p_in = (dx * 0.04 * s, wy + dy * 0.04 * s, wz)
        p_out = (dx * (r_wheel + 0.09 * s), wy + dy * (r_wheel + 0.09 * s), wz)
        wheel_parts.append(_bm_tapered_limb(p_in, p_out, 0.015 * s, 0.013 * s, 8, 2, bulge_amt=0.0))
        wheel_parts.append(_bm_ellipsoid(p_out, (0.030 * s, 0.030 * s, 0.030 * s), 10, 8))
    _create_bmesh_obj("Maho_Wheel", _merge_bmeshes(wheel_parts), mat_gold, arm_obj, "wheel", col, outline_thickness=0.005)

    # Hulking Muscular Torso & Purple Sash & Dark Hakama
    _create_bmesh_obj("Maho_Pelvis", _bm_ellipsoid((0, 0, 0.96 * s), (0.195 * s, 0.145 * s, 0.125 * s), 16, 10), mat_hakama, arm_obj, "pelvis", col)
    _create_bmesh_obj("Maho_Waist", _bm_tapered_limb((0, 0, 1.01 * s), (0, 0, 1.29 * s), 0.165 * s, 0.215 * s, 16, 4), mat_skin, arm_obj, "spine", col)
    _create_bmesh_obj("Maho_Chest", _bm_ellipsoid((0, 0.015 * s, 1.39 * s), (0.265 * s, 0.165 * s, 0.155 * s), 18, 12), mat_skin, arm_obj, "chest", col)
    _create_bmesh_obj("Maho_Sash", _bm_ellipsoid((0, 0, 1.01 * s), (0.202 * s, 0.152 * s, 0.048 * s), 16, 8), mat_sash, arm_obj, "pelvis", col)

    # Massive Arms + SWORD OF EXTERMINATION strapped to right forearm!
    for side, sx in (("L", -1.0), ("R", 1.0)):
        ua0 = Vector((sx * 0.20 * s, 0, 1.43 * s))
        ua1 = Vector((sx * 0.36 * s, 0.02 * s, 1.20 * s))
        fa1 = Vector((sx * 0.44 * s, 0.12 * s, 0.96 * s))
        _create_bmesh_obj(f"Maho_Shoulder_{side}", _bm_ellipsoid(ua0, (0.092 * s, 0.090 * s, 0.088 * s), 12, 8), mat_skin, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Maho_UpperArm_{side}", _bm_tapered_limb(ua0, ua1, 0.078 * s, 0.066 * s, 14, 4), mat_skin, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Maho_Forearm_{side}", _bm_tapered_limb(ua1, fa1, 0.068 * s, 0.052 * s, 14, 4), mat_skin, arm_obj, f"forearm.{side}", col)
        _create_bmesh_obj(f"Maho_Hand_{side}", _bm_ellipsoid((sx * 0.45 * s, 0.14 * s, 0.90 * s), (0.044 * s, 0.052 * s, 0.072 * s), 12, 8), mat_skin, arm_obj, f"hand.{side}", col)

    # Sword of Extermination extending past Mahoraga's right forearm!
    fa_dir = (Vector((0.44, 0.12, 0.96)) - Vector((0.36, 0.02, 1.20))).normalized()
    hilt_p = Vector((0.40, 0.07, 1.08)) * s + Vector((0.055 * s, 0.03 * s, 0.0))
    blade_pts = [
        hilt_p - fa_dir * (0.12 * s),
        hilt_p + fa_dir * (0.25 * s),
        hilt_p + fa_dir * (0.62 * s) + Vector((0.03 * s, 0.04 * s, 0.0)),
        hilt_p + fa_dir * (0.98 * s) + Vector((0.01 * s, 0.06 * s, 0.0)),
    ]
    bm_blade = _bm_hair_lock(blade_pts, [0.055 * s, 0.072 * s, 0.048 * s], thickness_ratio=0.22)
    _create_bmesh_obj("Maho_Blade", bm_blade, mat_blade, arm_obj, "forearm.R", col, smooth=False, outline=True, outline_thickness=0.005)
    _create_bmesh_obj("Maho_BladeStrap", _bm_tapered_limb(Vector((0.37, 0.04, 1.15)) * s, Vector((0.43, 0.10, 1.00)) * s, 0.068 * s, 0.058 * s, 12, 2), mat_dark, arm_obj, "forearm.R", col, outline=False)

    # Heavy Hakama Legs & Bare Feet
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _create_bmesh_obj(f"Maho_Thigh_{side}", _bm_tapered_limb((sx * 0.12 * s, 0, 0.94 * s), (sx * 0.13 * s, 0.01 * s, 0.50 * s), 0.125 * s, 0.115 * s, 14, 5), mat_hakama, arm_obj, f"thigh.{side}", col)
        _create_bmesh_obj(f"Maho_Shin_{side}", _bm_tapered_limb((sx * 0.13 * s, 0.01 * s, 0.50 * s), (sx * 0.13 * s, -0.02 * s, 0.10 * s), 0.108 * s, 0.078 * s, 14, 5), mat_hakama, arm_obj, f"shin.{side}", col)
        _create_bmesh_obj(f"Maho_Foot_{side}", _bm_ellipsoid((sx * 0.13 * s, 0.06 * s, 0.045 * s), (0.058 * s, 0.145 * s, 0.045 * s), 12, 8), mat_skin, arm_obj, f"foot.{side}", col)

    return arm_obj


def build_agito(col):
    """Build Merged Beast Agito (~2.45m winged, horned, serpent-tailed Ten Shadows chimera)."""
    s = 1.32
    arm_obj = _build_armature("Agito_Rig", s, col)

    mat_fur = make_toon_material("Agito_Fur", (0.20, 0.17, 0.24), (0.07, 0.05, 0.10), rim_color=(0.75, 0.85, 1.0), rim_strength=0.25)
    mat_chest = make_toon_material("Agito_Chest", (0.82, 0.78, 0.72), (0.48, 0.44, 0.40), rim_strength=0.14)
    mat_wing = make_toon_material("Agito_Wing", (0.28, 0.24, 0.34), (0.10, 0.08, 0.14), rim_color=(0.65, 0.85, 1.0), rim_strength=0.22)
    mat_horn = make_toon_material("Agito_Horn", (0.88, 0.84, 0.74), (0.52, 0.48, 0.40), rim_strength=0.15)
    mat_eye = make_toon_material("Agito_Eye", (1.0, 0.82, 0.18), (0.95, 0.65, 0.10), rim_strength=0.0)
    mat_dark = make_toon_material("Agito_Dark", (0.06, 0.05, 0.08), (0.02, 0.02, 0.03), rim_strength=0.05)

    # Fierce Chimera Mask Head + Curved Horns + Glowing Amber Eyes
    _create_bmesh_obj("Agito_Neck", _bm_tapered_limb((0, -0.01 * s, 1.46 * s), (0, 0.01 * s, 1.62 * s), 0.075 * s, 0.062 * s, 12, 3), mat_fur, arm_obj, "neck", col)
    _create_bmesh_obj("Agito_Head", _bm_ellipsoid((0, 0.01 * s, 1.71 * s), (0.098 * s, 0.122 * s, 0.120 * s), 16, 12), mat_fur, arm_obj, "head", col)
    _create_bmesh_obj("Agito_Mask", _bm_ellipsoid((0, 0.085 * s, 1.71 * s), (0.076 * s, 0.052 * s, 0.078 * s), 14, 10), mat_chest, arm_obj, "head", col)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _create_bmesh_obj(f"Agito_Eye_{side}", _bm_ellipsoid((sx * 0.042 * s, 0.125 * s, 1.725 * s), (0.018 * s, 0.012 * s, 0.014 * s), 10, 8), mat_eye, arm_obj, "head", col, outline=False)
        bm_horn = _bm_hair_lock([
            Vector((sx * 0.05, 0.04, 1.77)) * s,
            Vector((sx * 0.12, -0.02, 1.86)) * s,
            Vector((sx * 0.16, -0.10, 1.96)) * s,
        ], [0.024 * s, 0.016 * s], thickness_ratio=0.7)
        _create_bmesh_obj(f"Agito_Horn_{side}", bm_horn, mat_horn, arm_obj, "head", col)

    # Muscular Torso + Large Feathered Nue Wings + Serpent Tail
    _create_bmesh_obj("Agito_Pelvis", _bm_ellipsoid((0, 0, 0.96 * s), (0.165 * s, 0.125 * s, 0.115 * s), 14, 10), mat_fur, arm_obj, "pelvis", col)
    _create_bmesh_obj("Agito_Waist", _bm_tapered_limb((0, 0, 1.01 * s), (0, 0, 1.29 * s), 0.140 * s, 0.175 * s, 14, 4), mat_fur, arm_obj, "spine", col)
    _create_bmesh_obj("Agito_Chest", _bm_ellipsoid((0, 0.012 * s, 1.39 * s), (0.220 * s, 0.145 * s, 0.140 * s), 16, 12), mat_chest, arm_obj, "chest", col)

    # Nue Feathered Wings attached to chest
    wing_bms = []
    for sx in (-1.0, 1.0):
        for w_idx, (dy_off, dz_off, span, width) in enumerate([
            (-0.14, 1.56, 0.95, 0.12),
            (-0.18, 1.44, 0.85, 0.10),
            (-0.16, 1.32, 0.65, 0.09),
        ]):
            wing_bms.append(_bm_hair_lock([
                Vector((sx * 0.12, -0.06, 1.44)) * s,
                Vector((sx * (0.45 * span), dy_off, dz_off)) * s,
                Vector((sx * (0.95 * span), dy_off - 0.15, dz_off + 0.10 - w_idx * 0.08)) * s,
                Vector((sx * (1.20 * span), dy_off - 0.28, dz_off + 0.05 - w_idx * 0.12)) * s,
            ], [width * s, width * 0.85 * s, width * 0.45 * s], thickness_ratio=0.25))
    _create_bmesh_obj("Agito_Wings", _merge_bmeshes(wing_bms), mat_wing, arm_obj, "chest", col)

    # Great Serpent Tail attached to pelvis
    bm_tail = _bm_hair_lock([
        Vector((0, -0.10, 0.96)) * s,
        Vector((0.15, -0.45, 0.88)) * s,
        Vector((-0.12, -0.82, 1.05)) * s,
        Vector((0.08, -1.15, 1.32)) * s,
    ], [0.075 * s, 0.055 * s, 0.030 * s], thickness_ratio=0.85)
    _create_bmesh_obj("Agito_SerpentTail", bm_tail, mat_fur, arm_obj, "pelvis", col)

    # Clawed Arms & Legs
    for side, sx in (("L", -1.0), ("R", 1.0)):
        ua0 = Vector((sx * 0.18 * s, 0, 1.43 * s))
        ua1 = Vector((sx * 0.34 * s, 0.02 * s, 1.21 * s))
        fa1 = Vector((sx * 0.42 * s, 0.12 * s, 0.99 * s))
        _create_bmesh_obj(f"Agito_UpperArm_{side}", _bm_tapered_limb(ua0, ua1, 0.068 * s, 0.055 * s, 12, 4), mat_fur, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Agito_Forearm_{side}", _bm_tapered_limb(ua1, fa1, 0.056 * s, 0.042 * s, 12, 4), mat_fur, arm_obj, f"forearm.{side}", col)
        _create_bmesh_obj(f"Agito_Claw_{side}", _bm_ellipsoid((sx * 0.43 * s, 0.14 * s, 0.93 * s), (0.042 * s, 0.052 * s, 0.068 * s), 10, 8), mat_dark, arm_obj, f"hand.{side}", col)

        _create_bmesh_obj(f"Agito_Thigh_{side}", _bm_tapered_limb((sx * 0.11 * s, 0, 0.94 * s), (sx * 0.12 * s, 0.01 * s, 0.50 * s), 0.105 * s, 0.090 * s, 12, 4), mat_fur, arm_obj, f"thigh.{side}", col)
        _create_bmesh_obj(f"Agito_Shin_{side}", _bm_tapered_limb((sx * 0.12 * s, 0.01 * s, 0.50 * s), (sx * 0.12 * s, -0.02 * s, 0.10 * s), 0.088 * s, 0.060 * s, 12, 4), mat_fur, arm_obj, f"shin.{side}", col)
        _create_bmesh_obj(f"Agito_Foot_{side}", _bm_ellipsoid((sx * 0.12 * s, 0.06 * s, 0.045 * s), (0.054 * s, 0.135 * s, 0.044 * s), 10, 8), mat_dark, arm_obj, f"foot.{side}", col)

    return arm_obj


def build_fight_props(col):
    """Build detachable props: Gojo's severed right arm, Mahoraga's fallen wheel, and Kit-Kat bisected Gojo halves."""
    s = 1.03
    mat_shirt = bpy.data.materials.get("Gojo_Shirt") or make_toon_material("Gojo_Shirt_P", (0.14, 0.15, 0.18), (0.04, 0.045, 0.06))
    mat_skin = bpy.data.materials.get("Gojo_Skin") or make_toon_material("Gojo_Skin_P", (0.97, 0.83, 0.71), (0.78, 0.60, 0.50))
    mat_pants = bpy.data.materials.get("Gojo_Pants") or make_toon_material("Gojo_Pants_P", (0.11, 0.12, 0.14), (0.03, 0.035, 0.045))
    mat_shoe = bpy.data.materials.get("Gojo_Shoe") or make_toon_material("Gojo_Shoe_P", (0.07, 0.07, 0.08), (0.02, 0.02, 0.03))
    mat_dark = bpy.data.materials.get("Gojo_Ink") or make_toon_material("Gojo_Ink_P", (0.05, 0.05, 0.06), (0.02, 0.02, 0.03))
    mat_face = bpy.data.materials.get("Gojo_Face")
    mat_hair = bpy.data.materials.get("Gojo_Hair")
    mat_gold = bpy.data.materials.get("Maho_WheelGold") or make_toon_material("Maho_Gold_P", (0.95, 0.76, 0.24), (0.60, 0.42, 0.10))

    def _make_static(name, bm, mat, outline=True, outline_t=0.005):
        mesh = bpy.data.meshes.new(name + "_mesh")
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(mat)
        link_to_collection(obj, col)
        if outline:
            add_toon_outline(obj, thickness=outline_t)
        return obj

    # 1. Gojo Severed Right Arm prop (origin at forearm base)
    sev_fa = _make_static("Gojo_SeveredArm", _bm_tapered_limb((0, 0, 0), (0, 0.22 * s, 0), 0.048 * s, 0.036 * s, 14, 4), mat_shirt)
    sev_hand = _make_static("Gojo_SeveredHand", _bm_ellipsoid((0, 0.27 * s, 0), (0.034 * s, 0.058 * s, 0.042 * s), 12, 8), mat_skin)
    sev_hand.parent = sev_fa

    # 2. Mahoraga Fallen Wheel prop (after Mahoraga is destroyed by Hollow Purple!)
    sm = 1.52
    r_wheel = 0.28 * sm
    wheel_parts = []
    segs = 24
    ring_verts = []
    for i in range(segs):
        ang = (i / segs) * math.tau
        rad_dir = Vector((math.cos(ang), math.sin(ang), 0))
        c = rad_dir * r_wheel
        sub_r = []
        for j in range(8):
            phi = (j / 8.0) * math.tau
            sub_r.append(c + (rad_dir * math.cos(phi) + Vector((0, 0, 1)) * math.sin(phi)) * (0.022 * sm))
        ring_verts.append(sub_r)
    bm_ring = bmesh.new()
    v_grid = [[bm_ring.verts.new(pt) for pt in r] for r in ring_verts]
    for i in range(segs):
        inext = (i + 1) % segs
        for j in range(8):
            jn = (j + 1) % 8
            bm_ring.faces.new((v_grid[i][j], v_grid[inext][j], v_grid[inext][jn], v_grid[i][jn]))
    wheel_parts.append(bm_ring)
    wheel_parts.append(_bm_ellipsoid((0, 0, 0), (0.055 * sm, 0.055 * sm, 0.024 * sm), 14, 8))
    for i in range(8):
        ang = (i / 8.0) * math.tau
        dx, dy = math.cos(ang), math.sin(ang)
        p_out = (dx * (r_wheel + 0.09 * sm), dy * (r_wheel + 0.09 * sm), 0)
        wheel_parts.append(_bm_tapered_limb((dx * 0.04 * sm, dy * 0.04 * sm, 0), p_out, 0.015 * sm, 0.013 * sm, 8, 2, bulge_amt=0.0))
        wheel_parts.append(_bm_ellipsoid(p_out, (0.030 * sm, 0.030 * sm, 0.030 * sm), 10, 8))
    fallen_wheel = _make_static("Maho_FallenWheel", _merge_bmeshes(wheel_parts), mat_gold)

    # 3. Gojo Kit-Kat Bisected Halves (Lower standing legs + Upper falling torso/head)
    lower_root = bpy.data.objects.new("Gojo_KitKat_Lower", None)
    link_to_collection(lower_root, col)
    pelvis_m = _make_static("Gojo_KK_Pelvis", _bm_ellipsoid((0, 0, 0.96 * s), (0.172 * s, 0.122 * s, 0.11 * s), 16, 10), mat_pants)
    sash_m = _make_static("Gojo_KK_Sash", _bm_ellipsoid((0, 0, 1.01 * s), (0.176 * s, 0.128 * s, 0.032 * s), 16, 8), mat_dark)
    waist_bot = _make_static("Gojo_KK_WaistBot", _bm_tapered_limb((0, 0, 1.01 * s), (0, 0, 1.13 * s), 0.145 * s, 0.155 * s, 16, 3), mat_shirt)
    for o in (pelvis_m, sash_m, waist_bot):
        o.parent = lower_root
    for side, sx in (("L", -1.0), ("R", 1.0)):
        th = _make_static(f"Gojo_KK_Thigh_{side}", _bm_tapered_limb((sx * 0.10 * s, 0, 0.94 * s), (sx * 0.11 * s, 0.01 * s, 0.50 * s), 0.095 * s, 0.088 * s, 14, 4), mat_pants)
        sh = _make_static(f"Gojo_KK_Shin_{side}", _bm_tapered_limb((sx * 0.11 * s, 0.01 * s, 0.50 * s), (sx * 0.11 * s, -0.02 * s, 0.10 * s), 0.086 * s, 0.066 * s, 14, 4), mat_pants)
        ft = _make_static(f"Gojo_KK_Foot_{side}", _bm_ellipsoid((sx * 0.11 * s, 0.06 * s, 0.045 * s), (0.052 * s, 0.132 * s, 0.044 * s), 12, 8), mat_shoe)
        for o in (th, sh, ft):
            o.parent = lower_root

    # Upper Kit-Kat torso + arms + head (origin shifted to waist cut z=1.14*s so it tips cleanly!)
    upper_root = bpy.data.objects.new("Gojo_KitKat_Upper", None)
    link_to_collection(upper_root, col)
    z0 = 1.14 * s
    u_parts = [
        ("Gojo_KK_ChestTop", _bm_tapered_limb((0, 0, 0.0), (0, 0, 1.32 * s - z0), 0.155 * s, 0.175 * s, 16, 3), mat_shirt),
        ("Gojo_KK_Chest", _bm_ellipsoid((0, 0.008 * s, 1.39 * s - z0), (0.215 * s, 0.132 * s, 0.135 * s), 18, 12), mat_shirt),
        ("Gojo_KK_Neck", _bm_tapered_limb((0, -0.022 * s, 1.47 * s - z0), (0, -0.018 * s, 1.625 * s - z0), 0.062 * s, 0.054 * s, 14, 4), mat_skin),
    ]
    for pname, bm, pmat in u_parts:
        po = _make_static(pname, bm, pmat)
        po.parent = upper_root
    # Copy sculpted head & hair meshes onto upper_root shifted down by z0
    for src_name, dst_name in (("Gojo_Head", "Gojo_KK_Head"), ("Gojo_Hair", "Gojo_KK_Hair")):
        src = bpy.data.objects.get(src_name)
        if src:
            dup_mesh = src.data.copy()
            for v in dup_mesh.vertices:
                v.co.z -= z0
            dup_obj = bpy.data.objects.new(dst_name, dup_mesh)
            link_to_collection(dup_obj, col)
            add_toon_outline(dup_obj, thickness=0.0045)
            dup_obj.parent = upper_root
    for side, sx in (("L", -1.0), ("R", 1.0)):
        ua = _make_static(f"Gojo_KK_UA_{side}", _bm_tapered_limb((sx * 0.165 * s, 0, 1.43 * s - z0), (sx * 0.34 * s, 0.05 * s, 1.21 * s - z0), 0.062 * s, 0.050 * s, 12, 3), mat_shirt)
        fa = _make_static(f"Gojo_KK_FA_{side}", _bm_tapered_limb((sx * 0.34 * s, 0.05 * s, 1.21 * s - z0), (sx * 0.42 * s, 0.18 * s, 1.05 * s - z0), 0.048 * s, 0.036 * s, 12, 3), mat_shirt)
        hd = _make_static(f"Gojo_KK_HD_{side}", _bm_ellipsoid((sx * 0.43 * s, 0.21 * s, 1.02 * s - z0), (0.034 * s, 0.042 * s, 0.058 * s), 10, 8), mat_skin)
        for o in (ua, fa, hd):
            o.parent = upper_root

    return {
        "severed_arm": sev_fa,
        "fallen_wheel": fallen_wheel,
        "kk_lower": lower_root,
        "kk_upper": upper_root,
    }


def build_characters():
    char_col = get_or_create_collection("Characters")
    for obj in list(char_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    gojo = build_gojo(char_col)
    sukuna = build_sukuna(char_col)
    mahoraga = build_mahoraga(char_col)
    agito = build_agito(char_col)
    props = build_fight_props(char_col)

    gojo.location = (0.0, -2.5, 0.0)
    gojo.rotation_euler = (0.0, 0.0, 0.0)
    sukuna.location = (0.0, 2.5, 0.0)
    sukuna.rotation_euler = (0.0, 0.0, math.pi)
    mahoraga.location = (0.0, 2.2, -3.8)
    mahoraga.rotation_euler = (0.0, 0.0, math.pi)
    agito.location = (-2.0, 2.2, -3.8)
    agito.rotation_euler = (0.0, 0.0, math.pi)

    return gojo, sukuna, mahoraga, agito, props


if __name__ == "__main__":
    build_characters()
    print("Detailed Gojo, Sukuna, Mahoraga, Agito, and fight props built successfully.")
