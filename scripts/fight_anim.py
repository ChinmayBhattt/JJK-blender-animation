"""10-second (240 frames @ 24 fps) Gojo vs Sukuna fight choreography & cinematic camera cuts."""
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
    """Force CONSTANT interpolation right before instant camera cuts."""
    cut_set = set(cut_frames)
    for fc in _get_fcurves(owner):
        for kp in fc.keyframe_points:
            if round(kp.co.x) in cut_set:
                kp.interpolation = "CONSTANT"


def pose_rig(arm_obj, frame, world_loc, world_rot_z, pelvis_dz=0.0, dirs=None, twists=None):
    """Solve hierarchical rig-space bone orientations and insert keyframes."""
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
            pbone.location = (0.0, pelvis_dz, 0.0) if False else (0.0, 0.0, 0.0)
            # In pelvis local space, +Y is world +Z (up)
            pbone.location = (0.0, pelvis_dz, 0.0)
            pbone.keyframe_insert(data_path="location", frame=frame)


def base_stance(leaning=0.08, twist=0.0, crouch=0.0):
    """Baseline athletic martial arts guard pose."""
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


def animate_fight(gojo, sukuna, mahoraga=None):
    # Clear old animation data
    objs = [gojo, sukuna] + ([mahoraga] if mahoraga else [])
    for obj in objs:
        obj.animation_data_clear()

    # =========================================================================
    # GOJO CHOREOGRAPHY (Frames 1 - 240)
    # =========================================================================
    # Beat 1: Staredown & Sonic Dash (1-36)
    g_ready = base_stance(leaning=0.14)
    g_ready["upper_arm.L"] = (-0.25, 0.55, -0.45)
    g_ready["forearm.L"] = (0.25, 0.70, 0.55)
    g_ready["upper_arm.R"] = (0.45, -0.15, -0.75)
    g_ready["forearm.R"] = (0.20, 0.55, -0.40)

    pose_rig(gojo, 1, (0.0, -2.5, 0.0), 0.0, pelvis_dz=-0.03, dirs=g_ready, twists={"chest": -12})
    pose_rig(gojo, 18, (0.0, -2.5, 0.0), 0.0, pelvis_dz=-0.02, dirs=merge_pose(g_ready, {"head": (-0.08, 0.12, 1.0)}), twists={"chest": -15, "head": 12})
    pose_rig(gojo, 28, (0.0, -2.4, 0.0), 0.0, pelvis_dz=-0.04, dirs=g_ready, twists={"chest": -15})

    # Crouch & sonic dash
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

    # Beat 2: High-Speed Taijutsu (37-90)
    # Frame 40: Gojo left jab
    g_jab = merge_pose(base_stance(leaning=0.25), {
        "upper_arm.L": (0.05, 1.0, 0.12),
        "forearm.L": (0.02, 1.0, 0.10),
        "hand.L": (0.0, 1.0, 0.08),
        "upper_arm.R": (0.35, 0.25, -0.65),
        "forearm.R": (-0.25, 0.65, 0.55),
    })
    pose_rig(gojo, 40, (0.0, -0.65, 0.0), 0.0, pelvis_dz=-0.05, dirs=g_jab, twists={"chest": 28, "head": -18})

    # Frame 48: Gojo ducks & body blow right
    g_body = merge_pose(base_stance(leaning=0.45, crouch=0.4), {
        "upper_arm.L": (-0.45, 0.45, -0.35),
        "forearm.L": (0.30, 0.45, 0.75),
        "upper_arm.R": (-0.05, 1.0, 0.05),
        "forearm.R": (-0.05, 1.0, 0.15),
    })
    pose_rig(gojo, 48, (0.10, -0.55, 0.0), -0.1, pelvis_dz=-0.18, dirs=g_body, twists={"chest": -32, "head": 20})

    # Frame 56: Block & recoil
    pose_rig(gojo, 56, (-0.1, -0.85, 0.0), 0.0, pelvis_dz=-0.08, dirs=g_ready, twists={"chest": -10})

    # Frames 60-84: Signature Image 3 High Roundhouse Kick!
    g_kick_wind = merge_pose(base_stance(leaning=0.15), {
        "thigh.R": (0.55, 0.65, 0.10),
        "shin.R": (0.15, -0.35, -0.85),
    })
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

    # Beat 3: Land back, Infinity Deflection & Lapse Blue (91-150)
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

    # Lapse Blue aim (128-150)
    g_blue = merge_pose(g_infinity, {
        "spine": (0.0, 0.12, 1.0),
        "upper_arm.R": (0.02, 0.98, 0.22),
        "forearm.R": (0.02, 0.98, 0.22),
    })
    pose_rig(gojo, 130, (0.0, -1.8, 0.0), 0.0, pelvis_dz=-0.02, dirs=g_blue, twists={"chest": 18})
    pose_rig(gojo, 148, (0.0, -1.7, 0.0), 0.0, pelvis_dz=-0.02, dirs=g_blue, twists={"chest": 22})

    # Beat 4: Reversal Red & BLACK FLASH Dash Clash (151-198)
    pose_rig(gojo, 158, (0.0, -2.0, 0.0), 0.0, pelvis_dz=-0.04, dirs=g_blue, twists={"chest": 18})
    # Dash forward into Black Flash right straight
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
    # Hit-stop hold frames 178-188
    pose_rig(gojo, 188, (0.0, -0.48, 0.15), 0.0, pelvis_dz=-0.05, dirs=g_bf_punch, twists={"chest": -35, "head": 25})

    # Beat 5: Recoil back & HOLLOW PURPLE (198-240)
    g_purple_charge = merge_pose(base_stance(leaning=-0.05), {
        "upper_arm.L": (-0.85, 0.35, 0.25),
        "forearm.L": (-0.80, 0.45, 0.30),
        "upper_arm.R": (0.85, 0.35, 0.25),
        "forearm.R": (0.80, 0.45, 0.30),
    })
    g_purple_fire = merge_pose(base_stance(leaning=0.10), {
        "upper_arm.L": (-0.12, 0.95, 0.22),
        "forearm.L": (0.08, 0.95, 0.22),
        "upper_arm.R": (0.12, 0.95, 0.22),
        "forearm.R": (-0.08, 0.95, 0.22),
    })
    pose_rig(gojo, 200, (0.0, -2.5, 0.0), 0.0, pelvis_dz=0.0, dirs=g_purple_charge)
    pose_rig(gojo, 214, (0.0, -2.5, 0.0), 0.0, pelvis_dz=0.0, dirs=g_purple_fire)
    pose_rig(gojo, 240, (0.0, -2.6, 0.0), 0.0, pelvis_dz=-0.02, dirs=g_purple_fire)

    # --- PART 2 GOJO (Frames 241 - 480) ---
    pose_rig(gojo, 286, (0.0, -2.5, 0.0), 0.0, pelvis_dz=-0.04, dirs=g_ready, twists={"chest": -10})
    # Sidestep & block Mahoraga's Sword of Extermination cleave (frames 304-316)
    g_guard_up = merge_pose(base_stance(leaning=0.18, crouch=0.2), {
        "upper_arm.L": (-0.35, 0.70, 0.55),
        "forearm.L": (0.25, 0.50, 0.85),
        "upper_arm.R": (0.35, 0.65, 0.45),
        "forearm.R": (-0.25, 0.50, 0.80),
    })
    pose_rig(gojo, 306, (-0.55, -2.6, 0.0), 0.15, pelvis_dz=-0.10, dirs=g_guard_up, twists={"chest": 18})
    # Dodge Sukuna flank slashes & backflip to center-back (324-340)
    pose_rig(gojo, 326, (-0.95, -2.9, 0.35), 0.25, pelvis_dz=-0.05, dirs=g_dash)
    pose_rig(gojo, 340, (0.0, -2.8, 0.0), 0.0, pelvis_dz=-0.04, dirs=g_blue, twists={"chest": 20})
    # Fire Reversal Red point-blank (342-354)
    pose_rig(gojo, 351, (0.0, -2.6, 0.0), 0.0, pelvis_dz=-0.05, dirs=g_blue, twists={"chest": 28})
    # Knocked sliding back by Adapted Mahoraga slam (386-404)
    g_recoil = merge_pose(base_stance(leaning=-0.35), {
        "upper_arm.L": (-0.55, 0.45, 0.45),
        "upper_arm.R": (0.55, 0.45, 0.45),
    })
    pose_rig(gojo, 386, (0.0, -2.7, 0.05), 0.0, pelvis_dz=-0.06, dirs=g_guard_up)
    pose_rig(gojo, 404, (0.0, -4.4, 0.0), 0.0, pelvis_dz=-0.10, dirs=g_recoil)
    # Float up & cast Unlimited Hollow Purple (412-480)
    g_ult_cast = merge_pose(base_stance(leaning=-0.10), {
        "upper_arm.L": (-0.30, 0.35, 0.88),
        "forearm.L": (-0.15, 0.25, 0.95),
        "upper_arm.R": (0.30, 0.35, 0.88),
        "forearm.R": (0.15, 0.25, 0.95),
    })
    pose_rig(gojo, 415, (0.0, -4.2, 0.45), 0.0, pelvis_dz=0.0, dirs=g_ult_cast)
    pose_rig(gojo, 438, (0.0, -4.2, 0.55), 0.0, pelvis_dz=0.0, dirs=g_purple_fire)
    pose_rig(gojo, 480, (0.0, -4.4, 0.45), 0.0, pelvis_dz=0.0, dirs=g_purple_fire)

    # =========================================================================
    # SUKUNA CHOREOGRAPHY (Frames 1 - 240, facing -Y => rot_z = pi)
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

    # Dash forward
    s_dash = merge_pose(base_stance(leaning=0.65, crouch=0.5), {
        "upper_arm.L": (-0.45, -0.55, -0.55),
        "forearm.L": (-0.30, -0.60, -0.40),
        "upper_arm.R": (0.45, -0.55, -0.55),
        "forearm.R": (0.30, -0.60, -0.40),
    })
    pose_rig(sukuna, 32, (0.0, 2.1, 0.0), math.pi, pelvis_dz=-0.22, dirs=s_dash)
    pose_rig(sukuna, 36, (0.0, 0.85, 0.05), math.pi, pelvis_dz=-0.12, dirs=s_dash)

    # Frame 40: Sukuna parries Gojo jab
    s_parry = merge_pose(base_stance(leaning=0.15), {
        "upper_arm.R": (0.15, 0.75, 0.55),
        "forearm.R": (-0.45, 0.35, 0.75),
        "upper_arm.L": (-0.45, 0.35, -0.55),
        "forearm.L": (0.15, 0.75, 0.45),
    })
    pose_rig(sukuna, 40, (0.0, 0.65, 0.0), math.pi, pelvis_dz=-0.05, dirs=s_parry, twists={"chest": -22})

    # Frame 48: Sukuna hook counter
    s_hook = merge_pose(base_stance(leaning=0.28), {
        "upper_arm.L": (-0.15, 0.95, 0.15),
        "forearm.L": (0.45, 0.80, 0.25),
        "upper_arm.R": (0.40, 0.15, -0.75),
        "forearm.R": (-0.25, 0.55, 0.65),
    })
    pose_rig(sukuna, 48, (-0.10, 0.55, 0.0), math.pi + 0.1, pelvis_dz=-0.08, dirs=s_hook, twists={"chest": 30})
    pose_rig(sukuna, 56, (0.05, 0.85, 0.0), math.pi, pelvis_dz=-0.06, dirs=s_ready)

    # Frames 64-84: Signature Image 3 Sukuna raised-arm counter pose against Gojo's high kick!
    s_img3_counter = merge_pose(base_stance(leaning=-0.12), {
        "pelvis": (0.12, -0.10, 1.0),
        "spine": (0.15, -0.05, 1.0),
        "chest": (0.18, 0.05, 1.0),
        "head": (-0.10, 0.18, 1.0),
        # Raised right arm high like Image 3!
        "upper_arm.R": (0.65, 0.25, 0.68),
        "forearm.R": (-0.35, 0.45, 0.82),
        # Coiled left fist behind hip like Image 3!
        "upper_arm.L": (-0.65, -0.35, -0.45),
        "forearm.L": (-0.10, 0.85, 0.15),
        "thigh.L": (-0.22, 0.35, -0.92),
        "shin.L": (-0.18, -0.25, -0.95),
        "thigh.R": (0.25, -0.35, -0.90),
        "shin.R": (0.20, -0.45, -0.85),
    })
    pose_rig(sukuna, 68, (0.15, 0.70, 0.0), math.pi - 0.30, pelvis_dz=-0.06, dirs=s_img3_counter, twists={"chest": -28, "head": 22})
    pose_rig(sukuna, 78, (0.15, 0.70, 0.0), math.pi - 0.30, pelvis_dz=-0.06, dirs=s_img3_counter, twists={"chest": -28, "head": 22})

    # Frame 83: Sukuna sweeps palm counter & leaps back to cast Dismantle
    pose_rig(sukuna, 84, (0.0, 0.90, 0.0), math.pi, pelvis_dz=-0.05, dirs=s_hook, twists={"chest": 32})

    # Beat 3: Dismantle Slash Barrage (92-126) & Hit by Blue (142-154)
    s_slash = merge_pose(base_stance(leaning=0.18), {
        "upper_arm.R": (0.20, 0.95, 0.30),
        "forearm.R": (-0.15, 0.95, 0.25),
        "upper_arm.L": (-0.20, 0.95, 0.25),
        "forearm.L": (0.15, 0.95, 0.20),
    })
    pose_rig(sukuna, 93, (0.0, 4.0, 0.0), math.pi, pelvis_dz=-0.04, dirs=s_slash, twists={"chest": 24})
    pose_rig(sukuna, 118, (0.0, 4.0, 0.0), math.pi, pelvis_dz=-0.04, dirs=s_slash, twists={"chest": -24})

    # Knocked back by Lapse Blue around 144-154
    s_hit = merge_pose(base_stance(leaning=-0.45), {
        "upper_arm.L": (-0.65, 0.45, 0.45),
        "upper_arm.R": (0.65, 0.45, 0.45),
        "thigh.L": (-0.25, 0.55, -0.75),
        "thigh.R": (0.25, 0.45, -0.80),
    })
    pose_rig(sukuna, 145, (0.0, 3.8, 0.35), math.pi, pelvis_dz=0.0, dirs=s_hit)
    pose_rig(sukuna, 155, (0.0, 3.3, 0.0), math.pi, pelvis_dz=-0.12, dirs=s_ready)

    # Beat 4: Black Flash Clash (170-198)
    s_bf_punch = merge_pose(base_stance(leaning=0.38, crouch=0.25), {
        "upper_arm.R": (0.0, 1.0, 0.15),
        "forearm.R": (0.0, 1.0, 0.12),
        "hand.R": (0.0, 1.0, 0.10),
        "upper_arm.L": (-0.55, -0.40, -0.55),
        "forearm.L": (-0.30, -0.25, -0.80),
    })
    pose_rig(sukuna, 170, (0.0, 1.6, 0.05), math.pi, pelvis_dz=-0.12, dirs=s_dash)
    pose_rig(sukuna, 178, (0.0, 0.85, 0.15), math.pi, pelvis_dz=-0.05, dirs=s_bf_punch, twists={"chest": -35, "head": 25})
    pose_rig(sukuna, 188, (0.0, 0.88, 0.15), math.pi, pelvis_dz=-0.05, dirs=s_bf_punch, twists={"chest": -35, "head": 25})

    # Beat 5: Brace against Hollow Purple (200-240)
    s_brace = merge_pose(base_stance(leaning=0.25, crouch=0.35), {
        "upper_arm.L": (-0.15, 0.80, 0.55),
        "forearm.L": (0.55, 0.45, 0.70),
        "upper_arm.R": (0.15, 0.80, 0.55),
        "forearm.R": (-0.55, 0.45, 0.70),
    })
    pose_rig(sukuna, 202, (0.0, 3.6, 0.0), math.pi, pelvis_dz=-0.15, dirs=s_brace)
    pose_rig(sukuna, 224, (0.0, 3.8, 0.0), math.pi, pelvis_dz=-0.18, dirs=s_brace)
    pose_rig(sukuna, 240, (0.0, 4.3, 0.05), math.pi, pelvis_dz=-0.20, dirs=s_hit)

    # --- PART 2 SUKUNA (Frames 241 - 480): Ten Shadows Summon & 2v1 Flank ---
    s_summon = merge_pose(base_stance(leaning=0.10, crouch=0.20), {
        "upper_arm.L": (-0.25, 0.72, -0.15),
        "forearm.L": (0.45, 0.72, 0.25),
        "upper_arm.R": (0.25, 0.72, -0.15),
        "forearm.R": (-0.45, 0.72, 0.25),
    })
    pose_rig(sukuna, 246, (0.0, 4.2, 0.0), math.pi, pelvis_dz=-0.08, dirs=s_summon)
    pose_rig(sukuna, 260, (0.0, 4.2, 0.0), math.pi, pelvis_dz=-0.10, dirs=s_summon)
    pose_rig(sukuna, 286, (0.0, 4.2, 0.0), math.pi, pelvis_dz=-0.04, dirs=s_ready)
    # 2v1 flank dash behind/beside Gojo (316-338)
    pose_rig(sukuna, 316, (1.4, -0.4, 0.0), math.pi + 0.35, pelvis_dz=-0.10, dirs=s_dash)
    pose_rig(sukuna, 325, (1.3, -1.7, 0.0), math.pi + 0.75, pelvis_dz=-0.06, dirs=s_slash, twists={"chest": 25})
    pose_rig(sukuna, 342, (1.7, 1.0, 0.0), math.pi - 0.15, pelvis_dz=-0.04, dirs=s_ready)
    pose_rig(sukuna, 405, (1.7, 1.0, 0.0), math.pi - 0.15, pelvis_dz=-0.04, dirs=s_ready)
    # Brace as Unlimited Hollow Purple detonates overhead (438-480)
    pose_rig(sukuna, 439, (1.7, 1.2, 0.0), math.pi, pelvis_dz=-0.12, dirs=s_brace)
    pose_rig(sukuna, 480, (2.2, 2.5, 0.10), math.pi, pelvis_dz=-0.18, dirs=s_hit)

    # =========================================================================
    # MAHORAGA CHOREOGRAPHY (Frames 1 - 480)
    # =========================================================================
    if mahoraga is not None:
        m_rise = merge_pose(base_stance(leaning=-0.08), {
            "wheel": (0.0, 0.0, 1.0),
            "upper_arm.L": (-0.65, 0.25, -0.35),
            "forearm.L": (-0.35, 0.55, 0.35),
            "upper_arm.R": (0.65, 0.25, -0.35),
            "forearm.R": (0.35, 0.55, 0.35),
        })
        # Stay hidden below street during Part 1 (frames 1-254)
        mahoraga.hide_render = True
        mahoraga.keyframe_insert(data_path="hide_render", frame=1)
        pose_rig(mahoraga, 1, (0.0, 2.2, -3.8), math.pi, pelvis_dz=0.0, dirs=m_rise)
        pose_rig(mahoraga, 254, (0.0, 2.2, -3.8), math.pi, pelvis_dz=0.0, dirs=m_rise)

        mahoraga.hide_render = False
        mahoraga.keyframe_insert(data_path="hide_render", frame=255)
        # Rise out of Ten Shadows pool (255-282)
        pose_rig(mahoraga, 266, (0.0, 2.2, -1.2), math.pi, pelvis_dz=-0.10, dirs=m_rise)
        pose_rig(mahoraga, 280, (0.0, 2.2, 0.0), math.pi, pelvis_dz=-0.12, dirs=m_rise)

        # Charge forward & swing Sword of Extermination (292-315)
        m_windup = merge_pose(base_stance(leaning=0.22, crouch=0.2), {
            "wheel": (0.0, 0.0, 1.0),
            "upper_arm.R": (0.35, 0.45, 0.85),
            "forearm.R": (0.15, 0.70, 0.65),
            "upper_arm.L": (-0.55, 0.35, -0.45),
        })
        m_cleave = merge_pose(base_stance(leaning=0.45, crouch=0.25), {
            "wheel": (0.0, 0.0, 1.0),
            "upper_arm.R": (0.10, 0.92, -0.35),
            "forearm.R": (0.0, 0.95, -0.35),
            "upper_arm.L": (-0.55, -0.25, -0.60),
        })
        pose_rig(mahoraga, 296, (0.0, 0.2, 0.0), math.pi, pelvis_dz=-0.08, dirs=m_windup, twists={"chest": -28})
        pose_rig(mahoraga, 308, (0.0, -0.8, 0.0), math.pi, pelvis_dz=-0.10, dirs=m_cleave, twists={"chest": 32})
        pose_rig(mahoraga, 336, (0.0, -0.6, 0.0), math.pi, pelvis_dz=-0.08, dirs=m_windup)

        # Hit by Gojo Reversal Red (351) -> Recoil & ADAPTATION WHEEL TURN (358-370)
        m_hit = merge_pose(base_stance(leaning=-0.32), {
            "wheel": (0.0, 0.0, 1.0),
            "upper_arm.L": (-0.65, 0.40, 0.35),
            "upper_arm.R": (0.65, 0.40, 0.35),
        })
        pose_rig(mahoraga, 353, (0.0, 0.4, 0.0), math.pi, pelvis_dz=-0.05, dirs=m_hit, twists={"wheel": 0.0})
        pose_rig(mahoraga, 368, (0.0, 0.4, 0.0), math.pi, pelvis_dz=-0.04, dirs=m_rise, twists={"wheel": 45.0})

        # Adapted Heavy Slam sending Gojo back (378-396)
        pose_rig(mahoraga, 380, (0.0, -0.9, 0.0), math.pi, pelvis_dz=-0.08, dirs=m_windup, twists={"chest": -30, "wheel": 45.0})
        pose_rig(mahoraga, 388, (0.0, -1.6, 0.0), math.pi, pelvis_dz=-0.12, dirs=m_cleave, twists={"chest": 35, "wheel": 45.0})
        pose_rig(mahoraga, 410, (0.0, -1.2, 0.0), math.pi, pelvis_dz=-0.06, dirs=m_rise, twists={"wheel": 90.0})

        # Look up & brace against Unlimited Hollow Purple (438-480)
        pose_rig(mahoraga, 439, (0.0, -1.0, 0.0), math.pi, pelvis_dz=-0.10, dirs=m_hit, twists={"wheel": 90.0})
        pose_rig(mahoraga, 480, (0.0, 0.2, 0.2), math.pi, pelvis_dz=-0.15, dirs=m_hit, twists={"wheel": 135.0})

    # =========================================================================
    # CINEMATIC CAMERA RIG (Cuts + Tracking + Shake)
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

    # Shot 1 (1-16): Sukuna portrait close-up (Image 1 vibe!)
    cam_key(1, (0.04, 1.25, 1.66), (0.0, 2.5, 1.65), 62.0)
    cam_key(16, (0.02, 1.38, 1.66), (0.0, 2.5, 1.66), 62.0)

    # Shot 2 (17-28): Gojo three-quarter grin close-up (Image 2 vibe!)
    cam_key(17, (-0.42, -1.35, 1.70), (0.0, -2.5, 1.67), 56.0)
    cam_key(28, (-0.36, -1.45, 1.71), (0.0, -2.4, 1.67), 56.0)

    # Shot 3 (29-58): Low street dash & taijutsu clash
    cam_key(29, (3.2, -0.4, 0.95), (0.0, 0.0, 1.15), 30.0)
    cam_key(42, (2.6, 0.2, 1.35), (0.0, 0.0, 1.25), 34.0)
    cam_key(58, (2.2, 0.6, 1.40), (0.0, 0.0, 1.25), 34.0)

    # Shot 4 (59-90): Iconic Image 3 over-the-shoulder low kick shot!
    cam_key(59, (-1.20, -2.15, 1.15), (0.05, 0.45, 1.45), 26.0)
    cam_key(72, (-1.08, -1.95, 1.20), (0.05, 0.45, 1.46), 25.0)
    cam_key(90, (-1.25, -2.05, 1.25), (0.05, 0.80, 1.42), 26.0)

    # Shot 5 (91-126): Dismantle Barrage vs Infinity
    cam_key(91, (4.2, -0.6, 1.45), (0.0, 0.9, 1.25), 30.0)
    cam_key(112, (3.6, -1.6, 1.35), (0.0, -0.5, 1.20), 32.0)
    cam_key(126, (2.8, -2.0, 1.30), (0.0, -1.2, 1.20), 32.0)

    # Shot 6 (127-158): Lapse Blue push-in & blast
    cam_key(127, (-1.6, -3.2, 1.40), (0.0, 0.2, 1.30), 34.0)
    cam_key(148, (-2.6, 0.5, 1.65), (0.0, 2.8, 1.35), 30.0)
    cam_key(158, (-2.4, 1.0, 1.50), (0.0, 2.5, 1.25), 32.0)

    # Shot 7 (159-174): Final Clash Dash
    cam_key(159, (3.4, 0.0, 1.15), (0.0, 0.2, 1.20), 30.0)
    cam_key(174, (2.8, 0.2, 1.25), (0.0, 0.2, 1.20), 28.0)

    # Shot 8 (175-198): BLACK FLASH tight impact + camera shake
    cam_key(175, (2.1, 0.15, 1.10), (0.0, 0.2, 1.20), 26.0)
    cam_key(178, (1.85, 0.25, 1.05), (0.0, 0.2, 1.22), 24.0)
    cam_key(180, (2.05, 0.05, 1.25), (0.0, 0.2, 1.18), 24.0)
    cam_key(183, (1.80, 0.30, 1.02), (0.0, 0.2, 1.24), 24.0)
    cam_key(186, (2.02, 0.10, 1.20), (0.0, 0.2, 1.20), 25.0)
    cam_key(198, (2.60, 0.15, 1.30), (0.0, 0.2, 1.20), 26.0)

    # Shot 9 (199-240): Hollow Purple Build & Climax
    cam_key(199, (1.65, -0.35, 1.62), (0.0, -2.2, 1.48), 34.0)
    cam_key(216, (1.95, -0.20, 1.68), (0.0, -2.0, 1.48), 32.0)
    cam_key(217, (-4.5, -2.4, 2.05), (0.0, 1.4, 1.35), 24.0)
    cam_key(230, (-4.9, 0.6, 2.25), (0.0, 2.2, 1.35), 23.0)
    cam_key(240, (-5.2, 2.2, 2.40), (0.0, 3.2, 1.35), 21.0)

    # --- PART 2 CAMERA CUTS (Frames 241 - 480) ---
    # Shot 10 (241-258): Sukuna Ten Shadows hand-sign close-up
    cam_key(241, (0.85, 2.6, 1.55), (0.0, 4.2, 1.45), 42.0)
    cam_key(258, (0.95, 2.3, 1.40), (0.0, 3.6, 1.35), 38.0)

    # Shot 11 (259-285): Low heroic upward tilt as Mahoraga rises!
    cam_key(259, (-2.6, -1.2, 0.75), (0.0, 2.2, 1.65), 24.0)
    cam_key(282, (-2.8, -1.6, 0.85), (0.0, 2.2, 2.15), 23.0)

    # Shot 12 (286-316): Mahoraga charges & swings Sword of Extermination at Gojo
    cam_key(286, (3.6, -1.4, 1.55), (-0.2, -1.8, 1.65), 26.0)
    cam_key(312, (3.2, -2.4, 1.40), (-0.3, -2.0, 1.55), 25.0)

    # Shot 13 (317-340): 2v1 Flanking angle (Sukuna + Mahoraga pressing Gojo)
    cam_key(317, (-3.4, -3.8, 1.85), (0.1, -1.8, 1.45), 24.0)
    cam_key(340, (-3.0, -4.2, 1.75), (0.0, -1.8, 1.45), 25.0)

    # Shot 14 (341-374): Gojo Reversal Red vs Mahoraga -> Golden Wheel Adaptation Close-up!
    cam_key(341, (3.4, -1.8, 1.65), (0.0, -1.0, 1.55), 26.0)
    cam_key(356, (2.6, -0.8, 2.45), (0.0, 0.4, 2.85), 34.0)
    cam_key(374, (2.2, -0.6, 2.55), (0.0, 0.4, 2.95), 36.0)

    # Shot 15 (375-405): Adapted Mahoraga heavy slam & Gojo flying back
    cam_key(375, (-3.8, -2.8, 1.45), (0.0, -2.0, 1.40), 24.0)
    cam_key(405, (-4.2, -4.8, 1.50), (0.0, -3.2, 1.35), 24.0)

    # Shot 16 (406-438): Gojo floating & launching Red into Blue overhead
    cam_key(406, (2.8, -5.8, 1.35), (0.0, -3.0, 2.25), 26.0)
    cam_key(438, (4.8, -2.6, 2.15), (0.0, 0.5, 3.35), 22.0)

    # Shot 17 (439-480): UNLIMITED HOLLOW PURPLE SUPERNOVA wide-street climax + shake!
    cam_key(439, (-6.2, -5.8, 2.20), (0.0, 0.5, 2.60), 20.0)
    cam_key(444, (-6.5, -6.0, 2.55), (0.0, 0.5, 2.40), 19.0)
    cam_key(450, (-6.1, -6.2, 2.05), (0.0, 0.5, 2.75), 19.0)
    cam_key(465, (-6.8, -6.6, 2.45), (0.0, 0.5, 2.55), 18.0)
    cam_key(480, (-7.4, -7.2, 2.65), (0.0, 0.5, 2.45), 18.0)

    # Make instant anime shot cuts crisp!
    cut_boundaries = [16, 28, 58, 90, 126, 158, 174, 198, 216, 240, 258, 285, 316, 340, 374, 405, 438]
    set_constant_at_frames(cam_obj, cut_boundaries)
    set_constant_at_frames(target, cut_boundaries)
    set_constant_at_frames(cam_data, cut_boundaries)

    scene.frame_set(1)
    return cam_obj
