"""Procedural stylized anime Gojo Satoru and Ryomen Sukuna rigs for Blender 5.3."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

from materials import (
    get_or_create_collection,
    link_to_collection,
    make_toon_material,
    make_emission_material,
    add_toon_outline,
)


def _create_bmesh_obj(name, bm, mat, arm_obj, bone_name, col, smooth=True, outline=True, outline_thickness=0.008, subdiv=0):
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

    # Parent to armature and bind 100% to target bone via vertex group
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


def _bm_tapered_limb(p0, p1, r0, r1, segs=12, rings=4, cap_ends=True):
    """Create a smooth tapered capsule/limb mesh from p0 to p1 in world coords."""
    bm = bmesh.new()
    v0 = Vector(p0)
    v1 = Vector(p1)
    axis = v1 - v0
    length = axis.length
    if length < 1e-5:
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
        # Subtle organic bulge in the middle
        bulge = 1.0 + 0.08 * math.sin(t * math.pi)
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
        # Rounded end caps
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


def _bm_spike(base_center, tip_pos, base_rx=0.032, base_ry=0.022, segs=5):
    """Create a curved stylized anime hair spike."""
    bm = bmesh.new()
    b = Vector(base_center)
    t = Vector(tip_pos)
    mid = b.lerp(t, 0.55) + Vector((0, 0, 0.015))
    axis = (t - b).normalized()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = ref.cross(axis).normalized()
    v = axis.cross(u).normalized()

    ring0 = []
    ring1 = []
    for s in range(segs):
        ang = (s / segs) * math.tau
        offset = u * math.cos(ang) * base_rx + v * math.sin(ang) * base_ry
        ring0.append(bm.verts.new(b + offset))
        ring1.append(bm.verts.new(mid + offset * 0.52))
    tip_v = bm.verts.new(t)

    bm.faces.new(ring0[::-1])
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((ring0[s], ring0[sn], ring1[sn], ring1[s]))
        bm.faces.new((ring1[s], ring1[sn], tip_v))
    return bm


def _build_armature(name, height_scale, col):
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
    chest = add_bone("chest", (0, 0, 1.29), (0, 0, 1.52), spine, True)
    neck = add_bone("neck", (0, 0, 1.52), (0, 0, 1.60), chest, True)
    head = add_bone("head", (0, 0, 1.60), (0, 0, 1.84), neck, True)

    # Arms (slight natural A-pose downward angle so rest pose looks natural)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        sh = add_bone(f"shoulder.{side}", (sx * 0.06, 0, 1.46), (sx * 0.175, 0, 1.45), chest)
        ua = add_bone(f"upper_arm.{side}", (sx * 0.175, 0, 1.45), (sx * 0.34, 0.02, 1.23), sh, True)
        fa = add_bone(f"forearm.{side}", (sx * 0.34, 0.02, 1.23), (sx * 0.42, 0.12, 1.00), ua, True)
        add_bone(f"hand.{side}", (sx * 0.42, 0.12, 1.00), (sx * 0.44, 0.16, 0.88), fa, True)

    # Legs
    for side, sx in (("L", -1.0), ("R", 1.0)):
        th = add_bone(f"thigh.{side}", (sx * 0.10, 0, 0.94), (sx * 0.11, 0.01, 0.50), pelvis)
        sh_leg = add_bone(f"shin.{side}", (sx * 0.11, 0.01, 0.50), (sx * 0.11, -0.02, 0.08), th, True)
        add_bone(f"foot.{side}", (sx * 0.11, -0.02, 0.08), (sx * 0.11, 0.16, 0.02), sh_leg, True)

    bpy.ops.object.mode_set(mode="OBJECT")
    for pbone in arm_obj.pose.bones:
        pbone.rotation_mode = "XYZ"
    return arm_obj


def _build_head_and_face(prefix, arm_obj, s, mat_skin, mat_eye, mat_dark, col, is_sukuna=False):
    """Create stylized anime head, jaw, nose, eyes, brows, mouth, and Sukuna markings."""
    # Cranium + anime pointed chin jaw
    bm_head = bmesh.new()
    bmesh.ops.create_uvsphere(bm_head, u_segments=20, v_segments=14, radius=1.0)
    for v in bm_head.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Elongate vertically, narrow jaw at bottom, flatten face front (+Y)
        rx = 0.105
        ry = 0.115
        rz = 0.132
        if z < -0.2:
            taper = max(0.38, 1.0 + (z + 0.2) * 0.72)
            rx *= taper
            ry *= max(0.55, taper)
        if y > 0.3 and z < 0.0:
            # Slightly sharper anime chin protrusion
            y *= 1.08
        v.co = Vector((x * rx * s, y * ry * s, (1.705 + z * rz) * s))
    _create_bmesh_obj(f"{prefix}_Head", bm_head, mat_skin, arm_obj, "head", col, smooth=True, outline=True, outline_thickness=0.005)

    # Stylized anime nose ridge
    bm_nose = bmesh.new()
    bmesh.ops.create_cone(bm_nose, cap_ends=True, cap_tris=False, segments=4, radius1=0.014 * s, radius2=0.004 * s, depth=0.042 * s)
    bmesh.ops.rotate(bm_nose, verts=bm_nose.verts, matrix=Matrix.Rotation(math.radians(-68), 3, "X"))
    bmesh.ops.translate(bm_nose, verts=bm_nose.verts, vec=Vector((0, 0.118 * s, 1.685 * s)))
    _create_bmesh_obj(f"{prefix}_Nose", bm_nose, mat_skin, arm_obj, "head", col, smooth=False, outline=False)

    # Ears
    for side, sx in (("L", -1), ("R", 1)):
        bm_ear = _bm_ellipsoid((sx * 0.102 * s, -0.005 * s, 1.695 * s), (0.018 * s, 0.022 * s, 0.036 * s), segs=10, rings=8)
        _create_bmesh_obj(f"{prefix}_Ear_{side}", bm_ear, mat_skin, arm_obj, "head", col, smooth=True, outline=True, outline_thickness=0.004)

    # Expressive Anime Eyes + Upper Lashes + Brows
    for side, sx in (("L", -1), ("R", 1)):
        # Sclera white
        mat_white = make_emission_material(f"{prefix}_Sclera", (0.98, 0.98, 1.0), strength=1.0)
        bm_sc = _bm_ellipsoid((sx * 0.043 * s, 0.108 * s, 1.712 * s), (0.028 * s, 0.014 * s, 0.017 * s), segs=12, rings=8)
        _create_bmesh_obj(f"{prefix}_Sclera_{side}", bm_sc, mat_white, arm_obj, "head", col, smooth=True, outline=False)

        # Glowing Iris (Cyan Six Eyes for Gojo, Crimson for Sukuna) - sits cleanly in front of sclera
        bm_ir = _bm_ellipsoid((sx * 0.042 * s, 0.119 * s, 1.712 * s), (0.014 * s, 0.008 * s, 0.015 * s), segs=12, rings=8)
        _create_bmesh_obj(f"{prefix}_Iris_{side}", bm_ir, mat_eye, arm_obj, "head", col, smooth=True, outline=False)

        # Dark Upper Eyelash & Eyebrow
        bm_lash = _bm_tapered_limb(
            (sx * 0.018 * s, 0.115 * s, 1.727 * s),
            (sx * 0.068 * s, 0.102 * s, 1.730 * s),
            0.0055 * s,
            0.004 * s,
            segs=6,
            rings=2,
        )
        _create_bmesh_obj(f"{prefix}_Lash_{side}", bm_lash, mat_dark, arm_obj, "head", col, smooth=False, outline=False)

        brow_z_in = 1.742 if is_sukuna else 1.746
        brow_z_out = 1.756 if is_sukuna else 1.754
        bm_brow = _bm_tapered_limb(
            (sx * 0.016 * s, 0.115 * s, brow_z_in * s),
            (sx * 0.068 * s, 0.100 * s, brow_z_out * s),
            0.0045 * s,
            0.003 * s,
            segs=6,
            rings=2,
        )
        _create_bmesh_obj(f"{prefix}_Brow_{side}", bm_brow, mat_dark, arm_obj, "head", col, smooth=False, outline=False)

    # Confident Smirk / Grin mouth line (upward curve)
    bm_mouth = _bm_tapered_limb(
        (-0.026 * s, 0.110 * s, 1.644 * s),
        (0.004 * s, 0.112 * s, 1.642 * s),
        0.0034 * s,
        0.0034 * s,
        segs=6,
        rings=2,
    )
    bm_mouth2 = _bm_tapered_limb(
        (0.004 * s, 0.112 * s, 1.642 * s),
        (0.034 * s, 0.107 * s, 1.652 * s),
        0.0034 * s,
        0.0024 * s,
        segs=6,
        rings=2,
    )
    m_tmp = bpy.data.meshes.new("_tmp_m")
    bm_mouth2.to_mesh(m_tmp)
    bm_mouth2.free()
    bm_mouth.from_mesh(m_tmp)
    bpy.data.meshes.remove(m_tmp)
    _create_bmesh_obj(f"{prefix}_Mouth", bm_mouth, mat_dark, arm_obj, "head", col, smooth=False, outline=False)

    if is_sukuna:
        # Signature Sukuna Facial Curse Markings (forehead, nose bridge, cheek lines, chin lines)
        bm_mark = bmesh.new()
        for p0, p1, r0, r1 in [
            ((0, 0.108 * s, 1.756 * s), (0, 0.100 * s, 1.784 * s), 0.0065 * s, 0.0035 * s),
            ((-0.024 * s, 0.104 * s, 1.772 * s), (-0.010 * s, 0.109 * s, 1.758 * s), 0.0055 * s, 0.004 * s),
            ((0.024 * s, 0.104 * s, 1.772 * s), (0.010 * s, 0.109 * s, 1.758 * s), 0.0055 * s, 0.004 * s),
            # Nose bridge horizontal band
            ((-0.032 * s, 0.115 * s, 1.694 * s), (0.032 * s, 0.115 * s, 1.694 * s), 0.005 * s, 0.005 * s),
            # Left & Right cheek curse markings
            ((-0.056 * s, 0.102 * s, 1.696 * s), (-0.078 * s, 0.086 * s, 1.674 * s), 0.005 * s, 0.0035 * s),
            ((0.056 * s, 0.102 * s, 1.696 * s), (0.078 * s, 0.086 * s, 1.674 * s), 0.005 * s, 0.0035 * s),
            # Chin vertical curse stripes
            ((-0.018 * s, 0.100 * s, 1.612 * s), (-0.016 * s, 0.106 * s, 1.628 * s), 0.0038 * s, 0.0038 * s),
            ((0.0, 0.104 * s, 1.608 * s), (0.0, 0.108 * s, 1.626 * s), 0.0042 * s, 0.0042 * s),
            ((0.018 * s, 0.100 * s, 1.612 * s), (0.016 * s, 0.106 * s, 1.628 * s), 0.0038 * s, 0.0038 * s),
        ]:
            tmp = _bm_tapered_limb(p0, p1, r0, r1, segs=6, rings=2)
            for v in tmp.verts:
                pass
            mesh_tmp = bpy.data.meshes.new("_tmp_mark")
            tmp.to_mesh(mesh_tmp)
            tmp.free()
            bm_mark.from_mesh(mesh_tmp)
            bpy.data.meshes.remove(mesh_tmp)
        _create_bmesh_obj(f"{prefix}_FaceMarkings", bm_mark, mat_dark, arm_obj, "head", col, smooth=False, outline=False)


def _build_hair(prefix, arm_obj, s, mat_hair, col, is_sukuna=False):
    """Build multi-layered anime spiky hair crown + bangs + back spikes."""
    bm_all = bmesh.new()

    def merge_bm(sub_bm):
        m = bpy.data.meshes.new("_tmp_h")
        sub_bm.to_mesh(m)
        sub_bm.free()
        bm_all.from_mesh(m)
        bpy.data.meshes.remove(m)

    # Skull hair cap + lower back-of-head volume so nape stays covered
    cap_z = 1.768 if is_sukuna else 1.745
    cap_y = -0.025 if is_sukuna else -0.018
    merge_bm(_bm_ellipsoid((0, cap_y * s, cap_z * s), (0.114 * s, 0.116 * s, 0.105 * s), segs=16, rings=10))
    merge_bm(_bm_ellipsoid((0, -0.045 * s, 1.705 * s), (0.098 * s, 0.088 * s, 0.082 * s), segs=14, rings=8))

    if not is_sukuna:
        # Gojo: swept-up dynamic silver-white spikes + loose side/front bangs
        spike_specs = [
            ((0.0, 0.02, 1.83), (0.01, -0.03, 1.96), 0.045),
            ((-0.05, 0.03, 1.82), (-0.09, -0.02, 1.95), 0.042),
            ((0.05, 0.03, 1.82), (0.10, -0.02, 1.95), 0.042),
            ((-0.09, 0.01, 1.79), (-0.17, -0.03, 1.91), 0.038),
            ((0.09, 0.01, 1.79), (0.17, -0.03, 1.91), 0.038),
            ((0.0, -0.04, 1.83), (0.0, -0.14, 1.95), 0.046),
            ((-0.06, -0.05, 1.81), (-0.12, -0.15, 1.92), 0.042),
            ((0.06, -0.05, 1.81), (0.12, -0.15, 1.92), 0.042),
            # Back & nape spikes
            ((0.0, -0.09, 1.77), (0.0, -0.21, 1.86), 0.042),
            ((-0.07, -0.08, 1.75), (-0.15, -0.19, 1.81), 0.038),
            ((0.07, -0.08, 1.75), (0.15, -0.19, 1.81), 0.038),
            ((-0.06, -0.09, 1.68), (-0.12, -0.19, 1.68), 0.034),
            ((0.06, -0.09, 1.68), (0.12, -0.19, 1.68), 0.034),
            ((0.0, -0.10, 1.65), (0.0, -0.19, 1.62), 0.036),
            # Dynamic front bangs sweeping across brow
            ((-0.04, 0.09, 1.80), (-0.09, 0.14, 1.75), 0.032),
            ((0.02, 0.09, 1.81), (0.08, 0.15, 1.76), 0.034),
            ((0.07, 0.07, 1.79), (0.13, 0.12, 1.74), 0.030),
            ((-0.08, 0.06, 1.78), (-0.13, 0.11, 1.73), 0.030),
        ]
    else:
        # Sukuna (Meguna): sharp radial spiky black hair fanning outward (Image 1 & 3)
        spike_specs = []
        for idx in range(14):
            ang = (idx / 14.0) * math.tau
            bx = math.cos(ang) * 0.088
            by = math.sin(ang) * 0.088 - 0.02
            tx = math.cos(ang) * 0.18
            ty = math.sin(ang) * 0.16 - 0.03
            if by > 0.03:
                # Front hairline flares up & back so forehead emblem stays clearly visible!
                spike_specs.append(((bx, by * 0.45, 1.80), (tx * 0.95, by * 0.3, 1.93), 0.032))
            else:
                spike_specs.append(((bx, by, 1.77), (tx, ty, 1.87), 0.036))
        for idx in range(8):
            ang = (idx / 8.0) * math.tau
            bx = math.cos(ang) * 0.048
            by = math.sin(ang) * 0.048 - 0.025
            tx = math.cos(ang) * 0.11
            ty = math.sin(ang) * 0.10 - 0.035
            spike_specs.append(((bx, by, 1.83), (tx, ty, 1.95), 0.038))

    for base, tip, rad in spike_specs:
        merge_bm(_bm_spike(Vector(base) * s, Vector(tip) * s, base_rx=rad * s, base_ry=rad * 0.72 * s))

    _create_bmesh_obj(
        f"{prefix}_Hair",
        bm_all,
        mat_hair,
        arm_obj,
        "head",
        col,
        smooth=True,
        outline=True,
        outline_thickness=0.006,
    )


def build_gojo(col):
    """Build Gojo Satoru (Toji-fit black compression shirt, loose pants, Six Eyes, spiky white hair)."""
    s = 1.03  # ~1.90m tall
    arm_obj = _build_armature("Gojo_Rig", s, col)

    mat_skin = make_toon_material("Gojo_Skin", (0.95, 0.78, 0.67), (0.74, 0.54, 0.45), rim_color=(1.0, 0.92, 0.85), rim_strength=0.18)
    mat_hair = make_toon_material("Gojo_Hair", (0.95, 0.95, 0.99), (0.64, 0.62, 0.76), rim_color=(0.75, 0.9, 1.0), rim_strength=0.30)
    mat_shirt = make_toon_material("Gojo_Shirt", (0.12, 0.13, 0.16), (0.035, 0.04, 0.055), rim_color=(0.45, 0.78, 1.0), rim_strength=0.25)
    mat_pants = make_toon_material("Gojo_Pants", (0.10, 0.11, 0.13), (0.03, 0.035, 0.045), rim_color=(0.35, 0.65, 0.95), rim_strength=0.18)
    mat_shoe = make_toon_material("Gojo_Shoe", (0.07, 0.07, 0.08), (0.02, 0.02, 0.03), rim_strength=0.08)
    mat_eye = make_emission_material("Gojo_SixEyes", (0.22, 0.85, 1.0), strength=3.6)
    mat_dark = make_toon_material("Gojo_Ink", (0.05, 0.05, 0.06), (0.02, 0.02, 0.03), rim_strength=0.0)

    # Neck & Head & Hair
    _create_bmesh_obj("Gojo_Neck", _bm_tapered_limb((0, 0, 1.48 * s), (0, 0.01 * s, 1.62 * s), 0.066 * s, 0.058 * s, 12, 3), mat_skin, arm_obj, "neck", col)
    _build_head_and_face("Gojo", arm_obj, s, mat_skin, mat_eye, mat_dark, col, is_sukuna=False)
    _build_hair("Gojo", arm_obj, s, mat_hair, col, is_sukuna=False)

    # Torso (athletic V-taper compression top)
    _create_bmesh_obj("Gojo_Pelvis", _bm_ellipsoid((0, 0, 0.96 * s), (0.175 * s, 0.125 * s, 0.11 * s), 16, 10), mat_pants, arm_obj, "pelvis", col)
    _create_bmesh_obj("Gojo_Waist", _bm_tapered_limb((0, 0, 1.01 * s), (0, 0, 1.30 * s), 0.145 * s, 0.172 * s, 16, 4), mat_shirt, arm_obj, "spine", col)
    _create_bmesh_obj("Gojo_Chest", _bm_ellipsoid((0, 0.01 * s, 1.39 * s), (0.215 * s, 0.135 * s, 0.140 * s), 18, 12), mat_shirt, arm_obj, "chest", col)
    _create_bmesh_obj("Gojo_Sash", _bm_ellipsoid((0, 0, 1.01 * s), (0.178 * s, 0.132 * s, 0.035 * s), 16, 8), mat_dark, arm_obj, "pelvis", col)

    # Arms (tight black compression sleeves + bare hands)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _create_bmesh_obj(f"Gojo_Shoulder_{side}", _bm_ellipsoid((sx * 0.185 * s, 0, 1.44 * s), (0.068 * s, 0.068 * s, 0.066 * s), 12, 8), mat_shirt, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Gojo_UpperArm_{side}", _bm_tapered_limb((sx * 0.175 * s, 0, 1.45 * s), (sx * 0.34 * s, 0.02 * s, 1.23 * s), 0.060 * s, 0.050 * s, 12, 4), mat_shirt, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Gojo_Forearm_{side}", _bm_tapered_limb((sx * 0.34 * s, 0.02 * s, 1.23 * s), (sx * 0.42 * s, 0.12 * s, 1.00 * s), 0.048 * s, 0.036 * s, 12, 4), mat_shirt, arm_obj, f"forearm.{side}", col)
        _create_bmesh_obj(f"Gojo_Hand_{side}", _bm_ellipsoid((sx * 0.43 * s, 0.14 * s, 0.94 * s), (0.035 * s, 0.044 * s, 0.060 * s), 10, 8), mat_skin, arm_obj, f"hand.{side}", col)

    # Loose Martial Arts Pants & Shoes
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _create_bmesh_obj(f"Gojo_Thigh_{side}", _bm_tapered_limb((sx * 0.10 * s, 0, 0.94 * s), (sx * 0.11 * s, 0.01 * s, 0.50 * s), 0.095 * s, 0.088 * s, 14, 5), mat_pants, arm_obj, f"thigh.{side}", col)
        _create_bmesh_obj(f"Gojo_Shin_{side}", _bm_tapered_limb((sx * 0.11 * s, 0.01 * s, 0.50 * s), (sx * 0.11 * s, -0.02 * s, 0.10 * s), 0.086 * s, 0.066 * s, 14, 5), mat_pants, arm_obj, f"shin.{side}", col)
        _create_bmesh_obj(f"Gojo_Foot_{side}", _bm_ellipsoid((sx * 0.11 * s, 0.06 * s, 0.045 * s), (0.052 * s, 0.132 * s, 0.044 * s), 12, 8), mat_shoe, arm_obj, f"foot.{side}", col)

    return arm_obj


def build_sukuna(col):
    """Build Ryomen Sukuna (Megumi vessel, spiky black hair, facial markings, white sleeveless gi, black arm bands)."""
    s = 0.98  # ~1.80m tall
    arm_obj = _build_armature("Sukuna_Rig", s, col)

    mat_skin = make_toon_material("Sukuna_Skin", (0.93, 0.74, 0.62), (0.71, 0.51, 0.42), rim_color=(1.0, 0.70, 0.60), rim_strength=0.20)
    mat_hair = make_toon_material("Sukuna_Hair", (0.12, 0.13, 0.16), (0.035, 0.035, 0.05), rim_color=(0.9, 0.25, 0.25), rim_strength=0.20)
    mat_gi = make_toon_material("Sukuna_Gi", (0.76, 0.78, 0.82), (0.45, 0.47, 0.54), rim_color=(1.0, 0.72, 0.62), rim_strength=0.18)
    mat_hakama = make_toon_material("Sukuna_Hakama", (0.70, 0.72, 0.77), (0.40, 0.42, 0.49), rim_color=(1.0, 0.6, 0.5), rim_strength=0.15)
    mat_dark = make_toon_material("Sukuna_Dark", (0.08, 0.08, 0.10), (0.02, 0.02, 0.03), rim_strength=0.06)
    mat_eye = make_emission_material("Sukuna_Eyes", (1.0, 0.12, 0.12), strength=3.8)

    # Neck, Head, Markings, Hair
    _create_bmesh_obj("Sukuna_Neck", _bm_tapered_limb((0, 0, 1.48 * s), (0, 0.01 * s, 1.62 * s), 0.064 * s, 0.056 * s, 12, 3), mat_skin, arm_obj, "neck", col)
    _build_head_and_face("Sukuna", arm_obj, s, mat_skin, mat_eye, mat_dark, col, is_sukuna=True)
    _build_hair("Sukuna", arm_obj, s, mat_hair, col, is_sukuna=True)

    # Sleeveless White Gi + Black Inner Collar + Black Belt
    _create_bmesh_obj("Sukuna_Pelvis", _bm_ellipsoid((0, 0, 0.96 * s), (0.178 * s, 0.128 * s, 0.115 * s), 16, 10), mat_hakama, arm_obj, "pelvis", col)
    _create_bmesh_obj("Sukuna_Waist", _bm_tapered_limb((0, 0, 1.01 * s), (0, 0, 1.30 * s), 0.150 * s, 0.174 * s, 16, 4), mat_gi, arm_obj, "spine", col)
    _create_bmesh_obj("Sukuna_Chest", _bm_ellipsoid((0, 0.01 * s, 1.39 * s), (0.215 * s, 0.135 * s, 0.140 * s), 18, 12), mat_gi, arm_obj, "chest", col)
    _create_bmesh_obj("Sukuna_Collar", _bm_ellipsoid((0, 0.035 * s, 1.48 * s), (0.102 * s, 0.095 * s, 0.052 * s), 14, 8), mat_dark, arm_obj, "chest", col)
    _create_bmesh_obj("Sukuna_Belt", _bm_ellipsoid((0, 0, 1.01 * s), (0.180 * s, 0.134 * s, 0.042 * s), 16, 8), mat_dark, arm_obj, "pelvis", col)

    # Bare muscular arms + signature double black bands on biceps & forearms (matching Image 3!)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        ua0 = Vector((sx * 0.175 * s, 0, 1.45 * s))
        ua1 = Vector((sx * 0.34 * s, 0.02 * s, 1.23 * s))
        fa1 = Vector((sx * 0.42 * s, 0.12 * s, 1.00 * s))
        _create_bmesh_obj(f"Sukuna_Shoulder_{side}", _bm_ellipsoid((sx * 0.185 * s, 0, 1.44 * s), (0.066 * s, 0.066 * s, 0.064 * s), 12, 8), mat_skin, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Sukuna_UpperArm_{side}", _bm_tapered_limb(ua0, ua1, 0.058 * s, 0.048 * s, 12, 4), mat_skin, arm_obj, f"upper_arm.{side}", col)
        _create_bmesh_obj(f"Sukuna_Forearm_{side}", _bm_tapered_limb(ua1, fa1, 0.047 * s, 0.035 * s, 12, 4), mat_skin, arm_obj, f"forearm.{side}", col)
        _create_bmesh_obj(f"Sukuna_Hand_{side}", _bm_ellipsoid((sx * 0.43 * s, 0.14 * s, 0.94 * s), (0.035 * s, 0.044 * s, 0.060 * s), 10, 8), mat_skin, arm_obj, f"hand.{side}", col)

        # Double black curse bands on bicep and forearm
        for idx, t in enumerate((0.42, 0.62)):
            p_a = ua0.lerp(ua1, t - 0.05)
            p_b = ua0.lerp(ua1, t + 0.05)
            _create_bmesh_obj(f"Sukuna_ArmBand_{side}_{idx}", _bm_tapered_limb(p_a, p_b, 0.058 * s, 0.055 * s, 12, 2), mat_dark, arm_obj, f"upper_arm.{side}", col, outline=False)
        for idx, t in enumerate((0.55, 0.78)):
            p_a = ua1.lerp(fa1, t - 0.06)
            p_b = ua1.lerp(fa1, t + 0.06)
            _create_bmesh_obj(f"Sukuna_WristBand_{side}_{idx}", _bm_tapered_limb(p_a, p_b, 0.045 * s, 0.042 * s, 12, 2), mat_dark, arm_obj, f"forearm.{side}", col, outline=False)

    # Loose Hakama Pants & Footwear
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _create_bmesh_obj(f"Sukuna_Thigh_{side}", _bm_tapered_limb((sx * 0.10 * s, 0, 0.94 * s), (sx * 0.11 * s, 0.01 * s, 0.50 * s), 0.100 * s, 0.094 * s, 14, 5), mat_hakama, arm_obj, f"thigh.{side}", col)
        _create_bmesh_obj(f"Sukuna_Shin_{side}", _bm_tapered_limb((sx * 0.11 * s, 0.01 * s, 0.50 * s), (sx * 0.11 * s, -0.02 * s, 0.10 * s), 0.092 * s, 0.068 * s, 14, 5), mat_hakama, arm_obj, f"shin.{side}", col)
        _create_bmesh_obj(f"Sukuna_Foot_{side}", _bm_ellipsoid((sx * 0.11 * s, 0.06 * s, 0.045 * s), (0.052 * s, 0.132 * s, 0.044 * s), 12, 8), mat_dark, arm_obj, f"foot.{side}", col)

    return arm_obj


def build_characters():
    char_col = get_or_create_collection("Characters")
    # Remove any old characters if rebuilding
    for obj in list(char_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    gojo = build_gojo(char_col)
    sukuna = build_sukuna(char_col)

    # Initial placement facing each other on the Shinjuku avenue
    gojo.location = (0.0, -2.5, 0.0)
    gojo.rotation_euler = (0.0, 0.0, 0.0)  # faces +Y
    sukuna.location = (0.0, 2.5, 0.0)
    sukuna.rotation_euler = (0.0, 0.0, math.pi)  # faces -Y

    return gojo, sukuna


if __name__ == "__main__":
    build_characters()
    print("Gojo and Sukuna built successfully.")
