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
    gojo, sukuna, mahoraga, agito, props = characters.build_characters()
    vfx.build_vfx()
    fight_anim.animate_fight(gojo, sukuna, mahoraga, agito, props)

    mix_wav = "/Users/chinmaybhatt/blend/audio/fight_mix.wav"
    if os.path.exists(mix_wav):
        s = bpy.context.scene
        if not s.sequence_editor:
            s.sequence_editor_create()
        se = s.sequence_editor
        coll = se.strips if hasattr(se, "strips") else se.sequences
        for st in list(coll):
            coll.remove(st)
        snd_strip = coll.new_sound(name="Gojo_vs_Sukuna_Audio", filepath=mix_wav, channel=1, frame_start=1)
        snd_strip.volume = 1.0
        s.sync_mode = "AUDIO_SYNC"

    blend_path = "/Users/chinmaybhatt/blend/gojo_vs_sukuna.blend"
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved {blend_path} | frames {bpy.context.scene.frame_start}-{bpy.context.scene.frame_end} @ {bpy.context.scene.render.fps} fps")


if __name__ == "__main__":
    main()
