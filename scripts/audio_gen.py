"""Generate mature anime-style Gojo & Sukuna neural dialogue (edge-tts) + synthesized fight SFX."""
import math
import os
import subprocess
import wave
import numpy as np

AUDIO_DIR = "/Users/chinmaybhatt/blend/audio"
SR = 48000
DURATION = 20.0
TOTAL_SAMPLES = int(SR * DURATION)


def save_wav_stereo(path, left, right):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    l_i16 = np.clip(left * 32767.0, -32768, 32767).astype(np.int16)
    r_i16 = np.clip(right * 32767.0, -32768, 32767).astype(np.int16)
    interleaved = np.empty(len(l_i16) * 2, dtype=np.int16)
    interleaved[0::2] = l_i16
    interleaved[1::2] = r_i16
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


def load_wav_mono(path):
    with wave.open(path, "rb") as wf:
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        fr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    else:
        arr = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    if nch > 1:
        arr = arr.reshape(-1, nch).mean(axis=1)
    if fr != SR:
        x_old = np.linspace(0, 1, len(arr))
        x_new = np.linspace(0, 1, int(len(arr) * SR / fr))
        arr = np.interp(x_new, x_old, arr).astype(np.float32)
    return arr


def synth_neural_voice(name, text, voice, pitch="-10Hz", rate="+0%", extra_filter=""):
    """Render natural mature voice via Microsoft Neural TTS (edge-tts) and master via ffmpeg."""
    os.makedirs(AUDIO_DIR, exist_ok=True)
    raw_mp3 = os.path.join(AUDIO_DIR, f"_{name}_raw.mp3")
    out_wav = os.path.join(AUDIO_DIR, f"{name}.wav")

    subprocess.run([
        "uvx", "edge-tts",
        "--voice", voice,
        f"--pitch={pitch}",
        f"--rate={rate}",
        "--text", text,
        "--write-media", raw_mp3,
    ], check=True)

    filters = [
        "silenceremove=start_periods=1:start_silence=0.01:start_threshold=-42dB",
        "areverse",
        "silenceremove=start_periods=1:start_silence=0.01:start_threshold=-42dB",
        "areverse",
    ]
    if extra_filter:
        filters.append(extra_filter)
    filters.append("acompressor=threshold=-16dB:ratio=3:attack=5:release=70,alimiter=limit=0.92")

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", raw_mp3,
        "-ar", str(SR), "-ac", "1",
        "-af", ",".join(filters),
        out_wav,
    ], check=True)

    if os.path.exists(raw_mp3):
        os.remove(raw_mp3)
    return load_wav_mono(out_wav)


def add_mono(mix_l, mix_r, sig, start_sec, gain=1.0, pan=0.0):
    idx0 = int(start_sec * SR)
    if idx0 >= TOTAL_SAMPLES or len(sig) == 0:
        return
    idx1 = min(TOTAL_SAMPLES, idx0 + len(sig))
    seg = sig[: idx1 - idx0] * gain
    lg = math.sqrt(0.5 * (1.0 - pan))
    rg = math.sqrt(0.5 * (1.0 + pan))
    mix_l[idx0:idx1] += seg * lg
    mix_r[idx0:idx1] += seg * rg


