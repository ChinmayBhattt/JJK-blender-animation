"""Master build script for the 10-second Gojo vs Sukuna fight in Blender."""
import os
import sys
import bpy

SCRIPTS_DIR = "/Users/chinmaybhatt/blend/scripts"
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import importlib
import materials
import env_shinjuku
import characters
import vfx
import fight_anim

for mod in (materials, env_shinjuku, characters, vfx, fight_anim):
    importlib.reload(mod)


def main():
    env_shinjuku.clear_scene()
    env_shinjuku.setup_render_and_world(bpy.context.scene)
    env_shinjuku.build_shinjuku_street()
    gojo, sukuna = characters.build_characters()
    vfx.build_vfx()
    fight_anim.animate_fight(gojo, sukuna)

    blend_path = "/Users/chinmaybhatt/blend/gojo_vs_sukuna.blend"
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved {blend_path} | frames {bpy.context.scene.frame_start}-{bpy.context.scene.frame_end} @ {bpy.context.scene.render.fps} fps")


if __name__ == "__main__":
    main()
