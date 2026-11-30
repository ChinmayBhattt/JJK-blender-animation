"""30-second (720 frames @ 24 fps) Gojo vs Sukuna + Mahoraga + Agito Shinjuku Rooftop fight choreography."""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion


BONE_ORDER = [
    "pelvis",
    "spine",
    "chest",
    "neck",
    "head",
    "wheel",
    "shoulder.L",
    "upper_arm.L",
    "forearm.L",
    "hand.L",
    "shoulder.R",
    "upper_arm.R",
    "forearm.R",
    "hand.R",
    "thigh.L",
    "shin.L",
    "foot.L",
    "thigh.R",
    "shin.R",
    "foot.R",
]


def _get_fcurves(owner):
    ad = owner.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "layers") and act.layers:
        try:
            cb = act.layers[0].strips[0].channelbag(ad.action_slot)
            return list(cb.fcurves)
        except Exception:
            pass
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return []


def set_constant_at_frames(owner, cut_frames):
    cut_set = set(cut_frames)
    for fc in _get_fcurves(owner):
        for kp in fc.keyframe_points:
            if round(kp.co.x) in cut_set:
                kp.interpolation = "CONSTANT"


def pose_rig(arm_obj, frame, world_loc, world_rot_z, pelvis_dz=0.0, dirs=None, twists=None):
    dirs = dirs or {}
    twists = twists or {}

    arm_obj.location = world_loc
    arm_obj.rotation_euler = (0.0, 0.0, world_rot_z)
    arm_obj.keyframe_insert(data_path="location", frame=frame)
    arm_obj.keyframe_insert(data_path="rotation_euler", frame=frame)

    m_cur = {}
    for bname in BONE_ORDER:
        if bname not in arm_obj.data.bones or bname not in arm_obj.pose.bones:
            continue
        bone = arm_obj.data.bones[bname]
        pbone = arm_obj.pose.bones[bname]
        pbone.rotation_mode = "QUATERNION"

        r_rest = bone.matrix_local.to_3x3()
        if bone.parent and bone.parent.name in m_cur:
            r_parent_rest = bone.parent.matrix_local.to_3x3()
            r_local_rest = r_parent_rest.inverted() @ r_rest
            r_cur_no_basis = m_cur[bone.parent.name] @ r_local_rest
        else:
            r_cur_no_basis = r_rest

        if bname in dirs:
            target_dir = Vector(dirs[bname]).normalized()
            cur_y = r_cur_no_basis.col[1].normalized()
            q_diff = cur_y.rotation_difference(target_dir)
            r_desired = q_diff.to_matrix() @ r_cur_no_basis
            if bname in twists and abs(twists[bname]) > 1e-4:
                r_desired = r_desired @ Matrix.Rotation(math.radians(twists[bname]), 3, "Y")
            r_basis = r_cur_no_basis.inverted() @ r_desired
            m_cur[bname] = r_desired
            pbone.rotation_quaternion = r_basis.to_quaternion()
        else:
            m_cur[bname] = r_cur_no_basis
            pbone.rotation_quaternion = Quaternion((1, 0, 0, 0))

        pbone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

        if bname == "pelvis":
            pbone.location = (0.0, pelvis_dz, 0.0)
            pbone.keyframe_insert(data_path="location", frame=frame)


def base_stance(leaning=0.08, crouch=0.0):
    return {
        "pelvis": (0.0, leaning * 0.5, 1.0),
        "spine": (0.0, leaning, 1.0),
        "chest": (0.0, leaning * 1.2, 1.0),
        "neck": (0.0, leaning * 0.6, 1.0),
        "head": (0.0, 0.05, 1.0),
        "upper_arm.L": (-0.35, 0.45, -0.55),
        "forearm.L": (0.20, 0.65, 0.60),
        "hand.L": (0.15, 0.60, 0.65),
        "upper_arm.R": (0.35, 0.35, -0.65),
        "forearm.R": (-0.15, 0.70, 0.50),
        "hand.R": (-0.10, 0.65, 0.55),
        "thigh.L": (-0.15, 0.25 + crouch * 0.6, -1.0),
        "shin.L": (-0.12, -0.15 - crouch * 0.7, -1.0),
        "foot.L": (-0.08, 1.0, 0.0),
        "thigh.R": (0.18, -0.25 + crouch * 0.4, -1.0),
        "shin.R": (0.12, -0.35 - crouch * 0.7, -1.0),
        "foot.R": (0.10, 1.0, 0.0),
    }


def merge_pose(base, updates):
    d = dict(base)
    d.update(updates)
    return d


def _key_hide(obj, frame, hidden):
    """Keyframe hide_render and hide_viewport on obj AND all its child meshes."""
    for target in [obj] + list(obj.children_recursive):
        target.hide_render = hidden
        target.hide_viewport = hidden
        target.keyframe_insert(data_path="hide_render", frame=frame)
        target.keyframe_insert(data_path="hide_viewport", frame=frame)