def sfx_whoosh(dur=0.35, freq_lo=180, freq_hi=900):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, len(t)).astype(np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    phase = 2 * np.pi * np.cumsum(np.linspace(freq_lo, freq_hi, len(t)) / SR)
    tone = np.sin(phase) * 0.45
    kernel = np.ones(18, dtype=np.float32) / 18.0
    wind = np.convolve(noise, kernel, mode="same") * 1.8
    return ((wind + tone) * env).astype(np.float32)


def sfx_punch(dur=0.22, punch_freq=140.0):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    rng = np.random.default_rng(13)
    f_env = punch_freq * np.exp(-t * 28.0) + 42.0
    phase = 2 * np.pi * np.cumsum(f_env / SR)
    thud = np.sin(phase) * np.exp(-t * 16.0)
    crack = rng.normal(0, 1, len(t)).astype(np.float32) * np.exp(-t * 45.0) * 0.65
    return np.tanh((thud * 1.4 + crack) * 1.5).astype(np.float32)


def sfx_slash(dur=0.26, pitch=1600.0):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    rng = np.random.default_rng(29)
    noise = rng.normal(0, 1, len(t)).astype(np.float32)
    f_sweep = np.linspace(pitch * 1.5, pitch * 0.55, len(t))
    ring = np.sin(2 * np.pi * np.cumsum(f_sweep / SR)) * 0.5
    ring += np.sin(2 * np.pi * np.cumsum((f_sweep * 1.48) / SR)) * 0.3
    high = noise - np.convolve(noise, np.ones(8, dtype=np.float32) / 8.0, mode="same")
    env = np.exp(-t * 14.0) * np.minimum(1.0, t / 0.008)
    return ((ring + high * 0.9) * env).astype(np.float32)


def sfx_energy_hum(dur=1.0, f0=110.0, f1=220.0):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    freq = np.linspace(f0, f1, len(t))
    phase = 2 * np.pi * np.cumsum(freq / SR)
    w = (
        0.55 * np.sin(phase)
        + 0.30 * np.sin(phase * 1.5 + 0.4)
        + 0.20 * np.sin(phase * 2.98)
        + 0.12 * np.sin(2 * np.pi * 16.0 * t) * np.sin(phase * 2.0)
    )
    env = np.minimum(1.0, t / 0.12) * np.minimum(1.0, (dur - t) / 0.12)
    return (w * env).astype(np.float32)


def sfx_black_flash(dur=0.95):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    rng = np.random.default_rng(99)
    f_sub = 180.0 * np.exp(-t * 18.0) + 36.0
    sub = np.sin(2 * np.pi * np.cumsum(f_sub / SR)) * np.exp(-t * 4.0)
    crackle = rng.normal(0, 1, len(t)).astype(np.float32)
    crackle = (np.abs(crackle) > 1.7) * crackle * np.exp(-t * 3.5)
    burst = rng.normal(0, 1, len(t)).astype(np.float32) * np.exp(-t * 15.0)
    return np.tanh((sub * 1.6 + burst * 0.9 + crackle * 0.7) * 1.8).astype(np.float32)


def sfx_hollow_purple(dur=1.75):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    rng = np.random.default_rng(77)
    split = int(0.45 * SR)
    f = np.concatenate([
        np.linspace(140.0, 520.0, split),
        np.linspace(180.0, 52.0, len(t) - split),
    ])
    phase = 2 * np.pi * np.cumsum(f / SR)
    beam = (
        0.65 * np.sin(phase)
        + 0.35 * np.sin(phase * 1.99)
        + 0.25 * np.sin(phase * 3.01)
    )
    noise = rng.normal(0, 1, len(t)).astype(np.float32)
    roar = np.convolve(noise, np.ones(12, dtype=np.float32) / 12.0, mode="same")
    env = np.minimum(1.0, t / 0.15) * np.minimum(1.0, (dur - t) / 0.18)
    boom = np.where(t > 0.43, np.exp(-(t - 0.43) * 2.2), 0.35)
    return np.tanh((beam * 0.9 + roar * 0.85) * env * (0.6 + boom * 0.8)).astype(np.float32)


def sfx_wheel_turn(dur=1.25):
    """Mahoraga's Eight-Handled Wheel metallic click + resonant golden temple chime."""
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    # Initial sharp wooden/stone ratchet click + deep resonant bronze bell harmonics
    click = np.exp(-t * 95.0) * np.sin(2 * np.pi * 620.0 * t) * 0.85
    bell = (
        0.55 * np.sin(2 * np.pi * 220.0 * t) * np.exp(-t * 2.6)
        + 0.35 * np.sin(2 * np.pi * 440.0 * t) * np.exp(-t * 3.4)
        + 0.25 * np.sin(2 * np.pi * 659.2 * t) * np.exp(-t * 4.5)
        + 0.18 * np.sin(2 * np.pi * 110.0 * t) * np.exp(-t * 1.9)
    )
    return np.tanh((click + bell) * 1.35).astype(np.float32)


def build_soundtrack():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    mix_l = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    mix_r = np.zeros(TOTAL_SAMPLES, dtype=np.float32)

    # Mature deep voices with natural formants (ChristopherNeural for Sukuna, AndrewNeural for Gojo)
    sukuna_voice = "en-US-ChristopherNeural"
    gojo_voice = "en-US-AndrewNeural"

    sukuna_fx = "bass=g=5:f=140:w=0.6,aecho=0.85:0.78:32:0.22"
    gojo_fx = "bass=g=2.5:f=160:w=0.6,aecho=0.85:0.85:24:0.15"

    v_sukuna_intro = synth_neural_voice(
        "sukuna_intro", "Know your place, fool.", sukuna_voice, pitch="-18Hz", rate="+5%", extra_filter=sukuna_fx
    )
    v_gojo_intro = synth_neural_voice(
        "gojo_intro", "Nah... I'd win.", gojo_voice, pitch="-10Hz", rate="+2%", extra_filter=gojo_fx
    )
    v_sukuna_dismantle = synth_neural_voice(
        "sukuna_dismantle", "Dismantle!", sukuna_voice, pitch="-20Hz", rate="+5%", extra_filter=sukuna_fx
    )
    v_gojo_blue = synth_neural_voice(
        "gojo_blue", "Lapse... Blue!", gojo_voice, pitch="-9Hz", rate="+0%", extra_filter=gojo_fx
    )
    v_black_flash = synth_neural_voice(
        "gojo_black_flash", "Black Flash!", gojo_voice, pitch="-11Hz", rate="+6%", extra_filter=gojo_fx
    )
    v_gojo_purple = synth_neural_voice(
        "gojo_purple", "Hollow... Purple!", gojo_voice, pitch="-10Hz", rate="-4%",
        extra_filter="bass=g=3:f=150:w=0.6,aecho=0.85:0.88:55:0.32"
    )
    # Part 2 Dialogue Lines (10s - 20s)
    v_sukuna_summon = synth_neural_voice(
        "sukuna_summon", "With this treasure, I summon... Mahoraga!", sukuna_voice, pitch="-18Hz", rate="+8%", extra_filter=sukuna_fx
    )
    v_gojo_red2 = synth_neural_voice(
        "gojo_red2", "Reversal... Red!", gojo_voice, pitch="-9Hz", rate="+4%", extra_filter=gojo_fx
    )
    v_gojo_ult = synth_neural_voice(
        "gojo_ult_hollow", "Maximum Output... Unlimited Hollow!", gojo_voice, pitch="-10Hz", rate="+2%",
        extra_filter="bass=g=3.5:f=150:w=0.6,aecho=0.85:0.88:60:0.34"
    )

    # Clean non-overlapping dialogue placement synced to scenes (0 - 20s)
    s_intro_dur = len(v_sukuna_intro) / SR
    g_start = max(0.75, 0.03 + s_intro_dur + 0.06)
    add_mono(mix_l, mix_r, v_sukuna_intro, 0.03, gain=1.15, pan=0.05)
    add_mono(mix_l, mix_r, v_gojo_intro, g_start, gain=1.15, pan=-0.05)
    add_mono(mix_l, mix_r, v_sukuna_dismantle, 3.80, gain=1.18, pan=0.12)
    add_mono(mix_l, mix_r, v_gojo_blue, 5.25, gain=1.15, pan=-0.10)
    add_mono(mix_l, mix_r, v_black_flash, 7.18, gain=1.18, pan=0.0)
    add_mono(mix_l, mix_r, v_gojo_purple, 8.25, gain=1.20, pan=0.0)

    # Part 2 Dialogue Placements
    add_mono(mix_l, mix_r, v_sukuna_summon, 9.95, gain=1.18, pan=0.08)
    add_mono(mix_l, mix_r, v_gojo_red2, 14.05, gain=1.16, pan=-0.08)
    add_mono(mix_l, mix_r, v_gojo_ult, 16.90, gain=1.20, pan=0.0)

    print(f"Timings -> Sukuna intro: 0.03s ({s_intro_dur:.2f}s), Gojo intro: {g_start:.2f}s ({len(v_gojo_intro)/SR:.2f}s)")
    print(f"Part 2 -> Summon: 9.95s ({len(v_sukuna_summon)/SR:.2f}s), Red2: 14.05s ({len(v_gojo_red2)/SR:.2f}s), Ult: 16.90s ({len(v_gojo_ult)/SR:.2f}s)")

    # Tense anime sub-bass pulse bed across full 20s
    t_all = np.linspace(0, DURATION, TOTAL_SAMPLES, dtype=np.float32)
    pulse = np.sin(2 * np.pi * 55.0 * t_all) * (0.5 + 0.5 * np.sin(2 * np.pi * 2.0 * t_all))
    mix_l += pulse * 0.07
    mix_r += pulse * 0.07

    # Part 1 Fight SFX (0-10s)
    add_mono(mix_l, mix_r, sfx_whoosh(0.32, 160, 1100), 1.25, gain=0.60, pan=0.0)
    add_mono(mix_l, mix_r, sfx_punch(0.20, 155), 1.65, gain=0.72, pan=-0.2)
    add_mono(mix_l, mix_r, sfx_punch(0.22, 130), 1.98, gain=0.76, pan=0.2)
    add_mono(mix_l, mix_r, sfx_whoosh(0.26, 220, 950), 2.72, gain=0.58, pan=-0.15)
    add_mono(mix_l, mix_r, sfx_punch(0.28, 110), 3.40, gain=0.85, pan=0.1)

    for idx, t_s in enumerate((3.92, 4.02, 4.14, 4.26, 4.38, 4.50)):
        add_mono(mix_l, mix_r, sfx_slash(0.24, 1500 + idx * 140), t_s, gain=0.45, pan=0.25 if idx % 2 == 0 else -0.25)
    add_mono(mix_l, mix_r, sfx_energy_hum(1.25, 240, 320), 4.00, gain=0.22, pan=-0.15)

    add_mono(mix_l, mix_r, sfx_energy_hum(1.05, 130, 290), 5.33, gain=0.42, pan=-0.1)
    add_mono(mix_l, mix_r, sfx_punch(0.35, 95), 6.05, gain=0.62, pan=0.2)

    add_mono(mix_l, mix_r, sfx_energy_hum(0.75, 180, 420), 6.50, gain=0.32, pan=-0.1)
    add_mono(mix_l, mix_r, sfx_black_flash(1.0), 7.38, gain=0.88, pan=0.0)

    add_mono(mix_l, mix_r, sfx_energy_hum(0.70, 220, 580), 8.40, gain=0.30, pan=0.0)
    add_mono(mix_l, mix_r, sfx_hollow_purple(1.60), 8.65, gain=0.85, pan=0.0)

    # Part 2 Fight SFX (10-20s): Mahoraga Rise, Sword Slashes, Adaptation Wheel Turn, Ult Hollow Purple
    add_mono(mix_l, mix_r, sfx_energy_hum(1.25, 75, 150), 10.45, gain=0.45, pan=0.0)  # Ten Shadows dark rumble
    add_mono(mix_l, mix_r, sfx_punch(0.45, 75), 11.65, gain=0.88, pan=0.0)            # Mahoraga heavy landing
    add_mono(mix_l, mix_r, sfx_whoosh(0.35, 120, 820), 12.45, gain=0.65, pan=0.1)     # Giant blade swing
    add_mono(mix_l, mix_r, sfx_slash(0.30, 1250), 12.75, gain=0.65, pan=-0.15)        # Sword cleave parry
    add_mono(mix_l, mix_r, sfx_slash(0.24, 1650), 13.42, gain=0.52, pan=0.25)         # Sukuna flank slash 1
    add_mono(mix_l, mix_r, sfx_slash(0.24, 1800), 13.58, gain=0.52, pan=-0.25)        # Sukuna flank slash 2
    add_mono(mix_l, mix_r, sfx_punch(0.40, 88), 14.62, gain=0.85, pan=0.0)            # Reversal Red impact
    add_mono(mix_l, mix_r, sfx_wheel_turn(1.30), 14.95, gain=0.82, pan=0.0)           # EIGHT-HANDLED WHEEL ADAPTATION!
    add_mono(mix_l, mix_r, sfx_whoosh(0.30, 140, 900), 15.85, gain=0.62, pan=0.0)
    add_mono(mix_l, mix_r, sfx_black_flash(0.90), 16.08, gain=0.85, pan=0.0)          # Adapted Mahoraga slam
    add_mono(mix_l, mix_r, sfx_energy_hum(1.15, 180, 620), 17.15, gain=0.38, pan=0.0) # Blue+Red rising convergence
    add_mono(mix_l, mix_r, sfx_hollow_purple(1.75), 18.25, gain=0.95, pan=0.0)        # UNLIMITED HOLLOW SUPERNOVA!

    mix_l = np.nan_to_num(mix_l, nan=0.0, posinf=1.0, neginf=-1.0)
    mix_r = np.nan_to_num(mix_r, nan=0.0, posinf=1.0, neginf=-1.0)
    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-6)
    if peak > 0.92:
        scale = 0.92 / peak
        mix_l *= scale
        mix_r *= scale

    out_mix = os.path.join(AUDIO_DIR, "fight_mix.wav")
    save_wav_stereo(out_mix, mix_l, mix_r)
    print("Mixed soundtrack saved:", out_mix)
    return out_mix


if __name__ == "__main__":
    build_soundtrack()
