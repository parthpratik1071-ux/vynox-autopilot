"""Build Part 1 emotional + cinematic soundtrack:
Sajan Sajan (Slowed + Reverb) + subtle synced thunder, crystal hum & energy drop.
Zero voiceover narration.
"""
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
RAW_MUSIC = ROOT.parent / "shakti-the-last-defender" / "audio" / "sajan_raw.wav"
OUT_WAV = ROOT / "audio" / "sajan_part1.wav"
SR = 44100
DURATION = 20.0


def synth_sfx(n_samples: int) -> np.ndarray:
    t = np.linspace(0, DURATION, n_samples, endpoint=False)
    sfx = np.zeros(n_samples, dtype=np.float64)
    rng = np.random.default_rng(42)

    # 1. Subtle futuristic drone during shot 0 (0-5s)
    env0 = np.exp(-0.35 * t) * (t < 5.0)
    sfx += 0.06 * env0 * np.sin(2 * np.pi * 55 * t)

    # 2. Thunder crack + TITAN sub-bass stomp at t = 5.0s
    mask_t1 = t >= 5.0
    dt1 = np.maximum(t - 5.0, 0.0)
    noise1 = rng.normal(0, 1, n_samples)
    # low-pass rumble via cumulative smoothing
    rumble1 = np.convolve(noise1, np.ones(120) / 120, mode="same")
    thunder = mask_t1 * (0.38 * np.exp(-1.2 * dt1) * rumble1 + 0.25 * np.exp(-2.8 * dt1) * np.sin(2 * np.pi * 42 * dt1))
    sfx += thunder

    # 3. Underground crystal crystalline shimmer around t = 10.0s
    mask_c = t >= 10.0
    dtc = np.maximum(t - 10.0, 0.0)
    shimmer = mask_c * 0.09 * np.exp(-0.7 * dtc) * (
        np.sin(2 * np.pi * 528 * dtc) + 0.5 * np.sin(2 * np.pi * 792 * dtc)
    )
    sfx += shimmer

    # 4. Hero awakening power surge + bass drop at t = 15.0s
    mask_h = t >= 15.0
    dth = np.maximum(t - 15.0, 0.0)
    drop_freq = 95 * np.exp(-2.5 * dth) + 38
    drop_phase = 2 * np.pi * np.cumsum(drop_freq) / SR
    surge = mask_h * (0.32 * np.exp(-1.1 * dth) * np.sin(drop_phase) + 0.14 * np.exp(-1.8 * dth) * np.sin(2 * np.pi * 440 * dth))
    sfx += surge

    return np.clip(sfx, -0.7, 0.7)


def main():
    tmp_music = ROOT / "audio" / "_sajan_slice.wav"
    cmd = [
        "ffmpeg", "-y",
        "-ss", "19.5", "-t", f"{DURATION:.2f}",
        "-i", str(RAW_MUSIC),
        "-ar", str(SR), "-ac", "2",
        "-af", "afade=t=in:st=0:d=0.8,afade=t=out:st=18.2:d=1.8,loudnorm=I=-15:TP=-1.5",
        str(tmp_music),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    with wave.open(str(tmp_music), "rb") as w:
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        music = raw.reshape(-1, w.getnchannels())
    if music.shape[1] == 1:
        music = np.repeat(music, 2, axis=1)

    sfx_mono = synth_sfx(len(music))
    mix = music * 0.92 + np.stack([sfx_mono, sfx_mono], axis=1) * 0.45
    peak = np.max(np.abs(mix))
    if peak > 0.92:
        mix = mix * (0.92 / peak)

    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(OUT_WAV), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    tmp_music.unlink(missing_ok=True)
    print(f"Built {OUT_WAV} ({len(mix)/SR:.2f}s)")


if __name__ == "__main__":
    main()