def animate_fight(gojo, sukuna, mahoraga=None, agito=None, props=None):
    objs = [gojo, sukuna] + [x for x in (mahoraga, agito) if x is not None]
    if props:
        objs.extend(props.values())
    for obj in objs:
        obj.animation_data_clear()

    # =========================================================================
    # PART 1: STREET FIGHT (Frames 1 - 240)
    # =========================================================================
    g_ready = base_stance(leaning=0.14)
    g_ready["upper_arm.L"] = (-0.25, 0.55, -0.45)
    g_ready["forearm.L"] = (0.25, 0.70, 0.55)
    g_ready["upper_arm.R"] = (0.45, -0.15, -0.75)
    g_ready["forearm.R"] = (0.20, 0.55, -0.40)

    pose_rig(gojo, 1, (0.0, -2.5, 0.0), 0.0, pelvis_dz=-0.03, dirs=g_ready, twists={"chest": -12})
    pose_rig(gojo, 18, (0.0, -2.5, 0.0), 0.0, pelvis_dz=-0.02, dirs=merge_pose(g_ready, {"head": (-0.08, 0.12, 1.0)}), twists={"chest": -15, "head": 12})
    pose_rig(gojo, 28, (0.0, -2.4, 0.0), 0.0, pelvis_dz=-0.04, dirs=g_ready, twists={"chest": -15})

    g_dash = merge_pose(base_stance(leaning=0.65, crouch=0.5), {
        "upper_arm.L": (-0.45, -0.55, -0.55),
        "forearm.L": (-0.30, -0.60, -0.40),
        "upper_arm.R": (0.45, -0.55, -0.55),
        "forearm.R": (0.30, -0.60, -0.40),
        "thigh.L": (-0.18, 0.75, -0.75),
        "shin.L": (-0.12, -0.65, -0.85),
        "thigh.R": (0.18, -0.55, -0.85),
        "shin.R": (0.12, -0.75, -0.60),
    })
    pose_rig(gojo, 32, (0.0, -2.1, 0.0), 0.0, pelvis_dz=-0.22, dirs=g_dash)
    pose_rig(gojo, 36, (0.0, -0.85, 0.05), 0.0, pelvis_dz=-0.12, dirs=g_dash)

    g_jab = merge_pose(base_stance(leaning=0.25), {
        "upper_arm.L": (0.05, 1.0, 0.12),
        "forearm.L": (0.02, 1.0, 0.10),
        "hand.L": (0.0, 1.0, 0.08),
    })
    pose_rig(gojo, 40, (0.0, -0.65, 0.0), 0.0, pelvis_dz=-0.05, dirs=g_jab, twists={"chest": 28, "head": -18})

    g_body = merge_pose(base_stance(leaning=0.45, crouch=0.4), {
        "upper_arm.L": (-0.45, 0.45, -0.35),
        "forearm.L": (0.30, 0.45, 0.75),
        "upper_arm.R": (-0.05, 1.0, 0.05),
        "forearm.R": (-0.05, 1.0, 0.15),
    })
    pose_rig(gojo, 48, (0.10, -0.55, 0.0), -0.1, pelvis_dz=-0.18, dirs=g_body, twists={"chest": -32, "head": 20})
    pose_rig(gojo, 56, (-0.1, -0.85, 0.0), 0.0, pelvis_dz=-0.08, dirs=g_ready, twists={"chest": -10})

    g_kick_wind = merge_pose(base_stance(leaning=0.15), {"thigh.R": (0.55, 0.65, 0.10), "shin.R": (0.15, -0.35, -0.85)})
    pose_rig(gojo, 61, (0.0, -0.75, 0.0), 0.25, pelvis_dz=-0.04, dirs=g_kick_wind, twists={"pelvis": -25, "chest": -15})

    g_high_kick = merge_pose(base_stance(leaning=-0.18), {
        "pelvis": (-0.32, -0.10, 1.0),
        "spine": (-0.28, 0.08, 1.0),
        "chest": (-0.20, 0.18, 1.0),
        "head": (0.15, 0.22, 1.0),
        "upper_arm.L": (-0.45, 0.65, 0.35),
        "forearm.L": (0.20, 0.85, 0.40),
        "upper_arm.R": (0.55, -0.25, -0.65),
        "forearm.R": (0.30, 0.45, -0.45),
        "thigh.L": (0.0, 0.02, -1.0),
        "shin.L": (0.0, -0.08, -1.0),
        "thigh.R": (-0.28, 0.72, 0.64),
        "shin.R": (-0.26, 0.75, 0.62),
        "foot.R": (-0.26, 0.85, 0.45),
    })
    pose_rig(gojo, 68, (-0.05, -0.65, 0.0), 0.35, pelvis_dz=-0.02, dirs=g_high_kick, twists={"pelvis": -35, "chest": 22, "head": 15})
    pose_rig(gojo, 78, (-0.05, -0.65, 0.0), 0.35, pelvis_dz=-0.02, dirs=g_high_kick, twists={"pelvis": -35, "chest": 22, "head": 15})

    g_infinity = merge_pose(base_stance(leaning=0.02), {
        "upper_arm.L": (-0.38, 0.10, -0.85),
        "forearm.L": (-0.20, 0.25, -0.85),
        "upper_arm.R": (0.08, 0.95, 0.25),
        "forearm.R": (0.05, 0.98, 0.20),
        "hand.R": (0.0, 0.85, 0.55),
        "thigh.L": (-0.12, 0.05, -1.0),
        "shin.L": (-0.10, -0.05, -1.0),
        "thigh.R": (0.12, -0.05, -1.0),
        "shin.R": (0.10, -0.05, -1.0),
    })
    pose_rig(gojo, 92, (0.0, -1.8, 0.0), 0.0, pelvis_dz=0.0, dirs=g_infinity, twists={"chest": 10})
    pose_rig(gojo, 124, (0.0, -1.8, 0.0), 0.0, pelvis_dz=0.0, dirs=g_infinity, twists={"chest": 12})

    g_blue = merge_pose(g_infinity, {"spine": (0.0, 0.12, 1.0), "upper_arm.R": (0.02, 0.98, 0.22), "forearm.R": (0.02, 0.98, 0.22)})
    pose_rig(gojo, 130, (0.0, -1.8, 0.0), 0.0, pelvis_dz=-0.02, dirs=g_blue, twists={"chest": 18})
    pose_rig(gojo, 148, (0.0, -1.7, 0.0), 0.0, pelvis_dz=-0.02, dirs=g_blue, twists={"chest": 22})
    pose_rig(gojo, 158, (0.0, -2.0, 0.0), 0.0, pelvis_dz=-0.04, dirs=g_blue, twists={"chest": 18})

    g_bf_punch = merge_pose(base_stance(leaning=0.38, crouch=0.25), {
        "upper_arm.R": (0.0, 1.0, 0.15),
        "forearm.R": (0.0, 1.0, 0.12),
        "hand.R": (0.0, 1.0, 0.10),
        "upper_arm.L": (-0.55, -0.40, -0.55),
        "forearm.L": (-0.30, -0.25, -0.80),
        "thigh.L": (-0.15, 0.55, -0.85),
        "shin.L": (-0.12, -0.45, -0.90),
        "thigh.R": (0.15, -0.45, -0.90),
        "shin.R": (0.12, -0.55, -0.80),
    })
    pose_rig(gojo, 170, (0.0, -1.4, 0.05), 0.0, pelvis_dz=-0.12, dirs=g_dash)
    pose_rig(gojo, 178, (0.0, -0.45, 0.15), 0.0, pelvis_dz=-0.05, dirs=g_bf_punch, twists={"chest": -35, "head": 25})
    pose_rig(gojo, 188, (0.0, -0.48, 0.15), 0.0, pelvis_dz=-0.05, dirs=g_bf_punch, twists={"chest": -35, "head": 25})

    g_purple_charge = merge_pose(base_stance(leaning=-0.05), {
        "upper_arm.L": (-0.85, 0.35, 0.25), "forearm.L": (-0.80, 0.45, 0.30),
        "upper_arm.R": (0.85, 0.35, 0.25), "forearm.R": (0.80, 0.45, 0.30),
    })
    g_purple_fire = merge_pose(base_stance(leaning=0.10), {
        "upper_arm.L": (-0.12, 0.95, 0.22), "forearm.L": (0.08, 0.95, 0.22),
        "upper_arm.R": (0.12, 0.95, 0.22), "forearm.R": (-0.08, 0.95, 0.22),
    })
    pose_rig(gojo, 200, (0.0, -2.5, 0.0), 0.0, pelvis_dz=0.0, dirs=g_purple_charge)
    pose_rig(gojo, 214, (0.0, -2.5, 0.0), 0.0, pelvis_dz=0.0, dirs=g_purple_fire)
    pose_rig(gojo, 240, (0.0, -2.6, 0.0), 0.0, pelvis_dz=-0.02, dirs=g_purple_fire)

    # =========================================================================
    # PART 2 & 3 GOJO (Frames 241 - 720): Rooftop Leap -> Arm Cut -> 1-Arm -> RCT -> Hollow -> KitKat
    # =========================================================================
    _key_hide(gojo, 1, False)
    _key_hide(gojo, 673, False)

    # Leap from street (0, -2.6, 0) onto Shinjuku Building Rooftop (19.5, 1.2, 14.0)
    pose_rig(gojo, 284, (0.0, -2.5, 0.0), 0.0, pelvis_dz=-0.12, dirs=g_dash)
    pose_rig(gojo, 294, (9.5, -0.5, 16.5), -0.8, pelvis_dz=0.0, dirs=g_dash)
    pose_rig(gojo, 305, (19.5, 1.2, 14.0), 0.0, pelvis_dz=-0.06, dirs=g_ready)

    # Dodge Agito lightning (320) & aim Red at Mahoraga (334-346)
    pose_rig(gojo, 322, (20.4, 0.4, 14.0), 0.1, pelvis_dz=-0.12, dirs=g_dash)
    pose_rig(gojo, 336, (19.5, 1.2, 14.0), 0.0, pelvis_dz=-0.04, dirs=g_blue, twists={"chest": 22})
    pose_rig(gojo, 355, (19.5, 1.2, 14.0), 0.0, pelvis_dz=-0.04, dirs=g_ready)

    # Mahoraga cuts Gojo's Right Arm at frame 376!
    g_guard_cut = merge_pose(base_stance(leaning=0.18, crouch=0.2), {
        "upper_arm.R": (0.35, 0.72, 0.35), "forearm.R": (0.15, 0.80, 0.45),
        "upper_arm.L": (-0.35, 0.65, 0.45), "forearm.L": (0.25, 0.55, 0.75),
    })
    pose_rig(gojo, 375, (19.5, 1.2, 14.0), 0.0, pelvis_dz=-0.08, dirs=g_guard_cut)

    # Severed right forearm + hand hide on frame 376 and regrow via RCT on frames 512-526!
    for part_name in ("Gojo_Forearm_R", "Gojo_Hand_R"):
        part_obj = bpy.data.objects.get(part_name)
        if part_obj:
            _key_hide(part_obj, 1, False)
            _key_hide(part_obj, 375, False)
            _key_hide(part_obj, 376, True)
            _key_hide(part_obj, 511, True)
            _key_hide(part_obj, 512, False)
            part_obj.scale = (1.0, 1.0, 1.0)
            part_obj.keyframe_insert(data_path="scale", frame=375)
            part_obj.scale = (0.05, 0.05, 0.05)
            part_obj.keyframe_insert(data_path="scale", frame=512)
            part_obj.scale = (1.0, 1.0, 1.0)
            part_obj.keyframe_insert(data_path="scale", frame=526)

    # One-armed fight! Gojo recoils, fights with left fist & kicks against Agito + Sukuna
    g_one_arm = merge_pose(base_stance(leaning=0.20, crouch=0.15), {
        "upper_arm.R": (0.25, -0.25, -0.75),
        "upper_arm.L": (-0.25, 0.75, 0.45), "forearm.L": (0.15, 0.85, 0.45),
    })
    pose_rig(gojo, 384, (19.2, 0.4, 14.0), 0.15, pelvis_dz=-0.10, dirs=g_one_arm)
    pose_rig(gojo, 415, (18.4, 0.8, 14.0), 0.35, pelvis_dz=-0.08, dirs=g_one_arm)
    # Left-handed Black Flash punch into Agito (443)
    g_left_bf = merge_pose(g_one_arm, {
        "upper_arm.L": (0.0, 1.0, 0.15), "forearm.L": (0.0, 1.0, 0.12), "hand.L": (0.0, 1.0, 0.10),
    })
    pose_rig(gojo, 443, (18.4, 1.6, 14.0), 0.30, pelvis_dz=-0.06, dirs=g_left_bf, twists={"chest": 32})
    pose_rig(gojo, 478, (19.5, -1.2, 14.0), 0.0, pelvis_dz=-0.06, dirs=g_one_arm)

    # RCT Arm Regeneration (frames 488-532)
    g_rct_pose = merge_pose(base_stance(leaning=0.02), {
        "upper_arm.R": (0.30, 0.65, 0.20), "forearm.R": (0.20, 0.80, 0.45),
        "upper_arm.L": (-0.35, 0.45, -0.55),
    })
    pose_rig(gojo, 492, (19.5, -1.5, 14.0), 0.0, pelvis_dz=-0.02, dirs=g_rct_pose)
    pose_rig(gojo, 530, (19.5, -1.5, 14.0), 0.0, pelvis_dz=0.0, dirs=g_rct_pose)

    # Unlimited Hollow Purple Cast (536-610)
    g_ult_cast = merge_pose(base_stance(leaning=-0.10), {
        "upper_arm.L": (-0.30, 0.35, 0.88), "forearm.L": (-0.15, 0.25, 0.95),
        "upper_arm.R": (0.30, 0.35, 0.88), "forearm.R": (0.15, 0.25, 0.95),
    })
    pose_rig(gojo, 540, (19.5, -2.2, 14.6), 0.0, pelvis_dz=0.0, dirs=g_ult_cast)
    pose_rig(gojo, 564, (19.5, -2.2, 14.8), 0.0, pelvis_dz=0.0, dirs=g_purple_fire)
    pose_rig(gojo, 610, (19.5, 0.5, 14.0), 0.0, pelvis_dz=-0.02, dirs=g_ready)
    pose_rig(gojo, 673, (19.5, 0.5, 14.0), 0.0, pelvis_dz=0.0, dirs=g_ready)

    # WORLD CUTTING SLASH BISECTION at Frame 674 -> Swap to Kit-Kat Halves!
    _key_hide(gojo, 674, True)

    # =========================================================================
    # SUKUNA CHOREOGRAPHY (Frames 1 - 720)
    # =========================================================================
    s_ready = base_stance(leaning=0.10)
    s_ready["head"] = (0.0, 0.10, 1.0)
    s_ready["upper_arm.L"] = (-0.30, 0.15, -0.85)
    s_ready["forearm.L"] = (-0.10, 0.35, -0.75)
    s_ready["upper_arm.R"] = (0.30, 0.25, -0.80)
    s_ready["forearm.R"] = (0.05, 0.65, 0.45)

    pose_rig(sukuna, 1, (0.0, 2.5, 0.0), math.pi, pelvis_dz=-0.02, dirs=s_ready, twists={"chest": 10})
    pose_rig(sukuna, 16, (0.0, 2.5, 0.0), math.pi, pelvis_dz=-0.02, dirs=merge_pose(s_ready, {"head": (0.06, 0.12, 1.0)}), twists={"chest": 12, "head": -10})
    pose_rig(sukuna, 28, (0.0, 2.4, 0.0), math.pi, pelvis_dz=-0.04, dirs=s_ready, twists={"chest": 14})

    s_dash = merge_pose(base_stance(leaning=0.65, crouch=0.5), {
        "upper_arm.L": (-0.45, -0.55, -0.55), "forearm.L": (-0.30, -0.60, -0.40),
        "upper_arm.R": (0.45, -0.55, -0.55), "forearm.R": (0.30, -0.60, -0.40),
    })
    pose_rig(sukuna, 32, (0.0, 2.1, 0.0), math.pi, pelvis_dz=-0.22, dirs=s_dash)
    pose_rig(sukuna, 36, (0.0, 0.85, 0.05), math.pi, pelvis_dz=-0.12, dirs=s_dash)

    s_parry = merge_pose(base_stance(leaning=0.15), {
        "upper_arm.R": (0.15, 0.75, 0.55), "forearm.R": (-0.45, 0.35, 0.75),
        "upper_arm.L": (-0.45, 0.35, -0.55), "forearm.L": (0.15, 0.75, 0.45),
    })
    pose_rig(sukuna, 40, (0.0, 0.65, 0.0), math.pi, pelvis_dz=-0.05, dirs=s_parry, twists={"chest": -22})

    s_hook = merge_pose(base_stance(leaning=0.28), {
        "upper_arm.L": (-0.15, 0.95, 0.15), "forearm.L": (0.45, 0.80, 0.25),
        "upper_arm.R": (0.40, 0.15, -0.75), "forearm.R": (-0.25, 0.55, 0.65),
    })
    pose_rig(sukuna, 48, (-0.10, 0.55, 0.0), math.pi + 0.1, pelvis_dz=-0.08, dirs=s_hook, twists={"chest": 30})
    pose_rig(sukuna, 56, (0.05, 0.85, 0.0), math.pi, pelvis_dz=-0.06, dirs=s_ready)

    s_img3_counter = merge_pose(base_stance(leaning=-0.12), {
        "pelvis": (0.12, -0.10, 1.0), "spine": (0.15, -0.05, 1.0), "chest": (0.18, 0.05, 1.0), "head": (-0.10, 0.18, 1.0),
        "upper_arm.R": (0.65, 0.25, 0.68), "forearm.R": (-0.35, 0.45, 0.82),
        "upper_arm.L": (-0.65, -0.35, -0.45), "forearm.L": (-0.10, 0.85, 0.15),
        "thigh.L": (-0.22, 0.35, -0.92), "shin.L": (-0.18, -0.25, -0.95),
        "thigh.R": (0.25, -0.35, -0.90), "shin.R": (0.20, -0.45, -0.85),
    })
    pose_rig(sukuna, 68, (0.15, 0.70, 0.0), math.pi - 0.30, pelvis_dz=-0.06, dirs=s_img3_counter, twists={"chest": -28, "head": 22})
    pose_rig(sukuna, 78, (0.15, 0.70, 0.0), math.pi - 0.30, pelvis_dz=-0.06, dirs=s_img3_counter, twists={"chest": -28, "head": 22})
    pose_rig(sukuna, 84, (0.0, 0.90, 0.0), math.pi, pelvis_dz=-0.05, dirs=s_hook, twists={"chest": 32})

    s_slash = merge_pose(base_stance(leaning=0.18), {
        "upper_arm.R": (0.20, 0.95, 0.30), "forearm.R": (-0.15, 0.95, 0.25),
        "upper_arm.L": (-0.20, 0.95, 0.25), "forearm.L": (0.15, 0.95, 0.20),
    })
    pose_rig(sukuna, 93, (0.0, 4.0, 0.0), math.pi, pelvis_dz=-0.04, dirs=s_slash, twists={"chest": 24})
    pose_rig(sukuna, 118, (0.0, 4.0, 0.0), math.pi, pelvis_dz=-0.04, dirs=s_slash, twists={"chest": -24})

    s_hit = merge_pose(base_stance(leaning=-0.45), {
        "upper_arm.L": (-0.65, 0.45, 0.45), "upper_arm.R": (0.65, 0.45, 0.45),
        "thigh.L": (-0.25, 0.55, -0.75), "thigh.R": (0.25, 0.45, -0.80),
    })
    pose_rig(sukuna, 145, (0.0, 3.8, 0.35), math.pi, pelvis_dz=0.0, dirs=s_hit)
    pose_rig(sukuna, 155, (0.0, 3.3, 0.0), math.pi, pelvis_dz=-0.12, dirs=s_ready)

    s_bf_punch = merge_pose(base_stance(leaning=0.38, crouch=0.25), {
        "upper_arm.R": (0.0, 1.0, 0.15), "forearm.R": (0.0, 1.0, 0.12), "hand.R": (0.0, 1.0, 0.10),
        "upper_arm.L": (-0.55, -0.40, -0.55), "forearm.L": (-0.30, -0.25, -0.80),
    })
    pose_rig(sukuna, 170, (0.0, 1.6, 0.05), math.pi, pelvis_dz=-0.12, dirs=s_dash)
    pose_rig(sukuna, 178, (0.0, 0.85, 0.15), math.pi, pelvis_dz=-0.05, dirs=s_bf_punch, twists={"chest": -35, "head": 25})
    pose_rig(sukuna, 188, (0.0, 0.88, 0.15), math.pi, pelvis_dz=-0.05, dirs=s_bf_punch, twists={"chest": -35, "head": 25})

    s_brace = merge_pose(base_stance(leaning=0.25, crouch=0.35), {
        "upper_arm.L": (-0.15, 0.80, 0.55), "forearm.L": (0.55, 0.45, 0.70),
        "upper_arm.R": (0.15, 0.80, 0.55), "forearm.R": (-0.55, 0.45, 0.70),
    })
    pose_rig(sukuna, 202, (0.0, 3.6, 0.0), math.pi, pelvis_dz=-0.15, dirs=s_brace)
    pose_rig(sukuna, 224, (0.0, 3.8, 0.0), math.pi, pelvis_dz=-0.18, dirs=s_brace)
    pose_rig(sukuna, 240, (0.0, 4.3, 0.05), math.pi, pelvis_dz=-0.20, dirs=s_hit)

    # Part 2 & 3 Sukuna: Summon -> Leap to Rooftop -> Damaged -> World Cutting Slash!
    s_summon = merge_pose(base_stance(leaning=0.10, crouch=0.20), {
        "upper_arm.L": (-0.25, 0.72, -0.15), "forearm.L": (0.45, 0.72, 0.25),
        "upper_arm.R": (0.25, 0.72, -0.15), "forearm.R": (-0.45, 0.72, 0.25),
    })
    pose_rig(sukuna, 246, (0.0, 4.2, 0.0), math.pi, pelvis_dz=-0.08, dirs=s_summon)
    pose_rig(sukuna, 282, (0.0, 4.2, 0.0), math.pi, pelvis_dz=-0.08, dirs=s_ready)
    pose_rig(sukuna, 294, (10.5, 4.8, 16.5), math.pi + 0.3, pelvis_dz=0.0, dirs=s_dash)
    pose_rig(sukuna, 306, (21.6, 5.2, 14.0), math.pi + 0.4, pelvis_dz=-0.04, dirs=s_ready)
    pose_rig(sukuna, 405, (21.6, 4.2, 14.0), math.pi + 0.35, pelvis_dz=-0.04, dirs=s_slash)
    pose_rig(sukuna, 560, (21.2, 5.2, 14.0), math.pi + 0.2, pelvis_dz=-0.10, dirs=s_brace)

    # Heavily damaged by Unlimited Hollow Purple (566-612)
    s_damaged = merge_pose(base_stance(leaning=0.25, crouch=0.28), {
        "upper_arm.L": (-0.35, 0.25, -0.75), "upper_arm.R": (0.30, 0.45, -0.45),
    })
    pose_rig(sukuna, 578, (20.4, 8.2, 14.2), math.pi, pelvis_dz=-0.15, dirs=s_hit)
    pose_rig(sukuna, 612, (20.0, 7.2, 14.0), math.pi, pelvis_dz=-0.16, dirs=s_damaged)
    pose_rig(sukuna, 650, (20.0, 7.0, 14.0), math.pi, pelvis_dz=-0.12, dirs=s_damaged)

    # Chant & aim WORLD CUTTING SLASH (660-720)
    s_world_slash = merge_pose(s_damaged, {
        "upper_arm.R": (0.05, 0.96, 0.22), "forearm.R": (0.02, 0.98, 0.18),
    })
    pose_rig(sukuna, 662, (19.8, 6.8, 14.0), math.pi, pelvis_dz=-0.08, dirs=s_world_slash, twists={"chest": -18})
    pose_rig(sukuna, 675, (19.8, 6.8, 14.0), math.pi, pelvis_dz=-0.08, dirs=s_world_slash, twists={"chest": 22})
    pose_rig(sukuna, 720, (19.8, 6.5, 14.0), math.pi, pelvis_dz=-0.06, dirs=s_ready)

    # =========================================================================
    # MAHORAGA CHOREOGRAPHY (Frames 1 - 576, Destroyed by Hollow Purple!)
    # =========================================================================
    if mahoraga is not None:
        m_rise = merge_pose(base_stance(leaning=-0.08), {
            "wheel": (0.0, 0.0, 1.0),
            "upper_arm.L": (-0.65, 0.25, -0.35), "forearm.L": (-0.35, 0.55, 0.35),
            "upper_arm.R": (0.65, 0.25, -0.35), "forearm.R": (0.35, 0.55, 0.35),
        })
        m_windup = merge_pose(base_stance(leaning=0.22, crouch=0.2), {
            "wheel": (0.0, 0.0, 1.0),
            "upper_arm.R": (0.35, 0.45, 0.85), "forearm.R": (0.15, 0.70, 0.65),
            "upper_arm.L": (-0.55, 0.35, -0.45),
        })
        m_cleave = merge_pose(base_stance(leaning=0.45, crouch=0.25), {
            "wheel": (0.0, 0.0, 1.0),
            "upper_arm.R": (0.10, 0.92, -0.35), "forearm.R": (0.0, 0.95, -0.35),
            "upper_arm.L": (-0.55, -0.25, -0.60),
        })
        m_hit = merge_pose(base_stance(leaning=-0.32), {
            "wheel": (0.0, 0.0, 1.0),
            "upper_arm.L": (-0.65, 0.40, 0.35), "upper_arm.R": (0.65, 0.40, 0.35),
        })

        _key_hide(mahoraga, 1, True)
        pose_rig(mahoraga, 1, (0.0, 2.2, -3.8), math.pi, pelvis_dz=0.0, dirs=m_rise)
        pose_rig(mahoraga, 254, (0.0, 2.2, -3.8), math.pi, pelvis_dz=0.0, dirs=m_rise)
        _key_hide(mahoraga, 255, False)
        pose_rig(mahoraga, 266, (0.0, 2.2, -1.2), math.pi, pelvis_dz=-0.10, dirs=m_rise)
        pose_rig(mahoraga, 280, (0.0, 2.2, 0.0), math.pi, pelvis_dz=-0.12, dirs=m_rise)

        # Leap onto Rooftop (285-306)
        pose_rig(mahoraga, 294, (10.0, 3.6, 16.5), math.pi, pelvis_dz=0.0, dirs=m_windup)
        pose_rig(mahoraga, 306, (19.5, 4.8, 14.0), math.pi, pelvis_dz=-0.10, dirs=m_rise)

        # Hit by Red (344) -> Wheel turns 45 deg (350-364)
        pose_rig(mahoraga, 346, (19.5, 4.6, 14.0), math.pi, pelvis_dz=-0.05, dirs=m_hit, twists={"wheel": 0.0})
        pose_rig(mahoraga, 364, (19.5, 4.6, 14.0), math.pi, pelvis_dz=-0.04, dirs=m_rise, twists={"wheel": 45.0})

        # Lunge & SEVER GOJO'S RIGHT ARM (372-380)!
        pose_rig(mahoraga, 372, (19.5, 3.2, 14.0), math.pi, pelvis_dz=-0.08, dirs=m_windup, twists={"chest": -30, "wheel": 45.0})
        pose_rig(mahoraga, 378, (19.5, 2.5, 14.0), math.pi, pelvis_dz=-0.10, dirs=m_cleave, twists={"chest": 32, "wheel": 45.0})
        pose_rig(mahoraga, 420, (20.2, 3.8, 14.0), math.pi, pelvis_dz=-0.06, dirs=m_rise, twists={"wheel": 90.0})
        pose_rig(mahoraga, 558, (19.5, 4.2, 14.0), math.pi, pelvis_dz=-0.06, dirs=m_rise, twists={"wheel": 90.0})

        # Destroyed by Unlimited Hollow Purple at Frame 576!
        pose_rig(mahoraga, 575, (19.5, 4.4, 14.4), math.pi, pelvis_dz=0.0, dirs=m_hit, twists={"wheel": 135.0})
        _key_hide(mahoraga, 576, True)

    # =========================================================================
    # AGITO CHOREOGRAPHY (Frames 1 - 576, Destroyed by Hollow Purple!)
    # =========================================================================
    if agito is not None:
        a_ready = merge_pose(base_stance(leaning=0.15), {
            "upper_arm.L": (-0.45, 0.55, -0.25), "forearm.L": (0.20, 0.80, 0.35),
            "upper_arm.R": (0.45, 0.55, -0.25), "forearm.R": (-0.20, 0.80, 0.35),
        })
        a_claw = merge_pose(base_stance(leaning=0.35), {
            "upper_arm.R": (0.05, 0.95, 0.15), "forearm.R": (-0.10, 0.95, 0.10),
            "upper_arm.L": (-0.10, 0.95, 0.15), "forearm.L": (0.10, 0.95, 0.10),
        })
        _key_hide(agito, 1, True)
        pose_rig(agito, 1, (-2.2, 2.4, -3.8), math.pi, pelvis_dz=0.0, dirs=a_ready)
        pose_rig(agito, 254, (-2.2, 2.4, -3.8), math.pi, pelvis_dz=0.0, dirs=a_ready)
        _key_hide(agito, 255, False)
        pose_rig(agito, 280, (-2.2, 2.4, 0.0), math.pi, pelvis_dz=-0.08, dirs=a_ready)

        # Swoop onto Rooftop & fire lightning (294-335)
        pose_rig(agito, 294, (8.0, 3.8, 17.5), math.pi - 0.3, pelvis_dz=0.0, dirs=a_ready)
        pose_rig(agito, 308, (17.2, 4.4, 14.0), math.pi - 0.55, pelvis_dz=-0.06, dirs=a_claw)
        pose_rig(agito, 415, (17.6, 2.8, 14.0), math.pi - 0.45, pelvis_dz=-0.06, dirs=a_claw)
        # Hit by One-Armed Gojo Black Flash at 443 -> knocked back across rooftop!
        pose_rig(agito, 443, (18.2, 2.4, 14.0), math.pi - 0.3, pelvis_dz=-0.05, dirs=a_ready)
        pose_rig(agito, 462, (16.8, 5.4, 14.2), math.pi - 0.3, pelvis_dz=0.0, dirs=a_ready)
        pose_rig(agito, 560, (17.5, 4.4, 14.0), math.pi - 0.35, pelvis_dz=-0.06, dirs=a_ready)
        _key_hide(agito, 576, True)

    # =========================================================================
    # DETACHABLE PROPS: Severed Arm, Fallen Wheel, Kit-Kat Halves
    # =========================================================================
    if props:
        sev = props["severed_arm"]
        _key_hide(sev, 1, True)
        _key_hide(sev, 375, True)
        _key_hide(sev, 376, False)
        sev.location = (19.95, 1.45, 15.15)
        sev.rotation_euler = (0.3, 0.2, 0.5)
        sev.keyframe_insert(data_path="location", frame=376)
        sev.keyframe_insert(data_path="rotation_euler", frame=376)
        sev.location = (21.2, 0.8, 14.08)
        sev.rotation_euler = (0.05, 1.5, 2.4)
        sev.keyframe_insert(data_path="location", frame=394)
        sev.keyframe_insert(data_path="rotation_euler", frame=394)
        _key_hide(sev, 566, True)

        fw = props["fallen_wheel"]
        _key_hide(fw, 1, True)
        _key_hide(fw, 575, True)
        _key_hide(fw, 576, False)
        fw.location = (19.5, 4.4, 16.5)
        fw.rotation_euler = (0.4, 0.3, 0.0)
        fw.keyframe_insert(data_path="location", frame=576)
        fw.keyframe_insert(data_path="rotation_euler", frame=576)
        fw.location = (19.2, 4.6, 14.12)
        fw.rotation_euler = (0.12, 0.25, 1.2)
        fw.keyframe_insert(data_path="location", frame=596)
        fw.keyframe_insert(data_path="rotation_euler", frame=596)

        kk_l = props["kk_lower"]
        kk_u = props["kk_upper"]
        _key_hide(kk_l, 1, True)
        _key_hide(kk_u, 1, True)
        _key_hide(kk_l, 673, True)
        _key_hide(kk_u, 673, True)
        _key_hide(kk_l, 674, False)
        _key_hide(kk_u, 674, False)

        kk_l.location = (19.5, 0.5, 14.0)
        kk_l.rotation_euler = (0.0, 0.0, 0.0)
        kk_l.keyframe_insert(data_path="location", frame=674)
        kk_u.location = (19.5, 0.5, 15.17)
        kk_u.rotation_euler = (0.0, 0.0, 0.0)
        kk_u.keyframe_insert(data_path="location", frame=674)
        kk_u.keyframe_insert(data_path="rotation_euler", frame=674)

        # Upper half separates and falls cleanly beside his standing legs onto rooftop concrete!
        kk_u.location = (19.5, -0.15, 14.18)
        kk_u.rotation_euler = (math.radians(-84), 0.12, 0.08)
        kk_u.keyframe_insert(data_path="location", frame=692)
        kk_u.keyframe_insert(data_path="rotation_euler", frame=692)

    # =========================================================================
    # CINEMATIC CAMERA RIG (Frames 1 - 720)
    # =========================================================================
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        if obj.name in ("Fight_Camera", "Camera_Target"):
            bpy.data.objects.remove(obj, do_unlink=True)

    target = bpy.data.objects.new("Camera_Target", None)
    target.empty_display_type = "PLAIN_AXES"
    target.empty_display_size = 0.4
    scene.collection.objects.link(target)

    cam_data = bpy.data.cameras.new("Fight_Camera")
    cam_data.clip_start = 0.05
    cam_data.clip_end = 250.0
    cam_obj = bpy.data.objects.new("Fight_Camera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    def cam_key(frame, cam_loc, tgt_loc, lens=35.0):
        cam_obj.location = cam_loc
        cam_obj.keyframe_insert(data_path="location", frame=frame)
        target.location = tgt_loc
        target.keyframe_insert(data_path="location", frame=frame)
        cam_data.lens = lens
        cam_data.keyframe_insert(data_path="lens", frame=frame)

    # Part 1 Shots (1-240)
    cam_key(1, (0.04, 1.25, 1.66), (0.0, 2.5, 1.65), 62.0)
    cam_key(16, (0.02, 1.38, 1.66), (0.0, 2.5, 1.66), 62.0)
    cam_key(17, (-0.42, -1.35, 1.70), (0.0, -2.5, 1.67), 56.0)
    cam_key(28, (-0.36, -1.45, 1.71), (0.0, -2.4, 1.67), 56.0)
    cam_key(29, (3.2, -0.4, 0.95), (0.0, 0.0, 1.15), 30.0)
    cam_key(42, (2.6, 0.2, 1.35), (0.0, 0.0, 1.25), 34.0)
    cam_key(58, (2.2, 0.6, 1.40), (0.0, 0.0, 1.25), 34.0)
    cam_key(59, (-1.20, -2.15, 1.15), (0.05, 0.45, 1.45), 26.0)
    cam_key(72, (-1.08, -1.95, 1.20), (0.05, 0.45, 1.46), 25.0)
    cam_key(90, (-1.25, -2.05, 1.25), (0.05, 0.80, 1.42), 26.0)
    cam_key(91, (4.2, -0.6, 1.45), (0.0, 0.9, 1.25), 30.0)
    cam_key(112, (3.6, -1.6, 1.35), (0.0, -0.5, 1.20), 32.0)
    cam_key(126, (2.8, -2.0, 1.30), (0.0, -1.2, 1.20), 32.0)
    cam_key(127, (-1.6, -3.2, 1.40), (0.0, 0.2, 1.30), 34.0)
    cam_key(148, (-2.6, 0.5, 1.65), (0.0, 2.8, 1.35), 30.0)
    cam_key(158, (-2.4, 1.0, 1.50), (0.0, 2.5, 1.25), 32.0)
    cam_key(159, (3.4, 0.0, 1.15), (0.0, 0.2, 1.20), 30.0)
    cam_key(174, (2.8, 0.2, 1.25), (0.0, 0.2, 1.20), 28.0)
    cam_key(175, (2.1, 0.15, 1.10), (0.0, 0.2, 1.20), 26.0)
    cam_key(178, (1.85, 0.25, 1.05), (0.0, 0.2, 1.22), 24.0)
    cam_key(180, (2.05, 0.05, 1.25), (0.0, 0.2, 1.18), 24.0)
    cam_key(183, (1.80, 0.30, 1.02), (0.0, 0.2, 1.24), 24.0)
    cam_key(186, (2.02, 0.10, 1.20), (0.0, 0.2, 1.20), 25.0)
    cam_key(198, (2.60, 0.15, 1.30), (0.0, 0.2, 1.20), 26.0)
    cam_key(199, (1.65, -0.35, 1.62), (0.0, -2.2, 1.48), 34.0)
    cam_key(216, (1.95, -0.20, 1.68), (0.0, -2.0, 1.48), 32.0)
    cam_key(217, (-4.5, -2.4, 2.05), (0.0, 1.4, 1.35), 24.0)
    cam_key(230, (-4.9, 0.6, 2.25), (0.0, 2.2, 1.35), 23.0)
    cam_key(240, (-5.2, 2.2, 2.40), (0.0, 3.2, 1.35), 21.0)

    # Part 2 & 3 Shots (241-720)
    # 241-258: Sukuna Ten Shadows summon
    cam_key(241, (0.95, 2.5, 1.55), (0.0, 4.2, 1.45), 42.0)
    cam_key(258, (1.05, 2.2, 1.45), (0.0, 3.6, 1.35), 38.0)
    # 259-284: Mahoraga + Agito rise from shadows!
    cam_key(259, (2.6, -2.2, 0.85), (-0.8, 2.2, 1.65), 23.0)
    cam_key(284, (2.8, -2.6, 0.95), (-0.8, 2.2, 2.05), 22.0)
    # 285-312: Leap onto Shinjuku Building Rooftop (Z=14m)!
    cam_key(285, (-5.5, -1.5, 6.5), (9.5, 2.5, 12.0), 22.0)
    cam_key(306, (13.8, -3.5, 16.5), (19.5, 3.2, 15.2), 24.0)
    # 313-366: 3v1 Rooftop destruction + Red + Adaptation Wheel Turn
    cam_key(313, (25.2, -1.8, 16.2), (19.2, 3.2, 15.3), 24.0)
    cam_key(348, (23.2, 0.8, 16.4), (19.5, 4.2, 16.2), 26.0)
    cam_key(366, (21.8, 1.6, 16.8), (19.5, 4.6, 16.9), 34.0)
    # 367-396: Mahoraga Severs Gojo's Right Arm!
    cam_key(367, (22.6, -0.4, 15.6), (19.6, 1.8, 15.2), 28.0)
    cam_key(382, (22.8, -0.8, 15.4), (20.1, 1.2, 14.9), 26.0)
    cam_key(396, (23.2, -1.2, 15.5), (19.8, 1.0, 14.9), 26.0)
    # 397-480: One-armed Gojo vs Agito + Sukuna
    cam_key(397, (14.5, -1.5, 16.0), (18.8, 2.2, 15.2), 24.0)
    cam_key(445, (15.0, -0.4, 15.8), (18.4, 2.4, 15.2), 26.0)
    cam_key(480, (16.2, -3.2, 15.6), (19.2, 1.0, 15.0), 25.0)
    # 481-535: Reverse Cursed Technique Arm Regeneration!
    cam_key(481, (21.9, -2.9, 15.55), (19.65, -1.45, 15.25), 34.0)
    cam_key(528, (21.7, -2.7, 15.60), (19.65, -1.45, 15.25), 32.0)
    # 536-615: Unlimited Hollow Purple Destroys Mahoraga & Agito! (From open Shinjuku street corridor X=6.5!)
    cam_key(536, (7.5, -2.5, 18.8), (19.5, 2.8, 16.2), 22.0)
    cam_key(576, (6.2, -3.2, 19.6), (19.5, 3.8, 16.0), 20.0)
    cam_key(615, (8.2, -2.0, 18.4), (19.6, 4.5, 15.4), 22.0)
    # 616-664: Battered Sukuna prepares World Cutting Slash
    cam_key(616, (18.0, 3.2, 15.4), (20.0, 7.0, 15.2), 34.0)
    cam_key(664, (18.2, 3.6, 15.5), (19.8, 6.8, 15.3), 36.0)
    # 665-720: WORLD CUTTING SLASH -> Gojo Kit-Kat Bisection!
    cam_key(665, (23.8, -1.6, 15.8), (19.5, 1.2, 15.2), 26.0)
    cam_key(675, (23.4, -1.8, 15.6), (19.5, 0.5, 15.0), 26.0)
    cam_key(694, (22.6, -2.2, 15.3), (19.5, 1.5, 14.9), 28.0)
    cam_key(720, (22.4, -2.6, 15.4), (19.6, 3.8, 15.2), 26.0)

    cut_boundaries = [
        16, 28, 58, 90, 126, 158, 174, 198, 216, 240,
        258, 284, 312, 366, 396, 480, 535, 615, 664,
    ]
    set_constant_at_frames(cam_obj, cut_boundaries)
    set_constant_at_frames(target, cut_boundaries)
    set_constant_at_frames(cam_data, cut_boundaries)

    scene.frame_set(1)
    return cam_obj
